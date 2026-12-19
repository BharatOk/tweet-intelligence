package mcp

import (
	"strings"
	"testing"
)

func TestWave103ToolSchemasAndBackpressure(t *testing.T) {
	s := &Server{sessions: map[string]chan []byte{}}
	defs := s.ToolDefs()
	byName := map[string]ToolDef{}
	for _, d := range defs {
		byName[d.Name] = d
	}

	// 1. search.InputSchema exposes query alias
	sProps := byName["search"].InputSchema["properties"].(map[string]any)
	if _, ok := sProps["query"]; !ok {
		t.Fatalf("search.InputSchema missing query alias")
	}

	// 2. research.InputSchema exposes bookmarked_only
	rProps := byName["research"].InputSchema["properties"].(map[string]any)
	if _, ok := rProps["bookmarked_only"]; !ok {
		t.Fatalf("research.InputSchema missing bookmarked_only")
	}

	// 3. search_tweets.historical description is tweet-specific, not error ledger
	stProps := byName["search_tweets"].InputSchema["properties"].(map[string]any)
	histDesc, _ := stProps["historical"].(map[string]any)["description"].(string)
	if strings.Contains(strings.ToLower(histDesc), "ledger") {
		t.Fatalf("search_tweets.historical still carries error-ledger description: %q", histDesc)
	}

	// 4. HandleMessagePost returns 503 when SSE session queue is full
	ch := make(chan []byte, 1)
	ch <- []byte("prefilled")
	s.sessions["full-sid"] = ch
	status, body := s.HandleMessagePost("full-sid", []byte(`{"jsonrpc":"2.0","id":1,"method":"ping"}`))
	if status != 503 || !strings.Contains(string(body), "session_queue_full") {
		t.Fatalf("expected 503 session_queue_full, got %d %q", status, string(body))
	}
}
