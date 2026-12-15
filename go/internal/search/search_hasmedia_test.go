package search

import (
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// Wave 33: manifest badges + HasMedia browse filter.
func badgesTestDB(t *testing.T) (*Engine, *sqlite.DB) {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "badges.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
		`CREATE TABLE tweet_media (tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT, remote_url TEXT, local_path TEXT, vision_summary TEXT, ocr_text TEXT, PRIMARY KEY (tweet_id, media_index))`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	now := time.Now().Unix()
	_, _ = db.ExecArgs("INSERT INTO watchlist(handle,last_seen_at) VALUES ('alice','2026-12-15T00:00:00Z')")
	seed := []struct {
		id, handle, quote string
	}{
		{"t1", "@alice", "p1"},
		{"t2", "@alice", ""},
		{"p1", "@strangerparent", ""},
	}
	for _, tw := range seed {
		var q any
		if tw.quote != "" {
			q = tw.quote
		}
		_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,raw_text,posted_at,posted_ts,content_state,quote_tweet_id) VALUES (?,?,?,?,?,?,'complete',?)",
			tw.id, tw.handle, "body "+tw.id, "body "+tw.id, "2026-12-14T00:00:00Z", now, q)
	}
	_, _ = db.ExecArgs("INSERT INTO tweet_media(tweet_id,media_index,local_path,vision_summary,ocr_text) VALUES ('t1',0,'media/x/t1_0.jpg','chart summary','')")
	_, _ = db.ExecArgs("INSERT INTO tweet_media(tweet_id,media_index,local_path,vision_summary,ocr_text) VALUES ('t1',1,'media/x/t1_1.jpg','','typed text')")
	_, _ = db.ExecArgs("INSERT INTO tweet_media(tweet_id,media_index,local_path,vision_summary,ocr_text) VALUES ('t2',0,'','remote only','')")
	return &Engine{DB: db, DataDir: dir}, db
}

func TestTweetBadges(t *testing.T) {
	eng, _ := badgesTestDB(t)
	badges := eng.tweetBadges([]string{"t1", "t2", "p1"})
	if badges["t1"] != "[img:2 vision]" {
		t.Fatalf("t1 badge=%q want [img:2 vision]", badges["t1"])
	}
	if _, ok := badges["t2"]; ok {
		t.Fatalf("t2 badge=%q want none (remote-only media)", badges["t2"])
	}
	if badges["p1"] != "[quote-parent]" {
		t.Fatalf("p1 badge=%q want [quote-parent]", badges["p1"])
	}
}

func TestEmptyBrowseHasMediaFilter(t *testing.T) {
	eng, _ := badgesTestDB(t)
	res, err := eng.SearchContent(SearchParams{Query: "", Kind: "tweet", Limit: 50, HasMedia: true})
	if err != nil {
		t.Fatalf("SearchContent err=%v", err)
	}
	if res.Total != 1 || len(res.Items) != 1 {
		t.Fatalf("has-media browse total=%d items=%d want 1/1 (res=%+v)", res.Total, len(res.Items), res)
	}
	if res.Items[0]["id"] != "t1" {
		t.Fatalf("has-media browse item=%v want t1", res.Items[0]["id"])
	}
	// Without the filter all 3 tweets browse.
	res2, err := eng.SearchContent(SearchParams{Query: "", Kind: "tweet", Limit: 50})
	if err != nil {
		t.Fatalf("SearchContent err=%v", err)
	}
	if res2.Total != 3 {
		t.Fatalf("plain browse total=%d want 3", res2.Total)
	}
}
