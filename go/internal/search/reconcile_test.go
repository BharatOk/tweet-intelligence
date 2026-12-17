package search

import (
	"path/filepath"
	"strings"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestIsStrictlyTruncatedStub(t *testing.T) {
	// Complete short tweet ending in "..." must stay complete.
	if isStrictlyTruncatedStub("Cold email deliverability is all about list quality and relevance...", false) {
		t.Fatalf("short complete tweet ending in '...' should not be flagged as truncated stub")
	}

	// 275-char NoteTweet stub ending in Unicode ellipsis downgrades to partial.
	stub275 := strings.Repeat("a", 274) + "…"
	if !isStrictlyTruncatedStub(stub275, false) {
		t.Fatalf("275-char '…' stub should be flagged as truncated stub")
	}

	// 275-char stub ending in '…' with trailing t.co link downgrades to partial.
	stub275Tco := strings.Repeat("b", 270) + "… https://t.co/AbCdEf1234"
	if !isStrictlyTruncatedStub(stub275Tco, false) {
		t.Fatalf("275-char '…' + t.co stub should be flagged as truncated stub")
	}

	// 275-char stub ending in '...' WITH trailing t.co link downgrades to partial.
	stub275DotsTco := strings.Repeat("c", 270) + "... https://t.co/XyZ987654"
	if !isStrictlyTruncatedStub(stub275DotsTco, false) {
		t.Fatalf("275-char '...' + t.co stub should be flagged as truncated stub")
	}

	// 275-char complete tweet ending in '...' WITHOUT trailing t.co stays complete.
	complete275Dots := strings.Repeat("d", 272) + "..."
	if isStrictlyTruncatedStub(complete275Dots, false) {
		t.Fatalf("275-char tweet ending in '...' without t.co should not be flagged as truncated stub")
	}

	// Classic 140-char RT @... stubs downgrade to partial.
	rtUnicode := "RT @alice: " + strings.Repeat("x", 125) + "…"
	if !isStrictlyTruncatedStub(rtUnicode, false) {
		t.Fatalf("140-char RT stub ending in '…' should be flagged as truncated stub")
	}
	rtASCII := "RT @bob: " + strings.Repeat("y", 120) + "..."
	if !isStrictlyTruncatedStub(rtASCII, false) {
		t.Fatalf("140-char RT stub ending in '...' should be flagged as truncated stub")
	}

	// Article-link-only stub depends on whether an articles row already exists.
	artURL := "https://x.com/i/article/1900000000000000001"
	if !isStrictlyTruncatedStub(artURL, false) {
		t.Fatalf("article-link-only stub without articles row should be flagged as truncated stub")
	}
	if isStrictlyTruncatedStub(artURL, true) {
		t.Fatalf("article-link-only tweet with existing articles row should not be flagged as truncated stub")
	}
}

func TestNormalizeSafeXHandle(t *testing.T) {
	if got, ok := normalizeSafeXHandle("alice_123"); !ok || got != "@alice_123" {
		t.Fatalf("expected (@alice_123, true), got (%q, %v)", got, ok)
	}
	if got, ok := normalizeSafeXHandle("@Bob_99"); !ok || got != "@Bob_99" {
		t.Fatalf("expected (@Bob_99, true), got (%q, %v)", got, ok)
	}
	for _, bad := range []string{
		"",
		"   ",
		"John Doe",
		"unknown",
		"UNKNOWN",
		"null",
		"none",
		"deleted",
		"suspended",
		"anonymous",
		"handle_longer_than_15",
		"alice-bob",
		"alice.bob",
	} {
		if got, ok := normalizeSafeXHandle(bad); ok || got != "" {
			t.Errorf("expected %q to be rejected, got (%q, %v)", bad, got, ok)
		}
	}

	// CanonicalHandle must enforce the same safe guard before prepending '@'.
	if got := CanonicalHandle("alice_123"); got != "@alice_123" {
		t.Fatalf("CanonicalHandle(alice_123) = %q, want @alice_123", got)
	}
	if got := CanonicalHandle("John Doe"); got != "John Doe" {
		t.Fatalf("CanonicalHandle(John Doe) = %q, want John Doe", got)
	}
	if got := CanonicalHandle("unknown"); got != "unknown" {
		t.Fatalf("CanonicalHandle(unknown) = %q, want unknown", got)
	}
}

func setupReconcileTestDB(t *testing.T, dir string) *sqlite.DB {
	t.Helper()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	for _, ddl := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, preview_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT NOT NULL, parent TEXT, box TEXT, idx INTEGER NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, author_id TEXT, author TEXT, title TEXT, url TEXT, date_ts INTEGER, state TEXT, thread_id TEXT, start_ms INTEGER, end_ms INTEGER, ai INTEGER NOT NULL DEFAULT 0, usable INTEGER NOT NULL DEFAULT 0, text TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, content_sha256 TEXT, title TEXT, text TEXT, cues_z BLOB, chunk_spans TEXT, fetched_at TEXT, fetched_ts INTEGER, content_state TEXT, model_name TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(ddl); err != nil {
			db.Close()
			t.Fatalf("schema error: %v", err)
		}
	}
	EnsureMediaSchema(db)
	return db
}

