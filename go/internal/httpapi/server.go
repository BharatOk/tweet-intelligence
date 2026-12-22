//go:build !ti_mcp

package httpapi

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"math"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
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
		case "/v1/settings", "/v1/diagnostics", "/v1/x/checkpoints", "/v1/x/captured-ids", "/v1/stats/daily":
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

const (
	diskWarnFreeBytes   int64 = 5 << 30 // 5 GiB warning threshold
	diskResumeFreeBytes int64 = 1 << 30 // 1 GiB resume hysteresis above 512 MiB pause floor
)

type Server struct {
	eng               *search.Engine
	mcpSrv            *mcp.Server
	telemetryPath     string
	startedAt         time.Time
	idleTimeout       time.Duration
	activeReqs        atomic.Int64
	lastActive        atomic.Int64
	diskPaused        atomic.Bool
	ready             chan struct{}
	readyOnce         sync.Once
	lastReapAt        atomic.Int64
	reapRunning       atomic.Bool
	statusCacheMu     sync.Mutex
	statusCacheData   map[string]any
	statusCacheAt     time.Time
	statusCacheToken  [2]int64
	statusRefreshing  bool
	statusWaitCh      chan struct{}
	statusWaitTimeout time.Duration
	statusBuilderFn   func() map[string]any
}

func (s *Server) evalDiskSpace(freeB int64) (status string, paused bool, msg any) {
	if freeB <= 0 {
		return "unknown", s.diskPaused.Load(), "Unable to determine free disk space; probe returned <= 0 bytes."
	}
	if freeB < backupMinFreeBytes {
		s.diskPaused.Store(true)
		return "low", true, "Free disk space below 512 MiB; ingestion paused until >= 1 GiB is free."
	}
	if s.diskPaused.Load() {
		if freeB >= diskResumeFreeBytes {
			s.diskPaused.Store(false)
		} else {
			return "low", true, "Free disk space below 1 GiB resume threshold; ingestion remains paused."
		}
	}
	if freeB < diskWarnFreeBytes {
		return "warn", false, "Free disk space below 5 GiB warning threshold."
	}
	return "ok", false, nil
}

func New(eng *search.Engine, idleTimeout time.Duration) *Server {
	s := NewWaking(idleTimeout)
	s.SetEngine(eng)
	return s
}

// NewWaking returns a Server whose listener and /health are usable before the
// engine is open. Call SetEngine once OpenEngine finishes; requests that need
// the engine wait for it instead of blocking the TCP bind.
func NewWaking(idleTimeout time.Duration) *Server {
	s := &Server{
		startedAt:   time.Now().UTC(),
		idleTimeout: idleTimeout,
		ready:       make(chan struct{}),
	}
	s.touch()
	return s
}

// SetEngine installs the opened engine exactly once, initializes MCP and the
// startup DB maintenance, then releases gated requests.
func (s *Server) SetEngine(eng *search.Engine) {
	s.readyOnce.Do(func() {
		s.eng = eng
		s.touch()
		if eng == nil {
			close(s.ready)
			return
		}
		s.mcpSrv = mcp.NewServer(eng, func(delta int) {
			s.activeReqs.Add(int64(delta))
			s.touch()
			httpLogf("%s MCP_ACTIVITY delta=%d active=%d", time.Now().UTC().Format(time.RFC3339Nano), delta, s.activeReqs.Load())
		})
		s.telemetryPath = filepath.Join(eng.DataDir, "mcp_telemetry.json")
		s.mcpSrv.LoadTelemetry(s.telemetryPath)
		// Wave 76 Area B P2-1: Idempotent paused_at column migration for accurate paused-run aging (D-021).
		if eng.DB != nil {
			_, _ = eng.DB.ExecArgs(`ALTER TABLE runs ADD COLUMN paused_at TEXT`)
		}
		// Loop 3: run covering-index creation once on startup (keeps /v1/status purely read-only).
		s.ensureStatusIndexes()
		// Wave 73: Reap stale >5m x/scheduled runs with saved=0 on startup so /v1/status stays clean.
		s.reapStaleScheduledXRuns()
		s.lastReapAt.Store(time.Now().UnixNano())
		close(s.ready)
	})
}

// EngineReady reports whether SetEngine has completed.
func (s *Server) EngineReady() bool {
	select {
	case <-s.ready:
		return true
	default:
		return false
	}
}

// waitEngine blocks until the engine is ready or ctx is cancelled.
func (s *Server) waitEngine(ctx context.Context) {
	if ctx == nil {
		ctx = context.Background()
	}
	select {
	case <-s.ready:
	case <-ctx.Done():
	}
}

// reapStaleScheduledXRuns marks any x/scheduled run stuck in 'running' for >5m with saved=0
// as failed, and auto-retires x/scheduled runs stuck in 'paused' for >30m (completed if saved>0,
// else failed) while NEVER touching manual (trigger='manual') paused runs (D-021).
func (s *Server) reapStaleScheduledXRuns() int {
	if s == nil || s.eng == nil || s.eng.DB == nil {
		return 0
	}
	nowUTC := time.Now().UTC()
	nowISO := nowUTC.Format(time.RFC3339)
	reaped := 0

	cutoff := nowUTC.Add(-5 * time.Minute).Format(time.RFC3339)
	type staleRun struct {
		runID  string
		source string
		saved  int
	}
	var staleRunning []staleRun
	_ = s.eng.DB.Query(`SELECT run_id, COALESCE(source,'x'), COALESCE(counts,'') FROM runs
		WHERE status = 'running' AND source IN ('x','all','youtube') AND trigger = 'scheduled'
		  AND COALESCE(started_at,'') != '' AND started_at < ?`,
		func(st *sqlite.Stmt) error {
			rid := st.ColumnText(0)
			src := strings.TrimSpace(st.ColumnText(1))
			if src == "" {
				src = "x"
			}
			rawCounts := strings.TrimSpace(st.ColumnText(2))
			savedVal := 0
			if rawCounts != "" {
				var cm map[string]any
				if json.Unmarshal([]byte(rawCounts), &cm) == nil {
					savedVal = int(toInt64(cm["saved"]))
				}
			}
			if savedVal == 0 {
				staleRunning = append(staleRunning, staleRun{runID: rid, source: src})
			}
			return nil
		}, cutoff)
	const staleRunningErrJSON = `[{"source":"httpapi","code":"STALE_SCHEDULED_X_TIMEOUT","message":"reaped stale running scheduled run (>5m, 0 saved)"}]`
	for _, sr := range staleRunning {
		if n, err := s.eng.DB.ExecArgs(
			`UPDATE runs SET status='failed', finished_at=?, stop_reason='stale_scheduled_x_timeout', errors=CASE WHEN COALESCE(errors,'')='' OR errors='[]' THEN ? ELSE errors END WHERE run_id=? AND status='running'`,
			nowISO, staleRunningErrJSON, sr.runID,
		); err == nil && n > 0 {
			errSrc := sr.source
			if errSrc == "all" {
				errSrc = "x"
			}
			_, _ = s.eng.DB.ExecArgs(
				`INSERT INTO errors(run_id,source,facet,code,message,item_id,resolved,action,retryable,first_seen_at,last_seen_at,occurrences,stale) VALUES (?,?,?,'STALE_SCHEDULED_X_TIMEOUT','reaped stale running scheduled run (>5m, 0 saved)','',0,'Inspect scheduled run logs.',1,?,?,1,0)`,
				sr.runID, errSrc, errSrc, nowISO, nowISO,
			)
			reaped++
		}
	}

	// Wave 75/107 Area B: Auto-retire stale paused scheduled runs > 30m (x/all/youtube; never touch trigger='manual').
	pausedCutoff := nowUTC.Add(-30 * time.Minute).Format(time.RFC3339)
	var stalePausedRuns []staleRun
	// Wave 76 Area B P2-1: Age paused scheduled runs by paused_at (falling back to started_at for legacy rows).
	_ = s.eng.DB.Query(`SELECT run_id, COALESCE(source,'x'), COALESCE(counts,'') FROM runs
		WHERE status = 'paused' AND source IN ('x','all','youtube') AND trigger = 'scheduled'
		  AND COALESCE(NULLIF(paused_at,''), started_at, '') != ''
		  AND COALESCE(NULLIF(paused_at,''), started_at) < ?`,
		func(st *sqlite.Stmt) error {
			rid := st.ColumnText(0)
			src := strings.TrimSpace(st.ColumnText(1))
			if src == "" {
				src = "x"
			}
			rawCounts := strings.TrimSpace(st.ColumnText(2))
			savedVal := 0
			if rawCounts != "" {
				var cm map[string]any
				if json.Unmarshal([]byte(rawCounts), &cm) == nil {
					savedVal = int(toInt64(cm["saved"]))
				}
			}
			stalePausedRuns = append(stalePausedRuns, staleRun{runID: rid, source: src, saved: savedVal})
			return nil
		}, pausedCutoff)
	const retiredMsg = "auto-retired stale paused scheduled run (>30m)"
	const retiredErrJSON = `[{"source":"httpapi","code":"STALE_PAUSED_SCHEDULED_RETIRED","message":"auto-retired stale paused scheduled run (>30m)"}]`
	for _, sp := range stalePausedRuns {
		// Wave 104 (Area B P1): never mark an interrupted/retired paused run "completed";
		// productive runs with saved > 0 finish "partial", 0 saved finishes "failed".
		nextStatus := "failed"
		if sp.saved > 0 {
			nextStatus = "partial"
		}
		if n, err := s.eng.DB.ExecArgs(
			`UPDATE runs SET status=?, finished_at=?, stop_reason=?, errors=CASE WHEN COALESCE(errors,'')='' OR errors='[]' THEN ? ELSE errors END WHERE run_id=? AND status='paused' AND trigger='scheduled'`,
			nextStatus, nowISO, retiredMsg, retiredErrJSON, sp.runID,
		); err == nil && n > 0 {
			errSrc := sp.source
			if errSrc == "all" {
				errSrc = "x"
			}
			_, _ = s.eng.DB.ExecArgs(
				`INSERT INTO errors(run_id,source,facet,code,message,item_id,resolved,action,retryable,first_seen_at,last_seen_at,occurrences,stale) VALUES (?,?,?,'STALE_PAUSED_SCHEDULED_RETIRED',?,'',0,'Review paused scheduled run retirement.',1,?,?,1,0)`,
				sp.runID, errSrc, errSrc, retiredMsg, nowISO, nowISO,
			)
			reaped++
		}
	}
	return reaped
}

