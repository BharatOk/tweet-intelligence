//go:build !ti_mcp

package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"

	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/llm"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
	"tweet-intelligence/internal/youtube"
)

var (
	kernel32DLL        = syscall.NewLazyDLL("kernel32.dll")
	procGetDiskFreeExW = kernel32DLL.NewProc("GetDiskFreeSpaceExW")
	runSeq             atomic.Uint64
)

func diskFreeBytes(dir string) int64 {
	p, err := syscall.UTF16PtrFromString(dir)
	if err != nil {
		return 0
	}
	var freeBytes uint64
	r, _, _ := procGetDiskFreeExW.Call(uintptr(unsafe.Pointer(p)), uintptr(unsafe.Pointer(&freeBytes)), 0, 0)
	if r == 0 {
		return 0
	}
	return int64(freeBytes)
}

func nextRunID() string {
	n := runSeq.Add(1)
	now := time.Now().UTC()
	hexSuffix := fmt.Sprintf("%06x", (uint64(now.UnixNano())^n)&0xffffff)
	return fmt.Sprintf("run_%s_%s", now.Format("20060102_150405"), hexSuffix)
}

func (s *Server) fetchRunByID(runID string) (map[string]any, bool) {
	var out map[string]any
	_ = s.eng.DB.Query(
		"SELECT run_id, COALESCE(source,'x'), COALESCE(trigger,'manual'), COALESCE(relevant_date,''), COALESCE(status,'running'), "+
			"COALESCE(started_at,''), COALESCE(finished_at,''), COALESCE(coverage,'{}'), COALESCE(errors,'[]'), COALESCE(counts,'{}'), "+
			"COALESCE(stop_reason,''), COALESCE(retry_after,'') FROM runs WHERE run_id=? LIMIT 1",
		func(st *sqlite.Stmt) error {
			cov := map[string]any{}
			_ = json.Unmarshal([]byte(st.ColumnText(7)), &cov)
			errs := []any{}
			_ = json.Unmarshal([]byte(st.ColumnText(8)), &errs)
			counts := map[string]any{}
			_ = json.Unmarshal([]byte(st.ColumnText(9)), &counts)
			out = map[string]any{
				"run_id":        st.ColumnText(0),
				"source":        st.ColumnText(1),
				"trigger":       st.ColumnText(2),
				"relevant_date": st.ColumnText(3),
				"status":        st.ColumnText(4),
				"started_at":    st.ColumnText(5),
				"finished_at":   nullableStrHTTP(st.ColumnText(6)),
				"coverage":      cov,
				"errors":        errs,
				"counts":        counts,
				"stop_reason":   nullableStrHTTP(st.ColumnText(10)),
				"retry_after":   nullableStrHTTP(st.ColumnText(11)),
			}
			return nil
		}, runID)
	return out, out != nil
}

func (s *Server) handleSetupCheck(w *Response, r *Request) {
	key := "__setup_check"
	val := fmt.Sprintf(`{"checked_at":%q}`, time.Now().UTC().Format(time.RFC3339))
	if _, err := s.eng.DB.ExecArgs("INSERT OR REPLACE INTO settings VALUES (?, ?)", key, val); err != nil {
		writeError(w, 500, "DB_CHECK_FAILED", err.Error(), nil)
		return
	}
	var readBack string
	_ = s.eng.DB.Query("SELECT value_json FROM settings WHERE key=? LIMIT 1", func(st *sqlite.Stmt) error {
		readBack = st.ColumnText(0)
		return nil
	}, key)
	_, err := s.eng.DB.ExecArgs("DELETE FROM settings WHERE key=?", key)
	writeSuccess(w, map[string]any{
		"database_write_read": readBack != "",
		"test_row_removed":    err == nil,
	})
}

func (s *Server) handleRuns(w *Response, r *Request) {
	if r.Method == httpMethodPost {
		s.handleStartRun(w, r)
		return
	}
	lim := 50
	if l := r.Query.Get("limit"); l != "" {
		if v, err := strconv.Atoi(l); err == nil && v > 0 && v <= 500 {
			lim = v
		}
	}
	var runs []map[string]any
	_ = s.eng.DB.Query(
		"SELECT run_id, COALESCE(source,''), COALESCE(trigger,''), COALESCE(relevant_date,''), COALESCE(status,''), "+
			"COALESCE(started_at,''), COALESCE(finished_at,''), COALESCE(counts,'{}'), COALESCE(errors,'[]'), COALESCE(stop_reason,'') "+
			"FROM runs ORDER BY started_at DESC LIMIT ?",
		func(st *sqlite.Stmt) error {
			var counts, errs any
			_ = json.Unmarshal([]byte(st.ColumnText(7)), &counts)
			_ = json.Unmarshal([]byte(st.ColumnText(8)), &errs)
			runs = append(runs, map[string]any{
				"run_id":        st.ColumnText(0),
				"source":        st.ColumnText(1),
				"trigger":       st.ColumnText(2),
				"relevant_date": st.ColumnText(3),
				"status":        st.ColumnText(4),
				"started_at":    st.ColumnText(5),
				"finished_at":   nullableStrHTTP(st.ColumnText(6)),
				"counts":        counts,
				"errors":        errs,
				"stop_reason":   nullableStrHTTP(st.ColumnText(9)),
			})
			return nil
		}, lim)
	if runs == nil {
		runs = []map[string]any{}
	}
	writeSuccess(w, map[string]any{"runs": runs, "total": len(runs)})
}

func (s *Server) handleStartRun(w *Response, r *Request) {
	var body struct {
		Scope   string `json:"scope"`
		Source  string `json:"source"`
		Trigger string `json:"trigger"`
		DateStr string `json:"date_str"`
	}
	if err := json.Unmarshal(r.Body, &body); err != nil {
		writeError(w, 400, "INVALID_JSON", "Malformed JSON body: "+err.Error(), nil)
		return
	}
	scope := strings.TrimSpace(body.Scope)
	if scope == "" {
		scope = strings.TrimSpace(body.Source)
	}
	if scope == "" {
		scope = "all"
	}
	if scope != "x" && scope != "youtube" && scope != "all" {
		writeError(w, 400, "INVALID_SCOPE", fmt.Sprintf("Invalid scope '%s'. Expected 'x', 'youtube', or 'all'.", scope), nil)
		return
	}
	trigger := strings.TrimSpace(body.Trigger)
	if trigger == "" {
		trigger = "scheduled"
	}
	if trigger != "manual" && trigger != "scheduled" && trigger != "resume" {
		writeError(w, 400, "INVALID_TRIGGER", fmt.Sprintf("Invalid trigger '%s'.", trigger), nil)
		return
	}

	// Wave 73: Reap stale >5m x/scheduled runs (saved=0) before conflict check.
	s.reapStaleScheduledXRuns()

	// Coalesce or reject active run conflict. A run with no heartbeat older
	// than 24h is immortal-stale (e.g. September paused rows): retire it to
	// cancelled instead of coalescing every new run into it forever.
	var activeID, activeStarted, activeSource string
	qSQL := "SELECT run_id, COALESCE(started_at,''), COALESCE(status,''), COALESCE(trigger,''), COALESCE(source,'x') FROM runs WHERE status IN ('running','paused')"
	var qArgs []any
	if scope != "all" {
		qSQL += " AND source IN (?, 'all')"
		qArgs = append(qArgs, scope)
	}
	qSQL += " ORDER BY started_at DESC LIMIT 1"
	_ = s.eng.DB.Query(qSQL, func(st *sqlite.Stmt) error {
		activeID = st.ColumnText(0)
		activeStarted = st.ColumnText(1)
		activeSource = st.ColumnText(4)
		return nil
	}, qArgs...)
	if activeID != "" && activeStarted != "" {
		if startedAt, perr := time.Parse(time.RFC3339Nano, activeStarted); perr == nil && time.Since(startedAt) > 24*time.Hour {
			nowStr := time.Now().UTC().Format(time.RFC3339)
			if n, uerr := s.eng.DB.ExecArgs("UPDATE runs SET status='cancelled', finished_at=?, stop_reason='stale_24h_no_heartbeat' WHERE run_id=? AND status IN ('running','paused')", nowStr, activeID); uerr == nil && n > 0 {
				_, _ = s.eng.DB.ExecArgs(
					`INSERT INTO errors(run_id,source,facet,code,message,item_id,resolved,action,retryable,first_seen_at,last_seen_at,occurrences,stale) VALUES (?,?,?,'STALE_24H_NO_HEARTBEAT','Auto-cancelled stale run (>24h without heartbeat).','',0,'Start a fresh run if needed.',1,?,?,1,0)`,
					activeID, activeSource, activeSource, nowStr, nowStr,
				)
			}
			activeID = ""
		}
	}

	if activeID != "" {
		if trigger == "scheduled" && scope == "x" {
			writeError(w, 409, "SCHEDULED_X_ACTIVE_RUN",
				fmt.Sprintf("The X automatic attempt is waiting for active run '%s' to finish.", activeID), nil)
			return
		}
		if runObj, ok := s.fetchRunByID(activeID); ok {
			writeSuccess(w, runObj)
			return
		}
	}

	now := time.Now().UTC()
	relDate := strings.TrimSpace(body.DateStr)
	if relDate == "" {
		relDate = now.Format("2006-01-02")
	}
	runID := nextRunID()
	initCounts := `{"saved":0,"failed":0,"records_processed":0}`
	_, err := s.eng.DB.ExecArgs(
		"INSERT INTO runs(run_id,source,trigger,relevant_date,status,started_at,finished_at,coverage,errors,counts,stop_reason,retry_after) VALUES (?,?,?,?,?, ?,NULL,'{}','[]',?,NULL,NULL)",
		runID, scope, trigger, relDate, "running", now.Format(time.RFC3339), initCounts,
	)
	if err != nil {
		writeError(w, 500, "RUN_CREATE_FAILED", err.Error(), nil)
		return
	}
	if runObj, ok := s.fetchRunByID(runID); ok {
		writeSuccess(w, runObj)
		return
	}
	writeError(w, 500, "RUN_CREATE_FAILED", "Run created but could not be read back.", nil)
}

