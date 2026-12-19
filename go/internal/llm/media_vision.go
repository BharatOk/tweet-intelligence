//go:build !ti_mcp

package llm

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"image"
	_ "image/jpeg"
	_ "image/png"
	"io"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"tweet-intelligence/internal/curlx"
	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

const mediaVisionPrompt = `Analyze this image attached to an X (Twitter) post for a B2B/GTM research archive.
You must accurately interpret complex graphs, multi-series charts, dashboards, DM/chat screenshots (who said what), tables, workflows, pricing, and diagrams.
Extract:
1. "vision_summary": 2-4 concrete, high-signal sentences interpreting what the visual actually shows (chart axes/trends/comparisons, dashboard KPIs, chat conversation takeaways, framework steps, tools, or pricing). Be specific, never generic.
2. "ocr_text": exact verbatim readable text, numbers, labels, or chat lines visible in the image. Empty string if no readable text.
Return ONLY valid JSON: {"vision_summary":"...","ocr_text":"..."}`

// DrainMediaMaxDuration caps the overall wall-clock runtime of a single DrainMedia
// invocation so repeated Gemini 503 retries or slow AGY calls cannot hang 55+ minutes
// and trigger Task Scheduler's 30m kill (Wave 70 P0-1b).
var DrainMediaMaxDuration = 12 * time.Minute

func drainMediaBudget() time.Duration {
	d := DrainMediaMaxDuration
	if env := strings.TrimSpace(os.Getenv("TI_DRAIN_MEDIA_MAX_MINUTES")); env != "" {
		if mins, err := strconv.Atoi(env); err == nil && mins > 0 {
			d = time.Duration(mins) * time.Minute
		}
	}
	if d <= 0 {
		d = 12 * time.Minute
	}
	return d
}

// visionMaxWorkers caps DrainMedia concurrency to 1 worker in CLI subprocess
// mode (nil/empty/agy/opencode, ~85-100 MB per opencode.exe) so 8 GB laptops
// never spawn 3x parallel CLI workers; pure HTTP providers keep 3 workers.
func visionMaxWorkers(cfg *Config) int {
	if cfg == nil {
		return 1
	}
	prov := strings.ToLower(strings.TrimSpace(cfg.Provider))
	if prov == "" || prov == "agy" || prov == "opencode" {
		return 1
	}
	return 3
}

