package search

import (
	"testing"

	"tweet-intelligence/internal/sqlite"
)

// Wave 93E: bookmarked ad/story tweets and their media must survive the
// backfill-vectors, reconcile-db, and MediaStats pipelines.
func TestWave93EBookmarkedAdStoryPreservedAcrossPipelines(t *testing.T) {
	// --- 1. backfill-vectors embeds a bookmarked ad tweet (and still skips a plain ad) ---
	dir, db := setupBackfillVectorsDB(t)
	EnsureWave72Schema(db)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES ('tw_bm_ad','@stranger_author','Bookmarked ad insight worth embedding','complete','ad')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES ('tw_plain_ad','@stranger_author','Plain ad text must stay excluded','complete','ad')`)
	_, _ = db.ExecArgs(`UPDATE tweets SET is_bookmarked=1 WHERE tweet_id='tw_bm_ad'`)
	db.Close()

	// Dry-run needs no MiniLM model: exactly 1 missing tweet (the bookmarked ad), plain ad excluded.
	dry, err := BackfillVectors(dir, 200, true)
	if err != nil {
		t.Fatalf("BackfillVectors dry-run error: %v", err)
	}
	if got := dry["missing_tweets"]; got != 1 {
		t.Fatalf("expected missing_tweets=1 (bookmarked ad only), got %v", got)
	}

	// --- 2. reconcile-db un-skips bookmarked media but not plain ad media ---
	rdir := t.TempDir()
	rdb := setupReconcileTestDB(t, rdir)
	EnsureWave72Schema(rdb)
	_, _ = rdb.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES ('tw_bm_media','@stranger_author','Bookmarked ad with image','complete','ad')`)
	_, _ = rdb.ExecArgs(`INSERT INTO tweets(tweet_id, author_handle, clean_text, content_state, ai_class) VALUES ('tw_plain_media','@stranger_author','Plain ad with image','complete','ad')`)
	_, _ = rdb.ExecArgs(`UPDATE tweets SET is_bookmarked=1 WHERE tweet_id='tw_bm_media'`)
	_, _ = rdb.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, processed_at, error) VALUES ('tw_bm_media',0,'photo','https://pbs.twimg.com/bm.jpg','','2026-12-18T01:00:00Z','skipped_policy_class')`)
	_, _ = rdb.ExecArgs(`INSERT INTO tweet_media(tweet_id, media_index, media_type, remote_url, local_path, processed_at, error) VALUES ('tw_plain_media',0,'photo','https://pbs.twimg.com/plain.jpg','','2026-12-18T01:00:00Z','skipped_policy_class')`)

	res, err := ReconcileDB(rdir, false)
	if err != nil {
		t.Fatalf("ReconcileDB error: %v", err)
	}
	if got := res["bookmarked_media_unskipped"]; got != int64(1) {
		t.Fatalf("expected bookmarked_media_unskipped=1, got %v", got)
	}
	var bmErr, bmProc, plainErr string
	_ = rdb.Query(`SELECT COALESCE(error,''), COALESCE(processed_at,'') FROM tweet_media WHERE tweet_id='tw_bm_media'`, func(st *sqlite.Stmt) error {
		bmErr, bmProc = st.ColumnText(0), st.ColumnText(1)
		return nil
	})
	_ = rdb.Query(`SELECT COALESCE(error,'') FROM tweet_media WHERE tweet_id='tw_plain_media'`, func(st *sqlite.Stmt) error {
		plainErr = st.ColumnText(0)
		return nil
	})
	if bmErr != "" || bmProc != "" {
		t.Fatalf("bookmarked media not un-skipped: error=%q processed_at=%q", bmErr, bmProc)
	}
	if plainErr != "skipped_policy_class" {
		t.Fatalf("non-bookmarked ad media should stay policy-skipped, got error=%q", plainErr)
	}

	// --- 3. MediaStats keeps bookmarked ad media visible as pending ---
	eng := &Engine{DB: rdb}
	st := eng.MediaStats()
	if pd, _ := st["pending_download"].(int64); pd < 1 {
		t.Fatalf("MediaStats hid bookmarked ad media: pending_download=%v stats=%+v", st["pending_download"], st)
	}
	rdb.Close() // release before t.TempDir cleanup (Close is idempotent)
}
