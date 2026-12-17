package search

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave68ResolveAuthorCrossPlatformMultiID(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "cross.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, preview_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, handle TEXT, name TEXT, rss_url TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_at TEXT, published_ts INTEGER, discovered_at TEXT, transcript_status TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, title TEXT, text TEXT, fetched_at TEXT, fetched_ts INTEGER, content_state TEXT, model_name TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	_, _ = db.ExecArgs(`INSERT INTO authors(author_id,platform,handle,name,aliases) VALUES ('x_taylor','x','@tayloraharen','Taylor Haren','[]')`)
	_, _ = db.ExecArgs(`INSERT INTO authors(author_id,platform,handle,name,aliases) VALUES ('youtube:UC_taylor','youtube','@tayloraharen','Taylor Haren','[]')`)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id,author_id,handle,name,enabled) VALUES ('UC_taylor','youtube:UC_taylor','@tayloraharen','Taylor Haren',1)`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id,url,author_id,author_handle,author_name,clean_text,posted_at,posted_ts,content_state) VALUES ('tw_t1','https://x.com/tayloraharen/status/1','x_taylor','@tayloraharen','Taylor Haren','Cold email deliverability playbook','2026-12-15T10:00:00Z',1765792800,'complete')`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id,channel_id,url,title,published_at,published_ts,transcript_status) VALUES ('vid_t1','UC_taylor','https://youtu.be/vid_t1','Cold Email Clay Guide','2026-12-14T10:00:00Z',1765706400,'complete')`)
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id,language,is_generated,title,text,content_state) VALUES ('vid_t1','en',0,'Cold Email Clay Guide','Full YouTube transcript on cold email','complete')`)

	eng := &Engine{DB: db, DataDir: dir}
	ar := eng.ResolveAuthorFilter("Taylor Haren")
	if ar.Ambiguous {
		t.Fatalf("expected non-ambiguous cross-platform match, got ambiguous: %v", ar.Candidates)
	}
	if ar.AuthorID == "" {
		t.Fatalf("expected non-empty AuthorID")
	}
	gotIDs := append([]string(nil), ar.AuthorIDs...)
	sort.Strings(gotIDs)
	if len(gotIDs) != 2 || gotIDs[0] != "x_taylor" || gotIDs[1] != "youtube:UC_taylor" {
		t.Fatalf("AuthorIDs=%v want [x_taylor youtube:UC_taylor]", gotIDs)
	}

	// Empty-query browse with Author="Taylor Haren" must return BOTH X tweet and YouTube video.
	res, err := eng.SearchContent(SearchParams{Author: "Taylor Haren", Limit: 10})
	if err != nil {
		t.Fatalf("SearchContent: %v", err)
	}
	if res.Total != 2 || len(res.Items) != 2 {
		t.Fatalf("expected 2 cross-platform items (tweet + youtube), got total=%d len=%d", res.Total, len(res.Items))
	}
	kinds := map[string]bool{}
	for _, it := range res.Items {
		kinds[it["kind"].(string)] = true
	}
	if !kinds["tweet"] || !kinds["youtube"] {
		t.Fatalf("expected both tweet and youtube kinds, got %v", kinds)
	}
}

func TestWave68SyncCloudDegradedCollectorStatus(t *testing.T) {
	dir := t.TempDir()
	db := syncGateTestDB(t, dir, []string{"alice"})
	feed := `{"collector_status":"degraded","zero_discovery_handles":["@alice"],"errors":[{"handle":"@alice","error":"rate_limited"}],"records":[{"kind":"tweet","tweet_id":"9001","author_handle":"@alice","author_name":"Alice","clean_text":"degraded collector test","posted_at":"2026-12-16T10:00:00Z","content_state":"complete"}]}`
	feedPath := filepath.Join(dir, "feed.json")
	if err := os.WriteFile(feedPath, []byte(feed), 0o644); err != nil {
		t.Fatal(err)
	}
	eng := &Engine{DB: db, DataDir: dir}
	res, err := eng.SyncCloud("", feedPath)
	if err != nil {
		t.Fatalf("SyncCloud err=%v", err)
	}
	if res["collector_status"] != "degraded" {
		t.Fatalf("collector_status=%v want degraded", res["collector_status"])
	}

	var status, countsRaw, errsRaw string
	_ = db.Query(`SELECT COALESCE(status,''), COALESCE(counts,''), COALESCE(errors,'') FROM runs WHERE trigger='cloud_sync' ORDER BY started_at DESC LIMIT 1`,
		func(st *sqlite.Stmt) error {
			status, countsRaw, errsRaw = st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)
			return nil
		})
	if status != "partial" {
		t.Fatalf("cloud_sync run status=%q want partial", status)
	}
	if !strings.Contains(errsRaw, "rate_limited") {
		t.Fatalf("cloud_sync run errors=%q want rate_limited", errsRaw)
	}
	var cm map[string]any
	if err := json.Unmarshal([]byte(countsRaw), &cm); err != nil {
		t.Fatalf("unmarshal counts: %v", err)
	}
	if cm["collector_status"] != "degraded" {
		t.Fatalf("counts.collector_status=%v want degraded", cm["collector_status"])
	}
}

func TestWave68_1_NoDeadlockOnYTTitleExtraVecs(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "deadlock.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, preview_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, handle TEXT, name TEXT, rss_url TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_at TEXT, published_ts INTEGER, discovered_at TEXT, transcript_status TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, title TEXT, text TEXT, fetched_at TEXT, fetched_ts INTEGER, content_state TEXT, model_name TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	eng := &Engine{DB: db, DataDir: dir}
	_, _ = eng.DB.ExecArgs(`INSERT OR REPLACE INTO youtube_channels(channel_id, author_id, handle, name, enabled) VALUES ('UC_DL', 'yt_dl', '@dlchan', 'DL Chan', 1)`)
	_, _ = eng.DB.ExecArgs(`INSERT OR REPLACE INTO videos(video_id, channel_id, title, url, published_ts, transcript_status) VALUES ('GrUOsnuAFXI', 'UC_DL', 'Deadlock Free Video', 'https://youtu.be/GrUOsnuAFXI', 1765900000, 'complete')`)
	_, _ = eng.DB.ExecArgs(`INSERT OR REPLACE INTO transcripts(video_id, language, is_generated, title, text, content_state) VALUES ('GrUOsnuAFXI', 'en', 1, 'Deadlock Free Video', 'Deadlock free transcript text', 'complete')`)
	_, _ = eng.DB.ExecArgs(`INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('youtube:GrUOsnuAFXI:en:true#0', 'youtube', 'yt_dl', 1765900000, ?)`, make([]byte, 384*4))

	done := make(chan struct{})
	go func() {
		defer close(done)
		_, _ = eng.ManifestSearch(ManifestParams{Queries: []string{"GrUOsnuAFXI"}, RowsPerQuery: 5})
		_, _ = eng.Research(ResearchParams{Queries: []string{"GrUOsnuAFXI"}, MaxTokens: 2000})
	}()
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("deadlock detected in ManifestSearch/Research YT title lookup")
	}
}
