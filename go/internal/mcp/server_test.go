package mcp

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestInitializeAndToolsList(t *testing.T) {
	srv := NewServer(&search.Engine{}, nil)

	initReq := `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","clientInfo":{"name":"test"}}}`
	resp, ok := srv.HandleJSONRPC([]byte(initReq))
	if !ok {
		t.Fatalf("expected initialize response")
	}
	var initDoc struct {
		Result struct {
			ProtocolVersion string `json:"protocolVersion"`
		} `json:"result"`
	}
	if err := json.Unmarshal(resp, &initDoc); err != nil {
		t.Fatal(err)
	}
	if initDoc.Result.ProtocolVersion != ProtocolVersion {
		t.Fatalf("unexpected protocol version: %q", initDoc.Result.ProtocolVersion)
	}

	listReq := `{"jsonrpc":"2.0","id":2,"method":"tools/list"}`
	lresp, ok := srv.HandleJSONRPC([]byte(listReq))
	if !ok {
		t.Fatalf("expected tools/list response")
	}
	var listDoc struct {
		Result struct {
			Tools []ToolDef `json:"tools"`
		} `json:"result"`
	}
	if err := json.Unmarshal(lresp, &listDoc); err != nil {
		t.Fatal(err)
	}
	// Wave 92A P2-2: legacy alias tools are hidden by default (23 visible) but
	// remain fully callable; TI_SHOW_LEGACY_TOOLS=1 restores all 32.
	if got := len(listDoc.Result.Tools); got != 23 {
		t.Fatalf("expected 23 default MCP tools, got %d", got)
	}
	legacy := []string{
		"search_tweets", "get_thread", "get_article", "get_recent_tweets", "get_tweets_by_author",
		"search_youtube_transcripts", "get_video_transcript", "get_channel_videos", "search_all",
	}
	names := map[string]bool{}
	for _, td := range listDoc.Result.Tools {
		names[td.Name] = true
		if props, ok := td.InputSchema["properties"].(map[string]any); ok {
			for pname, pspec := range props {
				ps, _ := pspec.(map[string]any)
				if desc, _ := ps["description"].(string); strings.TrimSpace(desc) == "" {
					t.Fatalf("tool %s param %s missing description", td.Name, pname)
				}
			}
		}
	}
	for _, want := range []string{
		"search", "pull", "narrow", "list_boxes", "research", "read_source",
		"related_content", "list_experts", "whats_new", "daily_brief", "weekly_pulse", "archive_status", "errors",
	} {
		if !names[want] {
			t.Fatalf("missing MCP tool %q", want)
		}
	}
	for _, hidden := range legacy {
		if names[hidden] {
			t.Fatalf("legacy tool %q should be hidden by default", hidden)
		}
	}

	t.Setenv("TI_SHOW_LEGACY_TOOLS", "1")
	lrespAll, ok := srv.HandleJSONRPC([]byte(listReq))
	if !ok {
		t.Fatalf("expected tools/list response with TI_SHOW_LEGACY_TOOLS=1")
	}
	var allDoc struct {
		Result struct {
			Tools []ToolDef `json:"tools"`
		} `json:"result"`
	}
	if err := json.Unmarshal(lrespAll, &allDoc); err != nil {
		t.Fatal(err)
	}
	if got := len(allDoc.Result.Tools); got != 32 {
		t.Fatalf("expected 32 MCP tools with TI_SHOW_LEGACY_TOOLS=1, got %d", got)
	}
	allNames := map[string]bool{}
	for _, td := range allDoc.Result.Tools {
		allNames[td.Name] = true
	}
	for _, want := range legacy {
		if !allNames[want] {
			t.Fatalf("legacy tool %q missing when TI_SHOW_LEGACY_TOOLS=1", want)
		}
	}
}

type errWriter struct{}

func (errWriter) Write([]byte) (int, error) { return 0, errors.New("broken pipe") }

func TestWave49_IdleForStartsAtZero(t *testing.T) {
	srv := NewServer(&search.Engine{}, nil)
	if d := srv.IdleFor(); d < 0 || d > 5*time.Second {
		t.Fatalf("expected IdleFor right after NewServer to be near 0, got %v", d)
	}
}

func TestWave49_ServeReaderWriterExitsCleanly(t *testing.T) {
	srv := NewServer(&search.Engine{}, nil)

	// 1. Clean EOF returns nil promptly.
	var out bytes.Buffer
	pingLine := `{"jsonrpc":"2.0","id":1,"method":"ping"}` + "\n"
	if err := srv.ServeReaderWriter(context.Background(), strings.NewReader(pingLine), &out); err != nil {
		t.Fatalf("EOF returned error: %v", err)
	}
	if !strings.Contains(out.String(), `"id":1`) {
		t.Fatalf("expected ping response, got %q", out.String())
	}

	// 2. Context cancellation unblocks even when reader is blocked forever.
	pr, pw := io.Pipe()
	defer pw.Close()
	defer pr.Close()
	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- srv.ServeReaderWriter(ctx, pr, &bytes.Buffer{}) }()
	cancel()
	select {
	case err := <-done:
		if err != nil {
			t.Fatalf("ctx cancel returned error: %v", err)
		}
	case <-time.After(2 * time.Second):
		t.Fatalf("ServeReaderWriter stayed blocked after ctx cancel")
	}

	// 3. Broken stdout pipe exits promptly without looping.
	if err := srv.ServeReaderWriter(context.Background(), strings.NewReader(pingLine+pingLine), errWriter{}); err != nil {
		t.Fatalf("broken pipe returned error: %v", err)
	}
}

