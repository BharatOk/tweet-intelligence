package search

import (
	"encoding/json"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave71DailyBriefExcludesRawRetweets(t *testing.T) {
	db := setupWave46DB(t)
	now := time.Now().Unix()

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailpro')`)

	// Normal short keep tweet (should appear in IN BRIEF and converge on "deliverability").
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_keep', 'https://x.com/coldemailpro/status/10', '@coldemailpro', 'Cold Email Pro', ?, 'complete', '', 'Cold email deliverability checklist for inbox placement.', 'Cold email deliverability checklist for inbox placement.', 'keep', '')`, now-120)

	// Raw RT short tweet (mentions "warmup" and "deliverability" — MUST be excluded from IN BRIEF & CONVERGENCE).
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_rt_short', 'https://x.com/coldemailpro/status/11', '@coldemailpro', 'Cold Email Pro', ?, 'complete', '', 'RT @otherguy: Domain warmup and deliverability hack for cold email', 'RT @otherguy: Domain warmup and deliverability hack for cold email', 'keep', '')`, now-60)

	// Raw RT long tweet (MUST be excluded from WHAT EXPERTS ARE SAYING / posts).
	longRT := "RT @otherguy: " + strings.Repeat("Outbound cold email prospecting pipeline sequence copywriting ", 6)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_rt_long', 'https://x.com/coldemailpro/status/12', '@coldemailpro', 'Cold Email Pro', ?, 'complete', '', ?, ?, 'keep', '')`, now-90, longRT, longRT)

	// Raw RT thread (MUST be excluded from THREADS).
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('tw_rt_th', 'https://x.com/coldemailpro/status/13', '@coldemailpro', 'Cold Email Pro', ?, 'complete', '', 'RT @otherguy: Thread on warmup', 'RT @otherguy: Thread on warmup', 'keep', 'th_rt')`, now-150)
	_, _ = db.ExecArgs(`INSERT INTO threads VALUES ('th_rt', 'tw_rt_th', 'complete', ?, '', '[{"text":"RT @otherguy: Thread on warmup"}]')`, now-150)

	// Enabled YouTube video mentioning both "deliverability" and "warmup".
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_w71', 'LeadGen Lab', '@leadgenlab', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_w71', 'ch_w71', 'https://www.youtube.com/watch?v=vid_w71', 'Deliverability and Warmup Guide', ?, 'complete')`, now-300)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('vid_w71', 'en', 0, 'Deliverability and Warmup Guide', 'Full breakdown of domain warmup and inbox deliverability.', ?, 'complete', '{"boxes":[{"id":"b1","description":"Domain warmup and deliverability","unclassified":false,"chunks":[0]}]}')`, now-300)

	eng := &Engine{DB: db}
	txt, sections, _ := eng.BriefBundle(24)
	brief := eng.DailyBrief(24)
	if brief != txt {
		t.Fatalf("DailyBrief diverged from BriefBundle")
	}

	// Verify no RT @ rows leaked into rendered DailyBrief text.
	for _, forbidden := range []string{"RT @otherguy", "tweet:tw_rt_short", "tweet:tw_rt_long", "thread:th_rt"} {
		if strings.Contains(brief, forbidden) {
			t.Fatalf("DailyBrief leaked raw retweet %q:\n%s", forbidden, brief)
		}
	}

	// Verify IN BRIEF (quick) has tw_keep and not tw_rt_short.
	foundKeep := false
	for _, row := range sections["quick"] {
		if row["ref"] == "tweet:tw_keep" {
			foundKeep = true
		}
		if row["ref"] == "tweet:tw_rt_short" {
			t.Fatalf("raw RT leaked into sections[quick]: %+v", row)
		}
	}
	if !foundKeep {
		t.Fatalf("expected tweet:tw_keep in sections[quick], got %+v", sections["quick"])
	}
	if len(sections["posts"]) != 0 {
		t.Fatalf("expected 0 posts (raw RT long tweet must be excluded), got %+v", sections["posts"])
	}
	if len(sections["threads"]) != 0 {
		t.Fatalf("expected 0 threads (raw RT thread must be excluded), got %+v", sections["threads"])
	}

	// Verify CROSS-PLATFORM CONVERGENCE excludes "warmup" (only present in RT) and keeps "deliverability" (from tw_keep).
	foundDeliverability := false
	for _, c := range sections["convergence"] {
		topic, _ := c["topic"].(string)
		if topic == "warmup" {
			t.Fatalf("convergence leaked RT-only topic 'warmup': %+v", c)
		}
		if topic == "deliverability" {
			foundDeliverability = true
			if xRefs, ok := c["x_refs"].([]string); ok {
				for _, r := range xRefs {
					if r == "tweet:tw_rt_short" || r == "tweet:tw_rt_long" {
						t.Fatalf("convergence x_refs leaked raw RT %q: %v", r, xRefs)
					}
				}
			}
		}
	}
	if !foundDeliverability {
		t.Fatalf("expected 'deliverability' convergence from tw_keep + vid_w71, got %+v", sections["convergence"])
	}
}

func TestWave71GetChannelVideosHTTPReturnsRetryAfter(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w71_chan.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	for _, stmt := range []string{
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, url TEXT,
			published_at TEXT, published_ts INTEGER, transcript_status TEXT,
			transcript_error TEXT, content_kind TEXT, retry_after TEXT
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			content_sha256 TEXT, fetched_at TEXT, content_state TEXT, model_name TEXT, text TEXT,
			PRIMARY KEY (video_id, language, is_generated)
		)`,
	} {
		if err := db.Exec(stmt); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}

	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, name, handle, enabled) VALUES ('UC_w71', 'Wave71 Channel', '@w71ch', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, url, published_at, published_ts, transcript_status, transcript_error, content_kind, retry_after) VALUES
		('vid_retry', 'UC_w71', 'Premiere Pending', 'https://www.youtube.com/watch?v=vid_retry', '2026-12-17T10:00:00Z', 1797501600, 'failed', 'upcoming_live', 'video', '2026-12-17T16:00:00Z'),
		('vid_done', 'UC_w71', 'Completed Video', 'https://www.youtube.com/watch?v=vid_done', '2026-12-16T10:00:00Z', 1797415200, 'complete', '', 'video', '')`)

	eng := &Engine{DB: db, DataDir: dir}
	doc, ok := eng.GetChannelVideosHTTP("UC_w71", 10, 0)
	if !ok {
		t.Fatalf("GetChannelVideosHTTP returned ok=false for existing channel")
	}
	raw, err := json.Marshal(doc)
	if err != nil {
		t.Fatalf("json.Marshal failed: %v", err)
	}
	if !strings.Contains(string(raw), `"retry_after":"2026-12-17T16:00:00Z"`) {
		t.Fatalf("expected retry_after timestamp in JSON, got: %s", string(raw))
	}

	var parsed struct {
		ChannelID string           `json:"channel_id"`
		Items     []map[string]any `json:"items"`
		Total     int              `json:"total"`
	}
	if err := json.Unmarshal(raw, &parsed); err != nil {
		t.Fatalf("json.Unmarshal failed: %v", err)
	}
	if parsed.Total != 2 || len(parsed.Items) != 2 {
		t.Fatalf("expected 2 items, got total=%d len=%d", parsed.Total, len(parsed.Items))
	}
	for _, it := range parsed.Items {
		if _, hasKey := it["retry_after"]; !hasKey {
			t.Fatalf("item missing retry_after key: %+v", it)
		}
		if it["video_id"] == "vid_retry" && it["retry_after"] != "2026-12-17T16:00:00Z" {
			t.Fatalf("vid_retry retry_after=%v want 2026-12-17T16:00:00Z", it["retry_after"])
		}
		if it["video_id"] == "vid_done" && it["retry_after"] != nil {
			t.Fatalf("vid_done retry_after=%v want nil", it["retry_after"])
		}
	}
}

func TestWave71CampaignDiagnoseYouTubeAuthorCap(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w71_diag.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })

	for _, stmt := range []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT,
			posted_ts INTEGER, likes INTEGER DEFAULT 0, ai_class TEXT,
			ai_summary TEXT, clean_text TEXT, raw_text TEXT
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, media_type TEXT DEFAULT 'photo',
			local_path TEXT DEFAULT '', vision_summary TEXT DEFAULT '', ocr_text TEXT DEFAULT '',
			PRIMARY KEY (tweet_id, media_index)
		)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL,
			text TEXT, topic_boxes TEXT, box_valid INTEGER DEFAULT 1,
			PRIMARY KEY (video_id, language, is_generated)
		)`,
	} {
		if err := db.Exec(stmt); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}

	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('enowoslawski'), ('otherexpert')`)
	// 3 tweets from @enowoslawski across sections 1-3 so authorCap["@enowoslawski"] hits 3.
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES
		('t1', '@ENowoslawski', 'Eric Nowoslawski', ?, 500, 'keep', 'Deliverability warmup bounce spf dkim fix 98% inbox', 'Deliverability warmup bounce spf dkim fix 98% inbox', ''),
		('t2', '@ENowoslawski', 'Eric Nowoslawski', ?, 400, 'keep', 'Targeting icp clay enrichment list lead waterfall', 'Targeting icp clay enrichment list lead waterfall', ''),
		('t3', '@ENowoslawski', 'Eric Nowoslawski', ?, 300, 'keep', 'Cold email copy offer cta reply rate 3.5% script', 'Cold email copy offer cta reply rate 3.5% script', '')`,
		now-100, now-200, now-300)

	// Eric's YouTube channel uses @ericnowoslawski -> CuratedXForYT maps to @enowoslawski!
	// Because @enowoslawski already has 3 X rows, his YouTube video must be capped out of Section 5,
	// while an uncapped channel (@otherexpert) still appears.
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES
		('UC_eric', 'Eric Nowoslawski', '@ericnowoslawski', 1),
		('UC_other', 'Other Expert', '@otherexpert', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES
		('vid_eric', 'UC_eric', 'Cold email reply rate deliverability breakdown', ?),
		('vid_other', 'UC_other', 'Cold email reply rate teardown', ?)`, now-50, now-60)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES
		('vid_eric', 'en', 0, 'Cold email reply rate deliverability guide', '{"boxes":[{"description":"Cold email reply rate deliverability","unclassified":false}]}', 1),
		('vid_other', 'en', 0, 'Cold email reply rate teardown', '{"boxes":[{"description":"Cold email reply rate teardown","unclassified":false}]}', 1)`)

	eng := &Engine{DB: db, DataDir: dir}
	diag := eng.CampaignDiagnose("low cold email reply rate", "", 30)
	if strings.Contains(diag, "youtube:vid_eric") {
		t.Fatalf("expected youtube:vid_eric to be capped (authorCap=3 via CuratedXForYT), got:\n%s", diag)
	}
	if !strings.Contains(diag, "youtube:vid_other") {
		t.Fatalf("expected uncapped youtube:vid_other in Section 5, got:\n%s", diag)
	}
}