func (s *Server) handleRunByID(w *Response, r *Request) {
	rest := strings.TrimPrefix(r.Path, "/v1/runs/")
	rest = strings.Trim(rest, "/")
	if rest == "" {
		s.handleRuns(w, r)
		return
	}
	runID, action, hasAction := strings.Cut(rest, "/")
	if !hasAction {
		runObj, ok := s.fetchRunByID(runID)
		if !ok {
			writeError(w, 404, "RUN_NOT_FOUND", fmt.Sprintf("Run '%s' not found.", runID), nil)
			return
		}
		writeSuccess(w, runObj)
		return
	}

	runObj, ok := s.fetchRunByID(runID)
	if !ok {
		writeError(w, 404, "RUN_NOT_FOUND", fmt.Sprintf("Run '%s' not found.", runID), nil)
		return
	}
	curStatus, _ := runObj["status"].(string)

	switch action {
	case "pause":
		if curStatus != "running" {
			writeError(w, 409, "RUN_NOT_ACTIVE", "Only a running run can be paused.", nil)
			return
		}
		nowStr := time.Now().UTC().Format(time.RFC3339)
		n, err := s.eng.DB.ExecArgs("UPDATE runs SET status='paused', paused_at=? WHERE run_id=? AND status IN ('running','paused')", nowStr, runID)
		if err != nil {
			writeError(w, 500, "PAUSE_FAILED", err.Error(), nil)
			return
		}
		if n == 0 {
			writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run transitioned to a terminal state before pause.", nil)
			return
		}
		updated, _ := s.fetchRunByID(runID)
		writeSuccess(w, updated)

	case "resume":
		if curStatus != "paused" && curStatus != "running" {
			writeError(w, 409, "RUN_NOT_ACTIVE", "Run cannot be resumed from status "+curStatus, nil)
			return
		}
		n, err := s.eng.DB.ExecArgs("UPDATE runs SET status='running', paused_at=NULL WHERE run_id=? AND status IN ('running','paused')", runID)
		if err != nil {
			writeError(w, 500, "RESUME_FAILED", err.Error(), nil)
			return
		}
		if n == 0 {
			writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run transitioned to a terminal state before resume.", nil)
			return
		}
		updated, _ := s.fetchRunByID(runID)
		writeSuccess(w, updated)

	case "cancel":
		if isTerminalRunStatus(curStatus) {
			writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run is already in terminal status "+curStatus, nil)
			return
		}
		nowStr := time.Now().UTC().Format(time.RFC3339)
		n, err := s.eng.DB.ExecArgs("UPDATE runs SET status='cancelled', finished_at=?, stop_reason='user_cancelled' WHERE run_id=? AND status IN ('running','paused')", nowStr, runID)
		if err != nil {
			writeError(w, 500, "CANCEL_FAILED", err.Error(), nil)
			return
		}
		if n == 0 {
			writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run transitioned to a terminal state before cancel.", nil)
			return
		}
		updated, _ := s.fetchRunByID(runID)
		writeSuccess(w, updated)

	case "x-network":
		var body struct {
			Waiting *bool `json:"waiting"`
		}
		if err := json.Unmarshal(r.Body, &body); err != nil || body.Waiting == nil {
			writeError(w, 400, "INVALID_NETWORK_STATE", "waiting must be a boolean.", nil)
			return
		}
		if curStatus != "running" && curStatus != "paused" {
			writeError(w, 409, "RUN_NOT_ACTIVE", "Network state requires a running X collector.", nil)
			return
		}
		cov, _ := runObj["coverage"].(map[string]any)
		if cov == nil {
			cov = map[string]any{}
		}
		cov["waiting_for_network"] = *body.Waiting
		covBytes, _ := json.Marshal(cov)
		_, _ = s.eng.DB.ExecArgs("UPDATE runs SET coverage=? WHERE run_id=?", string(covBytes), runID)
		writeSuccess(w, map[string]any{"run_id": runID, "waiting_for_network": *body.Waiting})

	case "capture-errors":
		var body struct {
			Code    string  `json:"code"`
			Message string  `json:"message"`
			ItemID  *string `json:"item_id"`
			URL     string  `json:"url"`
			ScrollY *int64  `json:"scroll_y"`
		}
		if err := json.Unmarshal(r.Body, &body); err != nil {
			writeError(w, 400, "INVALID_JSON", "Expected JSON.", nil)
			return
		}
		allowed := map[string]bool{
			"X_CAPTURE_FAILED": true, "X_BATCH_QUEUED": true, "X_BATCH_REJECTED": true,
			"X_SHOW_MORE_MISSED": true, "X_SHOW_THREAD_MISSED": true,
			"X_ARTICLE_EXPANSION_MISSED": true, "X_CAPTURE_WEIRD_ISSUE": true,
		}
		if !allowed[body.Code] || strings.TrimSpace(body.Message) == "" {
			writeError(w, 400, "INVALID_CAPTURE_ERROR", "Unsupported capture error or empty message.", nil)
			return
		}
		if curStatus != "running" && curStatus != "paused" {
			writeError(w, 409, "RUN_NOT_ACTIVE", "Capture errors require an active X run.", nil)
			return
		}
		nowStr := time.Now().UTC().Format(time.RFC3339)
		errEntry := map[string]any{
			"source": "x", "code": body.Code, "message": body.Message,
			"stage": "capture", "timestamp": nowStr, "resolved": false,
			"retryable": true, "action": "Review this capture failure and retry the X run.",
		}
		itemID := ""
		if body.ItemID != nil && *body.ItemID != "" {
			itemID = *body.ItemID
			errEntry["item_id"] = itemID
		}
		if body.URL != "" {
			errEntry["url"] = body.URL
		}
		if body.ScrollY != nil {
			errEntry["scroll_y"] = *body.ScrollY
		}
		errs, _ := runObj["errors"].([]any)
		dup := false
		for _, e := range errs {
			if em, ok := e.(map[string]any); ok {
				existingItemID, _ := em["item_id"].(string)
				if em["code"] == body.Code && em["message"] == body.Message && existingItemID == itemID {
					dup = true
					break
				}
			}
		}
		if dup {
			_, _ = s.eng.DB.ExecArgs(
				"UPDATE errors SET occurrences=COALESCE(occurrences,1)+1, last_seen_at=? WHERE run_id=? AND code=? AND message=? AND COALESCE(item_id,'')=? AND resolved=0",
				nowStr, runID, body.Code, body.Message, itemID,
			)
			writeSuccess(w, map[string]any{"run_id": runID, "recorded": false, "duplicate": true})
			return
		}
		errs = append(errs, errEntry)
		eb, _ := json.Marshal(errs)
		_, _ = s.eng.DB.ExecArgs("UPDATE runs SET errors=? WHERE run_id=?", string(eb), runID)
		_, _ = s.eng.DB.ExecArgs(
			"INSERT INTO errors(run_id,source,facet,code,message,item_id,item_url,resolved,action,retryable,first_seen_at,last_seen_at,occurrences,stale) VALUES (?,?,'x',?,?,?,?,0,?,1,?,?,1,0)",
			runID, "x", body.Code, body.Message, nullableStrHTTP(itemID), nullableStrHTTP(body.URL),
			"Review this capture failure and retry the X run.", nowStr, nowStr,
		)
		writeSuccess(w, map[string]any{"run_id": runID, "recorded": true, "duplicate": false})

	case "finish":
		s.handleFinishRun(w, r, runID, runObj)

	default:
		writeError(w, 404, "NOT_FOUND", "Unknown run action: "+action, nil)
	}
}

func isTerminalRunStatus(st string) bool {
	switch strings.ToLower(strings.TrimSpace(st)) {
	case "success", "completed", "partial", "failed", "cancelled", "interrupted":
		return true
	}
	return false
}