// DrainMedia processes up to `limit` downloaded X images in tweet_media where processed_at IS NULL,
// extracting vision_summary and verbatim text via Multimodal Vision LLM ONLY (Gemini HTTP inlineData or AGY adapter --image;
// OCR fallback permanently removed per D-114) using a bounded worker pool (1 worker in CLI subprocess mode for 8 GB RAM safety,
// 3 workers for pure HTTP), and indexes into FTS5 + extra_vecs.
func DrainMedia(eng *search.Engine, cfg *Config, limit int) (map[string]any, error) {
	started := time.Now()
	if limit <= 0 {
		limit = 20
	}
	search.EnsureMediaSchema(eng.DB)
	search.EnsureWave72Schema(eng.DB)
	reconciledFTS := search.ReconcileMediaFTS(eng.DB)

	type mediaJob struct {
		tweetID    string
		mediaIndex int
		mediaType  string
		localPath  string
		mimeType   string
		altText    string
	}
	var wlCount int64
	_ = eng.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlCond := ""
	if wlCount > 0 {
		wlCond = " AND (lower(ltrim(COALESCE(t.author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) OR COALESCE(t.is_bookmarked,0) = 1)"
	}
	nowCheckISO := time.Now().UTC().Format(time.RFC3339)
	var activeRetryAfter string
	_ = eng.DB.Query(`SELECT COALESCE(retry_after,'') FROM runs WHERE source='media_vision' AND status='rate_limited' AND COALESCE(retry_after,'') > ? ORDER BY started_at DESC LIMIT 1`,
		func(st *sqlite.Stmt) error {
			activeRetryAfter = strings.TrimSpace(st.ColumnText(0))
			return nil
		}, nowCheckISO)
	if activeRetryAfter != "" {
		var rem int64
		_ = eng.DB.Query(`SELECT COUNT(*) FROM tweet_media m JOIN tweets t ON t.tweet_id = m.tweet_id
			WHERE COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.error,'')!='missing local file' AND (COALESCE(t.ai_class,'') NOT IN ('ad','story') OR COALESCE(t.is_bookmarked,0)=1)`+wlCond, func(st *sqlite.Stmt) error {
			rem = st.ColumnInt64(0)
			return nil
		})
		return map[string]any{
			"attempted":         0,
			"processed":         0,
			"cooldown_active":   true,
			"retry_after":       activeRetryAfter,
			"remaining_pending": rem,
			"elapsed_ms":        float64(time.Since(started).Milliseconds()),
		}, nil
	}
	var jobs []mediaJob
	recentCutoff := time.Now().AddDate(0, 0, -30).Unix()
	// Mega-Wave 58: hard-exclude rejected ('ad','story') tweets and prioritize
	// fresh rows -> confirmed 'keep' -> 'photo' -> last 30 days -> engagement -> recency.
	_ = eng.DB.Query(`SELECT m.tweet_id, m.media_index, COALESCE(m.media_type,'photo'), m.local_path, COALESCE(m.mime_type,'image/jpeg'), COALESCE(m.alt_text,'')
		FROM tweet_media m
		JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.error,'')!='missing local file' AND (COALESCE(t.ai_class,'') NOT IN ('ad','story') OR COALESCE(t.is_bookmarked,0)=1)`+wlCond+`
		ORDER BY CASE WHEN COALESCE(m.error,'')='' THEN 0 ELSE 1 END ASC,
			CASE WHEN t.ai_class='keep' THEN 0 ELSE 1 END ASC,
			CASE WHEN COALESCE(m.media_type,'photo')='photo' THEN 0 ELSE 1 END ASC,
			CASE WHEN COALESCE(t.posted_ts,0) >= ? THEN 0 ELSE 1 END ASC,
			(COALESCE(t.likes,0) + 2*COALESCE(t.reposts,0)) DESC,
			m.tweet_id DESC, m.media_index ASC LIMIT ?`, func(st *sqlite.Stmt) error {
		jobs = append(jobs, mediaJob{
			tweetID:    st.ColumnText(0),
			mediaIndex: int(st.ColumnInt64(1)),
			mediaType:  st.ColumnText(2),
			localPath:  st.ColumnText(3),
			mimeType:   st.ColumnText(4),
			altText:    st.ColumnText(5),
		})
		return nil
	}, recentCutoff, limit)

	processed, visionOK, failed := 0, 0, 0
	nowISO := time.Now().UTC().Format(time.RFC3339)
	touchedTweets := make(map[string]bool)

	type mediaResult struct {
		job          mediaJob
		visSummary   string
		ocrText      string
		errMsg       string
		rateLimited  bool
		skippedBlank bool
	}
	results := make([]mediaResult, len(jobs))
	var rateLimited atomic.Bool
	var rateLimitReason atomic.Value
	var consecTransient atomic.Int32
	var timedOut atomic.Bool
	runBudget := drainMediaBudget()
	runDeadline := started.Add(runBudget)
	runCtx, runCancel := context.WithDeadline(context.Background(), runDeadline)
	defer runCancel()
	// Wave 71: Cap CLI subprocess mode (agy/opencode) to 1 worker to prevent 3x opencode.exe RAM spikes.
	maxWorkers := visionMaxWorkers(cfg)
	workerCount := maxWorkers
	if len(jobs) < workerCount {
		workerCount = len(jobs)
	}
	jobCh := make(chan int, len(jobs))
	for idx := range jobs {
		jobCh <- idx
	}
	close(jobCh)
	var wg sync.WaitGroup
	for w := 0; w < workerCount; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := range jobCh {
				if rateLimited.Load() || runCtx.Err() != nil {
					if runCtx.Err() != nil {
						timedOut.Store(true)
					}
					return
				}
				j := jobs[i]
				absPath := j.localPath
				if !filepath.IsAbs(absPath) {
					absPath = filepath.Join(eng.DataDir, absPath)
				}
				info, err := os.Stat(absPath)
				if err != nil || info.IsDir() || info.Size() == 0 {
					results[i] = mediaResult{job: j, errMsg: "missing local file"}
					continue
				}
				if strings.EqualFold(strings.TrimSpace(j.mediaType), "video_thumb") && isBlankVideoThumb(absPath) {
					results[i] = mediaResult{job: j, skippedBlank: true}
					continue
				}

				var visSummary, ocrText string
				var verr error
				// Multimodal Vision LLM ONLY (2-tier failover: Gemini primary -> Gemini FallbackAPIKey -> AGY adapter; zero OCR fallback).
				// Load image bytes lazily only when calling Gemini HTTP so Peak WS stays < 50 MiB.
				if cfg != nil && cfg.APIKey != "" && !strings.EqualFold(strings.TrimSpace(cfg.Provider), "agy") {
					visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, j.mimeType)
					if verr != nil && isTransientVisionErr(verr.Error()) && runCtx.Err() == nil {
						time.Sleep(1500 * time.Millisecond)
						if runCtx.Err() == nil {
							visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, j.mimeType)
						}
					}
					if verr != nil && cfg.FallbackAPIKey != "" && cfg.FallbackAPIKey != cfg.APIKey && runCtx.Err() == nil {
						time.Sleep(1200 * time.Millisecond)
						if runCtx.Err() == nil {
							fbCfg := *cfg
							fbCfg.APIKey = cfg.FallbackAPIKey
							visSummary, ocrText, verr = callGeminiVisionFile(&fbCfg, absPath, j.mimeType)
						}
					}
					if verr != nil && cfg.AgyBin != "" && runCtx.Err() == nil {
						visSummary, ocrText, verr = callAgyVisionCtx(runCtx, cfg, absPath)
					}
				} else if cfg != nil && cfg.AgyBin != "" {
					visSummary, ocrText, verr = callAgyVisionCtx(runCtx, cfg, absPath)
					if verr != nil && cfg.APIKey != "" && runCtx.Err() == nil {
						visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, j.mimeType)
					}
					if verr != nil && cfg.FallbackAPIKey != "" && cfg.FallbackAPIKey != cfg.APIKey && runCtx.Err() == nil {
						time.Sleep(1200 * time.Millisecond)
						if runCtx.Err() == nil {
							fbCfg := *cfg
							fbCfg.APIKey = cfg.FallbackAPIKey
							visSummary, ocrText, verr = callGeminiVisionFile(&fbCfg, absPath, j.mimeType)
						}
					}
				} else {
					verr = fmt.Errorf("no vision provider configured")
				}
				if runCtx.Err() != nil {
					timedOut.Store(true)
					if verr != nil {
						return
					}
				}

				if verr != nil || (strings.TrimSpace(visSummary) == "" && strings.TrimSpace(ocrText) == "") {
					errMsg := "vision LLM returned empty analysis"
					if verr != nil {
						errMsg = verr.Error()
					}
					isRL := isRateLimitErr(errMsg)
					if !isRL && isTransientVisionErr(errMsg) {
						if consecTransient.Add(1) >= 4 {
							isRL = true
							errMsg = "upstream vision 503 backoff: " + errMsg
						}
					}
					if isRL {
						rateLimited.Store(true)
						rateLimitReason.Store(errMsg)
					}
					if len(errMsg) > 240 {
						errMsg = errMsg[:240]
					}
					results[i] = mediaResult{job: j, errMsg: errMsg, rateLimited: isRL}
					continue
				}
				consecTransient.Store(0)
				results[i] = mediaResult{job: j, visSummary: strings.TrimSpace(visSummary), ocrText: strings.TrimSpace(ocrText)}
			}
		}()
	}
	wg.Wait()

	// Commit results sequentially on the main goroutine to keep SQLite WAL contention at zero.
	skippedRateLimit := 0
	skippedTimeout := 0
	skippedBlankFrames := 0
	for _, r := range results {
		if r.job.tweetID == "" {
			if timedOut.Load() && !rateLimited.Load() {
				skippedTimeout++
			} else {
				skippedRateLimit++
			}
			continue
		}
		if r.rateLimited {
			skippedRateLimit++
			continue
		}
		if r.skippedBlank {
			_, _ = eng.DB.ExecArgs("UPDATE tweet_media SET processed_at=?, vision_summary='', error='skipped_blank_frame' WHERE tweet_id=? AND media_index=?",
				nowISO, r.job.tweetID, r.job.mediaIndex)
			skippedBlankFrames++
			continue
		}
		if r.errMsg != "" {
			_, _ = eng.DB.ExecArgs("UPDATE tweet_media SET error=? WHERE tweet_id=? AND media_index=?",
				r.errMsg, r.job.tweetID, r.job.mediaIndex)
			failed++
			continue
		}
		visionOK++
		_, _ = eng.DB.ExecArgs("UPDATE tweet_media SET vision_summary=?, ocr_text=?, processed_at=?, error=NULL WHERE tweet_id=? AND media_index=?",
			r.visSummary, r.ocrText, nowISO, r.job.tweetID, r.job.mediaIndex)
		search.SyncTweetMediaFTS(eng.DB, r.job.tweetID, r.job.mediaIndex, r.visSummary, r.ocrText, r.job.altText)
		processed++
		touchedTweets[r.job.tweetID] = true
	}

	// Re-index FTS5 + extra_vecs for touched tweets so OCR/Vision text is immediately searchable.
	reindexed := 0
	for tid := range touchedTweets {
		if reindexTweetWithMedia(eng, tid) {
			reindexed++
		}
	}

	var remaining int64
	_ = eng.DB.Query(`SELECT COUNT(*) FROM tweet_media m JOIN tweets t ON t.tweet_id = m.tweet_id
		WHERE COALESCE(m.local_path,'')!='' AND COALESCE(m.processed_at,'')='' AND COALESCE(m.error,'')!='missing local file' AND (COALESCE(t.ai_class,'') NOT IN ('ad','story') OR COALESCE(t.is_bookmarked,0)=1)`+wlCond, func(st *sqlite.Stmt) error {
		remaining = st.ColumnInt64(0)
		return nil
	})
	out := map[string]any{
		"attempted":            len(jobs),
		"processed":            processed,
		"reconciled_fts":       reconciledFTS,
		"vision_llm":           visionOK,
		"failed":               failed,
		"skipped_blank_frames": skippedBlankFrames,
		"skipped_rate_limit":   skippedRateLimit,
		"skipped_timeout":      skippedTimeout,
		"timed_out":            timedOut.Load(),
		"tweets_reindexed":     reindexed,
		"remaining_pending":    remaining,
		"elapsed_ms":           float64(time.Since(started).Milliseconds()),
	}
	if rateLimited.Load() {
		out["rate_limited"] = true
		reasonStr := ""
		if rs, ok := rateLimitReason.Load().(string); ok && rs != "" {
			reasonStr = rs
			out["rate_limit_reason"] = rs
		}
		// Wave 66: multi-run exponential backoff (15m -> 30m -> 60m -> 120m) across consecutive rate-limited runs
		var recentRL int64
		_ = eng.DB.Query(`SELECT COUNT(*) FROM runs WHERE source='media_vision' AND status='rate_limited' AND started_at >= ?`,
			func(st *sqlite.Stmt) error { recentRL = st.ColumnInt64(0); return nil }, time.Now().UTC().Add(-6*time.Hour).Format(time.RFC3339))
		cdSec := parseVisionRetryDelaySec(reasonStr)
		if recentRL > 0 {
			mult := 1 << min(int(recentRL), 3)
			cdSec = min(7200, max(cdSec, 900*mult))
		}
		retryUntil := time.Now().UTC().Add(time.Duration(cdSec) * time.Second).Format(time.RFC3339)
		out["retry_after"] = retryUntil
		rid := fmt.Sprintf("run_%s_vision", time.Now().UTC().Format("20060102_150405"))
		cntJSON, _ := json.Marshal(map[string]any{"processed": processed, "failed": failed, "skipped_rate_limit": skippedRateLimit, "remaining_pending": remaining})
		nowFin := time.Now().UTC().Format(time.RFC3339)
		_, _ = eng.DB.ExecArgs(
			`INSERT INTO runs(run_id, source, trigger, relevant_date, status, started_at, finished_at, counts, stop_reason, retry_after) VALUES (?,?,?,?,?,?,?,?,?,?)`,
			rid, "media_vision", "drain", started.UTC().Format("2006-01-02"), "rate_limited",
			started.UTC().Format(time.RFC3339), nowFin, string(cntJSON), reasonStr, retryUntil)
		var existErrID int64
		_ = eng.DB.Query(`SELECT id FROM errors WHERE source='system:media' AND code='VISION_RATE_LIMITED' AND resolved=0 ORDER BY id DESC LIMIT 1`,
			func(st *sqlite.Stmt) error { existErrID = st.ColumnInt64(0); return nil })
		if existErrID > 0 {
			_, _ = eng.DB.ExecArgs(`UPDATE errors SET run_id=?, message=?, last_seen_at=?, occurrences=COALESCE(occurrences,1)+1, stale=0 WHERE id=?`,
				rid, reasonStr, nowFin, existErrID)
		} else {
			_, _ = eng.DB.ExecArgs(
				`INSERT INTO errors(run_id, source, facet, code, message, item_id, resolved, retryable, first_seen_at, last_seen_at, occurrences, stale) VALUES (?, 'system:media', 'media', 'VISION_RATE_LIMITED', ?, 'media_vision', 0, 1, ?, ?, 1, 0)`,
				rid, reasonStr, nowFin, nowFin)
		}
	} else {
		if processed > 0 {
			_, _ = eng.DB.ExecArgs(`UPDATE errors SET resolved=1 WHERE source='system:media' AND code='VISION_RATE_LIMITED' AND resolved=0`)
		}
		finNow := time.Now().UTC()
		rid := fmt.Sprintf("run_%s_%03d_vision", finNow.Format("20060102_150405"), finNow.Nanosecond()/1e6)
		nowFin := finNow.Format(time.RFC3339)
		runStatus := "success"
		var errsVal any
		if timedOut.Load() {
			if processed == 0 {
				runStatus = "failed"
			} else {
				runStatus = "partial"
			}
			if eb, merr := json.Marshal([]map[string]any{{"source": "media_vision", "code": "VISION_BUDGET_EXCEEDED", "budget": runBudget.String(), "failed": failed, "skipped_timeout": skippedTimeout}}); merr == nil {
				errsVal = string(eb)
			}
		} else if failed > 0 {
			if processed == 0 {
				runStatus = "failed"
			} else {
				runStatus = "partial"
			}
			if eb, merr := json.Marshal([]map[string]any{{"source": "media_vision", "code": "VISION_ITEM_FAILED", "failed": failed}}); merr == nil {
				errsVal = string(eb)
			}
		}
		cntJSON, _ := json.Marshal(map[string]any{
			"attempted":            len(jobs),
			"processed":            processed,
			"vision_llm":           visionOK,
			"failed":               failed,
			"skipped_blank_frames": skippedBlankFrames,
			"remaining_pending":    remaining,
		})
		_, _ = eng.DB.ExecArgs(
			`INSERT OR IGNORE INTO runs(run_id, source, trigger, relevant_date, status, started_at, finished_at, counts, errors) VALUES (?,?,?,?,?,?,?,?,?)`,
			rid, "media_vision", "drain", started.UTC().Format("2006-01-02"), runStatus,
			started.UTC().Format(time.RFC3339), nowFin, string(cntJSON), errsVal)
	}
	return out, nil
}

