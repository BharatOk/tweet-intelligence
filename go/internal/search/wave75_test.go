package search

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave75PlaybookAndDiagnoseNoFullTranscriptTempBTree(t *testing.T) {
	// Static guard: neither PlaybookSynthesis nor CampaignDiagnose may select MAX(tr.text).
	srcBytes, err := os.ReadFile("gtm_intel.go")
	if err != nil {
		t.Fatalf("read gtm_intel.go: %v", err)
	}
	if strings.Contains(string(srcBytes), "MAX(tr.text)") {
		t.Fatalf("gtm_intel.go still contains MAX(tr.text) temp B-tree materialization")
	}

	db := setupWave46DB(t)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN likes INTEGER DEFAULT 0`)
	_, _ = db.ExecArgs(`ALTER TABLE transcripts ADD COLUMN box_valid INTEGER DEFAULT 0`)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, name, handle, enabled) VALUES ('ch_w75', 'Eric Nowoslawski', '@ericnowoslawski', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, published_ts) VALUES ('vid_w75_1', 'ch_w75', 'Clay Waterfall Deliverability Playbook', ?)`, now-3600)
	bigText := strings.Repeat("outbound deliverability dns warmup ", 300) + " clay waterfall bounce rate fix"
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, text, content_state) VALUES ('vid_w75_1', 'en', 0, ?, 'complete')`, bigText)

	eng := &Engine{DB: db}
	play := eng.PlaybookSynthesis("deliverability waterfall", 0, 3500)
	if !strings.Contains(play, "youtube:vid_w75_1") {
		t.Fatalf("PlaybookSynthesis missing youtube:vid_w75_1:\n%s", play)
	}
	diag := eng.CampaignDiagnose("deliverability bounce rate", "", 0)
	if !strings.Contains(diag, "youtube:vid_w75_1") {
		t.Fatalf("CampaignDiagnose missing youtube:vid_w75_1:\n%s", diag)
	}
	// ShrinkMemory must execute cleanly on live engine and nil engine.
	eng.ShrinkMemory()
	var nilEng *Engine
	nilEng.ShrinkMemory()
}

func TestWave75AITweetChunkMetaDateTSBackfill(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Skipf("sqlite3 unavailable: %v", err)
	}
	stmts := []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, content_state TEXT, ai_class TEXT, ai_summary TEXT, quote_tweet_id TEXT, reply_to_tweet_id TEXT, model_name TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, linked_tweet_id TEXT, author_handle TEXT, content_state TEXT)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT)`,
		`CREATE TABLE tweet_media (tweet_id TEXT, media_index INTEGER, vision_summary TEXT, processed_at TEXT, error TEXT)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, transcript_status TEXT, transcript_error TEXT, retry_attempts INTEGER, retry_after TEXT, published_ts INTEGER)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE transcripts (video_id TEXT, language TEXT, is_generated INTEGER, text TEXT, chunk_spans TEXT, content_state TEXT, model_name TEXT)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY AUTOINCREMENT, resolved INTEGER DEFAULT 0, facet TEXT, first_seen_at TEXT, last_seen_at TEXT, stale INTEGER DEFAULT 0)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, status TEXT, started_at TEXT, finished_at TEXT, counts TEXT, errors TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, author_id TEXT, author TEXT, date_ts INTEGER, text TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema stmt failed: %v", err)
		}
	}
	const postedTS int64 = 1765000000
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, clean_text, posted_at, posted_ts, content_state, ai_class)
		VALUES ('1890000000000000001', 'x:1', '@coldemailchris', 'Deliverability checklist', '2025-12-06T00:00:00Z', ?, 'complete', 'keep')`, postedTS)
	_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', '1890000000000000001', '', '@coldemailchris', 'Deliverability checklist')`)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, kind, ref, author_id, author, date_ts, text) VALUES (1, 'tweet:1890000000000000001', 'tweet', 'tweet:1890000000000000001', 'x:1', '@coldemailchris', NULL, 'raw')`)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, kind, ref, author_id, author, date_ts, text) VALUES (2, 'ai|tweet:1890000000000000001', 'tweet', 'tweet:1890000000000000001', 'x:1', '@coldemailchris', NULL, 'ai')`)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, kind, ref, author_id, author, date_ts, text) VALUES (3, 'ai|tweet:1890000000000000001:summary', 'tweet', 'tweet:1890000000000000001', 'x:1', '@coldemailchris', 0, 'ai suffixed')`)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('ai|tweet:1890000000000000001', 'tweet', 'x:1', 0, X'00')`)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('ai|tweet:1890000000000000001:summary', 'tweet', 'x:1', 0, X'00')`)
	db.Close()

	dry, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("ReconcileDB(dry=true) error: %v", err)
	}
	if got, _ := dry["chunk_meta_date_ts_backfilled"].(int); got != 3 {
		t.Fatalf("expected 3 chunk_meta_date_ts_backfilled in dry-run, got %v", dry["chunk_meta_date_ts_backfilled"])
	}
	_, err = ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dry=false) error: %v", err)
	}
	dry2, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("ReconcileDB(second dry) error: %v", err)
	}
	if got, _ := dry2["chunk_meta_date_ts_backfilled"].(int); got != 0 {
		t.Fatalf("expected 0 remaining after backfill, got %v", dry2["chunk_meta_date_ts_backfilled"])
	}

	// Reset ai|tweet rows to NULL and verify BackfillPostedDates also backfills them.
	db2, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("reopen db: %v", err)
	}
	_, _ = db2.ExecArgs(`UPDATE chunk_meta SET date_ts = NULL WHERE gid IN (2, 3)`)
	db2.Close()

	sfRes, err := BackfillPostedDates(dir)
	if err != nil {
		t.Fatalf("BackfillPostedDates error: %v", err)
	}
	if got, _ := sfRes["chunk_meta_dates_backfilled"].(int64); got != 2 {
		t.Fatalf("expected BackfillPostedDates to backfill 2 ai|tweet rows, got %v", sfRes["chunk_meta_dates_backfilled"])
	}
}

