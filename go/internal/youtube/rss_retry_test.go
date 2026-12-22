package youtube

import (
	"errors"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestClassifyRSSErrorTransient503(t *testing.T) {
	msg, retryable, action := classifyRSSError("UCtest503", 503, nil)
	if strings.Contains(msg, "<nil>") {
		t.Fatalf("expected clean message without <nil>, got %q", msg)
	}
	if !strings.Contains(msg, "HTTP 503") {
		t.Fatalf("expected HTTP 503 in message, got %q", msg)
	}
	if retryable != 1 {
		t.Fatalf("expected retryable=1 for HTTP 503, got %d", retryable)
	}
	if strings.TrimSpace(action) == "" {
		t.Fatalf("expected non-empty action for HTTP 503")
	}
}

func TestClassifyRSSErrorTransient429AndNetwork(t *testing.T) {
	msg429, r429, a429 := classifyRSSError("UCtest429", 429, nil)
	if strings.Contains(msg429, "<nil>") || r429 != 1 || strings.TrimSpace(a429) == "" {
		t.Fatalf("unexpected 429 classification: msg=%q retryable=%d action=%q", msg429, r429, a429)
	}
	msgNet, rNet, aNet := classifyRSSError("UCtestNet", 0, errors.New("connection reset"))
	if strings.Contains(msgNet, "<nil>") || !strings.Contains(msgNet, "connection reset") || rNet != 1 || strings.TrimSpace(aNet) == "" {
		t.Fatalf("unexpected network classification: msg=%q retryable=%d action=%q", msgNet, rNet, aNet)
	}
}

func TestClassifyRSSErrorTerminal404(t *testing.T) {
	msg, retryable, action := classifyRSSError("UCtest404", 404, nil)
	if strings.Contains(msg, "<nil>") || !strings.Contains(msg, "HTTP 404") {
		t.Fatalf("unexpected 404 message: %q", msg)
	}
	if retryable != 0 {
		t.Fatalf("expected retryable=0 for HTTP 404, got %d", retryable)
	}
	if strings.TrimSpace(action) == "" {
		t.Fatalf("expected non-empty operator action for HTTP 404")
	}
}

func TestFetchRSSWithBackoffRecoversOnThirdRetry(t *testing.T) {
	attempts := 0
	var sleeps []time.Duration
	st, bd, err := fetchRSSWithBackoff(func() (int, []byte, error) {
		attempts++
		if attempts < 4 {
			return 503, nil, nil
		}
		return 200, []byte("<feed/>"), nil
	}, func(d time.Duration) {
		sleeps = append(sleeps, d)
	})
	if err != nil || st != 200 || string(bd) != "<feed/>" {
		t.Fatalf("expected recovery to HTTP 200, got st=%d err=%v body=%q", st, err, string(bd))
	}
	if attempts != 4 || len(sleeps) != 3 {
		t.Fatalf("expected 4 attempts and 3 backoff sleeps, got attempts=%d sleeps=%v", attempts, sleeps)
	}
}

func TestFetchRSSWithBackoffDoesNotRetryTerminal404(t *testing.T) {
	attempts := 0
	var sleeps []time.Duration
	st, _, err := fetchRSSWithBackoff(func() (int, []byte, error) {
		attempts++
		return 404, nil, nil
	}, func(d time.Duration) {
		sleeps = append(sleeps, d)
	})
	if err != nil || st != 404 {
		t.Fatalf("expected HTTP 404, got st=%d err=%v", st, err)
	}
	if attempts != 1 || len(sleeps) != 0 {
		t.Fatalf("expected 1 attempt and 0 sleeps on 404, got attempts=%d sleeps=%v", attempts, sleeps)
	}
}

func TestApplyRSSEscalationByOccurrences(t *testing.T) {
	r4, a4 := applyRSSEscalation(1, "Auto-retries", 4, "2026-12-22T00:00:00Z", "2026-12-22T06:00:00Z")
	if r4 != 1 || a4 != "Auto-retries" {
		t.Fatalf("expected 4th occurrence to stay retryable=1, got r=%d a=%q", r4, a4)
	}
	r5, a5 := applyRSSEscalation(1, "Auto-retries", 5, "2026-12-22T00:00:00Z", "2026-12-22T06:00:00Z")
	if r5 != 0 || !strings.HasPrefix(a5, "ESCALATED:") {
		t.Fatalf("expected 5th occurrence to escalate to retryable=0, got r=%d a=%q", r5, a5)
	}
}

func TestApplyRSSEscalationByAge(t *testing.T) {
	r12h, _ := applyRSSEscalation(1, "Auto-retries", 2, "2026-12-20T00:00:00Z", "2026-12-20T12:00:00Z")
	if r12h != 1 {
		t.Fatalf("expected 12h age to stay retryable=1, got %d", r12h)
	}
	r49h, a49h := applyRSSEscalation(1, "Auto-retries", 2, "2026-12-20T00:00:00Z", "2026-12-22T01:00:00Z")
	if r49h != 0 || !strings.HasPrefix(a49h, "ESCALATED:") {
		t.Fatalf("expected 49h age to escalate to retryable=0, got r=%d a=%q", r49h, a49h)
	}
}

func TestApplyRSSEscalationPreservesTerminal(t *testing.T) {
	r0, a0 := applyRSSEscalation(0, "Verify channel URL", 1, "2026-12-22T00:00:00Z", "2026-12-22T01:00:00Z")
	if r0 != 0 || a0 != "Verify channel URL" {
		t.Fatalf("expected terminal error unchanged, got r=%d a=%q", r0, a0)
	}
}

func TestEscalateStaleRSSErrorsStartupSweep(t *testing.T) {
	dbPath := filepath.Join(t.TempDir(), "rss_sweep.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("sqlite.Open: %v", err)
	}
	defer db.Close()
	_, err = db.ExecArgs(`CREATE TABLE errors (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		run_id TEXT, source TEXT, facet TEXT, code TEXT, message TEXT, item_id TEXT,
		resolved INTEGER DEFAULT 0, retryable INTEGER DEFAULT 0, action TEXT,
		first_seen_at TEXT, last_seen_at TEXT, occurrences INTEGER DEFAULT 1, stale INTEGER DEFAULT 0
	)`)
	if err != nil {
		t.Fatalf("create errors table: %v", err)
	}
	// Row 1: untouched channel older than 48h -> must escalate to retryable=0
	_, _ = db.ExecArgs(`INSERT INTO errors(run_id,source,facet,code,message,item_id,resolved,retryable,action,first_seen_at,last_seen_at,occurrences,stale)
		VALUES ('r1','youtube','youtube','RSS_SYNC_FAILED','HTTP 503','UCstale49h',0,1,'Auto-retries','2026-12-20T00:00:00Z','2026-12-20T00:00:00Z',2,0)`)
	// Row 2: fresh channel (<48h, occ=2) -> must remain retryable=1
	_, _ = db.ExecArgs(`INSERT INTO errors(run_id,source,facet,code,message,item_id,resolved,retryable,action,first_seen_at,last_seen_at,occurrences,stale)
		VALUES ('r1','youtube','youtube','RSS_SYNC_FAILED','HTTP 503','UCfresh6h',0,1,'Auto-retries','2026-12-22T00:00:00Z','2026-12-22T00:00:00Z',2,0)`)

	escalated := escalateStaleRSSErrors(db, "2026-12-22T06:00:00Z")
	if escalated != 1 {
		t.Fatalf("expected 1 escalated row, got %d", escalated)
	}
	var staleRetryable int64
	var staleAction string
	_ = db.Query("SELECT retryable, COALESCE(action,'') FROM errors WHERE item_id='UCstale49h'", func(st *sqlite.Stmt) error {
		staleRetryable = st.ColumnInt64(0)
		staleAction = st.ColumnText(1)
		return nil
	})
	if staleRetryable != 0 || !strings.HasPrefix(staleAction, "ESCALATED:") {
		t.Fatalf("expected UCstale49h escalated to retryable=0, got r=%d action=%q", staleRetryable, staleAction)
	}
	var freshRetryable int64
	_ = db.Query("SELECT retryable FROM errors WHERE item_id='UCfresh6h'", func(st *sqlite.Stmt) error {
		freshRetryable = st.ColumnInt64(0)
		return nil
	})
	if freshRetryable != 1 {
		t.Fatalf("expected UCfresh6h to remain retryable=1, got %d", freshRetryable)
	}
}
