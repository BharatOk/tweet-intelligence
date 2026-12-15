package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func openWave53TestDB(t *testing.T) (*Engine, func()) {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave53.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT,
			posted_ts INTEGER, likes INTEGER DEFAULT 0,
			clean_text TEXT, raw_text TEXT, url TEXT,
			ai_summary TEXT, ai_class TEXT, thread_id TEXT, content_state TEXT
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY, title TEXT, url TEXT, author_handle TEXT, author_name TEXT,
			published_ts INTEGER, ai_summary TEXT, text TEXT, raw_text TEXT, content_state TEXT
		)`,
		`CREATE TABLE tweet_media (
			tweet_id TEXT, media_index INTEGER DEFAULT 0,
			vision_summary TEXT, ocr_text TEXT, alt_text TEXT, local_path TEXT
		)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE transcripts (
			video_id TEXT, language TEXT, is_generated INTEGER, title TEXT, text TEXT,
			fetched_ts INTEGER, content_state TEXT, topic_boxes TEXT, box_valid INTEGER DEFAULT 0
		)`,
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s); err != nil {
			db.Close()
			t.Fatalf("schema %s: %v", s, err)
		}
	}
	return &Engine{DB: db}, func() { db.Close() }
}

func TestWave53_MatchTopicBoxSelectsBestNonUnclassified(t *testing.T) {
	raw := `{"boxes":[
		{"id":"b0","description":"Intro chatter","unclassified":true},
		{"id":"b1","description":"General agency hiring overview"},
		{"id":"b2","description":"Cold email deliverability and DNS warmup architecture"}
	]}`
	got, hits := matchTopicBox(raw, []string{"deliverability", "warmup"})
	if hits != 2 || !strings.Contains(got, "DNS warmup") {
		t.Fatalf("expected best matching box with 2 hits, got hits=%d desc=%q", hits, got)
	}
	legacy := `[{"title":"Legacy DMARC rotation checklist"}]`
	got2, hits2 := matchTopicBox(legacy, []string{"dmarc"})
	if hits2 != 1 || !strings.Contains(got2, "DMARC") {
		t.Fatalf("expected legacy array box match, got hits=%d desc=%q", hits2, got2)
	}
}

func TestWave53_HookBankSummaryMatchDedupeAndVisualTag(t *testing.T) {
	eng, cleanup := openWave53TestDB(t)
	defer cleanup()

	now := time.Now().Unix()
	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist VALUES ('alex')`)
	// Matches "deliverability" ONLY in ai_summary (clean_text does not contain the word) + has Vision summary.
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t1','alex','Alex Berman',?,500,'Stop sending 50 emails per inbox.','Stop sending 50 emails per inbox.','https://x.com/alex/status/t1','Cold email deliverability rule for inbox placement','keep','','complete')`, now-3600)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('t1',0,'Dashboard showing 98% inbox placement','','','/tmp/1.jpg')`)
	// Duplicate normalized hook should be deduplicated.
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t2','alex','Alex Berman',?,120,'Stop sending 50 emails per inbox!','Stop sending 50 emails per inbox!','https://x.com/alex/status/t2','Deliverability reminder','keep','','complete')`, now-7200)

	out := eng.HookBank("deliverability", 30, 10)
	if !strings.Contains(out, "Stop sending 50 emails per inbox.") {
		t.Fatalf("expected ai_summary-matched hook to appear, got:\n%s", out)
	}
	if !strings.Contains(out, "[+visual]") {
		t.Fatalf("expected [+visual] tag on Vision-backed hook, got:\n%s", out)
	}
	if strings.Contains(out, "tweet:t2") {
		t.Fatalf("expected duplicate normalized hook t2 to be deduplicated, got:\n%s", out)
	}
}

