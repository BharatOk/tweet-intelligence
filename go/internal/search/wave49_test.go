package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave49_WhatsNewIncludesLateDiscoveredBoxedVideo(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave49.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, posted_ts INTEGER,
			clean_text TEXT, raw_text TEXT, url TEXT, author_name TEXT,
			ai_summary TEXT, ai_class TEXT, thread_id TEXT, content_state TEXT
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, coverage_state TEXT,
			updated_ts INTEGER, ai_summary TEXT, members TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, title TEXT, url TEXT, author_handle TEXT, author_name TEXT,
			published_ts INTEGER, ai_summary TEXT, text TEXT, raw_text TEXT, content_state TEXT
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT, vision_summary TEXT, local_path TEXT
		)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE transcripts (
			video_id TEXT, language TEXT, is_generated INTEGER, title TEXT, text TEXT,
			fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT, box_valid INTEGER DEFAULT 0
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			t.Fatalf("schema %s: %v", s, err)
		}
	}

	now := time.Now().Unix()
	// Published 10 days ago (outside 7d published window) but fetched & boxed 2 hours ago.
	pubTS := now - 10*86400
	fetchTS := now - 7200
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1', 'LeadGen Lab', '@leadgenlab', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('WQ9tr7A_ZKY', 'ch1', 'https://youtu.be/WQ9tr7A_ZKY', 'Late Discovered Outbound Playbook', ?, 'complete')`, pubTS)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('WQ9tr7A_ZKY', 'en', 0, 'Late Discovered Outbound Playbook', 'Cold email deliverability playbook', ?, 'complete', ?, 1)`,
		fetchTS, `{"boxes":[{"id":"b1","description":"Inbox placement diagnostics and warmup cadence","chunks":[0]}]}`)

	eng := &Engine{DB: db}
	out := eng.WhatsNew(7, 3000)
	if !strings.Contains(out, "youtube:WQ9tr7A_ZKY") {
		t.Fatalf("expected WhatsNew(7) to include late-discovered boxed video WQ9tr7A_ZKY, got:\n%s", out)
	}
	if !strings.Contains(out, "Inbox placement diagnostics and warmup cadence") {
		t.Fatalf("expected WhatsNew(7) to surface topic box summary, got:\n%s", out)
	}

	briefTxt, _, _ := eng.BriefBundle(24)
	if !strings.Contains(briefTxt, "WQ9tr7A_ZKY") {
		t.Fatalf("expected BriefBundle(24) to include recently fetched video WQ9tr7A_ZKY, got:\n%s", briefTxt)
	}
}