// AnalyzeImageFile runs the Multimodal Vision LLM pipeline on a single local image file
// (Gemini HTTP inlineData -> fallback key -> AGY CLI adapter), used by LinkedInVisionFunc
// sequentially under D-125's 1-worker CLI cap.
func AnalyzeImageFile(cfg *Config, absPath string) (string, string, error) {
	if cfg == nil {
		return "", "", fmt.Errorf("no vision provider configured")
	}
	info, err := os.Stat(absPath)
	if err != nil || info.IsDir() || info.Size() == 0 {
		return "", "", fmt.Errorf("missing local file")
	}
	if isBlankVideoThumb(absPath) {
		return "", "", fmt.Errorf("blank video thumbnail")
	}
	if isBlankVideoThumb(absPath) {
		return "", "", fmt.Errorf("blank video thumbnail")
	}
	if isBlankVideoThumb(absPath) {
		return "", "", fmt.Errorf("blank video thumbnail")
	}
	mimeType := "image/jpeg"
	switch strings.ToLower(filepath.Ext(absPath)) {
	case ".png":
		mimeType = "image/png"
	case ".webp":
		mimeType = "image/webp"
	case ".gif":
		mimeType = "image/gif"
	}
	runCtx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()

	var visSummary, ocrText string
	var verr error
	if cfg.APIKey != "" && !strings.EqualFold(strings.TrimSpace(cfg.Provider), "agy") {
		visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, mimeType)
		if verr != nil && isTransientVisionErr(verr.Error()) && runCtx.Err() == nil {
			time.Sleep(1500 * time.Millisecond)
			if runCtx.Err() == nil {
				visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, mimeType)
			}
		}
		if verr != nil && cfg.FallbackAPIKey != "" && cfg.FallbackAPIKey != cfg.APIKey && runCtx.Err() == nil {
			time.Sleep(1200 * time.Millisecond)
			if runCtx.Err() == nil {
				fbCfg := *cfg
				fbCfg.APIKey = cfg.FallbackAPIKey
				visSummary, ocrText, verr = callGeminiVisionFile(&fbCfg, absPath, mimeType)
			}
		}
		if verr != nil && cfg.AgyBin != "" && runCtx.Err() == nil {
			visSummary, ocrText, verr = callAgyVisionCtx(runCtx, cfg, absPath)
		}
	} else if cfg.AgyBin != "" {
		visSummary, ocrText, verr = callAgyVisionCtx(runCtx, cfg, absPath)
		if verr != nil && cfg.APIKey != "" && runCtx.Err() == nil {
			visSummary, ocrText, verr = callGeminiVisionFile(cfg, absPath, mimeType)
		}
		if verr != nil && cfg.FallbackAPIKey != "" && cfg.FallbackAPIKey != cfg.APIKey && runCtx.Err() == nil {
			time.Sleep(1200 * time.Millisecond)
			if runCtx.Err() == nil {
				fbCfg := *cfg
				fbCfg.APIKey = cfg.FallbackAPIKey
				visSummary, ocrText, verr = callGeminiVisionFile(&fbCfg, absPath, mimeType)
			}
		}
	} else {
		verr = fmt.Errorf("no vision provider configured")
	}
	return strings.TrimSpace(visSummary), strings.TrimSpace(ocrText), verr
}

