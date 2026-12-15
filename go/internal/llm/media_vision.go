//go:build !ti_mcp

package llm

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"tweet-intelligence/internal/curlx"
	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

const mediaVisionPrompt = `Analyze this image attached to an X (Twitter) post for a B2B/GTM research archive.
Extract:
1. "vision_summary": 1-3 concrete sentences describing charts, screenshots, frameworks, numbers, pricing, tools, or key visual data shown. Be specific, never generic.
2. "ocr_text": verbatim readable text visible in the image (tables, headlines, numbers, quotes, code, labels). Empty string if no readable text.
Return ONLY valid JSON: {"vision_summary":"...","ocr_text":"..."}`

// DrainMedia processes up to `limit` downloaded X images in tweet_media where processed_at IS NULL,
// extracting vision_summary and ocr_text via Multimodal LLM (Gemini HTTP inlineData or AGY adapter --image)
// with an automatic zero-cost Windows 11 WinRT OCR fallback, and indexes extracted text into FTS5 + extra_vecs.
func DrainMedia(eng *search.Engine, cfg *Config, limit int) (map[string]any, error) {
	started := time.Now()
	if limit <= 0 {
		limit = 20
	}
	search.EnsureMediaSchema(eng.DB)

	type mediaJob struct {
		tweetID    string
		mediaIndex int
		localPath  string
		mimeType   string
		altText    string
	}
	var jobs []mediaJob
	_ = eng.DB.Query(`SELECT tweet_id, media_index, local_path, COALESCE(mime_type,'image/jpeg'), COALESCE(alt_text,'')
		FROM tweet_media
		WHERE COALESCE(local_path,'')!='' AND COALESCE(processed_at,'')=''
		ORDER BY tweet_id DESC, media_index ASC LIMIT ?`, func(st *sqlite.Stmt) error {
		jobs = append(jobs, mediaJob{
			tweetID:    st.ColumnText(0),
			mediaIndex: int(st.ColumnInt64(1)),
			localPath:  st.ColumnText(2),
			mimeType:   st.ColumnText(3),
			altText:    st.ColumnText(4),
		})
		return nil
	}, limit)

	processed, visionOK, ocrFallback, failed := 0, 0, 0, 0
	nowISO := time.Now().UTC().Format(time.RFC3339)
	touchedTweets := make(map[string]bool)

	for _, job := range jobs {
		absPath := job.localPath
		if !filepath.IsAbs(absPath) {
			absPath = filepath.Join(eng.DataDir, absPath)
		}
		rawBytes, err := os.ReadFile(absPath)
		if err != nil || len(rawBytes) == 0 {
			_, _ = eng.DB.ExecArgs("UPDATE tweet_media SET error=? WHERE tweet_id=? AND media_index=?",
				"missing local file", job.tweetID, job.mediaIndex)
			failed++
			continue
		}

		var visSummary, ocrText string
		var verr error

		// Tier 1: Multimodal Vision LLM (Gemini HTTP inlineData OR AGY adapter --image)
		if cfg != nil && cfg.APIKey != "" && !strings.EqualFold(strings.TrimSpace(cfg.Provider), "agy") {
			visSummary, ocrText, verr = callGeminiVision(cfg, rawBytes, job.mimeType)
		} else if cfg != nil && cfg.AgyBin != "" {
			visSummary, ocrText, verr = callAgyVision(cfg, absPath)
		} else {
			verr = fmt.Errorf("no vision provider configured")
		}

		if verr == nil && (strings.TrimSpace(visSummary) != "" || strings.TrimSpace(ocrText) != "") {
			visionOK++
		} else {
			// Tier 2: Zero-cost Windows 11 built-in WinRT OCR fallback
			ocrText = runWindowsOCR(absPath)
			if strings.TrimSpace(ocrText) != "" || strings.TrimSpace(job.altText) != "" {
				if strings.TrimSpace(job.altText) != "" {
					visSummary = "Alt text: " + strings.TrimSpace(job.altText)
				} else {
					visSummary = "Extracted on-image text (local OCR)."
				}
				ocrFallback++
			} else if verr != nil {
				// Record alt_text or clean non-text marker if image is purely decorative
				visSummary = "Image downloaded locally (no readable text extracted)."
				ocrFallback++
			}
		}

		_, _ = eng.DB.ExecArgs("UPDATE tweet_media SET vision_summary=?, ocr_text=?, processed_at=?, error=NULL WHERE tweet_id=? AND media_index=?",
			strings.TrimSpace(visSummary), strings.TrimSpace(ocrText), nowISO, job.tweetID, job.mediaIndex)
		processed++
		touchedTweets[job.tweetID] = true
	}

	// Re-index FTS5 + extra_vecs for touched tweets so OCR/Vision text is immediately searchable.
	reindexed := 0
	for tid := range touchedTweets {
		if reindexTweetWithMedia(eng, tid) {
			reindexed++
		}
	}

	var remaining int64
	_ = eng.DB.Query("SELECT COUNT(*) FROM tweet_media WHERE COALESCE(local_path,'')!='' AND COALESCE(processed_at,'')=''", func(st *sqlite.Stmt) error {
		remaining = st.ColumnInt64(0)
		return nil
	})
	return map[string]any{
		"attempted":         len(jobs),
		"processed":         processed,
		"vision_llm":        visionOK,
		"ocr_fallback":      ocrFallback,
		"failed":            failed,
		"tweets_reindexed":  reindexed,
		"remaining_pending": remaining,
		"elapsed_ms":        float64(time.Since(started).Milliseconds()),
	}, nil
}

