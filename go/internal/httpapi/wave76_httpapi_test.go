//go:build !ti_mcp

package httpapi

import (
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave76ReapStalePausedUsesPausedAt(t *testing.T) {
	db, dir := newTestDB(t)
	srv := New(&search.Engine{DB: db, DataDir: dir}, 30*time.Second)

	old45m := time.Now().UTC().Add(-45 * time.Minute).Format(time.RFC3339)
	paused2m := time.Now().UTC().Add(-2 * time.Minute).Format(time.RFC3339)
	paused35m := time.Now().UTC().Add(-35 * time.Minute).Format(time.RFC3339)

	_, err := db.ExecArgs(`INSERT INTO runs(run_id, source, trigger, status, started_at, paused_at, counts, errors) VALUES
		('sched_recent_pause', 'x', 'scheduled', 'paused', ?, ?, '{"saved":8}', '[]'),
		('sched_old_pause_saved', 'x', 'scheduled', 'paused', ?, ?, '{"saved":5}', '[]'),
		('sched_old_pause_zero',  'x', 'scheduled', 'paused', ?, ?, '{"saved":0}', '[]')`,
		old45m, paused2m, old45m, paused35m, old45m, paused35m)
	if err != nil {
		t.Fatalf("insert test runs: %v", err)
	}

	reaped := srv.reapStaleScheduledXRuns()
	if reaped != 2 {
		t.Fatalf("expected 2 stale paused scheduled runs retired, got %d", reaped)
	}

	statusOf := func(id string) (string, string) {
		var st, sr string
		_ = db.Query(`SELECT COALESCE(status,''), COALESCE(stop_reason,'') FROM runs WHERE run_id=?`, func(row *sqlite.Stmt) error {
			st = row.ColumnText(0)
			sr = row.ColumnText(1)
			return nil
		}, id)
		return st, sr
	}

	if st, _ := statusOf("sched_recent_pause"); st != "paused" {
		t.Fatalf("sched_recent_pause (started 45m ago, paused 2m ago) must stay paused, got %q", st)
	}
	if st, sr := statusOf("sched_old_pause_saved"); st != "completed" || !strings.Contains(sr, "auto-retired stale paused scheduled run (>30m)") {
		t.Fatalf("sched_old_pause_saved: want completed + auto-retired reason, got status=%q stop_reason=%q", st, sr)
	}
	if st, sr := statusOf("sched_old_pause_zero"); st != "failed" || !strings.Contains(sr, "auto-retired stale paused scheduled run (>30m)") {
		t.Fatalf("sched_old_pause_zero: want failed + auto-retired reason, got status=%q stop_reason=%q", st, sr)
	}
}
