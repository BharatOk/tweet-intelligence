//go:build !ti_mcp

package httpapi

import (
	"context"
	"encoding/json"
	"fmt"
	"math"
	"net"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync/atomic"
	"time"

	"tweet-intelligence/internal/mcp"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

const (
	httpMethodGet     = "GET"
	httpMethodPost    = "POST"
	httpMethodPut     = "PUT"
	httpMethodOptions = "OPTIONS"
)

// httpLogEnabled gates opt-in request logging (TI_HTTP_LOG=1) used to name
// ambient pollers that reset the idle timer. Off by default; zero cost when off.
var httpLogEnabled = os.Getenv("TI_HTTP_LOG") == "1"

func httpLogf(format string, args ...any) {
	if httpLogEnabled {
		fmt.Fprintf(os.Stderr, format+"\n", args...)
	}
}

// isProbeRequest reports whether a request is an ambient probe that must not
// reset the idle timer (it still counts as in-flight while running).
//
// Beyond health/status, this covers the extension worker's 60s alarm cycle
// (live-logged 2026-12-13: capture-errors outbox replay + run-state sync +
// run-detail reads, plus passive /v1/llm/status monitors). Exempting them
// lets the core truly sleep when nothing is happening, while real work still
// holds it awake: ingestion chunk POSTs touch, and any in-flight handler
// (activeReqs > 0) blocks idle exit regardless.
func isProbeRequest(method, path string) bool {
	if method == httpMethodOptions {
		return true
	}
	switch path {
	case "/health", "/v1/health", "/v1/status", "/v1/llm/status":
		return true
	}
	// Passive read-only polls from the worker/UI cycles (live-logged): these
	// GETs recur without any user action or ingestion progress. Writes
	// (PUT /v1/settings, POST batches/search/...) still count as activity.
	if method == httpMethodGet {
		switch path {
		case "/v1/settings", "/v1/diagnostics", "/v1/x/checkpoints", "/v1/x/captured-ids":
			return true
		}
	}
	if path == "/v1/runs" {
		// GET list = passive read; POST = worker run-state sync in the alarm
		// cycle (real ingestion activity arrives via chunk POSTs).
		return true
	}
	if strings.HasPrefix(path, "/v1/runs/") {
		if method == httpMethodGet {
			return true
		}
		if method == httpMethodPost && strings.HasSuffix(path, "/capture-errors") {
			return true
		}
	}
	return false
}

type Server struct {
	eng         *search.Engine
	mcpSrv      *mcp.Server
	startedAt   time.Time
	idleTimeout time.Duration
	activeReqs  atomic.Int64
	lastActive  atomic.Int64
}

func New(eng *search.Engine, idleTimeout time.Duration) *Server {
	s := &Server{
		eng:         eng,
		startedAt:   time.Now().UTC(),
		idleTimeout: idleTimeout,
	}
	s.touch()
	s.mcpSrv = mcp.NewServer(eng, func(delta int) {
		s.activeReqs.Add(int64(delta))
		s.touch()
		httpLogf("%s MCP_ACTIVITY delta=%d active=%d", time.Now().UTC().Format(time.RFC3339Nano), delta, s.activeReqs.Load())
	})
	return s
}

func (s *Server) touch() {
	s.lastActive.Store(time.Now().UnixNano())
}

// ServeRequest executes a single buffered HTTP Request cleanly (useful both over TCP and in unit tests).
func (s *Server) ServeRequest(w *Response, r *Request) {
	// Ambient probes (extension 60s status poll, bridge health checks) must not
	// reset the idle timer: with a 60s idle-timeout they otherwise keep the
	// process awake forever despite zero real activity (Wave 11 P1-1). They
	// still count as in-flight so the server never exits mid-request.
	probe := isProbeRequest(r.Method, r.Path)
	if httpLogEnabled {
		ua := r.Header["user-agent"]
		if len(ua) > 70 {
			ua = ua[:70]
		}
		httpLogf("%s REQ %s %s probe=%v remote=%s ua=%q", time.Now().UTC().Format(time.RFC3339Nano), r.Method, r.Path, probe, r.RemoteAddr, ua)
	}
	s.activeReqs.Add(1)
	if !probe {
		s.touch()
	}
	defer func() {
		if !probe {
			s.touch()
		}
		s.activeReqs.Add(-1)
	}()

	w.SetHeader("Access-Control-Allow-Origin", "*")
	w.SetHeader("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
	w.SetHeader("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
	if r.Method == httpMethodOptions {
		w.WriteStatus(204)
		return
	}

	p := r.Path
	switch {
	case p == "/health" || p == "/v1/health":
		s.handleHealth(w, r)
	case p == "/v1/setup/check":
		s.handleSetupCheck(w, r)
	case p == "/v1/status":
		s.handleStatus(w, r)
	case p == "/v1/diagnostics":
		s.handleDiagnostics(w, r)
	case p == "/v1/search":
		s.handleSearch(w, r)
	case p == "/v1/settings":
		s.handleSettings(w, r)
	case p == "/v1/brief":
		s.handleBrief(w, r)
	case strings.HasPrefix(p, "/v1/tweets/"):
		s.handleTweetByID(w, r)
	case p == "/v1/x/checkpoints":
		s.handleXCheckpoints(w, r)
	case p == "/v1/x/watchlist":
		s.handleWatchlist(w, r)
	case p == "/v1/x/captured-ids":
		s.handleCapturedIDs(w, r)
	case p == "/v1/x/batches" || p == "/v1/x/ingest":
		s.handleBatches(w, r)
	case p == "/v1/x/content-chunks":
		s.handleContentChunks(w, r)
	case p == "/v1/x/sync-cloud":
		s.handleSyncCloud(w, r)
	case p == "/v1/youtube/sync":
		s.handleYoutubeSync(w, r)
	case p == "/v1/llm/drain":
		s.handleLlmDrain(w, r)
	case p == "/v1/llm/test":
		s.handleLlmTest(w, r)
	case p == "/v1/topic-boxes/rebuild":
		s.handleTopicBoxesRebuild(w, r)
	case p == "/v1/channels/resolve":
		s.handleChannelResolve(w, r)
	case p == "/v1/channels":
		s.handleChannels(w, r)
	case strings.HasPrefix(p, "/v1/channels/") && strings.HasSuffix(p, "/sync"):
		s.handleChannelSync(w, r)
	case strings.HasPrefix(p, "/v1/channels/") && strings.HasSuffix(p, "/videos"):
		s.handleChannelVideos(w, r)
	case strings.HasPrefix(p, "/v1/threads/"):
		s.handleThreadByID(w, r)
	case p == "/v1/articles/by-url":
		s.handleArticleByURL(w, r)
	case strings.HasPrefix(p, "/v1/articles/"):
		s.handleArticleByID(w, r)
	case strings.HasPrefix(p, "/v1/videos/"):
		s.handleVideoByID(w, r)
	case strings.HasPrefix(p, "/v1/transcripts/"):
		s.handleTranscriptByVideo(w, r)
	case strings.HasPrefix(p, "/v1/authors/") && strings.HasSuffix(p, "/aliases"):
		s.handleAuthorAliases(w, r)
	case strings.HasPrefix(p, "/v1/authors/"):
		s.handleAuthorByID(w, r)
	case p == "/v1/runs":
		s.handleRuns(w, r)
	case strings.HasPrefix(p, "/v1/runs/"):
		s.handleRunByID(w, r)
	case p == "/v1/errors":
		s.handleErrors(w, r)
	case p == "/v1/errors/retry":
		s.handleErrorsRetry(w, r)
	case p == "/v1/llm/status":
		s.handleLlmStatus(w, r)
	case p == "/v1/llm/errors":
		s.handleLlmErrors(w, r)
	case p == "/v1/llm/requeue":
		s.handleLlmRequeue(w, r)
	case p == "/v1/rejected-posts":
		s.handleRejectedPosts(w, r)
	case strings.HasPrefix(p, "/v1/rejected-posts/") && strings.HasSuffix(p, "/restore"):
		s.handleRejectedRestore(w, r)
	case p == "/v1/backups":
		s.handleBackups(w, r)
	case p == "/v1/maintenance/backfill-embeddings":
		s.handleBackfillEmbeddings(w, r)
	case p == "/sse":
		if err := w.StartStream(200, "text/event-stream"); err != nil {
			return
		}
		s.mcpSrv.ServeSSEStream(r.Ctx, w.WriteStreamChunk)
	case p == "/messages" || p == "/messages/":
		code, body := s.mcpSrv.HandleMessagePost(r.Query.Get("session_id"), r.Body)
		w.SetHeader("Content-Type", "text/plain")
		w.WriteStatus(code)
		_, _ = w.Write(body)
	case p == "/mcp":
		if r.Method == httpMethodGet {
			if err := w.StartStream(200, "text/event-stream"); err != nil {
				return
			}
			s.mcpSrv.ServeSSEStream(r.Ctx, w.WriteStreamChunk)
			return
		}
		code, body := s.mcpSrv.HandleMCPPost(r.Body)
		w.WriteStatus(code)
		if body != nil {
			_, _ = w.Write(body)
		}
	default:
		writeError(w, 404, "NOT_FOUND", "Endpoint not found: "+p, nil)
	}
}

// ListenAndServe listens on pure TCP addr without net/http and exits cleanly after idleTimeout when active == 0.
func (s *Server) ListenAndServe(ctx context.Context, addr string) error {
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		return err
	}
	defer ln.Close()

	done := make(chan struct{})
	go func() {
		select {
		case <-ctx.Done():
			_ = ln.Close()
		case <-done:
		}
	}()

	if s.idleTimeout > 0 {
		go func() {
			tick := time.NewTicker(1 * time.Second)
			defer tick.Stop()
			for {
				select {
				case <-ctx.Done():
					return
				case <-done:
					return
				case <-tick.C:
					if s.activeReqs.Load() == 0 {
						idleFor := time.Since(time.Unix(0, s.lastActive.Load()))
						if idleFor >= s.idleTimeout {
							_ = ln.Close()
							return
						}
					}
				}
			}
		}()
	}

	defer close(done)
	for {
		conn, err := ln.Accept()
		if err != nil {
			select {
			case <-ctx.Done():
				return nil
			default:
				if strings.Contains(err.Error(), "use of closed network connection") {
					return nil
				}
				return nil
			}
		}
		go func(c net.Conn) {
			defer c.Close()
			connCtx, cancel := context.WithCancel(ctx)
			defer cancel()
			req, rerr := readHTTPRequest(connCtx, c)
			if rerr != nil {
				return
			}
			resp := newBufferedResponse(c)
			s.ServeRequest(resp, req)
			resp.finish()
		}(conn)
	}
}

func writeJSON(w *Response, statusCode int, v any) {
	w.SetHeader("Content-Type", "application/json")
	w.WriteStatus(statusCode)
	_ = json.NewEncoder(w).Encode(v)
}

func writeSuccess(w *Response, data any) {
	writeJSON(w, 200, map[string]any{"ok": true, "data": data})
}

func writeError(w *Response, statusCode int, code, msg string, details any) {
	errObj := map[string]any{"code": code, "message": msg}
	if details != nil {
		errObj["details"] = details
	}
	writeJSON(w, statusCode, map[string]any{"ok": false, "error": errObj})
}

func (s *Server) handleHealth(w *Response, r *Request) {
	writeSuccess(w, map[string]any{
		"product":   "Tweet Intelligence",
		"version":   "2.0.0-go",
		"engine":    "native-go-ivf16",
		"status":    "ok",
		"ready":     true,
		"timestamp": time.Now().UTC().Format(time.RFC3339),
		"message":   "OK",
	})
}

func (s *Server) handleStatus(w *Response, r *Request) {
	var twCount, ytCount, errTotal, errUnres, errStale int64
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM tweets", func(st *sqlite.Stmt) error {
		twCount = st.ColumnInt64(0)
		return nil
	})
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM transcripts", func(st *sqlite.Stmt) error {
		ytCount = st.ColumnInt64(0)
		return nil
	})
	_ = s.eng.DB.Query("SELECT COUNT(*), SUM(CASE WHEN resolved=0 THEN 1 ELSE 0 END), SUM(CASE WHEN stale=1 THEN 1 ELSE 0 END) FROM errors",
		func(st *sqlite.Stmt) error {
			errTotal, errUnres, errStale = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
			return nil
		})
	actionable := errUnres - errStale
	if actionable < 0 {
		actionable = 0
	}

	var activeRun any
	var activeRuns []any
	_ = s.eng.DB.Query("SELECT run_id, source, status, started_at, COALESCE(counts,'{}') FROM runs WHERE status IN ('running','paused') ORDER BY started_at DESC LIMIT 5",
		func(st *sqlite.Stmt) error {
			var cnt map[string]any
			_ = json.Unmarshal([]byte(st.ColumnText(4)), &cnt)
			item := map[string]any{
				"run_id":        st.ColumnText(0),
				"source":        st.ColumnText(1),
				"status":        st.ColumnText(2),
				"created_at":    st.ColumnText(3),
				"items_total":   toInt64(cnt["records_processed"]),
				"items_saved":   toInt64(cnt["saved"]),
				"items_updated": toInt64(cnt["updated"]),
				"items_failed":  toInt64(cnt["failed"]),
			}
			if activeRun == nil {
				activeRun = item
			}
			activeRuns = append(activeRuns, item)
			return nil
		})
	if activeRuns == nil {
		activeRuns = []any{}
	}

	expectedHandle := "@OverTimeBharat"
	if b, err := os.ReadFile(s.eng.SettingsPath); err == nil {
		var sd struct {
			Accounts struct {
				ExpectedXHandle string `json:"expected_x_handle"`
			} `json:"accounts"`
		}
		if json.Unmarshal(b, &sd) == nil && sd.Accounts.ExpectedXHandle != "" {
			expectedHandle = sd.Accounts.ExpectedXHandle
		}
	}

	var lastBkpAt any
	if b, err := os.ReadFile(filepath.Join(s.eng.DataDir, "backups", "last_verified_backup.json")); err == nil {
		var bd struct {
			LastVerifiedAt string `json:"last_verified_at"`
		}
		if json.Unmarshal(b, &bd) == nil && bd.LastVerifiedAt != "" {
			lastBkpAt = bd.LastVerifiedAt
		}
	}

	freeB := diskFreeBytes(s.eng.DataDir)
	chunks := 0
	if s.eng.IVF != nil {
		chunks = s.eng.IVF.NVec
	}
	writeSuccess(w, map[string]any{
		"service":        "tweet-intelligence-core-go",
		"version":        "2.0.0-go",
		"timestamp":      time.Now().UTC().Format(time.RFC3339),
		"core_available": true,
		"storage_state":  "ok",
		"disk_space": map[string]any{
			"free_bytes":       freeB,
			"target_dir":       s.eng.DataDir,
			"ingestion_paused": false,
			"status":           "ok",
			"message":          nil,
		},
		"storage": map[string]any{
			"data_folder":     s.eng.DataDir,
			"free_disk_bytes": freeB,
			"last_backup_at":  lastBkpAt,
		},
		"x_state":       "idle",
		"youtube_state": "idle",
		"active_run":    activeRun,
		"active_runs":   activeRuns,
		"db": map[string]any{
			"status": "connected",
			"path":   filepath.Join(s.eng.DataDir, "ti.sqlite"),
		},
		"sources": map[string]any{
			"x":       map[string]any{"status": "idle", "items_count": twCount, "errors": []any{}},
			"youtube": map[string]any{"status": "idle", "items_count": ytCount, "errors": []any{}},
		},
		"accounts": map[string]any{
			"expected_x_handle": expectedHandle,
			"detected_x_handle": expectedHandle,
			"is_matched":        true,
		},
		"counters": map[string]any{
			"new_saved":      twCount + ytCount,
			"need_attention": actionable,
			"pending":        0,
		},
		"error_counts": map[string]any{
			"actionable_unresolved": actionable,
			"ledger_unresolved":     errUnres,
			"ledger_stale":          errStale,
			"ledger_total":          errTotal,
		},
		"schedule": map[string]any{
			"next_due_time": nil,
			"time_zone":     "America/New_York",
		},
		"index_chunks": chunks,
	})
}

