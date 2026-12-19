// Package llm implements the native Go LLM drain (Wave 11 P0-2): short-post
// classification, long-form descriptions, and YouTube topic boxes against the
// live settings.json provider (Gemini HTTP), mirroring
// backend/tweet_intelligence/llm.py + llm_queue.py prompts, parsers, and
// storage semantics. Outbound HTTPS goes through curl.exe (internal/curlx)
// so binaries stay free of net/http + crypto/*.
//
// Storage note: ti.sqlite has no ai_facets/ai_embeddings columns (those live
// in DuckDB/Python). Facet-line embeddings are therefore not written here;
// ai_summary/ai_class are the searchable description surface (manifests read
// them directly), and original-text vectors already exist in the IVF index.
package llm

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"tweet-intelligence/internal/curlx"
	"tweet-intelligence/internal/embed"
	"tweet-intelligence/internal/search"
	"tweet-intelligence/internal/sqlite"
)

const jsonBodyTemplate = `{"contents": [{"parts": [{"text": "{prompt}"}]}], "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json", "maxOutputTokens": 65535}}`

const defaultEndpoint = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
const defaultResponsePath = "candidates.0.content.parts.0.text"

var defaultPrompts = map[string]string{
	"topic_boxes": `You are indexing one long video transcript for a research archive used by sales/GTM agents.
Video: {video_title} (channel: {channel})

The transcript is split into numbered chunks (with timestamps). Read ALL of them, then decide how many DISTINCT
topics the video really contains (no preset number). For each topic write ONE specific one-line description of what is
actually said (concrete claims, tactics, numbers; never a generic label like "Introduction" or "Tips").

Rules:
- Assign every chunk to one or more topics. A chunk that touches two topics belongs in BOTH. Never force-fit.
- Chunks of the same topic that are far apart in the video belong in the same topic.
- Write each description as ONE complete sentence of at most 45 words, ending with a full stop. Never leave one unfinished.
- Every chunk id must appear in at least one topic. Anything truly unclassifiable goes in a topic whose description
  starts with "Unclassified".
Return ONLY JSON: {"topics":[{"description":"...","chunk_ids":[0,1,2]}]}

CHUNKS:
{chunks}`,
	"short_tweet": `You index X posts for a sales/GTM research archive used by autonomous agents.
For EACH post below decide a verdict:
- "ad": pure advertisement/promotion with NO actionable information at all.
- "story": a personal story, a general business story, or a joke, with NO specific, business-related, actionable information.
- "keep": anything else (a specific tactic, tool, number, benchmark, framework, reasoned opinion, or problem/solution).
For "keep": write "description": a SPECIFIC description of exactly what is said: the particular tactics, numbers, named tools/vendors,
the problem it solves and for whom. Do not quote the post. Write it so a search for the underlying GTM problem or solution would match it.
Also give short-phrase arrays "topics", "problems", "solutions", "tools" (empty array if none).
For "ad"/"story": "description" is ONE sentence saying why it was rejected; arrays empty.
Return ONLY JSON: {"results":[{"id":"...","verdict":"keep|ad|story","description":"...","topics":[],"problems":[],"solutions":[],"tools":[]}]}
Include every id exactly once.

POSTS (one JSON object per line):
{posts}`,
	"detailed_description": `Describe this {kind} for a sales/GTM research archive so a researcher can decide whether to read it and so searches
for the underlying GTM problem will find it. Be specific, never generic. Cover: the topics, the specific problems addressed, the
solutions/tactics proposed, named tools/vendors, and concrete numbers, benchmarks or examples. Do not quote. No preamble.
"description": plain text, up to ~150 words. Arrays are short phrases (empty if none).
Return ONLY JSON: {"description":"...","topics":[],"problems":[],"solutions":[],"tools":[],"numbers":[]}

TITLE: {title}

CONTENT:
{content}`,
	"detailed_batch": `Describe EACH item below for a sales/GTM research archive so a researcher can decide whether to read it
and so searches for the underlying GTM problem will find it. Be specific, never generic. Cover: the topics, the specific
problems addressed, the solutions/tactics proposed, named tools/vendors, and concrete numbers, benchmarks or examples.
Do not quote. No preamble.

Each item has an "id". Return one result per id and include every id exactly once.
"description": plain text, up to ~150 words. Arrays are short phrases (empty if none).
Return ONLY JSON: {"results":[{"id":"...","description":"...","topics":[],"problems":[],"solutions":[],"tools":[],"numbers":[]}]}

ITEMS (one JSON object per line):
{items}`,
}

// Config is the subset of settings.llm the drain needs.
type Config struct {
	Provider          string
	Model             string
	APIKey            string
	FallbackAPIKey    string
	Endpoint          string
	HeadersJSON       string
	ResponseTextPath  string
	Layers            map[string]map[string]string
	MaxOutputTokens   int
	BoxMinMinutes     float64
	TimeoutSeconds    int
	AgyBin            string
	AgyTimeoutSeconds int
}

