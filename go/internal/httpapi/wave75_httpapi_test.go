//go:build !ti_mcp

package httpapi

import (
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave75ReapStalePausedScheduledXRuns(t *testing.T) {
	db, dir := newTestDB(t)
	srv := New(&search.Engine{DB: db, DataDir: dir}, 30*time.Second)

	old45m := time.Now().UTC().Add(-45 * time.Minute).Format(time.RFC3339)
	fresh10m := time.Now().UTC().Add(-10 * time.Minute).Format(time.RFC3339)
	old120m := time.Now().UTC().Add(-120 * time.Minute).Format(time.RFC3339)

	_, _ = db.ExecArgs(`INSERT INTO runs(run_id, source, trigger, status, started_at, counts, errors) VALUES
		('sched_paused_saved', 'x', 'scheduled', 'paused', ?, '{"saved":12}', '[]'),
		('sched_paused_zero',  'x', 'scheduled', 'paused', ?, '{"saved":0}',  '[]'),
		('sched_paused_fresh', 'x', 'scheduled', 'paused', ?, '{"saved":3}',  '[]'),
		('manual_paused_old',  'x', 'manual',    'paused', ?, '{"saved":5}',  '[]')`,
		old45m, old45m, fresh10m, old120m)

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

	if st, sr := statusOf("sched_paused_saved"); st != "completed" || !strings.Contains(sr, "auto-retired stale paused scheduled run (>30m)") {
		t.Fatalf("sched_paused_saved: want completed + auto-retired reason, got status=%q stop_reason=%q", st, sr)
	}
	if st, sr := statusOf("sched_paused_zero"); st != "failed" || !strings.Contains(sr, "auto-retired stale paused scheduled run (>30m)") {
		t.Fatalf("sched_paused_zero: want failed + auto-retired reason, got status=%q stop_reason=%q", st, sr)
	}
	if st, _ := statusOf("sched_paused_fresh"); st != "paused" {
		t.Fatalf("sched_paused_fresh must remain paused, got %q", st)
	}
	if st, _ := statusOf("manual_paused_old"); st != "paused" {
		t.Fatalf("manual_paused_old must NEVER be retired (D-021), got %q", st)
	}
}
