package search

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestWave107BookmarkedKindGuardAndChannelVideoCounts(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()
	_ = db.Exec(`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT)`)
	_ = db.Exec(`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, url TEXT, published_at TEXT, published_ts INTEGER, transcript_status TEXT, transcript_error TEXT, content_kind TEXT, retry_after TEXT)`)
	_ = db.Exec(`CREATE TABLE transcripts (video_id TEXT, language TEXT, is_generated INTEGER, content_sha256 TEXT, fetched_at TEXT, content_state TEXT, model_name TEXT, text TEXT)`)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('UC1', 'Chan 1')`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('v1','UC1','T1','u1','2026-01-01',1,'complete','','video','')`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('v2','UC1','T2','u2','2026-01-02',2,'pending','','video','')`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('v3','UC1','T3','u3','2026-01-03',3,'failed','err','video','')`)

	eng := &Engine{DB: db, DataDir: dir}
	if _, err := eng.ManifestSearch(ManifestParams{Queries: []string{"cold email"}, Kind: "youtube", BookmarkedOnly: true}); err == nil || !strings.Contains(err.Error(), "bookmarked_only=true") {
		t.Fatalf("expected error for bookmarked_only=true + kind=youtube, got %v", err)
	}

	doc, ok := eng.GetChannelVideosHTTP("UC1", 1, 0)
	if !ok {
		t.Fatalf("expected channel found")
	}
	if doc["total"].(int64) != 3 || doc["stored_count"].(int64) != 1 || doc["pending_count"].(int64) != 1 || doc["attention_count"].(int64) != 1 {
		t.Fatalf("unexpected channel video counts: %+v", doc)
	}
}

func TestWave107MediaBase64ByteAccounting(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()
	EnsureMediaSchema(db)

	// Two 900-byte files -> each base64-encodes to 1200 bytes.
	// With maxTotalBytes=1800, raw accounting (900+900=1800) would allow both,
	// but base64 accounting (1200+1200=2400 > 1800) must stop after 1 block.
	f1 := filepath.Join(dir, "img1.png")
	f2 := filepath.Join(dir, "img2.png")
	_ = os.WriteFile(f1, make([]byte, 900), 0o644)
	_ = os.WriteFile(f2, make([]byte, 900), 0o644)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id,media_index,media_type,remote_url,local_path,mime_type,bytes) VALUES ('t1',0,'photo','https://example.invalid/img1.png',?,'image/png',900)`, f1)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id,media_index,media_type,remote_url,local_path,mime_type,bytes) VALUES ('t1',1,'photo','https://example.invalid/img2.png',?,'image/png',900)`, f2)

	eng := &Engine{DB: db, DataDir: dir}
	blocks := eng.CollectMediaBlocks([]string{"tweet:t1"}, 4, 1800)
	if len(blocks) != 1 {
		t.Fatalf("expected 1 block under 1800-byte base64 cap, got %d", len(blocks))
	}
}

func TestWave107NarrowNoVerbatimMarker(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()
	_ = db.Exec(`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, ai_summary TEXT, raw_text TEXT, clean_text TEXT)`)
	_ = db.Exec(`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT, author_id TEXT, date_ts INTEGER, vec BLOB)`)
	_ = db.Exec(`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT, ordinal INTEGER)`)
	eng := &Engine{DB: db, DataDir: dir}
	out, _ := eng.Narrow([]string{"tweet:missing123"}, "cold email")
	if strings.Contains(out, "desc [verbatim]:") {
		t.Fatalf("D-060 violation: narrow emitted desc [verbatim]: %s", out)
	}
	if !strings.Contains(out, "desc [metadata]:") {
		t.Fatalf("expected desc [metadata]: marker, got: %s", out)
	}
}
