package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// Wave 31: WeeklyPulse is a watchlist-gated executive digest — experts,
// articles, visuals, and videos from the curated archive only.
func TestWeeklyPulseSectionsAndClamps(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "pulse.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, clean_text TEXT, raw_text TEXT, posted_ts INTEGER, ai_class TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, title TEXT, author_handle TEXT, published_ts INTEGER)`,
		`CREATE TABLE tweet_media (tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT, remote_url TEXT, local_path TEXT, vision_summary TEXT, ocr_text TEXT, PRIMARY KEY (tweet_id, media_index))`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, duration_ms INTEGER, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, box_valid INTEGER DEFAULT 0, content_state TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	now := time.Now().Unix()
	recent := now - 86400
	old := now - 30*86400
	_, _ = db.ExecArgs("INSERT INTO watchlist(handle,last_seen_at) VALUES ('alice','2026-12-15T00:00:00Z')")
	tweets := []struct {
		id, handle, text, cls string
		ts                    int64
	}{
		{"t1", "@alice", "cold email deliverability tactic one", "keep", recent},
		{"t2", "@alice", "follow up sequence timing tactic two", "keep", recent - 3600},
		{"t3", "@alice", "buy my course promo", "ad", recent},
		{"t4", "@alice", "old post outside window", "keep", old},
		{"t5", "@garyvee", "stranger hype post", "keep", recent},
	}
	for _, tw := range tweets {
		_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,raw_text,posted_ts,ai_class) VALUES (?,?,?,?,?,?)",
			tw.id, tw.handle, tw.text, tw.text, tw.ts, tw.cls)
	}
	_, _ = db.ExecArgs("INSERT INTO articles(article_id,title,author_handle,published_ts) VALUES ('a1','How to warm domains','@alice',?)", recent)
	_, _ = db.ExecArgs("INSERT INTO articles(article_id,title,author_handle,published_ts) VALUES ('a2','Stranger article','@garyvee',?)", recent)
	_, _ = db.ExecArgs("INSERT INTO tweet_media(tweet_id,media_index,vision_summary,ocr_text) VALUES ('t1',0,'Revenue chart growing 40%','Revenue $10M')")
	_, _ = db.ExecArgs("INSERT INTO youtube_channels(channel_id,name,handle) VALUES ('ch1','The Channel','@chan')")
	_, _ = db.ExecArgs("INSERT INTO videos(video_id,channel_id,title,duration_ms,published_ts) VALUES ('v1','ch1','Cold Email Masterclass',3661000,?)", recent)
	_, _ = db.ExecArgs("INSERT INTO transcripts(video_id,language,is_generated,box_valid) VALUES ('v1','en',0,1)")
	_, _ = db.ExecArgs("INSERT INTO transcripts(video_id,language,is_generated,box_valid) VALUES ('v1','en',1,1)")
	_, _ = db.ExecArgs("INSERT INTO transcripts(video_id,language,is_generated,box_valid) VALUES ('v1','es',0,0)")

	eng := &Engine{DB: db, DataDir: dir}
	out := eng.WeeklyPulse(7, 10)

	for _, want := range []string{
		"Most Active Curated Experts",
		"@alice — 2 posts",
		"New X Articles",
		"How to warm domains",
		"article:a1",
		"Visual / Image Highlights",
		"tweet:t1",
		"Revenue chart growing 40%",
		"New YouTube Videos & Topic Boxes",
		"The Channel",
		"Cold Email Masterclass",
		"1:01:01",
		"2 topic boxes",
		"youtube:v1",
	} {
		if !strings.Contains(out, want) {
			t.Fatalf("WeeklyPulse missing %q\n---\n%s", want, out)
		}
	}
	for _, banned := range []string{"@garyvee", "Stranger article", "old post outside window", "buy my course promo"} {
		if strings.Contains(out, banned) {
			t.Fatalf("WeeklyPulse leaked %q (watchlist/window/ai_class gate broken)\n---\n%s", banned, out)
		}
	}

	// Clamps: defaults and ceilings surface in the header.
	if h := eng.WeeklyPulse(0, 0); !strings.Contains(h, "last 7 days") || !strings.Contains(h, "top 10/section") {
		t.Fatalf("defaults not applied: %s", strings.SplitN(h, "\n", 2)[0])
	}
	if h := eng.WeeklyPulse(999, 999); !strings.Contains(h, "last 90 days") || !strings.Contains(h, "top 30/section") {
		t.Fatalf("clamps not applied: %s", strings.SplitN(h, "\n", 2)[0])
	}
}
