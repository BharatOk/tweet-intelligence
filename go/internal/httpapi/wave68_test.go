//go:build !ti_mcp

package httpapi

import (
	"reflect"
	"sync/atomic"
	"strings"
	"testing"
)

func toStrSlice(v any) []string {
	arr, ok := v.([]any)
	if !ok {
		return nil
	}
	out := make([]string, 0, len(arr))
	for _, x := range arr {
		if s, ok := x.(string); ok {
			out = append(out, s)
		}
	}
	return out
}

func TestWave68WatchlistAddedRemovedAndCompletePagination(t *testing.T) {
	srv, _, _ := newTestServer(t)

	var syncCalls atomic.Int32
	origTrigger := triggerWatchlistCloudSync
	triggerWatchlistCloudSync = func(dataDir string) {
		syncCalls.Add(1)
	}
	t.Cleanup(func() { triggerWatchlistCloudSync = origTrigger })

	// 1) Initial seed: added = [alice, bob, carol], removed = [], cloud sync triggered.
	code, doc := doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["@Bob","alice","carol"],"mode":"authoritative"}`)
	if code != 200 {
		t.Fatalf("seed watchlist = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if !reflect.DeepEqual(toStrSlice(data["added"]), []string{"alice", "bob", "carol"}) {
		t.Fatalf("added=%v want [alice bob carol]", data["added"])
	}
	if !reflect.DeepEqual(toStrSlice(data["removed"]), []string{}) {
		t.Fatalf("removed=%v want []", data["removed"])
	}
	if syncCalls.Load() != 1 {
		t.Fatalf("syncCalls=%d want 1 after initial add", syncCalls.Load())
	}

	// 2) Identical re-sync: added=[], removed=[], cloud sync NOT triggered.
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["alice","bob","carol"],"mode":"authoritative"}`)
	if code != 200 {
		t.Fatalf("noop watchlist = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if len(toStrSlice(data["added"])) != 0 || len(toStrSlice(data["removed"])) != 0 {
		t.Fatalf("expected empty diff, got added=%v removed=%v", data["added"], data["removed"])
	}
	if syncCalls.Load() != 1 {
		t.Fatalf("syncCalls=%d want 1 (unchanged on noop)", syncCalls.Load())
	}

	// 3) x_friends_notifications_sync with complete_pagination=false MUST merge-only (no drops).
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["alice","dave"],"source":"x_friends_notifications_sync","complete_pagination":false,"mode":"authoritative"}`)
	if code != 200 {
		t.Fatalf("incomplete pagination sync = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["mode"] != "merge" || data["total"] != float64(4) {
		t.Fatalf("expected merge mode total=4, got mode=%v total=%v", data["mode"], data["total"])
	}
	if !reflect.DeepEqual(toStrSlice(data["added"]), []string{"dave"}) {
		t.Fatalf("added=%v want [dave]", data["added"])
	}
	if len(toStrSlice(data["removed"])) != 0 {
		t.Fatalf("removed=%v want [] on incomplete pagination", data["removed"])
	}
	if syncCalls.Load() != 2 {
		t.Fatalf("syncCalls=%d want 2 after dave added", syncCalls.Load())
	}

	// 4) x_friends_notifications_sync with complete_pagination=true applies authoritative drop.
	code, doc = doReq(t, srv, "POST", "/v1/x/watchlist", `{"handles":["alice","dave"],"source":"x_friends_notifications_sync","complete_pagination":true,"mode":"authoritative"}`)
	if code != 200 {
		t.Fatalf("complete pagination sync = %d doc=%v", code, doc)
	}
	data = doc["data"].(map[string]any)
	if data["mode"] != "authoritative" || data["total"] != float64(2) || data["dropped"] != float64(2) {
		t.Fatalf("expected authoritative total=2 dropped=2, got %v", data)
	}
	if !reflect.DeepEqual(toStrSlice(data["removed"]), []string{"bob", "carol"}) {
		t.Fatalf("removed=%v want [bob carol]", data["removed"])
	}
	if syncCalls.Load() != 3 {
		t.Fatalf("syncCalls=%d want 3 after authoritative drop", syncCalls.Load())
	}
}

func TestWave68StatusCloudCollectorFields(t *testing.T) {
	srv, db, _ := newTestServer(t)
	_, err := db.ExecArgs(
		`INSERT INTO runs(run_id, source, trigger, status, started_at, finished_at, counts) VALUES ('run_cloud_1','x','cloud_sync','partial','2026-12-17T00:00:00Z','2026-12-17T00:00:05Z',?)`,
		`{"saved":1,"collector_status":"degraded","zero_discovery_handles":["@ghost1","@ghost2"]}`,
	)
	if err != nil {
		t.Fatalf("insert cloud run: %v", err)
	}
	code, doc := doReq(t, srv, "GET", "/v1/status", "")
	if code != 200 {
		t.Fatalf("GET /v1/status = %d doc=%v", code, doc)
	}
	data := doc["data"].(map[string]any)
	if data["cloud_collector_status"] != "degraded" {
		t.Fatalf("cloud_collector_status=%v want degraded", data["cloud_collector_status"])
	}
	if !reflect.DeepEqual(toStrSlice(data["cloud_zero_discovery_handles"]), []string{"@ghost1", "@ghost2"}) {
		t.Fatalf("cloud_zero_discovery_handles=%v want [@ghost1 @ghost2]", data["cloud_zero_discovery_handles"])
	}
}

func TestWave68_1_StreamableHTTPMCP(t *testing.T) {
	srv, _, _ := newTestServer(t)
	invoke := func(method, body string) *Response {
		w := newBufferedResponse(nil)
		srv.ServeRequest(w, &Request{
			Method: method,
			Path:   "/mcp",
			Header: map[string]string{"Content-Type": "application/json"},
			Body:   []byte(body),
		})
		return w
	}
	// GET /mcp -> 405 (stateless Streamable HTTP so ti-core never stays pinned in RAM)
	wGet := invoke("GET", "")
	if wGet.Status != 405 {
		t.Fatalf("GET /mcp status = %d, want 405", wGet.Status)
	}
	if wGet.Header["Allow"] != "POST, DELETE, OPTIONS" {
		t.Fatalf("GET /mcp Allow = %q", wGet.Header["Allow"])
	}
	// DELETE /mcp -> 200
	wDel := invoke("DELETE", "")
	if wDel.Status != 200 {
		t.Fatalf("DELETE /mcp status = %d, want 200", wDel.Status)
	}
	// POST /mcp initialize -> 200 with 2025-03-26 protocolVersion
	wPost := invoke("POST", `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26"}}`)
	if wPost.Status != 200 {
		t.Fatalf("POST /mcp status = %d, want 200", wPost.Status)
	}
	if !strings.Contains(wPost.Body.String(), `"protocolVersion":"2025-03-26"`) {
		t.Fatalf("POST /mcp initialize body = %s", wPost.Body.String())
	}
}