func (s *Server) handleFinishRun(w *Response, r *Request, runID string, runObj map[string]any) {
	if curSt, _ := runObj["status"].(string); isTerminalRunStatus(curSt) {
		writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run is already in terminal status "+curSt, nil)
		return
	}
	var body struct {
		Status     string         `json:"status"`
		Counts     map[string]any `json:"counts"`
		StopReason string         `json:"stop_reason"`
		Error      any            `json:"error"`
	}
	if err := json.Unmarshal(r.Body, &body); err != nil {
		writeError(w, 400, "INVALID_JSON", "Malformed JSON body: "+err.Error(), nil)
		return
	}
	if body.Status != "completed" && body.Status != "partial" && body.Status != "failed" {
		writeError(w, 400, "INVALID_RUN_FINISH", "status must be 'completed', 'partial', or 'failed'.", nil)
		return
	}
	if body.Counts == nil {
		writeError(w, 400, "INVALID_RUN_FINISH", "counts must include 'saved' and 'failed'.", nil)
		return
	}
	_, hasSaved := body.Counts["saved"]
	_, hasFailed := body.Counts["failed"]
	if !hasSaved || !hasFailed {
		writeError(w, 400, "INVALID_RUN_FINISH", "counts must include 'saved' and 'failed'.", nil)
		return
	}
	persisted := body.Status
	if persisted == "completed" {
		persisted = "success"
	}
	nowStr := time.Now().UTC().Format(time.RFC3339)

	errs, _ := runObj["errors"].([]any)
	stopReason := strings.TrimSpace(body.StopReason)
	if body.Status == "failed" || body.Status == "partial" {
		errMsg := stopReason
		errCode := "MANUAL_RUN_FAILED"
		if trig, _ := runObj["trigger"].(string); trig == "scheduled" {
			errCode = "SCHEDULED_X_RUN_FAILED"
		}
		if es, ok := body.Error.(string); ok && strings.TrimSpace(es) != "" {
			errMsg = strings.TrimSpace(es)
		} else if em, ok := body.Error.(map[string]any); ok {
			if m, _ := em["message"].(string); strings.TrimSpace(m) != "" {
				errMsg = strings.TrimSpace(m)
			}
			if c, _ := em["code"].(string); strings.TrimSpace(c) != "" {
				errCode = strings.TrimSpace(c)
			}
		}
		if errMsg == "" {
			writeError(w, 400, "INVALID_RUN_FINISH", "A failed/partial run requires error or stop_reason.", nil)
			return
		}
		if stopReason == "" {
			stopReason = errMsg
		}
		if strings.ToLower(stopReason) == "user_cancelled" {
			writeError(w, 400, "INVALID_RUN_FINISH", "A failed run cannot use stop_reason 'user_cancelled'.", nil)
			return
		}
		errs = append(errs, map[string]any{
			"source": "x", "code": errCode, "message": errMsg, "resolved": false,
			"first_seen_at": nowStr, "last_seen_at": nowStr, "occurrences": 1,
		})
		var existErrID int64
		_ = s.eng.DB.Query("SELECT id FROM errors WHERE run_id=? AND source='x' AND code=? AND resolved=0 ORDER BY id DESC LIMIT 1",
			func(st *sqlite.Stmt) error { existErrID = st.ColumnInt64(0); return nil }, runID, errCode)
		if existErrID > 0 {
			_, _ = s.eng.DB.ExecArgs("UPDATE errors SET message=?, last_seen_at=?, occurrences=COALESCE(occurrences,1)+1, stale=0 WHERE id=?", errMsg, nowStr, existErrID)
		} else {
			_, _ = s.eng.DB.ExecArgs(
				"INSERT INTO errors(run_id,source,facet,code,message,resolved,action,retryable,first_seen_at,last_seen_at,occurrences,stale) VALUES (?,?,'x',?,?,0,'Inspect run failure and retry.',1,?,?,1,0)",
				runID, "x", errCode, errMsg, nowStr, nowStr,
			)
		}
	}

	// Merge existing counts with finish counts
	mergedCounts, _ := runObj["counts"].(map[string]any)
	if mergedCounts == nil {
		mergedCounts = map[string]any{}
	}
	for k, v := range body.Counts {
		mergedCounts[k] = v
	}
	cb, _ := json.Marshal(mergedCounts)
	var errsVal any = "[]"
	if len(errs) > 0 {
		if eb, merr := json.Marshal(errs); merr == nil {
			errsVal = string(eb)
		}
	}
	n, err := s.eng.DB.ExecArgs(
		"UPDATE runs SET status=?, finished_at=?, counts=?, errors=?, stop_reason=? WHERE run_id=? AND status IN ('running','paused')",
		persisted, nowStr, string(cb), errsVal, nullableStrHTTP(stopReason), runID,
	)
	if err != nil {
		writeError(w, 500, "FINISH_FAILED", err.Error(), nil)
		return
	}
	if n == 0 {
		writeError(w, 409, "RUN_ALREADY_TERMINAL", "Run transitioned to a terminal state before finish.", nil)
		return
	}
	if persisted == "success" {
		if srcStr, _ := runObj["source"].(string); srcStr == "x" || srcStr == "all" {
			_, _ = s.eng.DB.ExecArgs("UPDATE errors SET resolved=1 WHERE source='x' AND resolved=0 AND stale=0 AND run_id=?", runID)
		}
	}
	updated, _ := s.fetchRunByID(runID)
	writeSuccess(w, updated)
}

func (s *Server) handleXCheckpoints(w *Response, r *Request) {
	if r.Method == httpMethodPost {
		writeSuccess(w, map[string]any{"recorded": true})
		return
	}
	lim := 100
	if l := r.Query.Get("limit"); l != "" {
		if v, err := strconv.Atoi(l); err == nil && v >= 1 && v <= 500 {
			lim = v
		}
	}
	var ids []string
	_ = s.eng.DB.Query("SELECT tweet_id FROM tweets ORDER BY posted_ts DESC LIMIT ?", func(st *sqlite.Stmt) error {
		ids = append(ids, st.ColumnText(0))
		return nil
	}, lim)
	if ids == nil {
		ids = []string{}
	}
	writeSuccess(w, map[string]any{"checkpoints": ids, "total": len(ids)})
}

type batchRecord struct {
	Kind          string          `json:"kind"`
	TweetID       string          `json:"tweet_id"`
	LinkedTweetID string          `json:"linked_tweet_id"`
	ArticleID     string          `json:"article_id"`
	ThreadID      string          `json:"thread_id"`
	URL           string          `json:"url"`
	AuthorID      string          `json:"author_id"`
	AuthorHandle  string          `json:"author_handle"`
	AuthorName    string          `json:"author_name"`
	Title         string          `json:"title"`
	CleanText     string          `json:"clean_text"`
	RawText       string          `json:"raw_text"`
	Text          string          `json:"text"`
	ContentText   string          `json:"content_text"`
	PostedAt      string          `json:"posted_at"`
	PublishedAt   string          `json:"published_at"`
	Likes         int64           `json:"likes"`
	Replies       int64           `json:"replies"`
	Reposts       int64           `json:"reposts"`
	IsThreadRoot  bool            `json:"is_thread_root"`
	ReplyTo       string          `json:"reply_to_tweet_id"`
	QuoteTo       string          `json:"quote_tweet_id"`
	ContentState  string          `json:"content_state"`
	CoverageState string          `json:"coverage_state"`
	Members       json.RawMessage `json:"members"`
	TweetIDs      json.RawMessage `json:"tweet_ids"`
	Media         json.RawMessage `json:"media"`
}

