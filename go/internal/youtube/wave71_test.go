package youtube

import (
	"encoding/json"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func openWave71YTTestDB(t *testing.T) *sqlite.DB {
	t.Helper()
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w71_yt.sqlite"), false)
	if err != nil {
		t.Fatalf("open db: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	for _, stmt := range []string{
		`CREATE TABLE runs (
			run_id TEXT PRIMARY KEY,
			source TEXT,
			trigger TEXT,
			relevant_date TEXT,
			status TEXT,
			started_at TEXT,
			finished_at TEXT,
			counts TEXT,
			errors TEXT
		)`,
		`CREATE TABLE videos (
			video_id TEXT PRIMARY KEY,
			channel_id TEXT,
			url TEXT,
			title TEXT,
			published_at TEXT,
			published_ts INTEGER,
			duration_ms INTEGER,
			content_kind TEXT,
			transcript_status TEXT,
			transcript_error TEXT,
			last_attempt_at TEXT,
			retry_attempts INTEGER DEFAULT 0,
			retry_after TEXT
		)`,
	} {
		if err := db.Exec(stmt); err != nil {
			t.Fatalf("schema failed: %v", err)
		}
	}
	return db
}

func TestWave71SyncInterruptedErrorCode(t *testing.T) {
	db := openWave71YTTestDB(t)
	eng := &search.Engine{DB: db}

	rid := "run_w71_interrupted"
	_, err := db.ExecArgs(
		`INSERT INTO runs(run_id, source, trigger, relevant_date, status, started_at) VALUES (?, 'youtube', 'manual', '2026-12-17', 'running', '2026-12-17T10:00:00Z')`,
		rid,
	)
	if err != nil {
		t.Fatalf("insert running row: %v", err)
	}

	stats := map[string]any{
		"channels_synced":       1,
		"new_videos":            2,
		"transcripts_completed": 0,
		"transcripts_failed":    0,
		"shorts_skipped":        0,
	}
	finalizeInterruptedSyncRun(eng, rid, stats, nil)

	var status, finishedAt, errsRaw string
	err = db.Query(`SELECT COALESCE(status,''), COALESCE(finished_at,''), COALESCE(errors,'') FROM runs WHERE run_id=?`, func(st *sqlite.Stmt) error {
		status = st.ColumnText(0)
		finishedAt = st.ColumnText(1)
		errsRaw = st.ColumnText(2)
		return nil
	}, rid)
	if err != nil {
		t.Fatalf("query runs: %v", err)
	}
	if status != "partial" {
		t.Fatalf("status=%q want partial", status)
	}
	if finishedAt == "" {
		t.Fatalf("expected non-empty finished_at after interrupted finalization")
	}
	var errList []map[string]any
	if err := json.Unmarshal([]byte(errsRaw), &errList); err != nil {
		t.Fatalf("unmarshal errors=%q: %v", errsRaw, err)
	}
	if len(errList) != 1 || errList[0]["code"] != "SYNC_INTERRUPTED" || errList[0]["source"] != "youtube" {
		t.Fatalf("unexpected errors payload: %+v", errList)
	}

	// Verify already-finalized runs are NOT overwritten.
	ridDone := "run_w71_done"
	_, _ = db.ExecArgs(
		`INSERT INTO runs(run_id, source, trigger, relevant_date, status, started_at, finished_at) VALUES (?, 'youtube', 'manual', '2026-12-17', 'success', '2026-12-17T10:00:00Z', '2026-12-17T10:01:00Z')`,
		ridDone,
	)
	finalizeInterruptedSyncRun(eng, ridDone, stats, nil)
	var doneStatus string
	_ = db.Query(`SELECT COALESCE(status,'') FROM runs WHERE run_id=?`, func(st *sqlite.Stmt) error {
		doneStatus = st.ColumnText(0)
		return nil
	}, ridDone)
	if doneStatus != "success" {
		t.Fatalf("already-finalized run status changed to %q", doneStatus)
	}
}

func TestWave71TranscriptFetchFailedErrorCode(t *testing.T) {
	db := openWave71YTTestDB(t)
	eng := &search.Engine{DB: db}

	_, err := db.ExecArgs(`INSERT INTO videos(video_id, channel_id, title, transcript_status) VALUES ('vid_fail_1', 'UC_test', 'Failing Video', 'pending')`)
	if err != nil {
		t.Fatalf("insert video: %v", err)
	}

	stats := map[string]any{
		"channels_synced":       1,
		"new_videos":            1,
		"transcripts_completed": 0,
		"transcripts_failed":    0,
		"shorts_skipped":        0,
	}
	commitOneTranscript(eng, transcriptFetchResult{
		channelID:  "UC_test",
		videoID:    "vid_fail_1",
		failStatus: "failed",
		failMsg:    "timedtext_http_429",
	}, stats)

	trFailed, _ := stats["transcripts_failed"].(int)
	if trFailed != 1 {
		t.Fatalf("transcripts_failed=%d want 1", trFailed)
	}

	errs := appendTranscriptFailureError(nil, trFailed)
	if len(errs) != 1 {
		t.Fatalf("expected 1 structured error, got %+v", errs)
	}
	entry, ok := errs[0].(map[string]any)
	if !ok {
		t.Fatalf("unexpected error entry type: %T", errs[0])
	}
	if entry["source"] != "youtube" || entry["code"] != "TRANSCRIPT_FETCH_FAILED" {
		t.Fatalf("unexpected error entry: %+v", entry)
	}

	// Non-empty errs must not duplicate TRANSCRIPT_FETCH_FAILED, and 0 failures must not append.
	if got := appendTranscriptFailureError(errs, 2); len(got) != 1 {
		t.Fatalf("expected no duplicate when errs non-empty, got %+v", got)
	}
	if got := appendTranscriptFailureError(nil, 0); len(got) != 0 {
		t.Fatalf("expected empty errs when trFailed=0, got %+v", got)
	}
}