func TestReconcileDBDryRunApplyAndIdempotency(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)

	stub275 := strings.Repeat("m", 274) + "…"
	rtStub := "RT @alice: " + strings.Repeat("r", 120) + "…"
	artStubMissing := "https://x.com/i/article/9001"
	artStubPresent := "https://x.com/i/article/9002"

	// Insert test rows.
	stmts := []struct {
		sql  string
		args []any
	}{
		// 1) Complete tweet ending in "..." (must stay complete) + bare safe handle "alice_123".
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t1", "a1", "alice_123", "Complete thought ending in...", "Complete thought ending in...", "complete"},
		},
		// 2) 275-char stub (must downgrade to partial).
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t2", "a2", "@bob", stub275, stub275, "complete"},
		},
		// 3) 140-char RT stub (must downgrade to partial).
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t3", "a3", "John Doe", rtStub, rtStub, "complete"},
		},
		// 4) Article-link-only stub with NO articles row (must downgrade to partial).
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t4", "a4", "unknown", artStubMissing, artStubMissing, "complete"},
		},
		// 5) Article-link-only tweet WITH articles row (must stay complete).
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t5", "a1", "@alice_123", artStubPresent, artStubPresent, "complete"},
		},
		// 6) Tweet with legacy HTML entities + attached media vision_summary.
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"t6", "a1", "@alice_123", "A &amp; B &gt; C &quot;ok&quot; &#39;yes&#39;", "A &amp; B &gt; C &quot;ok&quot; &#39;yes&#39;", "complete"},
		},
		// Article linked to t5 with bare safe handle.
		{
			`INSERT INTO articles(article_id, linked_tweet_id, author_id, title, author_handle, raw_text, text, content_state) VALUES (?,?,?,?,?,?,?,?)`,
			[]any{"art1", "t5", "a1", "GTM Guide", "alice_123", "Body", "Body", "complete"},
		},
		// Authors: one safe X handle, one unsafe display name, one YouTube row (must not be touched).
		{
			`INSERT INTO authors(author_id, platform, handle, name) VALUES (?,?,?,?)`,
			[]any{"a1", "x", "alice_123", "Alice"},
		},
		{
			`INSERT INTO authors(author_id, platform, handle, name) VALUES (?,?,?,?)`,
			[]any{"a3", "x", "John Doe", "John Doe"},
		},
		{
			`INSERT INTO authors(author_id, platform, handle, name) VALUES (?,?,?,?)`,
			[]any{"yt1", "youtube", "alice_123", "Alice YT"},
		},
		// chunk_meta row with bare handle.
		{
			`INSERT INTO chunk_meta(gid, source, idx, kind, ref, author, text) VALUES (?,?,?,?,?,?,?)`,
			[]any{int64(1), "tweet:t1", 0, "tweet", "tweet:t1", "alice_123", "Complete thought ending in..."},
		},
		// FTS rows.
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"tweet", "t1", "", "alice_123", "Complete thought ending in..."},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"article", "art1", "GTM Guide", "alice_123", "GTM Guide\nBody"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"tweet", "t6", "", "@alice_123", "A &amp; B &gt; C &quot;ok&quot; &#39;yes&#39;"},
		},
		// Media: one valid row for t6 (with vision_summary), one orphan for nonexistent tweet "t999".
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, vision_summary) VALUES (?,?,?,?,?)`,
			[]any{"t6", 0, "photo", "https://pbs.twimg.com/media/ok.jpg", "Chart showing 3x reply lift"},
		},
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url) VALUES (?,?,?,?)`,
			[]any{"t999", 0, "photo", "https://pbs.twimg.com/media/orphan.jpg"},
		},
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s.sql, s.args...); err != nil {
			db.Close()
			t.Fatalf("seed error (%s): %v", s.sql, err)
		}
	}
	db.Close()

	// 1) Dry run must report exact preview counts without mutating the DB.
	dryStats, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=true) error: %v", err)
	}
	if dryStats["stubs_downgraded"] != 3 {
		t.Fatalf("dryRun stubs_downgraded = %v, want 3", dryStats["stubs_downgraded"])
	}
	if dryStats["html_entities_fixed"] != 1 {
		t.Fatalf("dryRun html_entities_fixed = %v, want 1", dryStats["html_entities_fixed"])
	}
	if dryStats["handles_normalized"] != 4 {
		t.Fatalf("dryRun handles_normalized = %v, want 4", dryStats["handles_normalized"])
	}
	if dryStats["orphaned_media_removed"] != int64(1) {
		t.Fatalf("dryRun orphaned_media_removed = %v, want 1", dryStats["orphaned_media_removed"])
	}
	if dryStats["fts_tweets_backfilled"] != 1 {
		t.Fatalf("dryRun fts_tweets_backfilled = %v, want 1 (t5)", dryStats["fts_tweets_backfilled"])
	}

	// 2) Live run applies all changes atomically.
	applyStats, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=false) error: %v", err)
	}
	if applyStats["stubs_downgraded"] != 3 ||
		applyStats["html_entities_fixed"] != 1 ||
		applyStats["handles_normalized"] != 4 ||
		applyStats["orphaned_media_removed"] != int64(1) ||
		applyStats["fts_tweets_backfilled"] != 1 {
		t.Fatalf("unexpected applyStats: %+v", applyStats)
	}

	// Verify DB state directly.
	verifyDB, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatalf("reopen verify db: %v", err)
	}
	defer verifyDB.Close()

	getStr := func(q string, args ...any) string {
		var out string
		_ = verifyDB.Query(q, func(st *sqlite.Stmt) error {
			out = st.ColumnText(0)
			return nil
		}, args...)
		return out
	}

	if got := getStr("SELECT content_state FROM tweets WHERE tweet_id=?", "t1"); got != "complete" {
		t.Errorf("t1 content_state = %q, want complete", got)
	}
	for _, tid := range []string{"t2", "t3", "t4"} {
		if got := getStr("SELECT content_state FROM tweets WHERE tweet_id=?", tid); got != "partial" {
			t.Errorf("%s content_state = %q, want partial", tid, got)
		}
	}
	if got := getStr("SELECT content_state FROM tweets WHERE tweet_id=?", "t5"); got != "complete" {
		t.Errorf("t5 content_state = %q, want complete", got)
	}
	if got := getStr("SELECT clean_text FROM tweets WHERE tweet_id=?", "t6"); got != `A & B > C "ok" 'yes'` {
		t.Errorf("t6 clean_text = %q, want unescaped entities", got)
	}
	if got := getStr("SELECT body FROM fts WHERE kind='tweet' AND ext_id=?", "t6"); !strings.Contains(got, `A & B > C "ok" 'yes'`) || !strings.Contains(got, "Chart showing 3x reply lift") {
		t.Errorf("t6 fts body missing unescaped text or preserved media text: %q", got)
	}
	if got := getStr("SELECT author_handle FROM tweets WHERE tweet_id=?", "t1"); got != "@alice_123" {
		t.Errorf("t1 author_handle = %q, want @alice_123", got)
	}
	if got := getStr("SELECT author_handle FROM tweets WHERE tweet_id=?", "t3"); got != "John Doe" {
		t.Errorf("t3 author_handle = %q, want John Doe untouched", got)
	}
	if got := getStr("SELECT author_handle FROM tweets WHERE tweet_id=?", "t4"); got != "unknown" {
		t.Errorf("t4 author_handle = %q, want unknown untouched", got)
	}
	if got := getStr("SELECT author FROM fts WHERE kind='tweet' AND ext_id=?", "t1"); got != "@alice_123" {
		t.Errorf("fts t1 author = %q, want @alice_123", got)
	}
	if got := getStr("SELECT author FROM fts WHERE kind='article' AND ext_id=?", "art1"); got != "@alice_123" {
		t.Errorf("fts art1 author = %q, want @alice_123", got)
	}
	if got := getStr("SELECT handle FROM authors WHERE author_id=?", "a1"); got != "@alice_123" {
		t.Errorf("authors a1 handle = %q, want @alice_123", got)
	}
	if got := getStr("SELECT handle FROM authors WHERE author_id=?", "yt1"); got != "alice_123" {
		t.Errorf("authors yt1 handle = %q, want alice_123 untouched", got)
	}
	if got := getStr("SELECT author FROM chunk_meta WHERE gid=?", int64(1)); got != "@alice_123" {
		t.Errorf("chunk_meta gid=1 author = %q, want @alice_123", got)
	}
	var mediaCount int64
	_ = verifyDB.Query("SELECT COUNT(*) FROM tweet_media", func(st *sqlite.Stmt) error {
		mediaCount = st.ColumnInt64(0)
		return nil
	})
	if mediaCount != 1 {
		t.Errorf("tweet_media count = %d, want 1 (orphan removed)", mediaCount)
	}
	verifyDB.Close()

	// 3) Second live run must be strictly idempotent (0 changes).
	secondStats, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("second ReconcileDB(dryRun=false) error: %v", err)
	}
	if secondStats["total_changes"] != 0 ||
		secondStats["stubs_downgraded"] != 0 ||
		secondStats["html_entities_fixed"] != 0 ||
		secondStats["handles_normalized"] != 0 ||
		secondStats["orphaned_media_removed"] != int64(0) ||
		secondStats["fts_tweets_backfilled"] != 0 {
		t.Fatalf("expected 0 changes on second run, got: %+v", secondStats)
	}
}