func LoadConfig(dataDir string) (*Config, error) {
	cfg := &Config{
		Provider:         "http",
		Model:            "gemini-4-hydrogen",
		Endpoint:         defaultEndpoint,
		ResponseTextPath: defaultResponsePath,
		Layers:           map[string]map[string]string{},
		MaxOutputTokens:  65535,
		BoxMinMinutes:    15,
		TimeoutSeconds:   180,
	}
	cfg.FallbackAPIKey = os.Getenv("TWEET_INTELLIGENCE_FALLBACK_API_KEY")
	// Default agy adapter: only auto-select scripts/agy_adapter.cmd if its Python target also exists.
	if cand := filepath.Join(filepath.Dir(dataDir), "scripts", "agy_adapter.cmd"); dataDir != "" {
		adapterPy := filepath.Join(filepath.Dir(dataDir), "backend", "tweet_intelligence", "opencode_cli_adapter.py")
		if _, err := os.Stat(cand); err == nil {
			if _, pyErr := os.Stat(adapterPy); pyErr == nil {
				cfg.AgyBin = cand
			}
		}
	}
	raw, err := os.ReadFile(filepath.Join(dataDir, "settings.json"))
	if err != nil {
		return cfg, nil
	}
	var doc struct {
		LLM map[string]json.RawMessage `json:"llm"`
	}
	if json.Unmarshal(raw, &doc) != nil || doc.LLM == nil {
		return cfg, nil
	}
	getStr := func(k string) string {
		var s string
		_ = json.Unmarshal(doc.LLM[k], &s)
		return s
	}
	if v := getStr("provider"); v != "" {
		cfg.Provider = v
	}
	if v := getStr("agy_bin"); v != "" {
		cfg.AgyBin = v
	}
	if n := 0; json.Unmarshal(doc.LLM["agy_timeout"], &n) == nil && n > 0 {
		cfg.AgyTimeoutSeconds = n
	}
	if v := getStr("model"); v != "" {
		cfg.Model = v
	}
	if v := getStr("api_key"); v != "" {
		cfg.APIKey = v
	}
	if cfg.FallbackAPIKey == "" {
		if v := getStr("fallback_api_key"); v != "" {
			cfg.FallbackAPIKey = v
		}
	}
	if v := getStr("endpoint"); v != "" {
		cfg.Endpoint = v
	}
	if v := getStr("headers_json"); v != "" {
		cfg.HeadersJSON = v
	}
	if v := getStr("response_text_path"); v != "" {
		cfg.ResponseTextPath = v
	}
	var n int
	if json.Unmarshal(doc.LLM["max_output_tokens"], &n) == nil && n > 0 {
		cfg.MaxOutputTokens = n
	}
	var f float64
	if json.Unmarshal(doc.LLM["box_min_minutes"], &f) == nil && f > 0 {
		cfg.BoxMinMinutes = f
	}
	// Tolerate non-string layer fields (e.g. topic_boxes timeout /
	// box_chunk_window numbers): a string-only unmarshal fails on the whole
	// layers object and would silently discard every layer override,
	// including per-layer endpoints.
	var rawLayers map[string]map[string]json.RawMessage
	if json.Unmarshal(doc.LLM["layers"], &rawLayers) == nil {
		layers := make(map[string]map[string]string, len(rawLayers))
		for name, fields := range rawLayers {
			lay := make(map[string]string, len(fields))
			for k, v := range fields {
				var s string
				if json.Unmarshal(v, &s) == nil {
					lay[k] = s
				}
			}
			layers[name] = lay
		}
		cfg.Layers = layers
	}
	return cfg, nil
}

func fill(template string, values map[string]string) string {
	for k, v := range values {
		template = strings.ReplaceAll(template, "{"+k+"}", v)
	}
	return template
}

func substPrompt(node any, prompt string) any {
	switch n := node.(type) {
	case string:
		return strings.ReplaceAll(n, "{prompt}", prompt)
	case []any:
		for i := range n {
			n[i] = substPrompt(n[i], prompt)
		}
		return n
	case map[string]any:
		for k := range n {
			n[k] = substPrompt(n[k], prompt)
		}
		return n
	default:
		return node
	}
}

func extractPath(payload any, path string) (any, error) {
	cur := payload
	for _, part := range strings.Split(path, ".") {
		if part == "" {
			continue
		}
		switch c := cur.(type) {
		case []any:
			idx, err := strconv.Atoi(part)
			if err != nil || idx < 0 || idx >= len(c) {
				return nil, fmt.Errorf("response path %s failed at %s", path, part)
			}
			cur = c[idx]
		case map[string]any:
			v, ok := c[part]
			if !ok {
				return nil, fmt.Errorf("response path %s failed at %s", path, part)
			}
			cur = v
		default:
			return nil, fmt.Errorf("response path %s failed at %s", path, part)
		}
	}
	return cur, nil
}

var ceilingRe = regexp.MustCompile(`(?i)max_?output_?tokens|output token limit`)
var cfgKeyMu sync.Mutex

func isRateLimitErr(msg string) bool {
	low := strings.ToLower(msg)
	return strings.Contains(low, "429") ||
		strings.Contains(low, "freeusagelimit") ||
		strings.Contains(low, "rate limit") ||
		strings.Contains(low, "retryafterms") ||
		strings.Contains(low, "quota exceeded") ||
		strings.Contains(low, "resource_exhausted") ||
		strings.Contains(low, "too many requests")
}

var errAgyBinUnavailable = errors.New("agy adapter binary unavailable")

// callAgy mirrors Python llm._call_agy: fence the prompt ("no tools"), run
// `<agy_bin> --input-format text --output-format json --model <cfg.Model>`
// with the prompt on stdin, and unwrap the last JSON envelope's "response".
func callAgy(cfg *Config, prompt string) (string, error) {
	bin := strings.TrimSpace(cfg.AgyBin)
	if bin == "" {
		bin = "agy"
	}
	timeout := time.Duration(cfg.AgyTimeoutSeconds) * time.Second
	if timeout <= 0 {
		timeout = 1800 * time.Second
	}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	model := strings.TrimSpace(cfg.Model)
	if model == "" {
		model = "opencode/big-pickle"
	}
	cmd := exec.Command(bin, "--input-format", "text", "--output-format", "json", "--model", model)
	cmd.Stdin = strings.NewReader("Do not use any tools. Answer directly from the prompt.\n\n" + prompt)
	var stdout, stderr strings.Builder
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if err := runCmdInJob(ctx, cmd); err != nil {
		if errors.Is(err, os.ErrNotExist) || errors.Is(err, exec.ErrNotFound) {
			return "", fmt.Errorf("%w: %s (%v)", errAgyBinUnavailable, bin, err)
		}
		if ctx.Err() == context.DeadlineExceeded {
			return "", fmt.Errorf("agy: call timed out after %s", timeout)
		}
		// Non-zero exit may still carry a SUCCESS envelope on stdout (adapter
		// exits 1 only on ERROR, but parse defensively below).
		if strings.TrimSpace(stdout.String()) == "" {
			detail := strings.TrimSpace(stderr.String())
			if len(detail) > 300 {
				detail = detail[len(detail)-300:]
			}
			low := strings.ToLower(detail)
			if strings.Contains(low, "no such file") || strings.Contains(low, "can't open file") || strings.Contains(low, "cannot find the path") {
				return "", fmt.Errorf("%w: %s (%v: %s)", errAgyBinUnavailable, bin, err, detail)
			}
			return "", fmt.Errorf("agy: adapter failed (%v): %s", err, detail)
		}
	}
	lines := strings.Split(stdout.String(), "\n")
	for i := len(lines) - 1; i >= 0; i-- {
		line := strings.TrimSpace(lines[i])
		if !strings.HasPrefix(line, "{") {
			continue
		}
		var env map[string]any
		if json.Unmarshal([]byte(line), &env) != nil {
			continue
		}
		if resp, ok := env["response"].(string); ok && env["status"] == "SUCCESS" && strings.TrimSpace(resp) != "" {
			return strings.TrimSpace(resp), nil
		}
		msg := "adapter returned no usable response"
		for _, k := range []string{"error", "message"} {
			if v, ok := env[k].(string); ok && v != "" {
				msg = v
				break
			}
		}
		if len(msg) > 300 {
			msg = msg[:300]
		}
		return "", fmt.Errorf("agy: %s", msg)
	}
	detail := strings.TrimSpace(stderr.String())
	if detail == "" {
		detail = strings.TrimSpace(stdout.String())
	}
	if len(detail) > 300 {
		detail = detail[len(detail)-300:]
	}
	return "", fmt.Errorf("agy: returned no JSON envelope: %s", detail)
}

