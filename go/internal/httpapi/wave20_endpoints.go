//go:build !ti_mcp

package httpapi

import (
	"encoding/json"
	"fmt"
	stdhtml "html"
	"net/url"
	"regexp"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/curlx"
	llmpkg "tweet-intelligence/internal/llm"
	"tweet-intelligence/internal/sqlite"
)

// ---- POST /v1/channels/resolve (Wave 20 P0-1; mirrors Python channels.py) ----

var (
	ucIDRe           = regexp.MustCompile(`^UC[a-zA-Z0-9_-]{22}$`)
	credsInURLRe     = regexp.MustCompile(`(?i)https?://[^/\s@]+:[^/\s@]+@`)
	videoLinkRe      = regexp.MustCompile(`(?i)youtube\.com/watch\?|youtu\.be/|youtube\.com/shorts/|youtube\.com/live/|youtube\.com/embed/`)
	handleNameRe     = regexp.MustCompile(`^[\w.-]+$`)
	channelPathRe    = regexp.MustCompile(`^/channel/(UC[\w-]{22})(?:/.*)?$`)
	metaChannelIDRe  = regexp.MustCompile(`(?:itemprop|name|property)="(?:channelId|identifier)"\s+content="(UC[^"]+)"|content="(UC[^"]+)"\s+(?:itemprop|name|property)="(?:channelId|identifier)"`)
	canonicalChRe    = regexp.MustCompile(`href="https://(?:www\.)?youtube\.com/channel/(UC[\w-]{22})/?"`)
	ogTitleRe        = regexp.MustCompile(`property="og:title"\s+content="([^"]+)"|content="([^"]+)"\s+property="og:title"`)
	pageTitleRe      = regexp.MustCompile(`(?s)<title>(.*?)</title>`)
	handleURLRe      = regexp.MustCompile(`^https?://(?:www\.)?youtube\.com/@([\w.-]+)/?$`)
	ytInitialDataRe  = regexp.MustCompile(`(?:var\s+)?ytInitialData\s*=\s*`)
	httpStatusPrefix = regexp.MustCompile(`^HTTP (\d+):`)
)

const resolveUA = "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

func (s *Server) handleChannelResolve(w *Response, r *Request) {
	inputStr := ""
	if r.Method == httpMethodPost {
		var body map[string]any
		if json.Unmarshal(r.Body, &body) == nil {
			for _, k := range []string{"input", "input_str", "url"} {
				if v, ok := body[k].(string); ok && v != "" {
					inputStr = v
					break
				}
			}
		}
	} else {
		inputStr = r.Query.Get("input_str")
		if inputStr == "" {
			inputStr = r.Query.Get("input")
		}
		if inputStr == "" {
			inputStr = r.Query.Get("url")
		}
	}
	if strings.TrimSpace(inputStr) == "" {
		writeError(w, 400, "INVALID_INPUT", "Channel input string is required.", nil)
		return
	}
	resolved, code, errMsg := resolveChannelInput(inputStr)
	if errMsg != "" {
		writeError(w, 400, code, errMsg, nil)
		return
	}
	writeSuccess(w, resolved)
}

