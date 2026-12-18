//go:build !ti_mcp

package httpapi

import (
	"path/filepath"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func setupWave73TestServer(t *testing.T) (*Server, *sqlite.DB) {
	t.Helper()
	db, dir := newTestDB(t)
	srv := New(&search.Engine{
		DB:           db,
		DataDir:      dir,
		SettingsPath: filepath.Join(dir, "settings.json"),
	}, 30*time.Second)
	return srv, db
}

func TestWave73LinkedInStatusAndPatchToggle(t *testing.T) {
	srv, db := setupWave73TestServer(t)
	search.EnsureWave72Schema(db)

	_, _ = srv.eng.UpsertLinkedInExpert("https://www.linkedin.com/in/nick-abraham/", "Nick Abraham")
	_, _ = search.UpsertLinkedInPost(db, search.LinkedInPost{
		PostID:       "li_http_7301",
		AuthorHandle: "nick-abraham",
		AuthorName:   "Nick Abraham",
		Text:         "Deliverability benchmark post",
		Media:        []search.LinkedInMedia{{MediaIndex: 0, URL: "https://media.licdn.com/a.jpg"}},
	})

	code, doc := doReq(t, srv, "GET", "/v1/linkedin/status", "")
	if code != 200 {
		t.Fatalf("GET /v1/linkedin/status = %d doc=%v", code, doc)
	}
	data, _ := doc["data"].(map[string]any)
	if toInt64(data["post_count"]) != 1 || toInt64(data["media_count"]) != 1 || toInt64(data["pending_media"]) != 1 {
		t.Fatalf("unexpected linkedin status: %+v", data)
	}

	code, doc = doReq(t, srv, "PATCH", "/v1/linkedin/experts/nick-abraham", `{"enabled":false}`)
	if code != 200 {
		t.Fatalf("PATCH /v1/linkedin/experts/nick-abraham = %d doc=%v", code, doc)
	}
	data, _ = doc["data"].(map[string]any)
	exp, _ := data["expert"].(map[string]any)
	if exp["enabled"] != false {
		t.Fatalf("expected enabled=false after PATCH, got %+v", exp)
	}
}

func TestWave73StaleScheduledXAutoReap(t *testing.T) {
	srv, db := setupWave73TestServer(t)
	staleStart := time.Now().UTC().Add(-10 * time.Minute).Format(time.RFC3339)
	_, err := db.ExecArgs(
		`INSERT INTO runs(run_id,source,trigger,relevant_date,status,started_at,counts) VALUES ('run_stale_x_73','x','scheduled','2026-12-18','running',?,?)`,
		staleStart, `{"saved":0,"failed":0}`,
	)
	if err != nil {
		t.Fatalf("insert stale run: %v", err)
	}

	activeRun, activeRuns := srv.GetActiveRun()
	if activeRun != nil || len(activeRuns) != 0 {
		t.Fatalf("expected stale >5m x/scheduled run to be reaped, got activeRun=%v activeRuns=%v", activeRun, activeRuns)
	}

	var st, reason string
	_ = db.Query(`SELECT status, COALESCE(stop_reason,'') FROM runs WHERE run_id='run_stale_x_73'`, func(row *sqlite.Stmt) error {
		st = row.ColumnText(0)
		reason = row.ColumnText(1)
		return nil
	})
	if st != "failed" || reason != "stale_scheduled_x_timeout" {
		t.Fatalf("expected status=failed stop_reason=stale_scheduled_x_timeout, got status=%q reason=%q", st, reason)
	}
}