// CallLLM performs one provider call (HTTP/Gemini via curl.exe) with the
// Python ceiling ladder. promptOverride replaces the layer prompt (merge pass).
func CallLLM(cfg *Config, layer string, vars map[string]string, promptOverride string) (string, error) {
	// Non-agy providers ("http", "openai", "opencode", ...) use the configured
	// HTTP endpoint path via curl.exe below; "agy" routes to the local
	// adapter CLI (see callAgy) after the prompt is built.
	lay := cfg.Layers[layer] // may be nil
	promptTpl := defaultPrompts[layer]
	if v := lay["prompt"]; v != "" {
		promptTpl = v
	}
	prompt := promptOverride
	if prompt == "" {
		prompt = fill(promptTpl, vars)
	}
	// Python parity: provider "agy" hands the prompt to the local agy adapter
	// CLI (settings agy_bin), which carries its own login and per-layer model
	// routing. Only a missing adapter binary falls back to the HTTP path.
	agyFailover := false
	if strings.EqualFold(strings.TrimSpace(cfg.Provider), "agy") {
		out, aerr := callAgy(cfg, prompt)
		if aerr == nil {
			return out, nil
		}
		hasHTTPKey := strings.TrimSpace(cfg.APIKey) != "" || strings.TrimSpace(cfg.FallbackAPIKey) != ""
		if errors.Is(aerr, errAgyBinUnavailable) || (hasHTTPKey && isRateLimitErr(aerr.Error())) {
			agyFailover = true
		} else {
			return "", aerr
		}
	}
	bodyTpl := lay["request_json"]
	if bodyTpl == "" {
		bodyTpl = jsonBodyTemplate
	}
	var bodyT any
	if err := json.Unmarshal([]byte(bodyTpl), &bodyT); err != nil {
		return "", fmt.Errorf("invalid request_json for layer %s: %w", layer, err)
	}
	headersMap := map[string]string{}
	hdrSrc := lay["headers_json"]
	if hdrSrc == "" {
		hdrSrc = cfg.HeadersJSON
	}
	if hdrSrc != "" {
		_ = json.Unmarshal([]byte(hdrSrc), &headersMap)
	}
	layerModel := cfg.Model
	if v := lay["model"]; v != "" {
		layerModel = v
	}
	if agyFailover && (strings.TrimSpace(layerModel) == "" || strings.Contains(layerModel, "/")) {
		layerModel = "gemini-2.5-flash"
	}
	scrubKeys := []string{cfg.APIKey, cfg.FallbackAPIKey}
	scrub := func(s string) string {
		for _, k := range scrubKeys {
			if k != "" {
				s = strings.ReplaceAll(s, k, "***")
			}
		}
		return s
	}
	attempt := func(apiKey string) (string, int, error) {
		common := map[string]string{"api_key": apiKey, "model": layerModel}
		endpoint := fill(cfg.Endpoint, common)
		if v := lay["endpoint"]; v != "" {
			endpoint = fill(v, common)
		}
		var headers []string
		for k, v := range headersMap {
			headers = append(headers, fmt.Sprintf("%s: %s", k, fill(v, common)))
		}
		if len(headers) == 0 {
			headers = append(headers, "Content-Type: application/json")
		}
		wanted := cfg.MaxOutputTokens
		ladder := []int{wanted}
		for _, rung := range []int{32768, 16384, 8192} {
			if rung < wanted {
				ladder = append(ladder, rung)
			}
		}
		var lastBody []byte
		var lastCode int
		for i, ceiling := range ladder {
			body := substPrompt(cloneAny(bodyT), prompt)
			if bm, ok := body.(map[string]any); ok {
				gen, _ := bm["generationConfig"].(map[string]any)
				if gen == nil {
					gen = map[string]any{}
					bm["generationConfig"] = gen
				}
				gen["maxOutputTokens"] = ceiling
			}
			raw, _ := json.Marshal(body)
			code, respBody, err := curlx.Do("POST", endpoint, headers, raw, cfg.TimeoutSeconds)
			if err != nil {
				return "", 0, fmt.Errorf("%s", scrub(err.Error()))
			}
			lastBody, lastCode = respBody, code
			if code >= 400 && i+1 < len(ladder) && ceilingRe.Match(respBody) {
				continue
			}
			break
		}
		if lastCode >= 400 {
			snippet := scrub(string(lastBody))
			if len(snippet) > 300 {
				snippet = snippet[:300]
			}
			return "", lastCode, fmt.Errorf("HTTP %d: %s", lastCode, strings.ReplaceAll(snippet, "\n", " "))
		}
		return string(lastBody), lastCode, nil
	}
	cfgKeyMu.Lock()
	primaryKey := strings.TrimSpace(cfg.APIKey)
	fbKey := strings.TrimSpace(cfg.FallbackAPIKey)
	if primaryKey == "" && fbKey != "" {
		primaryKey = fbKey
		fbKey = ""
	}
	cfgKeyMu.Unlock()
	bodyStr, code, err := attempt(primaryKey)
	if err != nil && code == 429 && fbKey != "" && fbKey != primaryKey {
		cfgKeyMu.Lock()
		cfg.APIKey = fbKey // session-sticky swap (SPEC-1): later calls use fallback directly
		cfgKeyMu.Unlock()
		time.Sleep(1200 * time.Millisecond)
		bodyStr, _, err = attempt(fbKey)
	}
	if err != nil {
		return "", err
	}
	lastBody := []byte(bodyStr)
	var data any
	if err := json.Unmarshal(lastBody, &data); err != nil {
		return "", fmt.Errorf("LLM response was not JSON")
	}
	out, err := extractPath(data, cfg.ResponseTextPath)
	if err != nil {
		return "", err
	}
	text, _ := out.(string)
	if strings.TrimSpace(text) == "" {
		return "", fmt.Errorf("LLM returned empty text")
	}
	return strings.TrimSpace(text), nil
}

func cloneAny(v any) any {
	raw, _ := json.Marshal(v)
	var out any
	_ = json.Unmarshal(raw, &out)
	return out
}

// ---------- parsers (mirroring llm.py) ----------

var fenceRe = regexp.MustCompile("^```(?:json)?\\s*|\\s*```$")

