//go:build !ti_mcp

package httpapi

import (
	"encoding/json"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave40_CommitXBatchPreservesAIClassAndSummary(t *testing.T) {
	db, _ := newTestDB(t)
	_, err := db.ExecArgs(`INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name, raw_text, clean_text, posted_at, posted_ts, collected_at, content_state, ai_class, ai_summary, ai_done_at, unread_media) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`,
		"tw_keep_1", "https://x.com/u/status/tw_keep_1", "u1", "coldemailpro", "Pro", "old raw", "old clean", "2026-12-15T00:00:00Z", 1765756800, "2026-12-15T00:00:00Z", "complete", "keep", "Gold summary", "2026-12-15T01:00:00Z", 1)
	if err != nil {
		t.Fatalf("seed tweet: %v", err)
	}

	s := &Server{eng: &search.Engine{DB: db}}
	payload := `{"tweets":[{"tweet_id":"tw_keep_1","url":"https://x.com/u/status/tw_keep_1","author_handle":"coldemailpro","author_name":"Pro","raw_text":"updated raw","clean_text":"updated clean","posted_at":"2026-12-15T00:00:00Z","posted_ts":1765756800}]}`
	if code, resp := s.commitXBatchBytes([]byte(payload)); code != 200 {
		t.Fatalf("commitXBatchBytes code=%d resp=%v", code, resp)
	}

	var aiClass, aiSummary, aiDone, cleanText string
	var unreadMedia int64
	_ = db.Query(`SELECT COALESCE(ai_class,''), COALESCE(ai_summary,''), COALESCE(ai_done_at,''), COALESCE(clean_text,''), COALESCE(unread_media,0) FROM tweets WHERE tweet_id='tw_keep_1'`, func(st *sqlite.Stmt) error {
		aiClass = st.ColumnText(0)
		aiSummary = st.ColumnText(1)
		aiDone = st.ColumnText(2)
		cleanText = st.ColumnText(3)
		unreadMedia = st.ColumnInt64(4)
		return nil
	})
	if aiClass != "keep" || aiSummary != "Gold summary" || aiDone != "2026-12-15T01:00:00Z" {
		t.Fatalf("ON CONFLICT wiped AI fields: class=%q summary=%q done=%q", aiClass, aiSummary, aiDone)
	}
	if cleanText != "updated clean" || unreadMedia != 1 {
		t.Fatalf("unexpected text/unread_media: clean=%q unread=%d", cleanText, unreadMedia)
	}
}

func TestWave40_MediaX_ETagAnd304(t *testing.T) {
	dir := t.TempDir()
	mediaDir := filepath.Join(dir, "media", "x")
	if err := os.MkdirAll(mediaDir, 0755); err != nil {
		t.Fatalf("mkdir: %v", err)
	}
	imgBytes := []byte("\xff\xd8\xff\xe0testjpegpayload")
	if err := os.WriteFile(filepath.Join(mediaDir, "123_0.jpg"), imgBytes, 0644); err != nil {
		t.Fatalf("write file: %v", err)
	}

	s := &Server{eng: &search.Engine{DataDir: dir}}
	w1 := newBufferedResponse(nil)
	r1 := &Request{Method: "GET", Path: "/v1/media/x/123_0.jpg", Header: map[string]string{}, Query: url.Values{}}
	s.handleMediaX(w1, r1)
	if w1.Status != 200 {
		t.Fatalf("expected 200, got %d", w1.Status)
	}
	etag := w1.Header["ETag"]
	if etag == "" {
		t.Fatalf("expected ETag header")
	}

	w2 := newBufferedResponse(nil)
	r2 := &Request{Method: "GET", Path: "/v1/media/x/123_0.jpg", Header: map[string]string{"if-none-match": etag}, Query: url.Values{}}
	s.handleMediaX(w2, r2)
	if w2.Status != 304 {
		t.Fatalf("expected 304 Not Modified, got %d", w2.Status)
	}
	if w2.Body.Len() != 0 {
		t.Fatalf("expected empty body on 304, got %d bytes", w2.Body.Len())
	}
}

func TestWave40_HandleLlmErrors(t *testing.T) {
	db, _ := newTestDB(t)
	_, err := db.ExecArgs(`INSERT INTO errors (run_id, source, facet, code, message, item_id, resolved, retryable, first_seen_at, last_seen_at, occurrences, stale) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`,
		"r1", "system:llm", "vision", "RATE_LIMIT", "HTTP 429", "tweet:1", 0, 1, "2026-12-15T00:00:00Z", "2026-12-15T01:00:00Z", 2, 0)
	if err != nil {
		t.Fatalf("insert error: %v", err)
	}
	s := &Server{eng: &search.Engine{DB: db}}
	w := newBufferedResponse(nil)
	r := &Request{Method: "GET", Path: "/v1/llm/errors", Header: map[string]string{}, Query: url.Values{}}
	s.handleLlmErrors(w, r)
	if w.Status != 200 {
		t.Fatalf("expected 200, got %d", w.Status)
	}
	var resp map[string]any
	if err := json.Unmarshal(w.Body.Bytes(), &resp); err != nil {
		t.Fatalf("unmarshal: %v", err)
	}
	bodyStr := w.Body.String()
	if !strings.Contains(bodyStr, "RATE_LIMIT") {
		t.Fatalf("expected RATE_LIMIT in response, got %s", bodyStr)
	}
}
