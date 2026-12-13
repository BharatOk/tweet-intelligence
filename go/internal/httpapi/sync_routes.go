//go:build !ti_mcp

package httpapi

import (
	"encoding/json"
	"strings"

	llmpkg "tweet-intelligence/internal/llm"
	"tweet-intelligence/internal/youtube"
)

func (s *Server) handleYoutubeSync(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "POST only", nil)
		return
	}
	var body struct {
		ChannelIDs     []string `json:"channel_ids"`
		MaxTranscripts int      `json:"max_transcripts"`
	}
	_ = json.Unmarshal(r.Body, &body)
	stats, err := youtube.SyncYouTube(s.eng, body.ChannelIDs, body.MaxTranscripts)
	if err != nil {
		writeError(w, 500, "YOUTUBE_SYNC_ERROR", err.Error(), nil)
		return
	}
	writeSuccess(w, stats)
}

func (s *Server) handleChannelSync(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "POST only", nil)
		return
	}
	rest := strings.TrimPrefix(r.Path, "/v1/channels/")
	cid := strings.TrimSuffix(rest, "/sync")
	cid = strings.Trim(cid, "/")
	if cid == "" {
		writeError(w, 400, "INVALID_CHANNEL", "channel id required", nil)
		return
	}
	stats, err := youtube.SyncYouTube(s.eng, []string{cid}, 25)
	if err != nil {
		writeError(w, 500, "YOUTUBE_SYNC_ERROR", err.Error(), nil)
		return
	}
	writeSuccess(w, stats)
}

func (s *Server) handleLlmDrain(w *Response, r *Request) {
	if r.Method != httpMethodPost {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "POST only", nil)
		return
	}
	var body struct {
		Limit int `json:"limit"`
	}
	_ = json.Unmarshal(r.Body, &body)
	cfg, err := llmpkg.LoadConfig(s.eng.DataDir)
	if err != nil {
		writeError(w, 500, "LLM_DRAIN_ERROR", err.Error(), nil)
		return
	}
	stats, err := llmpkg.Drain(s.eng, cfg, body.Limit)
	if err != nil {
		writeError(w, 500, "LLM_DRAIN_ERROR", err.Error(), nil)
		return
	}
	writeSuccess(w, stats)
}