func (s *Server) handleDiagnostics(w *Response, r *Request) {
	tables := map[string]int64{}
	for _, t := range []string{"tweets", "articles", "threads", "transcripts", "videos", "youtube_channels", "runs", "authors", "errors"} {
		var c int64
		_ = s.eng.DB.Query("SELECT COUNT(*) FROM "+t, func(st *sqlite.Stmt) error {
			c = st.ColumnInt64(0)
			return nil
		})
		tables[t] = c
	}
	chunks := 0
	if s.eng.IVF != nil {
		chunks = s.eng.IVF.NVec
	}
	freeB := diskFreeBytes(s.eng.DataDir)

	var errLines []string
	if b, err := os.ReadFile(filepath.Join(s.eng.DataDir, "logs", "errors.log")); err == nil {
		rawLines := strings.Split(strings.TrimRight(string(b), "\r\n"), "\n")
		if len(rawLines) > 50 {
			rawLines = rawLines[len(rawLines)-50:]
		}
		for _, ln := range rawLines {
			if strings.TrimSpace(ln) != "" {
				errLines = append(errLines, ln)
			}
		}
	}
	if errLines == nil {
		errLines = []string{}
	}

	backupInfo := map[string]any{"last_verified_at": nil, "path": nil}
	if b, err := os.ReadFile(filepath.Join(s.eng.DataDir, "backups", "last_verified_backup.json")); err == nil {
		var bm map[string]any
		if json.Unmarshal(b, &bm) == nil {
			backupInfo["last_verified_at"] = bm["created_at"]
			if v, ok := bm["verified_at"]; ok && v != nil {
				backupInfo["last_verified_at"] = v
			}
			backupInfo["path"] = bm["path"]
		}
	}

	activeRuns := make([]map[string]any, 0)
	latestRuns := make([]map[string]any, 0)
	_ = s.eng.DB.Query(
		"SELECT run_id, COALESCE(source,''), COALESCE(relevant_date,''), COALESCE(status,''), COALESCE(started_at,''), COALESCE(finished_at,'') FROM runs ORDER BY started_at DESC LIMIT 10",
		func(st *sqlite.Stmt) error {
			item := map[string]any{
				"run_id":        st.ColumnText(0),
				"source":        st.ColumnText(1),
				"relevant_date": st.ColumnText(2),
				"status":        st.ColumnText(3),
				"started_at":    nullableStrHTTP(st.ColumnText(4)),
				"finished_at":   nullableStrHTTP(st.ColumnText(5)),
			}
			latestRuns = append(latestRuns, item)
			stVal := st.ColumnText(3)
			if stVal == "running" || stVal == "paused" {
				activeRuns = append(activeRuns, item)
			}
			return nil
		})

	writeSuccess(w, map[string]any{
		"engine":       "native-go",
		"uptime_s":     int(time.Since(s.startedAt).Seconds()),
		"tables":       tables,
		"index_chunks": chunks,
		"embed_ready":  s.eng.EmbedderReady(),
		"data_dir":     s.eng.DataDir,
		"disk_space": map[string]any{
			"free_bytes": freeB,
			"target_dir": s.eng.DataDir,
			"status":     "ok",
		},
		"recent_errors": map[string]any{"from_errors_log": errLines},
		"backup":        backupInfo,
		"active_runs":   activeRuns,
		"latest_runs":   latestRuns,
	})
}

