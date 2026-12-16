package search

import (
	"os"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

// Wave 30: SyncCloud must gate a polluted/stale cloud feed against the synced
// watchlist — ingesting watched authors + their quote-parents only, skipping
// unrelated strangers. An empty watchlist disables the gate entirely.
func syncGateTestDB(t *testing.T, dir string, watchlist []string) *sqlite.DB {
	t.Helper()
	db, err := sqlite.Open(filepath.Join(dir, "gate.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, preview_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, relevant_date TEXT, status TEXT, started_at TEXT, finished_at TEXT, coverage TEXT, errors TEXT, counts TEXT, stop_reason TEXT, retry_after TEXT)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	for _, h := range watchlist {
		_, _ = db.ExecArgs("INSERT INTO watchlist(handle,last_seen_at) VALUES (?,?)", h, "2026-12-15T00:00:00Z")
	}
	return db
}

const syncGateFeed = `{"records":[
 {"kind":"tweet","tweet_id":"1001","author_handle":"@alice","author_name":"Alice","clean_text":"watched post with a quote","posted_at":"2026-12-10T10:00:00Z","quote_tweet_id":"2002","content_state":"complete"},
 {"kind":"tweet","tweet_id":"2002","author_handle":"@strangerparent","author_name":"Parent","clean_text":"parent context tweet","posted_at":"2026-12-10T09:00:00Z","content_state":"complete"},
 {"kind":"tweet","tweet_id":"3003","author_handle":"@garyvee","author_name":"Gary","clean_text":"unrelated stranger post","posted_at":"2026-12-10T11:00:00Z","content_state":"complete"},
 {"kind":"article","article_id":"4004","author_handle":"@garyvee","author_name":"Gary","text":"stranger article body text","published_at":"2026-12-10T11:00:00Z","content_state":"complete"},
 {"kind":"article","article_id":"5005","author_handle":"@alice","author_name":"Alice","text":"alice article body text","published_at":"2026-12-10T11:00:00Z","content_state":"complete"}
]}`

func runSyncGateFeed(t *testing.T, watchlist []string) (*Engine, *sqlite.DB, map[string]any) {
	t.Helper()
	dir := t.TempDir()
	db := syncGateTestDB(t, dir, watchlist)
	feedPath := filepath.Join(dir, "feed.json")
	if err := os.WriteFile(feedPath, []byte(syncGateFeed), 0o644); err != nil {
		t.Fatal(err)
	}
	eng := &Engine{DB: db, DataDir: dir}
	res, err := eng.SyncCloud("", feedPath)
	if err != nil {
		t.Fatalf("SyncCloud err=%v", err)
	}
	return eng, db, res
}

func hasTweet(t *testing.T, db *sqlite.DB, id string) bool {
	t.Helper()
	found := false
	_ = db.Query("SELECT 1 FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error { found = true; return nil }, id)
	return found
}

func hasArticle(t *testing.T, db *sqlite.DB, id string) bool {
	t.Helper()
	found := false
	_ = db.Query("SELECT 1 FROM articles WHERE article_id=?", func(st *sqlite.Stmt) error { found = true; return nil }, id)
	return found
}

func TestSyncCloudWatchlistGate(t *testing.T) {
	_, db, res := runSyncGateFeed(t, []string{"alice"})
	if !hasTweet(t, db, "1001") {
		t.Fatalf("watched tweet 1001 not ingested")
	}
	if !hasTweet(t, db, "2002") {
		t.Fatalf("quote-parent tweet 2002 not ingested")
	}
	if hasTweet(t, db, "3003") {
		t.Fatalf("stranger tweet 3003 ingested despite watchlist gate")
	}
	if !hasArticle(t, db, "5005") {
		t.Fatalf("watched article 5005 not ingested")
	}
	if hasArticle(t, db, "4004") {
		t.Fatalf("stranger article 4004 ingested despite watchlist gate")
	}
	if got := res["skipped_non_watchlist"]; got != 2 {
		t.Fatalf("skipped_non_watchlist=%v want 2 (res=%v)", got, res)
	}
	if got := res["fetched"]; got != 5 {
		t.Fatalf("fetched=%v want 5 (pre-gate feed count)", got)
	}
}

func TestSyncCloudEmptyWatchlistDisablesGate(t *testing.T) {
	_, db, res := runSyncGateFeed(t, nil)
	for _, id := range []string{"1001", "2002", "3003"} {
		if !hasTweet(t, db, id) {
			t.Fatalf("tweet %s not ingested with empty watchlist", id)
		}
	}
	for _, id := range []string{"4004", "5005"} {
		if !hasArticle(t, db, id) {
			t.Fatalf("article %s not ingested with empty watchlist", id)
		}
	}
	if got := res["skipped_non_watchlist"]; got != 0 {
		t.Fatalf("skipped_non_watchlist=%v want 0 with empty watchlist", got)
	}
}
