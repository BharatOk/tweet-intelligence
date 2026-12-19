package search

import (
	"strings"
	"testing"
	"time"
	"tweet-intelligence/internal/sqlite"
)

func TestWave105WhatsNewBookmarkedD060AndBudget(t *testing.T) {
	db, err := sqlite.Open(":memory:", false)
	if err != nil {
		t.Fatalf("open: %v", err)
	}
	defer db.Close()
	_, err = db.ExecArgs(`CREATE TABLE tweets (
		tweet_id TEXT PRIMARY KEY,
		author_handle TEXT,
		url TEXT,
		posted_at TEXT,
		posted_ts INTEGER,
		collected_at TEXT,
		clean_text TEXT,
		raw_text TEXT,
		ai_summary TEXT,
		ai_class TEXT,
		content_state TEXT,
		thread_id TEXT,
		is_bookmarked INTEGER DEFAULT 0,
		bookmarked_at TEXT
	)`)
	if err != nil {
		t.Fatalf("create tweets: %v", err)
	}
	nowTS := time.Now().Unix()
	nowISO := time.Now().UTC().Format(time.RFC3339)
	secretPhrase := "SUPER_UNIQUE_VERBATIM_BODY_LEAK_GUARD_105"
	_, err = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, url, posted_at, posted_ts, collected_at, clean_text, ai_summary, content_state, is_bookmarked, bookmarked_at)
		VALUES ('bm_105_1', 'tester', 'https://x.com/tester/status/bm_105_1', ?, ?, ?, ?, '', 'complete', 1, ?)`,
		nowISO, nowTS, nowISO, secretPhrase+" "+strings.Repeat("word ", 600), nowISO)
	if err != nil {
		t.Fatalf("insert: %v", err)
	}
	eng := &Engine{DB: db}

	// 1. whats_new(bookmarked_only=true) must NEVER leak verbatim clean_text (D-060)
	wn := eng.WhatsNewFiltered(7, 20, true)
	if strings.Contains(wn, secretPhrase) {
		t.Fatalf("D-060 violation: whats_new(bookmarked_only=true) leaked verbatim text: %s", wn)
	}
	if !strings.Contains(wn, "tweet:bm_105_1") {
		t.Fatalf("expected bookmark ref in whats_new output, got: %s", wn)
	}

	// 2. ResearchBookmarked must strictly respect maxTok even for the first oversized passage
	res := eng.ResearchBookmarked([]string{"SUPER_UNIQUE_VERBATIM_BODY_LEAK_GUARD_105"}, "", 0, 500, 4)
	if len(res.Passages) != 1 {
		t.Fatalf("expected 1 passage, got %d", len(res.Passages))
	}
	if res.Tokens > 500 {
		t.Fatalf("expected Tokens <= 500, got %d", res.Tokens)
	}
}
