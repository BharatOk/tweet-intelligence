package search

import (
	"os"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestWave80SyncLinkedInFeedExpertHandleAndRepair(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w80_li.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	EnsureWave72Schema(db)
	eng := &Engine{DB: db, DataDir: dir}

	// Pre-seed a broken row with empty author_handle (simulating pre-Wave-80 cloud sync).
	_, err = db.ExecArgs("INSERT INTO linkedin_posts(post_id, author_handle, author_name, post_url, text, posted_at, likes, comments, reposts, media_count, fetched_at) VALUES (?, ?, ?, ?, ?, ?, 10, 1, 0, 0, ?)", "li_w80_repair", "", "Nick Abraham", "https://www.linkedin.com/feed/update/urn:li:activity:8001/", "Pre-existing post missing author_handle for cold email deliverability.", "2026-12-18T10:00:00Z", "2026-12-18T10:05:00Z")
	if err != nil {
		t.Fatalf("seed broken linkedin_posts row: %v", err)
	}

	// Feed emits expert_handle and expert_slug without author_handle or handle.
	feedPath := filepath.Join(dir, "linkedin_feed.json")
	feedJSON := `{"records":[{"post_id":"li_w80_repair","expert_handle":"nick-abraham","author_name":"Nick Abraham","post_url":"https://www.linkedin.com/feed/update/urn:li:activity:8001/","text":"Pre-existing post missing author_handle for cold email deliverability with full teardown.","posted_at":"2026-12-18T10:00:00Z","likes":55,"comments":6,"reposts":2},{"post_id":"li_w80_slug","expert_slug":"outboundphd","author_name":"Outbound PhD","post_url":"https://www.linkedin.com/feed/update/urn:li:activity:8002/","text":"Outbound PhD Clay enrichment waterfall and inbox rotation guide.","posted_at":"2026-12-18T11:00:00Z","likes":88,"comments":9,"reposts":4}]}`
	if err := os.WriteFile(feedPath, []byte(feedJSON), 0o644); err != nil {
		t.Fatalf("write fixture: %v", err)
	}

	st := eng.SyncLinkedInFeed("", feedPath)
	if st["saved"] != 2 {
		t.Fatalf("expected saved=2, got %+v", st)
	}

	// Verify repaired row and newly inserted expert_slug row both populated author_handle.
	var hRepair, hSlug string
	_ = db.Query("SELECT author_handle FROM linkedin_posts WHERE post_id = ?", func(row *sqlite.Stmt) error { hRepair = row.ColumnText(0); return nil }, "li_w80_repair")
	_ = db.Query("SELECT author_handle FROM linkedin_posts WHERE post_id = ?", func(row *sqlite.Stmt) error { hSlug = row.ColumnText(0); return nil }, "li_w80_slug")
	if hRepair != "nick-abraham" {
		t.Fatalf("expected repaired author_handle=nick-abraham, got %q", hRepair)
	}
	if hSlug != "outboundphd" {
		t.Fatalf("expected expert_slug author_handle=outboundphd, got %q", hSlug)
	}

	// Verify empty incoming author_handle does not clobber an existing non-empty author_handle.
	okUp, _ := UpsertLinkedInPost(db, LinkedInPost{PostID: "li_w80_repair", AuthorHandle: "", Text: "Pre-existing post missing author_handle for cold email deliverability with full teardown."})
	if !okUp {
		t.Fatalf("UpsertLinkedInPost returned false")
	}
	var hPreserved string
	_ = db.Query("SELECT author_handle FROM linkedin_posts WHERE post_id = ?", func(row *sqlite.Stmt) error { hPreserved = row.ColumnText(0); return nil }, "li_w80_repair")
	if hPreserved != "nick-abraham" {
		t.Fatalf("empty incoming author_handle clobbered existing handle: got %q", hPreserved)
	}

	// Verify posts are discoverable via linkedin_posts JOIN linkedin_experts.
	nickPosts, nickTotal := eng.ListLinkedInPosts("nick-abraham", "", 20, 0)
	if nickTotal != 1 || len(nickPosts) != 1 || nickPosts[0].PostID != "li_w80_repair" {
		t.Fatalf("expected 1 nick-abraham post via expert join, got total=%d posts=%+v", nickTotal, nickPosts)
	}
	phdPosts, phdTotal := eng.ListLinkedInPosts("outboundphd", "waterfall", 20, 0)
	if phdTotal != 1 || len(phdPosts) != 1 || phdPosts[0].PostID != "li_w80_slug" {
		t.Fatalf("expected 1 outboundphd post via expert join, got total=%d posts=%+v", phdTotal, phdPosts)
	}
}