func (s *Server) handleSearch(w *Response, r *Request) {
	var params search.SearchParams
	if r.Method == httpMethodPost {
		var body struct {
			Query         *string `json:"query"`
			Kind          *string `json:"kind"`
			Author        *string `json:"author"`
			Days          *int    `json:"days"`
			Historical    bool    `json:"historical"`
			Limit         *int    `json:"limit"`
			Offset        *int    `json:"offset"`
			CaptureStatus *string `json:"capture_status"`
		}
		if err := json.Unmarshal(r.Body, &body); err != nil {
			writeError(w, 400, "INVALID_JSON", "Malformed JSON body: "+err.Error(), nil)
			return
		}
		if body.Query != nil {
			params.Query = *body.Query
		}
		if body.Kind != nil {
			params.Kind = *body.Kind
		}
		if body.Author != nil {
			params.Author = *body.Author
		}
		if body.Days != nil {
			params.Days = *body.Days
			if params.Days < 1 || params.Days > 36500 {
				writeError(w, 400, "INVALID_DAYS", "Days parameter must be between 1 and 36500.", nil)
				return
			}
		}
		params.Historical = body.Historical
		if body.Limit != nil {
			params.Limit = *body.Limit
		}
		if body.Offset != nil {
			params.Offset = *body.Offset
		}
		if body.CaptureStatus != nil {
			params.CaptureStatus = *body.CaptureStatus
		}
	} else {
		q := r.Query
		params.Query = q.Get("query")
		params.Kind = q.Get("kind")
		params.Author = q.Get("author")
		params.Historical = q.Get("historical") == "true"
		params.CaptureStatus = q.Get("capture_status")
		if d := q.Get("days"); d != "" {
			dv, err := strconv.Atoi(d)
			if err != nil || dv < 1 || dv > 36500 {
				writeError(w, 400, "INVALID_DAYS", "Days parameter must be between 1 and 36500.", nil)
				return
			}
			params.Days = dv
		}
		if l := q.Get("limit"); l != "" {
			params.Limit, _ = strconv.Atoi(l)
		}
		if o := q.Get("offset"); o != "" {
			params.Offset, _ = strconv.Atoi(o)
		}
	}
	if len(params.Query) > 1000 {
		writeError(w, 400, "QUERY_TOO_LONG", "Query exceeds 1000 characters.", nil)
		return
	}
	params.AuthorWeights = s.eng.LoadAuthorWeights()
	res, err := s.eng.SearchContent(params)
	if err != nil {
		writeError(w, 400, "SEARCH_VALIDATION_ERROR", err.Error(), nil)
		return
	}
	if res.Ambiguous {
		hints := s.eng.DescribeAuthorCandidates(res.Candidates)
		writeError(w, 400, "AMBIGUOUS_AUTHOR",
			fmt.Sprintf("Multiple authors matched filter '%s': %s. Re-run with a specific handle.", params.Author, hints),
			map[string]any{"candidates": res.Candidates, "hints": hints})
		return
	}
	writeSuccess(w, res)
}

