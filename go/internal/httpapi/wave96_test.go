//go:build !ti_mcp

package httpapi

import (
	"strings"
	"testing"
)

func TestWave96StrictLoopbackOriginAndMCPHeaders(t *testing.T) {
	for _, okOrig := range []string{
		"http://127.0.0.1:3010",
		"http://127.0.0.1:3011",
		"http://localhost:3011",
		"http://[::1]:3011",
	} {
		if !isAllowedLoopbackOrigin(okOrig) {
			t.Fatalf("expected allowed origin %q", okOrig)
		}
	}
	for _, badOrig := range []string{
		"http://127.0.0.1.evil.example",
		"http://127.0.0.1:3011.evil.example",
		"http://localhost.evil.example",
		"http://[::1].evil.example",
		"http://127.0.0.1:9999",
		"http://127.0.0.1",
		"https://127.0.0.1:3011",
		"chrome-extension://abcdefghijklmnop",
	} {
		if isAllowedLoopbackOrigin(badOrig) {
			t.Fatalf("expected rejected origin %q", badOrig)
		}
	}

	srv, db, _ := newTestServer(t)
	_, _ = db.ExecArgs(`INSERT INTO errors(run_id, source, code, message, resolved, first_seen_at, last_seen_at, occurrences, stale)
		VALUES ('r1', 'x', 'TEST_STALE', 'old', 1, '2026-12-01T00:00:00Z', '2026-12-01T00:00:00Z', 1, 1)`)
	code, doc := doReq(t, srv, "GET", "/v1/status", "")
	if code != 200 {
		t.Fatalf("GET /v1/status = %d", code)
	}
	data := doc["data"].(map[string]any)
	ec := data["error_counts"].(map[string]any)
	if got := int(ec["ledger_stale"].(float64)); got != 1 {
		t.Fatalf("status ledger_stale=%d want 1 (parity with /v1/errors)", got)
	}
	dCode, dDoc := doReq(t, srv, "GET", "/v1/diagnostics", "")
	if dCode != 200 {
		t.Fatalf("GET /v1/diagnostics = %d", dCode)
	}
	dEC := dDoc["data"].(map[string]any)["error_counts"].(map[string]any)
	if got := int(dEC["ledger_stale"].(float64)); got != 1 {
		t.Fatalf("diagnostics ledger_stale=%d want 1 (parity with /v1/status)", got)
	}
	sources := data["sources"].(map[string]any)
	xSrc := sources["x"].(map[string]any)
	if cov, _ := xSrc["coverage_label"].(string); strings.Contains(cov, "Cloud + Local") {
		t.Fatalf("retired label still present: %q", cov)
	}
}
