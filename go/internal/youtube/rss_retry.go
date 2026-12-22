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

const (
	rssEscalationMaxOccurrences = 5
	rssEscalationMaxAge         = 48 * time.Hour
	rssEscalatedAction          = "ESCALATED: persistent YouTube RSS failure (>=5 occurrences or >48h); inspect channel feed/URL"
	rssAutoResolvedAction       = "auto_resolved_on_http_200_recovery"
)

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

// applyRSSEscalation prevents retryable=1 from becoming an unbounded parking lot:
// once a channel hits >=5 unresolved occurrences or >48h without recovery, it
// escalates to retryable=0 with an explicit operator action.
func applyRSSEscalation(retryable int, action string, nextOccurrences int, firstSeenAt, now string) (int, string) {
	if retryable == 0 {
		return 0, action
	}
	if nextOccurrences >= rssEscalationMaxOccurrences {
		return 0, rssEscalatedAction
	}
	if firstSeenAt != "" && now != "" {
		tFirst, err1 := time.Parse(time.RFC3339, firstSeenAt)
		tNow, err2 := time.Parse(time.RFC3339, now)
		if err1 == nil && err2 == nil && tNow.Sub(tFirst) > rssEscalationMaxAge {
			return 0, rssEscalatedAction
		}
	}
	return retryable, action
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
	var existingOcc int64
	var firstSeen string
	_ = db.Query("SELECT id, COALESCE(occurrences,1), COALESCE(first_seen_at,'') FROM errors WHERE source='youtube' AND code=? AND item_id=? AND resolved=0 ORDER BY id DESC LIMIT 1",
		func(st *sqlite.Stmt) error {
			existingID = st.ColumnInt64(0)
			existingOcc = st.ColumnInt64(1)
			firstSeen = st.ColumnText(2)
			return nil
		}, code, itemID)
	if existingID > 0 {
		nextOcc := int(existingOcc) + 1
		finalRetryable, finalAction := applyRSSEscalation(retryable, action, nextOcc, firstSeen, now)
		_, _ = db.ExecArgs("UPDATE errors SET run_id=?, message=?, retryable=?, action=?, last_seen_at=?, occurrences=?, stale=0 WHERE id=?",
			rid, truncate(msg, 1000), finalRetryable, truncate(finalAction, 500), now, nextOcc, existingID)
		return
	}
	_, _ = db.ExecArgs("INSERT INTO errors(run_id, source, facet, code, message, item_id, resolved, retryable, action, first_seen_at, last_seen_at, occurrences, stale) VALUES (?,?,'youtube',?,?,?,0,?,?,?,?,1,0)",
		rid, "youtube", code, truncate(msg, 1000), itemID, retryable, truncate(action, 500), now, now)
}

// escalateStaleRSSErrors sweeps all open retryable=1 YouTube RSS errors at the
// start of each sync run so errors for removed, disabled, or untouched channels
// still escalate past >=5 occurrences or >48h (G-L10-3).
func escalateStaleRSSErrors(db *sqlite.DB, now string) int {
	if db == nil || strings.TrimSpace(now) == "" {
		return 0
	}
	type staleRow struct {
		id        int64
		occ       int
		firstSeen string
		action    string
	}
	var rows []staleRow
	_ = db.Query(
		"SELECT id, COALESCE(occurrences,1), COALESCE(first_seen_at,''), COALESCE(action,'') FROM errors WHERE source='youtube' AND code='RSS_SYNC_FAILED' AND resolved=0 AND COALESCE(retryable,0)=1",
		func(st *sqlite.Stmt) error {
			rows = append(rows, staleRow{
				id:        st.ColumnInt64(0),
				occ:       int(st.ColumnInt64(1)),
				firstSeen: st.ColumnText(2),
				action:    st.ColumnText(3),
			})
			return nil
		},
	)
	escalated := 0
	for _, row := range rows {
		finalRetryable, finalAction := applyRSSEscalation(1, row.action, row.occ, row.firstSeen, now)
		if finalRetryable == 0 {
			_, _ = db.ExecArgs(
				"UPDATE errors SET retryable=0, action=?, last_seen_at=?, stale=0 WHERE id=?",
				truncate(finalAction, 500), now, row.id,
			)
			escalated++
		}
	}
	return escalated
}
