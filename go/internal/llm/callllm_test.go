package llm

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"testing"
	"time"
)

type keyRecorder struct {
	mu    sync.Mutex
	keys  []string
	times []time.Time
	paths []string
}

func (r *keyRecorder) record(key, path string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.keys = append(r.keys, key)
	r.paths = append(r.paths, path)
	r.times = append(r.times, time.Now())
}

func (r *keyRecorder) snapshot() ([]string, []time.Time, []string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append([]string(nil), r.keys...),
		append([]time.Time(nil), r.times...),
		append([]string(nil), r.paths...)
}

func geminiOK(w http.ResponseWriter) {
	w.Header().Set("Content-Type", "application/json")
	fmt.Fprint(w, `{"candidates":[{"content":{"parts":[{"text":"OK"}]}}]}`)
}

func testCfg(endpoint, primary, fallback string) *Config {
	return &Config{
		Provider:         "http",
		Model:            "top-model",
		APIKey:           primary,
		FallbackAPIKey:   fallback,
		Endpoint:         endpoint,
		HeadersJSON:      `{"x-goog-api-key":"{api_key}","Content-Type":"application/json"}`,
		ResponseTextPath: "candidates.0.content.parts.0.text",
		Layers:           map[string]map[string]string{},
		MaxOutputTokens:  1024,
		TimeoutSeconds:   30,
	}
}

func TestCallLLMFallbackSwapOn429(t *testing.T) {
	const primary = "primary-test-key-AAA111"
	const fallback = "fallback-test-key-BBB222"
	rec := &keyRecorder{}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		key := r.Header.Get("x-goog-api-key")
		rec.record(key, r.URL.Path)
		switch key {
		case primary:
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusTooManyRequests)
			fmt.Fprint(w, `{"error":{"code":429,"message":"quota exceeded"}}`)
		case fallback:
			geminiOK(w)
		default:
			w.WriteHeader(http.StatusUnauthorized)
			fmt.Fprint(w, `{"error":{"code":401,"message":"bad key"}}`)
		}
	}))
	defer srv.Close()

	cfg := testCfg(srv.URL, primary, fallback)
	out, err := CallLLM(cfg, "short_tweet", map[string]string{"posts": "x"}, "prompt")
	if err != nil {
		t.Fatalf("CallLLM err=%v", err)
	}
	if out != "OK" {
		t.Fatalf("out=%q want OK", out)
	}
	keys, times, _ := rec.snapshot()
	if len(keys) != 2 || keys[0] != primary || keys[1] != fallback {
		t.Fatalf("keys=%v want [primary fallback]", keys)
	}
	if gap := times[1].Sub(times[0]); gap < 900*time.Millisecond {
		t.Fatalf("fallback gap=%v want >=900ms backoff", gap)
	}
	if cfg.APIKey != fallback {
		t.Fatalf("cfg.APIKey not swapped to fallback (session-sticky)")
	}
	out, err = CallLLM(cfg, "short_tweet", map[string]string{"posts": "x"}, "prompt")
	if err != nil || out != "OK" {
		t.Fatalf("second CallLLM out=%q err=%v", out, err)
	}
	keys, _, _ = rec.snapshot()
	primaryHits := 0
	for _, k := range keys {
		if k == primary {
			primaryHits++
		}
	}
	if primaryHits != 1 {
		t.Fatalf("primary hits=%d want 1 (no return to primary), keys=%v", primaryHits, keys)
	}
}

func TestCallLLMFallbackScrubNoKeyLeak(t *testing.T) {
	const primary = "primary-secret-CCC333"
	const fallback = "fallback-secret-DDD444"
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusTooManyRequests)
		fmt.Fprintf(w, `{"error":{"code":429,"message":"quota for key %s and %s"}}`, primary, fallback)
	}))
	defer srv.Close()

	cfg := testCfg(srv.URL, primary, fallback)
	start := time.Now()
	_, err := CallLLM(cfg, "short_tweet", map[string]string{"posts": "x"}, "prompt")
	if err == nil {
		t.Fatal("expected error on persistent 429")
	}
	if elapsed := time.Since(start); elapsed < 900*time.Millisecond {
		t.Fatalf("elapsed=%v want >=900ms (backoff before fallback attempt)", elapsed)
	}
	msg := err.Error()
	if strings.Contains(msg, primary) || strings.Contains(msg, fallback) {
		t.Fatalf("error leaked key material: %q", msg)
	}
	if !strings.Contains(msg, "429") {
		t.Fatalf("error should carry HTTP 429, got %q", msg)
	}
}

