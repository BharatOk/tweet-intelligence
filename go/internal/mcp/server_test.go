package mcp

import (
	"encoding/json"
	"testing"

	"tweet-intelligence/internal/search"
)

func TestInitializeAndToolsList(t *testing.T) {
	srv := NewServer(&search.Engine{}, nil)

	initReq := `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","clientInfo":{"name":"test"}}}`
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
	if len(listDoc.Result.Tools) < 21 {
		t.Fatalf("expected >= 21 MCP tools, got %d", len(listDoc.Result.Tools))
	}
	names := map[string]bool{}
	for _, td := range listDoc.Result.Tools {
		names[td.Name] = true
	}
	for _, want := range []string{
		"search", "pull", "narrow", "list_boxes", "research", "read_source",
		"related_content", "list_experts", "whats_new", "daily_brief", "weekly_pulse", "archive_status", "errors",
		"search_tweets", "get_thread", "get_article", "get_recent_tweets", "get_tweets_by_author",
		"search_youtube_transcripts", "get_video_transcript", "get_channel_videos", "search_all",
	} {
		if !names[want] {
			t.Fatalf("missing MCP tool %q", want)
		}
	}
}
