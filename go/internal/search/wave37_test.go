package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestCampaignDiagnoseAndHookBank(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "wave37.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, clean_text TEXT, raw_text TEXT, ai_summary TEXT, ai_class TEXT, likes INTEGER, posted_ts INTEGER)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, title TEXT, text TEXT, raw_text TEXT, ai_summary TEXT, published_ts INTEGER)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureMediaSchema(db)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('ENowoslawski'), ('MitchellKeller_')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('d1','@ENowoslawski','Eric','Cold email reply rate stuck at 0.6%? Check inbox placement and SPF DKIM DMARC warmup first.','raw','Fix 0.6% reply rate by auditing SPF DKIM inbox placement and warmup','keep',240,?)`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('d2','MitchellKeller_','Mitchell','Most low reply rates are a targeting and list enrichment problem, not copy. Use Clay waterfall verification.','raw','Low reply rate caused by bad ICP targeting and list enrichment','keep',180,?)`, now-7200)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('d3','@ENowoslawski','Eric','Your cold email offer and CTA need a frictionless soft ask to double positive replies.','raw','Cold email copy offer and soft CTA doubles replies','keep',310,?)`, now-10800)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('d4','stranger_spam','Stranger','Cold email reply rate spam offer','raw','Cold email reply rate spam','keep',999,?)`, now-1000)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, remote_url, vision_summary) VALUES ('d1', 0, 'https://pbs.twimg.com/media/z.jpg', 'Deliverability benchmark table comparing 0.6% vs 3.8% reply rate across warmup domains')`)

	eng := &Engine{DB: db, DataDir: dir}

	diag := eng.CampaignDiagnose("0.6% cold email reply rate", "B2B SaaS", 30)
	for _, want := range []string{"CAMPAIGN DIAGNOSTIC PACK", "Deliverability & Infra", "Targeting & List Enrichment", "Copy, Offer & CTA", "Visual Benchmarks", "tweet:d1", "tweet:d2", "tweet:d3"} {
		if !strings.Contains(diag, want) {
			t.Fatalf("CampaignDiagnose missing %q:\n%s", want, diag)
		}
	}
	if strings.Contains(diag, "stranger_spam") {
		t.Fatalf("CampaignDiagnose leaked stranger:\n%s", diag)
	}

	hooks := eng.HookBank("cold email", 30, 5)
	for _, want := range []string{"GTM HOOK BANK", "tweet:d3", "tweet:d1", "@ENowoslawski"} {
		if !strings.Contains(hooks, want) {
			t.Fatalf("HookBank missing %q:\n%s", want, hooks)
		}
	}
	if strings.Contains(hooks, "stranger_spam") {
		t.Fatalf("HookBank leaked stranger:\n%s", hooks)
	}
}
