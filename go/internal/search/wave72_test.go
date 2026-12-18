package search

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
)

func TestWave72VisionCapInSelectBalancedManifest(t *testing.T) {
	var items []*manifestRow
	for i := 0; i < 8; i++ {
		items = append(items, &manifestRow{
			Ref:    "tweet:vis_" + string(rune('a'+i)),
			Kind:   "tweet",
			Family: "tweet",
			Desc:   "[vision] cold email deliverability dashboard",
			Prov:   "vision",
			Rel:    0.92 - float64(i)*0.01,
		})
	}
	for i := 0; i < 6; i++ {
		items = append(items, &manifestRow{
			Ref:    "tweet:txt_" + string(rune('a'+i)),
			Kind:   "tweet",
			Family: "tweet",
			Desc:   "cold email deliverability playbook text",
			Prov:   "text",
			Rel:    0.80 - float64(i)*0.01,
		})
	}
	got := selectBalancedManifest(items, 8)
	if len(got) != 8 {
		t.Fatalf("expected 8 results, got %d", len(got))
	}
	visCount := 0
	for _, it := range got {
		if isVisionManifestRow(it) {
			visCount++
		}
	}
	if visCount > 3 {
		t.Fatalf("vision hits saturated search results: got %d/8 vision, want <= 3", visCount)
	}
}

func TestWave72RelatedContentBareYouTubePrefix(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w72_rel.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	for _, stmt := range []string{
		`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT, parent TEXT, box TEXT, idx INTEGER, kind TEXT, author_id TEXT, author TEXT, title TEXT, url TEXT, date_ts INTEGER, start_ms INTEGER, text TEXT, state TEXT, usable INTEGER DEFAULT 1)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, content_state TEXT, ai_class TEXT, ai_summary TEXT, thread_id TEXT)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, url TEXT, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, title TEXT, text TEXT, fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
	} {
		if err := db.Exec(stmt); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}

	seedVec := make([]float32, embed.Dim)
	seedVec[0] = 1.0
	relVec := make([]float32, embed.Dim)
	relVec[0] = 0.96
	relVec[1] = 0.28

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?, 'youtube', 'youtube:UC1', ?, ?)`,
		"youtube:GrUOsnuAFXI:en:true#0", now-100, embed.EncodeVec(seedVec))
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_rel1', 'https://x.com/e/status/1', 'x:e', '@expert', 'Expert', 'Cold email deliverability warmup guide', 'Cold email deliverability warmup guide', '2026-12-17T00:00:00Z', ?, 'complete', 'keep', 'Cold email deliverability warmup guide', '')`, now-50)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('tweet:tw_rel1', 'tweet', 'x:e', ?, ?)`,
		now-50, embed.EncodeVec(relVec))

	eng := &Engine{DB: db, DataDir: dir}
	res, err := eng.Research(ResearchParams{
		SeedSource: "youtube:GrUOsnuAFXI",
		MaxTokens:  1200,
	})
	if err != nil {
		t.Fatalf("Research(SeedSource=youtube:GrUOsnuAFXI) error: %v", err)
	}
	found := false
	for _, p := range res.Passages {
		if p.Ref == "tweet:tw_rel1" {
			found = true
		}
		if strings.HasPrefix(p.Source, "youtube:GrUOsnuAFXI") {
			t.Fatalf("seed source leaked into related results: %+v", p)
		}
	}
	if !found {
		t.Fatalf("expected tweet:tw_rel1 via bare SeedSource youtube:GrUOsnuAFXI, got %+v", res.Passages)
	}
}

func TestWave72WhatsNewFiltersNullClassRejectionRationale(t *testing.T) {
	db := setupWave46DB(t)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('expert1')`)

	longBody := strings.Repeat("Cold email outbound deliverability sequence breakdown with concrete metrics. ", 3)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_good', 'https://x.com/expert1/status/1', '@expert1', 'Expert 1', ?, 'complete', 'Actionable deliverability warmup checklist', ?, ?, 'keep', '')`,
		now-120, longBody, longBody)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_rej', 'https://x.com/expert1/status/2', '@expert1', 'Expert 1', ?, 'complete', 'No — off-topic personal update with no GTM insight.', ?, ?, NULL, '')`,
		now-60, longBody, longBody)

	eng := &Engine{DB: db}
	out := eng.WhatsNew(7, 3000)
	if !strings.Contains(out, "tweet:tw_good") {
		t.Fatalf("expected tw_good in WhatsNew, got:\n%s", out)
	}
	if strings.Contains(out, "tweet:tw_rej") {
		t.Fatalf("WhatsNew leaked ai_class IS NULL rejection-rationale row tw_rej:\n%s", out)
	}
}