// FlushTelemetry persists the HTTP/SSE MCP telemetry ring buffer atomically.
func (s *Server) FlushTelemetry() {
	if s.mcpSrv != nil && s.telemetryPath != "" {
		_ = s.mcpSrv.FlushTelemetry(s.telemetryPath)
	}
}

// maybeReapStaleScheduledXRuns schedules reaping lazily (>= 60s interval) off the /v1/status hot path.
func (s *Server) maybeReapStaleScheduledXRuns() {
	if s.eng == nil || s.eng.DB == nil {
		return
	}
	now := time.Now().UnixNano()
	prev := s.lastReapAt.Load()
	if prev > 0 && time.Duration(now-prev) < 60*time.Second {
		return
	}
	if !s.reapRunning.CompareAndSwap(false, true) {
		return
	}
	s.lastReapAt.Store(now)
	go func() {
		defer s.reapRunning.Store(false)
		s.reapStaleScheduledXRuns()
	}()
}

// GetActiveRunReadOnly queries active running/paused runs with zero UPDATE/INSERT side-effects.
func (s *Server) GetActiveRunReadOnly() (any, []any) {
	var activeRun any
	var activeRuns []any
	if s.eng == nil || s.eng.DB == nil {
		return nil, []any{}
	}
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
	return activeRun, activeRuns
}