func (s *Server) commitXBatchBytes(raw []byte) (int, map[string]any) {
	var payload struct {
		RunID       string        `json:"run_id"`
		Records     []batchRecord `json:"records"`
		Tweets      []batchRecord `json:"tweets"`
		ManualRetry bool          `json:"manual_retry"`
	}
	if err := json.Unmarshal(raw, &payload); err != nil {
		return 400, map[string]any{"code": "INVALID_JSON", "message": "Malformed UTF-8 JSON payload: " + err.Error()}
	}
	recs := payload.Records
	if len(recs) == 0 {
		recs = payload.Tweets
	}
	if len(recs) == 0 {
		return 400, map[string]any{"code": "INVALID_BATCH_SIZE", "message": "records must be a nonempty array."}
	}

	batchKey := embed.SHA256Hex(raw)
	var runObj map[string]any
	if payload.RunID != "" {
		var ok bool
		runObj, ok = s.fetchRunByID(payload.RunID)
		if !ok {
			return 404, map[string]any{"code": "RUN_NOT_FOUND", "message": "Unknown run_id."}
		}
		stStr, _ := runObj["status"].(string)
		sr, _ := runObj["stop_reason"].(string)
		if !payload.ManualRetry {
			if sr == "user_cancelled" || stStr == "cancelled" {
				return 409, map[string]any{"code": "RUN_CANCELLED", "message": "Run stopped; full source remains queued for explicit manual Retry."}
			}
			switch stStr {
			case "success", "completed", "partial", "failed", "interrupted":
				return 409, map[string]any{"code": "RUN_ALREADY_TERMINAL", "message": fmt.Sprintf("Run is already terminal (%s); late batch rejected.", stStr)}
			}
		}
		if cov, _ := runObj["coverage"].(map[string]any); cov != nil {
			if recMap, _ := cov["x_batch_receipts"].(map[string]any); recMap != nil {
				if prev, exists := recMap[batchKey].(map[string]any); exists {
					out := map[string]any{"replayed": true}
					for k, v := range prev {
						out[k] = v
					}
					return 200, out
				}
			}
		}
	}

	_, _ = s.eng.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`)
	search.EnsureMediaSchema(s.eng.DB)
	// Wave 66 (P0-1): Enforce strict 30-handle watchlist purity on Tier-2 extension batches.
	// Allow tweets authored by watchlist handles OR direct quote/reply parents referenced by a watched tweet.
	wlSet := map[string]bool{}
	_ = s.eng.DB.Query("SELECT lower(ltrim(handle,'@')) FROM watchlist WHERE handle IS NOT NULL AND handle != ''", func(st *sqlite.Stmt) error {
		if h := strings.TrimSpace(st.ColumnText(0)); h != "" {
			wlSet[h] = true
		}
		return nil
	})
	allowedContextIDs := map[string]bool{}
	if len(wlSet) > 0 {
		for _, rec := range recs {
			h := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(rec.AuthorHandle), "@"))
			if wlSet[h] {
				if qid := strings.TrimSpace(rec.QuoteTo); qid != "" && strings.ToLower(qid) != "null" {
					allowedContextIDs[qid] = true
				}
				if rid := strings.TrimSpace(rec.ReplyTo); rid != "" && strings.ToLower(rid) != "null" {
					allowedContextIDs[rid] = true
				}
			}
		}
	}
	nowISO := time.Now().UTC().Format(time.RFC3339)
	saved, updated, filteredNonWL := 0, 0, 0
	if _, berr := s.eng.DB.ExecArgs("BEGIN IMMEDIATE"); berr != nil {
		return 500, map[string]any{"code": "DB_BEGIN_FAILED", "message": berr.Error()}
	}
	committed := false
	defer func() {
		if !committed {
			_, _ = s.eng.DB.ExecArgs("ROLLBACK")
		}
	}()

	for _, rec := range recs {
		if len(wlSet) > 0 {
			recHandle := strings.ToLower(strings.TrimPrefix(strings.TrimSpace(rec.AuthorHandle), "@"))
			recTID := strings.TrimSpace(rec.TweetID)
			if recTID == "" {
				recTID = strings.TrimSpace(rec.LinkedTweetID)
			}
			if recHandle != "" && !wlSet[recHandle] && !allowedContextIDs[recTID] {
				filteredNonWL++
				continue
			}
		}
		aid := strings.TrimSpace(rec.AuthorID)
		if aid == "" && strings.TrimSpace(rec.AuthorHandle) != "" {
			cleanH := strings.ToLower(strings.TrimSpace(strings.TrimPrefix(rec.AuthorHandle, "@")))
			aid = "author_" + cleanH
		}
		if aid != "" && (rec.AuthorHandle != "" || rec.AuthorName != "") {
			_, _ = s.eng.DB.ExecArgs(
				"INSERT OR REPLACE INTO authors(author_id,platform,handle,name,aliases,first_seen_at,last_seen_at) VALUES (?,'x',?,?,'[]', COALESCE((SELECT first_seen_at FROM authors WHERE author_id=?), ?), ?)",
				aid, canonicalHandleHTTP(rec.AuthorHandle), rec.AuthorName, aid, nowISO, nowISO,
			)
		}

		kind := rec.Kind
		if kind == "" {
			switch {
			case rec.TweetID != "":
				kind = "tweet"
			case rec.ArticleID != "":
				kind = "article"
			case rec.ThreadID != "":
				kind = "thread"
			case aid != "":
				kind = "author"
			}
		}

		switch kind {
		case "tweet":
			if rec.TweetID == "" {
				return 400, map[string]any{"code": "INVALID_RECORD", "message": "Tweet record missing tweet_id."}
			}
			var exists int64
			_ = s.eng.DB.Query("SELECT 1 FROM tweets WHERE tweet_id=? LIMIT 1", func(st *sqlite.Stmt) error { exists = 1; return nil }, rec.TweetID)
			if exists > 0 {
				updated++
			} else {
				saved++
			}
			txt := firstNonEmpty(rec.CleanText, rec.Text, rec.ContentText, rec.RawText)
			rawTxt := firstNonEmpty(rec.RawText, txt)
			cstate := firstNonEmpty(rec.ContentState, "complete")
			if cstate == "complete" && search.IsStrictlyTruncatedStub(txt, false) {
				cstate = "partial"
			}
			postedAt := strings.TrimSpace(rec.PostedAt)
			var pts any
			if postedAt != "" {
				if tm, err := time.Parse(time.RFC3339, postedAt); err == nil {
					pts = tm.Unix()
				}
			}
			if pts == nil {
				if tm, ok := search.SnowflakeTime(rec.TweetID); ok {
					pts = tm.Unix()
					if postedAt == "" {
						postedAt = tm.Format(time.RFC3339)
					}
				}
			}
			spansJSON, _ := json.Marshal([]map[string]any{{"text": txt}})
			var modelName any
			if vec, ok := s.eng.EmbedText(txt); ok && strings.TrimSpace(txt) != "" {
				_, _ = s.eng.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"tweet:"+rec.TweetID, "tweet", aid, pts, embed.EncodeVec(vec))
				modelName = "all-MiniLM-L6-v2"
			}
			_, _ = s.eng.DB.ExecArgs(
				`INSERT INTO tweets(tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,posted_ts,collected_at,likes,replies,reposts,thread_id,is_thread_root,reply_to_tweet_id,quote_tweet_id,content_state,chunk_spans,model_name)
				 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
				 ON CONFLICT(tweet_id) DO UPDATE SET
				   url=COALESCE(NULLIF(excluded.url,''), tweets.url),
				   author_id=COALESCE(NULLIF(excluded.author_id,''), tweets.author_id),
				   author_handle=COALESCE(NULLIF(excluded.author_handle,''), tweets.author_handle),
				   author_name=COALESCE(NULLIF(excluded.author_name,''), tweets.author_name),
				   raw_text=CASE WHEN length(COALESCE(excluded.raw_text,'')) > length(COALESCE(tweets.raw_text,'')) THEN excluded.raw_text ELSE tweets.raw_text END,
				   clean_text=CASE WHEN length(COALESCE(excluded.clean_text,'')) > length(COALESCE(tweets.clean_text,'')) THEN excluded.clean_text ELSE tweets.clean_text END,
				   posted_at=COALESCE(NULLIF(excluded.posted_at,''), tweets.posted_at),
				   posted_ts=COALESCE(excluded.posted_ts, tweets.posted_ts),
				   likes=MAX(COALESCE(tweets.likes,0), COALESCE(excluded.likes,0)),
				   replies=MAX(COALESCE(tweets.replies,0), COALESCE(excluded.replies,0)),
				   reposts=MAX(COALESCE(tweets.reposts,0), COALESCE(excluded.reposts,0)),
				   thread_id=COALESCE(excluded.thread_id, tweets.thread_id),
				   is_thread_root=CASE WHEN excluded.is_thread_root THEN 1 ELSE tweets.is_thread_root END,
				   reply_to_tweet_id=COALESCE(excluded.reply_to_tweet_id, tweets.reply_to_tweet_id),
				   quote_tweet_id=COALESCE(excluded.quote_tweet_id, tweets.quote_tweet_id),
				   content_state=CASE WHEN tweets.content_state='complete' THEN tweets.content_state ELSE excluded.content_state END,
				   chunk_spans=CASE WHEN length(COALESCE(excluded.clean_text,'')) > length(COALESCE(tweets.clean_text,'')) THEN excluded.chunk_spans ELSE tweets.chunk_spans END,
				   model_name=COALESCE(excluded.model_name, tweets.model_name)`,
				rec.TweetID, rec.URL, aid, canonicalHandleHTTP(rec.AuthorHandle), rec.AuthorName, rawTxt, txt, postedAt, pts, nowISO,
				rec.Likes, rec.Replies, rec.Reposts, nullableStrHTTP(rec.ThreadID), rec.IsThreadRoot, nullableStrHTTP(rec.ReplyTo), nullableStrHTTP(rec.QuoteTo),
				cstate, string(spansJSON), modelName,
			)
			if mediaItems := search.ExtractMediaFromJSON(rec.Media); len(mediaItems) > 0 {
				search.UpsertTweetMedia(s.eng.DB, rec.TweetID, mediaItems)
			}
			if txt != "" {
				if exists > 0 {
					_, _ = s.eng.DB.ExecArgs("DELETE FROM fts WHERE kind='tweet' AND ext_id=?", rec.TweetID)
				}
				_, _ = s.eng.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet', ?, '', ?, ?)", rec.TweetID, canonicalHandleHTTP(rec.AuthorHandle), txt)
			}

		case "article":
			if rec.ArticleID == "" {
				return 400, map[string]any{"code": "INVALID_RECORD", "message": "Article record missing article_id."}
			}
			var exists int64
			_ = s.eng.DB.Query("SELECT 1 FROM articles WHERE article_id=? LIMIT 1", func(st *sqlite.Stmt) error { exists = 1; return nil }, rec.ArticleID)
			if exists > 0 {
				updated++
			} else {
				saved++
			}
			body := firstNonEmpty(rec.Text, rec.ContentText, rec.RawText)
			cstate := firstNonEmpty(rec.ContentState, "complete")
			pub := firstNonEmpty(rec.PublishedAt, rec.PostedAt, nowISO)
			var pts any
			if tm, err := time.Parse(time.RFC3339, pub); err == nil {
				pts = tm.Unix()
			}
			var modelName any
			if vec, ok := s.eng.EmbedText(body); ok && strings.TrimSpace(body) != "" {
				_, _ = s.eng.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
					"article:"+rec.ArticleID, "article", aid, pts, embed.EncodeVec(vec))
				modelName = "all-MiniLM-L6-v2"
			}
			_, _ = s.eng.DB.ExecArgs(
				`INSERT INTO articles(article_id,url,linked_tweet_id,author_id,title,author_handle,author_name,raw_text,text,published_at,published_ts,collected_at,content_state,model_name)
				 VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
				 ON CONFLICT(article_id) DO UPDATE SET
				   url=COALESCE(NULLIF(excluded.url,''), articles.url),
				   linked_tweet_id=COALESCE(excluded.linked_tweet_id, articles.linked_tweet_id),
				   author_id=COALESCE(NULLIF(excluded.author_id,''), articles.author_id),
				   title=COALESCE(NULLIF(excluded.title,''), articles.title),
				   author_handle=COALESCE(NULLIF(excluded.author_handle,''), articles.author_handle),
				   author_name=COALESCE(NULLIF(excluded.author_name,''), articles.author_name),
				   raw_text=CASE WHEN length(COALESCE(excluded.raw_text,'')) > length(COALESCE(articles.raw_text,'')) THEN excluded.raw_text ELSE articles.raw_text END,
				   text=CASE WHEN length(COALESCE(excluded.text,'')) > length(COALESCE(articles.text,'')) THEN excluded.text ELSE articles.text END,
				   published_at=COALESCE(NULLIF(excluded.published_at,''), articles.published_at),
				   published_ts=COALESCE(excluded.published_ts, articles.published_ts),
				   content_state=CASE WHEN articles.content_state='complete' THEN articles.content_state ELSE excluded.content_state END,
				   model_name=COALESCE(excluded.model_name, articles.model_name)`,
				rec.ArticleID, rec.URL, nullableStrHTTP(rec.TweetID), aid, rec.Title, canonicalHandleHTTP(rec.AuthorHandle), rec.AuthorName, firstNonEmpty(rec.RawText, body), body, pub, pts, nowISO, cstate, modelName,
			)
			if body != "" {
				if exists > 0 {
					_, _ = s.eng.DB.ExecArgs("DELETE FROM fts WHERE kind='article' AND ext_id=?", rec.ArticleID)
				}
				_, _ = s.eng.DB.ExecArgs("INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('article', ?, ?, ?, ?)", rec.ArticleID, rec.Title, canonicalHandleHTTP(rec.AuthorHandle), rec.Title+"\n"+body)
			}

		case "thread":
			if rec.ThreadID == "" {
				return 400, map[string]any{"code": "INVALID_RECORD", "message": "Thread record missing thread_id."}
			}
			var exists int64
			_ = s.eng.DB.Query("SELECT 1 FROM threads WHERE thread_id=? LIMIT 1", func(st *sqlite.Stmt) error { exists = 1; return nil }, rec.ThreadID)
			if exists > 0 {
				updated++
			} else {
				saved++
			}
			tids := string(rec.TweetIDs)
			if tids == "" {
				tids = "[]"
			}
			mems := string(rec.Members)
			if mems == "" {
				mems = "[]"
			}
			covState := firstNonEmpty(rec.CoverageState, "complete")
			_, _ = s.eng.DB.ExecArgs(
				`INSERT INTO threads(thread_id,root_tweet_id,tweet_ids,members,coverage_state,updated_at,updated_ts)
				 VALUES (?,?,?,?,?,?,?)
				 ON CONFLICT(thread_id) DO UPDATE SET
				   root_tweet_id=COALESCE(NULLIF(excluded.root_tweet_id,''), threads.root_tweet_id),
				   tweet_ids=CASE WHEN length(excluded.tweet_ids) > length(COALESCE(threads.tweet_ids,'')) THEN excluded.tweet_ids ELSE threads.tweet_ids END,
				   members=CASE WHEN length(excluded.members) > length(COALESCE(threads.members,'')) THEN excluded.members ELSE threads.members END,
				   coverage_state=CASE WHEN threads.coverage_state='complete' THEN threads.coverage_state ELSE excluded.coverage_state END,
				   updated_at=excluded.updated_at,
				   updated_ts=excluded.updated_ts`,
				rec.ThreadID, rec.TweetID, tids, mems, covState, nowISO, time.Now().Unix(),
			)
		}
	}
	if payload.RunID != "" {
		// Wave 107 (Area B P1): re-read and update run counts/coverage atomically inside BEGIN IMMEDIATE.
		var rawCounts, rawCov string
		_ = s.eng.DB.Query("SELECT COALESCE(counts,'{}'), COALESCE(coverage,'{}') FROM runs WHERE run_id=?", func(st *sqlite.Stmt) error {
			rawCounts = st.ColumnText(0)
			rawCov = st.ColumnText(1)
			return nil
		}, payload.RunID)
		counts := map[string]any{}
		_ = json.Unmarshal([]byte(rawCounts), &counts)
		counts["records_processed"] = toInt64(counts["records_processed"]) + int64(len(recs))
		counts["saved"] = toInt64(counts["saved"]) + int64(saved)
		counts["updated"] = toInt64(counts["updated"]) + int64(updated)
		cov := map[string]any{}
		_ = json.Unmarshal([]byte(rawCov), &cov)
		receipts, _ := cov["x_batch_receipts"].(map[string]any)
		if receipts == nil {
			receipts = map[string]any{}
		}
		receipts[batchKey] = map[string]any{
			"accepted": len(recs), "saved": saved, "filtered_non_watchlist": filteredNonWL, "updated": updated, "run_id": payload.RunID,
		}
		cov["x_batch_receipts"] = receipts
		cb, _ := json.Marshal(counts)
		covb, _ := json.Marshal(cov)
		_, _ = s.eng.DB.ExecArgs("UPDATE runs SET counts=?, coverage=? WHERE run_id=?", string(cb), string(covb), payload.RunID)
	}
	_, _ = s.eng.DB.ExecArgs("COMMIT")
	committed = true

	return 200, map[string]any{
		"accepted": len(recs),
		"saved":    saved,
		"updated":  updated,
		"run_id":   payload.RunID,
	}
}

func (s *Server) handleContentChunks(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use POST", nil)
		return
	}
	var chunk struct {
		RunID       string `json:"run_id"`
		ItemKey     string `json:"item_key"`
		Kind        string `json:"kind"`
		Ordinal     int    `json:"ordinal"`
		Final       bool   `json:"final"`
		BytesB64    string `json:"bytes_b64"`
		FinalSHA256 string `json:"final_sha256"`
		ManualRetry bool   `json:"manual_retry"`
	}
	if err := json.Unmarshal(r.Body, &chunk); err != nil {
		writeError(w, 400, "INVALID_JSON", err.Error(), nil)
		return
	}
	if chunk.ItemKey == "" {
		writeError(w, 400, "INVALID_RECORD", "item_key required", nil)
		return
	}
	if chunk.Ordinal < 0 {
		writeError(w, 400, "INVALID_RECORD", "ordinal must be non-negative", nil)
		return
	}
	if chunk.RunID != "" && !chunk.ManualRetry {
		if runObj, ok := s.fetchRunByID(chunk.RunID); !ok {
			writeError(w, 404, "RUN_NOT_FOUND", "Unknown run_id.", nil)
			return
		} else {
			stStr, _ := runObj["status"].(string)
			sr, _ := runObj["stop_reason"].(string)
			if sr == "user_cancelled" || stStr == "cancelled" {
				writeError(w, 409, "RUN_CANCELLED", "Run stopped; chunk rejected.", nil)
				return
			}
			switch stStr {
			case "success", "completed", "partial", "failed", "interrupted":
				writeError(w, 409, "RUN_ALREADY_TERMINAL", fmt.Sprintf("Run is already terminal (%s); chunk rejected.", stStr), nil)
				return
			}
		}
	}
	rawPart, err := base64.StdEncoding.DecodeString(chunk.BytesB64)
	if err != nil {
		writeError(w, 400, "INVALID_BASE64", err.Error(), nil)
		return
	}
	safeKey := embed.SHA256Hex([]byte(chunk.ItemKey))[:24]
	stageDir := filepath.Join(s.eng.DataDir, "staging", safeKey)
	_ = os.MkdirAll(stageDir, 0o755)
	partPath := filepath.Join(stageDir, fmt.Sprintf("%06d.part", chunk.Ordinal))
	if err := os.WriteFile(partPath, rawPart, 0o644); err != nil {
		writeError(w, 500, "STAGING_FAILED", err.Error(), nil)
		return
	}
	if !chunk.Final {
		writeSuccess(w, map[string]any{"staged": true, "ordinal": chunk.Ordinal, "final": false})
		return
	}
	entries, err := os.ReadDir(stageDir)
	if err != nil {
		writeError(w, 500, "STAGING_READ_FAILED", err.Error(), nil)
		return
	}
	var names []string
	for _, e := range entries {
		if !e.IsDir() && strings.HasSuffix(e.Name(), ".part") {
			names = append(names, e.Name())
		}
	}
	sort.Strings(names)
	var assembled []byte
	for _, nm := range names {
		pb, rerr := os.ReadFile(filepath.Join(stageDir, nm))
		if rerr != nil {
			writeError(w, 500, "STAGING_READ_FAILED", rerr.Error(), nil)
			return
		}
		assembled = append(assembled, pb...)
	}
	if chunk.FinalSHA256 != "" && !strings.EqualFold(embed.SHA256Hex(assembled), chunk.FinalSHA256) {
		_ = os.RemoveAll(stageDir)
		writeError(w, 400, "SHA256_MISMATCH", "Assembled chunk checksum mismatch.", nil)
		return
	}
	_ = os.RemoveAll(stageDir)
	if chunk.Kind == "batch" {
		code, resp := s.commitXBatchBytes(assembled)
		if code != 200 {
			cStr, _ := resp["code"].(string)
			mStr, _ := resp["message"].(string)
			writeError(w, code, cStr, mStr, nil)
			return
		}
		writeSuccess(w, resp)
		return
	}
	writeSuccess(w, map[string]any{"staged": true, "final": true, "bytes": len(assembled)})
}

// llmQueueCounts derives per-bucket pending/done/needs_attention from the Go
// schema (ai_class/ai_summary/ai_done_at/box_valid — there are no ai_status
// columns). Keys match the Python queue_status buckets the UI reads
// (boxes/short_posts/long_posts/threads/articles) plus the legacy
// tweets/transcripts keys earlier Go clients used. needs_attention counts
// partial rows (a result marker without the classification marker) — the
// rows handleLlmRequeue resets.
func (s *Server) llmQueueCounts() map[string]any {
	bucket := func(pending, done, needs int64) map[string]any {
		return map[string]any{"pending": pending, "waiting": int64(0), "needs_attention": needs, "done": done}
	}
	var wlCount int64
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error { wlCount = st.ColumnInt64(0); return nil })
	wlCond := ""
	wlThreadsCond := ""
	if wlCount > 0 {
		wlCond = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
		wlThreadsCond = " AND root_tweet_id IN (SELECT tweet_id FROM tweets WHERE lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist))"
	}
	minBoxMs := llm.BoxMinDurationMs(s.eng.DataDir)
	var bP, bD, bN int64
	_ = s.eng.DB.Query(`SELECT
		COALESCE(SUM(CASE WHEN t.box_valid=0 AND t.content_state='complete' AND COALESCE(v.duration_ms,0) >= ? AND COALESCE(y.enabled,0)=1 THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN t.box_valid=1 THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN t.box_valid=0 AND t.topic_boxes IS NOT NULL AND length(t.topic_boxes)>2 THEN 1 ELSE 0 END),0)
		FROM transcripts t
		LEFT JOIN videos v ON v.video_id = t.video_id
		LEFT JOIN youtube_channels y ON y.channel_id = v.channel_id`, func(st *sqlite.Stmt) error {
		bP, bD, bN = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
		return nil
	}, minBoxMs)
	var thP, thD, thN int64
	_ = s.eng.DB.Query(`SELECT
		COALESCE(SUM(CASE WHEN ai_summary IS NULL AND coverage_state='complete'`+wlThreadsCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL AND ai_summary IS NULL THEN 1 ELSE 0 END),0)
		FROM threads`, func(st *sqlite.Stmt) error {
		thP, thD, thN = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
		return nil
	})
	var aP, aD, aN int64
	_ = s.eng.DB.Query(`SELECT
		COALESCE(SUM(CASE WHEN ai_summary IS NULL AND length(COALESCE(NULLIF(text,''), raw_text, '')) >= 200`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL AND ai_summary IS NULL THEN 1 ELSE 0 END),0)
		FROM articles`, func(st *sqlite.Stmt) error {
		aP, aD, aN = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
		return nil
	})
	var sP, sD, sN, lP, lD, lN, tP, tD, tN int64
	_ = s.eng.DB.Query(`WITH complete_threads AS (
		SELECT thread_id FROM threads WHERE coverage_state='complete' AND json_array_length(members)>=2
	)
	SELECT
		COALESCE(SUM(CASE WHEN ai_class IS NULL AND length(trim(COALESCE(clean_text,''))) BETWEEN 1 AND 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads)`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL AND length(trim(COALESCE(clean_text,''))) BETWEEN 1 AND 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads) THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_class IS NULL AND ai_summary IS NOT NULL AND length(trim(COALESCE(clean_text,''))) BETWEEN 1 AND 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads)`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_class IS NULL AND length(trim(COALESCE(clean_text,''))) > 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads)`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL AND length(trim(COALESCE(clean_text,''))) > 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads) THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_class IS NULL AND ai_summary IS NOT NULL AND length(trim(COALESCE(clean_text,''))) > 380 AND (thread_id IS NULL OR thread_id='' OR thread_id NOT IN complete_threads)`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_summary IS NULL AND length(trim(COALESCE(clean_text,'')))>=40`+wlCond+` THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_done_at IS NOT NULL THEN 1 ELSE 0 END),0),
		COALESCE(SUM(CASE WHEN ai_class IS NULL AND ai_summary IS NOT NULL`+wlCond+` THEN 1 ELSE 0 END),0)
		FROM tweets`, func(st *sqlite.Stmt) error {
		sP, sD, sN = st.ColumnInt64(0), st.ColumnInt64(1), st.ColumnInt64(2)
		lP, lD, lN = st.ColumnInt64(3), st.ColumnInt64(4), st.ColumnInt64(5)
		tP, tD, tN = st.ColumnInt64(6), st.ColumnInt64(7), st.ColumnInt64(8)
		return nil
	})
	return map[string]any{
		"boxes":       bucket(bP, bD, bN),
		"short_posts": bucket(sP, sD, sN),
		"long_posts":  bucket(lP, lD, lN),
		"tweets":      bucket(tP, tD, tN),
		"threads":     bucket(thP, thD, thN),
		"articles":    bucket(aP, aD, aN),
	}
}

func (s *Server) handleLlmStatus(w *Response, r *Request) {
	var enabled, apiSet bool
	provider := ""
	if b, err := os.ReadFile(s.eng.SettingsPath); err == nil {
		var doc struct {
			LLM struct {
				Enabled  bool   `json:"enabled"`
				APIKey   string `json:"api_key"`
				Provider string `json:"provider"`
			} `json:"llm"`
		}
		if json.Unmarshal(b, &doc) == nil {
			enabled = doc.LLM.Enabled
			apiSet = strings.TrimSpace(doc.LLM.APIKey) != ""
			provider = strings.ToLower(strings.TrimSpace(doc.LLM.Provider))
		}
	}
	// Python configured(): the agy local CLI carries its own login (no key).
	configured := enabled && (provider == "agy" || apiSet)

	var lastError any
	_ = s.eng.DB.Query("SELECT COALESCE(message,''), COALESCE(first_seen_at,'') FROM errors WHERE source='system:llm' AND resolved=0 ORDER BY id DESC LIMIT 1",
		func(st *sqlite.Stmt) error {
			lastError = map[string]any{"message": st.ColumnText(0), "at": nullableStrHTTP(st.ColumnText(1))}
			return nil
		})
	writeSuccess(w, map[string]any{
		"enabled":      enabled,
		"api_key_set":  apiSet,
		"provider":     provider,
		"configured":   configured,
		"worker_alive": false,
		"queue":        s.llmQueueCounts(),
		"last_error":   lastError,
	})
}

// handleLlmRequeue resets failed/partial rows for one table back to pending
// so the drain retries them, and returns the real number of rows changed.
// Go schema has no ai_status/ai_error columns, so the resettable states are:
// tweets partial (ai_class NULL but ai_summary set) or a key-scoped rejected
// verdict (ad/story); threads/articles partial (ai_done_at set, no summary)
// or a key-scoped row; transcripts invalid boxes (box_valid=0 with stored
// boxes) or a key-scoped video's boxes.
func (s *Server) handleLlmRequeue(w *Response, r *Request) {
	var body struct {
		Table string `json:"table"`
		Key   string `json:"key"`
	}
	_ = json.Unmarshal(r.Body, &body)
	table := strings.TrimSpace(body.Table)
	key := strings.TrimSpace(body.Key)
	var n int64
	var err error
	switch table {
	case "tweets":
		if key != "" {
			n, err = s.eng.DB.ExecArgs("UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL WHERE tweet_id=? AND ai_class IN ('ad','story')", key)
		} else {
			n, err = s.eng.DB.ExecArgs("UPDATE tweets SET ai_summary=NULL, ai_done_at=NULL WHERE ai_class IS NULL AND ai_summary IS NOT NULL")
		}
	case "threads":
		if key != "" {
			n, err = s.eng.DB.ExecArgs("UPDATE threads SET ai_summary=NULL, ai_done_at=NULL WHERE thread_id=?", key)
		} else {
			n, err = s.eng.DB.ExecArgs("UPDATE threads SET ai_done_at=NULL WHERE ai_done_at IS NOT NULL AND ai_summary IS NULL")
		}
	case "articles":
		if key != "" {
			n, err = s.eng.DB.ExecArgs("UPDATE articles SET ai_summary=NULL, ai_done_at=NULL WHERE article_id=?", key)
		} else {
			n, err = s.eng.DB.ExecArgs("UPDATE articles SET ai_done_at=NULL WHERE ai_done_at IS NOT NULL AND ai_summary IS NULL")
		}
	case "transcripts":
		if key != "" {
			n, err = s.eng.DB.ExecArgs("UPDATE transcripts SET topic_boxes=NULL, box_sig=NULL, box_valid=0, ai_done_at=NULL WHERE video_id=? AND (topic_boxes IS NOT NULL OR box_valid=1)", key)
		} else {
			n, err = s.eng.DB.ExecArgs("UPDATE transcripts SET topic_boxes=NULL, box_sig=NULL, ai_done_at=NULL WHERE box_valid=0 AND topic_boxes IS NOT NULL AND length(topic_boxes)>2")
		}
	default:
		writeError(w, 400, "LLM_REQUEUE_TABLE_UNKNOWN", "Requeue needs one of: tweets, threads, articles, transcripts.", nil)
		return
	}
	if err != nil {
		writeError(w, 500, "LLM_REQUEUE_FAILED", err.Error(), nil)
		return
	}
	if key != "" {
		_, _ = s.eng.DB.ExecArgs("UPDATE errors SET resolved=1 WHERE source='system:llm' AND resolved=0 AND item_id LIKE ?", "%"+key+"%")
	}
	writeSuccess(w, map[string]any{"table": table, "requeued": n})
}

func (s *Server) handleBackups(w *Response, r *Request) {
	backupDir := filepath.Join(s.eng.DataDir, "backups")
	if r.Method == httpMethodPost {
		res, berr := RunVerifiedBackup(s.eng.DB, s.eng.DataDir)
		if berr != nil {
			code := 500
			codeStr := "BACKUP_FAILED"
			if strings.Contains(berr.Error(), ErrInsufficientDiskSpace.Error()) {
				code = 507
				codeStr = "INSUFFICIENT_DISK_SPACE"
			}
			writeError(w, code, codeStr, berr.Error(), nil)
			return
		}
		writeSuccess(w, res)
		return
	}
	entries, _ := os.ReadDir(backupDir)
	var files []map[string]any
	for _, e := range entries {
		if e.IsDir() {
			continue
		}
		n := e.Name()
		if !strings.HasSuffix(n, ".sqlite") {
			continue
		}
		if info, err := e.Info(); err == nil {
			files = append(files, map[string]any{
				"name":       e.Name(),
				"path":       filepath.Join(backupDir, e.Name()),
				"size_bytes": info.Size(),
				"modified":   info.ModTime().UTC().Format(time.RFC3339),
			})
		}
	}
	if files == nil {
		files = []map[string]any{}
	} else {
		sort.Slice(files, func(i, j int) bool {
			mi, _ := files[i]["modified"].(string)
			mj, _ := files[j]["modified"].(string)
			if mi != mj {
				return mi > mj
			}
			ni, _ := files[i]["name"].(string)
			nj, _ := files[j]["name"].(string)
			return ni > nj
		})
	}
	writeSuccess(w, map[string]any{"backups": files, "total": len(files)})
}

func (s *Server) handleErrorsRetry(w *Response, r *Request) {
	var body struct {
		Source  string `json:"source"`
		ItemURL string `json:"item_url"`
		Limit   *int   `json:"limit"`
	}
	_ = json.Unmarshal(r.Body, &body)
	source := strings.ToLower(strings.TrimSpace(body.Source))
	limit := 10
	if body.Limit != nil && *body.Limit > 0 && *body.Limit <= 100 {
		limit = *body.Limit
	}
	out := map[string]any{"retrying": true, "source": source}
	runYouTube := source == "youtube" || source == "" || source == "all"
	runX := source == "x" || source == "" || source == "all"
	if runYouTube {
		var channelIDs []string
		itemURL := strings.TrimSpace(body.ItemURL)
		itemVID := ""
		if itemURL != "" {
			if vid := youtubeVideoIDFromURL(itemURL); vid != "" {
				itemVID = vid
				_ = s.eng.DB.Query("SELECT channel_id FROM videos WHERE video_id=? LIMIT 1", func(st *sqlite.Stmt) error {
					channelIDs = append(channelIDs, st.ColumnText(0))
					return nil
				}, vid)
			}
		}
		stats, err := youtube.SyncYouTube(s.eng, channelIDs, limit)
		if err != nil {
			out["youtube_error"] = err.Error()
		} else {
			out["youtube"] = stats
			resolveYouTubeRetryErrors(s.eng.DB, stats, itemURL, itemVID)
		}
	}
	if runX {
		stats, err := s.eng.SyncCloud("", "")
		if err != nil {
			out["x_error"] = err.Error()
		} else {
			out["x"] = stats
		}
	}
	writeSuccess(w, out)
}

func statPositiveInt(stats map[string]any, key string) bool {
	if stats == nil {
		return false
	}
	switch v := stats[key].(type) {
	case int:
		return v > 0
	case int64:
		return v > 0
	case float64:
		return v > 0
	}
	return false
}

func resolveYouTubeRetryErrors(db *sqlite.DB, stats map[string]any, itemURL, itemVID string) {
	if db == nil {
		return
	}
	hasYTErrs := false
	if stats != nil {
		switch ev := stats["errors"].(type) {
		case []any:
			hasYTErrs = len(ev) > 0
		case []map[string]any:
			hasYTErrs = len(ev) > 0
		case []string:
			hasYTErrs = len(ev) > 0
		}
		if sErr, ok := stats["error"].(string); ok && strings.TrimSpace(sErr) != "" {
			hasYTErrs = true
		}
		if statPositiveInt(stats, "errors_count") || statPositiveInt(stats, "failed") || statPositiveInt(stats, "transcripts_failed") {
			hasYTErrs = true
		}
	}
	if hasYTErrs {
		return
	}
	hasSyncedWork := statPositiveInt(stats, "channels_synced") ||
		statPositiveInt(stats, "transcripts_completed") ||
		statPositiveInt(stats, "transcripts_synced") ||
		statPositiveInt(stats, "videos_synced") ||
		statPositiveInt(stats, "synced")
	if !hasSyncedWork {
		return
	}
	switch {
	case itemURL != "" && itemVID != "":
		_, _ = db.ExecArgs("UPDATE errors SET resolved=1 WHERE source='youtube' AND resolved=0 AND stale=0 AND code IN ('TRANSCRIPT_FETCH_FAILED','RSS_SYNC_FAILED') AND (item_url=? OR item_id=?)", itemURL, itemVID)
	case itemURL != "":
		_, _ = db.ExecArgs("UPDATE errors SET resolved=1 WHERE source='youtube' AND resolved=0 AND stale=0 AND code IN ('TRANSCRIPT_FETCH_FAILED','RSS_SYNC_FAILED') AND item_url=?", itemURL)
	case itemVID != "":
		_, _ = db.ExecArgs("UPDATE errors SET resolved=1 WHERE source='youtube' AND resolved=0 AND stale=0 AND code IN ('TRANSCRIPT_FETCH_FAILED','RSS_SYNC_FAILED') AND item_id=?", itemVID)
	default:
		_, _ = db.ExecArgs("UPDATE errors SET resolved=1 WHERE source='youtube' AND resolved=0 AND stale=0 AND code IN ('TRANSCRIPT_FETCH_FAILED','RSS_SYNC_FAILED')")
	}
}

var ytWatchIDRe = regexp.MustCompile(`(?:watch\?v=|youtu\.be/|shorts/|live/)([A-Za-z0-9_-]{6,})`)

func youtubeVideoIDFromURL(u string) string {
	m := ytWatchIDRe.FindStringSubmatch(u)
	if m == nil {
		return ""
	}
	return m[1]
}

func (s *Server) handleBackfillEmbeddings(w *Response, r *Request) {
	if !s.eng.EmbedderReady() {
		writeSuccess(w, map[string]any{"total_backfilled": 0, "errors": []string{"Local MiniLM model not available"}})
		return
	}
	// Bounded batch: at most 100 rows per call and a 10s wall-clock budget so
	// the endpoint always returns promptly (the UI re-calls to drain more).
	limit := 100
	if v := r.Query.Get("limit"); v != "" {
		if n, err := strconv.Atoi(v); err == nil && n > 0 && n < limit {
			limit = n
		}
	}
	if len(r.Body) > 0 {
		var body struct {
			Limit *int `json:"limit"`
		}
		if json.Unmarshal(r.Body, &body) == nil && body.Limit != nil && *body.Limit > 0 && *body.Limit < limit {
			limit = *body.Limit
		}
	}
	_, _ = s.eng.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS extra_vecs (source TEXT PRIMARY KEY, kind TEXT NOT NULL, author_id TEXT, date_ts INTEGER, vec BLOB NOT NULL)`)
	type cand struct {
		kind, id, aid, txt string
		pts                int64
	}
	var cands []cand
	_ = s.eng.DB.Query("SELECT tweet_id, COALESCE(author_id,''), COALESCE(NULLIF(clean_text,''), raw_text, ''), COALESCE(posted_ts, 0) FROM tweets WHERE model_name IS NULL AND length(trim(COALESCE(NULLIF(clean_text,''), raw_text, ''))) > 0 LIMIT ?",
		func(st *sqlite.Stmt) error {
			cands = append(cands, cand{kind: "tweet", id: st.ColumnText(0), aid: st.ColumnText(1), txt: st.ColumnText(2), pts: st.ColumnInt64(3)})
			return nil
		}, limit)
	if rem := limit - len(cands); rem > 0 {
		_ = s.eng.DB.Query("SELECT article_id, COALESCE(author_id,''), COALESCE(NULLIF(text,''), raw_text, ''), COALESCE(published_ts, 0) FROM articles WHERE model_name IS NULL AND length(trim(COALESCE(NULLIF(text,''), raw_text, ''))) > 0 LIMIT ?",
			func(st *sqlite.Stmt) error {
				cands = append(cands, cand{kind: "article", id: st.ColumnText(0), aid: st.ColumnText(1), txt: st.ColumnText(2), pts: st.ColumnInt64(3)})
				return nil
			}, rem)
	}
	filled := 0
	errs := []string{}
	deadline := time.Now().Add(10 * time.Second)
	timedOut := false
	type computedVec struct {
		c   cand
		vec []byte
	}
	batch := make([]computedVec, 0, len(cands))
	for _, c := range cands {
		if time.Now().After(deadline) {
			timedOut = true
			break
		}
		vec, ok := s.eng.EmbedText(c.txt)
		if !ok {
			errs = append(errs, "embedder returned empty vector for "+c.kind+":"+c.id)
			break
		}
		batch = append(batch, computedVec{c: c, vec: embed.EncodeVec(vec)})
	}
	if len(batch) > 0 {
		inTx := false
		if _, berr := s.eng.DB.ExecArgs("BEGIN IMMEDIATE"); berr == nil {
			inTx = true
		}
		for _, item := range batch {
			srcKey := item.c.kind + ":" + item.c.id
			if _, werr := s.eng.DB.ExecArgs("INSERT OR REPLACE INTO extra_vecs(source, kind, author_id, date_ts, vec) VALUES (?,?,?,?,?)",
				srcKey, item.c.kind, item.c.aid, item.c.pts, item.vec); werr != nil {
				errs = append(errs, "write extra_vecs "+srcKey+": "+werr.Error())
				continue
			}
			var uerr error
			if item.c.kind == "article" {
				_, uerr = s.eng.DB.ExecArgs("UPDATE articles SET model_name='all-MiniLM-L6-v2' WHERE article_id=?", item.c.id)
			} else {
				_, uerr = s.eng.DB.ExecArgs("UPDATE tweets SET model_name='all-MiniLM-L6-v2' WHERE tweet_id=?", item.c.id)
			}
			if uerr != nil {
				errs = append(errs, "update model_name "+srcKey+": "+uerr.Error())
				continue
			}
			filled++
		}
		if inTx {
			if _, cerr := s.eng.DB.ExecArgs("COMMIT"); cerr != nil {
				_, _ = s.eng.DB.ExecArgs("ROLLBACK")
				errs = append(errs, "commit failed: "+cerr.Error())
				filled = 0
			}
		}
	}
	if timedOut {
		errs = append(errs, "batch budget reached; call again to continue")
	}
	writeSuccess(w, map[string]any{
		"total_backfilled": filled,
		"attempted":        len(cands),
		"limit":            limit,
		"errors":           errs,
	})
}

