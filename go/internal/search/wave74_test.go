package search

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave74ResearchKindLinkedIn(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)

	// Seed an X tweet with the same keyword to prove kind="linkedin" never falls through to X.
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id)
		VALUES ('tw_w74_1', 'https://x.com/coldemailchris/status/1', '@coldemailchris', 'Christian', ?, 'complete', 'Cold email deliverability DNS checklist', 'Cold email deliverability DNS checklist SPF DKIM DMARC', 'Cold email deliverability DNS checklist SPF DKIM DMARC', 'keep', '')`, now-60)

	// Seed an enabled LinkedIn expert post and a disabled LinkedIn expert post.
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:74001",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		PostURL:      "https://www.linkedin.com/feed/update/urn:li:activity:74001/",
		Text:         "Cold email deliverability playbook: keep bounce rate under 1.5% across rotated domains.",
		PostedAt:     nowISO,
		Likes:        140,
	})
	eng := &Engine{DB: db}
	_, _ = eng.UpsertLinkedInExpert("https://www.linkedin.com/in/disabled-expert/", "Disabled Expert")
	_, _, _ = eng.SetLinkedInExpertEnabled("disabled-expert", false)
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:74002",
		AuthorHandle: "disabled-expert",
		AuthorName:   "Disabled Expert",
		Text:         "Cold email deliverability secret from disabled expert.",
		PostedAt:     nowISO,
	})

	res, err := eng.Research(ResearchParams{
		Queries: []string{"deliverability"},
		Kind:    "linkedin",
	})
	if err != nil {
		t.Fatalf("Research(kind=linkedin) error: %v", err)
	}
	if len(res.Passages) != 1 || res.Passages[0].Kind != "linkedin" || res.Passages[0].Ref != "linkedin:urn:li:activity:74001" {
		t.Fatalf("expected only enabled LinkedIn passage, got %+v", res.Passages)
	}
	pack := FormatPack(res)
	if !strings.Contains(pack, "kind=linkedin") {
		t.Fatalf("expected kind=linkedin in FormatPack header, got: %s", pack)
	}
	if strings.Contains(pack, "tw_w74_1") || strings.Contains(pack, "disabled-expert") {
		t.Fatalf("LinkedIn research leaked X or disabled LinkedIn expert: %s", pack)
	}

	// Empty LinkedIn search must return a clean 0-passage LinkedIn pack and NEVER fall through to X.
	emptyRes, err := eng.Research(ResearchParams{
		Queries: []string{"zzznonexistent_topic_74"},
		Kind:    "linkedin",
	})
	if err != nil {
		t.Fatalf("Research(kind=linkedin empty) error: %v", err)
	}
	if len(emptyRes.Passages) != 0 {
		t.Fatalf("expected 0 passages for empty LinkedIn query, got %+v", emptyRes.Passages)
	}
	emptyPack := FormatPack(emptyRes)
	if !strings.Contains(emptyPack, "kind=linkedin") || !strings.Contains(emptyPack, "0 passages") {
		t.Fatalf("expected clean 0-passage kind=linkedin header, got: %s", emptyPack)
	}
}

func TestWave74DossierFiltersLowSignalVisionAndResolvesLinkedIn(t *testing.T) {
	db := setupWave46DB(t)
	EnsureMediaSchema(db)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN likes INTEGER DEFAULT 0`)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN posted_at TEXT`)
	_, _ = db.ExecArgs(`ALTER TABLE tweet_media ADD COLUMN processed_at TEXT`)
	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, likes)
		VALUES ('tw_vis_1', 'https://x.com/coldemailchris/status/10', '@coldemailchris', 'Christian', ?, 'complete', 'Selfie post', 'Out on the terrace today', 'Out on the terrace today', 'keep', '', 25)`, now-300)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, likes)
		VALUES ('tw_vis_2', 'https://x.com/coldemailchris/status/11', '@coldemailchris', 'Christian', ?, 'complete', 'Call post', 'Weekly team sync call', 'Weekly team sync call', 'keep', '', 30)`, now-200)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, content_state, ai_summary, clean_text, raw_text, ai_class, thread_id, likes)
		VALUES ('tw_vis_3', 'https://x.com/coldemailchris/status/12', '@coldemailchris', 'Christian', ?, 'complete', 'Reply rate chart', 'Cold email benchmark chart showing 6.8% positive reply rate', 'Cold email benchmark chart showing 6.8% positive reply rate', 'keep', '', 80)`, now-100)

	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, vision_summary, processed_at)
		VALUES ('tw_vis_1', 0, 'photo', 'https://pbs.twimg.com/1.jpg', 'A founder standing on a balcony overlooking the city skyline.', ?)`, nowISO)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, vision_summary, processed_at)
		VALUES ('tw_vis_2', 0, 'photo', 'https://pbs.twimg.com/2.jpg', 'Screenshot of a 4-person video conference grid with smiling participants.', ?)`, nowISO)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, vision_summary, processed_at)
		VALUES ('tw_vis_3', 0, 'photo', 'https://pbs.twimg.com/3.jpg', 'Bar chart comparing cold email reply rate across 4 inbox warmup tiers (6.8% peak).', ?)`, nowISO)

	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "urn:li:activity:74010",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Outbound agency pricing tiers and Clay enrichment margins.",
		PostedAt:     nowISO,
		Likes:        95,
	})

	eng := &Engine{DB: db}
	dossier := eng.ExpertDossier("coldemailchris", 0, 8)
	if !strings.Contains(dossier, "Bar chart comparing cold email reply rate") {
		t.Fatalf("expected high-signal chart in dossier: %s", dossier)
	}
	if strings.Contains(dossier, "standing on a balcony") {
		t.Fatalf("balcony selfie leaked into dossier: %s", dossier)
	}
	if strings.Contains(dossier, "video conference grid") {
		t.Fatalf("video-conference grid leaked into dossier: %s", dossier)
	}

	liDossier := eng.ExpertDossier("nick-abraham", 0, 8)
	if !strings.Contains(liDossier, "LINKEDIN EXPERT") || !strings.Contains(liDossier, "linkedin:urn:li:activity:74010") {
		t.Fatalf("expected ExpertDossier to resolve LinkedIn expert handle cleanly: %s", liDossier)
	}
}

func TestWave74SyncLinkedInMediaMockVisionStatusAndReadMedia(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w74_li.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	EnsureWave72Schema(db)

	eng := &Engine{DB: db, DataDir: dir}

	// Before any posts: missing_optional and linkedin_feed_missing must be true.
	stEmpty := eng.LinkedInStatus()
	if stEmpty["missing_optional"] != true || stEmpty["linkedin_feed_missing"] != true {
		t.Fatalf("expected missing_optional=true & linkedin_feed_missing=true when post_count==0, got %+v", stEmpty)
	}
	if stEmpty["experts_total"] != stEmpty["expert_count"] || stEmpty["posts_total"] != int64(0) {
		t.Fatalf("expected experts_total/posts_total contract fields, got %+v", stEmpty)
	}
	if _, hasLast := stEmpty["last_synced_at"]; !hasLast {
		t.Fatalf("expected last_synced_at key in LinkedInStatus, got %+v", stEmpty)
	}

	// Create a local downloaded image file and seed post + media.
	imgDir := filepath.Join(dir, "media", "linkedin")
	if err := os.MkdirAll(imgDir, 0o755); err != nil {
		t.Fatalf("mkdir: %v", err)
	}
	relPath := filepath.ToSlash(filepath.Join("media", "linkedin", "li74_0.jpg"))
	if err := os.WriteFile(filepath.Join(dir, relPath), []byte{0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10}, 0o644); err != nil {
		t.Fatalf("write fake jpg: %v", err)
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	_, _ = UpsertLinkedInPost(db, LinkedInPost{
		PostID:       "li74_post",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Deliverability waterfall diagram attached.",
		PostedAt:     nowISO,
		FetchedAt:    nowISO,
		Media: []LinkedInMedia{
			{MediaIndex: 0, MediaType: "image", URL: "https://media.licdn.com/li74.jpg", LocalPath: relPath},
		},
	})

	prevHook := LinkedInVisionFunc
	t.Cleanup(func() { LinkedInVisionFunc = prevHook })
	mockCalls := 0
	LinkedInVisionFunc = func(_ *Engine, _ int64, absPath string) (string, error) {
		mockCalls++
		if !strings.HasSuffix(filepath.ToSlash(absPath), "li74_0.jpg") {
			t.Errorf("unexpected absPath passed to LinkedInVisionFunc: %s", absPath)
		}
		return "Architecture diagram showing 3-tier cold email inbox rotation and bounce shield.", nil
	}

	syncStats := eng.SyncLinkedInMedia(10)
	if mockCalls != 1 || syncStats["vision_processed"] != 1 || syncStats["vision_workers"] != 1 {
		t.Fatalf("unexpected SyncLinkedInMedia result: mockCalls=%d stats=%+v", mockCalls, syncStats)
	}

	stPop := eng.LinkedInStatus()
	if stPop["missing_optional"] != false || stPop["linkedin_feed_missing"] != false {
		t.Fatalf("expected missing_optional=false & linkedin_feed_missing=false when post_count>0, got %+v", stPop)
	}
	if stPop["posts_total"] != int64(1) || stPop["post_count"] != int64(1) || stPop["last_synced_at"] == nil {
		t.Fatalf("unexpected populated LinkedInStatus: %+v", stPop)
	}

	// read_media must support linkedin:<post_id>.
	rmText, blocks, err := eng.ReadMedia("linkedin:li74_post", true)
	if err != nil {
		t.Fatalf("ReadMedia(linkedin:li74_post) error: %v", err)
	}
	if !strings.Contains(rmText, "[Media for linkedin:li74_post]") || !strings.Contains(rmText, "3-tier cold email inbox rotation") {
		t.Fatalf("unexpected ReadMedia(linkedin) output: %s", rmText)
	}
	if len(blocks) != 1 {
		t.Fatalf("expected 1 image block for linkedin:li74_post, got %d", len(blocks))
	}
}

func TestWave74WhatsNewBookmarkedEmptyListExpertsAndArchiveStatus(t *testing.T) {
	db := setupWave46DB(t)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`ALTER TABLE tweets ADD COLUMN posted_at TEXT`)
	now := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)

	// 1. whats_new(bookmarked_only=true) with 0 bookmarked posts.
	eng := &Engine{DB: db}
	wnEmpty := eng.WhatsNewFiltered(7, 3000, true)
	if wnEmpty != "No bookmarked posts in the last 7 days." {
		t.Fatalf("unexpected empty bookmarked whats_new: %q", wnEmpty)
	}

	// 2. list_experts curated full display name + 0-post LinkedIn "no posts yet".
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_ts, posted_at, content_state, clean_text, raw_text, ai_class)
		VALUES ('tw_chris_1', 'https://x.com/coldemailchris/status/1', '@coldemailchris', 'Christian', ?, ?, 'complete', 'Cold email deliverability note', 'Cold email deliverability note', 'keep')`, now-60, nowISO)

	expTxt := eng.ListExperts(40)
	if !strings.Contains(expTxt, "Christian Plascencia") {
		t.Fatalf("expected curated full name 'Christian Plascencia' for @coldemailchris: %s", expTxt)
	}
	if !strings.Contains(expTxt, "no posts yet") {
		t.Fatalf("expected 'no posts yet' for 0-post LinkedIn experts: %s", expTxt)
	}
	for _, line := range strings.Split(expTxt, "\n") {
		if strings.Contains(line, "[LinkedIn]") && strings.Contains(line, "unknown date") {
			t.Fatalf("0-post LinkedIn expert printed 'unknown date': %s", line)
		}
	}

	// 3. archive_status includes LinkedIn counts.
	statusTxt := eng.ArchiveStatus()
	if !strings.Contains(statusTxt, "linkedin: experts=") {
		t.Fatalf("expected linkedin counts in ArchiveStatus: %s", statusTxt)
	}
}

