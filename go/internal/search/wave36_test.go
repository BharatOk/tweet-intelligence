package search

import (
	"fmt"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestCompareExpertsPlaybookAndTrending(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "gtm_intel.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, clean_text TEXT, raw_text TEXT, ai_summary TEXT, ai_class TEXT, likes INTEGER, posted_ts INTEGER)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, title TEXT, text TEXT, raw_text TEXT, ai_summary TEXT, published_ts INTEGER)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER, duration_ms INTEGER)`,
		`CREATE TABLE transcripts (video_id TEXT, text TEXT, box_valid INTEGER)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureMediaSchema(db)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('ENowoslawski'), ('NickSaraev')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('t1','@ENowoslawski','Eric Nowoslawski','Clay waterfall enrichment doubles reply rates','raw','Clay waterfall enrichment playbook for outbound','keep',120,?)`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('t2','NickSaraev','Nick Saraev','Cold email deliverability and Clay waterfall setup','raw','Clay waterfall setup for cold email','keep',95,?)`, now-7200)
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('t3','stranger_bot','Stranger','Clay waterfall spam','raw','Clay waterfall spam','keep',500,?)`, now-1000)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, remote_url, vision_summary) VALUES ('t1', 0, 'https://pbs.twimg.com/media/x.jpg', 'Chart showing Clay waterfall enrichment lift from 0.8% to 3.4% reply rate')`)
	_, _ = db.ExecArgs(`INSERT INTO articles VALUES ('a1','NickSaraev','Nick Saraev','Ultimate Clay Waterfall Guide','Full Clay waterfall enrichment guide','raw','Step-by-step Clay waterfall enrichment SOP',?)`, now-10000)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch1','Nick Saraev','@nicksaraev',1)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('v1','ch1','How to build a Clay waterfall in 10 minutes',?,600000)`, now-12000)
	_, _ = db.ExecArgs(`INSERT INTO transcripts VALUES ('v1','Clay waterfall enrichment tutorial',1)`)

	eng := &Engine{DB: db, DataDir: dir}

	cmp := eng.CompareExperts("Clay waterfall enrichment", "", 30, 5)
	for _, want := range []string{"EXPERT COMPARISON", "@ENowoslawski", "@NickSaraev", "tweet:t1", "article:a1"} {
		if !strings.Contains(cmp, want) {
			t.Fatalf("CompareExperts missing %q:\n%s", want, cmp)
		}
	}
	if strings.Contains(cmp, "stranger_bot") {
		t.Fatalf("CompareExperts leaked non-watchlist author:\n%s", cmp)
	}

	pb := eng.PlaybookSynthesis("Clay waterfall enrichment", 30, 4000)
	for _, want := range []string{"GTM PLAYBOOK SYNTHESIS", "Core X Tactics", "Vision LLM", "Deep-Dive X Articles", "YouTube Playbooks"} {
		if !strings.Contains(pb, want) {
			t.Fatalf("PlaybookSynthesis missing %q:\n%s", want, pb)
		}
	}

	tr := eng.TrendingTopics(7, 5)
	for _, want := range []string{"GTM TRENDING RADAR", "Hottest Themes", "Most Active Watched Experts", "waterfall", "@ENowoslawski"} {
		if !strings.Contains(tr, want) {
			t.Fatalf("TrendingTopics missing %q:\n%s", want, tr)
		}
	}
}

func TestMediaManifestHitsLargePoolRecall(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "media_recall.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, s := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_handle TEXT, author_name TEXT, author_id TEXT, clean_text TEXT, raw_text TEXT, ai_class TEXT, posted_ts INTEGER)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
	} {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureMediaSchema(db)
	now := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO watchlist VALUES ('MitchellKeller_')`)
	// Insert 45 newer tweets that only match 1 word ("blazer"), pushing an older 10-image tweet past a 32-row SQL cap.
	for i := 0; i < 45; i++ {
		tid := fmt.Sprintf("new_%02d", i)
		_, _ = db.ExecArgs(`INSERT INTO tweets VALUES (?,'MitchellKeller_','Mitchell','u1','post','post','keep',?)`, tid, now-int64(i*60))
		_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, remote_url, vision_summary) VALUES (?, 0, 'https://pbs.twimg.com/media/a.jpg', 'Person wearing a blazer at a conference')`, tid)
	}
	// Insert older target multi-image tweet matching all 4 words.
	_, _ = db.ExecArgs(`INSERT INTO tweets VALUES ('target_meme','MitchellKeller_','Mitchell','u1','memes','memes','keep',?)`, now-100000)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, remote_url, vision_summary) VALUES ('target_meme', 4, 'https://pbs.twimg.com/media/b.jpg', 'Frazzled recruiter in a salmon blazer staring at a cluttered inbox')`)

	eng := &Engine{DB: db, DataDir: dir}
	hits := eng.mediaManifestHits("frazzled recruiter salmon blazer", "", 0, 5)
	if len(hits) == 0 || hits[0].Ref != "tweet:target_meme" {
		t.Fatalf("expected target_meme to rank #1 despite 45 newer 1-word rows, got %+v", hits)
	}
}