func TestWave75ReadSourceLinkedInAndStrictEnabled(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	nowISO := time.Now().UTC().Format(time.RFC3339)
	eng := &Engine{DB: db}

	// Enabled expert post + media vision summary.
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:75001",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:75001/",
		Text:         "Outbound inbox rotation SOP for 50k/month cold email volume.",
		PostedAt:     nowISO,
		Likes:        120,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/w75_1.png", VisionSummary: "Diagram showing 3-domain rotation with 25 sends/inbox/day cap."},
		},
	})
	// Disabled expert post + media.
	_, _ = eng.UpsertLinkedInExpert("https://www.linkedin.com/in/disabled-li-75/", "Disabled LI")
	_, _, _ = eng.SetLinkedInExpertEnabled("disabled-li-75", false)
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:75002",
		AuthorHandle: "disabled-li-75",
		AuthorName:   "Disabled LI",
		Text:         "Secret post from disabled expert.",
		PostedAt:     nowISO,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/w75_2.png", VisionSummary: "Disabled expert chart."},
		},
	})

	out, err := eng.ReadSource("linkedin:urn:li:activity:75001", 3000, nil)
	if err != nil {
		t.Fatalf("ReadSource(linkedin) error: %v", err)
	}
	if !strings.Contains(out, "[LinkedIn]") || !strings.Contains(out, "Outbound inbox rotation SOP") || !strings.Contains(out, "3-domain rotation") {
		t.Fatalf("ReadSource(linkedin) unexpected output:\n%s", out)
	}
	if strings.Contains(out, "No saved transcript") {
		t.Fatalf("ReadSource(linkedin) fell through to YouTube: %s", out)
	}

	// Disabled expert must be hidden across ReadSource, Pull, ReadMedia, and ListLinkedInPosts.
	disRead, _ := eng.ReadSource("linkedin:urn:li:activity:75002", 3000, nil)
	if strings.Contains(disRead, "Secret post") {
		t.Fatalf("ReadSource leaked disabled LinkedIn expert: %s", disRead)
	}
	disPull, _ := eng.Pull([]string{"linkedin:urn:li:activity:75002"}, 3000)
	if strings.Contains(disPull, "Secret post") {
		t.Fatalf("Pull leaked disabled LinkedIn expert: %s", disPull)
	}
	disMedia, _, _ := eng.ReadMedia("linkedin:urn:li:activity:75002", false)
	if strings.Contains(disMedia, "Disabled expert chart") {
		t.Fatalf("ReadMedia leaked disabled LinkedIn expert: %s", disMedia)
	}
	posts, total := eng.ListLinkedInPosts("disabled-li-75", "", 20, 0)
	if total != 0 || len(posts) != 0 {
		t.Fatalf("ListLinkedInPosts leaked disabled LinkedIn expert: total=%d posts=%+v", total, posts)
	}
}