func callGeminiVisionFile(cfg *Config, absPath string, mimeType string) (string, string, error) {
	rawBytes, err := os.ReadFile(absPath)
	if err != nil || len(rawBytes) == 0 {
		return "", "", fmt.Errorf("missing local file")
	}
	return callGeminiVision(cfg, rawBytes, mimeType)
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
		snip := strings.TrimSpace(strings.ReplaceAll(string(respBody), "\n", " "))
		if cfg.APIKey != "" {
			snip = strings.ReplaceAll(snip, cfg.APIKey, "***")
		}
		if len(snip) > 200 {
			snip = snip[:200]
		}
		if snip != "" {
			return "", "", fmt.Errorf("gemini vision HTTP %d: %s", code, snip)
		}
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
	return callAgyVisionCtx(context.Background(), cfg, absImagePath)
}

func callAgyVisionCtx(parentCtx context.Context, cfg *Config, absImagePath string) (string, string, error) {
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
	srcFile, rerr := os.Open(absImagePath)
	if rerr != nil {
		return "", "", rerr
	}
	dstFile, werr := os.OpenFile(tmpImg, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0o644)
	if werr != nil {
		_ = srcFile.Close()
		return "", "", werr
	}
	_, cerr := io.Copy(dstFile, srcFile)
	_ = srcFile.Close()
	_ = dstFile.Close()
	if cerr != nil {
		return "", "", cerr
	}
	if parentCtx == nil {
		parentCtx = context.Background()
	}
	ctx, cancel := context.WithTimeout(parentCtx, 90*time.Second)
	defer cancel()
	args := []string{"--image", tmpImg, "--input-format", "text", "--output-format", "json"}
	if strings.TrimSpace(cfg.Model) != "" {
		args = append(args, "--model", cfg.Model)
	}
	cmd := exec.Command(cfg.AgyBin, args...)
	cmd.Stdin = strings.NewReader(mediaVisionPrompt)
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	runErr := runCmdInJob(ctx, cmd)
	var upstreamErr string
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
		if env["status"] == "ERROR" || env["error"] != nil {
			for _, k := range []string{"error", "message", "detail", "reason"} {
				if s, ok := env[k].(string); ok && strings.TrimSpace(s) != "" {
					upstreamErr = strings.TrimSpace(s)
					break
				}
			}
			if upstreamErr == "" {
				upstreamErr = line
			}
		}
	}
	if upstreamErr != "" {
		if len(upstreamErr) > 220 {
			upstreamErr = upstreamErr[:220]
		}
		return "", "", fmt.Errorf("agy vision error: %s", upstreamErr)
	}
	errDetail := strings.TrimSpace(stderr.String())
	if errDetail == "" {
		errDetail = strings.TrimSpace(stdout.String())
	}
	if len(errDetail) > 200 {
		errDetail = errDetail[len(errDetail)-200:]
	}
	if runErr != nil {
		fmt.Fprintf(os.Stderr, "[media_vision] agy runCmdInJob error: %v\n", runErr)
		if errDetail != "" {
			return "", "", fmt.Errorf("agy vision exec failed (%v; detail: %s)", runErr, errDetail)
		}
		return "", "", fmt.Errorf("agy vision exec failed: %w", runErr)
	}
	return "", "", fmt.Errorf("agy vision returned no usable JSON (detail: %s)", errDetail)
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
	var ftsRids []int64
	_ = eng.DB.Query("SELECT rowid FROM fts WHERE ext_id=? AND kind='tweet'", func(st *sqlite.Stmt) error {
		ftsRids = append(ftsRids, st.ColumnInt64(0))
		return nil
	}, tweetID)
	for _, rid := range ftsRids {
		_, _ = eng.DB.ExecArgs("DELETE FROM fts WHERE rowid=?", rid)
	}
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