func TestWave53_TrendingTopicsDedupesVisualsAndIncludesYouTube(t *testing.T) {
	eng, cleanup := openWave53TestDB(t)
	defer cleanup()

	// Empty state returns helpful wider-window hint instead of dead-end footer.
	emptyOut := eng.TrendingTopics(7, 10)
	if !strings.Contains(emptyOut, "Try a wider window") {
		t.Fatalf("expected helpful empty-state hint, got:\n%s", emptyOut)
	}

	now := time.Now().Unix()
	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist VALUES ('eric')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t10','eric','Eric Nowoslawski',?,200,'Clay waterfall for cold email enrichment','Clay waterfall','https://x.com/eric/status/t10','Clay enrichment','keep','','complete')`, now-3600)
	// 3 images on the same tweet should only produce 1 visual highlight row.
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('t10',0,'Slide 1 Clay waterfall','','','/tmp/a.jpg')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('t10',1,'Slide 2 Clay waterfall','','','/tmp/b.jpg')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('t10',2,'Slide 3 Clay waterfall','','','/tmp/c.jpg')`)

	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1','LeadGen Jay','@leadgenjay',1)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch2','Disabled Channel','@disabled',0)`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid1','ch1','https://youtu.be/vid1','2026 Cold Email Stack',?,'complete')`, now-7200)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_unboxed','ch1','https://youtu.be/vid_unboxed','Newer Unboxed Stream',?,'pending')`, now-1200)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid2','ch2','https://youtu.be/vid2','Should Be Hidden',?,'complete')`, now-3600)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid1','en',0,'2026 Cold Email Stack','cold email deliverability',?,'complete',?,1)`,
		now-7200, `{"boxes":[{"id":"b1","description":"Inbox warmup and rotating domains"}]}`)

	out := eng.TrendingTopics(7, 10)
	if strings.Count(out, "ref: tweet:t10") != 2 {
		t.Fatalf("expected t10 once in highest-signal + once deduplicated in visuals (2 refs), got:\n%s", out)
	}
	if !strings.Contains(out, "== Recent YouTube Releases (Topic Boxes) ==") || !strings.Contains(out, "Inbox warmup and rotating domains") {
		t.Fatalf("expected YouTube topic box section, got:\n%s", out)
	}
	if strings.Index(out, "youtube:vid1") > strings.Index(out, "youtube:vid_unboxed") {
		t.Fatalf("expected boxed vid1 to sort ahead of newer unboxed vid_unboxed, got:\n%s", out)
	}
	if strings.Contains(out, "Should Be Hidden") {
		t.Fatalf("disabled YouTube channel leaked into TrendingTopics:\n%s", out)
	}
}

func TestWave53_ComparePlaybookDiagnoseIncludeYouTubeBoxes(t *testing.T) {
	eng, cleanup := openWave53TestDB(t)
	defer cleanup()

	now := time.Now().Unix()
	_, _ = eng.DB.ExecArgs(`INSERT INTO watchlist VALUES ('nick')`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweets VALUES ('t20','nick','Nick Abraham',?,90,'Short post','Raw text mentioning bounce rate spike','https://x.com/nick/status/t20','Bounce spike fix','keep','','complete')`, now-3600)
	_, _ = eng.DB.ExecArgs(`INSERT INTO tweet_media VALUES ('t20',0,'','','Alt text chart of bounce rate and deliverability','/tmp/20.jpg')`)

	_, _ = eng.DB.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1','Outbound Lab','@outboundlab',1)`)
	// Newer video matches only 1 token ("email"); older video matches both "bounce" + "deliverability" in topic_boxes.
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_weak','ch1','https://youtu.be/vid_weak','Email Agency Mindset',?,'complete')`, now-1800)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_weak','en',0,'Email Agency Mindset','general email mindset',?,'complete',?,1)`,
		now-1800, `{"boxes":[{"id":"b1","description":"Mindset and habits"}]}`)
	_, _ = eng.DB.ExecArgs(`INSERT INTO videos VALUES ('vid_strong','ch1','https://youtu.be/vid_strong','Fixing High Bounce Rates',?,'complete')`, now-7200)
	_, _ = eng.DB.ExecArgs(`INSERT INTO transcripts VALUES ('vid_strong','en',0,'Fixing High Bounce Rates','high bounce rate deliverability diagnostics',?,'complete',?,1)`,
		now-7200, `{"boxes":[{"id":"b1","description":"Intro"},{"id":"b2","description":"Bounce rate deliverability recovery checklist"}]}`)

	cmp := eng.CompareExperts("bounce deliverability", "", 30, 5)
	if !strings.Contains(cmp, "Nick Abraham (@nick)") {
		t.Fatalf("expected formatted Name (@handle) on Vision hit, got:\n%s", cmp)
	}
	if !strings.Contains(cmp, "Bounce rate deliverability recovery checklist") {
		t.Fatalf("expected YouTube topic box in CompareExperts, got:\n%s", cmp)
	}

	pb := eng.PlaybookSynthesis("bounce deliverability", 30, 1500)
	if !strings.Contains(pb, "vid_strong") || !strings.Contains(pb, "Bounce rate deliverability recovery checklist") {
		t.Fatalf("expected multi-token YouTube playbook with best topic box, got:\n%s", pb)
	}

	diag := eng.CampaignDiagnose("high bounce rate deliverability", "", 30)
	if !strings.Contains(diag, "== 5. YouTube Diagnostic Breakdowns (Topic Boxes) ==") || !strings.Contains(diag, "vid_strong") {
		t.Fatalf("expected YouTube diagnostic section in CampaignDiagnose, got:\n%s", diag)
	}
}
