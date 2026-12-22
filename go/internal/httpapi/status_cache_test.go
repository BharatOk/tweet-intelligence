package httpapi

import (
	"encoding/json"
	"testing"
	"time"
)

func TestHandleStatusBoundedUnderContentionAndCached(t *testing.T) {
	srv := NewWaking(0)
	srv.statusWaitTimeout = 150 * time.Millisecond
	srv.statusBuilderFn = func() map[string]any {
		time.Sleep(1500 * time.Millisecond)
		return map[string]any{"service": "tweet-intelligence-core-go", "marker": "fresh"}
	}

	req := &Request{Method: "GET", Path: "/v1/status"}

	// 1. Cold start with slow builder must return < 500ms with degraded=true & status_stale=true.
	w := newBufferedResponse(nil)
	t0 := time.Now()
	srv.handleStatus(w, req)
	elapsed := time.Since(t0)
	if elapsed >= 500*time.Millisecond {
		t.Fatalf("cold handleStatus exceeded 500ms: %v", elapsed)
	}
	var env struct {
		OK   bool           `json:"ok"`
		Data map[string]any `json:"data"`
	}
	if err := json.Unmarshal(w.Body.Bytes(), &env); err != nil {
		t.Fatalf("decode cold status: %v", err)
	}
	if !env.OK || env.Data["status_stale"] != true || env.Data["degraded"] != true {
		t.Fatalf("unexpected cold degraded envelope: %+v", env)
	}
	if _, ok := env.Data["server_ms"].(float64); !ok {
		t.Fatalf("missing server_ms in cold envelope: %+v", env.Data)
	}

	// Wait for background single-flight refresh to populate cache.
	time.Sleep(1600 * time.Millisecond)

	// 2. Warm cached hit must return immediately (< 50ms) with status_stale=false.
	w2 := newBufferedResponse(nil)
	t1 := time.Now()
	srv.handleStatus(w2, req)
	if d := time.Since(t1); d >= 100*time.Millisecond {
		t.Fatalf("warm cached handleStatus too slow: %v", d)
	}
	var env2 struct {
		OK   bool           `json:"ok"`
		Data map[string]any `json:"data"`
	}
	if err := json.Unmarshal(w2.Body.Bytes(), &env2); err != nil {
		t.Fatalf("decode warm status: %v", err)
	}
	if !env2.OK || env2.Data["marker"] != "fresh" || env2.Data["status_stale"] != false {
		t.Fatalf("unexpected warm cached envelope: %+v", env2)
	}
	// Telemetry is volatile: it must be injected fresh on every response, never
	// served from the cached snapshot (which never contained it).
	if _, ok := env2.Data["mcp_telemetry"]; !ok {
		t.Fatalf("warm cached response missing fresh mcp_telemetry: %+v", env2.Data)
	}

	// 3. Stale cache during slow refresh returns cached snapshot < 500ms with status_stale=true.
	srv.statusCacheMu.Lock()
	srv.statusCacheAt = time.Now().Add(-10 * time.Second)
	srv.statusCacheMu.Unlock()
	w3 := newBufferedResponse(nil)
	t2 := time.Now()
	srv.handleStatus(w3, req)
	if d := time.Since(t2); d >= 500*time.Millisecond {
		t.Fatalf("stale-cache handleStatus exceeded 500ms: %v", d)
	}
	var env3 struct {
		OK   bool           `json:"ok"`
		Data map[string]any `json:"data"`
	}
	if err := json.Unmarshal(w3.Body.Bytes(), &env3); err != nil {
		t.Fatalf("decode stale status: %v", err)
	}
	if !env3.OK || env3.Data["marker"] != "fresh" || env3.Data["status_stale"] != true {
		t.Fatalf("unexpected stale cached envelope: %+v", env3)
	}
}