func callGeminiVision(cfg *Config, imgBytes []byte, mimeType string) (string, string, error) {
	if mimeType == "" {
		mimeType = "image/jpeg"
	}
	model := cfg.Model
	if model == "" || strings.HasPrefix(model, "opencode/") {
		model = "gemini-2.5-flash"
	}
	endpoint := fill(cfg.Endpoint, map[string]string{"api_key": cfg.APIKey, "model": model})
	body := map[string]any{
		"contents": []any{
			map[string]any{
				"parts": []any{
					map[string]any{"text": mediaVisionPrompt},
					map[string]any{
						"inlineData": map[string]any{
							"mimeType": mimeType,
							"data":     base64.StdEncoding.EncodeToString(imgBytes),
						},
					},
				},
			},
		},
		"generationConfig": map[string]any{
			"temperature":      0.1,
			"responseMimeType": "application/json",
			"maxOutputTokens":  2048,
		},
	}
	raw, _ := json.Marshal(body)
	headers := []string{"Content-Type: application/json", "x-goog-api-key: " + cfg.APIKey}
	code, respBody, err := curlx.Do("POST", endpoint, headers, raw, 45)
	if err != nil {
		return "", "", err
	}
	if code < 200 || code >= 300 {
		return "", "", fmt.Errorf("gemini vision HTTP %d", code)
	}
	var payload any
	if err := json.Unmarshal(respBody, &payload); err != nil {
		return "", "", err
	}
	val, err := extractPath(payload, cfg.ResponseTextPath)
	if err != nil {
		return "", "", err
	}
	txt, _ := val.(string)
	return parseVisionJSON(txt)
}

