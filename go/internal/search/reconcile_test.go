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

	// 2) Live run applies all changes atomically.
	applyStats, err := ReconcileDB(dir, false)
	if err != nil {
		t.Fatalf("ReconcileDB(dryRun=false) error: %v", err)
	}
	if applyStats["stubs_downgraded"] != 3 ||
		applyStats["html_entities_fixed"] != 1 ||
		applyStats["handles_normalized"] != 4 ||
		applyStats["orphaned_media_removed"] != int64(1) {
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
		secondStats["orphaned_media_removed"] != int64(0) {
		t.Fatalf("expected 0 changes on second run, got: %+v", secondStats)
	}
}