func stripJSON(text string) (any, error) {
	t := fenceRe.ReplaceAllString(strings.TrimSpace(text), "")
	var v any
	if err := json.Unmarshal([]byte(t), &v); err == nil {
		return v, nil
	}
	cut := strings.LastIndex(t, "}")
	for k := 0; k < 5 && cut > 0; k++ {
		for _, suffix := range []string{"]}}", "]}", "]", "}"} {
			var v2 any
			if err := json.Unmarshal([]byte(t[:cut+1]+suffix), &v2); err == nil {
				return v2, nil
			}
		}
		idx := strings.LastIndex(t[:cut], "}")
		if idx < 0 {
			break
		}
		cut = idx
	}
	return nil, fmt.Errorf("response was not valid JSON")
}

func rowsFrom(data any, keys ...string) any {
	if lst, ok := data.([]any); ok {
		return lst
	}
	if m, ok := data.(map[string]any); ok {
		for _, k := range keys {
			if v, ok := m[k]; ok {
				if _, isList := v.([]any); isList {
					return v
				}
				if vm, isMap := v.(map[string]any); isMap {
					if _, has := vm["id"]; has {
						return []any{vm}
					}
				}
			}
		}
		for _, v := range m {
			if lst, ok := v.([]any); ok && len(lst) > 0 {
				if _, isMap := lst[0].(map[string]any); isMap {
					return lst
				}
			}
		}
	}
	return nil
}

var facetKeys = []string{"topics", "problems", "solutions", "tools", "numbers"}

func facetsOf(obj map[string]any) map[string][]string {
	out := map[string][]string{}
	for _, k := range facetKeys {
		vals, _ := obj[k].([]any)
		var list []string
		for _, v := range vals {
			s := strings.TrimSpace(fmt.Sprint(v))
			if s != "" {
				if len(s) > 120 {
					s = s[:120]
				}
				list = append(list, s)
			}
			if len(list) >= 12 {
				break
			}
		}
		if list == nil {
			list = []string{}
		}
		out[k] = list
	}
	return out
}

func descText(r map[string]any) string {
	if isInputEcho(r) {
		return ""
	}
	for _, k := range []string{"description", "summary", "text", "content", "desc", "body"} {
		if v, ok := r[k].(string); ok && strings.TrimSpace(v) != "" {
			return strings.TrimSpace(v)
		}
		if vm, ok := r[k].(map[string]any); ok {
			for _, kk := range []string{"description", "summary", "text", "content"} {
				if vv, ok := vm[kk].(string); ok && strings.TrimSpace(vv) != "" {
					return strings.TrimSpace(vv)
				}
			}
		}
	}
	return ""
}

func isInputEcho(r map[string]any) bool {
	_, hasContent := r["content"]
	_, hasKind := r["kind"]
	_, hasTitle := r["title"]
	if !hasContent || (!hasKind && !hasTitle) {
		return false
	}
	for _, k := range []string{"description", "summary", "desc", "topics", "problems", "solutions", "tools", "numbers"} {
		if _, ok := r[k]; ok {
			return false
		}
	}
	return true
}

type shortResult struct {
	Verdict     string
	Description string
	Facets      map[string][]string
}

func parseShortBatch(text string, ids []string) (map[string]shortResult, error) {
	data, err := stripJSON(text)
	if err != nil {
		return nil, err
	}
	rows := rowsFrom(data, "results", "items", "posts", "output")
	lst, ok := rows.([]any)
	if !ok {
		return nil, fmt.Errorf("response has no 'results' list")
	}
	wanted := map[string]bool{}
	for _, id := range ids {
		wanted[id] = true
	}
	out := map[string]shortResult{}
	for _, rv := range lst {
		r, ok := rv.(map[string]any)
		if !ok {
			continue
		}
		pid := fmt.Sprint(r["id"])
		if pid == "<nil>" {
			pid = ""
		}
		verdict := strings.ToLower(strings.TrimSpace(fmt.Sprint(r["verdict"])))
		desc := strings.TrimSpace(fmt.Sprint(r["description"]))
		if desc == "<nil>" {
			desc = ""
		}
		if !wanted[pid] || verdict == "" || desc == "" {
			continue
		}
		if verdict != "keep" && verdict != "ad" && verdict != "story" {
			continue
		}
		if _, dup := out[pid]; dup {
			continue
		}
		limit := 700
		if verdict != "keep" {
			limit = 300
		}
		if len(desc) > limit {
			desc = desc[:limit]
		}
		fac := map[string][]string{}
		if verdict == "keep" {
			fac = facetsOf(r)
		}
		out[pid] = shortResult{Verdict: verdict, Description: desc, Facets: fac}
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("response contained no valid verdicts for the requested posts")
	}
	return out, nil
}

func parseDetailedBatch(text string, ids []string) (map[string]string, error) {
	data, err := stripJSON(text)
	if err != nil {
		return nil, err
	}
	rows := rowsFrom(data, "results", "result", "items", "descriptions", "output", "responses")
	lst, ok := rows.([]any)
	if !ok {
		if m, isMap := data.(map[string]any); isMap && len(ids) == 1 {
			if d := descText(m); d != "" {
				lst = []any{m}
				ok = true
			}
		}
		if !ok {
			return nil, fmt.Errorf("response has no 'results' list")
		}
	}
	wanted := map[string]bool{}
	for _, id := range ids {
		wanted[id] = true
	}
	suffix := map[string]string{}
	for wid := range wanted {
		suf := wid
		if i := strings.Index(wid, ":"); i >= 0 {
			suf = wid[i+1:]
		}
		if _, dup := suffix[suf]; !dup {
			suffix[suf] = wid
		} else {
			suffix[suf] = ""
		}
	}
	out := map[string]string{}
	for _, rv := range lst {
		r, ok := rv.(map[string]any)
		if !ok {
			continue
		}
		pid := ""
		for _, k := range []string{"id", "item_id", "key", "tweet_id", "thread_id", "article_id"} {
			if v, ok := r[k].(string); ok && strings.TrimSpace(v) != "" {
				pid = strings.TrimSpace(v)
				break
			}
		}
		desc := descText(r)
		if pid == "" && len(wanted) == 1 && len(lst) == 1 && desc != "" {
			for w := range wanted {
				pid = w
			}
		}
		if pid == "" || desc == "" {
			continue
		}
		if !wanted[pid] {
			suf := pid
			if i := strings.Index(pid, ":"); i >= 0 {
				suf = pid[i+1:]
			}
			if mapped := suffix[suf]; mapped != "" {
				pid = mapped
			}
		}
		if wanted[pid] {
			if _, dup := out[pid]; !dup {
				if len(desc) > 1500 {
					desc = desc[:1500]
				}
				out[pid] = desc
			}
		}
	}
	if len(out) == 0 {
		return nil, fmt.Errorf("response contained no valid descriptions for the requested items")
	}
	return out, nil
}

func trimWords(s string, maxWords int) string {
	words := strings.Fields(s)
	if len(words) <= maxWords {
		return s
	}
	return strings.Join(words[:maxWords], " ")
}

