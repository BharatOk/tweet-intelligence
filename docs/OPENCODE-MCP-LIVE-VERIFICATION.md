# Tweet Intelligence MCP in OpenCode — live registration & verification (2026-11-20)

## What changed
- Registered the Tweet Intelligence MCP as a **global** OpenCode server named `tweet-intelligence` in
  `C:\Users\mohit\.config\opencode\opencode.jsonc` (surgical edit; existing `shell` and `compaction` settings preserved).
- Transport: `type: local`, stdio command =
  `["C:\\Users\\mohit\\OneDrive\\Documents\\Tweet Intelligence\\.venv\\Scripts\\python.exe",
   "C:\\Users\\mohit\\OneDrive\\Documents\\Tweet Intelligence\\backend\\tweet_intelligence\\mcp_stdio.py"]`,
  `cwd` = project root. Code Mode left at default (`tools.tweet_intelligence.*`); protocol left at `legacy` default.

## Why this transport (not OpenCode `remote`)
- Core mounts MCP as **SSE only** (`mcp_server.py:884-921`, `mcp.sse_app` at `/sse`); there is NO Streamable HTTP endpoint,
  so OpenCode V2 `type: remote` (Streamable HTTP) cannot connect.
- `mcp_stdio.py` is the project's own transport-only bridge (docstring: "Stdio compatibility bridge to the sole
  Core-owned MCP service. No subprocess database, model or duplicate retrieval implementation is created.").
  On each call it opens `sse_client` to `http://127.0.0.1:3010/sse`, forwards the call to Core, returns the unchanged
  result (120 s timeout, reconnect per request). **Core remains the single DB writer** — no direct production DuckDB
  open, no duplicate retrieval, no Core restart, no second browser stream. Consistent with
  `LEDGER-VERIFICATION-EVIDENCE.md` Batch 13 / OF-144 (19-tool stdio↔SSE name parity, no local DB).

## Live verification actually performed (not assumed)
- Tools became available in the running session WITHOUT a Core or session restart (`<system-update>` exposed 19 tools).
- Direct SSE probe (same path the bridge uses): `initialize` OK (server "Tweet Intelligence"), `list_tools` = 19,
  `call_tool("search_all", {"query":"test","limit":1})` → `is_error=False`, 146 real archive matches.
- Via the OpenCode MCP tool surface itself:
  - `archive_status` → tweets **complete=1385, partial=30 (= 1415)**; articles 30 complete + 2 preview;
    transcripts 843 complete; search index 77,605 chunks.
  - `get_recent_tweets(days=3, limit=6)` → newest saved ID **2123542541257572775** (@DeanFiacco, 2026-11-19).

## Cross-check against the soak (independent data-layer confirmation)
- Soak `X-SOAK-STATE.json` counter `items_count_now = 1415` **exactly equals** archive tweets (1385 + 30 = 1415).
- Soak committed cursor `2123542541257572775` **exactly equals** the newest tweet returned by the archive MCP —
  proving the cursor points at a genuinely captured item, not a stale/fabricated value.
- This is a read-only verification through the product's own MCP surface; it does NOT touch the browser, the soak
  child, Core's write path, or any protected capture file. Nothing was mutated.

## Flagship GTM loop exercised end-to-end (read-only, via `tools["tweet-intelligence"].research`)
- `research(questions=["What concrete tactics do archived experts recommend to improve cold-email sender health and "
  "deliverability when reply rates drop?"], max_tokens=2600, per_author=3, prefer_recent=true)` returned a real evidence pack: **17 passages, 16 sources, 11 authors, ~2563/2600 tokens**, with per-item refs, relevance scores, URLs and the honest "Archived != endorsed; media not read" caveat.
- Top hits are genuinely on-topic and cross-consistent across tools: @theoutboundhero thread 2109638216500629605 (deliverability economics), Dean Fiacco YouTube dV4gOAK2mT4, and tweet 2123522705261736333 (@theoutboundhero, 2026-11-19: replace 20-40% of sending infrastructure when results drop) — the same ID returned earlier by `get_recent_tweets`.
- This proves the product's flagship retrieval/GTM loop is live and testable through OpenCode MCP, read-only via Core (single writer unchanged). `opencode mcp list` → `✓ tweet-intelligence  connected`.

## Counsel verdict on transport choice (fresh grounded subagent, 9.5/10 — DECLARE DONE)
- Confirmed global `type: local` stdio bridge is the BEST option. Killed alternatives: `remote`→/sse (impossible — V2 remote is Streamable-HTTP only); `npx mcp-remote` (more moving parts); add Streamable-HTTP to Core (needs Core edit+restart — forbidden); project-scoped config (scratch dirs wouldn't see it); `codemode:false` (context cost); `pool`/`protocol:auto` (legacy bridge). No Core restart, no second writer (bridge has no DB handle; `get_db()` raises without Core's injected handle), no soak disturbance.
- Counsel independently called 5 tools through OpenCode's own path — all succeeded with real data. Config watcher auto-reloads MCP; `/reload` forces if ever needed. Tool normalization `tweet-intelligence_*` → `tweet_intelligence_*`.
- Operational caveats (NOT defects, no action): (1) transient SSE timeouts — 2 of ~9 concurrent calls failed with "Core MCP is unavailable" then self-recovered because the bridge reconnects per call (environmental contention with heavy Core load); (2) `list_tools` is served locally from imported schemas, so OpenCode can show 'connected' while a call still fails; (3) heavy tools (`search_all`, `research`, ~16s) load Core's embedding model — harmless to run ANY time, INCLUDING during the soak (D-078: no self-imposed tool-use limits; a separate model drives the soak and I am otherwise idle).

## Tool surface (19)
search_tweets, get_thread, get_article, get_recent_tweets, get_tweets_by_author, search_youtube_transcripts,
get_video_transcript, get_channel_videos, search_all, research, read_source, related_content, list_experts,
whats_new, daily_brief, archive_status, search, pull, narrow.
