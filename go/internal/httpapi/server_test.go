//go:build !ti_mcp

package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"net/url"
	"os"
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

// Wave 23: POST /v1/x/watchlist is an authoritative sync - present handles
// are tracked with last_seen_at, absent handles are dropped, and an empty
// payload is rejected instead of wiping the watchlist.
func TestWatchlistAuthoritativeSync(t *testing.T) {
	db, dir := newTestDB(t)
	dataDir := filepath.Join(dir, "data")
	if err := os.MkdirAll(dataDir, 0o755); err != nil {
		t.Fatal(err)
	}
	srv := New(&search.Engine{DB: db, DataDir: dataDir}, 30*time.Second)

	code, doc := doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["@Bob","alice","ALICE"]}`)
	if code != 200 {
		t.Fatalf("post watchlist = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["total"] != float64(2) {
		t.Fatalf("expected total 2 after dedupe+lowercase, got %v doc=%v", data["total"], doc)
	}

	// Authoritative drop: bob turned notifications OFF -> disappears.
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["alice"],"mode":"authoritative"}`)
	if code != 200 {
		t.Fatalf("second post = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["total"] != float64(1) || data["dropped"] != float64(1) {
		t.Fatalf("expected total 1 dropped 1, got data=%v doc=%v", data, doc)
	}

	// Empty payload must never wipe.
	code, _ = doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":[]}`)
	if code != 400 {
		t.Fatalf("empty payload post = %d, want 400", code)
	}
	code, doc = doReq(t, srv, "GET", "/v1/x/watchlist", "")
	if code != 200 {
		t.Fatalf("get watchlist = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	handles, _ := data["handles"].([]any)
	if len(handles) != 1 || handles[0] != "alice" {
		t.Fatalf("watchlist after empty-post guard = %v, want [alice]", handles)
	}
	// last_seen_at column was migrated onto the legacy single-column table.
	var seen string
	_ = db.Query("SELECT coalesce(last_seen_at,'') FROM watchlist WHERE handle='alice'", func(st *sqlite.Stmt) error {
		seen = st.ColumnText(0)
		return nil
	})
	if seen == "" {
		t.Fatalf("last_seen_at not tracked for alice")
	}
}

// Wave 32: shrinkage guard — a truncated capture (30 -> 22) must NOT silently
// drop watched handles without force:true; merge-only + shrink_guarded info.
func TestWatchlistShrinkageGuard(t *testing.T) {
	srv, _, _ := newTestServer(t)
	mkHandles := func(n int) []string {
		out := make([]string, 0, n)
		for i := 0; i < n; i++ {
			out = append(out, "h"+string(rune('a'+i/26))+string(rune('a'+i%26)))
		}
		return out
	}
	mkBody := func(handles []string, force bool) string {
		b, _ := json.Marshal(map[string]any{"handles": handles, "force": force, "mode": "authoritative"})
		return string(b)
	}
	all30 := mkHandles(30)
	code, doc := doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30, false))
	if code != 200 || doc["data"].(map[string]any)["total"] != float64(30) {
		t.Fatalf("seed 30 = %d doc=%v", code, doc)
	}
	// Truncated capture: 22 of 30 (drops 8 = both >4 and >20%).
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:22], false))
	if code != 200 {
		t.Fatalf("truncated sync = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["total"] != float64(30) || data["shrink_guarded"] != true || data["dropped_prevented"] != float64(8) || data["dropped"] != float64(0) {
		t.Fatalf("guarded sync = %v, want total=30 shrink_guarded=true dropped_prevented=8 dropped=0", data)
	}
	// force:true applies the authoritative shrink.
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:22], true))
	data = doc["data"].(map[string]any)
	if data["total"] != float64(22) || data["shrink_guarded"] != false {
		t.Fatalf("forced sync = %v, want total=22 shrink_guarded=false", data)
	}
	// Small drop (1 of 22) stays authoritative without force.
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:21], false))
	data = doc["data"].(map[string]any)
	if data["total"] != float64(21) || data["shrink_guarded"] != false {
		t.Fatalf("small-drop sync = %v, want total=21 shrink_guarded=false", data)
	}
}

