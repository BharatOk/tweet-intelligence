package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave73LinkedInExpertsCountsStatusAndToggle(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w73_li.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	EnsureWave72Schema(db)

	eng := &Engine{DB: db, DataDir: dir}
	_, err = eng.UpsertLinkedInExpert("https://www.linkedin.com/in/nick-abraham/", "Nick Abraham")
	if err != nil {
		t.Fatalf("upsert expert: %v", err)
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	ok, mCnt := UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:73001",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:73001/",
		Text:         "Cold email deliverability playbook: rotate domains every 30 days and cap volume.",
		PostedAt:     nowISO,
		Likes:        120,
		Comments:     18,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/test1.jpg"},
			{MediaIndex: 1, MediaType: "image", URL: "https://media.licdn.com/test2.jpg"},
		},
	})
	if !ok || mCnt != 2 {
		t.Fatalf("UpsertLinkedInPost ok=%v mCnt=%d", ok, mCnt)
	}

	experts := eng.ListLinkedInExperts()
	found := false
	for _, ex := range experts {
		if ex.Handle == "nick-abraham" {
			found = true
			if ex.PostCount != 1 || ex.MediaCount != 2 {
				t.Fatalf("expected post_count=1 media_count=2, got %+v", ex)
			}
		}
	}
	if !found {
		t.Fatalf("nick-abraham not found in ListLinkedInExperts: %+v", experts)
	}

	st := eng.LinkedInStatus()
	if st["post_count"] != int64(1) || st["media_count"] != int64(2) || st["pending_media"] != int64(2) {
		t.Fatalf("unexpected LinkedInStatus: %+v", st)
	}

	rec, exists, err := eng.SetLinkedInExpertEnabled("nick-abraham", false)
	if err != nil || !exists || rec.Enabled {
		t.Fatalf("SetLinkedInExpertEnabled(false) failed: rec=%+v exists=%v err=%v", rec, exists, err)
	}
}

func TestWave73LinkedInMCPAndPull(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:73002",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:73002/",
		Text:         "Clay enrichment waterfall for enterprise cold email deliverability.",
		PostedAt:     nowISO,
		Likes:        88,
	})
	eng := &Engine{DB: db}

	// 1. kind="linkedin" ManifestSearch
	man, err := eng.ManifestSearch(ManifestParams{Queries: []string{"deliverability"}, Kind: "linkedin", RowsPerQuery: 5})
	if err != nil || !strings.Contains(man, "linkedin:urn:li:activity:73002") {
		t.Fatalf("ManifestSearch(kind=linkedin) failed: err=%v out=%s", err, man)
	}
	// 2. Pull linkedin:<post_id>
	pulled, err := eng.Pull([]string{"linkedin:urn:li:activity:73002"}, 4000)
	if err != nil || !strings.Contains(pulled, "Clay enrichment waterfall") || !strings.Contains(pulled, "LinkedIn") {
		t.Fatalf("Pull(linkedin:...) failed: err=%v out=%s", err, pulled)
	}
	// 3. ListExperts includes [LinkedIn]
	expTxt := eng.ListExperts(20)
	if !strings.Contains(expTxt, "[LinkedIn]") || !strings.Contains(expTxt, "nick-abraham") {
		t.Fatalf("ListExperts missing [LinkedIn]:\n%s", expTxt)
	}
	// 4. WhatsNew & DailyBrief include recent LinkedIn post
	wn := eng.WhatsNew(7, 3000)
	if !strings.Contains(wn, "linkedin:urn:li:activity:73002") {
		t.Fatalf("WhatsNew missing LinkedIn post:\n%s", wn)
	}
	br := eng.DailyBrief(24)
	if !strings.Contains(br, "LINKEDIN") || !strings.Contains(br, "linkedin:urn:li:activity:73002") {
		t.Fatalf("DailyBrief missing LinkedIn post:\n%s", br)
	}
}

func TestWave73BookmarksMCPAndWhatsNew(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN posted_at TEXT`)
	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_only')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, is_bookmarked, bookmarked_at)
		VALUES ('bm_7301', 'https://x.com/stranger/status/7301', '@stranger', 'Stranger', ?, 'complete', 'Saved cold email sequence benchmark', 'Saved cold email sequence benchmark with 4.2% reply rate', 'Saved cold email sequence benchmark with 4.2% reply rate', 'keep', '', 1, ?)`,
		now-60, nowISO)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, is_bookmarked)
		VALUES ('non_bm_7302', 'https://x.com/watched_only/status/7302', '@watched_only', 'Watched', ?, 'complete', 'Regular watched tweet', 'Regular watched tweet without bookmark', 'Regular watched tweet without bookmark', 'keep', '', 0)`,
		now-30)

	eng := &Engine{DB: db}
	man, err := eng.ManifestSearch(ManifestParams{Queries: []string{"cold email"}, BookmarkedOnly: true, RowsPerQuery: 5})
	if err != nil || !strings.Contains(man, "tweet:bm_7301") || strings.Contains(man, "non_bm_7302") {
		t.Fatalf("ManifestSearch(BookmarkedOnly=true) unexpected: err=%v out=%s", err, man)
	}
	wn := eng.WhatsNewFiltered(7, 3000, true)
	if !strings.Contains(wn, "tweet:bm_7301") || strings.Contains(wn, "non_bm_7302") {
		t.Fatalf("WhatsNewFiltered(bookmarkedOnly=true) unexpected:\n%s", wn)
	}
}

func TestWave73RejectionRationaleAndVisionFilters(t *testing.T) {
	for _, sample := range []string{
		"The post is a casual greeting with no GTM advice.",
		"This is a personal update about weekend travel.",
		"This post is purely promotional and offers no tactics.",
		"This tweet is off-topic.",
		"Excluded because it does not contain actionable B2B info.",
		"No actionable sales content here.",
		"Promotional post for a giveaway.",
	} {
		if !isRejectionRationaleSummary(sample) {
			t.Fatalf("expected isRejectionRationaleSummary=true for %q", sample)
		}
	}
	if isRejectionRationaleSummary("Cold email warmup checklist: cap daily sends at 25/inbox.") {
		t.Fatalf("false positive on legitimate GTM summary")
	}

	for _, vis := range []string{
		"A founder standing on a balcony overlooking the city skyline.",
		"Screenshot of a 4-person video conference grid with smiling participants.",
		"Studio headshot of an agency owner against a grey backdrop.",
		"Portrait of a founder smiling outdoors.",
		"Close-up selfie taken in a car.",
		"Webcam still of a speaker talking.",
	} {
		if !isLowSignalVisionSummary(vis) {
			t.Fatalf("expected isLowSignalVisionSummary=true for %q", vis)
		}
	}
	if isLowSignalVisionSummary("Video conference grid showing a slide deck with cold email reply rate chart at 6.5%.") {
		t.Fatalf("expected GTM slide/chart overlay to be preserved")
	}

	// FormatPack with empty Queries must never print "for []".
	pack := FormatPack(&ResearchResult{IndexChunks: 100})
	if strings.Contains(pack, "for []") {
		t.Fatalf("FormatPack printed ugly 'for []': %s", pack)
	}
}

func TestWave73BackfillVectorsBatchCap(t *testing.T) {
	dir, db := setupBackfillVectorsDB(t)
	db.Close()
	dry, err := BackfillVectors(dir, 99999, true)
	if err != nil {
		t.Fatalf("BackfillVectors cap dry-run error: %v", err)
	}
	if dry["limit"] != BackfillVectorsMaxLimit {
		t.Fatalf("expected limit capped to %d, got %v", BackfillVectorsMaxLimit, dry["limit"])
	}
}
