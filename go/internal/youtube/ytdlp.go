// Package youtube Area D IP-blocking mitigation (Wave 79):
// optional proxy resolution (TI_YT_PROXY / config.json) and concurrency-capped
// yt-dlp subtitle fallback (D-115 zero net/http or crypto/*, D-125 cap=1).
package youtube

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// ErrYtDlpNotInstalled is returned when yt-dlp is not available on PATH.
var ErrYtDlpNotInstalled = errors.New("yt-dlp not found in PATH")

// ytDlpMu enforces the D-125 concurrency=1 RAM cap on yt-dlp subprocesses.
var ytDlpMu sync.Mutex

// ytDlpRunner is injectable for unit tests.
var ytDlpRunner = defaultYtDlpRunner

const ytDlpTimeout = 90 * time.Second

// ResolveYouTubeProxy returns TI_YT_PROXY from the environment when non-empty;
// otherwise reads optional "youtube_proxy_url" from <dataDir>/config.json.
func ResolveYouTubeProxy(dataDir string) string {
	if envProxy := strings.TrimSpace(os.Getenv("TI_YT_PROXY")); envProxy != "" {
		return envProxy
	}
	dir := strings.TrimSpace(dataDir)
	if dir == "" {
		return ""
	}
	raw, err := os.ReadFile(filepath.Join(dir, "config.json"))
	if err != nil || len(raw) == 0 {
		return ""
	}
	var cfg struct {
		YouTubeProxyURL string `json:"youtube_proxy_url"`
	}
	if err := json.Unmarshal(raw, &cfg); err != nil {
		return ""
	}
	return strings.TrimSpace(cfg.YouTubeProxyURL)
}

func defaultYtDlpRunner(vid string, langs []string, proxyURL, outDir string) error {
	bin, err := exec.LookPath("yt-dlp")
	if err != nil {
		return ErrYtDlpNotInstalled
	}
	if len(langs) == 0 {
		langs = []string{"en"}
	}
	args := []string{
		"--skip-download",
		"--write-subs",
		"--write-auto-subs",
		"--sub-lang", strings.Join(langs, ","),
		"--sub-format", "json3/srv3",
		"--no-warnings",
		"--no-playlist",
		"--retries", "2",
		"-o", filepath.Join(outDir, "%(id)s.%(ext)s"),
	}
	if p := strings.TrimSpace(proxyURL); p != "" {
		args = append(args, "--proxy", p)
	}
	args = append(args, "https://www.youtube.com/watch?v="+vid)

	ytDlpMu.Lock()
	defer ytDlpMu.Unlock()

	ctx, cancel := context.WithTimeout(context.Background(), ytDlpTimeout)
	defer cancel()

	cmd := exec.CommandContext(ctx, bin, args...)
	hideYtDlpWindow(cmd)
	var stderr strings.Builder
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		if ctx.Err() == context.DeadlineExceeded {
			return fmt.Errorf("yt-dlp timed out after %s", ytDlpTimeout)
		}
		errOut := strings.TrimSpace(stderr.String())
		if errOut != "" {
			return fmt.Errorf("yt-dlp failed: %w (%s)", err, truncate(errOut, 240))
		}
		return fmt.Errorf("yt-dlp failed: %w", err)
	}
	return nil
}

type ytDlpSubCandidate struct {
	path   string
	lang   string
	ext    string
	isAuto bool
}