// isTransientVisionErr detects temporary upstream capacity/availability errors (502/503/504)
// so DrainMedia can apply bounded backoff and trip a shared circuit breaker during outages.
func isTransientVisionErr(msg string) bool {
	low := strings.ToLower(msg)
	return strings.Contains(low, "503") ||
		strings.Contains(low, "502") ||
		strings.Contains(low, "504") ||
		strings.Contains(low, "service unavailable") ||
		strings.Contains(low, "high demand") ||
		strings.Contains(low, "overloaded") ||
		strings.Contains(low, "temporarily unavailable")
}

// isBlankVideoThumb decodes a JPEG/PNG thumbnail using Go stdlib only, samples
// an evenly spaced grid of up to 32x32 points, and computes luminance standard
// deviation (0.299*R + 0.587*G + 0.114*B in 0..255). Returns true when stddev
// < 6.0 (solid/blank/dot-grid video first frame), and false on decode error
// (fail-open so real images are never skipped by accident).
func isBlankVideoThumb(localPath string) bool {
	f, err := os.Open(localPath)
	if err != nil {
		return false
	}
	defer f.Close()
	img, _, err := image.Decode(f)
	if err != nil || img == nil {
		return false
	}
	b := img.Bounds()
	w, h := b.Dx(), b.Dy()
	if w <= 0 || h <= 0 {
		return false
	}
	stepsX := w
	if stepsX > 32 {
		stepsX = 32
	}
	stepsY := h
	if stepsY > 32 {
		stepsY = 32
	}
	var n, mean, m2 float64
	for sy := 0; sy < stepsY; sy++ {
		y := b.Min.Y
		if stepsY > 1 {
			y = b.Min.Y + (sy*(h-1))/(stepsY-1)
		}
		for sx := 0; sx < stepsX; sx++ {
			x := b.Min.X
			if stepsX > 1 {
				x = b.Min.X + (sx*(w-1))/(stepsX-1)
			}
			r16, g16, b16, _ := img.At(x, y).RGBA()
			r := float64(r16) / 257.0
			g := float64(g16) / 257.0
			bl := float64(b16) / 257.0
			lum := 0.299*r + 0.587*g + 0.114*bl
			n++
			delta := lum - mean
			mean += delta / n
			m2 += delta * (lum - mean)
		}
	}
	if n == 0 {
		return false
	}
	stddev := math.Sqrt(m2 / n)
	return stddev < 6.0
}

var visionRetryRe = regexp.MustCompile(`(?i)(?:retry\s+in|retrydelay["'\s:=]+|retry-after["'\s:=]+)(\d+(?:\.\d+)?)\s*s?`)

func parseVisionRetryDelaySec(msg string) int {
	if m := visionRetryRe.FindStringSubmatch(msg); len(m) >= 2 {
		if f, err := strconv.ParseFloat(m[1], 64); err == nil && f > 0 {
			sec := int(f) + 15
			if sec < 120 {
				sec = 120
			}
			if sec > 900 {
				sec = 900
			}
			return sec
		}
	}
	return 900
}