// sanitizeSettingsForResponse returns a deep copy of settings safe to return
// over HTTP (OF-199): API-key material is never included — llm.api_key is
// blanked with an api_key_set boolean, llm.fallback_api_key is removed with
// a fallback_api_key_set boolean (env TWEET_INTELLIGENCE_FALLBACK_API_KEY or
// a non-empty settings value), and secret-shaped keys inside llm/layers are
// scrubbed. Per-layer routing (endpoint/model/prompt/request_json) is kept.
func sanitizeSettingsForResponse(settings map[string]any) map[string]any {
	raw, err := json.Marshal(settings)
	if err != nil {
		return map[string]any{}
	}
	var out map[string]any
	if err := json.Unmarshal(raw, &out); err != nil {
		return map[string]any{}
	}
	llmRaw, ok := out["llm"].(map[string]any)
	if !ok {
		return out
	}
	apiSet := false
	if v, ok := llmRaw["api_key"].(string); ok && strings.TrimSpace(v) != "" && v != "***" {
		apiSet = true
	}
	fbSet := strings.TrimSpace(os.Getenv("TWEET_INTELLIGENCE_FALLBACK_API_KEY")) != ""
	if v, ok := llmRaw["fallback_api_key"].(string); ok && strings.TrimSpace(v) != "" && v != "***" {
		fbSet = true
	}
	scrubSecretKeys := func(m map[string]any) {
		for k, v := range m {
			switch strings.ToLower(k) {
			case "api_key", "fallback_api_key", "password", "secret", "token", "access_token":
				if s, ok := v.(string); ok && strings.TrimSpace(s) != "" && s != "***" {
					m[k] = ""
				}
			}
		}
	}
	scrubSecretKeys(llmRaw)
	if layers, ok := llmRaw["layers"].(map[string]any); ok {
		for _, lv := range layers {
			if lm, ok := lv.(map[string]any); ok {
				scrubSecretKeys(lm)
			}
		}
	}
	llmRaw["api_key"] = ""
	llmRaw["api_key_set"] = apiSet
	delete(llmRaw, "fallback_api_key")
	llmRaw["fallback_api_key_set"] = fbSet
	out["llm"] = llmRaw
	return out
}

