//go:build !ti_mcp

package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"net/url"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func newTestDB(t *testing.T) (*sqlite.DB, string) {
	t.Helper()
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "test.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	stmts := []string{
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, collected_at TEXT, likes INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, reposts INTEGER DEFAULT 0, thread_id TEXT, is_thread_root INTEGER DEFAULT 0, reply_to_tweet_id TEXT, quote_tweet_id TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_class TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, linked_tweet_id TEXT, author_id TEXT, title TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, text TEXT, preview_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT, chunk_spans TEXT, model_name TEXT, ai_summary TEXT, ai_done_at TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE threads (thread_id TEXT PRIMARY KEY, root_tweet_id TEXT, tweet_ids TEXT, members TEXT, coverage_state TEXT, updated_at TEXT, updated_ts INTEGER, ai_summary TEXT, ai_done_at TEXT)`,
		`CREATE TABLE authors (author_id TEXT PRIMARY KEY, platform TEXT, handle TEXT, name TEXT, aliases TEXT, first_seen_at TEXT, last_seen_at TEXT)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, handle TEXT, name TEXT, rss_url TEXT, enabled INTEGER DEFAULT 1, preferred_languages TEXT, include_shorts INTEGER DEFAULT 1, include_live INTEGER DEFAULT 1, include_archived_live INTEGER DEFAULT 1, status TEXT, last_attempt_at TEXT, last_full_success_at TEXT, last_checked_at TEXT, last_error TEXT, retry_attempts INTEGER DEFAULT 0, retry_after TEXT)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, description TEXT, duration_ms INTEGER, published_at TEXT, published_ts INTEGER, discovered_at TEXT, transcript_status TEXT, transcript_error TEXT, last_attempt_at TEXT, last_complete_at TEXT, content_kind TEXT, retry_attempts INTEGER DEFAULT 0, retry_after TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, content_sha256 TEXT, title TEXT, text TEXT, cues_z BLOB, chunk_spans TEXT, fetched_at TEXT, fetched_ts INTEGER, content_state TEXT, model_name TEXT, topic_boxes TEXT, box_sig TEXT, box_valid INTEGER DEFAULT 0, ai_done_at TEXT, PRIMARY KEY (video_id, language, is_generated))`,
		`CREATE TABLE runs (run_id TEXT PRIMARY KEY, source TEXT, trigger TEXT, relevant_date TEXT, status TEXT, started_at TEXT, finished_at TEXT, coverage TEXT, errors TEXT, counts TEXT, stop_reason TEXT, retry_after TEXT)`,
		`CREATE TABLE errors (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, source TEXT, facet TEXT, code TEXT, message TEXT, item_id TEXT, item_url TEXT, resolved INTEGER DEFAULT 0, action TEXT, retryable INTEGER DEFAULT 0, first_seen_at TEXT, last_seen_at TEXT, occurrences INTEGER DEFAULT 1, stale INTEGER DEFAULT 0)`,
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE settings (key TEXT PRIMARY KEY, value_json TEXT)`,
		`CREATE TABLE query_embed_cache (query_hash TEXT PRIMARY KEY, query_text TEXT, vec BLOB NOT NULL, created_at INTEGER NOT NULL)`,
		`CREATE TABLE chunk_meta (gid INTEGER PRIMARY KEY, source TEXT NOT NULL, parent TEXT, box TEXT, idx INTEGER NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, author_id TEXT, author TEXT, title TEXT, url TEXT, date_ts INTEGER, state TEXT, thread_id TEXT, start_ms INTEGER, end_ms INTEGER, ai INTEGER NOT NULL DEFAULT 0, usable INTEGER NOT NULL DEFAULT 0, text TEXT)`,
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	}
	for _, s := range stmts {
		if err := db.Exec(s); err != nil {
			t.Fatalf("schema stmt failed: %v", err)
		}
	}
	return db, dir
}

func doReq(t *testing.T, srv *Server, method, rawPath, body string) (int, map[string]any) {
	t.Helper()
	path := rawPath
	rawQ := ""
	if idx := strings.IndexByte(rawPath, '?'); idx >= 0 {
		path = rawPath[:idx]
		rawQ = rawPath[idx+1:]
	}
	vals, _ := url.ParseQuery(rawQ)
	w := newBufferedResponse(nil)
	srv.ServeRequest(w, &Request{
		Method:   method,
		Path:     path,
		RawQuery: rawQ,
		Query:    vals,
		Header:   map[string]string{"Content-Type": "application/json"},
		Body:     []byte(body),
	})
	var doc map[string]any
	if len(w.Body.Bytes()) > 0 {
		if err := json.Unmarshal(w.Body.Bytes(), &doc); err != nil {
			t.Fatalf("invalid json response (%s %s -> %d): %v | body=%s", method, rawPath, w.Status, err, w.Body.String())
		}
	}
	return w.Status, doc
}

