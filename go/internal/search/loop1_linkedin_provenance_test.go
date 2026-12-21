package search

import (
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/vectors"
)

func TestLoop1LinkedInManifestPreview(t *testing.T) {
	// Whitespace/newline normalization + short non-empty preview.
	got := linkedInManifestPreview("  Cold   email\n\tdeliverability\r\nplaybook.  ", "", 0)
	want := "Cold email deliverability playbook."
	if got != want {
		t.Fatalf("normalized preview = %q, want %q", got, want)
	}

	// Truncation at >220 runes with ellipsis + [img:N vision] badge.
	longText := strings.Repeat("a", 215) + " bbbbbbbbbb"
	gotLong := linkedInManifestPreview(longText, "", 3)
	if !strings.HasSuffix(gotLong, "… [img:3 vision]") {
		t.Fatalf("expected truncated ellipsis + vision badge, got %q", gotLong)
	}
	base := strings.TrimSuffix(gotLong, " [img:3 vision]")
	if len([]rune(base)) != 220 {
		t.Fatalf("expected 220 runes before badge, got %d (%q)", len([]rune(base)), base)
	}

	// AI summary takes priority over raw post text when present.
	gotSum := linkedInManifestPreview("Raw post text here", "Crisp AI summary", 1)
	if gotSum != "Crisp AI summary [img:1 vision]" {
		t.Fatalf("ai summary priority = %q", gotSum)
	}

	// Empty post fallback preserves badge if media exists.
	gotEmpty := linkedInManifestPreview("   \n\t ", "", 2)
	if gotEmpty != "[empty LinkedIn post] [img:2 vision]" {
		t.Fatalf("empty post preview = %q", gotEmpty)
	}
}

func TestLoop1LinkedInManifestSearchAndNoPlaceholder(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:99001",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:99001/",
		Text:         "Signal-based outbound\n\nwaterfall with Clay   and\tdeliverability checks.\n" + strings.Repeat("scale ", 60),
		PostedAt:     nowISO,
		Likes:        140,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/a.jpg"},
			{MediaIndex: 1, MediaType: "image", URL: "https://media.licdn.com/b.jpg"},
		},
	})
	eng := &Engine{DB: db}
	out, err := eng.ManifestSearch(ManifestParams{Queries: []string{"deliverability"}, Kind: "linkedin", RowsPerQuery: 5})
	if err != nil {
		t.Fatalf("ManifestSearch(kind=linkedin) error: %v", err)
	}
	if strings.Contains(out, "[undescribed LinkedIn post") {
		t.Fatalf("manifest still leaked blind placeholder:\n%s", out)
	}
	if !strings.Contains(out, "Signal-based outbound waterfall with Clay and deliverability checks.") {
		t.Fatalf("manifest missing normalized preview:\n%s", out)
	}
	if !strings.Contains(out, "… [img:2 vision]") {
		t.Fatalf("manifest missing truncated ellipsis + [img:2 vision]:\n%s", out)
	}
	if !strings.Contains(out, "linkedin:urn:li:activity:99001") {
		t.Fatalf("manifest missing linkedin ref:\n%s", out)
	}
}