func (s *Server) handleSettings(w *Response, r *Request) {
	settings := map[string]any{}
	if b, err := os.ReadFile(s.eng.SettingsPath); err == nil {
		_ = json.Unmarshal(b, &settings)
	}
	if r.Method == httpMethodGet {
		writeSuccess(w, sanitizeSettingsForResponse(settings))
		return
	}
	if r.Method != httpMethodPut {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET or PUT.", nil)
		return
	}
	var upd map[string]any
	if err := json.Unmarshal(r.Body, &upd); err != nil {
		writeError(w, 400, "INVALID_JSON", err.Error(), nil)
		return
	}
	// Preserve stored credentials when the client sends the redacted form
	// returned by GET ("" or "***") or omits them (OF-199 round-trip safety).
	if existingLLM, ok := settings["llm"].(map[string]any); ok {
		if updLLM, ok := upd["llm"].(map[string]any); ok {
			for _, k := range []string{"api_key", "fallback_api_key"} {
				cur, _ := updLLM[k].(string)
				if strings.TrimSpace(cur) == "" || cur == "***" {
					if stored, ok := existingLLM[k].(string); ok && stored != "" {
						updLLM[k] = stored
					} else {
						delete(updLLM, k)
					}
				}
			}
		}
	}
	// Preserve stored credentials when the client sends the redacted form
	// returned by GET ("" or "***") or omits the key (OF-199 round-trip).
	if existingLLM, ok := settings["llm"].(map[string]any); ok {
		if updLLM, ok := upd["llm"].(map[string]any); ok {
			for _, k := range []string{"api_key", "fallback_api_key"} {
				cur, _ := updLLM[k].(string)
				if strings.TrimSpace(cur) == "" || cur == "***" {
					if stored, ok := existingLLM[k].(string); ok && stored != "" {
						updLLM[k] = stored
					} else {
						delete(updLLM, k)
					}
				}
			}
		}
	}
	if awRaw, ok := upd["author_weights"]; ok {
		cleaned := map[string]float64{}
		if awMap, ok := awRaw.(map[string]any); ok {
			for k, v := range awMap {
				key := strings.TrimSpace(k)
				if key == "" {
					continue
				}
				if fv, ok := v.(float64); ok && !math.IsNaN(fv) && !math.IsInf(fv, 0) && fv > 0 {
					if fv < 0.25 {
						fv = 0.25
					} else if fv > 4.0 {
						fv = 4.0
					}
					cleaned[key] = fv
				}
			}
		}
		settings["author_weights"] = cleaned
		if enc, err := json.Marshal(cleaned); err == nil {
			_, _ = s.eng.DB.ExecArgs("INSERT OR REPLACE INTO settings VALUES ('author_weights', ?)", string(enc))
		}
	}
	for k, v := range upd {
		if k != "author_weights" {
			settings[k] = v
			if enc, err := json.Marshal(v); err == nil {
				_, _ = s.eng.DB.ExecArgs("INSERT OR REPLACE INTO settings VALUES (?, ?)", k, string(enc))
			}
		}
	}
	if b, err := json.MarshalIndent(settings, "", "  "); err == nil {
		tmp := s.eng.SettingsPath + ".tmp"
		if os.WriteFile(tmp, b, 0o644) == nil {
			_ = os.Rename(tmp, s.eng.SettingsPath)
		}
	}
	writeSuccess(w, sanitizeSettingsForResponse(settings))
}

