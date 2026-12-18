//go:build !ti_mcp

package httpapi

import (
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave78IngestionDowngradesRTStubToPartial(t *testing.T) {
	db, dir := newTestDB(t)
	eng := &search.Engine{
		DB:           db,
		DataDir:      dir,
		SettingsPath: filepath.Join(dir, "settings.json"),
	}
	srv := New(eng, 30*time.Second)

	code, runDoc := doReq(t, srv, "POST", "/v1/runs", `{"scope":"x","trigger":"manual"}`)
	if code != 200 || runDoc["ok"] != true {
		t.Fatalf("start run failed: %d %v", code, runDoc)
	}
	runID := runDoc["data"].(map[string]any)["run_id"].(string)

	const stubID = "2133773579527589944"
	const fullID = "2133773579527589945"
	const rtStub = "RT @MitchellKeller_ Building outbound systems for B2B agencies requires strict inbox placement monitoring and sender rotation across every…"
	if gotRunes := len([]rune(rtStub)); gotRunes != 139 {
		t.Fatalf("test fixture rtStub rune length = %d, want 139", gotRunes)
	}

	batchBody := `{"run_id":"` + runID + `","batch_id":"b_w78_rt_stub","records":[` +
		`{"tweet_id":"` + stubID + `","url":"https://x.com/MitchellKeller_/status/` + stubID + `","author_id":"x:w78_rt","author_handle":"@MitchellKeller_","author_name":"Mitchell Keller","clean_text":"` + rtStub + `","content_state":"complete"},` +
		`{"tweet_id":"` + fullID + `","url":"https://x.com/MitchellKeller_/status/` + fullID + `","author_id":"x:w78_rt","author_handle":"@MitchellKeller_","author_name":"Mitchell Keller","clean_text":"Complete outbound deliverability playbook with verified inbox placement benchmarks across 12 sending domains.","content_state":"complete"}` +
		`]}`
	code, bDoc := doReq(t, srv, "POST", "/v1/x/batches", batchBody)
	if code != 200 || bDoc["ok"] != true {
		t.Fatalf("POST /v1/x/batches failed: %d %v", code, bDoc)
	}

	stateOf := func(tid string) string {
		var state string
		if err := db.Query("SELECT COALESCE(content_state,'') FROM tweets WHERE tweet_id=?", func(st *sqlite.Stmt) error {
			state = st.ColumnText(0)
			return nil
		}, tid); err != nil {
			t.Fatalf("query tweets(%s): %v", tid, err)
		}
		return state
	}

	if got := stateOf(stubID); got != "partial" {
		t.Fatalf("truncated RT stub %s stored with content_state=%q, want %q", stubID, got, "partial")
	}
	if got := stateOf(fullID); got != "complete" {
		t.Fatalf("complete tweet %s stored with content_state=%q, want %q", fullID, got, "complete")
	}
	if !search.IsStrictlyTruncatedStub("RT @MitchellKeller_ Cold email &amp; outbound deliverability playbook for B2B agencies scaling past 10k sends per week without burning…", false) {
		t.Fatalf("expected IsStrictlyTruncatedStub=true for HTML-entity-escaped RT stub")
	}
}
