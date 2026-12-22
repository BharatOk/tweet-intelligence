package youtube

import (
	"fmt"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

var rssRetryBackoffs = []time.Duration{
	800 * time.Millisecond,
	2000 * time.Millisecond,
	4000 * time.Millisecond,
}

func isTransientRSSError(status int, ferr error) bool {
	return ferr != nil || status == 0 || status == 429 || status >= 500
}

func fetchRSSWithBackoff(fetch func() (int, []byte, error), sleep func(time.Duration)) (int, []byte, error) {
	st, bd, fe := fetch()
	for _, delay := range rssRetryBackoffs {
		if !isTransientRSSError(st, fe) {
			break
		}
		if sleep != nil {
			sleep(delay)
		}
		st, bd, fe = fetch()
	}
	return st, bd, fe
}

// classifyRSSError formats a clean RSS error message (never printing "<nil>")
// and classifies retryability + operator action so no unresolved error row is
// ever left with retryable=0 and action=NULL.
func classifyRSSError(chID string, status int, ferr error) (string, int, string) {
	var msg string
	switch {
	case ferr != nil && status > 0:
		msg = fmt.Sprintf("Channel %s feed sync failed: %v (HTTP %d)", chID, ferr, status)
	case ferr != nil:
		msg = fmt.Sprintf("Channel %s feed sync failed: %v", chID, ferr)
	default:
		msg = fmt.Sprintf("Channel %s feed sync failed: HTTP %d", chID, status)
	}
	if isTransientRSSError(status, ferr) {
		return msg, 1, "Auto-retries on next YouTube sync; auto-resolves on HTTP 200"
	}
	return msg, 0, "Verify channel URL/availability; remove or disable if deleted"
}

func upsertYouTubeErrorWithMeta(db *sqlite.DB, rid, code, msg, itemID, now string, retryable int, action string) {
	if strings.TrimSpace(action) == "" {
		if retryable != 0 {
			action = "Auto-retries on next YouTube sync; auto-resolves on HTTP 200"
		} else {
			action = "Inspect error details and verify channel configuration"
		}
	}
	var existingID int64
	_ = db.Query("SELECT id FROM errors WHERE source='youtube' AND code=? AND item_id=? AND resolved=0 ORDER BY id DESC LIMIT 1",
		func(st *sqlite.Stmt) error { existingID = st.ColumnInt64(0); return nil }, code, itemID)
	if existingID > 0 {
		_, _ = db.ExecArgs("UPDATE errors SET run_id=?, message=?, retryable=?, action=?, last_seen_at=?, occurrences=COALESCE(occurrences,1)+1, stale=0 WHERE id=?",
			rid, truncate(msg, 1000), retryable, truncate(action, 500), now, existingID)
		return
	}
	_, _ = db.ExecArgs("INSERT INTO errors(run_id, source, facet, code, message, item_id, resolved, retryable, action, first_seen_at, last_seen_at, occurrences, stale) VALUES (?,?,'youtube',?,?,?,0,?,?,?,?,1,0)",
		rid, "youtube", code, truncate(msg, 1000), itemID, retryable, truncate(action, 500), now, now)
}