// Wave 61: mode:"merge" (and implicit non-authoritative smaller payloads) keep
// all existing handles cleanly with shrink_guarded:false and mode:"merge".
func TestWatchlistMergeMode(t *testing.T) {
	srv, _, _ := newTestServer(t)
	all30 := make([]string, 0, 30)
	for i := 0; i < 30; i++ {
		all30 = append(all30, "m"+string(rune('a'+i/26))+string(rune('a'+i%26)))
	}
	seedBody, _ := json.Marshal(map[string]any{"handles": all30, "mode": "authoritative"})
	code, doc := doReq(t, srv, "POST", "/v1/x/watchlist", string(seedBody))
	if code != 200 || doc["data"].(map[string]any)["total"] != float64(30) {
		t.Fatalf("seed 30 = %d doc=%v", code, doc)
	}

	// Explicit mode:"merge" with 23/30 handles keeps all 30 cleanly.
	mergeBody, _ := json.Marshal(map[string]any{"handles": all30[:23], "mode": "merge"})
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", string(mergeBody))
	if code != 200 {
		t.Fatalf("merge sync = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["total"] != float64(30) || data["dropped"] != float64(0) || data["shrink_guarded"] != false || data["dropped_prevented"] != float64(0) || data["mode"] != "merge" {
		t.Fatalf("merge sync = %v, want total=30 dropped=0 shrink_guarded=false dropped_prevented=0 mode=merge", data)
	}

	// Omitted mode without force on 23/30 handles also merges cleanly.
	implicitBody, _ := json.Marshal(map[string]any{"handles": all30[:23]})
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", string(implicitBody))
	if code != 200 {
		t.Fatalf("implicit merge sync = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["total"] != float64(30) || data["shrink_guarded"] != false || data["mode"] != "merge" {
		t.Fatalf("implicit merge sync = %v, want total=30 shrink_guarded=false mode=merge", data)
	}
}

func newTestServer(t *testing.T) (*Server, *sqlite.DB, string) {
	t.Helper()
	db, dir := newTestDB(t)
	srv := New(&search.Engine{DB: db, DataDir: dir, SettingsPath: filepath.Join(dir, "settings.json")}, 30*time.Second)
	return srv, db, dir
}

// Wave 24: POST /v1/channels creates (201) / upserts (200); PATCH updates
// enabled/title/handle (200, real object); unknown PATCH is 404.
func TestChannelsCreatePatch(t *testing.T) {
	srv, _, _ := newTestServer(t)

	code, doc := doReq(t, srv, "POST", "/v1/channels", `{"channel_id":"UCtest123","name":"Test Chan","handle":"@testchan"}`)
	if code != 201 || doc["ok"] != true {
		t.Fatalf("create channel = %d doc=%v, want 201", code, doc)
	}
	created := doc["data"].(map[string]any)
	if created["channel_id"] != "UCtest123" || created["title"] != "Test Chan" || created["enabled"] != true {
		t.Fatalf("created = %v", created)
	}
	if rss, _ := created["rss_url"].(string); rss == "" {
		t.Fatalf("created rss_url empty: %v", created)
	}

	// Upsert same id -> 200, fields updated, no duplicate row.
	code, doc = doReq(t, srv, "POST", "/v1/channels", `{"channel_id":"UCtest123","name":"Renamed Chan"}`)
	if code != 200 {
		t.Fatalf("upsert channel = %d doc=%v, want 200", code, doc)
	}
	if got := doc["data"].(map[string]any)["title"]; got != "Renamed Chan" {
		t.Fatalf("upserted title = %v, want Renamed Chan", got)
	}

	// PATCH enabled/title/handle.
	code, doc = doReq(t, srv, "PATCH", "/v1/channels/UCtest123", `{"enabled":false,"title":"Patched Chan","handle":"@patched"}`)
	if code != 200 || doc["ok"] != true {
		t.Fatalf("patch channel = %d doc=%v, want 200", code, doc)
	}
	patched := doc["data"].(map[string]any)
	if patched["enabled"] != false || patched["title"] != "Patched Chan" || patched["handle"] != "@patched" {
		t.Fatalf("patched = %v", patched)
	}

	code, doc = doReq(t, srv, "PATCH", "/v1/channels/UCmissing", `{"enabled":true}`)
	if code != 404 {
		t.Fatalf("patch missing = %d doc=%v, want 404", code, doc)
	}

	code, doc = doReq(t, srv, "POST", "/v1/channels", `{"name":"no id"}`)
	if code != 400 {
		t.Fatalf("create without channel_id = %d doc=%v, want 400", code, doc)
	}

	// DELETE removes it.
	code, _ = doReq(t, srv, "DELETE", "/v1/channels/UCtest123", "")
	if code != 200 {
		t.Fatalf("delete channel = %d, want 200", code)
	}
	code, _ = doReq(t, srv, "GET", "/v1/channels/UCtest123", "")
	if code != 404 {
		t.Fatalf("get deleted channel = %d, want 404", code)
	}
}

// Wave 24: GET /v1/videos/{id}/topic-boxes returns real tracks+boxes for
// box_valid=1 transcripts (mirrors MCP list_boxes), empty boxes otherwise.
func TestVideoTopicBoxesEndpoint(t *testing.T) {
	srv, db, _ := newTestServer(t)
	_ = db.Exec(`INSERT INTO youtube_channels(channel_id,name,enabled,status) VALUES ('ch_1','Chan',1,'idle')`)
	_ = db.Exec(`INSERT INTO videos(video_id,channel_id,url,title,transcript_status) VALUES ('vid_1','ch_1','https://youtu.be/vid_1','Vid','complete')`)
	spans := `[{"start_ms":0,"end_ms":60000,"text":"hello world cold email"},{"start_ms":60000,"end_ms":120000,"text":"deliverability warmup inbox"},{"start_ms":120000,"end_ms":180000,"text":"pricing offer"}]`
	boxes := `{"boxes":[{"id":"b1","description":"Cold email basics","chunks":[0,1],"unclassified":false},{"id":"b2","description":"Pricing","chunks":[2],"unclassified":true}],"chunk_count":3}`
	if _, err := db.ExecArgs("INSERT INTO transcripts(video_id,language,is_generated,title,text,chunk_spans,content_state,topic_boxes,box_valid) VALUES ('vid_1','en',0,'Vid','full text',?,'complete',?,1)", spans, boxes); err != nil {
		t.Fatal(err)
	}

	code, doc := doReq(t, srv, "GET", "/v1/videos/vid_1/topic-boxes", "")
	if code != 200 || doc["ok"] != true {
		t.Fatalf("topic-boxes = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	tracks, _ := data["tracks"].([]any)
	if len(tracks) != 1 {
		t.Fatalf("tracks = %v, want 1 track", tracks)
	}
	track := tracks[0].(map[string]any)
	if track["status"] != "done" || track["chunk_count"] != float64(3) {
		t.Fatalf("track = %v", track)
	}
	tb, _ := track["boxes"].([]any)
	if len(tb) != 2 {
		t.Fatalf("boxes = %v, want 2", tb)
	}
	b1 := tb[0].(map[string]any)
	if b1["description"] != "Cold email basics" {
		t.Fatalf("b1 = %v", b1)
	}
	ranges, _ := b1["ranges_ms"].([]any)
	if len(ranges) != 1 {
		t.Fatalf("b1 ranges = %v, want one merged [0,120000]", ranges)
	}
	r0 := ranges[0].([]any)
	if r0[0] != float64(0) || r0[1] != float64(120000) {
		t.Fatalf("b1 range = %v, want [0 120000]", r0)
	}

	code, _ = doReq(t, srv, "GET", "/v1/videos/nope/topic-boxes", "")
	if code != 404 {
		t.Fatalf("missing video topic-boxes = %d, want 404", code)
	}
}

// Wave 24: empty-query Library browse returns article/video kinds with TRUE
// totals (pagination), not len(page).
func TestEmptyBrowseKindsAndTotals(t *testing.T) {
	srv, db, _ := newTestServer(t)
	now := time.Now().Unix()
	for _, id := range []string{"a1", "a2", "a3"} {
		_, _ = db.ExecArgs("INSERT INTO articles(article_id,url,title,text,published_at,published_ts,content_state) VALUES (?,?,'T','body text here','2026-12-10T00:00:00Z',?,'complete')", id, "https://x.com/i/article/"+id, now)
	}
	_ = db.Exec(`INSERT INTO youtube_channels(channel_id,name,enabled,status) VALUES ('ch_1','Chan',1,'idle')`)
	_, _ = db.ExecArgs("INSERT INTO videos(video_id,channel_id,url,title,published_at,published_ts,transcript_status) VALUES ('v1','ch_1','https://youtu.be/v1','Video One','2026-12-10T00:00:00Z',?,'complete')", now)
	_, _ = db.ExecArgs("INSERT INTO transcripts(video_id,language,is_generated,title,text,content_state) VALUES ('v1','en',0,'Video One','transcript body','complete')")
	for _, id := range []string{"t1", "t2"} {
		_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,url,author_handle,clean_text,posted_at,posted_ts,content_state) VALUES (?,'','@alice','hello cold email world','2026-12-10T00:00:00Z',?,'complete')", id, now)
	}

	// Article chip, page 1 of 2 (limit=2): total must be 3, not 2.
	code, doc := doReq(t, srv, "POST", "/v1/search", `{"query":"","kind":"article","limit":2,"offset":0}`)
	if code != 200 {
		t.Fatalf("article browse = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["total"] != float64(3) {
		t.Fatalf("article total = %v, want 3 (true total)", data["total"])
	}
	items, _ := data["items"].([]any)
	if len(items) != 2 || items[0].(map[string]any)["kind"] != "article" {
		t.Fatalf("article items = %v", items)
	}
	code, doc = doReq(t, srv, "POST", "/v1/search", `{"query":"","kind":"article","limit":2,"offset":2}`)
	data = doc["data"].(map[string]any)
	if items, _ := data["items"].([]any); len(items) != 1 {
		t.Fatalf("article page2 items = %v, want 1", items)
	}

	// Video chip (UI sends kind=video).
	code, doc = doReq(t, srv, "POST", "/v1/search", `{"query":"","kind":"video","limit":50,"offset":0}`)
	data = doc["data"].(map[string]any)
	if code != 200 || data["total"] != float64(1) {
		t.Fatalf("video browse = %d total=%v doc=%v, want total 1", code, data["total"], doc)
	}
	items, _ = data["items"].([]any)
	if len(items) != 1 || items[0].(map[string]any)["kind"] != "youtube" || items[0].(map[string]any)["title"] != "Video One" {
		t.Fatalf("video items = %v", items)
	}

	// All kinds: true combined total.
	code, doc = doReq(t, srv, "GET", "/v1/search?query=&kind=all&limit=2&offset=0", "")
	data = doc["data"].(map[string]any)
	if code != 200 || data["total"] != float64(6) {
		t.Fatalf("all browse = %d total=%v, want 6", code, data["total"])
	}
}

// Wave 24: a >24h paused run is retired (cancelled) instead of coalescing
// every new run into it.
func TestStaleRunGuard(t *testing.T) {
	srv, db, _ := newTestServer(t)
	_, _ = db.ExecArgs("INSERT INTO runs(run_id,source,trigger,relevant_date,status,started_at,counts,errors) VALUES ('run_old','x','manual','2026-09-21','paused','2026-09-21T00:28:54.982447-04:00','{}','[]')")
	code, doc := doReq(t, srv, "POST", "/v1/runs", `{"scope":"x","trigger":"manual"}`)
	if code != 200 {
		t.Fatalf("start run with stale predecessor = %d doc=%v", code, doc)
	}
	newID := doc["data"].(map[string]any)["run_id"].(string)
	if newID == "run_old" {
		t.Fatalf("new run coalesced into stale run_old")
	}
	var status string
	_ = db.Query("SELECT status FROM runs WHERE run_id='run_old'", func(st *sqlite.Stmt) error { status = st.ColumnText(0); return nil })
	if status != "cancelled" {
		t.Fatalf("stale run status = %q, want cancelled", status)
	}
}

// Wave 24: /v1/llm/status reports real done counts; /v1/llm/requeue resets
// partial/rejected rows with a real count; /v1/status need_attention is the
// true actionable (unresolved, non-stale) count; /v1/brief counts+sections
// are populated.
func TestLlmStatusRequeueStatusBrief(t *testing.T) {
	srv, db, _ := newTestServer(t)
	now := time.Now().Unix()
	nowISO := time.Unix(now, 0).UTC().Format(time.RFC3339)
	long := strings.Repeat("cold email deliverability tactic ", 12)
	// keep+done long tweet (brief posts), partial tweet (class null, summary set), rejected tweet, done short tweet.
	_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,content_state,ai_class,ai_summary,ai_done_at) VALUES ('tw_keep','@a',?,'',?,'complete','keep','summary',?)", long, now, nowISO)
	_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,content_state,ai_summary,ai_done_at) VALUES ('tw_partial','@a','short body',?,?,'complete','partial summary',?)", nowISO, now, nowISO)
	_, _ = db.ExecArgs("INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,content_state,ai_class,ai_summary,ai_done_at) VALUES ('tw_rej','@a','buy my course now',?,?,'complete','ad','why rejected',?)", nowISO, now, nowISO)
	// errors: 1 actionable (unresolved, not stale), 1 resolved stale (must not subtract).
	_, _ = db.ExecArgs("INSERT INTO errors(run_id,source,code,message,resolved,first_seen_at,last_seen_at,occurrences,stale) VALUES ('r1','youtube','X','boom',0,?,?,1,0)", nowISO, nowISO)
	_, _ = db.ExecArgs("INSERT INTO errors(run_id,source,code,message,resolved,first_seen_at,last_seen_at,occurrences,stale) VALUES ('r2','youtube','Y','old',1,?,?,1,1)", nowISO, nowISO)

	code, doc := doReq(t, srv, "GET", "/v1/llm/status", "")
	if code != 200 {
		t.Fatalf("llm status = %d doc=%v", code, doc)
	}
	queue := doc["data"].(map[string]any)["queue"].(map[string]any)
	longPosts := queue["long_posts"].(map[string]any)
	if longPosts["done"] != float64(1) {
		t.Fatalf("long_posts done = %v, want 1 (queue=%v)", longPosts["done"], queue)
	}
	shortPosts := queue["short_posts"].(map[string]any)
	// done=2: the rejected tweet (ai_done_at set) and the partial tweet
	// (ai_done_at set but ai_class NULL -> also needs_attention).
	if shortPosts["done"] != float64(2) || shortPosts["needs_attention"] != float64(1) {
		t.Fatalf("short_posts = %v, want done=2 needs_attention=1 (partial)", shortPosts)
	}

	// Requeue no-key tweets: clears the one partial row.
	code, doc = doReq(t, srv, "POST", "/v1/llm/requeue", `{"table":"tweets"}`)
	if code != 200 || doc["data"].(map[string]any)["requeued"] != float64(1) {
		t.Fatalf("requeue tweets = %d doc=%v, want requeued=1", code, doc)
	}
	// Requeue by key: rejected verdict reset to pending.
	code, doc = doReq(t, srv, "POST", "/v1/llm/requeue", `{"table":"tweets","key":"tw_rej"}`)
	if code != 200 || doc["data"].(map[string]any)["requeued"] != float64(1) {
		t.Fatalf("requeue key = %d doc=%v, want requeued=1", code, doc)
	}
	// Bad table -> 400.
	code, _ = doReq(t, srv, "POST", "/v1/llm/requeue", `{"table":"nope"}`)
	if code != 400 {
		t.Fatalf("requeue bad table = %d, want 400", code)
	}

	// /v1/status need_attention = 1 (not 0, not negative-clamped).
	code, doc = doReq(t, srv, "GET", "/v1/status", "")
	counters := doc["data"].(map[string]any)["counters"].(map[string]any)
	if counters["need_attention"] != float64(1) {
		t.Fatalf("status need_attention = %v, want 1 (doc=%v)", counters["need_attention"], doc)
	}

	// Diagnostics carries the same real counts.
	code, doc = doReq(t, srv, "GET", "/v1/diagnostics", "")
	ec := doc["data"].(map[string]any)["error_counts"].(map[string]any)
	if ec["actionable_unresolved"] != float64(1) {
		t.Fatalf("diagnostics actionable = %v, want 1", ec)
	}
	if _, ok := doc["data"].(map[string]any)["llm"]; !ok {
		t.Fatalf("diagnostics missing llm queue: %v", doc)
	}

	// Brief: counts + sections populated from the window.
	code, doc = doReq(t, srv, "GET", "/v1/brief?hours=24", "")
	if code != 200 {
		t.Fatalf("brief = %d doc=%v", code, doc)
	}
	bdata := doc["data"].(map[string]any)
	counts := bdata["counts"].(map[string]any)
	if counts["posts"] != float64(1) {
		t.Fatalf("brief counts = %v, want posts=1", counts)
	}
	sections := bdata["sections"].(map[string]any)
	posts, _ := sections["posts"].([]any)
	if len(posts) != 1 {
		t.Fatalf("brief sections.posts = %v, want 1 item", posts)
	}
}

func TestWave69MCPOptionsAndWatchlistConsecutiveBulkPrune(t *testing.T) {
	srv, _, _ := newTestServer(t)

	// 1) Bare OPTIONS /mcp (without Origin or Mcp-Session-Id) must return 204 with MCP-specific Allow and CORS headers.
	wOpt := newBufferedResponse(nil)
	srv.ServeRequest(wOpt, &Request{
		Method: "OPTIONS",
		Path:   "/mcp",
		Header: map[string]string{},
	})
	if wOpt.Status != 204 {
		t.Fatalf("bare OPTIONS /mcp status = %d, want 204", wOpt.Status)
	}
	if wOpt.Header["Allow"] != "POST, DELETE, OPTIONS" {
		t.Fatalf("OPTIONS /mcp Allow = %q, want POST, DELETE, OPTIONS", wOpt.Header["Allow"])
	}
	if wOpt.Header["MCP-Protocol-Version"] != "2025-03-26" {
		t.Fatalf("OPTIONS /mcp MCP-Protocol-Version = %q, want 2025-03-26", wOpt.Header["MCP-Protocol-Version"])
	}
	allowHdrs := wOpt.Header["Access-Control-Allow-Headers"]
	for _, want := range []string{"Authorization", "Content-Type", "Mcp-Session-Id", "MCP-Protocol-Version"} {
		if !strings.Contains(allowHdrs, want) {
			t.Fatalf("OPTIONS /mcp Access-Control-Allow-Headers = %q, missing %q", allowHdrs, want)
		}
	}

	// 2) Wave 70: 30-minute consecutive-scan bulk-prune window + effectiveMode + echoed fields.
	baseNow := time.Date(2026, 12, 17, 10, 0, 0, 0, time.UTC)
	curNow := baseNow
	origNow := httpNow
	httpNow = func() time.Time { return curNow }
	t.Cleanup(func() { httpNow = origNow })

	all30 := make([]string, 30)
	for i := range all30 {
		all30[i] = "expert_" + string(rune('a'+(i/10))) + string(rune('0'+(i%10)))
	}
	mkBody := func(handles []string, confirm bool) string {
		b, _ := json.Marshal(map[string]any{
			"handles":             handles,
			"mode":                "authoritative",
			"source":              "x_friends_notifications_sync",
			"complete_pagination": true,
			"total_following":     250,
			"confirm_bulk_prune":  confirm,
		})
		return string(b)
	}

	code, _ := doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30, false))
	if code != 200 {
		t.Fatalf("seed 30 = %d", code)
	}

	// First bulk prune scan (30 -> 22): shrink_guarded=true, retry_after_minutes=30.
	code, doc := doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:22], false))
	if code != 200 {
		t.Fatalf("first prune scan = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["shrink_guarded"] != true || data["mode"] != "merge" || data["total"] != float64(30) || data["dropped_prevented"] != float64(8) || data["retry_after_minutes"] != float64(30) {
		t.Fatalf("first bulk prune unexpected: %v", data)
	}
	if data["complete_pagination"] != true || data["total_following"] != float64(250) {
		t.Fatalf("expected echoed complete_pagination=true total_following=250, got %v", data)
	}

	// Second scan only 10 minutes later (< 30m window): MUST remain shrink_guarded with retry_after_minutes=20.
	curNow = baseNow.Add(10 * time.Minute)
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:22], false))
	if code != 200 {
		t.Fatalf("early second prune scan = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["shrink_guarded"] != true || data["mode"] != "merge" || data["total"] != float64(30) || data["retry_after_minutes"] != float64(20) {
		t.Fatalf("early (<30m) second bulk prune must stay guarded with retry_after_minutes=20, got %v", data)
	}

	// Third matching scan at +31 minutes (>= 30m from first scan): confirmed automatically -> mode="authoritative", total=22, dropped=8.
	curNow = baseNow.Add(31 * time.Minute)
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:22], false))
	if code != 200 {
		t.Fatalf("confirmed prune scan = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["shrink_guarded"] != false || data["mode"] != "authoritative" || data["total"] != float64(22) || data["dropped"] != float64(8) {
		t.Fatalf("confirmed (>=30m) consecutive bulk prune unexpected: %v", data)
	}

	// Explicit confirm_bulk_prune=true applies immediately on first scan (22 -> 14).
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", mkBody(all30[:14], true))
	if code != 200 {
		t.Fatalf("explicit confirm prune = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["shrink_guarded"] != false || data["mode"] != "authoritative" || data["total"] != float64(14) || data["dropped"] != float64(8) {
		t.Fatalf("explicit confirm_bulk_prune unexpected: %v", data)
	}
}