// handlePulse serves the structured WeeklyPulse digest for the Overview
// GTM Pulse card (GET /v1/pulse?days=7\&limit=10).
func (s *Server) handlePulse(w *Response, r *Request) {
	days, limit := 7, 10
	if v := r.Query.Get("days"); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			days = n
		}
	}
	if v := r.Query.Get("limit"); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			limit = n
		}
	}
	writeSuccess(w, s.eng.PulseData(days, limit))
}

// handleDailyStats serves GET /v1/stats/daily?days=30 using 2 fast GROUP BY
// date(...) SQLite queries (watched X posts + enabled-channel YouTube videos)
// so OverviewTab's 60s chart poll avoids 500-item checkpoint + search scans.
func (s *Server) handleDailyStats(w *Response, r *Request) {
	if r.Method != httpMethodGet {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET.", nil)
		return
	}
	days := 30
	if v := r.Query.Get("days"); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			days = n
		}
	}
	if days < 1 {
		days = 1
	} else if days > 365 {
		days = 365
	}

	now := time.Now().UTC()
	today := time.Date(now.Year(), now.Month(), now.Day(), 0, 0, 0, 0, time.UTC)
	start := today.AddDate(0, 0, -(days - 1))
	cutoffTs := start.Unix()
	cutoffISO := start.Format("2006-01-02")

	var wlCount int64
	_ = s.eng.DB.Query("SELECT COUNT(*) FROM watchlist", func(st *sqlite.Stmt) error {
		wlCount = st.ColumnInt64(0)
		return nil
	})
	wlCond := ""
	if wlCount > 0 {
		wlCond = " AND lower(ltrim(COALESCE(author_handle,''),'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist)"
	}

	xByDay := make(map[string]int64, days)
	_ = s.eng.DB.Query(
		`SELECT CASE WHEN COALESCE(posted_ts,0) > 0 THEN date(posted_ts, 'unixepoch') ELSE date(posted_at) END AS d, COUNT(*)
		 FROM tweets
		 WHERE (COALESCE(posted_ts,0) >= ? OR (COALESCE(posted_ts,0) = 0 AND date(posted_at) >= ?))`+wlCond+`
		 GROUP BY d`,
		func(st *sqlite.Stmt) error {
			if d := st.ColumnText(0); d != "" {
				xByDay[d] = st.ColumnInt64(1)
			}
			return nil
		}, cutoffTs, cutoffISO)

	ytByDay := make(map[string]int64, days)
	_ = s.eng.DB.Query(
		`SELECT CASE WHEN COALESCE(v.published_ts,0) > 0 THEN date(v.published_ts, 'unixepoch') ELSE date(COALESCE(NULLIF(v.published_at,''), v.discovered_at)) END AS d, COUNT(*)
		 FROM videos v
		 INNER JOIN youtube_channels y ON y.channel_id = v.channel_id
		 WHERE COALESCE(y.enabled, 0) = 1
		   AND (COALESCE(v.published_ts,0) >= ? OR (COALESCE(v.published_ts,0) = 0 AND date(COALESCE(NULLIF(v.published_at,''), v.discovered_at)) >= ?))
		 GROUP BY d`,
		func(st *sqlite.Stmt) error {
			if d := st.ColumnText(0); d != "" {
				ytByDay[d] = st.ColumnInt64(1)
			}
			return nil
		}, cutoffTs, cutoffISO)

	type dailyStat struct {
		Date    string `json:"date"`
		X       int64  `json:"x"`
		YouTube int64  `json:"youtube"`
	}
	out := make([]dailyStat, 0, days)
	for i := 0; i < days; i++ {
		d := start.AddDate(0, 0, i).Format("2006-01-02")
		out = append(out, dailyStat{
			Date:    d,
			X:       xByDay[d],
			YouTube: ytByDay[d],
		})
	}
	writeSuccess(w, map[string]any{"days": out})
}

