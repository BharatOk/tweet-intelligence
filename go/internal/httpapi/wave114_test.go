package httpapi

import (
	"context"
	"strings"
	"testing"
	"time"
)

// Mega-Wave 114: /health must answer immediately on cold wake, before the
// background engine open finishes, so the bridge probe never stalls.
func TestWave114HealthServedBeforeEngineReady(t *testing.T) {
	s := NewWaking(30 * time.Second)
	if s.EngineReady() {
		t.Fatal("engine must not be ready before SetEngine")
	}
	w := newBufferedResponse(nil)
	done := make(chan struct{})
	go func() {
		s.ServeRequest(w, &Request{
			Method: "GET",
			Path:   "/health",
			Header: map[string]string{"host": "127.0.0.1:3010"},
			Ctx:    context.Background(),
		})
		close(done)
	}()
	select {
	case <-done:
	case <-time.After(250 * time.Millisecond):
		t.Fatal("/health blocked waiting for the engine")
	}
	body := w.Body.String()
	if w.Status != 200 || !strings.Contains(body, `"ok":true`) {
		t.Fatalf("health status=%d body=%s", w.Status, body)
	}
	if !strings.Contains(body, `"engine_ready":false`) {
		t.Fatalf("health must report engine_ready=false before the engine opens, got %s", body)
	}
}

func TestWave114EngineBackedRequestWaitsForEngine(t *testing.T) {
	s := NewWaking(0)
	unblocked := make(chan struct{})
	go func() {
		s.waitEngine(context.Background())
		close(unblocked)
	}()
	select {
	case <-unblocked:
		t.Fatal("waitEngine returned before the engine was ready")
	case <-time.After(100 * time.Millisecond):
	}
	s.SetEngine(nil) // readiness-only; no engine-backed handler is invoked here
	select {
	case <-unblocked:
	case <-time.After(time.Second):
		t.Fatal("waitEngine did not unblock after SetEngine")
	}
	if !s.EngineReady() {
		t.Fatal("EngineReady must be true after SetEngine")
	}
}

func TestWave114NeedsEngineClassification(t *testing.T) {
	cases := map[string]bool{
		"/health": false, "/v1/health": false, "/": false, "/assets/app.js": false,
		"/v1/status": true, "/v1/settings": true, "/mcp": true, "/sse": true,
	}
	for path, want := range cases {
		if got := needsEngine("GET", path); got != want {
			t.Fatalf("needsEngine(GET %q) = %v; want %v", path, got, want)
		}
	}
	if needsEngine(httpMethodOptions, "/v1/status") {
		t.Fatal("OPTIONS must never wait for the engine")
	}
}