// GetActiveRun reaps stale >5m x/scheduled runs and returns the primary active_run and active_runs slice.
func (s *Server) GetActiveRun() (any, []any) {
	s.reapStaleScheduledXRuns()
	return s.GetActiveRunReadOnly()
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

	// Wave 55 (Area C P0): strict loopback Host + Origin/CORS guard (blocks
	// cross-site browser access & DNS rebinding while allowing Chrome extensions
	// and local loopback clients).
	// Wave 97A: reject proxied requests - a direct loopback client never sends
	// forwarding headers, so their presence means something is fronting us.
	if v := strings.TrimSpace(r.Header["cf-connecting-ip"]); v != "" {
		writeError(w, 403, "FORBIDDEN_PROXY_HEADER", "Proxy headers are not allowed on the loopback API.", nil)
		return
	}
	if v := strings.TrimSpace(r.Header["x-forwarded-for"]); v != "" {
		writeError(w, 403, "FORBIDDEN_PROXY_HEADER", "Proxy headers are not allowed on the loopback API.", nil)
		return
	}
	if v := strings.TrimSpace(r.Header["x-real-ip"]); v != "" {
		writeError(w, 403, "FORBIDDEN_PROXY_HEADER", "Proxy headers are not allowed on the loopback API.", nil)
		return
	}
	if v := strings.TrimSpace(r.Header["forwarded"]); v != "" {
		writeError(w, 403, "FORBIDDEN_PROXY_HEADER", "Proxy headers are not allowed on the loopback API.", nil)
		return
	}
	host := strings.ToLower(strings.TrimSpace(r.Header["host"]))
	if host == "" {
		if strings.TrimSpace(r.RemoteAddr) != "" {
			writeError(w, 403, "FORBIDDEN_HOST", "Missing Host header on loopback API.", nil)
			return
		}
	} else {
		h := host
		if strings.HasPrefix(h, "[") {
			if idx := strings.Index(h, "]"); idx > 0 {
				h = h[1:idx]
			}
		} else if idx := strings.LastIndex(h, ":"); idx > 0 {
			h = h[:idx]
		}
		if h != "127.0.0.1" && h != "localhost" && h != "::1" {
			writeError(w, 403, "FORBIDDEN_HOST", "Only loopback Host headers are allowed.", nil)
			return
		}
	}
	origin := strings.TrimSpace(r.Header["origin"])
	if origin != "" {
		if !isAllowedLoopbackOrigin(origin) {
			writeError(w, 403, "FORBIDDEN_ORIGIN", "Origin not allowed on loopback API.", nil)
			return
		}
		w.SetHeader("Access-Control-Allow-Origin", origin)
		w.SetHeader("Vary", "Origin")
	}
	w.SetHeader("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
	w.SetHeader("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With, Mcp-Session-Id, MCP-Protocol-Version")
	if r.Method == httpMethodOptions && r.Path != "/mcp" {
		w.WriteStatus(204)
		return
	}

	p := r.Path
	// Mega-Wave 114: the engine opens in the background so the listener and
	// /health answer immediately on cold wake. Only engine-backed API paths wait.
	if !s.EngineReady() && needsEngine(r.Method, p) {
		s.waitEngine(r.Ctx)
		if !s.EngineReady() {
			writeError(w, 503, "CORE_WAKING", "Core is still starting; retry shortly.", nil)
			return
		}
	}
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
	case p == "/v1/pulse":
		s.handlePulse(w, r)
	case p == "/v1/stats/daily":
		s.handleDailyStats(w, r)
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
	case p == "/v1/linkedin/experts":
		s.handleLinkedInExperts(w, r)
	case strings.HasPrefix(p, "/v1/linkedin/experts/"):
		s.handleLinkedInExpertByHandle(w, r)
	case p == "/v1/linkedin/posts":
		s.handleLinkedInPosts(w, r)
	case p == "/v1/linkedin/status":
		s.handleLinkedInStatus(w, r)
	case p == "/v1/linkedin/sync":
		s.handleLinkedInSync(w, r)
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
	case strings.HasPrefix(p, "/v1/channels/"):
		s.handleChannelByID(w, r)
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
	case p == "/v1/pins":
		s.handlePins(w, r)
	case p == "/v1/backups":
		s.handleBackups(w, r)
	case p == "/v1/maintenance/backfill-embeddings":
		s.handleBackfillEmbeddings(w, r)
	case strings.HasPrefix(p, "/v1/media/x/"):
		s.handleMediaX(w, r)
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
		w.SetHeader("MCP-Protocol-Version", "2025-03-26")
		w.SetHeader("Access-Control-Expose-Headers", "Mcp-Session-Id, MCP-Protocol-Version")
		if sid := strings.TrimSpace(r.Header["mcp-session-id"]); sid != "" {
			w.SetHeader("Mcp-Session-Id", sid)
		}
		switch r.Method {
		case httpMethodOptions:
			w.SetHeader("Allow", "POST, DELETE, OPTIONS")
			w.SetHeader("Access-Control-Allow-Methods", "POST, DELETE, OPTIONS")
			w.SetHeader("Access-Control-Allow-Headers", "Authorization, Content-Type, Mcp-Session-Id, MCP-Protocol-Version")
			w.SetHeader("Vary", "Origin")
			w.WriteStatus(204)
			return
		case httpMethodGet:
			// D-122: Stateless Streamable HTTP (MCP 2025-03-26) returns 405 on GET /mcp so
			// clients do not hold idle SSE streams that pin ti-core.exe in RAM. Legacy SSE
			// remains available at /sse + /messages.
			w.SetHeader("Allow", "POST, DELETE, OPTIONS")
			writeError(w, 405, "METHOD_NOT_ALLOWED", "GET /mcp SSE stream disabled in stateless Streamable HTTP mode; use POST /mcp (or legacy /sse).", nil)
			return
		case "DELETE":
			w.SetHeader("Content-Type", "application/json")
			w.WriteStatus(200)
			_, _ = w.Write([]byte(`{"ok":true}`))
			return
		case httpMethodPost:
			w.SetHeader("Content-Type", "application/json")
			code, body := s.mcpSrv.HandleMCPPost(r.Body)
			w.WriteStatus(code)
			if body != nil {
				_, _ = w.Write(body)
			}
		default:
			w.SetHeader("Allow", "POST, DELETE, OPTIONS")
			writeError(w, 405, "METHOD_NOT_ALLOWED", "Unsupported method for /mcp; use POST.", nil)
		}
	default:
		if s.tryServeStaticUI(w, r) {
			return
		}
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

	serveCtx, serveCancel := context.WithCancel(ctx)
	defer serveCancel()

	done := make(chan struct{})
	var idleTriggered atomic.Bool
	var connWg sync.WaitGroup

	drainConnections := func() {
		serveCancel()
		drained := make(chan struct{})
		go func() {
			connWg.Wait()
			close(drained)
		}()
		select {
		case <-drained:
		case <-time.After(5 * time.Second):
		}
	}

	go func() {
		select {
		case <-ctx.Done():
			_ = ln.Close()
		case <-done:
		}
	}()

	if s.idleTimeout > 0 {
		go func() {
			interval := 1 * time.Second
			if s.idleTimeout < interval {
				interval = 50 * time.Millisecond
			}
			tick := time.NewTicker(interval)
			defer tick.Stop()
			for {
				select {
				case <-ctx.Done():
					return
				case <-done:
					return
				case <-tick.C:
					// Never idle-exit while the engine is still opening on cold wake.
					if s.EngineReady() && s.activeReqs.Load() == 0 {
						idleFor := time.Since(time.Unix(0, s.lastActive.Load()))
						if idleFor >= s.idleTimeout {
							s.FlushTelemetry()
							if s.eng != nil && s.eng.DB != nil {
								_ = s.eng.DB.CheckpointPassive()
							}
							idleTriggered.Store(true)
							_ = ln.Close()
							return
						}
					}
				}
			}
		}()
	}

	defer close(done)
	defer s.FlushTelemetry()
	for {
		conn, err := ln.Accept()
		if err != nil {
			drainConnections()
			if ctx.Err() != nil || idleTriggered.Load() || strings.Contains(err.Error(), "use of closed network connection") {
				return nil
			}
			return err
		}
		connWg.Add(1)
		go func(c net.Conn) {
			defer connWg.Done()
			defer c.Close()
			connCtx, cancel := context.WithCancel(serveCtx)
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

// needsEngine reports whether a request is served by engine-backed handlers.
// /health, OPTIONS and the static dashboard never wait for the engine.
func needsEngine(method, path string) bool {
	if method == httpMethodOptions {
		return false
	}
	if path == "/health" || path == "/v1/health" {
		return false
	}
	return strings.HasPrefix(path, "/v1/") || path == "/mcp" || path == "/sse" ||
		path == "/messages" || path == "/messages/"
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

// handleHealth is strictly non-blocking: zero DB locks or queries so /health never stalls under background write contention.
func (s *Server) handleHealth(w *Response, r *Request) {
	ready := s.EngineReady()
	status := "ok"
	if !ready {
		status = "starting"
	}
	writeSuccess(w, map[string]any{
		"product":      "Tweet Intelligence",
		"version":      "2.0.0-go",
		"engine":       "native-go-ivf16",
		"status":       status,
		"ready":        ready,
		"engine_ready": ready,
		"timestamp":    time.Now().UTC().Format(time.RFC3339),
		"message":      "OK",
	})
}

const (
	statusCacheTTL     = 5 * time.Second
	statusWaitFallback = 350 * time.Millisecond
)

func cloneStatusMap(src map[string]any) map[string]any {
	dst := make(map[string]any, len(src)+3)
	for k, v := range src {
		dst[k] = v
	}
	return dst
}

func (s *Server) handleStatus(w *Response, r *Request) {
	reqStart := time.Now()
	s.maybeReapStaleScheduledXRuns()

	waitTimeout := s.statusWaitTimeout
	if waitTimeout <= 0 {
		waitTimeout = statusWaitFallback
	}

	// Change token: never serve cached status older than the last write
	// (same connection via total_changes, other connections via data_version).
	token := [2]int64{}
	if s.eng != nil && s.eng.DB != nil {
		tc, dv := s.eng.DB.ChangeToken()
		token = [2]int64{tc, dv}
	}

	s.statusCacheMu.Lock()
	if s.statusCacheData != nil && time.Since(s.statusCacheAt) < statusCacheTTL && s.statusCacheToken == token {
		out := cloneStatusMap(s.statusCacheData)
		s.statusCacheMu.Unlock()
		out["status_stale"] = false
		// Telemetry is volatile and cheap: always fresh, never from the cache.
		out["mcp_telemetry"] = s.mcpTelemetrySnapshot()
		out["server_ms"] = float64(time.Since(reqStart).Microseconds()) / 1000.0
		writeSuccess(w, out)
		return
	}
	if !s.statusRefreshing {
		s.statusRefreshing = true
		ch := make(chan struct{})
		s.statusWaitCh = ch
		builder := s.statusBuilderFn
		if builder == nil {
			builder = s.buildStatusPayload
		}
		go func(tok [2]int64) {
			data := builder()
			s.statusCacheMu.Lock()
			if data != nil {
				s.statusCacheData = data
				s.statusCacheAt = time.Now()
				s.statusCacheToken = tok
			}
			s.statusRefreshing = false
			close(ch)
			s.statusCacheMu.Unlock()
		}(token)
	}
	waitCh := s.statusWaitCh
	s.statusCacheMu.Unlock()

	timer := time.NewTimer(waitTimeout)
	defer timer.Stop()
	timedOut := false
	select {
	case <-waitCh:
	case <-timer.C:
		timedOut = true
	}

	s.statusCacheMu.Lock()
	cached := s.statusCacheData
	cachedTok := s.statusCacheToken
	s.statusCacheMu.Unlock()

	serverMS := float64(time.Since(reqStart).Microseconds()) / 1000.0
	if cached != nil {
		out := cloneStatusMap(cached)
		out["status_stale"] = timedOut || cachedTok != token
		out["mcp_telemetry"] = s.mcpTelemetrySnapshot()
		out["server_ms"] = serverMS
		writeSuccess(w, out)
		return
	}
	writeSuccess(w, map[string]any{
		"service":        "tweet-intelligence-core-go",
		"version":        "2.0.0-go",
		"timestamp":      time.Now().UTC().Format(time.RFC3339),
		"core_available": true,
		"status_stale":   true,
		"degraded":       true,
		"server_ms":      serverMS,
		"mcp_telemetry":  s.mcpTelemetrySnapshot(),
	})
}

func (s *Server) buildStatusPayload() map[string]any {
	var twCount, ytCount, errTotal, errUnres, errStale, actionable int64
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM tweets", func(st *sqlite.Stmt) error {
		twCount = st.ColumnInt64(0)
		return nil
	})
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM transcripts", func(st *sqlite.Stmt) error {
		ytCount = st.ColumnInt64(0)
		return nil
	})
	// Actionable = unresolved AND not stale. (The old unresolved-minus-stale
	// subtraction also subtracted resolved stale rows, pinning this at 0.)
	_ = s.eng.DB.Query("SELECT COUNT(*), COALESCE(SUM(CASE WHEN COALESCE(resolved,0)=0 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN COALESCE(stale,0)=1 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN COALESCE(resolved,0)=0 AND COALESCE(stale,0)=0 THEN 1 ELSE 0 END),0) FROM errors",
		func(st *sqlite.Stmt) error {
			errTotal, errUnres, errStale, actionable = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2), st.ColumnInt64(3)
			return nil
		})

	activeRun, activeRuns := s.GetActiveRunReadOnly()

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
	var bkpAgeH any
	bkpStale := true
	if b, err := os.ReadFile(filepath.Join(s.eng.DataDir, "backups", "last_verified_backup.json")); err == nil {
		var bd struct {
			LastVerifiedAt string `json:"last_verified_at"`
			VerifiedAt     string `json:"verified_at"`
		}
		if json.Unmarshal(b, &bd) == nil {
			ts := bd.LastVerifiedAt
			if ts == "" {
				ts = bd.VerifiedAt
			}
			if ts != "" {
				lastBkpAt = ts
				if parsed, perr := time.Parse(time.RFC3339, ts); perr == nil {
					age := math.Round(time.Since(parsed).Hours()*10) / 10
					bkpAgeH = age
					bkpStale = age > 36.0
				}
			}
		}
	}

	freeB := diskFreeBytes(s.eng.DataDir)
	diskStatus, diskPaused, diskMsg := s.evalDiskSpace(freeB)
	chunks := 0
	if s.eng.IVF != nil {
		chunks = s.eng.IVF.NVec
	}
	cloudCollectorStatus := "unknown"
	cloudZeroDiscovery := []string{}
	cloudSampleErrors := []any{}
	_ = s.eng.DB.Query(`SELECT COALESCE(counts,'{}'), COALESCE(errors,'[]') FROM runs WHERE source='x' AND trigger='cloud_sync' ORDER BY started_at DESC LIMIT 1`,
		func(st *sqlite.Stmt) error {
			var cm map[string]any
			if json.Unmarshal([]byte(st.ColumnText(0)), &cm) == nil {
				if cs, ok := cm["collector_status"].(string); ok && strings.TrimSpace(cs) != "" {
					cloudCollectorStatus = strings.TrimSpace(cs)
				}
				if zd, ok := cm["zero_discovery_handles"].([]any); ok {
					for _, h := range zd {
						if hs, ok := h.(string); ok && strings.TrimSpace(hs) != "" {
							cloudZeroDiscovery = append(cloudZeroDiscovery, strings.TrimSpace(hs))
						}
					}
				}
			}
			var runErrs []any
			if json.Unmarshal([]byte(st.ColumnText(1)), &runErrs) == nil && len(runErrs) > 0 {
				if len(runErrs) > 10 {
					runErrs = runErrs[:10]
				}
				cloudSampleErrors = append(cloudSampleErrors, runErrs...)
			} else if cm != nil {
				if se, ok := cm["sample_errors"].([]any); ok {
					cloudSampleErrors = append(cloudSampleErrors, se...)
				}
			}
			return nil
		})
	// Wave 98A: one xState feeds both the top-level x_state and sources.x.status.
	xState := deriveSourceState("x", activeRuns)
	if xState == "idle" && (cloudCollectorStatus == "degraded_all_failed" || cloudCollectorStatus == "degraded_partial") {
		xState = cloudCollectorStatus
	}
	// Wave 92A: X Bookmarks visibility for the Overview UI.
	var bookmarksCount int64
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM tweets WHERE is_bookmarked = 1", func(st *sqlite.Stmt) error {
		bookmarksCount = st.ColumnInt64(0)
		return nil
	})
	bookmarksStatus := "ok"
	if bookmarksCount == 0 {
		bookmarksStatus = "empty"
	}
	_ = s.eng.DB.Query(`SELECT COALESCE(counts,'{}') FROM runs WHERE source='x' AND trigger LIKE '%bookmark%' ORDER BY started_at DESC LIMIT 1`,
		func(st *sqlite.Stmt) error {
			var cm map[string]any
			if json.Unmarshal([]byte(st.ColumnText(0)), &cm) == nil {
				if bst, ok := cm["bookmarks_status"].(string); ok && strings.TrimSpace(bst) != "" {
					bookmarksStatus = strings.TrimSpace(bst)
				}
			}
			return nil
		})
	bookmarksAuthExpired := false
	_ = s.eng.DB.Query(`SELECT COUNT(*) FROM errors WHERE COALESCE(resolved,0)=0 AND (COALESCE(code,'') LIKE '%BOOKMARKS_AUTH%' OR COALESCE(message,'') LIKE '%BOOKMARKS_AUTH_EXPIRED%')`,
		func(st *sqlite.Stmt) error {
			bookmarksAuthExpired = st.ColumnInt64(0) > 0
			return nil
		})
	return map[string]any{
		"cloud_collector_status":       cloudCollectorStatus,
		"cloud_zero_discovery_handles": cloudZeroDiscovery,
		"bookmarks_count":              bookmarksCount,
		"bookmarks_status":             bookmarksStatus,
		"bookmarks_auth_expired":       bookmarksAuthExpired,
		"service":                      "tweet-intelligence-core-go",
		"version":                      "2.0.0-go",
		"timestamp":                    time.Now().UTC().Format(time.RFC3339),
		"core_available":               true,
		"storage_state":                diskStatus,
		"disk_space": map[string]any{
			"free_bytes":       freeB,
			"target_dir":       s.eng.DataDir,
			"ingestion_paused": diskPaused,
			"status":           diskStatus,
			"message":          diskMsg,
		},
		"storage": map[string]any{
			"data_folder":      s.eng.DataDir,
			"free_disk_bytes":  freeB,
			"last_backup_at":   lastBkpAt,
			"backup_age_hours": bkpAgeH,
			"backup_stale":     bkpStale,
		},
		"x_state":       xState,
		"youtube_state": deriveSourceState("youtube", activeRuns),
		"active_run":    activeRun,
		"active_runs":   activeRuns,
		"db": map[string]any{
			"status": "connected",
			"path":   filepath.Join(s.eng.DataDir, "ti.sqlite"),
		},
		"sources": func() map[string]any {
			var xLast, ytLast string
			// Wave 99A: a degraded cloud_sync run must never advance the X
			// "last complete" timestamp; only successful runs count.
			_ = s.eng.DB.Query("SELECT COALESCE(MAX(finished_at),'') FROM runs WHERE source='x' AND trigger='cloud_sync' AND status='success'", func(st *sqlite.Stmt) error { xLast = st.ColumnText(0); return nil })
			if xLast == "" {
				_ = s.eng.DB.Query("SELECT COALESCE(MAX(collected_at),'') FROM tweets", func(st *sqlite.Stmt) error { xLast = st.ColumnText(0); return nil })
			}
			_ = s.eng.DB.Query("SELECT COALESCE(MAX(fetched_at),'') FROM transcripts", func(st *sqlite.Stmt) error { ytLast = st.ColumnText(0); return nil })
			var xAttempt, ytAttempt string
			_ = s.eng.DB.Query("SELECT COALESCE(MAX(started_at),'') FROM runs WHERE source='x'", func(st *sqlite.Stmt) error { xAttempt = st.ColumnText(0); return nil })
			_ = s.eng.DB.Query("SELECT COALESCE(MAX(started_at),'') FROM runs WHERE source='youtube'", func(st *sqlite.Stmt) error { ytAttempt = st.ColumnText(0); return nil })
			if xAttempt == "" || xLast > xAttempt {
				xAttempt = xLast
			}
			if ytAttempt == "" || ytLast > ytAttempt {
				ytAttempt = ytLast
			}
			// Real Source Health coverage labels (Wave 33).
			var wlTotal, wlActive, ytTracked, ytWithVideos int64
			_ = s.eng.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlTotal = st.ColumnInt64(0); return nil })
			if wlTotal > 0 {
				_ = s.eng.DB.Query("SELECT COUNT(DISTINCT lower(ltrim(author_handle,'@'))) FROM tweets WHERE lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)", func(st *sqlite.Stmt) error { wlActive = st.ColumnInt64(0); return nil })
			}
			_ = s.eng.DB.Query("SELECT COUNT(*) FROM youtube_channels WHERE COALESCE(enabled,0)=1", func(st *sqlite.Stmt) error { ytTracked = st.ColumnInt64(0); return nil })
			_ = s.eng.DB.Query("SELECT COUNT(DISTINCT channel_id) FROM videos WHERE channel_id IN (SELECT channel_id FROM youtube_channels WHERE COALESCE(enabled,0)=1)", func(st *sqlite.Stmt) error { ytWithVideos = st.ColumnInt64(0); return nil })
			var xCoverage, ytCoverage any
			if wlTotal > 0 {
				xCoverage = fmt.Sprintf("%d/%d watched handles · Cloud", wlActive, wlTotal)
			}
			if ytTracked > 0 {
				ytCoverage = fmt.Sprintf("%d/%d tracked channels", ytWithVideos, ytTracked)
			}
			ytSampleErrors := []any{}
			_ = s.eng.DB.Query(`SELECT COALESCE(code,''), COALESCE(message,''), COALESCE(item_id,'') FROM errors WHERE source='youtube' AND COALESCE(resolved,0)=0 AND COALESCE(stale,0)=0 ORDER BY last_seen_at DESC LIMIT 5`,
				func(st *sqlite.Stmt) error {
					ytSampleErrors = append(ytSampleErrors, map[string]any{
						"code": st.ColumnText(0), "message": st.ColumnText(1), "item_id": st.ColumnText(2),
					})
					return nil
				})
			return map[string]any{
				"x":       map[string]any{"status": xState, "items_count": twCount, "last_complete_at": nullableStrHTTP(xLast), "last_attempt_at": nullableStrHTTP(xAttempt), "coverage_label": xCoverage, "errors": cloudSampleErrors},
				"youtube": map[string]any{"status": deriveSourceState("youtube", activeRuns), "items_count": ytCount, "last_complete_at": nullableStrHTTP(ytLast), "last_attempt_at": nullableStrHTTP(ytAttempt), "coverage_label": ytCoverage, "errors": ytSampleErrors},
			}
		}(),
		"media": s.eng.MediaStats(),
		"accounts": func() map[string]any {
			detected := ""
			if v, ok := s.loadSettings()["detected_x_handle"].(string); ok {
				detected = strings.TrimSpace(v)
			}
			matched, authMode := accountsMatchState(expectedHandle, detected, xState)
			return map[string]any{
				"expected_x_handle": expectedHandle,
				"detected_x_handle": detected,
				"is_matched":        matched,
				"auth_mode":         authMode,
			}
		}(),
		"counters": func() map[string]any {
			q := s.llmQueueCounts()
			var pend, llmNeeds int64
			for _, k := range []string{"boxes", "short_posts", "long_posts", "threads", "articles"} {
				if bm, ok := q[k].(map[string]any); ok {
					pend += toInt64(bm["pending"])
					llmNeeds += toInt64(bm["needs_attention"])
				}
			}
			return map[string]any{
				"new_saved":             twCount + ytCount,
				"need_attention":        actionable + llmNeeds,
				"errors_need_attention": actionable,
				"llm_needs_attention":   llmNeeds,
				"pending":               pend,
			}
		}(),
		"error_counts": map[string]any{
			"actionable_unresolved": actionable,
			"ledger_unresolved":     errUnres,
			"ledger_stale":          errStale,
			"ledger_total":          errTotal,
		},
		"schedule": map[string]any{
			"next_due_time": time.Now().UTC().Truncate(30 * time.Minute).Add(30 * time.Minute).Format(time.RFC3339),
			"time_zone":     "Asia/Kolkata",
		},
		"index_chunks":  chunks,
		"mcp_telemetry": s.mcpTelemetrySnapshot(),
	}
}

