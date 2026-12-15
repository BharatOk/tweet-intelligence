package httpapi

import (
	"encoding/json"
	"strconv"
	"strings"
)

// handlePins serves GET /v1/pins, POST /v1/pins, and DELETE /v1/pins?ref=...
// for persistent GTM Playbooks shared between the Dashboard and MCP agents.
func (s *Server) handlePins(w *Response, r *Request) {
	switch r.Method {
	case httpMethodGet:
		tag := strings.TrimSpace(r.Query.Get("tag"))
		limit := 50
		if raw := strings.TrimSpace(r.Query.Get("limit")); raw != "" {
			if n, err := strconv.Atoi(raw); err == nil && n > 0 {
				limit = n
			}
		}
		pins := s.eng.ListPins(tag, limit)
		writeSuccess(w, map[string]any{
			"pins":  pins,
			"count": len(pins),
		})

	case httpMethodPost:
		var body struct {
			Ref  string `json:"ref"`
			Note string `json:"note"`
			Tag  string `json:"tag"`
		}
		if err := json.Unmarshal(r.Body, &body); err != nil {
			writeError(w, 400, "INVALID_JSON", "Invalid JSON body", nil)
			return
		}
		rec, err := s.eng.PinItem(body.Ref, body.Note, body.Tag)
		if err != nil {
			writeError(w, 400, "PIN_FAILED", err.Error(), nil)
			return
		}
		writeSuccess(w, map[string]any{"pin": rec})

	case "DELETE":
		ref := strings.TrimSpace(r.Query.Get("ref"))
		if ref == "" && len(r.Body) > 0 {
			var body struct {
				Ref string `json:"ref"`
			}
			if json.Unmarshal(r.Body, &body) == nil {
				ref = strings.TrimSpace(body.Ref)
			}
		}
		if ref == "" {
			writeError(w, 400, "MISSING_REF", "ref query parameter or body field is required", nil)
			return
		}
		removed, err := s.eng.UnpinItem(ref)
		if err != nil {
			writeError(w, 400, "UNPIN_FAILED", err.Error(), nil)
			return
		}
		writeSuccess(w, map[string]any{"ref": ref, "removed": removed})

	default:
		writeError(w, 405, "METHOD_NOT_ALLOWED", "Use GET, POST, or DELETE", nil)
	}
}