func TestWave75SyncLinkedInMediaRefreshesFTSAndEmbed(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	dir := t.TempDir()
	nowISO := time.Now().UTC().Format(time.RFC3339)

	// Create a fake downloaded image file so SyncLinkedInMedia runs Vision directly without curl.
	relImg := filepath.ToSlash(filepath.Join("media", "linkedin", "w75_chart.png"))
	absImg := filepath.Join(dir, "media", "linkedin", "w75_chart.png")
	_ = os.MkdirAll(filepath.Dir(absImg), 0o755)
	_ = os.WriteFile(absImg, []byte("fakepng"), 0o644)

	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:75009",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Cold email sequence breakdown.",
		PostedAt:     nowISO,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/w75_chart.png", LocalPath: relImg},
		},
	})

	prevFn := LinkedInVisionFunc
	t.Cleanup(func() { LinkedInVisionFunc = prevFn })
	LinkedInVisionFunc = func(eng *Engine, mediaID int64, absPath string) (string, error) {
		return "Waterfall telemetry chart_w75 showing 7.4% positive reply rate.", nil
	}

	eng := &Engine{DB: db, DataDir: dir}
	res := eng.SyncLinkedInMedia(5)
	if got, _ := res["vision_processed"].(int); got != 1 {
		t.Fatalf("expected vision_processed=1, got %+v", res)
	}

	// FTS must now match the vision summary keyword!
	posts, total := eng.ListLinkedInPosts("", "chart_w75", 10, 0)
	if total != 1 || len(posts) != 1 || posts[0].PostID != "urn:li:activity:75009" {
		t.Fatalf("expected FTS match on vision_summary after SyncLinkedInMedia, got total=%d posts=%+v", total, posts)
	}
}

func TestWave75CompareExpertsCuratedFullNames(t *testing.T) {
	db := setupWave46DB(t)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN likes INTEGER DEFAULT 0`)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris'), ('cbwritescopy')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, likes)
		VALUES ('tw_c1', 'https://x.com/coldemailchris/status/1', '@coldemailchris', 'Christian', ?, 'complete', 'Cold email deliverability warmup cap 25/day', 'Cold email deliverability warmup cap 25/day', 'Cold email deliverability warmup cap 25/day', 'keep', '', 50)`, now-100)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, likes)
		VALUES ('tw_c2', 'https://x.com/cbwritescopy/status/2', '@cbwritescopy', 'Christian', ?, 'complete', 'Cold email deliverability plain text copy beats HTML', 'Cold email deliverability plain text copy beats HTML', 'Cold email deliverability plain text copy beats HTML', 'keep', '', 45)`, now-90)

	eng := &Engine{DB: db}
	out := eng.CompareExperts("deliverability", "", 0, 6)
	if !strings.Contains(out, "Christian Plascencia") || !strings.Contains(out, "Christian Bonnier") {
		t.Fatalf("expected full curated names in CompareExperts output:\n%s", out)
	}
}

func TestWave75LinkedInStatusLastErrorAndVisionFilter(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	eng := &Engine{DB: db}

	stHealthy := eng.LinkedInStatus()
	lePtr, ok := stHealthy["last_error"].(*string)
	if !ok || lePtr != nil {
		t.Fatalf("expected nil *string last_error when healthy, got %T %v", stHealthy["last_error"], stHealthy["last_error"])
	}

	_, _ = db.ExecArgs(`UPDATE linkedin_experts SET last_error = 'HTTP 429 rate limited' WHERE handle = 'nick-abraham'`)
	stErr := eng.LinkedInStatus()
	lePtr2, ok := stErr["last_error"].(*string)
	if !ok || lePtr2 == nil || *lePtr2 != "HTTP 429 rate limited" {
		t.Fatalf("expected last_error='HTTP 429 rate limited', got %T %v", stErr["last_error"], stErr["last_error"])
	}

	// Vision filter polish: filter QR/title/promotional/job-board cards without GTM metrics, keep with metrics.
	for _, lowSig := range []string{
		"A promotional card with a QR code to join a webinar.",
		"Screenshot of LinkedIn job search results for SDR roles.",
		"Minimalist podcast title card with dark background.",
		"Generic job board listing page.",
	} {
		if !isLowSignalVisionSummary(lowSig) {
			t.Fatalf("expected isLowSignalVisionSummary=true for %q", lowSig)
		}
	}
	if isLowSignalVisionSummary("Promotional card showing a cold email reply rate chart at 6.8%.") {
		t.Fatalf("expected high-signal chart summary to be kept")
	}
}