func resolveChannelInput(inputStr string) (map[string]any, string, string) {
	errWith := func(code, msg string) (map[string]any, string, string) {
		return nil, code, msg
	}
	cleaned := strings.TrimSpace(inputStr)
	if cleaned == "" {
		return errWith("INVALID_INPUT", "Channel input cannot be empty.")
	}
	if len(cleaned) > 2048 {
		return errWith("INPUT_TOO_LONG", "Channel input exceeds maximum length of 2048 characters.")
	}
	if credsInURLRe.MatchString(cleaned) {
		return errWith("CREDENTIALS_REJECTED", "URL must not contain credentials.")
	}
	if videoLinkRe.MatchString(cleaned) {
		return errWith("VIDEO_LINK_REJECTED", "Paste a channel link, not a video link")
	}
	var targetURL, targetHandle, directID string
	if strings.HasPrefix(cleaned, "@") {
		handleName := strings.TrimSpace(cleaned[1:])
		if !handleNameRe.MatchString(handleName) {
			return errWith("INVALID_CHANNEL_INPUT", "Invalid YouTube handle format: "+cleaned)
		}
		targetHandle = "@" + handleName
		targetURL = "https://www.youtube.com/" + targetHandle
	} else if strings.HasPrefix(cleaned, "UC") && len(cleaned) == 24 && ucIDRe.MatchString(cleaned) {
		directID = cleaned
		targetURL = "https://www.youtube.com/channel/" + directID
	} else {
		u, err := url.Parse(cleaned)
		if err != nil || !strings.EqualFold(u.Scheme, "https") {
			return errWith("INVALID_CHANNEL_INPUT", "Only HTTPS URLs are accepted.")
		}
		if u.User != nil {
			return errWith("CREDENTIALS_REJECTED", "URL must not contain credentials.")
		}
		host := strings.ToLower(strings.Split(u.Host, ":")[0])
		if host != "youtube.com" && host != "www.youtube.com" && host != "m.youtube.com" {
			return errWith("INVALID_CHANNEL_INPUT", "Unsupported host '"+host+"'. Only youtube.com domains are accepted.")
		}
		path := strings.TrimSuffix(u.Path, "/")
		if m := channelPathRe.FindStringSubmatch(path); m != nil {
			directID = m[1]
			targetURL = "https://www.youtube.com/channel/" + directID
		} else if strings.HasPrefix(path, "/@") {
			hName := strings.Split(path[2:], "/")[0]
			targetHandle = "@" + hName
			targetURL = "https://www.youtube.com/" + targetHandle
		} else if strings.HasPrefix(path, "/c/") || strings.HasPrefix(path, "/user/") {
			targetURL = "https://www.youtube.com" + path
		} else {
			return errWith("INVALID_CHANNEL_INPUT", "Invalid YouTube channel URL path: "+path)
		}
	}

	htmlContent := ""
	code, body, ferr := curlx.Do("GET", targetURL, []string{resolveUA, "Accept-Language: en-US"}, nil, 60)
	if ferr == nil && code < 400 && len(body) > 0 {
		htmlContent = string(body)
	}
	extractedID := directID
	var extractedName, extractedHandle, avatarURL string
	if htmlContent != "" {
		metaID, name, handle, avatar, perr := parseChannelMetadata(htmlContent)
		if perr != "" {
			return errWith("INVALID_CHANNEL_INPUT", perr)
		}
		if metaID != "" {
			if directID != "" && metaID != directID {
				return errWith("INVALID_CHANNEL_INPUT", "Channel page identity does not match the requested canonical ID.")
			}
			extractedID = metaID
			extractedName = name
			avatarURL = avatar
			if handle != "" {
				extractedHandle = handle
			}
		}
	}
	if extractedHandle == "" {
		extractedHandle = targetHandle
	}
	if extractedID == "" {
		return errWith("INVALID_CHANNEL_INPUT", "Could not resolve canonical YouTube channel ID from '"+cleaned+"'.")
	}
	canonicalName := extractedName
	if canonicalName == "" {
		canonicalName = extractedHandle
	}
	if canonicalName == "" {
		canonicalName = extractedID
	}
	var handleVal any
	if extractedHandle != "" {
		handleVal = extractedHandle
	}
	out := map[string]any{
		"channel_id":    extractedID,
		"canonical_url": "https://www.youtube.com/channel/" + extractedID,
		"title":         canonicalName,
		"handle":        handleVal,
		"rss_url":       "https://www.youtube.com/feeds/videos.xml?channel_id=" + extractedID,
		"verified_at":   time.Now().UTC().Format(time.RFC3339),
	}
	if avatarURL != "" {
		out["avatar_url"] = avatarURL
	}
	return out, "", ""
}

