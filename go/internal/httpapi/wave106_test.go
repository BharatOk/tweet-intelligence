package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"net/url"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave106ReapStaleScheduledXRunsInsertsErrors(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	old10m := time.Now().UTC().Add(-10 * time.Minute).Format(time.RFC3339)
	old45m := time.Now().UTC().Add(-45 * time.Minute).Format(time.RFC3339)
	old30h := time.Now().UTC().Add(-30 * time.Hour).Format(time.RFC3339)

	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,counts) VALUES ('r_sched_run','x','scheduled','running',?,'{"saved":0}')`, old10m)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,paused_at,counts) VALUES ('r_sched_pause','x','scheduled','paused',?,?,?)`, old45m, old45m, `{"saved":3}`)
	_, _ = db.ExecArgs(`INSERT INTO runs(run_id,source,trigger,status,started_at,paused_at,counts) VALUES ('r_manual_pause','x','manual','paused',?,?,?)`, old30h, old30h, `{"saved":1}`)

	reaped := s.reapStaleScheduledXRuns()
	if reaped != 2 {
		t.Fatalf("expected 2 reaped scheduled runs, got %d", reaped)
	}

	var errCnt int64
	_ = db.Query(`SELECT COUNT(*) FROM errors WHERE code IN ('STALE_SCHEDULED_X_TIMEOUT','STALE_PAUSED_SCHEDULED_RETIRED')`, func(st *sqlite.Stmt) error {
		errCnt = st.ColumnInt64(0)
		return nil
	})
	if errCnt != 2 {
		t.Fatalf("expected 2 error ledger rows from reapStaleScheduledXRuns, got %d", errCnt)
	}
}

func TestWave106DiskSpaceHysteresisAndProxyHeaders(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	if st, p, _ := s.evalDiskSpace(10 << 30); st != "ok" || p {
		t.Fatalf("10 GiB expected ok/false, got %s/%v", st, p)
	}
	if st, p, _ := s.evalDiskSpace(3 << 30); st != "warn" || p {
		t.Fatalf("3 GiB expected warn/false, got %s/%v", st, p)
	}
	if st, p, _ := s.evalDiskSpace(400 << 20); st != "low" || !p {
		t.Fatalf("400 MiB expected low/true, got %s/%v", st, p)
	}
	// Hysteresis: 700 MiB is > 512 MiB but < 1 GiB -> must remain paused
	if st, p, _ := s.evalDiskSpace(700 << 20); st != "low" || !p {
		t.Fatalf("700 MiB hysteresis expected low/true, got %s/%v", st, p)
	}
	// 2 GiB >= 1 GiB -> resumes, still < 5 GiB -> warn
	if st, p, _ := s.evalDiskSpace(2 << 30); st != "warn" || p {
		t.Fatalf("2 GiB resume expected warn/false, got %s/%v", st, p)
	}

	for _, hdr := range []string{"x-real-ip", "forwarded"} {
		w := &Response{Header: map[string]string{}}
		s.ServeRequest(w, &Request{
			Method: "GET",
			Path:   "/health",
			Header: map[string]string{"host": "127.0.0.1:3010", hdr: "1.2.3.4"},
			Query:  url.Values{},
		})
		if w.Status != 403 {
			t.Fatalf("expected 403 for %s header, got %d", hdr, w.Status)
		}
	}
}

func TestWave106ErrorsServerSideFilterAndNegativeChunkOrdinal(t *testing.T) {
	db, dir := newTestDB(t)
	defer db.Close()
	eng := &search.Engine{DB: db, DataDir: dir}
	s := New(eng, 0)

	now := time.Now().UTC().Format(time.RFC3339)
	_, _ = db.ExecArgs(`INSERT INTO errors(run_id,source,facet,code,message,resolved,first_seen_at,last_seen_at,occurrences,stale) VALUES ('r1','youtube','youtube','YT_ERR','yt fail',0,?,?,1,0)`, now, now)
	_, _ = db.ExecArgs(`INSERT INTO errors(run_id,source,facet,code,message,resolved,first_seen_at,last_seen_at,occurrences,stale) VALUES ('r2','x','x','X_ERR','x fail',0,?,?,1,0)`, now, now)

	w := &Response{Header: map[string]string{}}
	s.ServeRequest(w, &Request{
		Method: "GET",
		Path:   "/v1/errors",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Query:  url.Values{"source": []string{"youtube"}},
	})
	if w.Status != 200 {
		t.Fatalf("expected 200, got %d", w.Status)
	}
	var body struct {
		Data struct {
			Total int64            `json:"total"`
			Items []map[string]any `json:"items"`
		} `json:"data"`
	}
	if err := json.Unmarshal(w.Body.Bytes(), &body); err != nil {
		t.Fatalf("unmarshal: %v", err)
	}
	if body.Data.Total != 1 || len(body.Data.Items) != 1 || body.Data.Items[0]["code"] != "YT_ERR" {
		t.Fatalf("unexpected filtered errors: %+v", body.Data)
	}

	// Negative ordinal must be rejected with 400
	badChunk, _ := json.Marshal(map[string]any{
		"item_key":  "k1",
		"ordinal":   -1,
		"bytes_b64": base64.StdEncoding.EncodeToString([]byte("hi")),
		"final":     false,
	})
	w2 := &Response{Header: map[string]string{}}
	s.ServeRequest(w2, &Request{
		Method: "POST",
		Path:   "/v1/x/content-chunks",
		Header: map[string]string{"host": "127.0.0.1:3010"},
		Query:  url.Values{},
		Body:   badChunk,
	})
	if w2.Status != 400 {
		t.Fatalf("expected 400 for negative ordinal, got %d", w2.Status)
	}
}
