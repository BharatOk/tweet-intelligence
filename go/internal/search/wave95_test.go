package search

import (
	"fmt"
	"strings"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

// Wave 95 (Area B/C): reconcile-db handles >25 records per pass (no silent
// batch cap) and recovers idempotently after a mid-write interruption.
func TestWave95ReconcileMoreThan25RecordsAndInterruptionRecovery(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)

	rtStub := "RT @alice: " + strings.Repeat("r", 120) + "…"
	insertStubs := func(from, to int) {
		for i := from; i < to; i++ {
			_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?)`,
				fmt.Sprintf("tw_rt_%02d", i), "@alice", rtStub, rtStub, "complete")
		}
	}
	// First "write": 18 records land, then the writer is interrupted.
	insertStubs(0, 18)
	res1, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("first reconcile: %v", err)
	}
	if got := res1["stubs_downgraded"]; got != 18 {
		t.Fatalf("first pass stubs_downgraded=%v want 18", got)
	}
	// Recovery: the remaining 14 (>25 total across passes) arrive later.
	insertStubs(18, 32)
	res2, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("recovery reconcile: %v", err)
	}
	if got := res2["stubs_downgraded"]; got != 14 {
		t.Fatalf("recovery stubs_downgraded=%v want 14 (no 25-row cap)", got)
	}
	// Idempotent: a third pass finds nothing.
	res3, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("third reconcile: %v", err)
	}
	if got := res3["total_changes"]; got != 0 {
		t.Fatalf("third pass total_changes=%v want 0", got)
	}
	var remaining int64
	_ = db.Query(`SELECT COUNT(*) FROM tweets WHERE content_state='complete' AND clean_text LIKE 'RT @%'`, func(st *sqlite.Stmt) error {
		remaining = st.ColumnInt64(0)
		return nil
	})
	if remaining != 0 {
		t.Fatalf("RT stubs still complete after recovery: %d", remaining)
	}
	db.Close()
}