func (s *Server) mcpTelemetrySnapshot() mcp.TelemetrySnapshot {
	if s.mcpSrv == nil {
		var zero mcp.MCPTelemetry
		return zero.Snapshot()
	}
	return s.mcpSrv.TelemetrySnapshot()
}

func (s *Server) handleDiagnostics(w *Response, r *Request) {
	tables := map[string]int64{}
	for _, t := range []string{"tweets", "articles", "threads", "transcripts", "videos", "youtube_channels", "runs", "authors", "errors", "tweet_media", "linkedin_posts", "linkedin_media", "watchlist", "pins"} {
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
	var errLogMtime any
	var errLogAgeHours any
	errLogStale := false
	errLogStaleLines := 0
	errLogPath := filepath.Join(s.eng.DataDir, "logs", "errors.log")
	statInfo, statErr := os.Stat(errLogPath)
	if statErr != nil {
		errLogPath = filepath.Join(s.eng.DataDir, "errors.log")
		statInfo, statErr = os.Stat(errLogPath)
	}
	if statErr == nil && statInfo != nil {
		mtime := statInfo.ModTime().UTC()
		ageH := math.Round(time.Since(mtime).Hours()*10) / 10
		errLogMtime = mtime.Format(time.RFC3339)
		errLogAgeHours = ageH
		errLogStale = ageH > 72.0
		if b, err := os.ReadFile(errLogPath); err == nil {
			rawLines := strings.Split(strings.TrimRight(string(b), "\r\n"), "\n")
			if len(rawLines) > 50 {
				rawLines = rawLines[len(rawLines)-50:]
			}
			for _, ln := range rawLines {
				if strings.TrimSpace(ln) != "" {
					if errLogStale {
						errLogStaleLines++
					} else {
						errLines = append(errLines, ln)
					}
				}
			}
		}
	}
	if errLines == nil {
		errLines = []string{}
	}

	backupInfo := map[string]any{"last_verified_at": nil, "path": nil, "stale": true}
	if b, err := os.ReadFile(filepath.Join(s.eng.DataDir, "backups", "last_verified_backup.json")); err == nil {
		var bm map[string]any
		if json.Unmarshal(b, &bm) == nil {
			backupInfo["last_verified_at"] = bm["created_at"]
			if v, ok := bm["verified_at"]; ok && v != nil {
				backupInfo["last_verified_at"] = v
			}
			backupInfo["path"] = bm["path"]
			if sz, ok := bm["size_bytes"]; ok {
				backupInfo["size_bytes"] = sz
			}
			if tsStr, ok := backupInfo["last_verified_at"].(string); ok && tsStr != "" {
				if parsed, perr := time.Parse(time.RFC3339, tsStr); perr == nil {
					age := math.Round(time.Since(parsed).Hours()*10) / 10
					backupInfo["age_hours"] = age
					backupInfo["stale"] = age > 36.0
				}
			}
			if bt, ok := bm["tables"].(map[string]any); ok {
				backupInfo["tables"] = bt
				if btw, ok := bt["tweets"].(float64); ok && btw > 0 {
					liveTw := float64(tables["tweets"])
					diff := liveTw - btw
					if diff < 0 {
						diff = -diff
					}
					if diff > 500 || (diff/btw) > 0.25 {
						backupInfo["lineage_drift"] = true
						backupInfo["backup_tweets"] = int64(btw)
						backupInfo["live_tweets"] = tables["tweets"]
					}
				}
			}
		}
	}

	// Wave 73: reap stale x/scheduled runs before diagnostics listing
	s.reapStaleScheduledXRuns()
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

	var errTotal, errUnres, errStale, actionable int64
	// Ensure lightweight covering indexes exist so /v1/status never full-scans multi-MB text blobs.
	s.ensureStatusIndexes()
	_ = s.eng.DB.Query("SELECT COUNT(*), COALESCE(SUM(CASE WHEN COALESCE(resolved,0)=0 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN COALESCE(stale,0)=1 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN COALESCE(resolved,0)=0 AND COALESCE(stale,0)=0 THEN 1 ELSE 0 END),0) FROM errors",
		func(st *sqlite.Stmt) error {
			errTotal, errUnres, errStale, actionable = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2), st.ColumnInt64(3)
			return nil
		})

	diagQueue := s.llmQueueCounts()
	var diagLLMNeeds int64
	for _, k := range []string{"boxes", "short_posts", "long_posts", "threads", "articles"} {
		if bm, ok := diagQueue[k].(map[string]any); ok {
			diagLLMNeeds += toInt64(bm["needs_attention"])
		}
	}
	writeSuccess(w, map[string]any{
		"engine":       "native-go",
		"uptime_s":     int(time.Since(s.startedAt).Seconds()),
		"tables":       tables,
		"index_chunks": chunks,
		"embed_ready":  s.eng.EmbedderReady(),
		"data_dir":     s.eng.DataDir,
		"error_counts": map[string]any{
			"actionable_unresolved": actionable,
			"ledger_unresolved":     errUnres,
			"ledger_stale":          errStale,
			"ledger_total":          errTotal,
		},
		"counters": map[string]any{
			"need_attention":        actionable + diagLLMNeeds,
			"errors_need_attention": actionable,
			"llm_needs_attention":   diagLLMNeeds,
		},
		"llm": map[string]any{
			"queue": diagQueue,
		},
		"disk_space": func() map[string]any {
			st, p, msg := s.evalDiskSpace(freeB)
			return map[string]any{
				"free_bytes":       freeB,
				"target_dir":       s.eng.DataDir,
				"ingestion_paused": p,
				"status":           st,
				"message":          msg,
			}
		}(),
		"media": s.eng.MediaStats(),
		"recent_errors": map[string]any{
			"from_errors_log":        errLines,
			"errors_log_mtime":       errLogMtime,
			"errors_log_age_hours":   errLogAgeHours,
			"errors_log_stale":       errLogStale,
			"stale_errors_log_lines": errLogStaleLines,
		},
		"backup":      backupInfo,
		"active_runs": activeRuns,
		"latest_runs": latestRuns,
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
			HasMedia      *bool   `json:"has_media"`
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
		if body.HasMedia != nil {
			params.HasMedia = *body.HasMedia
		}
	} else {
		q := r.Query
		params.Query = q.Get("query")
		params.Kind = q.Get("kind")
		params.Author = q.Get("author")
		params.Historical = q.Get("historical") == "true"
		params.CaptureStatus = q.Get("capture_status")
		params.HasMedia = q.Get("has_media") == "true" || q.Get("has_media") == "1"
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

// loadSettings reads the live settings.json map without error surfacing; callers
// that need fail-closed errors go through handleSettings.
func (s *Server) loadSettings() map[string]any {
	settings := map[string]any{}
	if b, err := os.ReadFile(s.eng.SettingsPath); err == nil && len(strings.TrimSpace(string(b))) > 0 {
		_ = json.Unmarshal(b, &settings)
	}
	return settings
}

// accountsMatchState decides X account match state. With the browser extension
// retired (D-130) a missing detected handle is not a mismatch while cloud
// ingestion is healthy, so it reports the cloud_apify auth mode instead.
func accountsMatchState(expected, detected, xState string) (bool, string) {
	normExp := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(expected), "@"))
	normDet := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(detected), "@"))
	if normExp == "" {
		return true, "unconfigured"
	}
	if normDet != "" {
		return normDet == normExp, "local_extension"
	}
	if xState == "idle" {
		return true, "cloud_apify"
	}
	return false, "unknown"
}

