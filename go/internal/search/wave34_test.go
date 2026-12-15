package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestSnowflakeTimeAndBackfill(t *testing.T) {
	// Known real Snowflake ID: 1874243496643662200 -> late 2024 / early 2025
	tm, ok := SnowflakeTime("1874243496643662200")
	if !ok {
		t.Fatalf("expected valid SnowflakeTime")
	}
	if tm.Year() < 2024 || tm.Year() > 2026 {
		t.Fatalf("unexpected decoded year: %v", tm)
	}
	if _, ok := SnowflakeTime("12345"); ok {
		t.Fatalf("expected pre-Snowflake short ID to return false")
	}
	if _, ok := SnowflakeTime("not-a-number"); ok {
		t.Fatalf("expected non-numeric ID to return false")
	}

	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, posted_at TEXT, posted_ts INTEGER)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT, author_id TEXT, date_ts INTEGER, vec BLOB)`,
	} {
		if err := db.Exec(s); err != nil {
			db.Close()
			t.Fatalf("schema: %v", err)
		}
	}
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, posted_at, posted_ts) VALUES ('1874243496643662200', NULL, NULL)`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, posted_at, posted_ts) VALUES ('1874243496643662201', '', 0)`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, posted_at, posted_ts) VALUES ('1874243496643662202', '2026-12-01T00:00:00Z', 1796083200)`)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('tweet:1874243496643662200', 'tweet', 'u1', NULL, X'00')`)
	db.Close()

	stats, err := BackfillPostedDates(dir)
	if err != nil {
		t.Fatalf("BackfillPostedDates failed: %v", err)
	}
	if stats["updated"].(int) != 2 {
		t.Fatalf("expected updated=2, got %v", stats["updated"])
	}
	if stats["remaining_null"].(int64) != 0 {
		t.Fatalf("expected remaining_null=0, got %v", stats["remaining_null"])
	}
}

func TestPinsLifecycleAndFormatting(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "pins.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, clean_text TEXT, raw_text TEXT, ai_summary TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, title TEXT, ai_summary TEXT)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('999001','ericnowoslawski','Eric','Cold email warmup checklist','Cold email warmup checklist','Domain warmup checklist for 3x reply rate')`)
	_, _ = db.ExecArgs(`INSERT INTO articles VALUES ('art1','NickSaraev','Nick','Clay Waterfall Playbook','How to enrich 10k leads')`)

	eng := &Engine{DB: db, DataDir: dir}
	p1, err := eng.PinItem("tweet:999001", "Use for Q1 outbound", "deliverability")
	if err != nil {
		t.Fatalf("PinItem tweet failed: %v", err)
	}
	if p1.Author != "@ericnowoslawski" || !strings.Contains(p1.Title, "Domain warmup") {
		t.Fatalf("unexpected pin enrichment: %+v", p1)
	}
	_, err = eng.PinItem("article:art1", "Agency enrichment SOP", "clay")
	if err != nil {
		t.Fatalf("PinItem article failed: %v", err)
	}

	all := eng.ListPins("", 10)
	if len(all) != 2 {
		t.Fatalf("expected 2 pins, got %d", len(all))
	}
	clayOnly := eng.ListPins("clay", 10)
	if len(clayOnly) != 1 || clayOnly[0].Ref != "article:art1" {
		t.Fatalf("expected 1 clay pin, got %+v", clayOnly)
	}
	fmtOut := eng.FormatPinnedPlaybooks("", 10)
	for _, want := range []string{"PINNED PLAYBOOKS (2 saved)", "tweet:999001", "article:art1", "Use for Q1 outbound"} {
		if !strings.Contains(fmtOut, want) {
			t.Fatalf("FormatPinnedPlaybooks missing %q:\n%s", want, fmtOut)
		}
	}

	removed, err := eng.UnpinItem("tweet:999001")
	if err != nil || !removed {
		t.Fatalf("expected UnpinItem removed=true, got %v, %v", removed, err)
	}
	if len(eng.ListPins("", 10)) != 1 {
		t.Fatalf("expected 1 pin remaining after unpin")
	}
}

func TestExpertDossierCrossPlatform(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "dossier.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, clean_text TEXT, raw_text TEXT, ai_summary TEXT, posted_ts INTEGER, likes INTEGER, ai_class TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_handle TEXT, title TEXT, text TEXT, raw_text TEXT, ai_summary TEXT, published_ts INTEGER)`,
		`CREATE TABLE tweet_media (tweet_id TEXT NOT NULL, media_index INTEGER NOT NULL, vision_summary TEXT, ocr_text TEXT, PRIMARY KEY (tweet_id, media_index))`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, duration_ms INTEGER, published_ts INTEGER)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, box_valid INTEGER DEFAULT 0, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('nicksaraev','2026-12-15T00:00:00Z')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('t1','NickSaraev','Nick Saraev','Clay table architecture','Clay table architecture','Clay enrichment table blueprint',?,120,'keep')`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('t2','NickSaraev','Nick Saraev','Buy my merch','Buy my merch','',?,5,'ad')`, now-1800)
	_, _ = db.ExecArgs(`INSERT INTO articles VALUES ('a1','NickSaraev','Cold Email OS','Full guide to cold email outbound systems, deliverability warmup, sequencing, enrichment, inbox placement and reply handling at scale.','Full guide','Complete agency outbound OS',?)`, now-7200)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media VALUES ('t1',0,'Flowchart of 4-step Clay enrichment waterfall','TOTAL CONTACTS -> VERIFY -> SEND')`)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_nick','Nick Saraev','@nicksaraev',1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('v_nick1','ch_nick','Make.com + Clay Full Build',1800000,?)`, now-86400)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('v_nick1','en',0,1)`)

	eng := &Engine{DB: db, DataDir: dir}
	_, _ = eng.PinItem("tweet:t1", "Core blueprint", "clay")

	out := eng.ExpertDossier("@NickSaraev", 30, 8)
	for _, want := range []string{
		"EXPERT DOSSIER: Nick Saraev (@NickSaraev)",
		"WATCHED [A30]",
		"== Pinned Playbooks ==",
		"== X Articles ==",
		"Cold Email OS",
		"== Top & Recent X Posts ==",
		"[img:1 vision]",
		"== Visual & Screenshot Frameworks ==",
		"Flowchart of 4-step Clay enrichment waterfall",
		"== YouTube (Nick Saraev) ==",
		"Make.com + Clay Full Build",
	} {
		if !strings.Contains(out, want) {
			t.Fatalf("ExpertDossier missing %q:\n%s", want, out)
		}
	}
	if strings.Contains(out, "Buy my merch") {
		t.Fatalf("ExpertDossier leaked ad tweet:\n%s", out)
	}
}
