//go:build !ti_mcp

package httpapi

import (
	"testing"
)

// Wave 94 (Area X-BM): an unresolved BOOKMARKS_AUTH_EXPIRED error must surface
// as bookmarks_auth_expired=true in /v1/status (the UI banner reads this), and
// resolve back to false once the error is resolved.
func TestWave94StatusBookmarksAuthExpired(t *testing.T) {
	srv, db, _ := newTestServer(t)
	_, err := db.ExecArgs(`INSERT INTO errors(run_id, source, code, message, resolved, first_seen_at, last_seen_at, occurrences, stale)
		VALUES ('run_bm_1', 'x', 'BOOKMARKS_AUTH_EXPIRED', 'X bookmarks session expired', 0, '2026-12-19T00:00:00Z', '2026-12-19T00:00:00Z', 1, 0)`)
	if err != nil {
		t.Fatalf("insert error row: %v", err)
	}
	code, doc := doReq(t, srv, "GET", "/v1/status", "")
	if code != 200 {
		t.Fatalf("GET /v1/status = %d", code)
	}
	data := doc["data"].(map[string]any)
	if data["bookmarks_auth_expired"] != true {
		t.Fatalf("bookmarks_auth_expired=%v want true", data["bookmarks_auth_expired"])
	}
	if _, ok := data["bookmarks_count"]; !ok {
		t.Fatalf("bookmarks_count missing from /v1/status")
	}
	if _, ok := data["bookmarks_status"]; !ok {
		t.Fatalf("bookmarks_status missing from /v1/status")
	}
	// Resolving the error clears the banner signal.
	_, _ = db.ExecArgs(`UPDATE errors SET resolved = 1 WHERE code = 'BOOKMARKS_AUTH_EXPIRED'`)
	_, doc2 := doReq(t, srv, "GET", "/v1/status", "")
	if got := doc2["data"].(map[string]any)["bookmarks_auth_expired"]; got != false {
		t.Fatalf("after resolve bookmarks_auth_expired=%v want false", got)
	}
}
