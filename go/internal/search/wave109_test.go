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

	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id,media_index,media_type,remote_url,local_path,mime_type,bytes,ocr_text) VALUES ('t_ocr',0,'photo','https://img/big.png',?,'image/png',3600000,'hello legacy ocr')`, bigPath)
	if got := eng.CollectMediaBlocks([]string{"tweet:t_ocr"}, 4, 4500000); len(got) != 0 {
		t.Fatalf("expected 0 blocks from CollectMediaBlocks for 3.6MB raw tweet image under 4.5MB b64 cap, got %d", len(got))
	}
	if got := eng.CollectMediaBlocks([]string{"linkedin:p1"}, 4, 4500000); len(got) != 0 {
		t.Fatalf("expected 0 blocks from CollectMediaBlocks for 3.6MB raw LinkedIn image under 4.5MB b64 cap, got %d", len(got))
	}

	sec := eng.formatTweetMediaSectionLabeled("t_ocr", "ATTACHED MEDIA")
	if !strings.Contains(sec, "legacy_ocr_text: hello legacy ocr") {
		t.Fatalf("expected legacy_ocr_text: label, got %q", sec)
	}
}

func newWave110BookmarkedTestEngine(t *testing.T) (*Engine, *sqlite.DB) {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { _ = db.Close() })
	EnsureMediaSchema(db)
	_ = db.Exec(`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0, is_bookmarked INTEGER, bookmarked_at TEXT)`)
	_ = db.Exec(`CREATE VIRTUAL TABLE fts USING fts5(ext_id, kind, text)`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, author_name, url, posted_at, posted_ts, collected_at, ai_summary, clean_text, raw_text, is_bookmarked, bookmarked_at) VALUES ('bm1','alice','Alice','https://x.com/alice/status/bm1','2026-12-19',1797638400,'2026-12-19','Cold email deliverability playbook','Cold email deliverability tips','Cold email deliverability tips',1,'2026-12-19')`)
	_, _ = db.ExecArgs(`INSERT INTO fts VALUES ('bm1','tweet','Cold email deliverability tips')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id,media_index,media_type,remote_url,vision_summary) VALUES ('bm1',0,'photo','https://img/bm1.png','DMARC chart showing 99% inbox rate')`)
	return &Engine{DB: db, DataDir: dir}, db
}

func TestWave109BookmarkedManifestClampsParams(t *testing.T) {
	eng, _ := newWave110BookmarkedTestEngine(t)
	out := eng.bookmarkedManifestSearch([]string{"cold email"}, "", 0, 0, -5, nil)
	if !strings.Contains(out, "bookmarked_only=true") || !strings.Contains(out, "tweet:bm1") {
		t.Fatalf("expected bookmarkedManifestSearch to clamp params and return tweet:bm1, got %q", out)
	}
}

func TestWave110ResearchBookmarkedEVisionSummary(t *testing.T) {
	eng, _ := newWave110BookmarkedTestEngine(t)
	res, rerr := eng.ResearchBookmarkedE([]string{"cold email"}, "", 0, 4000, 4, true)
	if rerr != nil || res == nil || len(res.Passages) == 0 {
		t.Fatalf("expected ResearchBookmarkedE passage, err=%v", rerr)
	}
	if !strings.Contains(res.Passages[0].Text, "DMARC chart showing 99% inbox rate") {
		t.Fatalf("expected attached media vision summary in ResearchBookmarkedE passage, got %q", res.Passages[0].Text)
	}
}

func TestWave110BuildManifestItemYouTubeSegmentProv(t *testing.T) {
	eng, _ := newWave110BookmarkedTestEngine(t)
	seg := eng.buildManifestItem(
		"video:vid123",
		1,
		&ChunkRow{GID: 1, Kind: "segment", Author: "YTChan", Title: "Cold Email Video", StartMS: 1000, EndMS: 5000, Text: "verbatim transcript"},
		nil, nil, nil,
		map[string]*videoSide{"vid123": {title: "Cold Email Video"}},
	)
	if seg == nil || seg.Prov != "metadata" {
		t.Fatalf("expected YouTube segment fallback Prov='metadata', got %#v", seg)
	}
}

func TestWave111LinkedInContentStateReadAndConflictSafety(t *testing.T) {
	eng, db := newWave110BookmarkedTestEngine(t)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`INSERT OR IGNORE INTO linkedin_experts(handle, profile_url, display_name, enabled) VALUES ('nick-abraham', 'https://www.linkedin.com/in/nick-abraham/', 'Nick Abraham', 1)`)
	ok, _ := UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "li_state_1",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Verified full LinkedIn post text that is much longer than a partial stub",
		ContentState: "complete",
	})
	if !ok {
		t.Fatalf("expected initial UpsertLinkedInPost to succeed")
	}
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "li_state_1",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Short stub",
		ContentState: "partial",
	})
	posts, total := eng.ListLinkedInPosts("nick-abraham", "", 10, 0)
	if total != 1 || len(posts) != 1 {
		t.Fatalf("expected 1 LinkedIn post, got total=%d len=%d", total, len(posts))
	}
	if posts[0].ContentState != "complete" {
		t.Fatalf("expected ListLinkedInPosts to populate ContentState='complete' without downgrade, got %q", posts[0].ContentState)
	}
}