func TestLoop1MixedSourceGoldenRetrievalAndProvenance(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	mustExec := func(sql string, args ...any) {
		t.Helper()
		if _, err := db.ExecArgs(sql, args...); err != nil {
			t.Fatalf("ExecArgs failed: %v\nSQL: %s", err, sql)
		}
	}
	mustExec(`ALTER TABLE tweets ADD COLUMN posted_at TEXT`)
	mustExec(`ALTER TABLE tweets ADD COLUMN quote_tweet_id TEXT DEFAULT ''`)
	mustExec(`ALTER TABLE tweets ADD COLUMN reply_to_tweet_id TEXT DEFAULT ''`)
	mustExec(`INSERT INTO watchlist(handle) VALUES ('coldexpert')`)
	mustExec(`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body)`)
	mustExec(`CREATE TABLE chunk_meta (
		gid INTEGER PRIMARY KEY, source TEXT, parent TEXT, box TEXT, idx INTEGER, kind TEXT,
		ref TEXT, author_id TEXT, author TEXT, title TEXT, url TEXT, date_ts INTEGER,
		state TEXT, thread_id TEXT, start_ms INTEGER, end_ms INTEGER, ai INTEGER, usable INTEGER, text TEXT
	)`)

	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)

	// 1. Watchlist X tweet with Vision media summary.
	mustExec(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, posted_at, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, is_bookmarked)
		VALUES ('tw_g1', 'https://x.com/coldexpert/status/1', '@coldexpert', 'Cold Expert', ?, ?, 'complete', 'Signal-based deliverability audit', 'Signal-based deliverability audit for cold outbound teams', 'Signal-based deliverability audit for cold outbound teams', 'keep', '', 0)`,
		now-120, nowISO)
	mustExec(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, vision_summary, ocr_text)
		VALUES ('tw_g1', 0, 'photo', 'https://pbs.twimg.com/m_g1.jpg', '', 'Deliverability chart showing 4.8% reply rate', '')`)
	mustExec(`INSERT INTO chunk_meta(gid, source, parent, box, idx, kind, ref, author_id, author, title, url, date_ts, state, thread_id, start_ms, end_ms, ai, usable, text)
		VALUES (0, 'tweet:tw_g1', '', '', 0, 'tweet', 'tweet:tw_g1', 'a1', '@coldexpert', '', 'https://x.com/coldexpert/status/1', ?, 'complete', '', 0, 0, 0, 1, 'Signal-based deliverability audit for cold outbound teams')`, now-120)
	mustExec(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', 'tw_g1', '', '@coldexpert', 'Signal-based deliverability audit for cold outbound teams')`)

	// 2. Bookmarked non-watchlist X tweet.
	mustExec(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, posted_at, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, is_bookmarked, bookmarked_at)
		VALUES ('bm_g1', 'https://x.com/outlander/status/2', '@outlander', 'Outlander', ?, ?, 'complete', 'Bookmarked deliverability benchmark', 'Bookmarked deliverability benchmark across 10k sends', 'Bookmarked deliverability benchmark across 10k sends', 'keep', '', 1, ?)`,
		now-60, nowISO, nowISO)
	mustExec(`INSERT INTO chunk_meta(gid, source, parent, box, idx, kind, ref, author_id, author, title, url, date_ts, state, thread_id, start_ms, end_ms, ai, usable, text)
		VALUES (1, 'tweet:bm_g1', '', '', 0, 'tweet', 'tweet:bm_g1', 'a2', '@outlander', '', 'https://x.com/outlander/status/2', ?, 'complete', '', 0, 0, 0, 1, 'Bookmarked deliverability benchmark across 10k sends')`, now-60)
	mustExec(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', 'bm_g1', '', '@outlander', 'Bookmarked deliverability benchmark across 10k sends')`)

	// 3. YouTube transcript.
	mustExec(`INSERT INTO youtube_channels(channel_id, name, handle, enabled) VALUES ('ch_1', 'GTM YT', '@gtmyt', 1)`)
	mustExec(`INSERT INTO videos(video_id, channel_id, url, title, published_ts, transcript_status)
		VALUES ('yt_g1', 'ch_1', 'https://www.youtube.com/watch?v=yt_g1', 'Deliverability Deep Dive', ?, 'complete')`, now-300)
	mustExec(`INSERT INTO transcripts(video_id, language, is_generated, title, text, fetched_ts, content_state, topic_boxes)
		VALUES ('yt_g1', 'en', 0, 'Deliverability Deep Dive', 'Warm up domains slowly for deliverability before scaling outbound.', ?, 'complete', '[]')`, now-300)
	mustExec(`INSERT INTO chunk_meta(gid, source, parent, box, idx, kind, ref, author_id, author, title, url, date_ts, state, thread_id, start_ms, end_ms, ai, usable, text)
		VALUES (2, 'youtube:yt_g1:en:false', 'yt_g1', '', 0, 'youtube', 'youtube:yt_g1:en:false', 'ch_1', '@gtmyt', 'Deliverability Deep Dive', 'https://www.youtube.com/watch?v=yt_g1', ?, 'complete', '', 0, 60000, 0, 1, 'Warm up domains slowly for deliverability before scaling outbound.')`, now-300)
	mustExec(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('youtube', 'youtube:yt_g1:en:false', 'Deliverability Deep Dive', '@gtmyt', 'Warm up domains slowly for deliverability before scaling outbound.')`)

	// 4. LinkedIn post with carousel image count.
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:99002",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:99002/",
		Text:         "Cold email deliverability playbook: SPF, DKIM, DMARC plus inbox rotation.",
		PostedAt:     nowISO,
		Likes:        95,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/g1.jpg"},
		},
	})

	eng := &Engine{
		DB: db,
		IVF: &vectors.IVF16{
			NVec: 3,
			Meta: &vectors.MetaStore{
				Authors:   []string{"a1", "a2", "ch_1"},
				AuthorMap: map[string]uint16{"a1": 0, "a2": 1, "ch_1": 2},
				Records: []vectors.ChunkMeta{
					{KindCode: 0, AuthorIdx: 0, DateTS: now - 120},
					{KindCode: 0, AuthorIdx: 1, DateTS: now - 60},
					{KindCode: 2, AuthorIdx: 2, DateTS: now - 300},
				},
			},
		},
	}

	// Mixed-source manifest search with prefer_recent=true must keep X, YouTube, LinkedIn provenance clean.
	mixed, err := eng.ManifestSearch(ManifestParams{
		Queries:      []string{"deliverability"},
		RowsPerQuery: 10,
		PreferRecent: true,
	})
	if err != nil {
		t.Fatalf("mixed ManifestSearch error: %v", err)
	}
	if strings.Contains(mixed, "[undescribed LinkedIn post") {
		t.Fatalf("mixed manifest leaked blind LinkedIn placeholder:\n%s", mixed)
	}
	for _, want := range []string{"tweet:tw_g1", "tweet:bm_g1", "linkedin:urn:li:activity:99002", "[img:1 vision]", "youtube:"} {
		if !strings.Contains(mixed, want) {
			t.Fatalf("mixed manifest missing %q:\n%s", want, mixed)
		}
	}

	// Bookmark filter keeps bookmarked provenance intact.
	bmOnly, err := eng.ManifestSearch(ManifestParams{
		Queries:        []string{"deliverability"},
		BookmarkedOnly: true,
		RowsPerQuery:   5,
	})
	if err != nil {
		t.Fatalf("bookmarked ManifestSearch error: %v", err)
	}
	if !strings.Contains(bmOnly, "tweet:bm_g1") {
		t.Fatalf("bookmarked manifest missing tweet:bm_g1:\n%s", bmOnly)
	}

	// Pull preserves Vision/source body cleanly.
	pulled, err := eng.Pull([]string{"tweet:tw_g1", "linkedin:urn:li:activity:99002"}, 4000)
	if err != nil {
		t.Fatalf("Pull error: %v", err)
	}
	if !strings.Contains(pulled, "Signal-based deliverability audit") || !strings.Contains(pulled, "SPF, DKIM, DMARC") {
		t.Fatalf("Pull missing expected content:\n%s", pulled)
	}
}