func TestWave62ReconcileDBAllPassesAndIdempotency(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)

	stmts := []struct {
		sql  string
		args []any
	}{
		// 1) Complete tweet missing from main fts -> should be backfilled.
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state, ai_class) VALUES (?,?,?,?,?,?,?)`,
			[]any{"tw_missing_fts", "a1", "@alice", "Cold email deliverability checklist", "Cold email deliverability checklist", "complete", "insight"},
		},
		// Partial tweet missing from main fts -> must NOT be backfilled.
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state, ai_class) VALUES (?,?,?,?,?,?,?)`,
			[]any{"tw_partial_no_fts", "a1", "@alice", "Partial text", "Partial text", "partial", "insight"},
		},
		// 2) Tweet with vision_summary whose fts row lacks "[Image Content]" -> should be resynced.
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state, ai_class) VALUES (?,?,?,?,?,?,?)`,
			[]any{"tw_vision_stale", "a1", "@alice", "Look at our reply rate jump", "Look at our reply rate jump", "complete", "insight"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"tweet", "tw_vision_stale", "", "@alice", "Look at our reply rate jump"},
		},
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, vision_summary, processed_at) VALUES (?,?,?,?,?,?)`,
			[]any{"tw_vision_stale", 0, "photo", "https://pbs.twimg.com/media/v1.jpg", "Bar chart showing 4.2% positive reply rate", "2026-12-15T00:00:00Z"},
		},
		// 3) Bare YouTube fts row + transcript with HTML entities (including &#x27; and double-encoded &amp;#39;).
		{
			`INSERT INTO transcripts(video_id, language, is_generated, title, text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"vidBare1", "en", 1, "Cold Email Q&A", "It&#x27;s &amp; &lt;great&gt; &quot;stuff&quot; &#39;here&#39; &amp;#39;ok&amp;#39;", "complete"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"youtube", "vidBare1", "Cold Email Q&A", "@ytchannel", "It&#x27;s &amp; &lt;great&gt; &quot;stuff&quot; &#39;here&#39; &amp;#39;ok&amp;#39;"},
		},
		// Canonical YouTube fts row whose transcript also has entities -> transcript fixed, key untouched.
		{
			`INSERT INTO transcripts(video_id, language, is_generated, title, text, content_state) VALUES (?,?,?,?,?,?)`,
			[]any{"vidCanon2", "en", 0, "Deliverability Deep Dive", "SPF &amp; DKIM &#39;setup&#39;", "complete"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"youtube", "youtube:vidCanon2:en:False", "Deliverability Deep Dive", "@ytchannel", "SPF &amp; DKIM &#39;setup&#39;"},
		},
		// 4) Pending tweet_media rows for ad and story tweets -> should be marked skipped_policy_class.
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state, ai_class) VALUES (?,?,?,?,?,?,?)`,
			[]any{"tw_ad", "a2", "@promo", "Buy our course 50% off", "Buy our course 50% off", "complete", "ad"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"tweet", "tw_ad", "", "@promo", "Buy our course 50% off"},
		},
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path) VALUES (?,?,?,?,?)`,
			[]any{"tw_ad", 0, "photo", "https://pbs.twimg.com/media/ad.jpg", "media/x/ad.jpg"},
		},
		{
			`INSERT INTO tweets(tweet_id, author_id, author_handle, raw_text, clean_text, content_state, ai_class) VALUES (?,?,?,?,?,?,?)`,
			[]any{"tw_story", "a3", "@founder", "Personal weekend story", "Personal weekend story", "complete", "story"},
		},
		{
			`INSERT INTO fts(kind, ext_id, title, author, body) VALUES (?,?,?,?,?)`,
			[]any{"tweet", "tw_story", "", "@founder", "Personal weekend story"},
		},
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path) VALUES (?,?,?,?,?)`,
			[]any{"tw_story", 0, "photo", "https://pbs.twimg.com/media/story.jpg", "media/x/story.jpg"},
		},
		// Pending insight tweet_media -> must NOT be marked skipped_policy_class.
		{
			`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path) VALUES (?,?,?,?,?)`,
			[]any{"tw_missing_fts", 0, "photo", "https://pbs.twimg.com/media/ins.jpg", "media/x/ins.jpg"},
		},
	}
	for _, s := range stmts {
		if _, err := db.ExecArgs(s.sql, s.args...); err != nil {
			db.Close()
			t.Fatalf("seed error (%s): %v", s.sql, err)
		}
	}
	db.Close()

	// Dry run preview checks
	dryStats, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=true) error: %v", err)
	}
	if dryStats["fts_tweets_backfilled"] != 1 {
		t.Fatalf("dryRun fts_tweets_backfilled = %v, want 1", dryStats["fts_tweets_backfilled"])
	}
	if dryStats["fts_vision_resynced"] != 1 {
		t.Fatalf("dryRun fts_vision_resynced = %v, want 1", dryStats["fts_vision_resynced"])
	}
	if dryStats["fts_youtube_keys_normalized"] != 1 {
		t.Fatalf("dryRun fts_youtube_keys_normalized = %v, want 1", dryStats["fts_youtube_keys_normalized"])
	}
	if dryStats["transcript_entities_fixed"] != 2 {
		t.Fatalf("dryRun transcript_entities_fixed = %v, want 2", dryStats["transcript_entities_fixed"])
	}
	if dryStats["ad_story_media_skipped"] != int64(2) {
		t.Fatalf("dryRun ad_story_media_skipped = %v, want 2", dryStats["ad_story_media_skipped"])
	}

	// Live apply
	applyStats, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=false) error: %v", err)
	}
	if applyStats["fts_tweets_backfilled"] != 1 ||
		applyStats["fts_vision_resynced"] != 1 ||
		applyStats["fts_youtube_keys_normalized"] != 1 ||
		applyStats["transcript_entities_fixed"] != 2 ||
		applyStats["ad_story_media_skipped"] != int64(2) {
		t.Fatalf("unexpected applyStats: %+v", applyStats)
	}

	// Verify DB state directly
	vdb, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatalf("reopen verify db: %v", err)
	}
	getStr := func(q string, args ...any) string {
		var out string
		_ = vdb.Query(q, func(st *sqlite.Stmt) error {
			out = st.ColumnText(0)
			return nil
		}, args...)
		return out
	}

	if got := getStr("SELECT body FROM fts WHERE kind='tweet' AND ext_id=?", "tw_missing_fts"); got != "Cold email deliverability checklist" {
		t.Errorf("tw_missing_fts fts body = %q, want backfilled text", got)
	}
	if got := getStr("SELECT body FROM fts WHERE kind='tweet' AND ext_id=?", "tw_partial_no_fts"); got != "" {
		t.Errorf("tw_partial_no_fts should not be backfilled, got %q", got)
	}
	if got := getStr("SELECT body FROM fts WHERE kind='tweet' AND ext_id=?", "tw_vision_stale"); !strings.Contains(got, "[Image Content]") || !strings.Contains(got, "4.2% positive reply rate") {
		t.Errorf("tw_vision_stale fts body missing [Image Content] vision summary: %q", got)
	}
	if got := getStr("SELECT ext_id FROM fts WHERE kind='youtube' AND ext_id=?", "vidBare1"); got != "" {
		t.Errorf("bare youtube fts key vidBare1 should be removed, got %q", got)
	}
	wantYTText := `It's & <great> "stuff" 'here' 'ok'`
	if got := getStr("SELECT body FROM fts WHERE kind='youtube' AND ext_id=?", "youtube:vidBare1:en:True"); got != wantYTText {
		t.Errorf("canonical youtube fts body = %q, want %q", got, wantYTText)
	}
	if got := getStr("SELECT text FROM transcripts WHERE video_id=?", "vidBare1"); got != wantYTText {
		t.Errorf("vidBare1 transcript text = %q, want %q", got, wantYTText)
	}
	if got := getStr("SELECT text FROM transcripts WHERE video_id=?", "vidCanon2"); got != `SPF & DKIM 'setup'` {
		t.Errorf("vidCanon2 transcript text = %q, want unescaped", got)
	}
	if got := getStr("SELECT body FROM fts WHERE kind='youtube' AND ext_id=?", "youtube:vidCanon2:en:False"); got != `SPF & DKIM 'setup'` {
		t.Errorf("vidCanon2 fts body = %q, want unescaped", got)
	}
	for _, tid := range []string{"tw_ad", "tw_story"} {
		if got := getStr("SELECT COALESCE(error,'') FROM tweet_media WHERE tweet_id=?", tid); got != "skipped_policy_class" {
			t.Errorf("%s media error = %q, want skipped_policy_class", tid, got)
		}
		if got := getStr("SELECT COALESCE(processed_at,'') FROM tweet_media WHERE tweet_id=?", tid); got == "" {
			t.Errorf("%s media processed_at should be stamped", tid)
		}
	}
	if got := getStr("SELECT COALESCE(error,'') FROM tweet_media WHERE tweet_id=?", "tw_missing_fts"); got != "" {
		t.Errorf("insight media error = %q, want empty", got)
	}
	vdb.Close()

	// Pass 2 MUST be strictly idempotent (total_changes == 0).
	pass2, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("pass 2 ReconcileDB error: %v", err)
	}
	if pass2["total_changes"] != 0 ||
		pass2["fts_tweets_backfilled"] != 0 ||
		pass2["fts_vision_resynced"] != 0 ||
		pass2["fts_youtube_keys_normalized"] != 0 ||
		pass2["transcript_entities_fixed"] != 0 ||
		pass2["ad_story_media_skipped"] != int64(0) {
		t.Fatalf("pass 2 must be strictly idempotent (total_changes==0), got: %+v", pass2)
	}
}