type topicBox struct {
	ID           string `json:"id"`
	Description  string `json:"description"`
	Chunks       []int  `json:"chunks"`
	Unclassified bool   `json:"unclassified"`
}

func parseTopics(text string, nChunks int) ([]topicBox, error) {
	data, err := stripJSON(text)
	if err != nil {
		return nil, err
	}
	rows := rowsFrom(data, "topics", "topic_boxes", "boxes", "results", "items", "output")
	lst, ok := rows.([]any)
	if !ok {
		return nil, fmt.Errorf("topic response has no 'topics' list")
	}
	var boxes []topicBox
	covered := map[int]bool{}
	for _, rv := range lst {
		tp, ok := rv.(map[string]any)
		if !ok {
			continue
		}
		desc := trimWords(strings.TrimSpace(fmt.Sprint(tp["description"])), 60)
		rawIDs, _ := tp["chunk_ids"].([]any)
		if rawIDs == nil {
			rawIDs, _ = tp["chunks"].([]any)
		}
		idset := map[int]bool{}
		for _, iv := range rawIDs {
			var ci int
			switch v := iv.(type) {
			case float64:
				ci = int(v)
			case string:
				n, err := strconv.Atoi(strings.TrimSpace(v))
				if err != nil {
					continue
				}
				ci = n
			default:
				continue
			}
			if ci >= 0 && ci < nChunks {
				idset[ci] = true
			}
		}
		if desc == "" || len(idset) == 0 {
			continue
		}
		var ids []int
		for id := range idset {
			ids = append(ids, id)
			covered[id] = true
		}
		sort.Ints(ids)
		boxes = append(boxes, topicBox{Description: desc, Chunks: ids, Unclassified: strings.HasPrefix(strings.ToLower(desc), "unclassified")})
	}
	if len(boxes) == 0 {
		return nil, fmt.Errorf("topic response contained no usable topics")
	}
	var missing []int
	for i := 0; i < nChunks; i++ {
		if !covered[i] {
			missing = append(missing, i)
		}
	}
	if len(missing) > 0 {
		merged := false
		for i := range boxes {
			if boxes[i].Unclassified {
				set := map[int]bool{}
				for _, c := range boxes[i].Chunks {
					set[c] = true
				}
				for _, c := range missing {
					set[c] = true
				}
				boxes[i].Chunks = sortedKeys(set)
				merged = true
				break
			}
		}
		if !merged {
			boxes = append(boxes, topicBox{Description: "Unclassified: chunks the topic pass did not assign", Chunks: missing, Unclassified: true})
		}
	}
	for i := range boxes {
		boxes[i].ID = fmt.Sprintf("b%d", i+1)
	}
	return boxes, nil
}

