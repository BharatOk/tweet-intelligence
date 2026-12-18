package search

import (
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestWave76VisionFilterTightening(t *testing.T) {
	// Loop 16 live leaks must be filtered out unconditionally.
	for _, leak := range []string{
		"blue promotional slide or title card with a QR code and email link",
		"United States job-search results list for SDR roles",
		"A promotional card with a QR code to join a webinar.",
		"Screenshot of LinkedIn job-search results for BDR positions.",
		"Minimalist podcast title card with email signup.",
	} {
		if !isLowSignalVisionSummary(leak) {
			t.Fatalf("expected isLowSignalVisionSummary=true for %q", leak)
		}
	}

	// High-signal promo card with explicit data visual (chart/graph/dashboard/table/metrics) must still be kept.
	for _, keep := range []string{
		"Promotional card showing a cold email reply rate chart at 6.8%",
		"Dashboard screenshot showing 4.2% positive reply rate metrics across 3 domains",
	} {
		if isLowSignalVisionSummary(keep) {
			t.Fatalf("expected isLowSignalVisionSummary=false for %q", keep)
		}
	}
}

func TestWave76PassJRealApplySuffixedRowSurvival(t *testing.T) {
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "ti.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Skipf("sqlite3 unavailable: %v", err)
	}
	stmts := []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, content_state TEXT, ai_class TEXT, ai_summary TEXT, quote_tweet_id TEXT, reply_to_tweet_id TEXT, model_name TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, linked_tweet_id TEXT, author_handle TEXT, content_state TEXT)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT)`,
		`CREATE TABLE tweet_media (tweet_id TEXT, media_index INTEGER, vision_summary TEXT, processed_at TEXT, error TEXT)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, transcript_status TEXT, transcript_error TEXT, retry_attempts INTEGER, retry_after TEXT, published_ts INTEGER)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE transcripts (video_id TEXT, language TEXT, is_generated INTEGER, text TEXT, chunk_spans TEXT, content_state TEXT, model_name TEXT)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY AUTOINCREMENT, resolved INTEGER DEFAULT 0, facet TEXT, first_seen_at TEXT, last_seen_at TEXT, stale INTEGER DEFAULT 0)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, status TEXT, started_at TEXT, finished_at TEXT, counts TEXT, errors TEXT)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, author_id TEXT, author TEXT, date_ts INTEGER, text TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema stmt failed: %v", err)
		}
	}

	const tweetID = "1990000000000000076"
	const suffixedSource = "ai|tweet:" + tweetID + ":summary"
	const postedTS int64 = 1765000076

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, clean_text, posted_at, posted_ts, content_state, ai_class)
		VALUES (?, 'x:76', '@coldemailchris', 'Deliverability checklist', '2025-12-06T00:00:00Z', ?, 'complete', 'keep')`, tweetID, postedTS)
	_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', '@coldemailchris', 'Deliverability checklist')`, tweetID)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, kind, ref, author_id, author, date_ts, text) VALUES (10, ?, 'tweet', ?, 'x:76', '@coldemailchris', ?, 'ai summary chunk')`, suffixedSource, "tweet:"+tweetID, postedTS)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?, 'tweet', 'x:76', ?, X'00')`, suffixedSource, postedTS)
	db.Close()

	res, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=false) error: %v", err)
	}
	if got, ok := res["orphaned_chunks_removed"].(int64); !ok || got != 0 {
		t.Fatalf("expected orphaned_chunks_removed == 0, got %T %v", res["orphaned_chunks_removed"], res["orphaned_chunks_removed"])
	}

	// Explicitly re-query chunk_meta AFTER the real delete pass to prove the suffixed row survived.
	db2, err := sqlite.Open(dbPath, true)
	if err != nil {
		t.Fatalf("reopen db readonly: %v", err)
	}
	defer db2.Close()

	var survived int64
	if err := db2.Query(`SELECT COUNT(*) FROM chunk_meta WHERE source = ?`, func(st *sqlite.Stmt) error {
		survived = st.ColumnInt64(0)
		return nil
	}, suffixedSource); err != nil {
		t.Fatalf("query chunk_meta after reconcile: %v", err)
	}
	if survived != 1 {
		t.Fatalf("expected suffixed chunk_meta row %q to survive Pass J delete, got count=%d", suffixedSource, survived)
	}
}