func (s *Server) handleSettings(w *Response, r *Request) {
	settings := map[string]any{}
	if b, err := os.ReadFile(s.eng.SettingsPath); err == nil {
		if len(strings.TrimSpace(string(b))) > 0 {
			if uerr := json.Unmarshal(b, &settings); uerr != nil {
				writeError(w, 500, "SETTINGS_CORRUPT", "Could not parse settings.json: "+uerr.Error(), nil)
				return
			}
		}
	} else if !os.IsNotExist(err) {
		// Fail closed on OneDrive/OS lock so PUT can never silently overwrite
		// existing credentials with an empty map.
		writeError(w, 503, "SETTINGS_UNREADABLE", "Could not read settings.json: "+err.Error(), nil)
		return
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
	// Preserve stored credentials (top-level AND nested llm.layers.*) when the
	// client sends the redacted form returned by GET ("" or "***") or omits them.
	restoreRedactedSecrets := func(existingMap, updMap map[string]any) {
		for k, ev := range existingMap {
			if !isSensitiveSettingKey(k) {
				continue
			}
			stored, ok := ev.(string)
			if !ok || strings.TrimSpace(stored) == "" {
				continue
			}
			cur, _ := updMap[k].(string)
			if strings.TrimSpace(cur) == "" || cur == "***" {
				updMap[k] = stored
			}
		}
		for _, k := range []string{"api_key", "fallback_api_key"} {
			cur, _ := updMap[k].(string)
			if strings.TrimSpace(cur) == "" || cur == "***" {
				if stored, ok := existingMap[k].(string); ok && stored != "" {
					updMap[k] = stored
				} else {
					delete(updMap, k)
				}
			}
		}
	}
	if existingLLM, ok := settings["llm"].(map[string]any); ok {
		if updLLM, ok := upd["llm"].(map[string]any); ok {
			restoreRedactedSecrets(existingLLM, updLLM)
			if exLayers, ok := existingLLM["layers"].(map[string]any); ok {
				if upLayers, ok := updLLM["layers"].(map[string]any); ok {
					for layerName, exLV := range exLayers {
						exLM, ok1 := exLV.(map[string]any)
						upLM, ok2 := upLayers[layerName].(map[string]any)
						if ok1 && ok2 {
							restoreRedactedSecrets(exLM, upLM)
						}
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
	}
	for k, v := range upd {
		if k != "author_weights" {
			settings[k] = v
		}
	}
	// Wave 104 (Area C P2): atomically persist settings.json BEFORE mutating SQLite
	// so a disk/rename failure never leaves SQLite and settings.json out of sync.
	b, merr := json.MarshalIndent(settings, "", "  ")
	if merr != nil {
		writeError(w, 500, "SETTINGS_ENCODE_FAILED", merr.Error(), nil)
		return
	}
	prevBytes, prevErr := os.ReadFile(s.eng.SettingsPath)
	tmp := s.eng.SettingsPath + ".tmp"
	if werr := writeFileSync(tmp, b, 0o644); werr != nil {
		writeError(w, 500, "SETTINGS_WRITE_FAILED", "Could not write settings.json.tmp: "+werr.Error(), nil)
		return
	}
	if _, berr := s.eng.DB.ExecArgs("BEGIN IMMEDIATE"); berr != nil {
		_ = os.Remove(tmp)
		writeError(w, 500, "SETTINGS_DB_WRITE_FAILED", "Could not begin SQLite settings transaction: "+berr.Error(), nil)
		return
	}
	dbCommitted := false
	defer func() {
		if !dbCommitted {
			_, _ = s.eng.DB.ExecArgs("ROLLBACK")
			_ = os.Remove(tmp)
		}
	}()
	if _, ok := upd["author_weights"]; ok {
		enc, err := json.Marshal(settings["author_weights"])
		if err != nil {
			writeError(w, 500, "SETTINGS_ENCODE_FAILED", "Could not encode author_weights: "+err.Error(), nil)
			return
		}
		if _, dberr := s.eng.DB.ExecArgs("INSERT OR REPLACE INTO settings VALUES ('author_weights', ?)", string(enc)); dberr != nil {
			writeError(w, 500, "SETTINGS_DB_WRITE_FAILED", "Could not persist author_weights to SQLite: "+dberr.Error(), nil)
			return
		}
	}
	for k, v := range upd {
		if k != "author_weights" {
			enc, err := json.Marshal(v)
			if err != nil {
				writeError(w, 500, "SETTINGS_ENCODE_FAILED", "Could not encode setting "+k+": "+err.Error(), nil)
				return
			}
			if _, dberr := s.eng.DB.ExecArgs("INSERT OR REPLACE INTO settings VALUES (?, ?)", k, string(enc)); dberr != nil {
				writeError(w, 500, "SETTINGS_DB_WRITE_FAILED", "Could not persist setting "+k+" to SQLite: "+dberr.Error(), nil)
				return
			}
		}
	}
	if rerr := os.Rename(tmp, s.eng.SettingsPath); rerr != nil {
		writeError(w, 500, "SETTINGS_WRITE_FAILED", "Could not atomically replace settings.json: "+rerr.Error(), nil)
		return
	}
	if _, cerr := s.eng.DB.ExecArgs("COMMIT"); cerr != nil {
		var restoreErr error
		if prevErr == nil {
			restoreTmp := s.eng.SettingsPath + ".restore.tmp"
			if werr := writeFileSync(restoreTmp, prevBytes, 0o644); werr != nil {
				restoreErr = werr
			} else if rerr := os.Rename(restoreTmp, s.eng.SettingsPath); rerr != nil {
				restoreErr = rerr
				_ = os.Remove(restoreTmp)
			}
		} else if os.IsNotExist(prevErr) {
			restoreErr = os.Remove(s.eng.SettingsPath)
		} else {
			restoreErr = prevErr
		}
		msg := "Could not commit SQLite settings transaction: " + cerr.Error()
		if restoreErr != nil {
			msg += " (settings.json rollback warning: " + restoreErr.Error() + ")"
		}
		writeError(w, 500, "SETTINGS_DB_WRITE_FAILED", msg, nil)
		return
	}
	dbCommitted = true
	writeSuccess(w, sanitizeSettingsForResponse(settings))
}

func writeFileSync(path string, data []byte, perm os.FileMode) error {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, perm)
	if err != nil {
		return err
	}
	if _, err := f.Write(data); err != nil {
		_ = f.Close()
		return err
	}
	if err := f.Sync(); err != nil {
		_ = f.Close()
		return err
	}
	return f.Close()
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

// ensureWatchlistSchema upgrades the legacy single-column watchlist table
// (handle TEXT PRIMARY KEY) with a last_seen_at column for authoritative sync.
func ensureWatchlistSchema(db *sqlite.DB) {
	if db == nil {
		return
	}
	_, _ = db.ExecArgs(`CREATE TABLE IF NOT EXISTS watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`)
	hasLastSeen := false
	_ = db.Query("PRAGMA table_info(watchlist)", func(st *sqlite.Stmt) error {
		if st.ColumnText(1) == "last_seen_at" {
			hasLastSeen = true
		}
		return nil
	})
	if !hasLastSeen {
		_, _ = db.ExecArgs(`ALTER TABLE watchlist ADD COLUMN last_seen_at TEXT`)
	}
}

var (
	triggerWatchlistCloudSync = defaultTriggerWatchlistCloudSync
	httpNow                   = time.Now
)

const watchlistBulkPruneMinWindow = 30 * time.Minute

func recordWatchlistCloudSyncError(dataDir string, errMsg string) {
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	sdb, err := sqlite.Open(dbPath, false)
	if err != nil {
		return
	}
	defer sdb.Close()
	_ = sdb.Exec("PRAGMA busy_timeout=5000")
	nowISO := httpNow().UTC().Format(time.RFC3339)
	rid := "watchlist_sync_" + httpNow().UTC().Format("20060102_150405")
	var existID int64
	_ = sdb.Query(`SELECT id FROM errors WHERE source='system:watchlist' AND code='WATCHLIST_CLOUD_SYNC_FAILED' AND COALESCE(resolved,0)=0 ORDER BY id DESC LIMIT 1`,
		func(st *sqlite.Stmt) error { existID = st.ColumnInt64(0); return nil })
	if existID > 0 {
		_, _ = sdb.ExecArgs(`UPDATE errors SET run_id=?, message=?, last_seen_at=?, occurrences=COALESCE(occurrences,1)+1, stale=0 WHERE id=?`,
			rid, errMsg, nowISO, existID)
		return
	}
	_, _ = sdb.ExecArgs(
		`INSERT INTO errors(run_id, source, facet, code, message, item_id, resolved, retryable, first_seen_at, last_seen_at, occurrences, stale) VALUES (?, 'system:watchlist', 'x', 'WATCHLIST_CLOUD_SYNC_FAILED', ?, 'cloud-x-feed:watchlist.json', 0, 1, ?, ?, 1, 0)`,
		rid, errMsg, nowISO, nowISO)
}

func resolveWatchlistCloudSyncError(dataDir string) {
	dbPath := filepath.Join(dataDir, "ti.sqlite")
	sdb, err := sqlite.Open(dbPath, false)
	if err != nil {
		return
	}
	defer sdb.Close()
	_ = sdb.Exec("PRAGMA busy_timeout=5000")
	_, _ = sdb.ExecArgs(`UPDATE errors SET resolved=1 WHERE source='system:watchlist' AND code='WATCHLIST_CLOUD_SYNC_FAILED' AND COALESCE(resolved,0)=0`)
}

func defaultTriggerWatchlistCloudSync(dataDir string) {
	if flag.Lookup("test.v") != nil || os.Getenv("TI_DISABLE_CLOUD_WATCHLIST_SYNC") == "1" {
		return
	}
	repoRoot := filepath.Dir(filepath.Clean(dataDir))
	scriptPath := filepath.Join(repoRoot, "scripts", "sync_watchlist_cloud.ps1")
	if st, err := os.Stat(scriptPath); err != nil || st.IsDir() {
		return
	}
	go func(psPath, root, dDir string) {
		cmd := exec.Command("powershell.exe",
			"-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
			"-ExecutionPolicy", "Bypass",
			"-File", psPath,
			"-RepoRoot", root,
			"-Branch", "cloud-x-feed",
			"-RemoteConfigRelPath", "watchlist.json",
		)
		cmd.Dir = root
		cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: 0x08000000, HideWindow: true}
		out, err := cmd.CombinedOutput()
		if err != nil {
			msg := strings.TrimSpace(string(out))
			if len(msg) > 400 {
				msg = msg[:400]
			}
			errLine := fmt.Sprintf("%v: %s", err, msg)
			fmt.Fprintf(os.Stderr, "ERROR sync_watchlist_cloud failed: %v output=%q\n", err, msg)
			httpLogf("WATCHLIST_CLOUD_SYNC_FAILED err=%v output=%q", err, msg)
			recordWatchlistCloudSyncError(dDir, errLine)
		} else {
			resolveWatchlistCloudSyncError(dDir)
		}
	}(scriptPath, repoRoot, dataDir)
}

// handleWatchlist: GET returns the tracked set; POST is an AUTHORITATIVE sync
// of the current device_follow timeline-author set. Handles absent from a
// non-empty payload are dropped (notifications turned OFF), each present
// handle gets last_seen_at=now. An empty payload is rejected outright so a
// failed/partial capture can never wipe the watchlist. The clean sorted set
// is persisted to data/x_watchlist.json and, when resolvable, the repo's
// config/x_watchlist.json (the file Tier-1 cloud polling reads).
func (s *Server) handleWatchlist(w *Response, r *Request) {
	wlPath := filepath.Join(s.eng.DataDir, "x_watchlist.json")
	loadList := func() []string {
		var out []string
		_ = s.eng.DB.Query("SELECT handle FROM watchlist ORDER BY handle", func(st *sqlite.Stmt) error {
			out = append(out, st.ColumnText(0))
			return nil
		})
		if out == nil {
			out = []string{}
		}
		return out
	}
	if r.Method == httpMethodPost {
		var body struct {
			Handles            []string `json:"handles"`
			Force              bool     `json:"force"`
			ConfirmBulkPrune   bool     `json:"confirm_bulk_prune"`
			Mode               string   `json:"mode"`
			CompletePagination bool     `json:"complete_pagination"`
			TotalFollowing     int      `json:"total_following"`
			Source             string   `json:"source"`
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
			}
		}
		if len(clean) == 0 {
			writeError(w, 400, "EMPTY_WATCHLIST", "empty watchlist payload rejected: an authoritative sync must carry at least one handle", nil)
			return
		}
		sort.Strings(clean)
		ensureWatchlistSchema(s.eng.DB)
		nowUTC := httpNow().UTC()
		nowISO := nowUTC.Format(time.RFC3339)
		beforeList := loadList()
		before := len(beforeList)
		beforeSet := make(map[string]bool, before)
		for _, h := range beforeList {
			nh := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(h), "@")))
			if nh != "" {
				beforeSet[nh] = true
			}
		}

		reqMode := strings.ToLower(strings.TrimSpace(body.Mode))
		reqSource := strings.ToLower(strings.TrimSpace(body.Source))
		// D-121: x_friends_notifications_sync requires complete_pagination or force for authoritative drops.
		incompletePagination := reqSource == "x_friends_notifications_sync" && !body.CompletePagination && !body.Force
		authoritativePagination := reqSource == "x_friends_notifications_sync" && body.CompletePagination
		mergeOnly := reqMode == "merge" || incompletePagination || (!body.Force && reqMode != "authoritative" && !authoritativePagination && len(clean) < before)
		effectiveMode := "authoritative"
		if mergeOnly {
			effectiveMode = "merge"
		}

		// Wave 32 / Wave 61 / Wave 69 shrinkage guard with consecutive-scan confirmation:
		// for explicit mode:"authoritative" (or complete_pagination notifications sync)
		// calls that drop >=5 handles or >20% (of >=10), require either force:true,
		// confirm_bulk_prune:true, or two consecutive identical scans before applying drops.
		shrinkGuarded := false
		droppedPrevented := 0
		retryAfterMinutes := 0
		shrinkGuardMsg := ""
		pendingPrunePath := filepath.Join(s.eng.DataDir, "watchlist_pending_prune.json")
		cleanSig := strings.Join(clean, ",")
		if !mergeOnly && (reqMode == "authoritative" || authoritativePagination) && before > 0 {
			droppedCount := 0
			for _, h := range beforeList {
				nh := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(h), "@")))
				if nh != "" && !seen[nh] {
					droppedCount++
				}
			}
			wouldBulkPrune := droppedCount >= 5 || (before >= 10 && float64(droppedCount)/float64(before) > 0.20)
			if wouldBulkPrune {
				confirmed := body.Force || body.ConfirmBulkPrune
				preservePending := false
				if !confirmed {
					if pb, perr := os.ReadFile(pendingPrunePath); perr == nil {
						var prev struct {
							Sig        string `json:"sig"`
							RecordedAt string `json:"recorded_at"`
						}
						if json.Unmarshal(pb, &prev) == nil && prev.Sig == cleanSig && cleanSig != "" {
							if recAt, terr := time.Parse(time.RFC3339, strings.TrimSpace(prev.RecordedAt)); terr == nil {
								elapsed := nowUTC.Sub(recAt)
								if elapsed >= watchlistBulkPruneMinWindow {
									confirmed = true
								} else {
									preservePending = true
									rem := watchlistBulkPruneMinWindow - elapsed
									retryAfterMinutes = int(math.Ceil(rem.Minutes()))
									if retryAfterMinutes < 1 {
										retryAfterMinutes = 1
									}
								}
							}
						}
					}
				}
				if confirmed {
					_ = os.Remove(pendingPrunePath)
				} else {
					shrinkGuarded = true
					droppedPrevented = droppedCount
					effectiveMode = "merge"
					if retryAfterMinutes == 0 {
						retryAfterMinutes = int(watchlistBulkPruneMinWindow / time.Minute)
					}
					shrinkGuardMsg = fmt.Sprintf("Bulk prune guarded (%d of %d handles); retry after %d minute(s) or pass confirm_bulk_prune=true.", droppedCount, before, retryAfterMinutes)
					if !preservePending {
						if pb, merr := json.Marshal(map[string]any{"sig": cleanSig, "recorded_at": nowISO}); merr == nil {
							_ = os.WriteFile(pendingPrunePath, pb, 0o644)
						}
					}
					fmt.Fprintf(os.Stderr, "WARNING watchlist shrink guarded: incoming %d handles would drop %d of %d existing (retry_after_minutes=%d or confirm_bulk_prune); merge-only sync applied\n", len(clean), droppedCount, before, retryAfterMinutes)
					httpLogf("%s WATCHLIST_SHRINK_GUARDED before=%d incoming=%d dropped_prevented=%d retry_after_minutes=%d", nowISO, before, len(clean), droppedCount, retryAfterMinutes)
				}
			} else {
				_ = os.Remove(pendingPrunePath)
			}
		} else {
			_ = os.Remove(pendingPrunePath)
		}
		for _, h := range clean {
			_, _ = s.eng.DB.ExecArgs("INSERT OR REPLACE INTO watchlist(handle,last_seen_at) VALUES (?,?)", h, nowISO)
		}
		// Authoritative drop: anything not in this payload was turned OFF (or
		// never a timeline author) and leaves the tracked set. Skipped when
		// merge-only or when the shrinkage guard fired.
		if !mergeOnly && !shrinkGuarded {
			ph := make([]string, len(clean))
			args := make([]any, len(clean))
			for i, h := range clean {
				ph[i] = "?"
				args[i] = h
			}
			_, _ = s.eng.DB.ExecArgs("DELETE FROM watchlist WHERE handle NOT IN ("+strings.Join(ph, ",")+")", args...)
		}
		handles := loadList()
		afterSet := make(map[string]bool, len(handles))
		for _, h := range handles {
			nh := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(h), "@")))
			if nh != "" {
				afterSet[nh] = true
			}
		}
		added := []string{}
		for h := range afterSet {
			if !beforeSet[h] {
				added = append(added, h)
			}
		}
		sort.Strings(added)
		removed := []string{}
		for h := range beforeSet {
			if !afterSet[h] {
				removed = append(removed, h)
			}
		}
		sort.Strings(removed)
		dropped := len(removed)
		if b, err := json.MarshalIndent(map[string]any{
			"generated_from": "ti-core handleWatchlist " + effectiveMode + " sync " + nowISO + " (device_follow timeline authors only)",
			"handles":        handles,
		}, "", "  "); err == nil {
			_ = os.WriteFile(wlPath, b, 0o644)
		}
		// D-121: asynchronously push changed watchlist to cloud-x-feed/watchlist.json (windowless, test-guarded).
		if (len(added) > 0 || len(removed) > 0) && triggerWatchlistCloudSync != nil {
			triggerWatchlistCloudSync(s.eng.DataDir)
		}
		writeSuccess(w, map[string]any{
			"handles":             handles,
			"total":               len(handles),
			"added":               added,
			"removed":             removed,
			"dropped":             dropped,
			"synced_at":           nowISO,
			"mode":                effectiveMode,
			"complete_pagination": body.CompletePagination,
			"total_following":     body.TotalFollowing,
			"shrink_guarded":      shrinkGuarded,
			"dropped_prevented":   droppedPrevented,
			"retry_after_minutes": retryAfterMinutes,
			"message":             shrinkGuardMsg,
		})
		return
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
	stats, err := s.eng.SyncCloud(body.FeedURL, body.FeedPath)
	if err == nil {
		if msg, _ := stats["error"].(string); strings.TrimSpace(msg) != "" {
			err = fmt.Errorf("%s", msg)
		}
	}
	if err != nil {
		writeError(w, 500, "CLOUD_SYNC_FAILED", err.Error(), stats)
		return
	}
	writeSuccess(w, stats)
}

