//go:build !ti_mcp

package httpapi

import (
	"net/url"
	"strings"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave41_LlmQueueCountsRespectsWatchlistTrimAnd15mBoxFilter(t *testing.T) {
	db, _ := newTestDB(t)
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched1')`)
	// 1 watched short tweet (pending), 1 stranger short tweet (ignored), 1 whitespace-only watched tweet (ignored)
	_, _ = db.ExecArgs(`INSERT INTO tweets (tweet_id, author_handle, clean_text) VALUES ('tw_w1', 'watched1', 'Real cold email insight here')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets (tweet_id, author_handle, clean_text) VALUES ('tw_str', 'stranger', 'Stranger tweet should not inflate pending')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets (tweet_id, author_handle, clean_text) VALUES ('tw_ws', 'watched1', '   ')`)
	// 1 >=15m video (counted in boxes.pending) and 1 <15m video (excluded from boxes.pending)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, name, enabled, status) VALUES ('ch1', 'Chan', 1, 'idle')`)
	_, _ = db.ExecArgs(`INSERT INTO videos (video_id, channel_id, duration_ms) VALUES ('v_long', 'ch1', 960000)`)
	_, _ = db.ExecArgs(`INSERT INTO videos (video_id, channel_id, duration_ms) VALUES ('v_short', 'ch1', 300000)`)
	_, _ = db.ExecArgs(`INSERT INTO transcripts (video_id, language, is_generated, box_valid, content_state) VALUES ('v_long', 'en', 0, 0, 'complete')`)
	_, _ = db.ExecArgs(`INSERT INTO transcripts (video_id, language, is_generated, box_valid, content_state) VALUES ('v_short', 'en', 0, 0, 'complete')`)

	s := &Server{eng: &search.Engine{DB: db}}
	counts := s.llmQueueCounts()
	shortBucket := counts["short_posts"].(map[string]any)
	boxBucket := counts["boxes"].(map[string]any)
	if shortBucket["pending"].(int64) != 1 {
		t.Fatalf("expected 1 watched short_posts pending, got %v", shortBucket["pending"])
	}
	if boxBucket["pending"].(int64) != 1 {
		t.Fatalf("expected 1 >=15m boxes pending, got %v", boxBucket["pending"])
	}
}

func TestWave41_FinishRunAutoResolvesXErrorsOnSuccess(t *testing.T) {
	db, _ := newTestDB(t)
	_, _ = db.ExecArgs(`INSERT INTO runs (run_id, source, trigger, status, started_at, counts, errors) VALUES ('run_x_1', 'x', 'manual', 'running', '2026-12-15T00:00:00Z', '{}', '[]')`)
	_, _ = db.ExecArgs(`INSERT INTO errors (run_id, source, code, message, resolved, first_seen_at, last_seen_at, occurrences, stale) VALUES ('run_x_0', 'x', 'X_DISPATCH_INJECTION_FAILED', 'tab failed', 0, '2026-12-15T00:00:00Z', '2026-12-15T00:00:00Z', 1, 0)`)

	s := &Server{eng: &search.Engine{DB: db}}
	w := newBufferedResponse(nil)
	r := &Request{
		Method:  "POST",
		Path:    "/v1/runs/run_x_1/finish",
		Header:  map[string]string{},
		Query:   url.Values{},
		Body:    []byte(`{"status":"completed","counts":{"saved":5,"failed":0}}`),
	}
	runObj, _ := s.fetchRunByID("run_x_1")
	s.handleFinishRun(w, r, "run_x_1", runObj)
	if w.Status != 200 {
		t.Fatalf("expected 200, got %d: %s", w.Status, w.Body.String())
	}
	var unresolved int64
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE source='x' AND resolved=0`, func(st *sqlite.Stmt) error {
		unresolved = st.ColumnInt64(0)
		return nil
	})
	if unresolved != 0 {
		t.Fatalf("expected X errors auto-resolved on completed run, still have %d", unresolved)
	}
	_ = strings.TrimSpace("")
}