func TestWave62UpsertTweetMediaRejectsOrphans(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)
	defer db.Close()

	_, err := db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state) VALUES ('tw_real', '@alice', 'hello', 'complete')`)
	if err != nil {
		t.Fatal(err)
	}

	items := []TweetMedia{{MediaIndex: 0, MediaType: "photo", RemoteURL: "https://pbs.twimg.com/media/test.jpg"}}
	if n := UpsertTweetMedia(db, "tw_nonexistent", items); n != 0 {
		t.Fatalf("UpsertTweetMedia for orphan tweet_id = %d, want 0", n)
	}
	if n := UpsertTweetMedia(db, "tw_real", items); n != 1 {
		t.Fatalf("UpsertTweetMedia for existing tweet_id = %d, want 1", n)
	}

	var cnt int64
	_ = db.Query(`SELECT COUNT(*) FROM tweet_media`, func(st *sqlite.Stmt) error {
		cnt = st.ColumnInt64(0)
		return nil
	})
	if cnt != 1 {
		t.Fatalf("tweet_media count = %d, want 1", cnt)
	}
}

func TestWave62MediaStatsExcludesSkippedPolicyClass(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)
	defer db.Close()

	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES
		('t_ok', '@a', 'ok', 'complete', 'insight'),
		('t_blank', '@a', 'blank', 'complete', 'insight'),
		('t_ad', '@a', 'ad', 'complete', 'ad'),
		('t_err', '@a', 'err', 'complete', 'insight')`)
	_, _ = db.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, processed_at, error) VALUES
		('t_ok', 0, 'photo', 'https://pbs.twimg.com/1.jpg', 'media/1.jpg', '2026-12-16T00:00:00Z', ''),
		('t_blank', 0, 'photo', 'https://pbs.twimg.com/2.jpg', 'media/2.jpg', '2026-12-16T00:00:00Z', 'skipped_blank_frame'),
		('t_ad', 0, 'photo', 'https://pbs.twimg.com/3.jpg', 'media/3.jpg', '2026-12-16T00:00:00Z', 'skipped_policy_class'),
		('t_err', 0, 'photo', 'https://pbs.twimg.com/4.jpg', '', '', 'HTTP 404')`)

	eng := &Engine{DB: db, DataDir: dir}
	st := eng.MediaStats()
	if st["failed"] != int64(1) {
		t.Fatalf("MediaStats failed = %v, want 1 (excluding skipped_blank_frame and skipped_policy_class)", st["failed"])
	}
	if st["processed"] != int64(3) {
		t.Fatalf("MediaStats processed = %v, want 3", st["processed"])
	}
}

func TestWave69ReconcileTransitiveQuotesAndCleanups(t *testing.T) {
	dir := t.TempDir()
	db := setupReconcileTestDB(t, dir)
	for _, ddl := range []string{
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, handle TEXT, name TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, title TEXT, published_ts INTEGER, transcript_status TEXT, transcript_error TEXT, retry_attempts INTEGER DEFAULT 0, retry_after TEXT)`,
		`CREATE TABLE extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, facet TEXT, resolved INTEGER DEFAULT 0, first_seen_at TEXT, last_seen_at TEXT, stale INTEGER DEFAULT 0)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, errors TEXT)`,
	} {
		if err := db.Exec(ddl); err != nil {
			t.Fatalf("extra ddl: %v", err)
		}
	}

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('tayloraharen')`)
	// Watchlist tweet -> quotes q1 -> quotes q2 (2-hop transitive quote chain MUST be preserved!).
	// Unreachable stray tweet (ai_class NULL) MUST be removed.
	// Historical removed-expert tweet (ai_class='keep') MUST be preserved (D-121).
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, author_name, clean_text, raw_text, quote_tweet_id, reply_to_tweet_id, content_state, ai_class, ai_summary, ai_done_at) VALUES
		('w1', 'youtube:UCMVj6aJIWiGMO4r5Ls6X0uw', '@TaylorAHaren', 'Taylor Haren', 'Watchlist tweet', 'Watchlist tweet', 'q1', 'null', 'complete', 'keep', 'mock fallback proof description', '2026-12-16T00:00:00Z'),
		('q1', 'u_q1', '@quoted1', 'Q1', 'Direct quote parent', 'Direct quote parent', 'q2', NULL, 'complete', NULL, NULL, NULL),
		('q2', 'u_q2', '@quoted2', 'Q2', 'Nested 2-hop quote parent', 'Nested 2-hop quote parent', NULL, NULL, 'complete', NULL, NULL, NULL),
		('hist1', 'u_hist', '@formerexpert', 'Former', 'Historical expert tweet', 'Historical expert tweet', NULL, NULL, 'complete', 'keep', 'Real summary', '2026-12-15T00:00:00Z'),
		('stray1', 'u_stray', '@randomstray', 'Stray', 'Unreachable stray tweet', 'Unreachable stray tweet', NULL, NULL, 'complete', NULL, NULL, NULL)`)
	for _, id := range []string{"w1", "q1", "q2", "hist1", "stray1"} {
		_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', '@a', 'body')`, id)
	}
	// Enabled YT channel with stuck LIVE_STREAM_OFFLINE video + orphan ai|youtube chunk_meta and orphan YT FTS.
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, author_id, handle, name, enabled) VALUES ('UC_ok', 'youtube:UC_ok', '@okch', 'OK', 1)`)
	_, _ = db.ExecArgs(`INSERT INTO authors(author_id, platform, handle, name, aliases, first_seen_at, last_seen_at) VALUES ('youtube:UC_ok', 'youtube', '@okch', 'OK', '[]', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, published_ts, transcript_status, transcript_error, retry_attempts, retry_after) VALUES ('WkU5lOl1GqU', 'UC_ok', 'Live', 1765800000, 'unavailable', 'playability LIVE_STREAM_OFFLINE: will begin in 45 hours', 5, NULL)`)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, idx, kind, ref, author_id, author) VALUES (10, 'ai|youtube:KVDs3-zuTyo:en:True', 0, 'youtube', 'yt:KVDs3-zuTyo#0', 'youtube:UC_orphan', '@huberman')`)
	_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('youtube', 'youtube:KVDs3-zuTyo:en:True', 'Huberman', '@huberman', 'body')`)
	db.Close()

	dry, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("dry ReconcileDB: %v", err)
	}
	if dry["stray_non_wl_tweets_removed"] != 1 {
		t.Fatalf("stray_non_wl_tweets_removed=%v want 1 (q1/q2/hist1 preserved)", dry["stray_non_wl_tweets_removed"])
	}
	if dry["literal_null_replies_fixed"] != int64(1) {
		t.Fatalf("literal_null_replies_fixed=%v want 1", dry["literal_null_replies_fixed"])
	}
	if dry["mock_summaries_scrubbed"] != int64(1) {
		t.Fatalf("mock_summaries_scrubbed=%v want 1", dry["mock_summaries_scrubbed"])
	}
	if dry["yt_tweet_author_ids_fixed"] != 1 {
		t.Fatalf("yt_tweet_author_ids_fixed=%v want 1", dry["yt_tweet_author_ids_fixed"])
	}
	if dry["stuck_live_videos_reset"] != int64(1) {
		t.Fatalf("stuck_live_videos_reset=%v want 1", dry["stuck_live_videos_reset"])
	}
	if dry["orphan_yt_chunks_removed"] != 1 || dry["orphan_yt_fts_removed"] != 1 {
		t.Fatalf("orphan yt cleanup mismatch: chunks=%v fts=%v", dry["orphan_yt_chunks_removed"], dry["orphan_yt_fts_removed"])
	}

	// Apply live pass
	if _, err := ReconcileDB(dir, false); err != nil {
		t.Fatalf("live ReconcileDB: %v", err)
	}
	// Second dry-run MUST converge to total_changes == 0
	pass2, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("pass2 dry ReconcileDB: %v", err)
	}
	if pass2["total_changes"] != 0 {
		t.Fatalf("expected idempotent total_changes=0, got %+v", pass2)
	}
}

func TestWave70ReconcileReapsStaleRunningRunsIdempotently(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite3 unavailable: %v", err)
	}
	for _, stmt := range []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, content_state TEXT, reply_to_tweet_id TEXT, quote_tweet_id TEXT, ai_class TEXT, ai_summary TEXT)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, linked_tweet_id TEXT, author_handle TEXT)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, handle TEXT, name TEXT)`,
		`CREATE TABLE fts (kind TEXT, ext_id TEXT, title TEXT, author TEXT, body TEXT)`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, status TEXT, started_at TEXT, finished_at TEXT, errors TEXT)`,
		`INSERT INTO runs VALUES ('run_zombie', 'x', 'scheduled', 'running', '2026-12-17T00:00:00Z', NULL, NULL)`,
		`INSERT INTO runs VALUES ('run_fresh', 'x', 'scheduled', 'running', '2099-01-01T00:00:00Z', NULL, NULL)`,
	} {
		if _, err := db.ExecArgs(stmt); err != nil {
			db.Close()
			t.Fatalf("setup %q: %v", stmt, err)
		}
	}
	db.Close()

	dry, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("dry ReconcileDB: %v", err)
	}
	if dry["stale_running_runs_reaped"] != int64(1) {
		t.Fatalf("dry stale_running_runs_reaped=%v want 1", dry["stale_running_runs_reaped"])
	}

	if _, err := ReconcileDB(dir, false); err != nil {
		t.Fatalf("live ReconcileDB: %v", err)
	}

	pass2, err := ReconcileDB(dir, true)
	if err != nil {
		t.Fatalf("pass2 dry ReconcileDB: %v", err)
	}
	if pass2["total_changes"] != 0 {
		t.Fatalf("expected idempotent total_changes=0, got %+v", pass2)
	}

	chk, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatalf("reopen: %v", err)
	}
	defer chk.Close()
	got := map[string]string{}
	_ = chk.Query("SELECT run_id, status || '|' || COALESCE(errors,'') FROM runs", func(st *sqlite.Stmt) error {
		got[st.ColumnText(0)] = st.ColumnText(1)
		return nil
	})
	if !strings.HasPrefix(got["run_zombie"], "failed|") || !strings.Contains(got["run_zombie"], "STALE_RUNNING_REAPED") {
		t.Fatalf("run_zombie not reaped cleanly: %q", got["run_zombie"])
	}
	if got["run_fresh"] != "running|" {
		t.Fatalf("run_fresh should remain running, got %q", got["run_fresh"])
	}
}
