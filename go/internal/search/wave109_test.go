package search

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestWave109MediaBase64SingleImageCapAndLegacyOCRLabel(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()
	EnsureMediaSchema(db)
	_ = db.Exec(`CREATE TABLE linkedin_experts (handle TEXT PRIMARY KEY, enabled INTEGER)`)
	_ = db.Exec(`CREATE TABLE linkedin_posts (post_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, posted_at TEXT, fetched_at TEXT, text TEXT)`)
	_ = db.Exec(`CREATE TABLE linkedin_media (id INTEGER PRIMARY KEY, post_id TEXT, media_index INTEGER, media_type TEXT, url TEXT, local_path TEXT, vision_summary TEXT, downloaded_at TEXT, processed_at TEXT)`)
	_, _ = db.ExecArgs(`INSERT INTO linkedin_experts VALUES ('bob', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO linkedin_posts VALUES ('p1', 'bob', 'Bob', '2026-12-19', '2026-12-19', 'Post text')`)

	// 1. Single image between 3.375 MB and 4.5 MB raw encodes > 4.5 MB base64 and MUST be skipped.
	bigPath := filepath.Join(dir, "big.png")
	_ = os.WriteFile(bigPath, make([]byte, 3600000), 0o644)
	_, _ = db.ExecArgs(`INSERT INTO linkedin_media(id,post_id,media_index,media_type,url,local_path,vision_summary,downloaded_at,processed_at) VALUES (1,'p1',0,'image','https://img/big.png',?,'big summary','2026-12-19','2026-12-19')`, bigPath)

	eng := &Engine{DB: db, DataDir: dir}
	txt, blocks, err := eng.readLinkedInMedia("linkedin:p1", true)
	if err != nil {
		t.Fatalf("readLinkedInMedia err: %v", err)
	}
	if !strings.Contains(txt, "big summary") {
		t.Fatalf("expected vision summary in text, got %q", txt)
	}
	if len(blocks) != 0 {
		t.Fatalf("expected 0 blocks when single image base64 exceeds 4.5MB cap, got %d", len(blocks))
	}

	// 2. CollectMediaBlocks also enforces single-image base64 cap
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id,media_index,media_type,remote_url,local_path,mime_type,bytes,ocr_text) VALUES ('t_ocr',0,'photo','https://img/big.png',?,'image/png',3600000,'hello legacy ocr')`, bigPath)
	if got := eng.CollectMediaBlocks([]string{"tweet:t_ocr"}, 4, 4500000); len(got) != 0 {
		t.Fatalf("expected 0 blocks from CollectMediaBlocks for 3.6MB raw image under 4.5MB b64 cap, got %d", len(got))
	}

	// 3. formatTweetMediaSectionLabeled emits legacy_ocr_text: (never text:)
	sec := eng.formatTweetMediaSectionLabeled("t_ocr", "ATTACHED MEDIA")
	if !strings.Contains(sec, "legacy_ocr_text: hello legacy ocr") {
		t.Fatalf("expected legacy_ocr_text: label, got %q", sec)
	}
}

func TestWave109BookmarkedManifestClampsParams(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()
	_ = db.Exec(`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, posted_at TEXT, posted_ts INTEGER, ai_summary TEXT, clean_text TEXT, raw_text TEXT, is_bookmarked INTEGER)`)
	_ = db.Exec(`CREATE VIRTUAL TABLE fts USING fts5(ext_id, kind, text)`)
	eng := &Engine{DB: db, DataDir: dir}
	out := eng.bookmarkedManifestSearch([]string{"cold email"}, "", 0, 0, -5)
	if !strings.Contains(out, "bookmarked_only=true") {
		t.Fatalf("unexpected bookmarkedManifestSearch output: %q", out)
	}
}