func TestWave51_SearchEmptyQueryBrowse(t *testing.T) {
	// 1. Bare engine: empty-query search must not panic or return isError=true.
	bare := NewServer(&search.Engine{}, nil)
	for _, payload := range []string{
		`{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"search","arguments":{"queries":[""]}}}`,
		`{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"search","arguments":{"queries":[]}}}`,
		`{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"search","arguments":{"days":7}}}`,
	} {
		raw, ok := bare.HandleJSONRPC([]byte(payload))
		if !ok {
			t.Fatalf("expected response for %s", payload)
		}
		var doc struct {
			Result struct {
				IsError bool `json:"isError"`
				Content []struct {
					Text string `json:"text"`
				} `json:"content"`
			} `json:"result"`
		}
		if err := json.Unmarshal(raw, &doc); err != nil {
			t.Fatal(err)
		}
		if doc.Result.IsError {
			t.Fatalf("empty-query search returned isError=true: %s", string(raw))
		}
		if len(doc.Result.Content) == 0 || !strings.Contains(doc.Result.Content[0].Text, "BROWSE MANIFEST") {
			t.Fatalf("expected BROWSE MANIFEST output, got %s", string(raw))
		}
	}

	// 2. Verify read_media description no longer advertises raw local paths.
	for _, td := range bare.ToolDefs() {
		if td.Name == "read_media" && strings.Contains(strings.ToLower(td.Description), "local path") {
			t.Fatalf("read_media description still mentions local paths: %q", td.Description)
		}
	}

	// 3. Full SQLite purity check: watched keep + enabled YT included; ad, non-watchlist, disabled YT excluded.
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w51.sqlite"), false)
	if err != nil {
		t.Skipf("sqlite unavailable: %v", err)
	}
	defer db.Close()
	for _, ddl := range []string{
		`CREATE TABLE watchlist (handle TEXT PRIMARY KEY)`,
		`CREATE TABLE tweets (tweet_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, raw_text TEXT, clean_text TEXT, posted_at TEXT, posted_ts INTEGER, content_state TEXT DEFAULT 'complete', ai_class TEXT, ai_summary TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE articles (article_id TEXT PRIMARY KEY, url TEXT, author_id TEXT, author_handle TEXT, author_name TEXT, title TEXT, text TEXT, raw_text TEXT, published_at TEXT, published_ts INTEGER, collected_at TEXT, content_state TEXT DEFAULT 'complete', ai_summary TEXT, unread_media INTEGER DEFAULT 0)`,
		`CREATE TABLE youtube_channels (channel_id TEXT PRIMARY KEY, author_id TEXT, name TEXT, handle TEXT, enabled INTEGER DEFAULT 1)`,
		`CREATE TABLE videos (video_id TEXT PRIMARY KEY, channel_id TEXT, url TEXT, title TEXT, published_at TEXT, discovered_at TEXT, published_ts INTEGER, transcript_status TEXT)`,
		`CREATE TABLE transcripts (video_id TEXT NOT NULL, language TEXT NOT NULL, is_generated INTEGER NOT NULL, text TEXT, content_state TEXT DEFAULT 'complete', PRIMARY KEY (video_id, language, is_generated))`,
	} {
		if err := db.Exec(ddl); err != nil {
			t.Fatalf("ddl %q: %v", ddl, err)
		}
	}
	now := time.Now().Unix() - 300
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('watched_expert')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,ai_class,ai_summary) VALUES ('t_ok','@watched_expert','Cold email deliverability stack','2026-12-15',?,'keep','Deliverability stack summary')`, now)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,ai_class,ai_summary) VALUES ('t_ad','@watched_expert','Promo webinar','2026-12-15',?,'ad','Ad promo')`, now)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id,author_handle,clean_text,posted_at,posted_ts,ai_class,ai_summary) VALUES ('t_stranger','@stranger','Noise tweet','2026-12-15',?,'keep','Stranger noise')`, now)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_on','yt:on','Enabled Ch','@enabledch',1)`)
	_, _ = db.ExecArgs(`INSERT INTO youtube_channels VALUES ('ch_off','yt:off','Disabled Ch','@disabledch',0)`)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_on','ch_on','https://youtu.be/vid_on','Enabled Outbound Video','2026-12-15','2026-12-15',?,'complete')`, now)
	_, _ = db.ExecArgs(`INSERT INTO videos VALUES ('vid_off','ch_off','https://youtu.be/vid_off','Disabled Leak Video','2026-12-15','2026-12-15',?,'complete')`, now)

	srv := NewServer(&search.Engine{DB: db, DataDir: dir}, nil)
	req := `{"jsonrpc":"2.0","id":20,"method":"tools/call","params":{"name":"search","arguments":{"queries":[""],"days":7,"limit":10}}}`
	raw, ok := srv.HandleJSONRPC([]byte(req))
	if !ok {
		t.Fatalf("expected response")
	}
	var res struct {
		Result struct {
			IsError bool `json:"isError"`
			Content []struct {
				Text string `json:"text"`
			} `json:"content"`
		} `json:"result"`
	}
	if err := json.Unmarshal(raw, &res); err != nil {
		t.Fatal(err)
	}
	if res.Result.IsError {
		t.Fatalf("unexpected isError=true: %s", string(raw))
	}
	txt := res.Result.Content[0].Text
	for _, want := range []string{"BROWSE MANIFEST", "tweet:t_ok", "youtube:vid_on"} {
		if !strings.Contains(txt, want) {
			t.Fatalf("missing %q in:\n%s", want, txt)
		}
	}
	for _, forbid := range []string{"tweet:t_ad", "tweet:t_stranger", "youtube:vid_off"} {
		if strings.Contains(txt, forbid) {
			t.Fatalf("leaked %q in:\n%s", forbid, txt)
		}
	}
}
