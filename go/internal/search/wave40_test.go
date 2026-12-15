package search

import (
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave40_MediaManifestHits_FTS5FastPath(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave40.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_id TEXT, author_handle TEXT, author_name TEXT,
			posted_ts INTEGER, clean_text TEXT, raw_text TEXT, ai_class TEXT
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT, media_index INTEGER, local_path TEXT,
			vision_summary TEXT, ocr_text TEXT, alt_text TEXT,
			PRIMARY KEY (tweet_id, media_index)
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			t.Fatalf("schema %s: %v", s, err)
		}
	}
	EnsureMediaSchema(db)

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailpro')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, author_name, posted_ts, clean_text, raw_text, ai_class) VALUES (?,?,?,?,?,?,?,?)`,
		"t_fts_1", "u1", "coldemailpro", "Cold Email Pro", now-3600, "Check this deliverability chart", "Check this deliverability chart", "story")
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, author_name, posted_ts, clean_text, raw_text, ai_class) VALUES (?,?,?,?,?,?,?,?)`,
		"t_stranger", "u2", "randomstranger", "Stranger", now-1800, "Check this deliverability chart", "Check this deliverability chart", "keep")
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, local_path, vision_summary, ocr_text, alt_text) VALUES (?,?,?,?,?,?)`,
		"t_fts_1", 0, "t_fts_1_0.jpg", "Bar chart showing Gmail primary inbox placement jumping from 42% to 91% after DMARC alignment", "", "")
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, local_path, vision_summary, ocr_text, alt_text) VALUES (?,?,?,?,?,?)`,
		"t_stranger", 0, "t_stranger_0.jpg", "Bar chart showing Gmail primary inbox placement jumping from 42% to 91% after DMARC alignment", "", "")

	SyncTweetMediaFTS(db, "t_fts_1", 0, "Bar chart showing Gmail primary inbox placement jumping from 42% to 91% after DMARC alignment", "", "")
	SyncTweetMediaFTS(db, "t_stranger", 0, "Bar chart showing Gmail primary inbox placement jumping from 42% to 91% after DMARC alignment", "", "")

	eng := &Engine{DB: db}
	hits := eng.mediaManifestHits("gmail primary inbox dmarc", "", 0, 5)
	if len(hits) != 1 {
		t.Fatalf("expected 1 watched hit via FTS5 fast path, got %d: %+v", len(hits), hits)
	}
	if hits[0].Ref != "tweet:t_fts_1" {
		t.Fatalf("expected tweet:t_fts_1, got %s", hits[0].Ref)
	}
}