// parseChannelMetadata mirrors Python _parse_html_metadata via regex + ytInitialData decode.
func parseChannelMetadata(htmlContent string) (channelID, name, handle, avatar, errMsg string) {
	ids := map[string]bool{}
	for _, m := range metaChannelIDRe.FindAllStringSubmatch(htmlContent, -1) {
		for _, g := range m[1:] {
			if g != "" {
				ids[g] = true
			}
		}
	}
	for _, m := range canonicalChRe.FindAllStringSubmatch(htmlContent, -1) {
		ids[m[1]] = true
	}
	var renderer map[string]any
	if loc := ytInitialDataRe.FindStringIndex(htmlContent); loc != nil {
		dec := json.NewDecoder(strings.NewReader(htmlContent[loc[1]:]))
		var data map[string]any
		if dec.Decode(&data) == nil {
			if md, ok := data["metadata"].(map[string]any); ok {
				if rm, ok := md["channelMetadataRenderer"].(map[string]any); ok {
					renderer = rm
				}
			}
		}
	}
	bound := map[string]any{}
	if renderer != nil {
		if ext, _ := renderer["externalId"].(string); ext != "" {
			ids[ext] = true
		}
	}
	valid := map[string]bool{}
	for id := range ids {
		if ucIDRe.MatchString(id) {
			valid[id] = true
		}
	}
	if len(valid) > 1 {
		return "", "", "", "", "Channel page identity conflict."
	}
	for id := range valid {
		channelID = id
	}
	if renderer != nil {
		if ext, _ := renderer["externalId"].(string); ext == channelID && channelID != "" {
			bound = renderer
		}
		if av, ok := bound["avatar"].(map[string]any); ok {
			if ths, ok := av["thumbnails"].([]any); ok && len(ths) > 0 {
				if t0, ok := ths[0].(map[string]any); ok {
					avatar, _ = t0["url"].(string)
				}
			}
		}
	}
	if v, _ := bound["title"].(string); v != "" {
		name = v
	} else if m := ogTitleRe.FindStringSubmatch(htmlContent); m != nil {
		name = m[1]
		if name == "" {
			name = m[2]
		}
	} else if m := pageTitleRe.FindStringSubmatch(htmlContent); m != nil {
		name = m[1]
	}
	name = strings.TrimSpace(stdhtml.UnescapeString(name))
	name = strings.TrimSpace(strings.TrimSuffix(name, " - YouTube"))
	candidates := []string{"", "", ""}
	if bound != nil {
		candidates[0], _ = bound["vanityChannelUrl"].(string)
	}
	if m := canonicalChRe.FindString(htmlContent); m != "" {
		candidates[1] = m
	}
	if m := ogTitleRe.FindString(htmlContent); m != "" {
		_ = m
	}
	// og:url / canonical handle URLs anywhere in head are rare; vanity covers the bound case.
	for _, cand := range candidates {
		if cand == "" {
			continue
		}
		if mm := handleURLRe.FindStringSubmatch(cand); mm != nil {
			handle = "@" + mm[1]
			break
		}
	}
	if handle == "" {
		if mm := regexp.MustCompile(`https?://(?:www\.)?youtube\.com/@([\w.-]+)/?`).FindStringSubmatch(htmlContent); mm != nil {
			// Only trust a handle URL found early in the page (head/canonical area is
			// not reliably delimited by regex); bound renderer above is authoritative.
			_ = mm
		}
	}
	return channelID, name, handle, avatar, ""
}

// ---- POST /v1/llm/test (Wave 20 P1-1) ----

func scrubSecretKeys(s string, keys ...string) string {
	for _, k := range keys {
		if k != "" {
			s = strings.ReplaceAll(s, k, "***")
		}
	}
	return s
}

func (s *Server) handleLlmTest(w *Response, r *Request) {
	cfg, err := llmpkg.LoadConfig(s.eng.DataDir)
	model := ""
	if cfg != nil {
		model = cfg.Model
		if lay := cfg.Layers["test"]; lay["model"] != "" {
			model = lay["model"]
		}
	}
	if err != nil || cfg == nil {
		writeSuccess(w, map[string]any{
			"success": false, "ok": false, "provider": "", "model": model,
			"latency_ms": 0, "status": nil, "message": "LLM config load failed.", "error": "LLM config load failed.",
		})
		return
	}
	isAgy := strings.EqualFold(strings.TrimSpace(cfg.Provider), "agy")
	if !isAgy && strings.TrimSpace(cfg.APIKey) == "" {
		writeError(w, 400, "LLM_NOT_CONFIGURED", "Add an API key in Settings first.", nil)
		return
	}
	// Bound the agy adapter wait for a test call (settings agy_timeout targets
	// long drains). Clone so CallLLM's fallback-key swap stays local.
	testCfg := *cfg
	if testCfg.AgyTimeoutSeconds <= 0 || testCfg.AgyTimeoutSeconds > 300 {
		testCfg.AgyTimeoutSeconds = 300
	}
	cfg = &testCfg
	start := time.Now()
	text, callErr := llmpkg.CallLLM(cfg, "test", map[string]string{}, "Reply with the single word OK.")
	latency := time.Since(start).Milliseconds()
	if callErr != nil {
		msg := scrubSecretKeys(callErr.Error(), cfg.APIKey, cfg.FallbackAPIKey)
		if len(msg) > 300 {
			msg = msg[:300]
		}
		var statusVal any
		if m := httpStatusPrefix.FindStringSubmatch(msg); m != nil {
			var n int
			fmtSscanf(m[1], &n)
			statusVal = n
		}
		writeSuccess(w, map[string]any{
			"success": false, "ok": false, "provider": cfg.Provider, "model": model,
			"latency_ms": latency, "status": statusVal, "message": msg, "error": msg,
		})
		return
	}
	reply := text
	if len(reply) > 200 {
		reply = reply[:200]
	}
	writeSuccess(w, map[string]any{
		"success": true, "ok": true, "provider": cfg.Provider, "model": model,
		"latency_ms": latency, "status": 200, "reply": reply,
	})
}

func fmtSscanf(s string, n *int) {
	_, _ = fmt.Sscanf(s, "%d", n)
}

