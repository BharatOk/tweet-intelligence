package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestExpertDossierMergesAtPrefixHandles(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "dossier_at.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, clean_text TEXT, raw_text TEXT, ai_summary TEXT, ai_class TEXT, likes INTEGER, posted_ts INTEGER)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, title TEXT, text TEXT, raw_text TEXT, ai_summary TEXT, published_ts INTEGER)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER, duration_ms INTEGER)`,
		`CREATE TABLE transcripts (video_id TEXT, box_valid INTEGER)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureMediaSchema(db)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('MitchellKeller_')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('1','@MitchellKeller_','Mitchell Keller','Post 1','Post 1','Summary 1','keep',10,?)`, now-100)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('2','MitchellKeller_','Mitchell Keller','Post 2','Post 2','Summary 2','keep',20,?)`, now-200)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('3','mitchellkeller_','Mitchell Keller','Post 3','Post 3','Summary 3','keep',30,?)`, now-300)

	eng := &Engine{DB: db, DataDir: dir}
	out := eng.ExpertDossier("MitchellKeller_", 0, 10)
	if !strings.Contains(out, "Coverage: 3 X posts") {
		t.Fatalf("expected merged Coverage: 3 X posts, got:\n%s", out)
	}
}

func TestMediaStatsReportsUnregisteredTweets(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "media_stats.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, unread_media INTEGER, ai_class TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureMediaSchema(db)
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('ericnowoslawski')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('100','@ericnowoslawski',1,'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('101','ericnowoslawski',2,'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('102','stranger_handle',1,'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, remote_url, local_path, processed_at) VALUES ('100', 0, 'https://pbs.twimg.com/media/a.jpg', 'media/x/100_0.jpg', '2026-12-14T00:00:00Z')`)

	eng := &Engine{DB: db, DataDir: dir}
	st := eng.MediaStats()
	if st["unregistered_media_tweets"].(int64) != 1 {
		t.Fatalf("expected unregistered_media_tweets=1 (only watched tweet 101), got %+v", st)
	}
}

func TestSelectBalancedManifestPrefersXHalf(t *testing.T) {
	items := []*manifestRow{
		{Ref: "youtube:v1@box:1", Family: "youtube", Kind: "box", Rel: 1.0},
		{Ref: "youtube:v2@box:1", Family: "youtube", Kind: "box", Rel: 0.95},
		{Ref: "youtube:v3@box:1", Family: "youtube", Kind: "box", Rel: 0.90},
		{Ref: "youtube:v4@box:1", Family: "youtube", Kind: "box", Rel: 0.85},
		{Ref: "tweet:1", Family: "tweet", Kind: "tweet", Rel: 0.80},
		{Ref: "tweet:2", Family: "tweet", Kind: "tweet", Rel: 0.75},
		{Ref: "tweet:3", Family: "tweet", Kind: "tweet", Rel: 0.70},
		{Ref: "tweet:4", Family: "tweet", Kind: "tweet", Rel: 0.65},
	}
	got := selectBalancedManifest(items, 6)
	xCount, ytCount := 0, 0
	for _, it := range got {
		if it.Family == "youtube" {
			ytCount++
		} else {
			xCount++
		}
	}
	if xCount != 3 || ytCount != 3 {
		t.Fatalf("expected 3 X / 3 YT for k=6, got %d X / %d YT", xCount, ytCount)
	}
}