func selectYtDlpSubtitle(outDir, vid string, langs []string) (*ytDlpSubCandidate, error) {
	entries, err := os.ReadDir(outDir)
	if err != nil {
		return nil, err
	}
	prefix := vid + "."
	var cands []ytDlpSubCandidate
	for _, e := range entries {
		if e.IsDir() {
			continue
		}
		name := e.Name()
		if !strings.HasPrefix(name, prefix) {
			continue
		}
		var ext string
		switch {
		case strings.HasSuffix(strings.ToLower(name), ".json3"):
			ext = ".json3"
		case strings.HasSuffix(strings.ToLower(name), ".srv3"):
			ext = ".srv3"
		default:
			continue
		}
		mid := name[len(prefix) : len(name)-len(ext)]
		if mid == "" {
			continue
		}
		isAuto := false
		langPart := mid
		lowMid := strings.ToLower(mid)
		if strings.HasSuffix(lowMid, ".auto") {
			isAuto = true
			langPart = mid[:len(mid)-len(".auto")]
		} else if strings.HasSuffix(lowMid, "-orig") {
			isAuto = true
		}
		cands = append(cands, ytDlpSubCandidate{
			path:   filepath.Join(outDir, name),
			lang:   langPart,
			ext:    ext,
			isAuto: isAuto,
		})
	}
	if len(cands) == 0 {
		return nil, errors.New("yt-dlp produced no subtitle files")
	}

	pick := func(match func(c ytDlpSubCandidate) bool) *ytDlpSubCandidate {
		var srvFallback *ytDlpSubCandidate
		for i := range cands {
			if !match(cands[i]) {
				continue
			}
			if cands[i].ext == ".json3" {
				return &cands[i]
			}
			if srvFallback == nil {
				srvFallback = &cands[i]
			}
		}
		return srvFallback
	}

	for _, want := range langs {
		w := strings.TrimSpace(want)
		if w == "" {
			continue
		}
		wLow := strings.ToLower(w)
		if c := pick(func(c ytDlpSubCandidate) bool {
			return !c.isAuto && strings.EqualFold(c.lang, w)
		}); c != nil {
			return c, nil
		}
		if c := pick(func(c ytDlpSubCandidate) bool {
			return c.isAuto && strings.EqualFold(c.lang, w)
		}); c != nil {
			return c, nil
		}
		if c := pick(func(c ytDlpSubCandidate) bool {
			return !c.isAuto && strings.HasPrefix(strings.ToLower(c.lang), wLow+"-")
		}); c != nil {
			return c, nil
		}
		if c := pick(func(c ytDlpSubCandidate) bool {
			return c.isAuto && strings.HasPrefix(strings.ToLower(c.lang), wLow+"-")
		}); c != nil {
			return c, nil
		}
	}
	return nil, fmt.Errorf("yt-dlp produced no subtitle matching languages %s", strings.Join(langs, ","))
}

// fetchTranscriptViaYtDlp downloads subtitles into a temporary directory via
// yt-dlp and parses json3/srv3 output into normalized cues.
func fetchTranscriptViaYtDlp(vid string, langs []string, proxyURL string) ([]cue, string, bool, error) {
	if len(langs) == 0 {
		langs = []string{"en"}
	}
	outDir, err := os.MkdirTemp("", "ti-ytdlp-*")
	if err != nil {
		return nil, "", false, err
	}
	defer os.RemoveAll(outDir)

	if err := ytDlpRunner(vid, langs, proxyURL, outDir); err != nil {
		return nil, "", false, err
	}
	cand, err := selectYtDlpSubtitle(outDir, vid, langs)
	if err != nil {
		return nil, "", false, err
	}
	raw, err := os.ReadFile(cand.path)
	if err != nil {
		return nil, "", false, err
	}
	var cues []cue
	if cand.ext == ".json3" {
		cues = ParseTimedtextJSON3(raw)
		if len(cues) == 0 {
			cues = ParseSrvTranscript(raw)
		}
	} else {
		cues = ParseSrvTranscript(raw)
		if len(cues) == 0 {
			cues = ParseTimedtextJSON3(raw)
		}
	}
	if len(cues) == 0 {
		return nil, "", false, errors.New("yt-dlp subtitle file contained no cues")
	}
	isGen := cand.isAuto || strings.Contains(string(raw), "\"acAsrConf\"")
	return cues, cand.lang, isGen, nil
}

// shouldFallbackToYtDlp reports whether a direct InnerTube/timedtext failure
// indicates IP blocking, rate limiting, PO-token gating, or bot checks.
func shouldFallbackToYtDlp(failStatus, failMsg string) bool {
	if failStatus == "blocked" {
		return true
	}
	low := strings.ToLower(failMsg)
	return strings.Contains(low, "429") ||
		strings.Contains(low, "exp=xpe") ||
		strings.Contains(low, "bot") ||
		strings.Contains(low, "no innertube_api_key")
}