func TestWave72LowSignalVisionAndDailyBriefDedupe(t *testing.T) {
	if !isLowSignalVisionSummary("Close-up webcam selfie of a man smiling at the camera during a video call") {
		t.Fatalf("expected selfie/webcam still without GTM data to be filtered")
	}
	if isLowSignalVisionSummary("Webcam video call overlay showing a cold email deliverability dashboard with 98% inbox rate") {
		t.Fatalf("expected webcam still WITH dashboard/metric data to be preserved")
	}

	db := setupWave46DB(t)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('expert1'), ('expert2')`)
	dupText := "Cold email deliverability rule: never exceed 25 emails per inbox per day during the first 14 days of warmup."
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_d1', 'https://x.com/expert1/status/1', '@expert1', 'Expert 1', ?, 'complete', ?, ?, ?, 'keep', '')`, now-120, dupText, dupText, dupText)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_d2', 'https://x.com/expert2/status/2', '@expert2', 'Expert 2', ?, 'complete', ?, ?, ?, 'keep', '')`, now-60, dupText, dupText, dupText)

	eng := &Engine{DB: db}
	_, sections, _ := eng.BriefBundle(24)
	if len(sections["quick"]) != 1 {
		t.Fatalf("expected duplicate retweet-origin text to dedupe to 1 item, got %d: %+v", len(sections["quick"]), sections["quick"])
	}

	// Verify Taylor Haren YT -> X mapping is @tayloraharen (not stale @tharrowofapollo)
	xh, _, ok := CuratedXForYT("tayloraharen")
	if !ok || xh != "tayloraharen" {
		t.Fatalf("CuratedXForYT(tayloraharen) = (%q, %v), want ('tayloraharen', true)", xh, ok)
	}
}

