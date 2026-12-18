package httpapi

import (
	"encoding/json"
	"strconv"
	"strings"
)

func (s *Server) handleLinkedInExperts(w *Response, r *Request) {
	switch r.Method {
	case httpMethodGet:
		experts := s.eng.ListLinkedInExperts()
		writeSuccess(w, map[string]any{
			"experts": experts,
			"total":   len(experts),
		})
	case httpMethodPost:
		var body struct {
			ProfileURL  string `json:"profile_url"`
			Handle      string `json:"handle"`
			DisplayName string `json:"display_name"`
		}
		if len(r.Body) > 0 {
			if err := json.Unmarshal(r.Body, &body); err != nil {
				writeError(w, 400, "INVALID_JSON", "invalid request body", nil)
				return
			}
		}
		rawInput := strings.TrimSpace(body.ProfileURL)
		if rawInput == "" {
			rawInput = strings.TrimSpace(body.Handle)
		}
		if rawInput == "" {
			writeError(w, 400, "MISSING_HANDLE", "provide profile_url or handle", nil)
			return
		}
		rec, err := s.eng.UpsertLinkedInExpert(rawInput, body.DisplayName)
		if err != nil {
			writeError(w, 400, "INVALID_LINKEDIN_HANDLE", err.Error(), nil)
			return
		}
		writeSuccess(w, map[string]any{"expert": rec})
	default:
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET or POST", nil)
	}
}

func (s *Server) handleLinkedInStatus(w *Response, r *Request) {
	if r.Method != httpMethodGet {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET", nil)
		return
	}
	writeSuccess(w, s.eng.LinkedInStatus())
}

func (s *Server) handleLinkedInExpertByHandle(w *Response, r *Request) {
	rawHandle := strings.Trim(strings.TrimPrefix(r.Path, "/v1/linkedin/experts/"), "/")
	if rawHandle == "" {
		writeError(w, 400, "MISSING_HANDLE", "LinkedIn handle required", nil)
		return
	}
	switch r.Method {
	case "PATCH":
		var body struct {
			Enabled *bool `json:"enabled"`
		}
		if len(r.Body) == 0 || json.Unmarshal(r.Body, &body) != nil || body.Enabled == nil {
			writeError(w, 400, "INVALID_JSON", "provide JSON body with boolean enabled field", nil)
			return
		}
		rec, found, err := s.eng.SetLinkedInExpertEnabled(rawHandle, *body.Enabled)
		if err != nil {
			writeError(w, 400, "INVALID_LINKEDIN_HANDLE", err.Error(), nil)
			return
		}
		if !found {
			writeError(w, 404, "EXPERT_NOT_FOUND", "LinkedIn expert not found", nil)
			return
		}
		writeSuccess(w, map[string]any{"expert": rec})
	case "DELETE":
		slug, deleted, err := s.eng.DeleteLinkedInExpert(rawHandle)
		if err != nil {
			writeError(w, 400, "INVALID_LINKEDIN_HANDLE", err.Error(), nil)
			return
		}
		writeSuccess(w, map[string]any{
			"handle":  slug,
			"deleted": deleted,
		})
	default:
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use PATCH or DELETE", nil)
	}
}

func (s *Server) handleLinkedInPosts(w *Response, r *Request) {
	if r.Method != httpMethodGet {
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET", nil)
		return
	}
	handle := strings.TrimSpace(r.Query.Get("handle"))
	if handle == "" {
		handle = strings.TrimSpace(r.Query.Get("author"))
	}
	q := strings.TrimSpace(r.Query.Get("q"))
	limit := 50
	if v, err := strconv.Atoi(strings.TrimSpace(r.Query.Get("limit"))); err == nil && v > 0 {
		limit = v
	}
	offset := 0
	if v, err := strconv.Atoi(strings.TrimSpace(r.Query.Get("offset"))); err == nil && v >= 0 {
		offset = v
	}
	posts, total := s.eng.ListLinkedInPosts(handle, q, limit, offset)
	writeSuccess(w, map[string]any{
		"posts": posts,
		"total": total,
	})
}

func (s *Server) handleLinkedInSync(w *Response, r *Request) {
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
	stats := s.eng.SyncLinkedInFeed(body.FeedURL, body.FeedPath)
	writeSuccess(w, stats)
}