func TestWave74ChunkMetaDateTSBackfillAndMediaStatsBookmarks(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	// Create minimal tables required by ReconcileDB, BackfillPostedDates, and MediaStats.
	for _, ddl := range []string{
		`CREATE TABLE watchlist(handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets(tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, posted_at TEXT, posted_ts INTEGER, content_state TEXT, ai_class TEXT, ai_summary TEXT, clean_text TEXT, raw_text TEXT, thread_id TEXT, quote_tweet_id TEXT, reply_to_tweet_id TEXT, unread_media INTEGER DEFAULT 0, is_bookmarked INTEGER NOT NULL DEFAULT 0, bookmarked_at TEXT, model_name TEXT)`,
		`CREATE TABLE articles(article_id TEXT PRIMARY KEY, author_id TEXT, author_handle TEXT, title TEXT, raw_text TEXT, text TEXT, content_state TEXT, linked_tweet_id TEXT)`,
		`CREATE TABLE authors(author_id TEXT PRIMARY KEY, handle TEXT, name TEXT, updated_at TEXT)`,
		`CREATE TABLE youtube_channels(channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 0, author_id TEXT)`,
		`CREATE TABLE videos(video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_at TEXT, published_ts INTEGER, transcript_status TEXT, transcript_error TEXT, retry_attempts INTEGER DEFAULT 0, retry_after TEXT)`,
		`CREATE TABLE transcripts(video_id TEXT, language TEXT, is_generated INTEGER, content_state TEXT, text TEXT, model_name TEXT)`,
		`CREATE TABLE chunk_meta(gid INTEGER PRIMARY KEY, source TEXT, parent TEXT, box TEXT, idx INTEGER, kind TEXT, ref TEXT, author_id TEXT, author TEXT, title TEXT, url TEXT, date_ts INTEGER, state TEXT, thread_id TEXT, start_ms INTEGER, end_ms INTEGER, ai INTEGER, usable INTEGER, text TEXT)`,
		`CREATE TABLE extra_vecs(source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body)`,
		`CREATE TABLE runs(run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, status TEXT, started_at TEXT, finished_at TEXT, counts TEXT, errors TEXT)`,
		`CREATE TABLE errors(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, source TEXT, facet TEXT, code TEXT, message TEXT, item_id TEXT, resolved INTEGER DEFAULT 0, retryable INTEGER DEFAULT 1, first_seen_at TEXT, last_seen_at TEXT, occurrences INTEGER DEFAULT 1, stale INTEGER DEFAULT 0)`,
	} {
		if _, err := db.ExecArgs(ddl); err != nil {
			t.Fatalf("ddl failed: %v", err)
		}
	}
	EnsureMediaSchema(db)

	ts := time.Date(2026, 12, 10, 12, 0, 0, 0, time.UTC).Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_handle')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, posted_at, posted_ts, content_state, ai_class, clean_text, raw_text, is_bookmarked)
		VALUES ('1900000000000000001', '@watched_handle', '2026-12-10T12:00:00Z', ?, 'complete', 'keep', 'Deliverability benchmark tweet', 'Deliverability benchmark tweet', 0)`, ts)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, idx, kind, ref, author, date_ts, state, ai, usable, text)
		VALUES (1, 'tweet:1900000000000000001', 0, 'tweet', 'tweet:1900000000000000001', '@watched_handle', NULL, 'complete', 0, 1, 'Deliverability benchmark tweet')`)

	// Bookmarked tweet from non-watchlist author with pending media download.
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, posted_at, posted_ts, content_state, ai_class, clean_text, raw_text, is_bookmarked)
		VALUES ('1900000000000000002', '@stranger_bm', '2026-12-10T12:00:00Z', ?, 'complete', 'keep', 'Bookmarked screenshot tweet', 'Bookmarked screenshot tweet', 1)`, ts)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url)
		VALUES ('1900000000000000002', 0, 'photo', 'https://pbs.twimg.com/bm.jpg')`)

	// 1. MediaStats must include bookmarked non-watchlist tweet in pending_download.
	eng := &Engine{DB: db, DataDir: dir}
	ms := eng.MediaStats()
	if ms["pending_download"] != int64(1) {
		t.Fatalf("expected MediaStats pending_download=1 for bookmarked non-watchlist tweet, got %+v", ms)
	}

	// 2. ReconcileDB must backfill chunk_meta.date_ts from tweets.posted_ts.
	recStats, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB error: %v", err)
	}
	if recStats["chunk_meta_date_ts_backfilled"] != 1 {
		t.Fatalf("expected chunk_meta_date_ts_backfilled=1, got %+v", recStats)
	}
	var gotTS int64
	_ = db.Query(`SELECT COALESCE(date_ts, 0) FROM chunk_meta WHERE gid = 1`, func(st *sqlite.Stmt) error {
		gotTS = st.ColumnInt64(0)
		return nil
	})
	if gotTS != ts {
		t.Fatalf("expected chunk_meta.date_ts=%d after ReconcileDB, got %d", ts, gotTS)
	}

	// 3. Reset chunk_meta.date_ts to NULL and verify BackfillPostedDates also heals it.
	_, _ = db.ExecArgs(`UPDATE chunk_meta SET date_ts = NULL WHERE gid = 1`)
	bfStats, err := BackfillPostedDates(dir)
	if err != nil {
		t.Fatalf("BackfillPostedDates error: %v", err)
	}
	if bfStats["chunk_meta_dates_backfilled"] != int64(1) {
		t.Fatalf("expected chunk_meta_dates_backfilled=1, got %+v", bfStats)
	}
}