func TestWave72ReconcileBookmarksMediaErrorsAndStaleRuns(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, relevant_date TEXT, status TEXT, started_at TEXT, finished_at TEXT, coverage TEXT, errors TEXT, counts TEXT, stop_reason TEXT, retry_after TEXT)`)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_exp')`)
	// Bookmarked tweet from a NON-watchlist author with ai_class NULL must NOT be pruned!
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class, is_bookmarked, bookmarked_at)
		VALUES ('tw_bm', '@stranger_bm', 'Golden bookmarked GTM thread', 'complete', NULL, 1, '2026-12-17T00:00:00Z')`)
	// Non-bookmarked stranger with ai_class NULL SHOULD be pruned.
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class, is_bookmarked)
		VALUES ('tw_stray', '@stranger_x', 'Random stray tweet', 'complete', NULL, 0)`)
	// Rejection rationale row with ai_class NULL SHOULD be reclassified to story.
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class, ai_summary)
		VALUES ('tw_rej_rec', '@watched_exp', 'Off topic post', 'complete', NULL, 'No — off-topic personal post')`)
	// Processed media with vision_summary AND stale error -> error cleared.
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class)
		VALUES ('tw_vis', '@watched_exp', 'Chart post', 'complete', 'keep')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, vision_summary, processed_at, error)
		VALUES ('tw_vis', 0, 'photo', 'https://pbs.twimg.com/v.jpg', 'media/v.jpg', 'Deliverability chart 97%', '2026-12-17T01:00:00Z', 'stale transient timeout')`)
	// Ad tweet with failed media -> excluded from MediaStats.failed.
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class)
		VALUES ('tw_ad_old', '@watched_exp', 'Promo', 'complete', 'ad')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, error)
		VALUES ('tw_ad_old', 0, 'photo', 'https://pbs.twimg.com/ad.jpg', 'old dec15 download err')`)
	// x/scheduled run stuck in running > 5 minutes with saved=0 -> reaped!
	sevenMinAgo := time.Now().UTC().Add(-7 * time.Minute).Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id, source, trigger, status, started_at, counts)
		VALUES ('run_stuck_x', 'x', 'scheduled', 'running', ?, '{"saved":0}')`, sevenMinAgo)
	db.Close()

	res, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB failed: %v", err)
	}
	if res["stale_media_errors_cleared"] != int64(1) {
		t.Fatalf("expected stale_media_errors_cleared=1, got %v", res["stale_media_errors_cleared"])
	}
	if res["stale_x_scheduled_runs_reaped"] != 1 {
		t.Fatalf("expected stale_x_scheduled_runs_reaped=1, got %v", res["stale_x_scheduled_runs_reaped"])
	}
	if res["rejection_rationale_reclassified"] != 1 {
		t.Fatalf("expected rejection_rationale_reclassified=1, got %v", res["rejection_rationale_reclassified"])
	}

	db2, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatalf("reopen db: %v", err)
	}
	defer db2.Close()

	var bmExists, strayExists int64
	_ = db2.Query(`SELECT COUNT(*) FROM tweets WHERE tweet_id='tw_bm'`, func(st *sqlite.Stmt) error { bmExists = st.ColumnInt64(0); return nil })
	_ = db2.Query(`SELECT COUNT(*) FROM tweets WHERE tweet_id='tw_stray'`, func(st *sqlite.Stmt) error { strayExists = st.ColumnInt64(0); return nil })
	if bmExists != 1 {
		t.Fatalf("bookmarked tweet tw_bm was pruned!")
	}
	if strayExists != 0 {
		t.Fatalf("stray non-bookmarked tweet tw_stray was not pruned!")
	}
	var runStatus string
	_ = db2.Query(`SELECT status FROM runs WHERE run_id='run_stuck_x'`, func(st *sqlite.Stmt) error { runStatus = st.ColumnText(0); return nil })
	if runStatus != "failed" {
		t.Fatalf("expected run_stuck_x status='failed', got %q", runStatus)
	}
	eng := &Engine{DB: db2, DataDir: dir}
	ms := eng.MediaStats()
	if ms["failed"] != int64(0) {
		t.Fatalf("expected MediaStats.failed=0 (ad skipped + stale error cleared), got %v", ms["failed"])
	}
}

func TestWave72LinkedInSchemaSeedCRUDAndSync(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w72_li.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	EnsureWave72Schema(db)
	eng := &Engine{DB: db, DataDir: dir}

	// Verify idempotent seed of nick-abraham and outboundphd
	experts := eng.ListLinkedInExperts()
	if len(experts) != 2 {
		t.Fatalf("expected 2 seeded LinkedIn experts, got %d: %+v", len(experts), experts)
	}

	// Upsert via full LinkedIn URL normalization
	rec, err := eng.UpsertLinkedInExpert("https://www.linkedin.com/in/Eric-Nowoslawski/?trk=public_profile", "Eric Nowoslawski")
	if err != nil {
		t.Fatalf("UpsertLinkedInExpert error: %v", err)
	}
	if rec.Handle != "eric-nowoslawski" || rec.ProfileURL != "https://www.linkedin.com/in/eric-nowoslawski/" {
		t.Fatalf("unexpected normalized LinkedIn expert: %+v", rec)
	}

	// Sync from local linkedin_feed.json fixture
	feedPath := filepath.Join(dir, "linkedin_feed.json")
	feedJSON := `{"posts":[{"post_id":"li_p1","author_handle":"nick-abraham","author_name":"Nick Abraham","post_url":"https://www.linkedin.com/feed/update/urn:li:activity:1","text":"Full untruncated LinkedIn outbound playbook covering clay waterfall enrichment and inbox deliverability.","posted_at":"2026-12-17T12:00:00Z","likes":142,"comments":19,"reposts":7,"media":[{"media_index":0,"media_type":"image","url":"https://media.licdn.com/img1.jpg"}]}]}`
	if err := os.WriteFile(feedPath, []byte(feedJSON), 0o644); err != nil {
		t.Fatalf("write fixture: %v", err)
	}
	st := eng.SyncLinkedInFeed("", feedPath)
	if st["saved"] != 1 || st["media_upserted"] != 1 {
		t.Fatalf("unexpected SyncLinkedInFeed stats: %+v", st)
	}

	posts, total := eng.ListLinkedInPosts("nick-abraham", "waterfall", 20, 0)
	if total != 1 || len(posts) != 1 || len(posts[0].Media) != 1 {
		t.Fatalf("unexpected ListLinkedInPosts result: total=%d posts=%+v", total, posts)
	}

	// Delete expert
	slug, deleted, err := eng.DeleteLinkedInExpert("eric-nowoslawski")
	if err != nil || !deleted || slug != "eric-nowoslawski" {
		t.Fatalf("DeleteLinkedInExpert = (%q, %v, %v)", slug, deleted, err)
	}
}