func TestCallLLMPerLayerModelRouting(t *testing.T) {
	rec := &keyRecorder{}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		rec.record(r.Header.Get("x-goog-api-key"), r.URL.Path)
		geminiOK(w)
	}))
	defer srv.Close()

	cfg := testCfg(srv.URL+"/{model}", "k1", "")
	cfg.Layers = map[string]map[string]string{
		"topic_boxes": {"model": "layer-model-x", "endpoint": srv.URL + "/{model}"},
		"short_tweet": {"endpoint": srv.URL + "/{model}"},
	}
	if _, err := CallLLM(cfg, "topic_boxes", map[string]string{}, "p"); err != nil {
		t.Fatalf("topic_boxes err=%v", err)
	}
	if _, err := CallLLM(cfg, "short_tweet", map[string]string{}, "p"); err != nil {
		t.Fatalf("short_tweet err=%v", err)
	}
	_, _, paths := rec.snapshot()
	if len(paths) != 2 || paths[0] != "/layer-model-x" || paths[1] != "/top-model" {
		t.Fatalf("paths=%v want [/layer-model-x /top-model]", paths)
	}
}

func TestCallLLMProvidersEnterHTTPPath(t *testing.T) {
	for _, provider := range []string{"openai", "http", "opencode", ""} {
		rec := &keyRecorder{}
		srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			rec.record(r.Header.Get("x-goog-api-key"), r.URL.Path)
			geminiOK(w)
		}))
		cfg := testCfg(srv.URL+"/{model}", "k1", "")
		cfg.Provider = provider
		cfg.Model = "provider-model"
		cfg.Layers = map[string]map[string]string{
			"short_tweet": {"endpoint": srv.URL + "/{model}"},
		}
		out, err := CallLLM(cfg, "short_tweet", map[string]string{}, "p")
		srv.Close()
		if err != nil {
			t.Fatalf("provider %q err=%v (must enter HTTP path)", provider, err)
		}
		if out != "OK" {
			t.Fatalf("provider %q out=%q want OK", provider, out)
		}
		_, _, paths := rec.snapshot()
		if len(paths) != 1 || paths[0] != "/provider-model" {
			t.Fatalf("provider %q paths=%v want [/provider-model] (HTTP request must be made)", provider, paths)
		}
	}
}

// provider "agy" must route to the local adapter binary (Python _call_agy
// parity), NOT the HTTP endpoint — the live settings' model ids
// (opencode/*) are invalid as Google model names and produced the 404s.
func TestCallLLMAgyUsesAdapterBin(t *testing.T) {
	if runtime.GOOS != "windows" {
		t.Skip("adapter .cmd fixture is Windows-only")
	}
	dir := t.TempDir()
	script := filepath.Join(dir, "fakeagy.cmd")
	body := "@echo off\r\necho {\"status\":\"SUCCESS\",\"response\":\"OK\"}\r\n"
	if err := os.WriteFile(script, []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
	cfg := testCfg("http://127.0.0.1:1/{model}", "", "")
	cfg.Provider = "agy"
	cfg.AgyBin = script
	cfg.AgyTimeoutSeconds = 30
	cfg.Model = "opencode/big-pickle"
	out, err := CallLLM(cfg, "test", map[string]string{}, "Reply with the single word OK.")
	if err != nil {
		t.Fatalf("agy CallLLM err=%v", err)
	}
	if out != "OK" {
		t.Fatalf("out=%q want OK", out)
	}
}
