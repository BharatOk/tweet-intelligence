package search

import (
	"strings"
	"testing"
	"time"
	"unicode/utf8"

	"tweet-intelligence/internal/sqlite"
)

func TestWave106WhatsNewLinkedInD060AndBookmarkedUTF8(t *testing.T) {
	db, err := sqlite.Open(":memory:", false)
	if err != nil {
		t.Fatalf("open: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, ai_class TEXT, ai_summary TEXT, is_bookmarked INTEGER DEFAULT 0, bookmarked_at TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, title TEXT, author_handle TEXT, published_ts INTEGER, ai_summary TEXT, content_state TEXT)`,
		`CREATE TABLE threads (thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, updated_ts INTEGER, ai_summary TEXT)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, handle TEXT, name TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT, language TEXT, is_generated INTEGER, content_state TEXT, topic_boxes TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema: %v", err)
		}
	}
	EnsureWave72Schema(db)

	nowISO := time.Now().UTC().Format(time.RFC3339)
	nowTS := time.Now().Unix()
	_, _ = db.ExecArgs(`INSERT INTO linkedin_experts(handle, profile_url, display_name, enabled, added_at) VALUES ('alex', 'https://linkedin.com/in/alex', 'Alex', 1, ?)`, nowISO)
	secretBody := "UNIQUE_LINKEDIN_VERBATIM_SECRET_STRING_99887766 must never leak into whats_new manifests under D-060."
	_, _ = db.ExecArgs(`INSERT INTO linkedin_posts(post_id, author_handle, author_name, post_url, text, posted_at, fetched_at) VALUES ('li1', 'alex', 'Alex', 'https://linkedin.com/feed/update/li1', ?, ?, ?)`, secretBody, nowISO, nowISO)

	eng := &Engine{DB: db}
	out := eng.WhatsNewFiltered(7, 20, false)
	if strings.Contains(out, "UNIQUE_LINKEDIN_VERBATIM_SECRET_STRING_99887766") {
		t.Fatalf("D-060 violation: whats_new leaked verbatim LinkedIn post text: %s", out)
	}
	if !strings.Contains(out, "linkedin:li1") {
		t.Fatalf("expected linkedin:li1 ref in whats_new output: %s", out)
	}

	// Multi-byte UTF-8 rune truncation test in ResearchBookmarkedE
	longUTF8 := strings.Repeat("cold email 🚀🔥 ", 600)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, clean_text, posted_at, posted_ts, collected_at, is_bookmarked, bookmarked_at) VALUES ('bm1', 'https://x.com/a/status/bm1', 'a', ?, ?, ?, ?, 1, ?)`, longUTF8, nowISO, nowTS, nowISO, nowISO)
	res, err := eng.ResearchBookmarkedE([]string{"cold email"}, "", 0, 500, 4, true)
	if err != nil {
		t.Fatalf("ResearchBookmarkedE error: %v", err)
	}
	if len(res.Passages) != 1 || !utf8.ValidString(res.Passages[0].Text) {
		t.Fatalf("expected valid UTF-8 passage, got %+v", res.Passages)
	}

	// LinkedIn media CDN URL refresh when local_path='' & error column surfaced in ListLinkedInPosts
	UpsertLinkedInPost(db, LinkedInPost{
		PostID: "li2", AuthorHandle: "alex", AuthorName: "Alex", Text: "Post 2", PostedAt: nowISO,
		Media: []LinkedInMedia{{MediaIndex: 0, URL: "https://cdn.example/old.jpg"}},
	})
	_, _ = db.ExecArgs(`UPDATE linkedin_media SET error='403 expired' WHERE post_id='li2' AND media_index=0`)
	UpsertLinkedInPost(db, LinkedInPost{
		PostID: "li2", AuthorHandle: "alex", AuthorName: "Alex", Text: "Post 2", PostedAt: nowISO,
		Media: []LinkedInMedia{{MediaIndex: 0, URL: "https://cdn.example/new.jpg"}},
	})
	posts, _ := eng.ListLinkedInPosts("alex", "", 10, 0)
	var found bool
	for _, p := range posts {
		if p.PostID == "li2" && len(p.Media) == 1 {
			found = true
			if p.Media[0].URL != "https://cdn.example/new.jpg" {
				t.Fatalf("expected refreshed CDN URL, got %q", p.Media[0].URL)
			}
			if p.Media[0].Error != "403 expired" {
				t.Fatalf("expected media error surfaced, got %q", p.Media[0].Error)
			}
		}
	}
	if !found {
		t.Fatalf("li2 not found in ListLinkedInPosts")
	}
}