func (s *Server) handleTweetByID(w *Response, r *Request) {
	id := strings.TrimSpace(strings.Trim(strings.TrimPrefix(r.Path, "/v1/tweets/"), "/"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "tweet_id required", nil)
		return
	}
	tw, ok := s.eng.GetTweetHTTP(id)
	if !ok {
		writeError(w, 404, "NOT_FOUND", "Tweet not found", nil)
		return
	}
	writeSuccess(w, tw)
}

func (s *Server) handleWatchlist(w *Response, r *Request) {
	wlPath := filepath.Join(s.eng.DataDir, "x_watchlist.json")
	loadList := func() []string {
		var out []string
		_ = s.eng.DB.Query("SELECT handle FROM watchlist ORDER BY handle", func(st *sqlite.Stmt) error {
			out = append(out, st.ColumnText(0))
			return nil
		})
		return out
	}
	if r.Method == httpMethodPost {
		var body struct {
			Handles []string `json:"handles"`
		}
		if err := json.Unmarshal(r.Body, &body); err != nil {
			writeError(w, 400, "INVALID_JSON", err.Error(), nil)
			return
		}
		seen := make(map[string]bool)
		var clean []string
		for _, h := range body.Handles {
			nh := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(h, "@")))
			if nh != "" && !seen[nh] {
				seen[nh] = true
				clean = append(clean, nh)
				_, _ = s.eng.DB.ExecArgs("INSERT OR IGNORE INTO watchlist VALUES (?)", nh)
			}
		}
		if b, err := json.MarshalIndent(map[string]any{"handles": clean}, "", "  "); err == nil {
			_ = os.WriteFile(wlPath, b, 0o644)
		}
	}
	handles := loadList()
	writeSuccess(w, map[string]any{"handles": handles, "total": len(handles)})
}

