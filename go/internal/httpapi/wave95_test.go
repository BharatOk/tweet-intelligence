//go:build !ti_mcp

package httpapi

import (
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

// Wave 95 (Area B): paused_at is the aging source; the 30m threshold is a
// boundary (just under stays paused, just over retires), and legacy rows
// without paused_at fall back to started_at.
func TestWave95PausedAtAgingThresholdBoundary(t *testing.T) {
	db, dir := newTestDB(t)
	srv := New(&search.Engine{DB: db, DataDir: dir}, 30*time.Second)
	started := time.Now().UTC().Add(-90 * time.Minute).Format(time.RFC3339)
	justUnder := time.Now().UTC().Add(-29 * time.Minute).Format(time.RFC3339)
	justOver := time.Now().UTC().Add(-31 * time.Minute).Format(time.RFC3339)
	_, err := db.ExecArgs(`INSERT INTO runs(run_id, source, trigger, status, started_at, paused_at, counts, errors) VALUES
		('p_under', 'x', 'scheduled', 'paused', ?, ?, '{"saved":1}', '[]'),
		('p_over',  'x', 'scheduled', 'paused', ?, ?, '{"saved":1}', '[]'),
		('p_legacy', 'x', 'scheduled', 'paused', ?, NULL, '{"saved":1}', '[]')`,
		started, justUnder, started, justOver, started)
	if err != nil {
		t.Fatalf("insert: %v", err)
	}
	if n := srv.reapStaleScheduledXRuns(); n != 2 {
		t.Fatalf("expected 2 reaped (p_over + legacy via started_at), got %d", n)
	}
	statusOf := func(id string) string {
		var st string
		_ = db.Query(`SELECT COALESCE(status,'') FROM runs WHERE run_id=?`, func(r *sqlite.Stmt) error { st = r.ColumnText(0); return nil }, id)
		return st
	}
	under, over, legacy := statusOf("p_under"), statusOf("p_over"), statusOf("p_legacy")
	if under != "paused" {
		t.Fatalf("p_under (29m) must stay paused, got %q", under)
	}
	if over != "completed" {
		t.Fatalf("p_over (31m, saved>0) must be completed, got %q", over)
	}
	if legacy != "completed" {
		t.Fatalf("p_legacy (no paused_at, started 90m) must be completed, got %q", legacy)
	}
}
