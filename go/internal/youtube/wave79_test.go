package youtube

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestWave79ResolveYouTubeProxy(t *testing.T) {
	dir := t.TempDir()
	cfgPath := filepath.Join(dir, "config.json")
	cfgBody := "{\"youtube_proxy_url\":\"http://cfg-proxy.local:8080\"}"
	if err := os.WriteFile(cfgPath, []byte(cfgBody), 0644); err != nil {
		t.Fatalf("write config.json: %v", err)
	}

	t.Setenv("TI_YT_PROXY", "socks5://env-proxy.local:1080")
	if got := ResolveYouTubeProxy(dir); got != "socks5://env-proxy.local:1080" {
		t.Fatalf("ResolveYouTubeProxy env precedence got %q, want %q", got, "socks5://env-proxy.local:1080")
	}

	t.Setenv("TI_YT_PROXY", "")
	if got := ResolveYouTubeProxy(dir); got != "http://cfg-proxy.local:8080" {
		t.Fatalf("ResolveYouTubeProxy config fallback got %q, want %q", got, "http://cfg-proxy.local:8080")
	}

	emptyDir := t.TempDir()
	if got := ResolveYouTubeProxy(emptyDir); got != "" {
		t.Fatalf("ResolveYouTubeProxy missing config got %q, want empty", got)
	}
}

func TestWave79ShouldFallbackToYtDlp(t *testing.T) {
	cases := []struct {
		name       string
		failStatus string
		failMsg    string
		want       bool
	}{
		{name: "blocked_status", failStatus: "blocked", failMsg: "playability LOGIN_REQUIRED", want: true},
		{name: "innertube_429", failStatus: "failed", failMsg: "innertube HTTP 429", want: true},
		{name: "exp_xpe", failStatus: "failed", failMsg: "caption URL requires PO token (exp=xpe)", want: true},
		{name: "no_innertube_key", failStatus: "failed", failMsg: "no INNERTUBE_API_KEY in watch page", want: true},
		{name: "bot_message", failStatus: "failed", failMsg: "Sign in to confirm you are not a bot", want: true},
		{name: "captions_disabled", failStatus: "captions_disabled", failMsg: "captions disabled for this video", want: false},
		{name: "no_matching_language", failStatus: "no_matching_language", failMsg: "no matching caption track for preferred languages en", want: false},
	}
	for _, tc := range cases {
		if got := shouldFallbackToYtDlp(tc.failStatus, tc.failMsg); got != tc.want {
			t.Errorf("%s: shouldFallbackToYtDlp(%q, %q) = %v, want %v", tc.name, tc.failStatus, tc.failMsg, got, tc.want)
		}
	}
}

func TestWave79FetchTranscriptViaYtDlpParsesJSON3(t *testing.T) {
	origRunner := ytDlpRunner
	t.Cleanup(func() { ytDlpRunner = origRunner })

	var capturedOutDir string
	var capturedProxy string
	ytDlpRunner = func(vid string, langs []string, proxyURL, outDir string) error {
		capturedOutDir = outDir
		capturedProxy = proxyURL
		payload := "{\"events\":[{\"tStartMs\":1000,\"dDurationMs\":2500,\"segs\":[{\"utf8\":\"Hello \"},{\"utf8\":\"world\"}]},{\"tStartMs\":4000,\"dDurationMs\":1500,\"segs\":[{\"utf8\":\"from yt-dlp\"}]}]}"
		subPath := filepath.Join(outDir, vid+".en.json3")
		return os.WriteFile(subPath, []byte(payload), 0644)
	}

	cues, lang, isGen, err := fetchTranscriptViaYtDlp("vidW79Test", []string{"en"}, "http://127.0.0.1:8888")
	if err != nil {
		t.Fatalf("fetchTranscriptViaYtDlp returned error: %v", err)
	}
	if capturedProxy != "http://127.0.0.1:8888" {
		t.Fatalf("proxyURL = %q, want %q", capturedProxy, "http://127.0.0.1:8888")
	}
	if lang != "en" {
		t.Fatalf("lang = %q, want %q", lang, "en")
	}
	if isGen {
		t.Fatalf("isGen = true, want false for manual json3")
	}
	if len(cues) != 2 {
		t.Fatalf("len(cues) = %d, want 2", len(cues))
	}
	text := ReconstructText(cues)
	if !strings.Contains(text, "Hello world") || !strings.Contains(text, "from yt-dlp") {
		t.Fatalf("unexpected reconstructed text: %q", text)
	}
	if capturedOutDir == "" {
		t.Fatalf("expected non-empty temp outDir passed to ytDlpRunner")
	}
	if _, statErr := os.Stat(capturedOutDir); !os.IsNotExist(statErr) {
		t.Fatalf("expected temp dir %q to be removed, statErr=%v", capturedOutDir, statErr)
	}
}
