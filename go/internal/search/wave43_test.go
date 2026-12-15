package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave43_WhatsNewTopicBoxesAndSignalPriority(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave43.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, posted_ts INTEGER,
			clean_text TEXT, ai_summary TEXT, ai_class TEXT, thread_id TEXT, content_state TEXT
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, coverage_state TEXT,
			updated_ts INTEGER, ai_summary TEXT, members TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, title TEXT, author_handle TEXT,
			published_ts INTEGER, ai_summary TEXT, content_state TEXT
		)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER)`,
		`CREATE TABLE transcripts (
			video_id TEXT, language TEXT, is_generated INTEGER, title TEXT,
			fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			t.Fatalf("schema %s: %v", s, err)
		}
	}

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailpro')`)
	// Newer pending X tweet should NOT crowd out boxed YouTube video
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_pend', 'coldemailpro', ?, ?, '', 'keep', '', 'complete')`,
		now-60, strings.Repeat("A", 160))
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1', 'LeadGen Lab', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_box', 'ch1', 'Cold Email Infrastructure 2026', ?)`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('vid_box', 'en', 0, 'Cold Email Infrastructure 2026', ?, 'complete', ?)`,
		now-3600, `[{"id":"b1","description":"DMARC alignment + dedicated warmup pools for 92% primary inbox","chunks":[0,1]}]`)

	eng := &Engine{DB: db}
	out := eng.WhatsNew(7, 3000)
	if !strings.Contains(out, "DMARC alignment + dedicated warmup pools") {
		t.Fatalf("expected WhatsNew to surface topic_boxes description, got:\n%s", out)
	}
	ytIdx := strings.Index(out, "youtube:vid_box")
	pendIdx := strings.Index(out, "tweet:tw_pend")
	if ytIdx < 0 || pendIdx < 0 || ytIdx > pendIdx {
		t.Fatalf("expected boxed YouTube video to rank ahead of pending X tweet (yt=%d, pend=%d):\n%s", ytIdx, pendIdx, out)
	}
}

func TestWave44_WhatsNewReservesYouTubeSlotsUnderHighXVolume(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave44.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, posted_ts INTEGER,
			clean_text TEXT, ai_summary TEXT, ai_class TEXT, thread_id TEXT, content_state TEXT
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, coverage_state TEXT,
			updated_ts INTEGER, ai_summary TEXT, members TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, title TEXT, author_handle TEXT,
			published_ts INTEGER, ai_summary TEXT, content_state TEXT
		)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER)`,
		`CREATE TABLE transcripts (
			video_id TEXT, language TEXT, is_generated INTEGER, title TEXT,
			fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			t.Fatalf("schema %s: %v", s, err)
		}
	}

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailpro')`)
	for i := 0; i < 60; i++ {
		_, _ = db.ExecArgs(`INSERT INTO tweets VALUES (?, 'coldemailpro', ?, ?, ?, 'keep', '', 'complete')`,
			"tw_hi_"+string(rune('a'+i%26))+string(rune('0'+i/26)), now-int64(i+1), strings.Repeat("B", 160), strings.Repeat("Detailed AI summary about cold email infrastructure and deliverability benchmarks. ", 3))
	}
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1', 'LeadGen Lab', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_reserved', 'ch1', 'Deliverability Deep Dive', ?)`, now-7200)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('vid_reserved', 'en', 0, 'Deliverability Deep Dive', ?, 'complete', ?)`,
		now-7200, `{"boxes":[{"id":"b1","description":"SPF DKIM DMARC warmup setup","chunks":[0]}]}`)

	eng := &Engine{DB: db}
	out := eng.WhatsNew(7, 1500)
	if !strings.Contains(out, "youtube:vid_reserved") || !strings.Contains(out, "SPF DKIM DMARC warmup setup") {
		t.Fatalf("expected WhatsNew to reserve YouTube slot despite 60 ready X posts, got:\n%s", out)
	}
}
