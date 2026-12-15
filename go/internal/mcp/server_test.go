package mcp

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"strings"
	"testing"
	"time"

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
