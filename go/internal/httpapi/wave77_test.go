//go:build !ti_mcp

package httpapi

import (
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave77SnowflakePostedTSFallbackAtIngestion(t *testing.T) {
	db, dir := newTestDB(t)
	eng := &search.Engine{
		DB:           db,
		DataDir:      dir,
		SettingsPath: filepath.Join(dir, "settings.json"),
	}
	// Attach MiniLM8 when present in repo data/models so extra_vecs.date_ts is exercised end-to-end.
	modelPath := filepath.Join("..", "..", "..", "data", "models", "minilm_l6_int8.bin")
	if mlm, err := embed.LoadMiniLM8(modelPath, 1); err == nil && mlm != nil {
		eng.MLM = mlm
		defer mlm.Close()
	}

	srv := New(eng, 30*time.Second)

	code, runDoc := doReq(t, srv, "POST", "/v1/runs", `{"scope":"x","trigger":"manual"}`)
	if code != 200 || runDoc["ok"] != true {
		t.Fatalf("start run failed: %d %v", code, runDoc)
	}
	runID := runDoc["data"].(map[string]any)["run_id"].(string)

	const snowID = "2133759965764428129"
	wantTM, ok := search.SnowflakeTime(snowID)
	if !ok {
		t.Fatalf("SnowflakeTime(%s) unexpectedly returned ok=false", snowID)
	}

	batchBody := `{"run_id":"` + runID + `","batch_id":"b_w77_snow","records":[{"tweet_id":"` + snowID + `","url":"https://x.com/coldemailchris/status/` + snowID + `","author_id":"x:w77","author_handle":"@coldemailchris","author_name":"Chris","clean_text":"Snowflake timestamp fallback test for cold email deliverability","posted_at":""}]}`
	code, bDoc := doReq(t, srv, "POST", "/v1/x/batches", batchBody)
	if code != 200 || bDoc["ok"] != true {
		t.Fatalf("POST /v1/x/batches failed: %d %v", code, bDoc)
	}

	var gotPostedAt string
	var gotPostedTS int64
	if err := db.Query(`SELECT COALESCE(posted_at,''), COALESCE(posted_ts,0) FROM tweets WHERE tweet_id=?`, func(st *sqlite.Stmt) error {
		gotPostedAt = st.ColumnText(0)
		gotPostedTS = st.ColumnInt64(1)
		return nil
	}, snowID); err != nil {
		t.Fatalf("query tweets: %v", err)
	}
	if gotPostedAt == "" {
		t.Fatalf("expected non-empty derived posted_at for snowflake %s", snowID)
	}
	if gotPostedTS <= 0 || gotPostedTS != wantTM.Unix() {
		t.Fatalf("posted_ts = %d, want %d (>0)", gotPostedTS, wantTM.Unix())
	}
	if gotPostedAt != wantTM.Format(time.RFC3339) {
		t.Fatalf("posted_at = %q, want %q", gotPostedAt, wantTM.Format(time.RFC3339))
	}

	if eng.MLM != nil {
		var vecDateTS int64
		var vecFound bool
		if err := db.Query(`SELECT COALESCE(date_ts,0) FROM extra_vecs WHERE source=?`, func(st *sqlite.Stmt) error {
			vecFound = true
			vecDateTS = st.ColumnInt64(0)
			return nil
		}, "tweet:"+snowID); err != nil {
			t.Fatalf("query extra_vecs: %v", err)
		}
		if !vecFound {
			t.Fatalf("expected extra_vecs row for tweet:%s when embedder is loaded", snowID)
		}
		if vecDateTS <= 0 || vecDateTS != wantTM.Unix() {
			t.Fatalf("extra_vecs.date_ts = %d, want %d (>0)", vecDateTS, wantTM.Unix())
		}
	}
}