// canonicalHandleHTTP mirrors search.CanonicalHandle for local ingest paths
// in this package: single leading "@", trimmed, case preserved.
func canonicalHandleHTTP(s string) string {
	t := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(s), "@"))
	if t == "" {
		return ""
	}
	return "@" + t
}

// ---- POST /v1/topic-boxes/rebuild (Wave 20 P1-1) ----

func (s *Server) handleTopicBoxesRebuild(w *Response, r *Request) {
	var payload struct {
		VideoIDs []string `json:"video_ids"`
	}
	if len(r.Body) > 0 {
		_ = json.Unmarshal(r.Body, &payload)
	}
	var ids []string
	for _, v := range payload.VideoIDs {
		if t := strings.TrimSpace(v); t != "" {
			ids = append(ids, t)
		}
	}
	if len(ids) == 0 {
		n, err := s.wipeBoxes(nil)
		if err != nil {
			writeError(w, 500, "REBUILD_FAILED", scrubSecretKeys(err.Error()), nil)
			return
		}
		writeSuccess(w, map[string]any{"boxes_wiped_for_transcripts": n})
		return
	}
	keys := []boxKey{}
	seenVid := map[string]bool{}
	ph := strings.Repeat("?,", len(ids))
	ph = ph[:len(ph)-1]
	q := "SELECT video_id, language, is_generated FROM transcripts WHERE video_id IN (" + ph + ")"
	args := make([]any, len(ids))
	for i, id := range ids {
		args[i] = id
	}
	_ = s.eng.DB.Query(q, func(st *sqlite.Stmt) error {
		vid := st.ColumnText(0)
		keys = append(keys, boxKey{vid: vid, lang: st.ColumnText(1), gen: st.ColumnInt64(2)})
		seenVid[vid] = true
		return nil
	}, args...)
	n, err := s.wipeBoxes(keys)
	if err != nil {
		writeError(w, 500, "REBUILD_FAILED", scrubSecretKeys(err.Error()), nil)
		return
	}
	matched := make([]string, 0, len(seenVid))
	for vid := range seenVid {
		matched = append(matched, vid)
	}
	sort.Strings(matched)
	writeSuccess(w, map[string]any{"boxes_wiped_for_transcripts": n, "video_ids": matched})
}

type boxKey struct {
	vid, lang string
	gen       int64
}

// wipeBoxes clears saved Topic Boxes (topic_boxes/box_sig/box_valid) for all
// transcripts (keys == nil) or only the given tracks. Mirrors Python
// llm_queue.wipe_boxes: transcript text/spans are untouched; the drain queue
// rebuilds boxes from stored chunks afterwards.
func (s *Server) wipeBoxes(keys []boxKey) (int64, error) {
	if keys == nil {
		return s.eng.DB.ExecArgs("UPDATE transcripts SET topic_boxes=NULL, box_sig=NULL, box_valid=0 WHERE (topic_boxes IS NOT NULL AND topic_boxes!='') OR box_valid=1")
	}
	if len(keys) == 0 {
		return 0, nil
	}
	parts := make([]string, 0, len(keys))
	args := make([]any, 0, len(keys)*3)
	for _, k := range keys {
		parts = append(parts, "(video_id=? AND language=? AND is_generated=?)")
		args = append(args, k.vid, k.lang, k.gen)
	}
	q := "UPDATE transcripts SET topic_boxes=NULL, box_sig=NULL, box_valid=0 WHERE ((topic_boxes IS NOT NULL AND topic_boxes!='') OR box_valid=1) AND (" + strings.Join(parts, " OR ") + ")"
	return s.eng.DB.ExecArgs(q, args...)
}

// ---- POST /v1/rejected-posts/{id}/restore (Wave 20 P1-1) ----

func (s *Server) handleRejectedRestore(w *Response, r *Request) {
	id := strings.TrimSpace(strings.TrimSuffix(strings.TrimPrefix(r.Path, "/v1/rejected-posts/"), "/restore"))
	id = strings.TrimSuffix(id, "/")
	if id == "" || strings.Contains(id, "/") {
		writeError(w, 404, "NOT_REJECTED", "Post '"+id+"' is not a rejected post.", nil)
		return
	}
	now := time.Now().UTC().Format(time.RFC3339)
	n, err := s.eng.DB.ExecArgs("UPDATE tweets SET ai_class='keep', ai_summary=NULL, ai_done_at=? WHERE tweet_id=? AND ai_class IN ('ad','story')", now, id)
	if err != nil {
		writeError(w, 500, "RESTORE_FAILED", scrubSecretKeys(err.Error()), nil)
		return
	}
	if n == 0 {
		writeError(w, 404, "NOT_REJECTED", "Post '"+id+"' is not a rejected post.", nil)
		return
	}
	writeSuccess(w, map[string]any{"restored": true})
}
