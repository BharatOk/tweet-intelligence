package mcp

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"runtime"
	"runtime/debug"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"tweet-intelligence/internal/search"
)

const ProtocolVersion = "2025-03-26"

type Server struct {
	eng        *search.Engine
	mu         sync.Mutex
	sessions   map[string]chan []byte
	onActivity  func(delta int)
	lastCall    atomic.Int64
	startedAt   time.Time
	tightMemory bool
	telemetry   MCPTelemetry
}

// TelemetrySnapshot returns a snapshot of recent MCP tool call latencies and cached heap stats.
func (s *Server) TelemetrySnapshot() TelemetrySnapshot {
	if s == nil {
		var zero MCPTelemetry
		return zero.Snapshot()
	}
	return s.telemetry.Snapshot()
}

// LoadTelemetry restores persisted MCP telemetry from path (missing/corrupt safe).
func (s *Server) LoadTelemetry(path string) {
	if s == nil {
		return
	}
	s.telemetry.Load(path)
}

// FlushTelemetry atomically persists MCP telemetry (< 8 KiB) to path.
func (s *Server) FlushTelemetry(path string) error {
	if s == nil {
		return nil
	}
	return s.telemetry.Flush(path)
}

// SetTightMemory enables per-call embedder release + GC/FreeOSMemory after heavy
// tool calls in stdio mode (when ti-core serve is not running) so back-to-back
// stdio sessions stay strictly under 24 MiB Peak WS & Private.
func (s *Server) SetTightMemory(enabled bool) {
	s.tightMemory = enabled
}

func isHeavyMemoryTool(name string) bool {
	switch name {
	case "search", "research", "related_content", "narrow", "whats_new",
		"daily_brief", "weekly_pulse", "expert_dossier", "compare_experts",
		"playbook_synthesis", "trending_topics", "campaign_diagnose", "hook_bank",
		"pull", "read_source", "read_media":
		return true
	default:
		return false
	}
}

func (s *Server) reclaimAfterCall(toolName string) {
	if !s.tightMemory && s.onActivity != nil {
		return
	}
	if !isHeavyMemoryTool(toolName) {
		return
	}
	if s.eng != nil {
		if s.eng.EmbedderLoaded() {
			s.eng.ReleaseEmbedder()
		}
		s.eng.ShrinkMemory()
	}
	runtime.GC()
	debug.FreeOSMemory()
}

// IdleFor reports time since the last JSON-RPC call (or server start before any call).
func (s *Server) IdleFor() time.Duration {
	last := s.lastCall.Load()
	if last == 0 {
		if s.startedAt.IsZero() {
			return 0
		}
		return time.Since(s.startedAt)
	}
	return time.Since(time.Unix(0, last))
}

func NewServer(eng *search.Engine, onActivity func(int)) *Server {
	return &Server{
		eng:        eng,
		sessions:   make(map[string]chan []byte),
		onActivity: onActivity,
		startedAt:  time.Now(),
	}
}

type ToolDef struct {
	Name        string         `json:"name"`
	Description string         `json:"description"`
	InputSchema map[string]any `json:"inputSchema"`
}

