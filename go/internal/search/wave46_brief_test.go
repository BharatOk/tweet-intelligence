package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func setupWave46DB(t *testing.T) *sqlite.DB {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave46.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, url TEXT, author_handle TEXT, author_name TEXT,
			posted_ts INTEGER, content_state TEXT, ai_summary TEXT, clean_text TEXT,
			raw_text TEXT, ai_class TEXT, thread_id TEXT
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT DEFAULT 'photo',
			remote_url TEXT DEFAULT '', local_path TEXT DEFAULT '', vision_summary TEXT DEFAULT '',
			ocr_text TEXT DEFAULT '', PRIMARY KEY (tweet_id, media_index)
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, coverage_state TEXT,
			updated_ts INTEGER, ai_summary TEXT, members TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, url TEXT, author_handle TEXT, author_name TEXT,
			title TEXT, published_ts INTEGER, content_state TEXT, ai_summary TEXT,
			text TEXT, raw_text TEXT
		)`,
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT,
			published_ts INTEGER, transcript_status TEXT DEFAULT 'complete'
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			title TEXT, text TEXT, fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT,
			PRIMARY KEY (video_id, language, is_generated)
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			t.Fatalf("schema %s: %v", s, err)
		}
	}
	return db
}

func TestWave46_BriefBundleParityVisualsBoxesEnabledConvergence(t *testing.T) {
	db := setupWave46DB(t)
	now := time.Now().Unix()

	// Watched A30 handle vs unwatched stranger handle
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailpro')`)

	// High-niche watched long post (should outrank generic newer post via scoreItem)
	nichePost := strings.Repeat("Cold email deliverability and warmup domain rotation boosted our reply rate across outbound campaigns. ", 4)
	genericPost := strings.Repeat("Just grabbed coffee and walked around the neighborhood thinking about productivity habits today. ", 4)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_generic', 'https://x.com/coldemailpro/status/1', '@coldemailpro', 'Cold Email Pro', ?, 'complete', 'Coffee walk reflection', ?, ?, 'keep', '')`,
		now-60, genericPost, genericPost)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_niche', 'https://x.com/coldemailpro/status/2', '@coldemailpro', 'Cold Email Pro', ?, 'complete', 'Cold email deliverability and warmup benchmarks', ?, ?, 'keep', '')`,
		now-3600, nichePost, nichePost)

	// Unwatched stranger tweet + media (must be excluded from both posts and visuals)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_stranger', 'https://x.com/stranger/status/3', '@stranger', 'Stranger', ?, 'complete', 'Stranger cold email deliverability', ?, ?, 'keep', '')`,
		now-120, nichePost, nichePost)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_stranger', 0, 'photo', 'https://pbs.twimg.com/stranger.jpg', '/data/stranger.jpg', 'Stranger deliverability chart', '')`)

	// Watched A30 tweet with Vision LLM summary (must appear in visuals) + one without vision_summary (must be excluded)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_niche', 0, 'photo', 'https://pbs.twimg.com/niche.jpg', '/data/media/niche_chart.png', 'Dashboard screenshot showing 94% primary inbox placement after warmup', '')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media VALUES ('tw_generic', 0, 'photo', 'https://pbs.twimg.com/empty.jpg', '/data/media/empty.png', '', 'ignored ocr only')`)

	// Partial watched tweet (must appear in gaps)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_partial', 'https://x.com/coldemailpro/status/4', '@coldemailpro', 'Cold Email Pro', ?, 'partial', '', 'Short partial note', 'Short partial note', 'keep', '')`,
		now-180)

	// Enabled YouTube channel with canonical {"boxes":[...]} topic_boxes mentioning deliverability & warmup
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_on', 'LeadGen Lab', '@leadgenlab', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_on', 'ch_on', 'https://www.youtube.com/watch?v=vid_on', '2026 Outbound Playbook', ?, 'complete')`, now-1800)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('vid_on', 'en', 0, '2026 Outbound Playbook', 'Full transcript covering deliverability and inbox placement.', ?, 'complete', ?)`,
		now-1800, `{"boxes":[{"id":"b0","description":"Intro chatter","unclassified":true,"chunks":[0]},{"id":"b1","description":"Domain warmup and deliverability checklist for cold email","unclassified":false,"chunks":[1,2]}]}`)

	// Disabled YouTube channel (enabled=0) MUST be filtered out
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_off', 'Disabled Channel', '@disabledch', 0)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_off', 'ch_off', 'https://www.youtube.com/watch?v=vid_off', 'Disabled Video Should Not Appear', ?, 'complete')`, now-300)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('vid_off', 'en', 0, 'Disabled Video Should Not Appear', 'Cold email deliverability secret', ?, 'complete', ?)`,
		now-300, `{"boxes":[{"id":"b1","description":"Disabled box","unclassified":false,"chunks":[0]}]}`)

	eng := &Engine{DB: db}
	txt, sections, gaps := eng.BriefBundle(24)

	// 1. Single-pass parity: DailyBrief and BriefSections match BriefBundle exactly
	if gotTxt := eng.DailyBrief(24); gotTxt != txt {
		t.Fatalf("DailyBrief diverged from BriefBundle text")
	}
	gotSec, gotGaps := eng.BriefSections(24)
	if len(gotGaps) != len(gaps) || len(gaps) != 1 || !strings.Contains(gaps[0], "tweet:tw_partial") {
		t.Fatalf("expected 1 gap for tw_partial, got bundle=%v sections=%v", gaps, gotGaps)
	}
	for _, key := range []string{"articles", "posts", "quick", "threads", "videos", "visuals", "convergence"} {
		if len(gotSec[key]) != len(sections[key]) {
			t.Fatalf("section %s count mismatch: bundle=%d briefSections=%d", key, len(sections[key]), len(gotSec[key]))
		}
	}

	// 2. scoreItem ranking: tw_niche ranks ahead of newer tw_generic in BOTH sections and text; stranger excluded
	posts := sections["posts"]
	if len(posts) != 2 {
		t.Fatalf("expected 2 watched posts (excluding stranger), got %d: %+v", len(posts), posts)
	}
	if posts[0]["ref"] != "tweet:tw_niche" {
		t.Fatalf("expected tw_niche to rank first via scoreItem, got %v", posts[0]["ref"])
	}
	if strings.Contains(txt, "tw_stranger") {
		t.Fatalf("unwatched stranger leaked into brief text:\n%s", txt)
	}
	if strings.Index(txt, "tweet:tw_niche") > strings.Index(txt, "tweet:tw_generic") {
		t.Fatalf("expected tw_niche before tw_generic in brief text:\n%s", txt)
	}

	// 3. Visuals: includes watched tweet_media with vision_summary, excludes stranger and empty vision_summary
	visuals := sections["visuals"]
	if len(visuals) != 1 {
		t.Fatalf("expected 1 watched visual with vision_summary, got %d: %+v", len(visuals), visuals)
	}
	if visuals[0]["ref"] != "tweet:tw_niche" || visuals[0]["serve_url"] != "/v1/media/x/niche_chart.png" {
		t.Fatalf("unexpected visual entry: %+v", visuals[0])
	}
	if !strings.Contains(txt, "VISUAL HIGHLIGHTS") || !strings.Contains(txt, "94% primary inbox placement") {
		t.Fatalf("expected VISUAL HIGHLIGHTS in brief text:\n%s", txt)
	}

	// 4. YouTube: enabled=1 filter excludes vid_off, and canonical {"boxes":[...]} parses non-unclassified box
	videos := sections["videos"]
	if len(videos) != 1 {
		t.Fatalf("expected 1 enabled video, got %d: %+v", len(videos), videos)
	}
	if videos[0]["ref"] != "youtube:vid_on:en:False" {
		t.Fatalf("unexpected video ref: %v", videos[0]["ref"])
	}
	tb, _ := videos[0]["topic_boxes"].([]string)
	if len(tb) != 1 || !strings.Contains(tb[0], "Domain warmup and deliverability checklist") {
		t.Fatalf("expected canonical topic_boxes parsed (excluding unclassified), got: %+v", tb)
	}
	if strings.Contains(txt, "vid_off") || strings.Contains(txt, "Disabled Video") {
		t.Fatalf("disabled YouTube channel leaked into brief text:\n%s", txt)
	}
	if !strings.Contains(txt, "Domain warmup and deliverability checklist") {
		t.Fatalf("expected parsed topic_box in brief text:\n%s", txt)
	}

	// 5. Cross-platform convergence: detects niche GTM terms shared by X and YouTube
	conv := sections["convergence"]
	if len(conv) == 0 {
		t.Fatalf("expected cross-platform convergence entries, got none")
	}
	foundDeliverability := false
	for _, c := range conv {
		if c["topic"] == "deliverability" {
			foundDeliverability = true
			if c["x_count"].(int) < 1 || c["yt_count"].(int) < 1 {
				t.Fatalf("expected x_count>=1 and yt_count>=1 for deliverability, got %+v", c)
			}
		}
	}
	if !foundDeliverability {
		t.Fatalf("expected 'deliverability' in convergence section, got: %+v", conv)
	}
	if !strings.Contains(txt, "CROSS-PLATFORM CONVERGENCE") || !strings.Contains(txt, "deliverability") {
		t.Fatalf("expected CROSS-PLATFORM CONVERGENCE in brief text:\n%s", txt)
	}
}
