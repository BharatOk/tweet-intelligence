package search

import (
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/sqlite"
)

func TestWave38WatchlistPurityQuoteMediaAndYouTubePins(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "wave38.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	defer db.Close()

	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY,
			url TEXT,
			author_id TEXT,
			author_handle TEXT,
			author_name TEXT,
			posted_at TEXT,
			posted_ts INTEGER,
			clean_text TEXT,
			raw_text TEXT,
			ai_summary TEXT,
			ai_class TEXT,
			content_state TEXT,
			thread_id TEXT,
			quote_tweet_id TEXT,
			reply_to_tweet_id TEXT,
			likes INTEGER DEFAULT 0
		)`,
		`CREATE TABLE threads (
			thread_id TEXT PRIMARY KEY,
			root_tweet_id TEXT,
			members TEXT,
			ai_summary TEXT,
			coverage_state TEXT,
			updated_ts INTEGER
		)`,
		`CREATE TABLE articles (
			article_id TEXT PRIMARY KEY,
			url TEXT,
			author_handle TEXT,
			author_name TEXT,
			title TEXT,
			text TEXT,
			raw_text TEXT,
			ai_summary TEXT,
			published_at TEXT,
			published_ts INTEGER,
			collected_at TEXT,
			content_state TEXT,
			chunk_spans TEXT
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY,
			channel_id TEXT,
			title TEXT,
			url TEXT,
			published_at TEXT,
			published_ts INTEGER
		)`,
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY,
			name TEXT,
			handle TEXT,
			enabled INTEGER DEFAULT 1
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT,
			language TEXT,
			is_generated INTEGER,
			title TEXT,
			text TEXT,
			chunk_spans TEXT,
			topic_boxes TEXT,
			box_valid INTEGER,
			fetched_at TEXT,
			fetched_ts INTEGER,
			content_state TEXT
		)`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema %q: %v", s, err)
		}
	}
	EnsureMediaSchema(db)
	EnsurePinsSchema(db)

	now := time.Now().Unix()
	_ = db.Exec(`INSERT INTO watchlist(handle) VALUES ('ENowoslawski'), ('MitchellKeller_')`)

	// Watched expert tweet quoting another tweet that has a Vision LLM image
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_at, posted_ts, clean_text, ai_summary, ai_class, content_state, quote_tweet_id, likes)
		VALUES ('t1', 'https://x.com/ENowoslawski/status/t1', 'ENowoslawski', 'Eric Nowoslawski', '2026-12-14', ?, 'Cold email deliverability depends on clean waterfall enrichment and SPF DKIM setup.', 'Cold email deliverability waterfall enrichment.', 'keep', 'complete', 'q1', 120)`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_at, posted_ts, clean_text, ai_summary, ai_class, content_state, likes)
		VALUES ('q1', 'https://x.com/MitchellKeller_/status/q1', 'MitchellKeller_', 'Mitchell Keller', '2026-12-13', ?, 'Quoted deliverability chart breakdown.', 'Quoted deliverability chart.', 'story', 'complete', 50)`, now-7200)
	// Non-watchlist stranger tweet and article (must NEVER leak!)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, url, author_handle, author_name, posted_at, posted_ts, clean_text, ai_summary, ai_class, content_state, likes)
		VALUES ('s1', 'https://x.com/stranger/status/s1', 'bretonwill', 'Will Breton', '2026-12-14', ?, 'Cold email deliverability waterfall enrichment by stranger.', 'Cold email deliverability waterfall enrichment by stranger.', 'keep', 'complete', 999)`, now-1800)
	_, _ = db.ExecArgs(`INSERT INTO articles(article_id, url, author_handle, author_name, title, text, ai_summary, published_ts, content_state)
		VALUES ('art_stranger', 'https://x.com/bretonwill/article/1', 'bretonwill', 'Will Breton', 'Cold Email Deliverability Waterfall', 'Stranger article on cold email deliverability waterfall.', 'Stranger article summary.', ?, 'complete')`, now-1800)
	_, _ = db.ExecArgs(`INSERT INTO articles(article_id, url, author_handle, author_name, title, text, ai_summary, published_ts, content_state)
		VALUES ('art_watched', 'https://x.com/ENowoslawski/article/2', 'ENowoslawski', 'Eric Nowoslawski', 'Cold Email Deliverability Guide', 'Watched expert article on cold email deliverability waterfall.', 'Watched expert guide.', ?, 'complete')`, now-1800)

	// Media on quoted tweet q1 (story class — must still match mediaManifestHits and FormatTweetMediaSection!)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, vision_summary, ocr_text)
		VALUES ('q1', 0, 'photo', 'https://pbs.twimg.com/media/q1.jpg', 'C:\secret\local\q1.jpg', 'Frazzled recruiter salmon blazer meme chart comparing cold email deliverability.', '98% inbox placement')`)
	SyncTweetMediaFTS(db, "q1", 0, "Frazzled recruiter salmon blazer meme chart comparing cold email deliverability.", "98% inbox placement", "")

	// YouTube video from Eric Nowoslawski (should unify with @ENowoslawski in CompareExperts!)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, name, handle) VALUES ('ch1', 'Eric Nowoslawski', '@ENowoslawski')`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, url, published_at, published_ts) VALUES ('vid123', 'ch1', 'Cold Email Deliverability Waterfall Deep Dive', 'https://www.youtube.com/watch?v=vid123', '2026-12-14', ?)`, now-3600)
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, title, text, chunk_spans, fetched_ts, content_state)
		VALUES ('vid123', 'en', 1, 'Cold Email Deliverability Waterfall Deep Dive', 'Cold email deliverability waterfall.', '[{"start_ms":65000,"end_ms":90000,"text":"Cold email deliverability waterfall."}]', ?, 'complete')`, now-3600)

	eng := &Engine{DB: db, DataDir: dir}

	// 1. P1-1 regression: CompareExperts & PlaybookSynthesis MUST exclude @bretonwill stranger article
	cmp := eng.CompareExperts("cold email deliverability", "", 30, 6)
	if strings.Contains(strings.ToLower(cmp), "bretonwill") {
		t.Fatalf("CompareExperts leaked non-watchlist author @bretonwill:\n%s", cmp)
	}
	if !strings.Contains(cmp, "+ YouTube") {
		t.Fatalf("CompareExperts failed to unify X and YouTube for Eric Nowoslawski:\n%s", cmp)
	}
	pb := eng.PlaybookSynthesis("cold email deliverability", 30, 8000)
	if strings.Contains(strings.ToLower(pb), "bretonwill") {
		t.Fatalf("PlaybookSynthesis leaked non-watchlist author @bretonwill:\n%s", pb)
	}

	// 2. Watchlist purity across WhatsNew, BriefSections, GetRecentTweetsText
	wn := eng.WhatsNew(7, 3000)
	if strings.Contains(strings.ToLower(wn), "bretonwill") {
		t.Fatalf("WhatsNew leaked non-watchlist author:\n%s", wn)
	}
	rec := eng.GetRecentTweetsText(20, 48)
	if strings.Contains(strings.ToLower(rec), "bretonwill") {
		t.Fatalf("GetRecentTweetsText leaked non-watchlist author:\n%s", rec)
	}

	// 3. mediaManifestHits finds 'story' visual post from watched expert
	mHits := eng.mediaManifestHits("frazzled recruiter salmon blazer", "", 0, 5)
	if len(mHits) == 0 || mHits[0].Ref != "tweet:q1" {
		t.Fatalf("mediaManifestHits missed story visual tweet q1: got %+v", mHits)
	}

	// 4. ReadSource & Pull inline quoted tweet + quoted media (and omit raw local_path / ocr: label)
	rs, err := eng.ReadSource("tweet:t1", 3000, nil)
	if err != nil {
		t.Fatalf("ReadSource failed: %v", err)
	}
	if !strings.Contains(rs, "[Quoted @MitchellKeller_") || !strings.Contains(rs, "salmon blazer") {
		t.Fatalf("ReadSource did not inline quoted tweet + media:\n%s", rs)
	}
	if strings.Contains(rs, `C:\secret\local`) || strings.Contains(rs, "\n  ocr:") {
		t.Fatalf("FormatTweetMediaSection leaked local_path or ocr label:\n%s", rs)
	}

	// 5. Pull YouTube includes clickable timestamp URL
	pulled, err := eng.Pull([]string{"youtube:vid123@1:05"}, 4000)
	if err != nil {
		t.Fatalf("Pull youtube failed: %v", err)
	}
	if !strings.Contains(pulled, "https://www.youtube.com/watch?v=vid123&t=65s") {
		t.Fatalf("Pull YouTube missing clickable timestamp URL:\n%s", pulled)
	}

	// 6. PinItem strips :en:1 suffix and populates real YouTube video title
	pin, err := eng.PinItem("youtube:vid123:en:1", "great breakdown", "deliverability")
	if err != nil {
		t.Fatalf("PinItem youtube failed: %v", err)
	}
	if !strings.Contains(pin.Title, "Cold Email Deliverability Waterfall Deep Dive") {
		t.Fatalf("PinItem failed to resolve YouTube metadata for :en:1 ref: got %+v", pin)
	}
}
