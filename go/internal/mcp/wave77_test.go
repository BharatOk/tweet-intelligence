package mcp

import (
	"encoding/json"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

func TestWave77ResearchSchemaAndQueryAlias(t *testing.T) {
	dir := t.TempDir()
	db, err := sqlite.Open(filepath.Join(dir, "w77_mcp.sqlite"), false)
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
		`CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61')`,
	} {
		if err := db.Exec(ddl); err != nil {
			t.Fatalf("ddl %q: %v", ddl, err)
		}
	}
	now := time.Now().Unix() - 120
	_, _ = db.ExecArgs(`INSERT INTO watchlist(handle) VALUES ('coldemailchris')`)
	_, _ = db.ExecArgs(`INSERT INTO tweets(tweet_id,url,author_id,author_handle,clean_text,posted_at,posted_ts,ai_class) VALUES ('t_w77_1','https://x.com/coldemailchris/status/1','x:1','@coldemailchris','Cold email deliverability warmup checklist','2026-12-18T00:00:00Z',?,'keep')`, now)
	_, _ = db.ExecArgs(`INSERT INTO fts(kind, ext_id, title, author, body) VALUES ('tweet','t_w77_1','','@coldemailchris','Cold email deliverability warmup checklist')`)

	srv := NewServer(&search.Engine{DB: db, DataDir: dir}, nil)

	// 1. tools/list: research must NOT list "questions" in required.
	listRaw, ok := srv.HandleJSONRPC([]byte(`{"jsonrpc":"2.0","id":1,"method":"tools/list"}`))
	if !ok {
		t.Fatalf("expected tools/list response")
	}
	var listDoc struct {
		Result struct {
			Tools []ToolDef `json:"tools"`
		} `json:"result"`
	}
	if err := json.Unmarshal(listRaw, &listDoc); err != nil {
		t.Fatalf("unmarshal tools/list: %v", err)
	}
	foundResearch := false
	for _, td := range listDoc.Result.Tools {
		if td.Name == "research" {
			foundResearch = true
			if reqVal, hasReq := td.InputSchema["required"]; hasReq && reqVal != nil {
				if reqSlice, ok := reqVal.([]any); ok {
					for _, item := range reqSlice {
						if s, _ := item.(string); s == "questions" {
							t.Fatalf("research tool schema must not require 'questions', got required=%v", reqSlice)
						}
					}
				}
			}
			break
		}
	}
	if !foundResearch {
		t.Fatalf("research tool missing from tools/list")
	}

	// 2. research(query=...) succeeds with isError=false.
	qRaw, ok := srv.HandleJSONRPC([]byte(`{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"research","arguments":{"query":"cold email deliverability"}}}`))
	if !ok {
		t.Fatalf("expected response for research(query=...)")
	}
	var qRes struct {
		Result struct {
			IsError bool `json:"isError"`
			Content []struct {
				Text string `json:"text"`
			} `json:"content"`
		} `json:"result"`
	}
	if err := json.Unmarshal(qRaw, &qRes); err != nil {
		t.Fatalf("unmarshal research(query=...) response: %v", err)
	}
	if qRes.Result.IsError {
		t.Fatalf("expected research(query=...) isError=false, got true: %s", string(qRaw))
	}

	// 3. research({}) returns isError=true with actionable guidance.
	eRaw, ok := srv.HandleJSONRPC([]byte(`{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"research","arguments":{}}}`))
	if !ok {
		t.Fatalf("expected response for research({})")
	}
	var eRes struct {
		Result struct {
			IsError bool `json:"isError"`
			Content []struct {
				Text string `json:"text"`
			} `json:"content"`
		} `json:"result"`
	}
	if err := json.Unmarshal(eRaw, &eRes); err != nil {
		t.Fatalf("unmarshal research({}) response: %v", err)
	}
	if !eRes.Result.IsError {
		t.Fatalf("expected research({}) isError=true, got false: %s", string(eRaw))
	}
	if len(eRes.Result.Content) == 0 || !strings.Contains(eRes.Result.Content[0].Text, "Provide at least one research question via 'questions' or 'query'.") {
		t.Fatalf("unexpected error text for research({}): %s", string(eRaw))
	}
}