func (s *Server) ToolDefs() []ToolDef {
	return []ToolDef{
		{
			Name:        "search",
			Description: "[START HERE] Manifest-first hybrid search returning compact labeled manifests (no passage text). Pass 1-6 queries for hybrid search, or queries=[] / [\"\"] to browse newest items (respecting kind, author, days, limit, enabled=1, and watchlist purity). Follow with pull(refs=[...]).",
			InputSchema: objSchema(map[string]any{
				"queries":        strArrSchema(),
				"query":          map[string]any{"type": "string", "description": "Optional single-query alias for queries (e.g. 'cold email deliverability')."},
				"rows_per_query": intSchema(8),
				"limit":          intSchema(8),
				"kind":           strSchema(),
				"author":         strSchema(),
				"days":            intSchema(0),
				"prefer_recent":   boolSchema(true),
				"bookmarked_only":     boolSchema(false),
				"offset":              intSchema(0),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "pull",
			Description: "[PREFERRED] Fetch verbatim content (plus attached X image vision analysis and native image blocks) for selected refs within one total token budget.",
			InputSchema: objSchema(map[string]any{
				"refs":           strArrSchema(),
				"budget":         intSchema(8000),
				"include_images": boolSchema(false),
			}, "refs"),
		},
		{
			Name:        "read_media",
			Description: "Read attached X or LinkedIn images (vision analysis, extracted text, download status, and native MCP image blocks) for a tweet, thread, article, or LinkedIn post ref.",
			InputSchema: objSchema(map[string]any{
				"ref":            strSchema(),
				"include_images": boolSchema(true),
			}, "ref"),
		},
		{
			Name:        "narrow",
			Description: "Re-rank refs already in hand against a new sub-question locally.",
			InputSchema: objSchema(map[string]any{
				"refs":     strArrSchema(),
				"question": strSchema(),
			}, "refs", "question"),
		},
		{
			Name:        "list_boxes",
			Description: "List saved Topic Boxes for a YouTube video.",
			InputSchema: objSchema(map[string]any{"video_id": strSchema()}, "video_id"),
		},
		{
			Name:        "research",
			Description: "Return a compact, token-budgeted evidence pack across saved X posts, Articles, YouTube transcripts, and LinkedIn posts.",
			InputSchema: objSchema(map[string]any{
				"questions":     strArrSchema(),
				"query":         map[string]any{"type": "string", "description": "Optional single-query alias for questions (e.g. 'cold email deliverability')."},
				"max_tokens":    intSchema(6000),
				"kind":          strSchema(),
				"author":        strSchema(),
				"days":          intSchema(0),
				"per_author":      intSchema(4),
				"prefer_recent":       boolSchema(true),
				"bookmarked_only":     boolSchema(false),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "read_source",
			Description: "Read full or windowed text (plus attached X images when present) around a ref with optional cursor pagination.",
			InputSchema: objSchema(map[string]any{
				"ref":            strSchema(),
				"max_tokens":     intSchema(3000),
				"cursor":         intSchema(0),
				"include_images": boolSchema(false),
			}, "ref"),
		},
		{
			Name:        "related_content",
			Description: "Find archive material semantically similar to a ref, excluding that source.",
			InputSchema: objSchema(map[string]any{
				"ref":                 strSchema(),
				"max_tokens":          intSchema(4000),
				"per_author":          intSchema(3),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}, "ref"),
		},
		{
			Name:        "list_experts",
			Description: "List X authors, YouTube channels, and LinkedIn experts with counts and latest dates.",
			InputSchema: objSchema(map[string]any{"limit": intSchema(40)}),
		},
		{
			Name:        "whats_new",
			Description: "Digest of posts, articles, and videos added in the last N days.",
			InputSchema: objSchema(map[string]any{"days": intSchema(7), "max_tokens": intSchema(3000), "bookmarked_only": boolSchema(false), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}),
		},
		{
			Name:        "daily_brief",
			Description: "Daily morning brief of niche arrivals grouped by format with citations.",
			InputSchema: objSchema(map[string]any{"hours": intSchema(24), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}),
		},
		{
			Name:        "weekly_pulse",
			Description: "Executive GTM digest: most active curated experts, new X articles, visual/image highlights, and new YouTube videos with topic boxes.",
			InputSchema: objSchema(map[string]any{"days": intSchema(7), "limit": intSchema(10), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}),
		},
		{
			Name:        "expert_dossier",
			Description: "Single-call cross-platform creator dossier: X posts, X articles, visual frameworks, YouTube videos/topic boxes, LinkedIn posts, and pinned playbooks for one expert.",
			InputSchema: objSchema(map[string]any{
				"author": strSchema(),
				"handle": map[string]any{"type": "string", "description": "Optional alias for author (X handle with/without @, YouTube channel name/handle, or LinkedIn slug)."},
				"days":                intSchema(0),
				"limit":               intSchema(8),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "pinned_playbooks",
			Description: "List Bharat's saved/pinned GTM playbooks (optionally filtered by tag).",
			InputSchema: objSchema(map[string]any{
				"tag":                 strSchema(),
				"limit":               intSchema(50),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "pin_item",
			Description: "Save/pin a high-signal tweet, article, thread, or video ref as a reusable GTM playbook with an optional note and tag.",
			InputSchema: objSchema(map[string]any{
				"ref":  strSchema(),
				"note": strSchema(),
				"tag":  strSchema(),
			}, "ref"),
		},
		{
			Name:        "unpin_item",
			Description: "Remove a ref from Bharat's pinned GTM playbooks.",
			InputSchema: objSchema(map[string]any{
				"ref": strSchema(),
			}, "ref"),
		},
		{
			Name:        "compare_experts",
			Description: "Side-by-side comparison of what multiple watched experts say about one GTM topic across X posts, Vision LLM charts/screenshots, X articles, and YouTube videos.",
			InputSchema: objSchema(map[string]any{
				"topic":   strSchema(),
				"authors": strArrSchema(),
				"days":                intSchema(0),
				"limit":               intSchema(6),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}, "topic"),
		},
		{
			Name:        "playbook_synthesis",
			Description: "Single-call token-budgeted GTM playbook pack for one topic: Core X tactics, Vision LLM visual/chart frameworks, X articles, and YouTube playbooks with exact refs.",
			InputSchema: objSchema(map[string]any{
				"topic":      strSchema(),
				"days":                intSchema(0),
				"max_tokens":          intSchema(3500),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}, "topic"),
		},
		{
			Name:        "trending_topics",
			Description: "GTM Trending Radar over the last N days: hottest themes, most active watched experts, top-engaged posts, and newest Vision LLM visual frameworks.",
			InputSchema: objSchema(map[string]any{
				"days":                intSchema(7),
				"limit":               intSchema(8),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "campaign_diagnose",
			Description: "Decompose a GTM campaign symptom (e.g. '0.6% cold email reply rate') into Deliverability, Targeting/Enrichment, Copy/Offer, and Visual Benchmarks from watched experts.",
			InputSchema: objSchema(map[string]any{
				"symptom": strSchema(),
				"niche":               strSchema(),
				"days":                intSchema(0),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}, "symptom"),
		},
		{
			Name:        "hook_bank",
			Description: "Extract top-performing opening hooks and headline angles from watched experts for any GTM topic, ranked by engagement and relevance.",
			InputSchema: objSchema(map[string]any{
				"topic": strSchema(),
				"days":                intSchema(0),
				"limit":               intSchema(10),
				"exclude_refs":        strArrSchema(),
				"exclude_ledger_path": strSchema(),
			}),
		},
		{
			Name:        "archive_status",
			Description: "Coverage and data-quality report: counts, missing embeddings, date range, index size.",
			InputSchema: objSchema(map[string]any{}),
		},
		{
			Name:        "errors",
			Description: "List recorded errors across facets/sources including stale indicators.",
			InputSchema: objSchema(map[string]any{
				"unresolved_only": boolSchema(true),
				"facet":           strSchema(),
				"source":          strSchema(),
				"limit":           intSchema(50),
				"stale_only":      boolSchema(false),
			}),
		},
		{
			Name:        "search_tweets",
			Description: "[LEGACY — prefer search + pull] Hybrid search over X tweets.",
			InputSchema: objSchema(map[string]any{
				"query": strSchema(), "author": strSchema(), "days": intSchema(0),
				"historical": map[string]any{"type": "boolean", "default": false, "description": "When true, includes older historical tweets beyond default recency windows."},
				"limit": intSchema(50), "offset": intSchema(0), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema(),
			}, "query"),
		},
		{
			Name:        "get_thread",
			Description: "[LEGACY — prefer pull] Retrieve full X thread by thread_id or root tweet_id.",
			InputSchema: objSchema(map[string]any{"thread_id": strSchema()}, "thread_id"),
		},
		{
			Name:        "get_article",
			Description: "[LEGACY — prefer pull] Retrieve stored X article by article_id or url.",
			InputSchema: objSchema(map[string]any{"article_id": strSchema()}, "article_id"),
		},
		{
			Name:        "get_recent_tweets",
			Description: "[LEGACY — prefer whats_new or search(queries=[''])] List most recent stored tweets.",
			InputSchema: objSchema(map[string]any{"limit": intSchema(20), "hours": intSchema(0), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}),
		},
		{
			Name:        "get_tweets_by_author",
			Description: "[LEGACY — prefer expert_dossier] List tweets saved for a specific X author handle or author_id.",
			InputSchema: objSchema(map[string]any{"author": strSchema(), "limit": intSchema(25), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}, "author"),
		},
		{
			Name:        "search_youtube_transcripts",
			Description: "[LEGACY — prefer search(kind='youtube')] Hybrid search over YouTube transcripts.",
			InputSchema: objSchema(map[string]any{
				"query": strSchema(), "author": strSchema(), "days": intSchema(0),
				"limit": intSchema(20), "offset": intSchema(0), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema(),
			}, "query"),
		},
		{
			Name:        "get_video_transcript",
			Description: "[LEGACY — prefer list_boxes + pull] Retrieve windowed transcript for a YouTube video_id.",
			InputSchema: objSchema(map[string]any{"video_id": strSchema(), "max_tokens": intSchema(3000)}, "video_id"),
		},
		{
			Name:        "get_channel_videos",
			Description: "[LEGACY — prefer list_experts or expert_dossier] List videos discovered for a YouTube channel_id.",
			InputSchema: objSchema(map[string]any{"channel_id": strSchema(), "limit": intSchema(20), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema()}, "channel_id"),
		},
		{
			Name:        "search_all",
			Description: "[LEGACY — prefer search] Unified hybrid search across tweets, articles, and YouTube transcripts.",
			InputSchema: objSchema(map[string]any{
				"query": strSchema(), "kind": strSchema(), "author": strSchema(),
				"days": intSchema(0), "limit": intSchema(30), "offset": intSchema(0), "exclude_refs": strArrSchema(), "exclude_ledger_path": strSchema(),
			}, "query"),
		},
	}
}

var mcpParamDescriptions = map[string]string{
	"queries":         "1-6 search queries for hybrid FTS+vector search, or [] / [\"\"] to browse newest items.",
	"query":           "Search query string or topic phrase.",
	"questions":       "1-6 research questions to pack evidence for within max_tokens.",
	"question":        "Focused sub-question to re-rank refs against.",
	"refs":            "List of archive refs (tweet:<id>, thread:<id>, article:<id>, youtube:<id>, linkedin:<id>).",
	"ref":             "Single archive ref (tweet:<id>, thread:<id>, article:<id>, youtube:<id>, or linkedin:<id>).",
	"budget":          "Total output token budget across all pulled refs (500-30000, default 8000).",
	"max_tokens":      "Maximum output tokens for this response.",
	"include_images":  "When true, attaches native MCP image content blocks for X photos alongside text.",
	"kind":            "Optional filter: tweet, thread, article, youtube, linkedin, or all.",
	"bookmarked_only": "When true, restricts X results to bookmarked tweets (is_bookmarked = 1).",
	"author":          "Optional X handle (with or without @) or YouTube channel name/handle filter.",
	"handle":          "X handle (e.g. @alexberman) or YouTube channel name/handle.",
	"experts":         "2-5 X handles or YouTube channel names to compare side-by-side.",
	"days":            "Lookback window in days (0 = all time).",
	"hours":           "Lookback window in hours (default 24, max 336).",
	"limit":           "Maximum number of items to return.",
	"rows_per_query":  "Maximum manifest rows returned per query (default 8).",
	"per_author":      "Maximum passages per author to keep results diverse.",
	"prefer_recent":   "When true, applies a gentle recency boost to recent archive items.",
	"cursor":          "Character/chunk offset for paginating long sources.",
	"video_id":        "11-character YouTube video ID.",
	"topic":           "GTM topic, tactic, or framework to synthesize or analyze.",
	"problem":         "Campaign symptom or GTM bottleneck to diagnose (e.g. low reply rate, spam placement).",
	"note":            "Short note explaining why this item was pinned to Bharat's playbook library.",
	"tag":             "Category tag for the pin (e.g. deliverability, hooks, clay, pricing).",
	"action":          "Action to perform (list, add, remove, update).",
	"weight":          "Author ranking multiplier (0.25-4.0; default 1.0).",
	"since":           "Optional ISO date (YYYY-MM-DD) lower bound.",
	"until":           "Optional ISO date (YYYY-MM-DD) upper bound.",
	"article_id":      "X Article ID to fetch.",
	"authors":         "List of 2-5 X handles or YouTube channel names to compare.",
	"capabilities":    "Optional client capability metadata.",
	"channel_id":      "YouTube channel ID (e.g. UC...) or handle.",
	"error":           "Optional error code or message filter.",
	"facet":           "Error facet filter (e.g. x, youtube, llm, media, core).",
	"items":           "List of items or refs to inspect.",
	"niche":           "Optional GTM niche or vertical focus (e.g. B2B SaaS, agencies).",
	"offset":          "Pagination offset for search, browse, and list queries (default 0).",
	"source":          "Source filter (x, youtube, llm, media, core).",
	"stale_only":      "When true, returns only stale error ledger rows.",
	"symptom":         "Campaign symptom or GTM bottleneck to diagnose (e.g. low reply rate, spam placement).",
	"thread_id":       "Root tweet ID of an X thread.",
	"tools":           "Optional list of tool names to filter or inspect.",
	"unresolved_only":     "When true, returns only unresolved error rows.",
	"exclude_refs":        "Optional list of already-seen archive refs (tweet:<id>, thread:<id>, article:<id>, youtube:<id>, linkedin:<id>) to exclude BEFORE top-K/limit/token truncation so results backfill with net-new items.",
	"exclude_ledger_path": "Optional local path to a markdown/text ledger file (e.g. ti_reference_ledger.md, <=5 MiB) whose archive refs are regex-extracted read-only and unioned with exclude_refs before truncation.",
}

func objSchema(props map[string]any, req ...string) map[string]any {
	annotated := make(map[string]any, len(props))
	for k, v := range props {
		if pm, ok := v.(map[string]any); ok {
			cp := make(map[string]any, len(pm)+1)
			for pk, pv := range pm {
				cp[pk] = pv
			}
			if _, has := cp["description"]; !has {
				if d, ok := mcpParamDescriptions[k]; ok {
					cp["description"] = d
				}
			}
			annotated[k] = cp
		} else {
			annotated[k] = v
		}
	}
	m := map[string]any{"type": "object", "properties": annotated}
	if len(req) > 0 {
		m["required"] = req
	}
	return m
}
func strSchema() map[string]any          { return map[string]any{"type": "string"} }
func intSchema(def int) map[string]any   { return map[string]any{"type": "integer", "default": def} }
func boolSchema(def bool) map[string]any { return map[string]any{"type": "boolean", "default": def} }
func strArrSchema() map[string]any {
	return map[string]any{"type": "array", "items": map[string]any{"type": "string"}}
}

type rpcReq struct {
	JSONRPC string          `json:"jsonrpc"`
	ID      json.RawMessage `json:"id,omitempty"`
	Method  string          `json:"method"`
	Params  json.RawMessage `json:"params,omitempty"`
}

func (s *Server) HandleJSONRPC(raw []byte) ([]byte, bool) {
	s.lastCall.Store(time.Now().UnixNano())
	var req rpcReq
	if err := json.Unmarshal(raw, &req); err != nil {
		b, _ := json.Marshal(map[string]any{
			"jsonrpc": "2.0", "id": nil,
			"error": map[string]any{"code": -32700, "message": "Parse error: " + err.Error()},
		})
		return b, true
	}
	if len(req.ID) == 0 || string(req.ID) == "null" {
		// Notification
		return nil, false
	}
	reply := func(result any) ([]byte, bool) {
		b, _ := json.Marshal(map[string]any{"jsonrpc": "2.0", "id": req.ID, "result": result})
		return b, true
	}
	replyErr := func(code int, msg string) ([]byte, bool) {
		b, _ := json.Marshal(map[string]any{
			"jsonrpc": "2.0", "id": req.ID,
			"error": map[string]any{"code": code, "message": msg},
		})
		return b, true
	}

	switch req.Method {
	case "initialize":
		proto := ProtocolVersion
		var initParams struct {
			ProtocolVersion string `json:"protocolVersion"`
		}
		if len(req.Params) > 0 && json.Unmarshal(req.Params, &initParams) == nil {
			switch strings.TrimSpace(initParams.ProtocolVersion) {
			case "2024-11-05", "2025-03-26":
				proto = strings.TrimSpace(initParams.ProtocolVersion)
			}
		}
		return reply(map[string]any{
			"protocolVersion": proto,
			"capabilities":    map[string]any{"tools": map[string]any{"listChanged": false}},
			"serverInfo":      map[string]any{"name": "Tweet Intelligence", "version": "2.0.0-go"},
		})
	case "ping":
		return reply(map[string]any{})
	case "tools/list":
		// Wave 92A P2-2: hide [LEGACY ...] alias tools by default; dispatch stays fully functional.
		defs := s.ToolDefs()
		if os.Getenv("TI_SHOW_LEGACY_TOOLS") != "1" {
			visible := make([]ToolDef, 0, len(defs))
			for _, d := range defs {
				if !strings.HasPrefix(d.Description, "[LEGACY") {
					visible = append(visible, d)
				}
			}
			defs = visible
		}
		return reply(map[string]any{"tools": defs})
	case "tools/call":
		var call struct {
			Name      string         `json:"name"`
			Arguments map[string]any `json:"arguments"`
		}
		if err := json.Unmarshal(req.Params, &call); err != nil {
			return replyErr(-32602, "Invalid params: "+err.Error())
		}
		start := time.Now()
		content, isErr := s.callToolContent(call.Name, call.Arguments)
		s.telemetry.RecordTool(call.Name, time.Since(start), isErr)
		s.reclaimAfterCall(call.Name)
		return reply(map[string]any{
			"content": content,
			"isError": isErr,
		})
	default:
		return replyErr(-32601, "Method not found: "+req.Method)
	}
}

func (s *Server) callToolContent(name string, args map[string]any) ([]map[string]any, bool) {
	if args == nil {
		args = map[string]any{}
	}
	if name == "read_media" {
		txt, blocks, err := s.eng.ReadMedia(asString(args["ref"]), asBool(args["include_images"], true))
		if err != nil {
			return []map[string]any{{"type": "text", "text": err.Error()}}, true
		}
		content := []map[string]any{{"type": "text", "text": txt}}
		for _, blk := range blocks {
			content = append(content, map[string]any{
				"type":     "image",
				"data":     blk.Base64Data,
				"mimeType": blk.MimeType,
			})
		}
		return content, false
	}
	txt, isErr := s.callTool(name, args)
	content := []map[string]any{{"type": "text", "text": txt}}
	// Wave 32/38: a Bad-ref pull error must return immediately with isError=true
	// and never append native image blocks to an error response.
	if name == "pull" && strings.Contains(txt, "ERROR: Bad ref") {
		return content, true
	}
	// Default include_images=false on pull/read_source/get_tweet to save agent vision tokens
	// (text already carries Vision LLM summaries; use read_media or include_images=true for raw PNGs).
	if !isErr && asBool(args["include_images"], false) {
		var refs []string
		switch name {
		case "pull":
			refs = asStringSlice(args["refs"])
		case "read_source":
			if r := asString(args["ref"]); r != "" {
				refs = []string{r}
			}
		case "get_tweet":
			if tid := asString(args["tweet_id"]); tid != "" {
				refs = []string{"tweet:" + tid}
			}
		}
		if len(refs) > 0 {
			for _, blk := range s.eng.CollectMediaBlocks(refs, 4, 3500000) {
				content = append(content, map[string]any{
					"type":     "image",
					"data":     blk.Base64Data,
					"mimeType": blk.MimeType,
				})
			}
		}
	}
	return content, isErr
}

func parseExclude(args map[string]any) *search.ExcludeSet {
	refs := asStringSlice(args["exclude_refs"])
	ledger := strings.TrimSpace(asString(args["exclude_ledger_path"]))
	if len(refs) == 0 && ledger == "" {
		return nil
	}
	return search.NewExcludeSetFromInputs(refs, ledger)
}

func appendExcludeWarnings(out string, excl *search.ExcludeSet) string {
	if excl == nil {
		return out
	}
	var suffix []string
	tel := ""
	if excl.Active() {
		tel = excl.TelemetryLine(excl.HitCount())
		if tel != "" {
			suffix = append(suffix, tel)
		}
	}
	if len(excl.Warnings) > 0 && !strings.Contains(tel, "exclude_ledger_warning:") {
		suffix = append(suffix, "[exclude warning: "+strings.Join(excl.Warnings, "; ")+"]")
	}
	if len(suffix) == 0 {
		return out
	}
	return out + "\n\n" + strings.Join(suffix, "\n")
}

func (s *Server) callTool(name string, args map[string]any) (string, bool) {
	if args == nil {
		args = map[string]any{}
	}
	excl := parseExclude(args)
	switch name {
	case "search":
		qs := asStringSlice(args["queries"])
		if len(qs) == 0 {
			if q := strings.TrimSpace(asString(args["query"])); q != "" {
				qs = []string{q}
			}
		}
		rpq := asInt(args["rows_per_query"], 0)
		if rpq <= 0 {
			rpq = asInt(args["limit"], 8)
		}
		bookmarkedOnly := asBool(args["bookmarked_only"], false)
		if len(qs) == 0 {
			return s.browseManifest(asString(args["kind"]), asString(args["author"]), asInt(args["days"], 0), rpq, asInt(args["offset"], 0), bookmarkedOnly, excl)
		}
		aw := s.eng.LoadAuthorWeights()
		out, err := s.eng.ManifestSearch(search.ManifestParams{
			Queries:        qs,
			RowsPerQuery:   rpq,
			Offset:         asInt(args["offset"], 0),
			Kind:           asString(args["kind"]),
			Author:         asString(args["author"]),
			Days:           asInt(args["days"], 0),
			PreferRecent:   asBool(args["prefer_recent"], true),
			BookmarkedOnly: bookmarkedOnly,
			AuthorWeights:  aw,
			Exclude:        excl,
		})
		if err != nil {
			return err.Error(), true
		}
		return appendExcludeWarnings(out, excl), false

	case "pull":
		out, err := s.eng.Pull(asStringSlice(args["refs"]), asInt(args["budget"], 8000))
		if err != nil {
			return err.Error(), true
		}
		return out, false

	case "narrow":
		out, err := s.eng.Narrow(asStringSlice(args["refs"]), asString(args["question"]))
		if err != nil {
			return err.Error(), true
		}
		return out, false

	case "list_boxes":
		vid := strings.TrimSpace(asString(args["video_id"]))
		if vid == "" {
			return "Provide a YouTube video_id to list Topic Boxes.", true
		}
		return s.eng.ListBoxes(vid), false

	case "research":
		qs := asStringSlice(args["questions"])
		if len(qs) == 0 {
			qs = asStringSlice(args["queries"])
		}
		if len(qs) == 0 {
			qs = asStringSlice(args["question"])
		}
		if len(qs) == 0 {
			qs = asStringSlice(args["query"])
		}
		if len(qs) == 0 {
			rKind := strings.TrimSpace(asString(args["kind"]))
			rAuth := strings.TrimSpace(asString(args["author"]))
			rDays := asInt(args["days"], 0)
			rBookmarked := asBool(args["bookmarked_only"], false)
			if rKind != "" || rAuth != "" || rDays > 0 || rBookmarked {
				return s.browseManifest(rKind, rAuth, rDays, 12, 0, rBookmarked, excl)
			}
			return "Provide at least one research question via 'questions' or 'query' (or filter by 'kind'/'author'/'days').", true
		}
		if asBool(args["bookmarked_only"], false) {
			if rk := strings.ToLower(strings.TrimSpace(asString(args["kind"]))); rk != "" && rk != "tweet" && rk != "tweets" && rk != "x" && rk != "all" {
				return fmt.Sprintf("bookmarked_only=true only supports X tweets (got kind=%q).", rk), true
			}
			res, err := s.eng.ResearchBookmarkedWithExclude(qs, asString(args["author"]), asInt(args["days"], 0), asInt(args["max_tokens"], 6000), asInt(args["per_author"], 4), asBool(args["prefer_recent"], true), excl)
			if err != nil {
				return "bookmarked research failed: " + err.Error(), true
			}
			return appendExcludeWarnings(search.FormatPack(res), excl), false
		}
		aw := s.eng.LoadAuthorWeights()
		res, err := s.eng.Research(search.ResearchParams{
			Queries:       qs,
			MaxTokens:     asInt(args["max_tokens"], 6000),
			Kind:          asString(args["kind"]),
			Author:        asString(args["author"]),
			Days:          asInt(args["days"], 0),
			PerAuthor:     asInt(args["per_author"], 4),
			PreferRecent:  asBool(args["prefer_recent"], true),
			AuthorWeights: aw,
			Exclude:       excl,
		})
		if err != nil {
			return err.Error(), true
		}
		return appendExcludeWarnings(search.FormatPack(res), excl), false

	case "read_source":
		var cursorPtr *int
		if _, ok := args["cursor"]; ok && args["cursor"] != nil {
			c := asInt(args["cursor"], 0)
			cursorPtr = &c
		}
		out, err := s.eng.ReadSource(asString(args["ref"]), asInt(args["max_tokens"], 3000), cursorPtr)
		if err != nil {
			return err.Error(), true
		}
		return out, false

	case "related_content":
		ref := strings.TrimSpace(asString(args["ref"]))
		if ref == "" {
			return "Provide a ref (e.g. tweet:<id>, article:<id>, or youtube:<id>) to find related content.", true
		}
		src := strings.SplitN(strings.SplitN(ref, "#", 2)[0], "@", 2)[0]
		res, err := s.eng.Research(search.ResearchParams{
			MaxTokens:     asInt(args["max_tokens"], 4000),
			PerAuthor:     asInt(args["per_author"], 3),
			SeedSource:    src,
			AuthorWeights: s.eng.LoadAuthorWeights(),
			Exclude:       excl,
		})
		if err != nil {
			return err.Error(), true
		}
		if len(res.Passages) == 0 {
			return appendExcludeWarnings(fmt.Sprintf("No related archive passages found for %q (the ref may not be embedded yet or has no resolvable title/terms). Try search(queries=[...]) with key topics from the post.", ref), excl), false
		}
		return appendExcludeWarnings(search.FormatPack(res), excl), false

	case "list_experts", "list_authors":
		return s.eng.ListExperts(asInt(args["limit"], 40)), false

	case "list_channels":
		return s.eng.ListExperts(asInt(args["limit"], 40)), false

	case "whats_new":
		return appendExcludeWarnings(s.eng.WhatsNewWithExclude(asInt(args["days"], 7), asInt(args["max_tokens"], 3000), asBool(args["bookmarked_only"], false), excl), excl), false

	case "daily_brief":
		return appendExcludeWarnings(s.eng.DailyBriefWithExclude(asInt(args["hours"], 24), excl), excl), false

	case "weekly_pulse":
		return appendExcludeWarnings(s.eng.WeeklyPulseWithExclude(asInt(args["days"], 7), asInt(args["limit"], 10), excl), excl), false

	case "expert_dossier":
		author := strings.TrimSpace(asString(args["author"]))
		if author == "" {
			author = strings.TrimSpace(asString(args["handle"]))
		}
		return appendExcludeWarnings(s.eng.ExpertDossierWithExclude(author, asInt(args["days"], 0), asInt(args["limit"], 8), excl), excl), false

	case "pinned_playbooks":
		return appendExcludeWarnings(s.eng.FormatPinnedPlaybooksWithExclude(asString(args["tag"]), asInt(args["limit"], 50), excl), excl), false

	case "pin_item":
		rec, err := s.eng.PinItem(asString(args["ref"]), asString(args["note"]), asString(args["tag"]))
		if err != nil {
			return err.Error(), true
		}
		return fmt.Sprintf("Pinned %s [%s] (%s) — %s", rec.Ref, rec.Tag, rec.Author, rec.Title), false

	case "unpin_item":
		removed, err := s.eng.UnpinItem(asString(args["ref"]))
		if err != nil {
			return err.Error(), true
		}
		if !removed {
			return fmt.Sprintf("%s was not pinned.", asString(args["ref"])), false
		}
		return fmt.Sprintf("Unpinned %s.", asString(args["ref"])), false

	case "compare_experts":
		return appendExcludeWarnings(s.eng.CompareExpertsWithExclude(asString(args["topic"]), strings.Join(asStringSlice(args["authors"]), ","), asInt(args["days"], 0), asInt(args["limit"], 6), excl), excl), false

	case "playbook_synthesis":
		return appendExcludeWarnings(s.eng.PlaybookSynthesisWithExclude(asString(args["topic"]), asInt(args["days"], 0), asInt(args["max_tokens"], 3500), excl), excl), false

	case "trending_topics":
		return appendExcludeWarnings(s.eng.TrendingTopicsWithExclude(asInt(args["days"], 7), asInt(args["limit"], 8), excl), excl), false

	case "campaign_diagnose":
		sym := strings.TrimSpace(asString(args["symptom"]))
		if sym == "" {
			sym = strings.TrimSpace(asString(args["issue"]))
		}
		if sym == "" {
			sym = strings.TrimSpace(asString(args["problem"]))
		}
		if sym == "" {
			sym = strings.TrimSpace(asString(args["query"]))
		}
		return appendExcludeWarnings(s.eng.CampaignDiagnoseWithExclude(sym, asString(args["niche"]), asInt(args["days"], 0), excl), excl), false

	case "hook_bank":
		return appendExcludeWarnings(s.eng.HookBankWithExclude(asString(args["topic"]), asInt(args["days"], 0), asInt(args["limit"], 10), excl), excl), false

	case "archive_status", "get_status":
		return s.eng.ArchiveStatus(), false

	case "errors":
		return s.eng.ErrorsText(
			asBool(args["unresolved_only"], true),
			asString(args["facet"]),
			asString(args["source"]),
			asInt(args["limit"], 50),
			asBool(args["stale_only"], false),
		), false

	case "search_tweets":
		return s.legacySearch(asString(args["query"]), "tweet", asString(args["author"]), asInt(args["days"], 0),
			asBool(args["historical"], false), asInt(args["limit"], 50), asInt(args["offset"], 0), "search_tweets", excl)

	case "search_youtube_transcripts", "search_youtube":
		return s.legacySearch(asString(args["query"]), "youtube", asString(args["author"]), asInt(args["days"], 0),
			asBool(args["historical"], false), asInt(args["limit"], 20), asInt(args["offset"], 0), name, excl)

	case "search_all":
		return s.legacySearch(asString(args["query"]), asString(args["kind"]), asString(args["author"]), asInt(args["days"], 0),
			asBool(args["historical"], false), asInt(args["limit"], 30), asInt(args["offset"], 0), "search_all", excl)

	case "get_thread":
		tid := strings.TrimSpace(asString(args["thread_id"]))
		if tid == "" {
			return "Provide a thread_id or root tweet_id.", true
		}
		return s.eng.GetThreadText(tid), false

	case "get_article":
		aid := strings.TrimSpace(asString(args["article_id"]))
		if aid == "" {
			return "Provide an article_id or article URL.", true
		}
		return s.eng.GetArticleText(aid), false

	case "get_tweet":
		tid := strings.TrimSpace(asString(args["tweet_id"]))
		if tid == "" {
			return "Provide a tweet_id.", true
		}
		out, err := s.eng.ReadSource("tweet:"+tid, 3000, nil)
		if err != nil {
			return err.Error(), true
		}
		return out, false

	case "get_recent_tweets":
		return appendExcludeWarnings(s.eng.GetRecentTweetsTextWithExclude(asInt(args["limit"], 20), asInt(args["hours"], 0), excl), excl), false

	case "get_tweets_by_author":
		auth := strings.TrimSpace(asString(args["author"]))
		if auth == "" {
			return "Provide an X author handle or author_id. Call list_experts to see available authors.", true
		}
		return s.legacySearch("", "tweet", auth, 0, false, asInt(args["limit"], 25), 0, "get_tweets_by_author", excl)

	case "get_video_transcript", "get_transcript":
		vid := strings.TrimSpace(asString(args["video_id"]))
		if vid == "" {
			return "Provide a YouTube video_id.", true
		}
		out, err := s.eng.ReadSource("youtube:"+vid, asInt(args["max_tokens"], 3000), nil)
		if err != nil {
			return err.Error(), true
		}
		return out, false

	case "get_channel_videos":
		cid := strings.TrimSpace(asString(args["channel_id"]))
		if cid == "" {
			return "Provide a YouTube channel_id. Call list_experts to see tracked channels.", true
		}
		return appendExcludeWarnings(s.eng.GetChannelVideosTextWithExclude(cid, asInt(args["limit"], 20), excl), excl), false

	default:
		return fmt.Sprintf("Unknown tool: %s", name), true
	}
}

func (s *Server) browseManifest(kind, author string, days, limit, offset int, bookmarkedOnly bool, excl *search.ExcludeSet) (string, bool) {
	if bookmarkedOnly {
		if rk := strings.ToLower(strings.TrimSpace(kind)); rk != "" && rk != "tweet" && rk != "tweets" && rk != "x" && rk != "all" {
			return fmt.Sprintf("bookmarked_only=true only supports X tweets (got kind=%q).", rk), true
		}
	}
	if offset < 0 {
		offset = 0
	}
	if limit <= 0 {
		limit = 8
	}
	if limit > 25 {
		limit = 25
	}
	if days < 0 {
		days = 0
	}
	res, err := s.eng.SearchContent(search.SearchParams{
		Query:          "",
		Kind:           kind,
		Author:         author,
		Days:           days,
		Limit:          limit,
		Offset:         offset,
		WatchlistOnly:  true,
		BookmarkedOnly: bookmarkedOnly,
		AuthorWeights:  s.eng.LoadAuthorWeights(),
		Exclude:        excl,
	})
	if err != nil {
		return err.Error(), true
	}
	if res.Ambiguous {
		return fmt.Sprintf("AMBIGUOUS_AUTHOR: candidates %s. Re-run with a specific handle.",
			s.eng.DescribeAuthorCandidates(res.Candidates)), false
	}
	if len(res.Items) == 0 {
		if excl != nil && excl.Active() {
			msg := fmt.Sprintf("BROWSE MANIFEST (0 net-new rows — excluded %d known hits of %d) | no remaining items matched filters (kind=%q, author=%q, days=%d).", excl.HitCount(), res.Total, kind, author, days)
			return appendExcludeWarnings(msg, excl), false
		}
		return appendExcludeWarnings(fmt.Sprintf("BROWSE MANIFEST (0 of %d) | no items matched filters (kind=%q, author=%q, days=%d).", res.Total, kind, author, days), excl), false
	}
	out := []string{fmt.Sprintf("BROWSE MANIFEST (newest first | showing %d of %d) | no passage text included | choose rows, then pull(refs=[...], budget=...)", len(res.Items), res.Total)}
	for _, it := range res.Items {
		k, _ := it["kind"].(string)
		cid := fmt.Sprint(it["canonical_id"])
		auth := strings.TrimPrefix(fmt.Sprint(it["author"]), "@")
		dt := fmt.Sprint(it["date"])
		if len(dt) > 10 {
			dt = dt[:10]
		}
		label := "X post"
		if bookmarkedOnly {
			label = "X bookmark"
		}
		ref := "tweet:" + cid
		summary := ""
		if sVal, ok := it["ai_summary"].(string); ok && strings.TrimSpace(sVal) != "" {
			summary = strings.TrimSpace(sVal)
		}
		switch k {
		case "article":
			label = "X article"
			ref = "article:" + cid
			if summary == "" {
				if ttl, _ := it["title"].(string); strings.TrimSpace(ttl) != "" {
					summary = strings.TrimSpace(ttl)
				}
			}
		case "youtube", "transcript":
			label = "YouTube"
			ref = "youtube:" + cid
			if summary == "" {
				if ttl, _ := it["title"].(string); strings.TrimSpace(ttl) != "" {
					summary = strings.TrimSpace(ttl)
				}
			}
		case "linkedin":
			label = "LinkedIn"
			ref = "linkedin:" + cid
		}
		// D-060: Manifests never emit verbatim post text; use explicit placeholder when undescribed.
		if summary == "" {
			summary = "[undescribed]"
		}
		// Wave 92A P2-1: never double the @ when the author string already carries "(@handle)".
		if auth != "" && !strings.Contains(auth, "(@") {
			auth = "@" + auth
		}
		out = append(out, fmt.Sprintf("- [%s] %s | %s | %s | ref: %s", label, auth, dt, summary, ref))
	}
	return appendExcludeWarnings(strings.Join(out, "\n"), excl), false
}

func (s *Server) legacySearch(query, kind, author string, days int, hist bool, limit, offset int, label string, excl *search.ExcludeSet) (string, bool) {
	res, err := s.eng.SearchContent(search.SearchParams{
		Query:         query,
		Kind:          kind,
		Author:        author,
		Days:          days,
		Historical:    hist,
		Limit:         limit,
		Offset:        offset,
		AuthorWeights: s.eng.LoadAuthorWeights(),
		Exclude:       excl,
	})
	if err != nil {
		return fmt.Sprintf("Error executing %s: %v", label, err), true
	}
	if res.Ambiguous {
		return fmt.Sprintf("AMBIGUOUS_AUTHOR: Multiple authors matched '%s'. Candidates: %s. Please refine your search.",
			author, s.eng.DescribeAuthorCandidates(res.Candidates)), false
	}
	if len(res.Items) == 0 {
		return appendExcludeWarnings(fmt.Sprintf("No results found for '%s' (total: %d).", query, res.Total), excl), false
	}
	headerTarget := query
	if strings.TrimSpace(headerTarget) == "" && strings.TrimSpace(author) != "" {
		headerTarget = author
	}
	out := []string{fmt.Sprintf("=== %s results for '%s' (Found %d, showing %d, offset %d) ===",
		label, headerTarget, res.Total, len(res.Items), offset), ""}
	if res.Degraded {
		out = append(out, "[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]")
	}
	for _, it := range res.Items {
		out = append(out, search.FormatLegacySearchItem(it), "---")
	}
	return appendExcludeWarnings(strings.Join(out, "\n"), excl), false
}

// ServeStdio runs MCP JSON-RPC 2.0 over stdin/stdout and exits promptly on
// stdin EOF, broken stdout pipe, or context cancellation (parent exit / idle timeout).
func (s *Server) ServeStdio(ctx context.Context) error {
	return s.ServeReaderWriter(ctx, os.Stdin, os.Stdout)
}

// ServeReaderWriter runs MCP JSON-RPC 2.0 over arbitrary reader/writer streams.
func (s *Server) ServeReaderWriter(ctx context.Context, r io.Reader, out io.Writer) error {
	type readMsg struct {
		line string
		err  error
		eof  bool
	}
	lines := make(chan readMsg, 1)
	go func() {
		scanner := bufio.NewScanner(r)
		scanner.Buffer(make([]byte, 64*1024), 4*1024*1024)
		for scanner.Scan() {
			select {
			case lines <- readMsg{line: scanner.Text()}:
			case <-ctx.Done():
				return
			}
		}
		select {
		case lines <- readMsg{err: scanner.Err(), eof: true}:
		case <-ctx.Done():
		}
	}()

	w := bufio.NewWriter(out)
	for {
		select {
		case <-ctx.Done():
			return nil
		case msg := <-lines:
			if msg.eof {
				return msg.err
			}
			line := strings.TrimSpace(msg.line)
			if line == "" {
				continue
			}
			resp, hasResp := s.HandleJSONRPC([]byte(line))
			if hasResp {
				if _, err := w.Write(resp); err != nil {
					return nil
				}
				if err := w.WriteByte('\n'); err != nil {
					return nil
				}
				if err := w.Flush(); err != nil {
					return nil
				}
			}
		}
	}
}

func asString(v any) string {
	if v == nil {
		return ""
	}
	s, ok := v.(string)
	if ok {
		return s
	}
	return fmt.Sprint(v)
}

func asStringSlice(v any) []string {
	if v == nil {
		return nil
	}
	switch t := v.(type) {
	case string:
		if strings.TrimSpace(t) != "" {
			return []string{t}
		}
	case []string:
		return t
	case []any:
		out := make([]string, 0, len(t))
		for _, item := range t {
			if s := strings.TrimSpace(asString(item)); s != "" {
				out = append(out, s)
			}
		}
		return out
	}
	return nil
}

func asInt(v any, def int) int {
	switch t := v.(type) {
	case float64:
		return int(t)
	case int:
		return t
	case int64:
		return int(t)
	}
	return def
}

func asBool(v any, def bool) bool {
	if b, ok := v.(bool); ok {
		return b
	}
	return def
}