func sortedKeys(m map[int]bool) []int {
	out := make([]int, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Ints(out)
	return out
}

func topicBoxWindows(total, window int) [][2]int {
	if total <= 0 {
		return nil
	}
	if window < 20 {
		window = 20
	}
	if total <= window {
		return [][2]int{{0, total}}
	}
	var out [][2]int
	i := 0
	for i < total {
		end := min(i+window, total)
		if rem := total - end; rem > 0 && rem < max(20, window/4) && len(out) > 0 {
			out[len(out)-1][1] = total
			break
		}
		out = append(out, [2]int{i, end})
		if end == total {
			break
		}
		i = end
	}
	return out
}

func mergeTopicBoxes(cfg *Config, boxes []topicBox, chunkCount int, title, channel string) []topicBox {
	if len(boxes) <= 40 {
		return boxes
	}
	type compactBox struct {
		ID          string   `json:"id"`
		Description string   `json:"description"`
		ChunkRanges [][2]int `json:"chunk_ranges"`
	}
	var compact []compactBox
	for _, b := range boxes {
		if len(b.Chunks) == 0 {
			continue
		}
		var ranges [][2]int
		s, prev := b.Chunks[0], b.Chunks[0]
		for _, c := range b.Chunks[1:] {
			if c == prev+1 {
				prev = c
			} else {
				ranges = append(ranges, [2]int{s, prev})
				s, prev = c, c
			}
		}
		ranges = append(ranges, [2]int{s, prev})
		desc := b.Description
		if len(desc) > 240 {
			desc = desc[:240]
		}
		compact = append(compact, compactBox{ID: b.ID, Description: desc, ChunkRanges: ranges})
	}
	compactJSON, _ := json.Marshal(compact)
	prompt := "You are merging topic boxes produced from consecutive windows of the same long video transcript.\n" +
		fmt.Sprintf("Video: %s (channel: %s)\n", title, channel) +
		"Merge boxes that describe the same topic across windows. Keep distinct topics separate.\n" +
		"Return ONLY JSON: {\"topics\":[{\"id\":\"b1\",\"description\":\"...\",\"chunks\":[0,1,2]}...]}\n" +
		"Rules: every chunk number that appears in input must appear in at least one output topic; keep descriptions specific;\n" +
		"chunks must be integers in [0, chunk_count-1]; no markdown.\n" +
		fmt.Sprintf("chunk_count=%d\nINPUT_TOPICS:\n%s", chunkCount, string(compactJSON))
	out, err := CallLLM(cfg, "topic_boxes", map[string]string{"video_title": title, "channel": channel, "chunks": ""}, prompt)
	if err != nil {
		return boxes
	}
	merged, err := parseTopics(out, chunkCount)
	if err != nil || len(merged) == 0 {
		return boxes
	}
	return merged
}

func mmss(ms int64) string {
	totalSec := ms / 1000
	return fmt.Sprintf("%d:%02d", totalSec/60, totalSec%60)
}

type spanRef struct {
	Text    string `json:"text"`
	StartMs int64  `json:"start_ms"`
	EndMs   int64  `json:"end_ms"`
}

// drainShortConcurrency caps short-tweet classification workers to 1 in CLI
// subprocess mode (agy/opencode, ~85-100 MB per opencode.exe) so 8 GB laptops
// never hit a 3x parallel RAM/CPU spike; pure HTTP providers keep 3 workers.
func drainShortConcurrency(cfg *Config) int {
	if cfg == nil {
		return 1
	}
	prov := strings.ToLower(strings.TrimSpace(cfg.Provider))
	if prov == "agy" || prov == "opencode" {
		return 1
	}
	return 3
}

// boxReserveFor guarantees a small topic-box slice in every drain run so
// boxes advance continuously instead of starving behind the tweet backlog.
func boxReserveFor(limit int) int {
	if limit >= 5 {
		return 2
	}
	return 0
}

// Drain classifies up to limit pending items (shorts first, then long-form,
// capped at limit-boxReserve), then builds topic boxes with the reserved
// slice plus any unspent classification budget. Returns stats.
func Drain(eng *search.Engine, cfg *Config, limit int) (map[string]any, error) {
	started := time.Now()
	stats := map[string]any{
		"classified": 0, "kept": 0, "rejected": 0, "boxes_built": 0, "skipped": 0,
	}
	// NOTE: never early-return on provider: "agy" routes each call to the
	// local adapter inside CallLLM; other providers take the HTTP path.
	if limit <= 0 {
		limit = 120
	}
	reserve := boxReserveFor(limit)
	classifyLimit := limit - reserve
	stats["box_reserve"] = reserve
	nowISO := time.Now().UTC().Format(time.RFC3339)
	// Never spend LLM credits outside the synced watchlist (Wave 29): when a
	// watchlist exists, only its authors are drain candidates — quote-only
	// strangers and archive pollution stay untouched forever. An empty/absent
	// watchlist disables the filter (unit tests, fresh installs).
	_, _ = eng.DB.ExecArgs(`CREATE TABLE IF NOT EXISTS watchlist (handle TEXT PRIMARY KEY, last_seen_at TEXT)`)
	search.EnsureWave72Schema(eng.DB)
	const watchlistAuthorFilter = ` AND (NOT EXISTS (SELECT 1 FROM watchlist) OR lower(ltrim(author_handle, '@')) IN (SELECT lower(ltrim(handle, '@')) FROM watchlist))`
	const watchlistTweetFilter = ` AND (NOT EXISTS (SELECT 1 FROM watchlist) OR lower(ltrim(author_handle, '@')) IN (SELECT lower(ltrim(handle, '@')) FROM watchlist) OR COALESCE(is_bookmarked, 0) = 1)`
	classified := 0

	// --- Empty-text tweets (media-only captures, no clean/raw text) ---
	// Deterministically classified without an LLM call: there is no content
	// to describe, and the short/long queries below exclude them by design.
	{
		// Wave 96 (P1-2): Heal any poisoned 'No text content%' classifications on tweets that now have real text or Vision summaries.
		_, _ = eng.DB.ExecArgs(`UPDATE tweets SET ai_class=NULL, ai_summary=NULL, ai_done_at=NULL
			WHERE COALESCE(ai_summary,'') LIKE 'No text content%'
			  AND (length(trim(coalesce(clean_text,''))) > 0
			    OR length(trim(coalesce(raw_text,''))) > 0
			    OR tweet_id IN (SELECT tweet_id FROM tweet_media WHERE length(trim(coalesce(vision_summary,''))) > 0))`)
		var emptyIDs []string
		_ = eng.DB.Query("SELECT tweet_id FROM tweets WHERE ai_class IS NULL AND COALESCE(is_bookmarked,0) = 0 AND length(trim(coalesce(clean_text,''))) = 0 AND length(trim(coalesce(raw_text,''))) = 0 AND COALESCE(unread_media,0) = 0 AND tweet_id NOT IN (SELECT tweet_id FROM tweet_media)"+watchlistTweetFilter+" ORDER BY posted_at DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				emptyIDs = append(emptyIDs, st.ColumnText(0))
				return nil
			}, classifyLimit)
		for _, id := range emptyIDs {
			_, _ = eng.DB.ExecArgs("UPDATE tweets SET ai_class='ad', ai_summary=?, ai_done_at=? WHERE tweet_id=? AND ai_class IS NULL",
				"No text content (media-only/empty capture); nothing to classify.", nowISO, id)
			classified++
			stats["rejected"] = stats["rejected"].(int) + 1
		}
		if len(emptyIDs) > 0 {
			stats["classified"] = classified
		}
	}

	// --- Short tweets (<=380 chars) in bounded 40-item rounds (Wave 27 P1-3) ---
	// Wave 32: reserve >=20 classify slots for long-form so shorts can never
	// starve longs out of the budget (the 31 remaining long A30 tweets were
	// stuck behind an all-shorts queue). Small limits (<20) keep old behavior.
	var rateLimited atomic.Bool
	type idText struct{ id, text string }
	shortsCap := classifyLimit
	if classifyLimit > 20 {
		shortsCap = classifyLimit - 20
	}
	if shortsCap > 0 {
		var allShorts []idText
		_ = eng.DB.Query("SELECT tweet_id, COALESCE(clean_text,'') FROM tweets WHERE ai_class IS NULL AND length(clean_text) <= 380 AND length(trim(clean_text)) > 0"+watchlistTweetFilter+" ORDER BY posted_at DESC LIMIT ?",
			func(st *sqlite.Stmt) error {
				allShorts = append(allShorts, idText{st.ColumnText(0), st.ColumnText(1)})
				return nil
			}, shortsCap)
		if len(allShorts) > 0 {
			var chunks [][]idText
			for i := 0; i < len(allShorts); i += 40 {
				end := min(i+40, len(allShorts))
				chunks = append(chunks, allShorts[i:end])
			}
			type chunkRes struct {
				shorts []idText
				got    map[string]shortResult
				errMsg string
			}
			results := make([]chunkRes, len(chunks))
			maxConc := drainShortConcurrency(cfg)
			sem := make(chan struct{}, maxConc)
			var wg sync.WaitGroup
			for ci, ch := range chunks {
				wg.Add(1)
				go func(idx int, batch []idText) {
					defer wg.Done()
					if rateLimited.Load() {
						return
					}
					sem <- struct{}{}
					defer func() { <-sem }()
					if rateLimited.Load() {
						return
					}
					var lines []string
					var ids []string
					for _, r := range batch {
						b, _ := json.Marshal(map[string]string{"id": r.id, "text": r.text})
						lines = append(lines, string(b))
						ids = append(ids, r.id)
					}
					out, err := CallLLM(cfg, "short_tweet", map[string]string{"posts": strings.Join(lines, "\n")}, "")
					if err != nil {
						msg := truncate(err.Error(), 300)
						if isRateLimitErr(msg) {
							rateLimited.Store(true)
						}
						results[idx] = chunkRes{shorts: batch, errMsg: msg}
						return
					}
					got, perr := parseShortBatch(out, ids)
					if perr != nil {
						results[idx] = chunkRes{shorts: batch, errMsg: truncate(perr.Error(), 300)}
						return
					}
					results[idx] = chunkRes{shorts: batch, got: got}
				}(ci, ch)
			}
			wg.Wait()
			for _, cr := range results {
				if cr.errMsg != "" {
					stats["error"] = cr.errMsg
					continue
				}
				for _, r := range cr.shorts {
					res, ok := cr.got[r.id]
					if !ok {
						stats["skipped"] = stats["skipped"].(int) + 1
						continue
					}
					_, _ = eng.DB.ExecArgs("UPDATE tweets SET ai_class=?, ai_summary=?, ai_done_at=? WHERE tweet_id=? AND ai_class IS NULL",
						res.Verdict, res.Description, nowISO, r.id)
					classified++
					if res.Verdict == "keep" {
						stats["kept"] = stats["kept"].(int) + 1
					} else {
						stats["rejected"] = stats["rejected"].(int) + 1
					}
				}
			}
		}
	}
	stats["classified"] = classified

	// --- Long-form (tweets >380, threads, articles) in one detailed_batch call ---
	remaining := classifyLimit - classified
	if remaining > 0 && !rateLimited.Load() {
		type longItem struct{ ref, kind, key, title, content string }
		var items []longItem
		used := 0
		budget := 500000
		add := func(kind, key, title, content string) bool {
			if len(items) >= remaining {
				return false
			}
			size := len(content) + 40
			if len(items) > 0 && used+size > budget {
				return false
			}
			content = truncateRunes(content, 60000)
			items = append(items, longItem{ref: kind + ":" + key, kind: kind, key: key, title: title, content: content})
			used += size
			return true
		}
		// long tweets
		var lt []idText
		_ = eng.DB.Query("SELECT tweet_id, COALESCE(clean_text,'') FROM tweets WHERE ai_class IS NULL AND length(clean_text) > 380"+watchlistTweetFilter+" ORDER BY posted_at DESC LIMIT ?",
			func(st *sqlite.Stmt) error { lt = append(lt, idText{st.ColumnText(0), st.ColumnText(1)}); return nil }, remaining)
		for _, r := range lt {
			if !add("tweet", r.id, "", r.text) {
				break
			}
		}
		// threads
		if len(items) < remaining {
			var th []struct{ id, members string }
			wlThreads := ` AND (NOT EXISTS (SELECT 1 FROM watchlist) OR root_tweet_id IN (SELECT tweet_id FROM tweets WHERE lower(ltrim(author_handle,'@')) IN (SELECT lower(ltrim(handle,'@')) FROM watchlist) OR COALESCE(is_bookmarked,0) = 1))`
			_ = eng.DB.Query("SELECT thread_id, COALESCE(members,'[]') FROM threads WHERE ai_summary IS NULL AND coverage_state='complete'"+wlThreads+" ORDER BY updated_at DESC LIMIT ?",
				func(st *sqlite.Stmt) error {
					th = append(th, struct{ id, members string }{st.ColumnText(0), st.ColumnText(1)})
					return nil
				}, remaining)
			for _, r := range th {
				var members []map[string]any
				_ = json.Unmarshal([]byte(r.members), &members)
				var parts []string
				for i, m := range members {
					txt, _ := m["text"].(string)
					if txt == "" {
						txt, _ = m["clean_text"].(string)
					}
					parts = append(parts, fmt.Sprintf("(%d/%d) %s", i+1, len(members), txt))
				}
				if joined := strings.Join(parts, "\n\n"); strings.TrimSpace(joined) != "" {
					if !add("thread", r.id, "", joined) {
						break
					}
				}
			}
		}
		// articles
		if len(items) < remaining {
			var ar []struct{ id, title, body string }
			_ = eng.DB.Query("SELECT article_id, COALESCE(title,''), COALESCE(NULLIF(text,''), raw_text, '') FROM articles WHERE ai_summary IS NULL AND length(COALESCE(NULLIF(text,''), raw_text, '')) >= 200"+watchlistAuthorFilter+" ORDER BY collected_at DESC LIMIT ?",
				func(st *sqlite.Stmt) error {
					ar = append(ar, struct{ id, title, body string }{st.ColumnText(0), st.ColumnText(1), st.ColumnText(2)})
					return nil
				}, remaining)
			for _, r := range ar {
				if !add("article", r.id, r.title, r.body) {
					break
				}
			}
		}
		if len(items) > 0 {
			labels := map[string]string{"tweet": "X post", "thread": "X thread", "article": "X article"}
			var lines []string
			var refs []string
			for _, it := range items {
				b, _ := json.Marshal(map[string]string{"id": it.ref, "kind": labels[it.kind], "title": it.title, "content": it.content})
				lines = append(lines, string(b))
				refs = append(refs, it.ref)
			}
			out, err := CallLLM(cfg, "detailed_batch", map[string]string{"items": strings.Join(lines, "\n")}, "")
			if err != nil {
				if isRateLimitErr(err.Error()) {
					rateLimited.Store(true)
				}
				if _, has := stats["error"]; !has {
					stats["error"] = truncate(err.Error(), 300)
				}
			} else if got, perr := parseDetailedBatch(out, refs); perr != nil {
				if _, has := stats["error"]; !has {
					stats["error"] = truncate(perr.Error(), 300)
				}
			} else {
				for _, it := range items {
					desc, ok := got[it.ref]
					if !ok {
						stats["skipped"] = stats["skipped"].(int) + 1
						continue
					}
					switch it.kind {
					case "tweet":
						_, _ = eng.DB.ExecArgs("UPDATE tweets SET ai_class='keep', ai_summary=?, ai_done_at=? WHERE tweet_id=? AND ai_class IS NULL", desc, nowISO, it.key)
						stats["kept"] = stats["kept"].(int) + 1
					case "thread":
						_, _ = eng.DB.ExecArgs("UPDATE threads SET ai_summary=?, ai_done_at=? WHERE thread_id=? AND ai_summary IS NULL", desc, nowISO, it.key)
					case "article":
						_, _ = eng.DB.ExecArgs("UPDATE articles SET ai_summary=?, ai_done_at=? WHERE article_id=? AND ai_summary IS NULL", desc, nowISO, it.key)
					}
					classified++
				}
				stats["classified"] = classified
			}
		}
	}

	// --- Topic boxes with remaining budget ---
	remaining = limit - classified
	if remaining > 0 && !rateLimited.Load() {
		built := buildBoxes(eng, cfg, remaining, nowISO, stats)
		stats["boxes_built"] = built
		remaining -= built
	}
	if rateLimited.Load() {
		stats["rate_limited"] = true
	}
	_ = remaining

	var unclassified int64
	_ = eng.DB.Query("SELECT COUNT(*) FROM tweets WHERE (ai_class IS NULL OR ai_summary IS NULL)"+watchlistTweetFilter, func(st *sqlite.Stmt) error {
		unclassified = st.ColumnInt64(0)
		return nil
	})
	stats["unclassified_tweets"] = unclassified
	stats["elapsed_ms"] = float64(time.Since(started).Milliseconds())
	return stats, nil
}

