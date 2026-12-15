package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func openWave48TestEngine(t *testing.T) *Engine {
	t.Helper()
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("open sqlite: %v", err)
	}
	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT,
			raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, likes INTEGER DEFAULT 0,
			thread_id TEXT, content_state TEXT DEFAULT 'complete', ai_class TEXT, ai_summary TEXT, unread_media INTEGER DEFAULT 0
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, members TEXT, coverage_state TEXT, updated_ts INTEGER, ai_summary TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT,
			title TEXT, text TEXT, raw_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT,
			content_state TEXT, ai_summary TEXT, unread_media INTEGER DEFAULT 0
		)`,
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY, author_id TEXT, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_at TEXT,
			discovered_at TEXT, published_ts INTEGER, transcript_status TEXT
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			title TEXT, text TEXT, fetched_at TEXT, fetched_ts INTEGER, content_state TEXT DEFAULT 'complete',
			topic_boxes TEXT, box_valid INTEGER DEFAULT 0, chunk_spans TEXT DEFAULT '[]',
			PRIMARY KEY (video_id, language, is_generated)
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT, remote_url TEXT,
			local_path TEXT, vision_summary TEXT, ocr_text TEXT, alt_text TEXT,
			PRIMARY KEY (tweet_id, media_index)
		)`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema %q: %v", s, err)
		}
	}
	now := time.Now().Unix() - 1800
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_expert')`)
	// Enabled vs disabled YouTube channels
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, author_id, name, handle, enabled) VALUES ('ch_on','yt:on','Enabled Channel','@enabledch',1)`)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, author_id, name, handle, enabled) VALUES ('ch_off','yt:off','Disabled Channel','@disabledch',0)`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, url, title, published_at, published_ts, transcript_status) VALUES ('vid_on','ch_on','https://youtu.be/vid_on','Enabled Outbound Masterclass','2026-12-15',?,'complete')`, now)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, url, title, published_at, published_ts, transcript_status) VALUES ('vid_off','ch_off','https://youtu.be/vid_off','Disabled Channel Leak','2026-12-15',?,'complete')`, now)
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, title, text, fetched_ts, content_state, topic_boxes, box_valid, chunk_spans) VALUES ('vid_on','en',0,'Enabled Outbound Masterclass','Cold email deliverability details',?,'complete','[{"id":"b1","description":"Deliverability Setup","chunks":[0]}]',1,'[{"start_ms":0,"end_ms":60000,"text":"Cold email"}]')`, now)
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, title, text, fetched_ts, content_state) VALUES ('vid_off','en',0,'Disabled Channel Leak','Should never appear',?,'complete')`, now)

	// Watched keep tweet vs watched ad tweet with Vision LLM summaries
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, posted_ts, likes, ai_class, ai_summary) VALUES ('t_keep','watched_expert','Outbound reply rate chart',?,120,'keep','Outbound reply rate chart')`, now)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, posted_ts, likes, ai_class, ai_summary) VALUES ('t_ad','watched_expert','Buy our promo webinar now',?,500,'ad','Promo ad')`, now)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, local_path, vision_summary) VALUES ('t_keep',0,'media/x/t_keep_0.jpg','Keep dashboard showing 4.8% positive reply rate')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, local_path, vision_summary) VALUES ('t_ad',0,'media/x/t_ad_0.jpg','PROMO AD BANNER DISCOUNT 50%')`)

	return &Engine{DB: db, DataDir: dir}
}

func TestWave48_DisabledYouTubeExcludedAcrossSearchAndBriefs(t *testing.T) {
	eng := openWave48TestEngine(t)
	defer eng.DB.Close()

	// 1. emptyQueryBrowse excludes disabled YouTube channel and hydrates enabled transcript in batch
	res, err := eng.emptyQueryBrowse(SearchParams{Kind: "youtube", Limit: 10}, "youtube", "")
	if err != nil {
		t.Fatalf("emptyQueryBrowse: %v", err)
	}
	if len(res.Items) != 1 || res.Items[0]["id"] != "vid_on" {
		t.Fatalf("expected only enabled vid_on in emptyQueryBrowse, got %+v", res.Items)
	}
	if res.Items[0]["language"] != "en" {
		t.Fatalf("expected batched transcript language='en', got %+v", res.Items[0]["language"])
	}

	// 2. hydrateSources excludes disabled YouTube channel
	hyd := eng.hydrateSources([]string{"youtube:vid_on:en:False", "youtube:vid_off:en:False"}, "youtube", "", 0, "")
	if _, ok := hyd["youtube:vid_on:en:False"]; !ok {
		t.Fatalf("expected enabled vid_on to hydrate")
	}
	if _, ok := hyd["youtube:vid_off:en:False"]; ok {
		t.Fatalf("expected disabled vid_off to be excluded from hydrateSources")
	}

	// 3. DailyBrief excludes disabled YouTube channel and ad Visual Highlights
	brief := eng.DailyBrief(24)
	if strings.Contains(brief, "Disabled Channel Leak") {
		t.Fatalf("DailyBrief leaked disabled YouTube channel:\n%s", brief)
	}
	if strings.Contains(brief, "PROMO AD BANNER") {
		t.Fatalf("DailyBrief Visual Highlights leaked ad tweet:\n%s", brief)
	}
	if !strings.Contains(brief, "4.8% positive reply rate") {
		t.Fatalf("DailyBrief missing keep Visual Highlight:\n%s", brief)
	}

	// 4. BriefSections excludes disabled YouTube channel
	secs, _ := eng.BriefSections(24)
	for _, v := range secs["videos"] {
		if v["ref"] == "youtube:vid_off" {
			t.Fatalf("BriefSections leaked disabled YouTube channel: %+v", v)
		}
	}
}

func TestWave48_TrendingTopicsExcludesAdVisualHighlightsAndListBoxesLegacyArray(t *testing.T) {
	eng := openWave48TestEngine(t)
	defer eng.DB.Close()

	radar := eng.TrendingTopics(7, 8)
	if strings.Contains(radar, "PROMO AD BANNER") {
		t.Fatalf("TrendingTopics leaked ad tweet in Visual Highlights:\n%s", radar)
	}
	if !strings.Contains(radar, "4.8% positive reply rate") {
		t.Fatalf("TrendingTopics missing keep Visual Highlight:\n%s", radar)
	}

	boxesOut := eng.ListBoxes("vid_on")
	if !strings.Contains(boxesOut, "Deliverability Setup") {
		t.Fatalf("ListBoxes failed to parse legacy array topic_boxes:\n%s", boxesOut)
	}
}