const channelColsHTTP = "SELECT channel_id, COALESCE(author_id,''), COALESCE(handle,''), COALESCE(name,''), COALESCE(rss_url,''), " +
	"enabled, COALESCE(preferred_languages,'[\"en\"]'), include_shorts, include_live, include_archived_live, " +
	"COALESCE(status,'idle'), COALESCE(last_attempt_at,''), COALESCE(last_full_success_at,''), COALESCE(last_checked_at,''), " +
	"COALESCE(last_error,''), COALESCE(retry_attempts,0), COALESCE(retry_after,'') FROM youtube_channels"

func channelObjectFromStmt(st *sqlite.Stmt) map[string]any {
	var langs []string
	_ = json.Unmarshal([]byte(st.ColumnText(6)), &langs)
	if langs == nil {
		langs = []string{"en"}
	}
	cid := st.ColumnText(0)
	name := st.ColumnText(3)
	return map[string]any{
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
	}
}

func (s *Server) fetchChannelByID(cid string) (map[string]any, bool) {
	var out map[string]any
	_ = s.eng.DB.Query(channelColsHTTP+" WHERE channel_id=? LIMIT 1", func(st *sqlite.Stmt) error {
		out = channelObjectFromStmt(st)
		return nil
	}, cid)
	return out, out != nil
}

