package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// Wave 92A: Bharat's explicit bookmark is authoritative - ad/story bookmarks must
// appear in every bookmarked_only surface (search browse, manifest, whats_new).
func TestWave92ABookmarkedAdStoryVisibleWhenBookmarkedOnly(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN posted_at TEXT`)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN author_id TEXT`)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN unread_media INTEGER DEFAULT 0`)
	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('expert1')`)
	for _, row := range []struct{ id, cls string }{
		{"bm_ad", "ad"}, {"bm_story", "story"}, {"bm_keep", "keep"},
	} {
		_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_id, author_handle, author_name, posted_ts, posted_at, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, is_bookmarked, bookmarked_at)
			VALUES (?, ?, 'x:e1', '@expert1', 'Expert 1', ?, ?, 'complete', 'Bookmarked cold email insight', 'Bookmarked cold email insight', 'Bookmarked cold email insight', ?, '', 1, ?)`,
			row.id, "https://x.com/expert1/status/"+row.id, now-60, nowISO, row.cls, nowISO)
	}
	eng := &Engine{DB: db}

	// research.go: bookmarkedManifestSearch
	man, err := eng.ManifestSearch(ManifestParams{Queries: []string{"cold email"}, BookmarkedOnly: true, RowsPerQuery: 10})
	if err != nil {
		t.Fatalf("ManifestSearch(bookmarked) error: %v", err)
	}
	for _, id := range []string{"bm_ad", "bm_story", "bm_keep"} {
		if !strings.Contains(man, "tweet:"+id) {
			t.Fatalf("ManifestSearch(bookmarked) hid %s:\n%s", id, man)
		}
	}

	// tools.go: WhatsNewFiltered(bookmarkedOnly=true)
	wn := eng.WhatsNewFiltered(7, 4000, true)
	for _, id := range []string{"bm_ad", "bm_story", "bm_keep"} {
		if !strings.Contains(wn, id) {
			t.Fatalf("WhatsNewFiltered(bookmarked) hid %s:\n%s", id, wn)
		}
	}

	// engine.go: emptyQueryBrowseMulti via SearchContent
	res, err := eng.SearchContent(SearchParams{BookmarkedOnly: true, Limit: 10})
	if err != nil {
		t.Fatalf("SearchContent(bookmarked) error: %v", err)
	}
	if res.Total != 3 || len(res.Items) != 3 {
		t.Fatalf("SearchContent(bookmarked) expected 3 bookmarked items, got total=%d items=%d", res.Total, len(res.Items))
	}
}

// Wave 92A: the resolveAuthor preload must never map a shared handle to youtube:*.
func TestWave92AAuthorCacheSkipsYouTubeRows(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w92a_author.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	if err := db.Exec(`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`); err != nil {
		t.Fatalf("schema: %v", err)
	}
	_, _ = db.ExecArgs(`INSERT INTO authors(author_id, platform, handle, name, aliases, first_seen_at) VALUES ('youtube:UC_shared', 'youtube', 'sharedhandle', 'Shared Channel', '[]', '2026-12-01T00:00:00Z')`)
	eng := &Engine{DB: db}
	cache := eng.loadAuthorCache()
	if ca, ok := cache["sharedhandle"]; ok {
		t.Fatalf("YouTube row leaked into author cache: %+v", ca)
	}
	_, _ = db.ExecArgs(`INSERT INTO authors(author_id, platform, handle, name, aliases, first_seen_at) VALUES ('x:42', 'x', 'sharedhandle', 'Shared Person', '[]', '2026-12-02T00:00:00Z')`)
	cache2 := eng.loadAuthorCache()
	ca, ok := cache2["sharedhandle"]
	if !ok || ca.id != "x:42" {
		t.Fatalf("expected shared handle to resolve to x:42, got %+v (ok=%v)", ca, ok)
	}
}
