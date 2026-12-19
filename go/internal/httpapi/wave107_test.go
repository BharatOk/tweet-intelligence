package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"net/url"
	"os"
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave107TerminalRunRejectsLateBatchAndCleansChunkStage(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	now := time.Now().UTC().Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,finished_at,counts) VALUES ('r_done','x','manual','completed',?,?,'{"saved":1}')`, now, now)

	rawBatch, _ := json.Marshal(map[string]any{
		"run_id": "r_done",
		"records": []map[string]any{
			{"tweet_id": "999", "author_handle": "alice", "clean_text": "hello"},
		},
	})
	code, resp := s.commitXBatchBytes(rawBatch)
	if code != 409 || resp["code"] != "RUN_ALREADY_TERMINAL" {
		t.Fatalf("expected 409 RUN_ALREADY_TERMINAL, got %d %+v", code, resp)
	}

	// Chunk staging with SHA256_MISMATCH must clean up stageDir
	itemKey := "wave107_bad_sha"
	badChunk, _ := json.Marshal(map[string]any{
		"item_key":     itemKey,
		"ordinal":      0,
		"bytes_b64":    base64.StdEncoding.EncodeToString([]byte("payload")),
		"final":        true,
		"final_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
	})
	w := &Response{Header: map[string]string{}}
	s.ServeRequest(w, &Request{
		Method: "POST",
		Path:   "/v1/x/content-chunks",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Body:   badChunk,
	})
	if w.Status != 400 {
		t.Fatalf("expected 400 SHA256_MISMATCH, got %d", w.Status)
	}
	stageDir := filepath.Join(dir, "staging", embed.SHA256Hex([]byte(itemKey))[:24])
	if _, err := os.Stat(stageDir); !os.IsNotExist(err) {
		t.Fatalf("expected stageDir %s to be removed on SHA256_MISMATCH", stageDir)
	}
}

func TestWave107ReapScheduledAllAndYouTubeRuns(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	old10m := time.Now().UTC().Add(-10 * time.Minute).Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,counts) VALUES ('r_all','all','scheduled','running',?,'{"saved":0}')`, old10m)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,counts) VALUES ('r_yt','youtube','scheduled','running',?,'{"saved":0}')`, old10m)

	reaped := s.reapStaleScheduledXRuns()
	if reaped != 2 {
		t.Fatalf("expected 2 reaped runs (all + youtube), got %d", reaped)
	}
	var failedCnt int64
	_ = db.Query(`SELECT COUNT(*) FROM runs WHERE run_id IN ('r_all','r_yt') AND status='failed'`, func(st *sqlite.Stmt) error {
		failedCnt = st.ColumnInt64(0)
		return nil
	})
	if failedCnt != 2 {
		t.Fatalf("expected both runs failed, got %d", failedCnt)
	}
}

func TestWave107DiskSpaceFailClosedAndEmptyHostGuard(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	if st, _, msg := s.evalDiskSpace(0); st != "unknown" || msg == nil {
		t.Fatalf("expected unknown + msg for freeB=0, got %q / %v", st, msg)
	}

	w := &Response{Header: map[string]string{}}
	s.ServeRequest(w, &Request{
		Method:     "GET",
		Path:       "/health",
		RemoteAddr: "127.0.0.1:54321",
		Header:     map[string]string{},
		Query:      url.Values{},
	})
	if w.Status != 403 {
		t.Fatalf("expected 403 for TCP request with empty Host header, got %d", w.Status)
	}
}