func (s *Server) handleBrief(w *Response, r *Request) {
	hours := 24
	if h := r.Query.Get("hours"); h != "" {
		if v, err := strconv.Atoi(h); err == nil && v >= 1 && v <= 336 {
			hours = v
		}
	}
	txt, sections, gaps := s.eng.BriefBundle(hours)
	counts := map[string]int{}
	for k, v := range sections {
		counts[k] = len(v)
	}
	now := time.Now().UTC()
	writeSuccess(w, map[string]any{
		"generated_at": now.Format(time.RFC3339),
		"hours":        hours,
		"cutoff":       now.Add(-time.Duration(hours) * time.Hour).Format(time.RFC3339),
		"mode":         "plain",
		"text":         txt,
		"gaps":         gaps,
		"counts":       counts,
		"sections":     sections,
	})
}

func firstNonEmpty(vals ...string) string {
	for _, v := range vals {
		if strings.TrimSpace(v) != "" {
			return v
		}
	}
	return ""
}

func toInt64(v any) int64 {
	switch t := v.(type) {
	case float64:
		return int64(t)
	case int64:
		return t
	case int:
		return int64(t)
	}
	return 0
}

func (s *Server) handleThreadByID(w *Response, r *Request) {
	id := strings.TrimSpace(strings.Trim(strings.TrimPrefix(r.Path, "/v1/threads/"), "/"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "thread_id required", nil)
		return
	}
	doc, ok := s.eng.GetThreadHTTP(id)
	if !ok {
		writeError(w, 404, "THREAD_NOT_FOUND", fmt.Sprintf("Thread '%s' not found.", id), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleArticleByURL(w *Response, r *Request) {
	u := strings.TrimSpace(r.Query.Get("url"))
	if u == "" {
		writeError(w, 400, "INVALID_URL", "url query parameter required", nil)
		return
	}
	doc, ok := s.eng.GetArticleHTTP(u, true)
	if !ok {
		writeError(w, 404, "ARTICLE_NOT_FOUND", fmt.Sprintf("Article with URL '%s' not found.", u), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleArticleByID(w *Response, r *Request) {
	id := strings.TrimSpace(strings.Trim(strings.TrimPrefix(r.Path, "/v1/articles/"), "/"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "article_id required", nil)
		return
	}
	doc, ok := s.eng.GetArticleHTTP(id, false)
	if !ok {
		writeError(w, 404, "ARTICLE_NOT_FOUND", fmt.Sprintf("Article '%s' not found.", id), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleVideoByID(w *Response, r *Request) {
	rest := strings.Trim(strings.TrimPrefix(r.Path, "/v1/videos/"), "/")
	if strings.HasSuffix(rest, "/topic-boxes") {
		vid := strings.TrimSpace(strings.TrimSuffix(rest, "/topic-boxes"))
		doc, ok := s.eng.GetVideoTopicBoxesHTTP(vid)
		if !ok {
			writeError(w, 404, "TRANSCRIPT_NOT_FOUND", fmt.Sprintf("No transcript for '%s'.", vid), nil)
			return
		}
		writeSuccess(w, doc)
		return
	}
	if rest == "" {
		writeError(w, 400, "INVALID_ID", "video_id required", nil)
		return
	}
	doc, ok := s.eng.GetVideoHTTP(rest)
	if !ok {
		writeError(w, 404, "VIDEO_NOT_FOUND", fmt.Sprintf("Video '%s' not found.", rest), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleChannelVideos(w *Response, r *Request) {
	id := strings.TrimSpace(strings.TrimSuffix(strings.TrimPrefix(r.Path, "/v1/channels/"), "/videos"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "channel_id required", nil)
		return
	}
	lim := 50
	if l := r.Query.Get("limit"); l != "" {
		if v, err := strconv.Atoi(l); err == nil && v >= 1 {
			if v > 500 {
				v = 500
			}
			lim = v
		}
	}
	off := 0
	if o := r.Query.Get("offset"); o != "" {
		if v, err := strconv.Atoi(o); err == nil && v >= 0 {
			off = v
		}
	}
	doc, ok := s.eng.GetChannelVideosHTTP(id, lim, off)
	if !ok {
		writeError(w, 404, "CHANNEL_NOT_FOUND", fmt.Sprintf("Channel '%s' not found.", id), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleTranscriptByVideo(w *Response, r *Request) {
	vid := strings.TrimSpace(strings.Trim(strings.TrimPrefix(r.Path, "/v1/transcripts/"), "/"))
	if vid == "" {
		writeError(w, 400, "INVALID_ID", "video_id required", nil)
		return
	}
	lang := strings.TrimSpace(r.Query.Get("language"))
	genStr := strings.TrimSpace(r.Query.Get("is_generated"))
	hasGen := genStr != ""
	isGen := genStr == "true" || genStr == "1"
	doc, _, ok := s.eng.GetTranscriptsHTTP(vid, lang, hasGen, isGen)
	if !ok {
		writeError(w, 404, "TRANSCRIPT_NOT_FOUND", fmt.Sprintf("Transcript for video '%s' not found.", vid), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleAuthorByID(w *Response, r *Request) {
	id := strings.TrimSpace(strings.Trim(strings.TrimPrefix(r.Path, "/v1/authors/"), "/"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "author_id required", nil)
		return
	}
	doc, ok := s.eng.GetAuthorHTTP(id)
	if !ok {
		writeError(w, 404, "AUTHOR_NOT_FOUND", fmt.Sprintf("Author '%s' not found.", id), nil)
		return
	}
	writeSuccess(w, doc)
}

func (s *Server) handleAuthorAliases(w *Response, r *Request) {
	id := strings.TrimSpace(strings.TrimSuffix(strings.TrimPrefix(r.Path, "/v1/authors/"), "/aliases"))
	if id == "" {
		writeError(w, 400, "INVALID_ID", "author_id required", nil)
		return
	}
	var body struct {
		Aliases []string `json:"aliases"`
	}
	if err := json.Unmarshal(r.Body, &body); err != nil {
		writeError(w, 400, "INVALID_JSON", err.Error(), nil)
		return
	}
	aliases, ok := s.eng.UpdateAuthorAliasesHTTP(id, body.Aliases)
	if !ok {
		writeError(w, 404, "AUTHOR_NOT_FOUND", fmt.Sprintf("Author '%s' not found.", id), nil)
		return
	}
	writeSuccess(w, map[string]any{"aliases": aliases})
}

func (s *Server) handleLlmErrors(w *Response, r *Request) {
	items := make([]map[string]any, 0)
	_ = s.eng.DB.Query(`SELECT id, COALESCE(source,''), COALESCE(item_url,''), COALESCE(message,''), COALESCE(last_seen_at,''), COALESCE(occurrences,1), COALESCE(resolved,0), COALESCE(code,'')
		FROM errors WHERE source='system:llm' AND COALESCE(resolved,0)=0 ORDER BY last_seen_at DESC LIMIT 50`, func(st *sqlite.Stmt) error {
		items = append(items, map[string]any{
			"id":           st.ColumnInt64(0),
			"source":       st.ColumnText(1),
			"item_url":     st.ColumnText(2),
			"message":      st.ColumnText(3),
			"last_seen_at": st.ColumnText(4),
			"count":        st.ColumnInt64(5),
			"resolved":     st.ColumnInt64(6) != 0,
			"code":         st.ColumnText(7),
		})
		return nil
	})
	writeSuccess(w, map[string]any{"items": items})
}

func (s *Server) handleRejectedPosts(w *Response, r *Request) {
	verdict := strings.TrimSpace(r.Query.Get("verdict"))
	if verdict == "" {
		verdict = "all"
	}
	if verdict != "all" && verdict != "ad" && verdict != "story" {
		writeError(w, 400, "INVALID_VERDICT", "verdict must be all, ad, or story.", nil)
		return
	}
	lim := 50
	if l := r.Query.Get("limit"); l != "" {
		if v, err := strconv.Atoi(l); err == nil {
			lim = v
		}
	}
	off := 0
	if o := r.Query.Get("offset"); o != "" {
		if v, err := strconv.Atoi(o); err == nil {
			off = v
		}
	}
	writeSuccess(w, s.eng.GetRejectedPostsHTTP(verdict, lim, off))
}
