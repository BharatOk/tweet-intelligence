//go:build !ti_mcp

package mcp

import (
	"context"
	"fmt"
	"sync/atomic"
	"time"
)

var sessionSeq atomic.Uint64

func nextSessionID() string {
	n := sessionSeq.Add(1)
	return fmt.Sprintf("%x%06x", time.Now().UnixNano(), n)
}

// ServeSSEStream streams MCP SSE events until ctx closes. writeRaw must flush immediately.
func (s *Server) ServeSSEStream(ctx context.Context, writeRaw func([]byte) error) {
	sid := nextSessionID()
	ch := make(chan []byte, 32)
	s.mu.Lock()
	s.sessions[sid] = ch
	s.mu.Unlock()
	if s.onActivity != nil {
		s.onActivity(1)
		defer s.onActivity(-1)
	}
	defer func() {
		s.mu.Lock()
		delete(s.sessions, sid)
		s.mu.Unlock()
	}()

	if err := writeRaw([]byte(fmt.Sprintf("event: endpoint\ndata: /messages?session_id=%s\n\n", sid))); err != nil {
		return
	}

	ping := time.NewTicker(25 * time.Second)
	defer ping.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case msg := <-ch:
			if err := writeRaw([]byte(fmt.Sprintf("event: message\ndata: %s\n\n", string(msg)))); err != nil {
				return
			}
		case <-ping.C:
			if err := writeRaw([]byte(": ping\n\n")); err != nil {
				return
			}
		}
	}
}

// HandleMessagePost handles POST /messages?session_id=... without importing net/http.
func (s *Server) HandleMessagePost(sid string, body []byte) (int, []byte) {
	if sid == "" {
		return 400, []byte("session_id required")
	}
	s.mu.Lock()
	ch := s.sessions[sid]
	s.mu.Unlock()
	if ch == nil {
		return 404, []byte("unknown session_id")
	}
	resp, hasResp := s.HandleJSONRPC(body)
	if hasResp {
		select {
		case ch <- resp:
		default:
			return 503, []byte(`{"error":"session_queue_full"}`)
		}
	}
	return 202, []byte("Accepted")
}

// HandleMCPPost handles Streamable HTTP JSON-RPC POST /mcp.
func (s *Server) HandleMCPPost(body []byte) (int, []byte) {
	resp, hasResp := s.HandleJSONRPC(body)
	if !hasResp {
		return 202, nil
	}
	return 200, resp
}