func (s *Server) handleChannels(w *Response, r *Request) {
	if r.Method == httpMethodPost {
		s.handleChannelCreate(w, r)
		return
	}
	list := make([]map[string]any, 0)
	_ = s.eng.DB.Query(channelColsHTTP+" ORDER BY name", func(st *sqlite.Stmt) error {
		list = append(list, channelObjectFromStmt(st))
		return nil
	})
	writeSuccess(w, list)
}

// handleChannelCreate implements POST /v1/channels: upsert by channel_id from
// the request body (extension addChannel shape), 201 on create / 200 on update.
func (s *Server) handleChannelCreate(w *Response, r *Request) {
	var body struct {
		ChannelID          string   `json:"channel_id"`
		ID                 string   `json:"id"`
		Name               string   `json:"name"`
		Title              string   `json:"title"`
		Handle             string   `json:"handle"`
		RSSURL             string   `json:"rss_url"`
		PreferredLanguages []string `json:"preferred_languages"`
		Enabled            *bool    `json:"enabled"`
	}
	if err := json.Unmarshal(r.Body, &body); err != nil {
		writeError(w, 400, "INVALID_JSON", "Malformed JSON body: "+err.Error(), nil)
		return
	}
	cid := strings.TrimSpace(firstNonEmpty(body.ChannelID, body.ID))
	if cid == "" {
		writeError(w, 400, "INVALID_CHANNEL_ID", "channel_id is required.", nil)
		return
	}
	_, existed := s.fetchChannelByID(cid)
	name := strings.TrimSpace(firstNonEmpty(body.Name, body.Title))
	handle := strings.TrimSpace(body.Handle)
	rssURL := strings.TrimSpace(body.RSSURL)
	if rssURL == "" {
		rssURL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + cid
	}
	langs := body.PreferredLanguages
	if len(langs) == 0 {
		langs = []string{"en"}
	}
	langsJSON, _ := json.Marshal(langs)
	enabled := int64(1)
	if body.Enabled != nil && !*body.Enabled {
		enabled = 0
	}
	var handleArg, nameArg any
	if handle != "" {
		handleArg = handle
	}
	if name != "" {
		nameArg = name
	}
	_, err := s.eng.DB.ExecArgs(
		`INSERT INTO youtube_channels(channel_id,author_id,handle,name,rss_url,enabled,preferred_languages,include_shorts,include_live,include_archived_live,status)
		 VALUES (?,?,?,?,?,?,?,1,1,1,'idle')
		 ON CONFLICT(channel_id) DO UPDATE SET
		   handle=COALESCE(NULLIF(EXCLUDED.handle,''), youtube_channels.handle),
		   name=COALESCE(NULLIF(EXCLUDED.name,''), youtube_channels.name),
		   rss_url=EXCLUDED.rss_url,
		   enabled=EXCLUDED.enabled,
		   preferred_languages=EXCLUDED.preferred_languages`,
		cid, nil, handleArg, nameArg, rssURL, enabled, string(langsJSON))
	if err != nil {
		writeError(w, 500, "CHANNEL_CREATE_FAILED", err.Error(), nil)
		return
	}
	obj, ok := s.fetchChannelByID(cid)
	if !ok {
		writeError(w, 500, "CHANNEL_CREATE_FAILED", "Channel written but could not be read back.", nil)
		return
	}
	status := 200
	if !existed {
		status = 201
	}
	writeJSON(w, status, map[string]any{"ok": true, "data": obj})
}

// handleChannelByID implements GET/PATCH/DELETE /v1/channels/{id}.
func (s *Server) handleChannelByID(w *Response, r *Request) {
	cid := strings.TrimSpace(strings.TrimPrefix(r.Path, "/v1/channels/"))
	cid = strings.TrimSuffix(cid, "/")
	if cid == "" || strings.Contains(cid, "/") {
		writeError(w, 404, "CHANNEL_NOT_FOUND", "Channel not found.", nil)
		return
	}
	switch r.Method {
	case httpMethodGet:
		obj, ok := s.fetchChannelByID(cid)
		if !ok {
			writeError(w, 404, "CHANNEL_NOT_FOUND", fmt.Sprintf("Channel '%s' not found.", cid), nil)
			return
		}
		writeSuccess(w, obj)
	case "PATCH":
		s.handleChannelPatch(w, r, cid)
	case "DELETE":
		n, err := s.eng.DB.ExecArgs("DELETE FROM youtube_channels WHERE channel_id=?", cid)
		if err != nil {
			writeError(w, 500, "CHANNEL_DELETE_FAILED", err.Error(), nil)
			return
		}
		if n == 0 {
			writeError(w, 404, "CHANNEL_NOT_FOUND", fmt.Sprintf("Channel '%s' not found.", cid), nil)
			return
		}
		writeSuccess(w, map[string]any{"success": true, "channel_id": cid})
	default:
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET, PATCH, or DELETE.", nil)
	}
}