func truncateRunes(s string, n int) string {
	r := []rune(s)
	if len(r) <= n {
		return s
	}
	return string(r[:n])
}

func truncate(s string, n int) string {
	if len(s) > n {
		return s[:n]
	}
	return s
}

func buildBoxes(eng *search.Engine, cfg *Config, budget int, nowISO string, stats map[string]any) int {
	minMs := int64(cfg.BoxMinMinutes * 60000)
	type cand struct {
		vid, lang string
		gen       bool
	}
	var cands []cand
	if qErr := eng.DB.Query("SELECT t.video_id, t.language, t.is_generated FROM transcripts t LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE (t.topic_boxes IS NULL OR t.topic_boxes='') AND t.content_state='complete' AND COALESCE(y.enabled,0)=1 ORDER BY length(t.text) DESC LIMIT 200",
		func(st *sqlite.Stmt) error {
			cands = append(cands, cand{st.ColumnText(0), st.ColumnText(1), st.ColumnInt64(2) != 0})
			return nil
		}); qErr != nil {
		_ = eng.DB.Query("SELECT video_id, language, is_generated FROM transcripts WHERE (topic_boxes IS NULL OR topic_boxes='') AND content_state='complete' ORDER BY length(text) DESC LIMIT 200",
			func(st *sqlite.Stmt) error {
				cands = append(cands, cand{st.ColumnText(0), st.ColumnText(1), st.ColumnInt64(2) != 0})
				return nil
			})
	}
	built := 0
	for _, c := range cands {
		if built >= budget {
			break
		}
		var spansRaw string
		genInt := 0
		if c.gen {
			genInt = 1
		}
		_ = eng.DB.Query("SELECT COALESCE(chunk_spans,'') FROM transcripts WHERE video_id=? AND language=? AND is_generated=? LIMIT 1",
			func(st *sqlite.Stmt) error { spansRaw = st.ColumnText(0); return nil }, c.vid, c.lang, genInt)
		var spans []spanRef
		if err := json.Unmarshal([]byte(spansRaw), &spans); err != nil || len(spans) == 0 {
			continue
		}
		var maxEnd int64
		for _, sp := range spans {
			if sp.EndMs > maxEnd {
				maxEnd = sp.EndMs
			}
		}
		if maxEnd < minMs {
			continue
		}
		var title, channel string
		_ = eng.DB.Query("SELECT COALESCE(v.title,''), COALESCE(y.name, y.handle, '') FROM videos v JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE v.video_id=? AND COALESCE(y.enabled,0)=1",
			func(st *sqlite.Stmt) error { title, channel = st.ColumnText(0), st.ColumnText(1); return nil }, c.vid)
		windows := topicBoxWindows(len(spans), 120)
		var allBoxes []topicBox
		failed := false
		wi := 0
		for wi < len(windows) {
			start, end := windows[wi][0], windows[wi][1]
			local := spans[start:end]
			var lines []string
			for i, sp := range local {
				lines = append(lines, fmt.Sprintf("[%d] (%s-%s) %s", i, mmss(sp.StartMs), mmss(sp.EndMs), sp.Text))
			}
			chunksText := strings.Join(lines, "\n")
			if len(chunksText) > 700000 {
				if len(local) <= 20 {
					failed = true
					break
				}
				mid := start + max(20, len(local)/2)
				rest := append([][2]int{{start, mid}, {mid, end}}, windows[wi+1:]...)
				windows = append(windows[:wi], rest...)
				continue
			}
			out, err := CallLLM(cfg, "topic_boxes", map[string]string{"video_title": title, "channel": channel, "chunks": chunksText}, "")
			if err != nil {
				if _, has := stats["error"]; !has {
					stats["error"] = truncate(err.Error(), 300)
				}
				if isRateLimitErr(err.Error()) {
					stats["rate_limited"] = true
					return built
				}
				failed = true
				break
			}
			localBoxes, err := parseTopics(out, len(local))
			if err != nil {
				if _, has := stats["error"]; !has {
					stats["error"] = truncate(err.Error(), 300)
				}
				failed = true
				break
			}
			for _, b := range localBoxes {
				var g []int
				for _, ci := range b.Chunks {
					if gi := start + ci; gi >= 0 && gi < len(spans) {
						g = append(g, gi)
					}
				}
				if len(g) > 0 {
					sort.Ints(g)
					allBoxes = append(allBoxes, topicBox{Description: b.Description, Chunks: dedupeInts(g), Unclassified: b.Unclassified})
				}
			}
			wi++
		}
		if failed || len(allBoxes) == 0 {
			continue
		}
		boxes := mergeTopicBoxes(cfg, allBoxes, len(spans), title, channel)
		seen := map[int]bool{}
		for i := range boxes {
			var clean []int
			for _, c := range boxes[i].Chunks {
				if c >= 0 && c < len(spans) {
					clean = append(clean, c)
					seen[c] = true
				}
			}
			boxes[i].Chunks = dedupeInts(clean)
			boxes[i].ID = fmt.Sprintf("b%d", i+1)
			if boxes[i].Description == "" {
				boxes[i].Description = "Unclassified"
				boxes[i].Unclassified = true
			}
		}
		var missing []int
		for i := 0; i < len(spans); i++ {
			if !seen[i] {
				missing = append(missing, i)
			}
		}
		if len(missing) > 0 {
			boxes = append(boxes, topicBox{ID: fmt.Sprintf("b%d", len(boxes)+1), Description: "Unclassified: chunks the topic pass did not assign", Chunks: missing, Unclassified: true})
		}
		doc := map[string]any{
			"version": 1, "model": cfg.Model, "built_at": nowISO,
			"chunk_count": len(spans), "boxes": boxes,
		}
		docJSON, _ := json.Marshal(doc)
		sig := embed.SHA256Hex([]byte(spansRaw))
		if len(sig) > 32 {
			sig = sig[:32]
		}
		_, _ = eng.DB.ExecArgs("UPDATE transcripts SET topic_boxes=?, box_sig=?, box_valid=1, ai_done_at=? WHERE video_id=? AND language=? AND is_generated=?",
			string(docJSON), sig, nowISO, c.vid, c.lang, genInt)
		built++
	}
	return built
}

func dedupeInts(in []int) []int {
	seen := map[int]bool{}
	var out []int
	for _, v := range in {
		if !seen[v] {
			seen[v] = true
			out = append(out, v)
		}
	}
	sort.Ints(out)
	return out
}

// BoxMinDurationMs returns the configured minimum YouTube video duration (ms)
// eligible for Topic Boxing from settings.json (default 15m, matching DrainAll).
func BoxMinDurationMs(dataDir string) int64 {
	cfg, _ := LoadConfig(dataDir)
	minM := 15.0
	if cfg != nil {
		minM = cfg.BoxMinMinutes
	}
	if minM <= 0 {
		minM = 15
	}
	return int64(minM) * 60000
}