func TestHealthAndSearchValidation(t *testing.T) {
	srv := New(&search.Engine{DataDir: t.TempDir()}, 30*time.Second)

	code, hdoc := doReq(t, srv, "GET", "/v1/health", "")
	if code != 200 || hdoc["ok"] != true {
		t.Fatalf("health = %d doc=%v", code, hdoc)
	}

	code, _ = doReq(t, srv, "POST", "/v1/search", `{"query":"cold email","days":99999}`)
	if code != 400 {
		t.Fatalf("expected 400 on invalid days, got %d", code)
	}
}

func TestSetupCheckAndRunLifecycle(t *testing.T) {
	db, dir := newTestDB(t)
	srv := New(&search.Engine{
		DB:           db,
		DataDir:      dir,
		SettingsPath: filepath.Join(dir, "settings.json"),
	}, 30*time.Second)

	// 1. /v1/setup/check
	code, setupDoc := doReq(t, srv, "GET", "/v1/setup/check", "")
	if code != 200 || setupDoc["ok"] != true {
		t.Fatalf("setup/check failed: %d %v", code, setupDoc)
	}

	// 2. Start run
	code, runDoc := doReq(t, srv, "POST", "/v1/runs", `{"scope":"x","trigger":"manual"}`)
	if code != 200 || runDoc["ok"] != true {
		t.Fatalf("start run failed: %d %v", code, runDoc)
	}
	data := runDoc["data"].(map[string]any)
	runID := data["run_id"].(string)

	// 3. Upsert X batch + replay idempotency
	batchBody := `{"run_id":"` + runID + `","batch_id":"b1","records":[{"tweet_id":"tw_1","url":"https://x.com/a/status/1","author_id":"auth_1","author_handle":"@alice","author_name":"Alice","clean_text":"Cold email reply rate test","posted_at":"2026-12-10T10:00:00Z"}]}`
	code, b1 := doReq(t, srv, "POST", "/v1/x/batches", batchBody)
	if code != 200 || b1["data"].(map[string]any)["saved"] != float64(1) {
		t.Fatalf("batch 1 failed: %d %v", code, b1)
	}
	code, b2 := doReq(t, srv, "POST", "/v1/x/batches", batchBody)
	if code != 200 || b2["data"].(map[string]any)["replayed"] != true {
		t.Fatalf("batch replay expected replayed=true, got %d %v", code, b2)
	}

	// Verify /v1/tweets/{id} reads the committed tweet back
	code, twDoc := doReq(t, srv, "GET", "/v1/tweets/tw_1", "")
	if code != 200 || twDoc["data"].(map[string]any)["tweet_id"] != "tw_1" {
		t.Fatalf("get tweet failed: %d %v", code, twDoc)
	}

	// 4. Pause -> Resume -> Finish
	code, pauseDoc := doReq(t, srv, "POST", "/v1/runs/"+runID+"/pause", `{}`)
	if code != 200 || pauseDoc["data"].(map[string]any)["status"] != "paused" {
		t.Fatalf("pause failed: %d %v", code, pauseDoc)
	}
	code, resDoc := doReq(t, srv, "POST", "/v1/runs/"+runID+"/resume", `{}`)
	if code != 200 || resDoc["data"].(map[string]any)["status"] != "running" {
		t.Fatalf("resume failed: %d %v", code, resDoc)
	}
	code, finDoc := doReq(t, srv, "POST", "/v1/runs/"+runID+"/finish", `{"status":"completed","counts":{"saved":1,"failed":0}}`)
	if code != 200 || finDoc["data"].(map[string]any)["status"] != "success" {
		t.Fatalf("finish failed: %d %v", code, finDoc)
	}

	// 5. Cancel + Staged content-chunks assembly + SHA-256 check
	code, runDoc2 := doReq(t, srv, "POST", "/v1/runs", `{"scope":"x","trigger":"manual"}`)
	if code != 200 {
		t.Fatalf("start run 2 failed: %d", code)
	}
	runID2 := runDoc2["data"].(map[string]any)["run_id"].(string)
	code, canDoc := doReq(t, srv, "POST", "/v1/runs/"+runID2+"/cancel", `{"stop_reason":"user_cancelled"}`)
	if code != 200 || canDoc["data"].(map[string]any)["stop_reason"] != "user_cancelled" {
		t.Fatalf("cancel failed: %d %v", code, canDoc)
	}

	stagedPayload := []byte(`{"records":[{"tweet_id":"tw_2","author_handle":"@bob","clean_text":"Staged chunk delivery works"}]}`)
	part1 := base64.StdEncoding.EncodeToString(stagedPayload[:32])
	part2 := base64.StdEncoding.EncodeToString(stagedPayload[32:])
	finalHex := embed.SHA256Hex(stagedPayload)
	c1Req := `{"run_id":"` + runID2 + `","item_key":"u1","ordinal":0,"bytes_b64":"` + part1 + `","final":false,"kind":"batch","manual_retry":true}`
	c2Req := `{"run_id":"` + runID2 + `","item_key":"u1","ordinal":1,"bytes_b64":"` + part2 + `","final":true,"final_sha256":"` + finalHex + `","kind":"batch","manual_retry":true}`
	if code, c1 := doReq(t, srv, "POST", "/v1/x/content-chunks", c1Req); code != 200 || c1["data"].(map[string]any)["staged"] != true {
		t.Fatalf("chunk 1 failed: %d %v", code, c1)
	}
	if code, c2 := doReq(t, srv, "POST", "/v1/x/content-chunks", c2Req); code != 200 || c2["data"].(map[string]any)["saved"] != float64(1) {
		t.Fatalf("chunk 2 commit failed: %d %v", code, c2)
	}

	// 6. Seed + verify /v1/threads/{id}, /v1/articles/{id}, /v1/videos/{id}, /v1/channels/{id}/videos, /v1/transcripts/{id}, /v1/authors/{id}, /v1/rejected-posts
	_ = db.Exec(`INSERT INTO youtube_channels(channel_id,name,enabled,status) VALUES ('ch_1','Test Channel',1,'idle')`)
	_ = db.Exec(`INSERT INTO videos(video_id,channel_id,url,title,transcript_status) VALUES ('vid_1','ch_1','https://youtu.be/vid_1','Test Video','complete')`)
	_ = db.Exec(`INSERT INTO transcripts(video_id,language,is_generated,title,text,content_state) VALUES ('vid_1','en',0,'Test Video','Hello transcript','complete')`)
	_ = db.Exec(`INSERT INTO articles(article_id,url,title,text,content_state) VALUES ('art_1','https://x.com/i/article/1','My Article','Full article body','complete')`)
	_ = db.Exec(`INSERT INTO threads(thread_id,root_tweet_id,tweet_ids,members,coverage_state) VALUES ('thr_1','tw_1','["tw_1"]','[{"tweet_id":"tw_1","text":"hi"}]','complete')`)

	for _, ep := range []string{
		"/v1/threads/thr_1",
		"/v1/articles/art_1",
		"/v1/videos/vid_1",
		"/v1/channels/ch_1/videos",
		"/v1/transcripts/vid_1",
		"/v1/authors/auth_1",
		"/v1/rejected-posts?verdict=all",
	} {
		code, resp := doReq(t, srv, "GET", ep, "")
		if code != 200 || resp["ok"] != true {
			t.Fatalf("GET %s failed: %d %v", ep, code, resp)
		}
	}
}