func TestWave90SyncBookmarksFeedRepairsExistingRow(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w90_bm.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, stmt := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, content_state TEXT, ai_class TEXT, ai_summary TEXT, unread_media INTEGER DEFAULT 0, quote_tweet_id TEXT, reply_to_tweet_id TEXT)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(stmt); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	EnsureWave72Schema(db)
	tid := "2130000000000000099"
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, author_name, raw_text, clean_text, posted_at, posted_ts, content_state, ai_class, likes, replies, reposts, quote_tweet_id, is_bookmarked, bookmarked_at)
		VALUES (?, '@canadaquant', 'Canada Quant', '', '', '', NULL, 'complete', 'keep', 0, 0, 0, NULL, 1, '2026-12-16T00:00:00Z')`, tid)

	feedJSON := `{"records":[{` +
		`"tweet_id":"` + tid + `","author_handle":"canadaquant","author_name":"Canada Quant",` +
		`"clean_text":"Repaired bookmark text with 6.8% reply rate","raw_text":"Repaired bookmark text with 6.8% reply rate",` +
		`"posted_at":"2026-12-15T00:03:29Z","bookmarked_at":"2026-12-18T00:00:00Z",` +
		`"likes":42,"replies":5,"reposts":11,"media_count":0,"quote_tweet_id":"2130000000000000001","reply_to_tweet_id":""}]}`
	feedPath := filepath.Join(dir, "bookmarks_feed.json")
	if err := os.WriteFile(feedPath, []byte(feedJSON), 0o644); err != nil {
		t.Fatalf("write feed: %v", err)
	}

	eng := &Engine{DB: db, DataDir: dir}
	st := eng.SyncBookmarksFeed("", feedPath)
	if st["updated"] != 1 {
		t.Fatalf("expected updated=1, got %+v", st)
	}
	var cleanText, rawText, quoteID string
	var likes int64
	_ = db.Query(`SELECT COALESCE(clean_text,''), COALESCE(raw_text,''), COALESCE(quote_tweet_id,''), COALESCE(likes,0) FROM tweets WHERE tweet_id=?`, func(st *sqlite.Stmt) error {
		cleanText = st.ColumnText(0)
		rawText = st.ColumnText(1)
		quoteID = st.ColumnText(2)
		likes = st.ColumnInt64(3)
		return nil
	}, tid)
	if !strings.Contains(cleanText, "Repaired bookmark text") {
		t.Fatalf("clean_text not repaired: %q", cleanText)
	}
	if !strings.Contains(rawText, "Repaired bookmark text") {
		t.Fatalf("raw_text not repaired: %q", rawText)
	}
	if likes != 42 {
		t.Fatalf("likes not repaired: %d", likes)
	}
	if quoteID != "2130000000000000001" {
		t.Fatalf("quote_tweet_id not repaired: %q", quoteID)
	}
	var ftsCount int64
	_ = db.Query(`SELECT COUNT(*) FROM fts WHERE kind='tweet' AND ext_id=? AND body LIKE '%Repaired bookmark text%'`, func(st *sqlite.Stmt) error {
		ftsCount = st.ColumnInt64(0)
		return nil
	}, tid)
	if ftsCount != 1 {
		t.Fatalf("expected 1 fts tweet row after repair, got %d", ftsCount)
	}
}