func callAgyVision(cfg *Config, absImagePath string) (string, string, error) {
	if cfg.AgyBin == "" {
		return "", "", errAgyBinUnavailable
	}
	// The adapter is a .cmd shim; Go's cmd.exe wrapping mangles arguments
	// containing spaces (the repo path has one: "Tweet Intelligence"), which
	// made every --image call fail fast in drain-media while manual adapter
	// runs worked. Copy the image to a space-free temp path first.
	tmpDir, terr := os.MkdirTemp("", "ti_vision_*")
	if terr != nil {
		return "", "", terr
	}
	defer os.RemoveAll(tmpDir)
	tmpImg := filepath.Join(tmpDir, "image"+filepath.Ext(absImagePath))
	if raw, rerr := os.ReadFile(absImagePath); rerr == nil {
		if werr := os.WriteFile(tmpImg, raw, 0o644); werr != nil {
			return "", "", werr
		}
	} else {
		return "", "", rerr
	}
	ctx, cancel := context.WithTimeout(context.Background(), 180*time.Second)
	defer cancel()
	args := []string{"--image", tmpImg, "--input-format", "text", "--output-format", "json"}
	if strings.TrimSpace(cfg.Model) != "" {
		args = append(args, "--model", cfg.Model)
	}
	cmd := exec.CommandContext(ctx, cfg.AgyBin, args...)
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
	cmd.Stdin = strings.NewReader(mediaVisionPrompt)
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	_ = cmd.Run()
	for _, line := range strings.Split(stdout.String(), "\n") {
		line = strings.TrimSpace(line)
		if !strings.HasPrefix(line, "{") {
			continue
		}
		var env map[string]any
		if json.Unmarshal([]byte(line), &env) != nil {
			continue
		}
		if resp, ok := env["response"].(string); ok && env["status"] == "SUCCESS" && strings.TrimSpace(resp) != "" {
			return parseVisionJSON(resp)
		}
	}
	errDetail := strings.TrimSpace(stderr.String())
	if len(errDetail) > 200 {
		errDetail = errDetail[len(errDetail)-200:]
	}
	return "", "", fmt.Errorf("agy vision returned no usable JSON (stderr: %s)", errDetail)
}

func parseVisionJSON(txt string) (string, string, error) {
	data, err := stripJSON(txt)
	if err != nil {
		return "", "", err
	}
	m, ok := data.(map[string]any)
	if !ok {
		return "", "", fmt.Errorf("vision JSON is not an object")
	}
	vs, _ := m["vision_summary"].(string)
	ocr, _ := m["ocr_text"].(string)
	return strings.TrimSpace(vs), strings.TrimSpace(ocr), nil
}

// runWindowsOCR uses Windows 11's built-in WinRT Windows.Media.Ocr.OcrEngine (zero external deps, offline, free).
func runWindowsOCR(absImagePath string) string {
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	ps := `$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
function Await($op,$res){
  $m=([System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation` + "`" + `1'})[0].MakeGenericMethod($res)
  $t=$m.Invoke($null,@($op)); $t.Wait(); return $t.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:TI_OCR_PATH)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$res = Await ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
$res.Text`
	cmd := exec.CommandContext(ctx, "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps)
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
	cmd.Env = append(os.Environ(), "TI_OCR_PATH="+absImagePath)
	out, err := cmd.Output()
	if err != nil {
		return ""
	}
	return strings.TrimSpace(string(out))
}

func reindexTweetWithMedia(eng *search.Engine, tweetID string) bool {
	var handle, aid, cleanText string
	var postedTs int64
	found := false
	_ = eng.DB.Query("SELECT COALESCE(author_handle,''), COALESCE(author_id,''), COALESCE(clean_text,''), COALESCE(posted_ts,0) FROM tweets WHERE tweet_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			found = true
			handle, aid, cleanText, postedTs = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2), st.ColumnInt64(3)
			return nil
		}, tweetID)
	if !found {
		return false
	}
	media := eng.GetTweetMedia(tweetID)
	var extra []string
	for _, m := range media {
		if m.VisionSummary != "" {
			extra = append(extra, m.VisionSummary)
		}
		if m.OCRText != "" {
			extra = append(extra, m.OCRText)
		}
		if m.AltText != "" {
			extra = append(extra, m.AltText)
		}
	}
	if len(extra) == 0 {
		return false
	}
	combined := strings.TrimSpace(cleanText + "\n\n[Image Content] " + strings.Join(extra, " | "))
	_, _ = eng.DB.ExecArgs("DELETE FROM fts WHERE kind='tweet' AND ext_id=?", tweetID)
	_, _ = eng.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", tweetID, handle, combined)
	if vec, ok := eng.EmbedText(combined); ok {
		var pts any
		if postedTs > 0 {
			pts = postedTs
		}
		_, _ = eng.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
			"tweet:"+tweetID, "tweet", aid, pts, embed.EncodeVec(vec))
	}
	return true
}