func TestIsProbeRequest(t *testing.T) {
	probes := [][2]string{
		{"GET", "/v1/status"},
		{"GET", "/health"},
		{"GET", "/v1/health"},
		{"GET", "/v1/llm/status"},
		{"OPTIONS", "/v1/search"},
		{"GET", "/v1/runs"},
		{"POST", "/v1/runs"},
		{"GET", "/v1/runs/run_20261213_092116_20b253"},
		{"POST", "/v1/runs/run_20261213_092116_20b253/capture-errors"},
		{"GET", "/v1/settings"},
		{"GET", "/v1/diagnostics"},
		{"GET", "/v1/x/checkpoints"},
		{"GET", "/v1/x/captured-ids"},
	}
	for _, c := range probes {
		if !isProbeRequest(c[0], c[1]) {
			t.Fatalf("expected probe %s %s", c[0], c[1])
		}
	}
	real := [][2]string{
		{"GET", "/v1/channels"},
		{"PUT", "/v1/settings"},
		{"POST", "/v1/search"},
		{"POST", "/v1/runs/run_abc/other"},
		{"GET", "/v1/videos/abc"},
	}
	for _, c := range real {
		if isProbeRequest(c[0], c[1]) {
			t.Fatalf("expected non-probe %s %s", c[0], c[1])
		}
	}
}