func (s *Server) handleChannelPatch(w *Response, r *Request, cid string) {
	if _, ok := s.fetchChannelByID(cid); !ok {
		writeError(w, 404, "CHANNEL_NOT_FOUND", fmt.Sprintf("Channel '%s' not found.", cid), nil)
		return
	}
	var body struct {
		Enabled             *bool    `json:"enabled"`
		Name                *string  `json:"name"`
		Title               *string  `json:"title"`
		Handle              *string  `json:"handle"`
		RSSURL              *string  `json:"rss_url"`
		PreferredLanguages  []string `json:"preferred_languages"`
		IncludeShorts       *bool    `json:"include_shorts"`
		IncludeLive         *bool    `json:"include_live"`
		IncludeArchivedLive *bool    `json:"include_archived_live"`
	}
	if len(r.Body) > 0 {
		if err := json.Unmarshal(r.Body, &body); err != nil {
			writeError(w, 400, "INVALID_JSON", "Malformed JSON body: "+err.Error(), nil)
			return
		}
	}
	var sets []string
	var args []any
	boolInt := func(b *bool) int64 {
		if b != nil && *b {
			return 1
		}
		return 0
	}
	if body.Enabled != nil {
		sets = append(sets, "enabled=?")
		args = append(args, boolInt(body.Enabled))
	}
	name := body.Name
	if name == nil {
		name = body.Title
	}
	if name != nil {
		sets = append(sets, "name=?")
		args = append(args, strings.TrimSpace(*name))
	}
	if body.Handle != nil {
		sets = append(sets, "handle=?")
		args = append(args, nullableStrHTTP(strings.TrimSpace(*body.Handle)))
	}
	if body.RSSURL != nil {
		sets = append(sets, "rss_url=?")
		args = append(args, strings.TrimSpace(*body.RSSURL))
	}
	if body.PreferredLanguages != nil {
		enc, _ := json.Marshal(body.PreferredLanguages)
		sets = append(sets, "preferred_languages=?")
		args = append(args, string(enc))
	}
	if body.IncludeShorts != nil {
		sets = append(sets, "include_shorts=?")
		args = append(args, boolInt(body.IncludeShorts))
	}
	if body.IncludeLive != nil {
		sets = append(sets, "include_live=?")
		args = append(args, boolInt(body.IncludeLive))
	}
	if body.IncludeArchivedLive != nil {
		sets = append(sets, "include_archived_live=?")
		args = append(args, boolInt(body.IncludeArchivedLive))
	}
	if len(sets) > 0 {
		args = append(args, cid)
		if _, err := s.eng.DB.ExecArgs("UPDATE youtube_channels SET "+strings.Join(sets, ", ")+" WHERE channel_id=?", args...); err != nil {
			writeError(w, 500, "CHANNEL_UPDATE_FAILED", err.Error(), nil)
			return
		}
	}
	obj, _ := s.fetchChannelByID(cid)
	writeSuccess(w, obj)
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
	incRaw := strings.ToLower(strings.TrimSpace(r.Query.Get("include_stale")))
	includeStale := incRaw == "true" || incRaw == "1" || incRaw == "yes"
	srcFilter := strings.TrimSpace(r.Query.Get("source"))
	facetFilter := strings.ToLower(strings.TrimSpace(r.Query.Get("facet")))
	unresRaw := strings.ToLower(strings.TrimSpace(r.Query.Get("unresolved_only")))
	unresolvedOnly := unresRaw == "true" || unresRaw == "1" || unresRaw == "yes"
	var totalAll, actionableTotal, staleTotal, historicalTotal int64
	_ = s.eng.DB.Query("SELECT COUNT(*), SUM(CASE WHEN COALESCE(stale,0)=0 AND COALESCE(resolved,0)=0 THEN 1 ELSE 0 END), SUM(CASE WHEN COALESCE(stale,0)=1 THEN 1 ELSE 0 END), SUM(CASE WHEN COALESCE(resolved,0)=1 OR COALESCE(stale,0)=1 THEN 1 ELSE 0 END) FROM errors", func(st *sqlite.Stmt) error {
		totalAll, actionableTotal, staleTotal, historicalTotal = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2), st.ColumnInt64(3)
		return nil
	})
	var conds []string
	var qArgs []any
	if !includeStale {
		conds = append(conds, "COALESCE(stale,0)=0 AND COALESCE(resolved,0)=0")
	} else if unresolvedOnly {
		conds = append(conds, "COALESCE(resolved,0)=0")
	}
	if srcFilter != "" {
		conds = append(conds, "COALESCE(source,'')=?")
		qArgs = append(qArgs, srcFilter)
	}
	if facetFilter != "" {
		conds = append(conds, "LOWER(COALESCE(NULLIF(facet,''), CASE WHEN COALESCE(source,'') LIKE 'system:%' THEN substr(source, 8) ELSE COALESCE(source,'') END))=?")
		qArgs = append(qArgs, facetFilter)
	}
	whereSQL := ""
	if len(conds) > 0 {
		whereSQL = "WHERE " + strings.Join(conds, " AND ")
	}
	filteredTotal := actionableTotal
	if includeStale && len(conds) == 0 {
		filteredTotal = totalAll
	} else if srcFilter != "" || facetFilter != "" || (includeStale && unresolvedOnly) {
		_ = s.eng.DB.Query("SELECT COUNT(*) FROM errors "+whereSQL, func(st *sqlite.Stmt) error {
			filteredTotal = st.ColumnInt64(0)
			return nil
		}, qArgs...)
	}
	listArgs := append(append([]any{}, qArgs...), lim, off)
	var items []map[string]any
	_ = s.eng.DB.Query("SELECT run_id, COALESCE(source,''), COALESCE(facet,''), code, COALESCE(message,''), COALESCE(item_id,''), COALESCE(item_url,''), resolved, COALESCE(action,''), retryable, COALESCE(first_seen_at,''), COALESCE(last_seen_at,''), occurrences, stale FROM errors "+whereSQL+" ORDER BY resolved ASC, stale ASC, last_seen_at DESC, id DESC LIMIT ? OFFSET ?",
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
		}, listArgs...)
	if items == nil {
		items = []map[string]any{}
	}
	writeSuccess(w, map[string]any{
		"items":            items,
		"limit":            lim,
		"offset":           off,
		"total":            filteredTotal,
		"total_all":        totalAll,
		"filtered":         srcFilter != "" || facetFilter != "" || unresolvedOnly,
		"include_stale":    includeStale,
		"stale_total":      staleTotal,
		"total_stale":      staleTotal,
		"total_historical": historicalTotal,
		"has_more":         int64(off+len(items)) < filteredTotal,
	})
}

func (s *Server) handleMediaX(w *Response, r *Request) {
	name := filepath.Base(strings.TrimPrefix(r.Path, "/v1/media/x/"))
	if name == "" || name == "." || name == "/" || strings.Contains(name, "..") {
		writeError(w, 400, "INVALID_MEDIA", "Invalid media filename", nil)
		return
	}
	fullPath := filepath.Join(s.eng.DataDir, "media", "x", name)
	info, serr := os.Stat(fullPath)
	if serr != nil {
		writeError(w, 404, "NOT_FOUND", "Media file not found", nil)
		return
	}
	etag := fmt.Sprintf(`"%x-%x"`, info.Size(), info.ModTime().UnixNano())
	w.SetHeader("ETag", etag)
	w.SetHeader("Cache-Control", "public, max-age=86400")
	if inm := strings.TrimSpace(r.Header["if-none-match"]); inm != "" && inm == etag {
		w.WriteStatus(304)
		return
	}
	raw, err := os.ReadFile(fullPath)
	if err != nil {
		writeError(w, 404, "NOT_FOUND", "Media file not found", nil)
		return
	}
	ct := "image/jpeg"
	switch strings.ToLower(filepath.Ext(name)) {
	case ".png":
		ct = "image/png"
	case ".webp":
		ct = "image/webp"
	case ".gif":
		ct = "image/gif"
	}
	w.SetHeader("Content-Type", ct)
	w.SetHeader("Cache-Control", "public, max-age=86400")
	w.WriteStatus(200)
	_, _ = w.Write(raw)
}

func nullableStrHTTP(s string) any {
	if s == "" {
		return nil
	}
	return s
}

var statusIdxOnce sync.Once

func (s *Server) ensureStatusIndexes() {
	statusIdxOnce.Do(func() {
		if s == nil || s.eng == nil || s.eng.DB == nil {
			return
		}
		_ = s.eng.DB.Exec("CREATE INDEX IF NOT EXISTS idx_transcripts_status_meta ON transcripts(box_valid, content_state, video_id, fetched_at)")
		_ = s.eng.DB.Exec("CREATE INDEX IF NOT EXISTS idx_tweets_collected ON tweets(collected_at DESC)")
		_ = s.eng.DB.Exec("CREATE INDEX IF NOT EXISTS idx_tweets_llm_state ON tweets(ai_class, ai_done_at, author_handle)")
		_ = s.eng.DB.Exec("CREATE INDEX IF NOT EXISTS idx_videos_chan_dur ON videos(channel_id, duration_ms)")
	})
}

func deriveSourceState(source string, activeRuns []any) string {
	for _, r := range activeRuns {
		if rm, ok := r.(map[string]any); ok {
			src, _ := rm["source"].(string)
			if src == source || src == "all" {
				if st, _ := rm["status"].(string); st != "" {
					return st
				}
				return "running"
			}
		}
	}
	return "idle"
}

// isAllowedLoopbackOrigin strictly validates exact loopback hosts (127.0.0.1,
// localhost, [::1]) on the loopback ports 3010/3011. It rejects
// chrome-extension:// origins and prefix-bypass origins such as
// http://127.0.0.1.evil.example.
func isAllowedLoopbackOrigin(origin string) bool {
	o := strings.ToLower(strings.TrimSpace(origin))
	if o == "" {
		return false
	}
	if !strings.HasPrefix(o, "http://") {
		return false
	}
	hostPort := strings.TrimPrefix(o, "http://")
	if hostPort == "" || strings.ContainsAny(hostPort, "/?#@ \t\r\n") {
		return false
	}
	var host, port string
	if strings.HasPrefix(hostPort, "[") {
		closeIdx := strings.IndexByte(hostPort, ']')
		if closeIdx < 0 {
			return false
		}
		host = hostPort[1:closeIdx]
		rest := hostPort[closeIdx+1:]
		if rest != "" {
			if !strings.HasPrefix(rest, ":") {
				return false
			}
			port = rest[1:]
		}
	} else if colon := strings.LastIndexByte(hostPort, ':'); colon >= 0 {
		host = hostPort[:colon]
		port = hostPort[colon+1:]
	} else {
		host = hostPort
	}
	if host != "127.0.0.1" && host != "localhost" && host != "::1" {
		return false
	}
	return port == "3010" || port == "3011"
}
