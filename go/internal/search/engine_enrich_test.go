//go:build !ti_mcp

package search

import (
	"encoding/json"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

// Wave 23: extra_vecs.author_id must always match the owning
// tweets/articles author_id; reconcileExtraVecs repairs drifted rows.
func TestReconcileExtraVecsAuthorMismatch(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "test.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	defer db.Close()
	for _, stmt := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_id TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_id TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`INSERT INTO tweets VALUES ('111', 'author_alice')`,
		`INSERT INTO tweets VALUES ('222', '999')`,
		`INSERT INTO articles VALUES ('art1', 'author_bob')`,
		// 111 mismatched (numeric X id vs canonical author row id),
		// 222 consistent, art1 mismatched.
		`INSERT INTO extra_vecs VALUES ('tweet:111', 'tweet', '424242', NULL, X'00')`,
		`INSERT INTO extra_vecs VALUES ('tweet:222', 'tweet', '999', NULL, X'00')`,
		`INSERT INTO extra_vecs VALUES ('article:art1', 'article', '777', NULL, X'00')`,
	} {
		if _, err := db.ExecArgs(stmt); err != nil {
			t.Fatalf("setup %q: %v", stmt, err)
		}
	}

	before, fixed := reconcileExtraVecs(db)
	if before != 2 || fixed != 2 {
		t.Fatalf("reconcile before=%d fixed=%d, want 2/2", before, fixed)
	}
	after, fixed2 := reconcileExtraVecs(db)
	if after != 0 || fixed2 != 0 {
		t.Fatalf("second reconcile after=%d fixed=%d, want 0/0", after, fixed2)
	}
	got := map[string]string{}
	_ = db.Query("SELECT source, coalesce(author_id,'') FROM extra_vecs", func(st *sqlite.Stmt) error {
		got[st.ColumnText(0)] = st.ColumnText(1)
		return nil
	})
	want := map[string]string{"tweet:111": "author_alice", "tweet:222": "999", "article:art1": "author_bob"}
	for k, v := range want {
		if got[k] != v {
			t.Fatalf("vec %s author_id=%q want %q (all=%v)", k, got[k], v, got)
		}
	}
}

func TestFlexIDUnmarshal(t *testing.T) {
	var p struct {
		Tweet struct {
			ID     flexID `json:"id"`
			Author struct {
				ID flexID `json:"id"`
			} `json:"author"`
		} `json:"tweet"`
	}
	if err := json.Unmarshal([]byte(`{"tweet":{"id":2128201775220228252,"author":{"id":"1453116713759772676"}}}`), &p); err != nil {
		t.Fatal(err)
	}
	if string(p.Tweet.ID) != "2128201775220228252" {
		t.Fatalf("numeric id = %q", p.Tweet.ID)
	}
	if string(p.Tweet.Author.ID) != "1453116713759772676" {
		t.Fatalf("string id = %q", p.Tweet.Author.ID)
	}
}

func TestFlexIDUnmarshalNull(t *testing.T) {
	var p struct {
		A flexID `json:"a"`
		B flexID `json:"b"`
	}
	if err := json.Unmarshal([]byte(`{"a":null,"b":"null"}`), &p); err != nil {
		t.Fatal(err)
	}
	if string(p.A) != "" || string(p.B) != "" {
		t.Fatalf("expected empty strings for null flexID, got a=%q b=%q", p.A, p.B)
	}
}

func TestEnrichIncompleteRecordsRunsAndSkips404(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3 unavailable: %v", err)
	}
	for _, stmt := range []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER, replies INTEGER, reposts INTEGER, thread_id TEXT, is_thread_root INTEGER, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, unread_media INTEGER, model_name TEXT, ai_class TEXT, ai_done_at TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, linked_tweet_id TEXT, author_id TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE TABLE fts (kind TEXT, ext_id TEXT, title TEXT, author TEXT, body TEXT)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, relevant_date TEXT, status TEXT, started_at TEXT, finished_at TEXT, counts TEXT, errors TEXT)`,
		`INSERT INTO watchlist VALUES ('coldemailchris')`,
		`INSERT INTO tweets(tweet_id, author_id, author_handle, clean_text, posted_ts, content_state, quote_tweet_id) VALUES ('tw_partial_404', '100', '@coldemailchris', 'short stub...', 1797000000, 'partial', 'quote_missing_404')`,
	} {
		if _, err := db.ExecArgs(stmt); err != nil {
			db.Close()
			t.Fatalf("setup %q: %v", stmt, err)
		}
	}
	db.Close()

	origFetch := fetchFxTweetFn
	fetchCalls := 0
	fetchFxTweetFn = func(tweetID string) (*fxTweet, int) {
		fetchCalls++
		return nil, 404
	}
	t.Cleanup(func() { fetchFxTweetFn = origFetch })

	// First run: 2 candidates (quote_missing_404 + tw_partial_404), both 404 -> persisted and runs row recorded.
	stats1, err := EnrichIncomplete(dir, 10)
	if err != nil {
		t.Fatalf("EnrichIncomplete run 1: %v", err)
	}
	if stats1["candidates"] != 2 || stats1["deleted_404"] != 2 || fetchCalls != 2 {
		t.Fatalf("run 1 unexpected stats=%v fetchCalls=%d", stats1, fetchCalls)
	}

	// Second run: both 404 candidates MUST be skipped (0 candidates, 0 fetches).
	fetchCalls = 0
	stats2, err := EnrichIncomplete(dir, 10)
	if err != nil {
		t.Fatalf("EnrichIncomplete run 2: %v", err)
	}
	if stats2["candidates"] != 0 || fetchCalls != 0 {
		t.Fatalf("run 2 should skip persisted 404s, got stats=%v fetchCalls=%d", stats2, fetchCalls)
	}

	chk, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatalf("reopen: %v", err)
	}
	defer chk.Close()
	var twState string
	_ = chk.Query("SELECT content_state FROM tweets WHERE tweet_id='tw_partial_404'", func(st *sqlite.Stmt) error {
		twState = st.ColumnText(0)
		return nil
	})
	if twState != "deleted_404" {
		t.Fatalf("tw_partial_404 content_state=%q want deleted_404", twState)
	}
	var runCount int64
	_ = chk.Query("SELECT COUNT(*) FROM runs WHERE trigger='enrich_incomplete' AND status='success'", func(st *sqlite.Stmt) error {
		runCount = st.ColumnInt64(0)
		return nil
	})
	if runCount != 2 {
		t.Fatalf("enrich_incomplete success runs=%d want 2", runCount)
	}
}