func (s *Server) handleCapturedIDs(w *Response, r *Request) {
	var ids []string
	_ = s.eng.DB.Query("SELECT tweet_id FROM tweets ORDER BY posted_ts DESC", func(st *sqlite.Stmt) error {
		ids = append(ids, st.ColumnText(0))
		return nil
	})
	writeSuccess(w, map[string]any{"ids": ids, "total": len(ids)})
}

func (s *Server) handleBatches(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use POST", nil)
		return
	}
	code, resp := s.commitXBatchBytes(r.Body)
	if code != 200 {
		cStr, _ := resp["code"].(string)
		mStr, _ := resp["message"].(string)
		writeError(w, code, cStr, mStr, nil)
		return
	}
	writeSuccess(w, resp)
}

func (s *Server) handleSyncCloud(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use POST", nil)
		return
	}
	var body struct {
		FeedURL  string `json:"feed_url"`
		FeedPath string `json:"feed_path"`
	}
	if len(r.Body) > 0 {
		_ = json.Unmarshal(r.Body, &body)
	}
	stats, _ := s.eng.SyncCloud(body.FeedURL, body.FeedPath)
	writeSuccess(w, stats)
}

func (s *Server) handleChannels(w *Response, r *Request) {
	list := make([]map[string]any, 0)
	_ = s.eng.DB.Query(
		"SELECT channel_id, COALESCE(author_id,''), COALESCE(handle,''), COALESCE(name,''), COALESCE(rss_url,''), "+
			"enabled, COALESCE(preferred_languages,'[\"en\"]'), include_shorts, include_live, include_archived_live, "+
			"COALESCE(status,'idle'), COALESCE(last_attempt_at,''), COALESCE(last_full_success_at,''), COALESCE(last_checked_at,''), "+
			"COALESCE(last_error,''), COALESCE(retry_attempts,0), COALESCE(retry_after,'') FROM youtube_channels ORDER BY name",
		func(st *sqlite.Stmt) error {
			var langs []string
			_ = json.Unmarshal([]byte(st.ColumnText(6)), &langs)
			if langs == nil {
				langs = []string{"en"}
			}
			cid := st.ColumnText(0)
			name := st.ColumnText(3)
			list = append(list, map[string]any{
				"channel_id":            cid,
				"channel_url":           "https://www.youtube.com/channel/" + cid,
				"author_id":             nullableStrHTTP(st.ColumnText(1)),
				"handle":                nullableStrHTTP(st.ColumnText(2)),
				"name":                  name,
				"title":                 name,
				"rss_url":               st.ColumnText(4),
				"enabled":               st.ColumnInt64(5) != 0,
				"preferred_languages":   langs,
				"include_shorts":        st.ColumnInt64(7) != 0,
				"include_live":          st.ColumnInt64(8) != 0,
				"include_archived_live": st.ColumnInt64(9) != 0,
				"status":                st.ColumnText(10),
				"last_attempt_at":       nullableStrHTTP(st.ColumnText(11)),
				"last_full_success_at":  nullableStrHTTP(st.ColumnText(12)),
				"last_sync_at":          nullableStrHTTP(st.ColumnText(12)),
				"last_checked_at":       nullableStrHTTP(st.ColumnText(13)),
				"last_error":            nullableStrHTTP(st.ColumnText(14)),
				"retry_attempts":        st.ColumnInt64(15),
				"retry_after":           nullableStrHTTP(st.ColumnText(16)),
			})
			return nil
		})
	writeSuccess(w, list)
}

