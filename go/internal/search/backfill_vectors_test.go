package search

import (
	"math"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/sqlite"
)

func setupBackfillVectorsDB(t *testing.T) (string, *sqlite.DB) {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), false)
	if err != nil {
		t.Fatal(err)
	}
	stmts := []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (
			tweet_id TEXT PRIMARY KEY,
			author_id TEXT,
			author_handle TEXT,
			clean_text TEXT,
			raw_text TEXT,
			posted_ts INTEGER,
			content_state TEXT,
			ai_class TEXT,
			model_name TEXT
		)`,
		`CREATE TABLE youtube_channels (
			channel_id TEXT PRIMARY KEY,
			author_id TEXT,
			handle TEXT,
			name TEXT,
			enabled INTEGER DEFAULT 1
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY,
			channel_id TEXT,
			published_ts INTEGER
		)`,
		`CREATE TABLE transcripts (
			video_id TEXT NOT NULL,
			language TEXT NOT NULL,
			is_generated INTEGER NOT NULL,
			text TEXT,
			chunk_spans TEXT,
			fetched_ts INTEGER,
			content_state TEXT,
			model_name TEXT,
			PRIMARY KEY (video_id, language, is_generated)
		)`,
		`CREATE TABLE chunk_meta (
			gid INTEGER PRIMARY KEY,
			source TEXT NOT NULL,
			idx INTEGER NOT NULL,
			kind TEXT NOT NULL,
			ref TEXT NOT NULL
		)`,
		`CREATE TABLE extra_vecs (
			source TEXT PRIMARY KEY,
			kind TEXT NOT NULL,
			author_id TEXT,
			date_ts INTEGER,
			vec BLOB NOT NULL
		)`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	EnsureMediaSchema(db)
	return dir, db
}

func makeNormVec(seed float32) []float32 {
	v := make([]float32, embed.Dim)
	var sumSq float64
	for i := range v {
		val := float32(math.Sin(float64(i+1)*0.1 + float64(seed)))
		v[i] = val
		sumSq += float64(val) * float64(val)
	}
	norm := float32(math.Sqrt(sumSq))
	for i := range v {
		v[i] /= norm
	}
	return v
}

func TestBackfillVectorsDryRunAndBoundedEmbed(t *testing.T) {
	dir, db := setupBackfillVectorsDB(t)

	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('alice')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_id, author_handle, clean_text, posted_ts, content_state, ai_class, model_name) VALUES
		('t1', 'u_alice', '@alice', 'Missing vector tweet one', 1765800100, 'complete', 'keep', NULL),
		('t2', 'u_alice', '@alice', 'Already in chunk_meta', 1765800090, 'complete', 'keep', 'all-MiniLM-L6-v2'),
		('t3', 'u_alice', '@alice', 'Already in extra_vecs', 1765800080, 'complete', 'keep', 'all-MiniLM-L6-v2'),
		('t4', 'u_alice', '@alice', 'Rejected ad tweet', 1765800070, 'complete', 'ad', NULL),
		('t5', 'u_alice', '@alice', 'Partial tweet', 1765800060, 'partial', 'keep', NULL),
		('t6', 'u_bob', '@bob', 'Non watchlist tweet', 1765800050, 'complete', 'keep', NULL)`)
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, idx, kind, ref) VALUES (1, 'tweet:t2', 0, 'tweet', 'tweet:t2')`)
	_, _ = db.ExecArgs(`INSERT INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES ('tweet:t3', 'tweet', 'u_alice', 1765800080, ?)`, embed.EncodeVec(makeNormVec(3)))

	_, _ = db.ExecArgs(`INSERT INTO youtube_channels(channel_id, author_id, handle, name, enabled) VALUES
		('UC_en', 'youtube:UC_en', '@enabledch', 'Enabled Channel', 1),
		('UC_dis', 'youtube:UC_dis', '@disabledch', 'Disabled Channel', 0)`)
	_, _ = db.ExecArgs(`INSERT INTO videos(video_id, channel_id, published_ts) VALUES
		('vid1', 'UC_en', 1765800200),
		('vid2', 'UC_dis', 1765800201)`)
	spansJSON := `[{"chunk_index":0,"text":"Span zero already in chunk_meta","start_ms":0,"end_ms":10000},{"chunk_index":1,"text":"Span one missing","start_ms":10000,"end_ms":20000},{"chunk_index":2,"text":"Span two missing","start_ms":20000,"end_ms":30000}]`
	_, _ = db.ExecArgs(`INSERT INTO transcripts(video_id, language, is_generated, text, chunk_spans, fetched_ts, content_state, model_name) VALUES
		('vid1', 'en', 1, 'Span zero Span one Span two', ?, 1765800200, 'complete', NULL),
		('vid2', 'en', 0, 'Disabled channel transcript', '[{"chunk_index":0,"text":"Disabled"}]', 1765800201, 'complete', NULL)`, spansJSON)
	// Span 0 of vid1 is already in chunk_meta (Python capitalization True).
	_, _ = db.ExecArgs(`INSERT INTO chunk_meta(gid, source, idx, kind, ref) VALUES (2, 'youtube:vid1:en:True', 0, 'youtube', 'yt:vid1#0')`)
	db.Close()

	// 1. Dry-run must succeed WITHOUT any MiniLM model file on disk.
	dryStats, err := BackfillVectors(dir, 200, true)
	if err != nil {
		t.Fatalf("dry-run failed: %v", err)
	}
	if dryStats["missing_tweets"] != 1 || dryStats["missing_youtube_videos"] != 1 || dryStats["missing_youtube_spans"] != 2 {
		t.Fatalf("unexpected dry-run counts: %+v", dryStats)
	}

	// 2. Bounded run with limit=2: embeds t1 (1) + vid1 span 1 (1).
	// vid1 still has span 2 missing, so transcripts.model_name MUST remain NULL.
	callCount := 0
	fakeEmbed := func(txt string) ([]float32, bool) {
		callCount++
		return makeNormVec(float32(callCount)), true
	}
	run1, err := backfillVectorsWithEmbedder(dir, 2, false, fakeEmbed)
	if err != nil {
		t.Fatalf("run1 failed: %v", err)
	}
	if run1["embedded_tweets"] != 1 || run1["embedded_youtube_spans"] != 1 || run1["remaining_tweets"] != 0 || run1["remaining_youtube_videos"] != 1 {
		t.Fatalf("unexpected run1 stats: %+v", run1)
	}

	checkDB, err := sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatal(err)
	}
	var t1Model, vid1Model string
	_ = checkDB.Query("SELECT COALESCE(model_name,'') FROM tweets WHERE tweet_id='t1'", func(st *sqlite.Stmt) error { t1Model = st.ColumnText(0); return nil })
	_ = checkDB.Query("SELECT COALESCE(model_name,'') FROM transcripts WHERE video_id='vid1'", func(st *sqlite.Stmt) error { vid1Model = st.ColumnText(0); return nil })
	checkDB.Close()
	if t1Model != "all-MiniLM-L6-v2" {
		t.Fatalf("t1 model_name=%q want all-MiniLM-L6-v2", t1Model)
	}
	if vid1Model != "" {
		t.Fatalf("vid1 model_name=%q want empty while span 2 is still unembedded", vid1Model)
	}

	// 3. Second run completes span 2 of vid1 and stamps model_name='all-MiniLM-L6-v2'.
	run2, err := backfillVectorsWithEmbedder(dir, 10, false, fakeEmbed)
	if err != nil {
		t.Fatalf("run2 failed: %v", err)
	}
	if run2["embedded_tweets"] != 0 || run2["embedded_youtube_spans"] != 1 || run2["remaining_tweets"] != 0 || run2["remaining_youtube_videos"] != 0 {
		t.Fatalf("unexpected run2 stats: %+v", run2)
	}

	checkDB, err = sqlite.Open(filepath.Join(dir, "ti.sqlite"), true)
	if err != nil {
		t.Fatal(err)
	}
	defer checkDB.Close()
	_ = checkDB.Query("SELECT COALESCE(model_name,'') FROM transcripts WHERE video_id='vid1'", func(st *sqlite.Stmt) error { vid1Model = st.ColumnText(0); return nil })
	if vid1Model != "all-MiniLM-L6-v2" {
		t.Fatalf("vid1 model_name=%q want all-MiniLM-L6-v2 after all spans embedded", vid1Model)
	}

	// Verify stored blobs decode cleanly via embed.DecodeVec (exact format scoreExtraVecs reads).
	for _, src := range []string{"tweet:t1", "youtube:vid1:en:true#1", "youtube:vid1:en:true#2"} {
		var blob []byte
		_ = checkDB.Query("SELECT vec FROM extra_vecs WHERE source=?", func(st *sqlite.Stmt) error {
			blob = st.ColumnBlobCopy(0)
			return nil
		}, src)
		dec := embed.DecodeVec(blob)
		if len(dec) != embed.Dim {
			t.Fatalf("extra_vecs %s decoded len=%d want %d", src, len(dec), embed.Dim)
		}
	}
}
