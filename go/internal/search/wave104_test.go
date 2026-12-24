package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave104ResearchBookmarkedAndD060Manifests(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()

	if err := db.Exec(`CREATE TABLE tweets (
		tweet_id TEXT PRIMARY KEY,
		url TEXT,
		author_handle TEXT,
		author_name TEXT,
		raw_text TEXT,
		clean_text TEXT,
		posted_at TEXT,
		posted_ts INTEGER,
		collected_at TEXT,
		ai_summary TEXT,
		is_bookmarked INTEGER DEFAULT 0,
		bookmarked_at TEXT
	)`); err != nil {
		t.Fatal(err)
	}

	now := time.Now().UTC()
	nowISO := now.Format(time.RFC3339)
	nowTS := now.Unix()
	oldTS := now.Add(-60 * 24 * time.Hour).Unix()

	if _, err := db.ExecArgs(`INSERT INTO tweets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`,
		"bm1", "https://x.com/alice/status/bm1", "alice", "Alice",
		"Cold email deliverability playbook with SPF DKIM DMARC", "Cold email deliverability playbook with SPF DKIM DMARC",
		nowISO, nowTS, nowISO, "", 1, nowISO); err != nil {
		t.Fatal(err)
	}
	if _, err := db.ExecArgs(`INSERT INTO tweets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`,
		"bm2", "https://x.com/bob/status/bm2", "bob", "Bob",
		"Old bookmark about cold email", "Old bookmark about cold email",
		now.Add(-60*24*time.Hour).Format(time.RFC3339), oldTS, nowISO, "Summary of old cold email bookmark", 1, nowISO); err != nil {
		t.Fatal(err)
	}
	if _, err := db.ExecArgs(`INSERT INTO tweets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`,
		"nonbm", "https://x.com/carol/status/nonbm", "carol", "Carol",
		"Cold email deliverability non-bookmarked", "Cold email deliverability non-bookmarked",
		nowISO, nowTS, nowISO, "Not bookmarked", 0, ""); err != nil {
		t.Fatal(err)
	}

	eng := &Engine{DB: db, DataDir: dir}

	// 1. ResearchBookmarked must work on real tweets schema (no created_at column) and honor days + is_bookmarked=1.
	res := eng.ResearchBookmarked([]string{"cold email deliverability"}, "", 7, 4000, 4)
	if len(res.Passages) != 1 {
		t.Fatalf("ResearchBookmarked(days=7) got %d passages, want 1", len(res.Passages))
	}
	if res.Passages[0].Ref != "tweet:bm1" {
		t.Fatalf("ResearchBookmarked got ref %q, want tweet:bm1", res.Passages[0].Ref)
	}

	// 2. D-060: bookmarkedManifestSearch must emit [undescribed] instead of verbatim clean_text when ai_summary is empty.
	man := eng.bookmarkedManifestSearch([]string{"cold email"}, "", 0, 10, 0, nil)
	if !strings.Contains(man, "[undescribed]") {
		t.Fatalf("bookmarkedManifestSearch missing [undescribed] for undescribed bookmark:\n%s", man)
	}
	if strings.Contains(man, "SPF DKIM DMARC") {
		t.Fatalf("D-060 violation: bookmarkedManifestSearch leaked verbatim clean_text:\n%s", man)
	}
}