func (s *Server) handleErrors(w *Response, r *Request) {
	lim := 100
	if l := r.Query.Get("limit"); l != "" {
		if v, err := strconv.Atoi(l); err == nil && v >= 1 && v <= 200 {
			lim = v
		}
	}
	off := 0
	if o := r.Query.Get("offset"); o != "" {
		if v, err := strconv.Atoi(o); err == nil && v >= 0 {
			off = v
		}
	}
	var total, staleTotal int64
	_ = s.eng.DB.Query("SELECT COUNT(*), SUM(CASE WHEN stale=1 THEN 1 ELSE 0 END) FROM errors", func(st *sqlite.Stmt) error {
		total, staleTotal = st.ColumnInt64(0), st.ColumnInt64(1)
		return nil
	})
	var items []map[string]any
	_ = s.eng.DB.Query("SELECT run_id, COALESCE(source,''), COALESCE(facet,''), code, COALESCE(message,''), COALESCE(item_id,''), COALESCE(item_url,''), resolved, COALESCE(action,''), retryable, COALESCE(first_seen_at,''), COALESCE(last_seen_at,''), occurrences, stale FROM errors ORDER BY resolved ASC, id ASC LIMIT ? OFFSET ?",
		func(st *sqlite.Stmt) error {
			items = append(items, map[string]any{
				"run_id":        st.ColumnText(0),
				"source":        st.ColumnText(1),
				"facet":         nullableStrHTTP(st.ColumnText(2)),
				"code":          st.ColumnText(3),
				"message":       st.ColumnText(4),
				"item_id":       nullableStrHTTP(st.ColumnText(5)),
				"item_url":      nullableStrHTTP(st.ColumnText(6)),
				"resolved":      st.ColumnInt64(7) != 0,
				"action":        nullableStrHTTP(st.ColumnText(8)),
				"retryable":     st.ColumnInt64(9) != 0,
				"first_seen_at": st.ColumnText(10),
				"last_seen_at":  st.ColumnText(11),
				"occurrences":   st.ColumnInt64(12),
				"stale":         st.ColumnInt64(13) != 0,
			})
			return nil
		}, lim, off)
	if items == nil {
		items = []map[string]any{}
	}
	writeSuccess(w, map[string]any{
		"items":       items,
		"limit":       lim,
		"offset":      off,
		"total":       total,
		"stale_total": staleTotal,
		"has_more":    int64(off+len(items)) < total,
	})
}

func nullableStrHTTP(s string) any {
	if s == "" {
		return nil
	}
	return s
}
