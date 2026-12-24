# ACTIVE_PLAN — v20 (Tier: M)

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **Priority Pivot & Scope Mode (Bharat Directive 2026-12-24):**
  - Full-product rough-edges polish Loop 18 is **PAUSED**. This audit loop is **strictly and exclusively scoped to ONE high-leverage engineering feature** in `BharatOk/tweet-intelligence` (`master`): **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** across the MCP discovery/search surface.
  - **NON-GTM SCOPE NOTICE (MANDATORY FOR MAIN AGENT & EXTERNAL AUDITOR):** This is a **non-GTM engineering deliverable**. Per `context/AUDIT_LOOP_PROTOCOL.md`, `TI Ledger` (`ti_reference_ledger.md`) and `24-Hr War Office` (`eric_war_office.md` / `eric_jordan_room.md`) are `[CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]` and are **intentionally skipped** for this feature loop. Do **NOT** use the Tweet Intelligence MCP layer as a GTM info/research layer here; use the live Tweet Intelligence MCP tools **strictly for empirical testing and verification of the `exclude_refs` / `exclude_ledger_path` feature itself**.
  - **Single External Auditor (Explicit Bharat Override 2026-12-24):** **`T3 Helium at High Effort`** (`antigravity` / `gemini-helium`, `thought_level: high`) ONLY. Stop condition: **`> 98.9`** (on `0.0–100.0` scale) on every locked and deliverable area.
- **3-Ring Deliverable Boundary Contract (Locked from `BHARATS_VERBATIM_PROMPTS.md` 2026-12-24 Directive + Addendum):**
  - **Ring 1 (Core Deliverable & Direct Craft — 50x Zone):**
    1. Shared Go exclusion engine (`go/internal/search/exclude.go`) supporting BOTH optional `exclude_refs: string[]` AND optional `exclude_ledger_path: string` (read-only file read with hard 5 MiB size cap, regex extraction of archive refs `(tweet|thread|article|youtube|linkedin):[A-Za-z0-9_:@.#-]+`, union merge with inline `exclude_refs`, O(1) map lookup, zero SQLite parameter-limit errors at 500+ refs).
    2. Pre-truncation filtering (STRICTLY BEFORE `limit`, `rows_per_query`, `offset`, `per_author`, `per_source`, `max_tokens`, and `rankCap`) across ALL discovery/search MCP tools: `search` (hybrid FTS+vector, browse-newest `queries=[]`/`[""]`, `bookmarked_only=true`, `kind=linkedin`, all kinds), `related_content`, `expert_dossier`, `research` (standard + bookmarked + browse), `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, and legacy `search_*` wrappers (`search_tweets`, `search_youtube_transcripts`, `search_all`, `get_tweets_by_author`).
    3. Cross-format ref normalization (X numeric ID equivalence across `tweet:`/`thread:`/`article:` and bare numeric IDs; YouTube box-level `youtube:<vid>@box:<bN>` / `youtube:<vid>:en:False@box:<bN>` vs video-level `youtube:<vid>` / `youtube:<vid>:en:False` vs chunk-level `#<idx>`; `linkedin:<id>`; whitespace/markdown punctuation/duplicates/malformed IDs) + compact zero-bloat telemetry (`excluded N known refs`) + clean 0-row exhaustion handling.
    4. Clean Windows Go build (`scripts/build-go.ps1` -> `bin/ti-core.exe`, `bin/ti-mcp.exe`, `bin/ti-bridge.exe` preserving `0 net/http`, `0 crypto/*`, PE `Subsystem == 2`, `HWND=0`) and live dual-transport parity (stdio `bin/ti-mcp.exe` AND Streamable HTTP `POST http://127.0.0.1:3011/mcp` / Tailscale Funnel).
    5. Live empirical verification suite + Go unit/integration tests proving all 6 mandatory criteria (plus the 3 `exclude_ledger_path` proofs) live against the running servers.
  - **Ring 2 (Embedded End-Goal Levers Inside Ring 1 — 50x Zone):**
    - Adaptive SQL over-fetching / loop pagination on SQL-`LIMIT`-bound paths (`emptyQueryBrowseMulti`, `bookmarkedManifestSearch`, `linkedInManifestSearch`, `ResearchBookmarkedE`, `ExpertDossier`, `WhatsNewFiltered`, `BriefBundle`, `WeeklyPulse`, `gtm_intel.go`) so large exclusion lists (200–500 refs) still backfill 100% of requested `limit` / `rows_per_query` + `offset` without loading full tables or spiking RAM/latency.
    - Security & safety hardening on `exclude_ledger_path` (regular-file check, 5 MiB cap, never leaking raw non-ref file contents in responses or errors, graceful warning on missing/invalid/empty/directory paths).
    - Zero-regression verification: existing `go vet`, `go test ./...`, and `--transport both --check-docs --bharat-proof --repeat 2` (or full live verification suite + `/health` `200`) pass 100%.
  - **Ring 3 (Adjacent Deliverables — HARD FENCE / DO NOT BUILD):**
    - Stateful server-side "session memory" or DB tables tracking seen refs (Bharat explicitly requires 100% stateless `exclude_refs` + `exclude_ledger_path` synced with Git's `ti_reference_ledger.md`).
    - UI dashboard changes, extension code, or new collector pipelines.
    - Full-product Loop 18 polish items unrelated to `exclude_refs` / `exclude_ledger_path`.
    - GTM `ti_reference_ledger.md` or `eric_war_office.md` simulation rounds (non-GTM scope).
- **End-Goals Map (Derived Verbatim from 2026-12-24 Directive + Addendum):**
  - `EG-F1` (True Net-New Pre-Truncation Backfill): Multi-round agents passing 8–500+ excluded refs receive full `limit` / `rows_per_query` genuinely net-new ranked results with **0% overlap** (never post-truncation `8 - 6 = 2` shrinkage), composing cleanly with `offset`, `kind`, `author`, `bookmarked_only`, `days`, and browse-newest (`queries=[]`).
  - `EG-F2` (Complete Multi-Tool Coverage & Backward Compatibility): Every MCP discovery/search tool (`search`, `related_content`, `expert_dossier`, `research`, `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, legacy `search_*`) advertises and executes `exclude_refs` + `exclude_ledger_path` cleanly with 100% backward compatibility when omitted or empty.
  - `EG-F3` (Cross-Format Normalization & Zero-Token-Burn Ledger Ingestion): X `tweet:`/`thread:`/`article:` normalization, YouTube `@box:bN` (box-only) vs `youtube:<vid>` (whole-video + all boxes/chunks) semantics, `linkedin:<id>` normalization, and fast, safe read-only `exclude_ledger_path` regex extraction + union merge with inline `exclude_refs`.
  - `EG-F4` (Scale, Latency & Zero-Regression Runtime Parity): 200–500+ excluded refs run fast with zero SQLite variable-limit errors, zero RAM/latency regression (`ti-mcp.exe < 24 MiB`, `ti-bridge.exe` PE `Subsystem=2` / `HWND=0`), compact manifest telemetry, clean 0-row exhaustion, and 100% parity across stdio + Streamable HTTP `:3011/mcp` + `/health = 200`.
- **Deliverable Areas Scored by `T3 Helium at High Effort` (`0.0–100.0`, stop `> 98.9`):**
  1. `Locked-1`: Intent, Scope Fence & End-Goals Fidelity (`BHARATS_VERBATIM_PROMPTS.md` 2026-12-24 Directive + Addendum).
  2. `Locked-2`: `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability.
  3. `Area F-1`: Core Exclusion Engine, Normalization & `exclude_ledger_path` Ingestion (`exclude.go`).
  4. `Area F-2`: Pre-Truncation Backfill & Multi-Tool Integration (`search`, `related_content`, `expert_dossier`, `research`, `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, legacy `search_*`).
  5. `Area F-3`: Dual-Transport Live Runtime, Scale Hardening & Zero-Regression Empirical Proof (stdio + `:3011/mcp`, 200–500 ref latency, `--bharat-proof --repeat 2` / `go test` / `/health`).
- **Delta Ledger (`v19` -> `v20` — Priority Pivot to Feature-Scoped Audit Loop 1):**
  - `DL-20.1` (`Pre-Flight`): Upgraded `context/AUDIT_LOOP_PROTOCOL.md` verbatim from `BharatOk/LATEST-AUDIT-LOOP-PROTOCOL` (`41c09274`) with `T3 Helium at High Effort`, `>98.9`, `0.0–100.0` (commit `80e22113`). Deleted stale duplicate `context/external_audit.md` (`1759e9c2`). Verified zero stale Loop 15/16/18 scheduled timers.
  - `DL-20.2` (`BHARATS_VERBATIM_PROMPTS.md`): Appended Bharat's 2026-12-24 Priority Pivot Directive + `exclude_ledger_path` Feature Addendum verbatim.
  - `DL-20.3` (`ACTIVE_PLAN.md v20`): Authored complete feature-scoped architecture, assumption register, phased build/verification plan (`P2`–`P5`), and mandatory Stage 2 Step 4 `PLAN-ONLY PRE-AUDIT` gate with `T3 Helium at High Effort`.
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE, max 5 lines):**
  1. Stateful SQLite `seen_refs` session table | None | Violates 100% stateless `exclude_refs`/`exclude_ledger_path` design | Future stateful workspace feature
  2. Dashboard UI filter toggle for `exclude_refs` | None | Bharat explicitly scoped Ring 1 to MCP server tools only | Future UI polish
  3. Resuming full-product Loop 18 rough-edges polish | None | Explicitly paused by Bharat's 2026-12-24 Priority Pivot | Resume after `exclude_refs` clears `> 98.9`

## 1. Load-Bearing Assumptions & Inversion Register
| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| Filtering in Go via O(1) `ExcludeSet` + adaptive SQL over-fetching avoids SQLite's `SQLITE_MAX_VARIABLE_NUMBER` limit while guaranteeing full top-K backfill | Using SQL `NOT IN (?,?,...)` fails or slows down at 500+ refs; post-LIMIT filtering returns `8 - 6 = 2` short pages | Live benchmark with 200–500 excluded refs on `search(limit=8)` + `offset=8` verifying 8/8 backfill, 0% overlap, and sub-500 ms latency | Load-bearing; verified in Stage 4 |
| X `tweet:<id>`, `thread:<id>`, and `article:<id>` with the same numeric ID must cross-exclude each other | `ManifestSearch` promotes a `tweet:123` to `thread:123` or `article:123`, so exact-string matching would leak duplicates across kinds | Unit + live test excluding `tweet:<article_or_thread_id>` and verifying `article:`/`thread:` is also excluded | Load-bearing; matches `xCanonicalIdentity` |
| YouTube `youtube:<vid>:en:False@box:b5` excludes ONLY box `b5` (not other boxes of `<vid>`), whereas `youtube:<vid>` (or `youtube:<vid>:en:False`) excludes the whole video and ALL its boxes/chunks | Over-excluding the whole video on `@box:b5` hides unseen topic boxes in a 2-hour video; under-excluding on `youtube:<vid>` leaks boxes of an excluded video | Unit + live test with a multi-box YouTube video testing both `@box:bN` exclusion (sibling boxes still returned) and `youtube:<vid>` exclusion (0 boxes/chunks returned) | Load-bearing; verified in Stage 4 |
| `ManifestSearch` candidate pools (IVF 200, `extra_vecs` 100, lexical 200, head-80/family-25) must widen/filter BEFORE capping when `ex.Len() > 0` | If top-80 fused items are all in a 100-ref ledger, filtering after the 80-cap returns 0 rows even though 100+ unseen matches exist | Live backfill test excluding top 50–200 refs for a high-density query (e.g. `cold email`) and verifying 8/8 net-new results returned | Load-bearing; widen IVF/lexical/fused pools proportionally to `ex.Len()` |
| `exclude_ledger_path` must be strictly read-only, capped at 5 MiB, regular-file only, and never echo raw file text in errors | Reading a huge binary/directory or echoing file snippets on parse failure could spike RAM (`< 24 MiB` cap) or leak unrelated local files | Unit + live test passing missing file, directory path, empty file, >5 MiB file, and real 300-ref markdown ledger | Load-bearing; enforces 8 GB RAM & safety invariants |
| `ti-bridge.exe` (`:3011/mcp`) proxies verbatim to `ti-core.exe` (`:3010/mcp`), so rebuilding all 3 binaries via `scripts/build-go.ps1` and restarting `ti-bridge.exe` updates BOTH stdio and Streamable HTTP | Stale running `ti-bridge.exe` or `ti-core.exe` would serve old schemas without `exclude_refs`/`exclude_ledger_path` | Live `tools/list` on BOTH `bin/ti-mcp.exe` (stdio) AND `POST :3011/mcp` (Streamable HTTP) + `/health = 200` + PE `Subsystem=2` | Load-bearing; verified in Stage 4 |

## 2. Open-Ended Phases & Sub-Phases

### Phase P2 — Blueprint & Plan-Only Pre-Audit (Stage 2 Step 4)
- **Step 2.1 (`[EG-F1..F4][Ring 1]` — Complete Pre-Flight & Push Plan Docs):**
  - Tool: GitHub MCP `push_files` (`D-133`, pure LF).
  - Pre-Check: `context/AUDIT_LOOP_PROTOCOL.md` pushed (`80e22113`), `context/external_audit.md` deleted (`1759e9c2`), `BHARATS_VERBATIM_PROMPTS.md` updated with 2026-12-24 prompts, `ACTIVE_PLAN.md` incremented to `v20`.
  - Proof: Committed SHA on `master` + Guard #9 Committed-Blob Receipt.
- **Step 2.2 (`[EG-F1..F4][Ring 2]` — Mandatory `PLAN-ONLY PRE-AUDIT` with `T3 Helium at High Effort`):**
  - Tool: Single T3 External Auditor thread (`mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`, `antigravity/gemini-helium`, `thought_level: high`).
  - Action: Send Exact External Auditor Prompt prefixed with `"PLAN-ONLY PRE-AUDIT (Stage 3 not run yet — skip deliverable scoring/auto-fail)"`. Read response in full, apply every valid Ring 1/2 assumption/architecture fix to `ACTIVE_PLAN.md` (`v21` if revised) BEFORE writing code in Stage 3.
  - Proof: Full pre-audit findings logged in `audit_log.md` and applied before Stage 3.

### Phase P3 — Implementation (Stage 3, Direct GitHub-MCP Authoring `D-133`)
- **Step 3.1 (`[EG-F1, EG-F3][Ring 1]` — Shared Exclusion Engine `go/internal/search/exclude.go` + Unit Tests `exclude_test.go`):**
  - Implement `ExcludeSet`, `NewExcludeSet(refs []string, ledgerPath string) *ExcludeSet`, `Match(ref string) bool`, `MatchXID(id string) bool`, `MatchYouTube(vid, boxID string, chunkIdx int) bool`, `MatchLinkedIn(id string) bool`, `Active() bool`, `Len() int`, `TelemetryLine(excludedHits int) string`.
  - Regex for `exclude_ledger_path`: `(?i)\b(tweet|thread|article|youtube|linkedin):[A-Za-z0-9_:@.#-]+` with trailing punctuation stripping, 5 MiB hard cap, regular-file check, graceful `ledgerWarning` on missing/invalid/oversized/directory/empty paths.
  - Proof: `go test -v ./internal/search -run TestExclude` passes 100% (normalization, X cross-kind, YT box vs whole-video vs chunk, LinkedIn, 500-ref perf, ledger file read/union/missing/dir/oversized/empty).
- **Step 3.2 (`[EG-F1, EG-F2][Ring 1]` — Core Search & Research Choke Points: `engine.go`, `research.go`, `research_bookmarked.go`):**
  - Add `Exclude *ExcludeSet` to `SearchParams`, `ManifestParams`, `ResearchParams`.
  - **`engine.go` (`SearchContent` + `emptyQueryBrowseMulti`):**
    - Non-empty query: widen IVF/keyword caps by `min(ex.Len()*2, 600)` when `ex.Active()`, filter `unionKeys` & hydrated results via `ex.Match` BEFORE scoring, dedupe, and `[Offset : Offset+Limit]` pagination; track `ExcludedHits`.
    - Empty-query browse (`emptyQueryBrowseMulti`): over-fetch / step-paginate SQL rows in bounded chunks until `Offset + Limit` non-excluded rows are collected (or exhausted), then slice `[Offset : Offset+Limit]`.
  - **`research.go` (`ManifestSearch`, `Research`, `bookmarkedManifestSearch`, `linkedInManifestSearch`, `linkedInManifestHits`, `mediaManifestHits`, `researchLinkedIn`):**
    - `ManifestSearch`: widen IVF (`200 + min(ex.Len()*2, 600)`), `extra_vecs` (`100 + min(ex.Len(), 400)`), `chunkLexicalHits` (`200 + min(ex.Len()*2, 600)`), and head/family pool caps; filter excluded refs BEFORE head-80/family-25 selection, BEFORE `linkedInManifestHits`/`mediaManifestHits` merge, and BEFORE `paginateBalanced(items, offset, rpq)`. Emit compact telemetry header (`excluded N known refs`) and clean 0-row exhaustion message.
    - `Research` (used by both `research` and `related_content`): unify `SeedSource` + `Exclude` into effective exclusion check across IVF, `extra_vecs`, `chunkLexicalHits`, `researchMediaFTSHits`, `queryYTTitleHits`, `researchLinkedIn`, and `fused` BEFORE the 400-cap, `PerAuthor`, `PerSource`, and `MaxTokens` budget.
    - `bookmarkedManifestSearch` & `linkedInManifestSearch`: widen SQL `LIMIT` by `ex.Len() + 32` (or chunk-loop), filter via `ex.Match` BEFORE applying `offset` and `rpq`.
  - **`research_bookmarked.go` (`ResearchBookmarkedWithExclude` + backward-compatible `ResearchBookmarkedE`):**
    - Widen `LIMIT 64` pools by `ex.Len()`, filter via `ex.Match("tweet:"+tid)` BEFORE scoring, per-author cap, and token budget.
  - Proof: Go unit tests proving exact pre-truncation backfill (`[R1..R8]` -> `[R9..R16]`), `offset` composition, `bookmarked_only`, `kind=linkedin/youtube/article/tweet`, and `related_content` seed+exclude union.
- **Step 3.3 (`[EG-F2][Ring 1]` — Expert Dossier & All Discovery Wrappers: `dossier.go`, `tools.go`, `gtm_intel.go`):**
  - Keep all existing Go method signatures intact for backward compatibility and add `*WithExclude(..., ex *ExcludeSet)` variants (or thread `ex` cleanly):
    - `dossier.go`: `ExpertDossierWithExclude` (pins, articles, tweets, visuals, videos, linkedin — widen SQL limits by `ex.Len()`, filter before caps, emit compact telemetry).
    - `tools.go`: `WhatsNewWithExclude` (add `ref` to `entry`, widen SQL limits, filter before reserve/budget), `DailyBriefWithExclude` / `BriefBundleWithExclude` (widen SQL limits, filter before `rankCap`), `WeeklyPulseWithExclude` (widen articles/visuals/videos limits, filter before caps).
    - `gtm_intel.go`: `CompareExpertsWithExclude`, `PlaybookSynthesisWithExclude`, `TrendingTopicsWithExclude`, `CampaignDiagnoseWithExclude`, `HookBankWithExclude` (widen SQL limits by `ex.Len()`, filter before grouping/per-author/budget/limit caps, emit compact telemetry).
  - Proof: `go test ./internal/search/...` passes 100% with new tests covering every updated discovery wrapper.
- **Step 3.4 (`[EG-F2, EG-F4][Ring 1]` — MCP Schema & Wiring: `go/internal/mcp/server.go` + `server_test.go`):**
  - Add concise, clear schema entries for BOTH `exclude_refs` (`array` of `string`) AND `exclude_ledger_path` (`string`) in `ToolDefs()` and `mcpParamDescriptions` for EVERY updated discovery tool (`search`, `research`, `related_content`, `expert_dossier`, `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, plus legacy `search_tweets`, `search_youtube_transcripts`, `search_all`, `get_tweets_by_author`).
  - Wire `parseExclude(args)` in `callTool()` -> `search.NewExcludeSet(asStringSlice(args["exclude_refs"]), asString(args["exclude_ledger_path"]))` across all updated tool cases and `browseManifest` / `legacySearch`.
  - Proof: `go test -v ./internal/mcp/...` verifies `tools/list` advertises `exclude_refs` and `exclude_ledger_path` on every discovery tool and `callTool` wires them cleanly.
- **Step 3.5 (`[EG-F4][Ring 1]` — Clean Windows Build & Live Service Restart on `TI Glm`):**
  - Pull exact pushed SHA on Windows 11 via `TI Glm` (`git pull --ff-only`, `git status -s` empty).
  - Run `powershell -File scripts\build-go.ps1` (asserting `0 net/http`, `0 crypto/*`, PE `Subsystem == 2` on `ti-bridge.exe`, `vcs.modified=false`).
  - Restart `\TweetIntelBridge` / `ti-bridge.exe` cleanly (zero visible windows, `HWND=0`) and verify `GET http://127.0.0.1:3011/health` = `200`.

### Phase P4 — Mandatory Empirical Verification & Adversarial QA (Stage 4)
- **Step 4.1 (`[EG-F1..F4][Ring 1]` — Live Dual-Transport Empirical Proof Suite on Running Servers):**
  - Execute live JSON-RPC calls against BOTH `bin/ti-mcp.exe` (stdio) AND `POST http://127.0.0.1:3011/mcp` (Streamable HTTP with Bearer token) proving all 6 + 3 mandatory criteria:
    1. **Live Schema Proof:** `tools/list` on both stdio and `:3011/mcp` advertises `exclude_refs` and `exclude_ledger_path` on every updated discovery tool.
    2. **Pre-Truncation Backfill Proof:** Live `search(query="cold email", limit=8, exclude_refs=[])` -> capture `[R1..R8]`. Re-run with `exclude_refs=[R1..R8]` -> empirically prove **8 brand-new refs `[R9..R16]`** with **0% overlap** and telemetry line.
    3. **Pagination + Filter Composition Proof:** Live tests combining `exclude_refs` with `offset=4`, `rows_per_query=6`, `kind=article/youtube/linkedin/tweet`, `author=`, `bookmarked_only=true`, and browse-newest (`queries=[]`).
    4. **Cross-Format & Edge-Case Proof:** Live tests for (a) X `tweet:`/`article:`/`thread:` normalization, (b) YouTube `@box:bN` (box-only) vs `youtube:<vid>` (whole-video) exclusion, (c) `linkedin:<id>` exclusion, (d) 200–500 ref scale latency benchmark (`p95` ms, 0 SQLite errors), (e) empty `[]`/omitted backward compatibility, (f) malformed/non-existent refs (no crash), and (g) total-exhaustion 0-row clean response.
    5. **`exclude_ledger_path` Proofs:** (a) Real markdown ledger file with 50–300+ refs proving 0% overlap + full top-K backfill + fast parse latency; (b) union merge (`exclude_ledger_path` + inline `exclude_refs`); (c) missing path, directory path, and empty file (graceful, zero crash).
    6. **Multi-Tool Proof:** Live `exclude_refs` + `exclude_ledger_path` verification on `search`, `related_content`, `expert_dossier`, `research`, `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`.
    7. **Zero-Regression Proof:** `go vet ./...`, `go test ./...`, live `/health = 200`, `HWND=0`, PE `Subsystem=2`, and `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` (or full live verification suite) exit `0`.
- **Step 4.2 (`[EG-F1..F4][Ring 2]` — Deterministic Diff + Adversarial Falsification Audit to `audit_log.md`):**
  - Run structural diff + injected-defect canary check (verify that removing exclusion fails the backfill assertion) + independent verification table (`Plan Step ID | Status | Exact file:line or live runtime proof`) logged to `audit_log.md`.

### Phase P5 — Git Push, Committed-Blob Receipt & Single External Audit (Stage 5)
- **Step 5.1 (`[Ring 1]`):** Push all verified source/test/doc changes via GitHub MCP `push_files` (pure LF), record exact `<LOCKED_SHA>`, verify Guard #9 Committed-Blob Receipt, sync Windows checkout to `<LOCKED_SHA>` (`git status -s` empty).
- **Step 5.2 (`[Ring 2]`):** Dispatch the **Exact Verbatim External Auditor Prompt** (`context/AUDIT_LOOP_PROTOCOL.md`) to our SINGLE External Auditor **`T3 Helium at High Effort`** (`mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`), read its response 100% verbatim, write to `external_audit.md`, log to `audit_log.md`, and loop autonomously until EVERY locked and deliverable area scores strictly **`> 98.9`** (`0.0–100.0`).

## 3. Pruned / Superseded Steps
- Full-product Loop 18 rough-edges polish steps (`v19` §2) — **PAUSED** per Bharat's 2026-12-24 Priority Pivot Directive.
- 3-auditor sequential `SubQ-Savant-1.4 @ max_effort` routing — **SUPERSEDED** for this feature loop by single **`T3 Helium at High Effort`** auditor per Bharat's explicit override.
- GTM `ti_reference_ledger.md` & `eric_war_office.md` rounds — **SKIPPED** (`[CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]`) per Bharat's 2026-12-24 Pre-Flight Checklist.

## 4. Deliverable Manifest & Verification Proofs
- **Primary Deliverable:** Server-side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval in `BharatOk/tweet-intelligence` (`go/internal/search/exclude.go`, `engine.go`, `research.go`, `research_bookmarked.go`, `dossier.go`, `tools.go`, `gtm_intel.go`, `go/internal/mcp/server.go`, tests, and rebuilt Windows binaries `bin/ti-{core,mcp,bridge}.exe`).
- **Pre-Flight Receipts:**
  - `context/AUDIT_LOOP_PROTOCOL.md` upgraded to `41c09274` (`T3 Helium at High Effort`, `>98.9`, `0.0–100.0`): commit `80e22113550dc71430f154bd6b1c62b767627301`.
  - Stale duplicate `context/external_audit.md` removed: commit `1759e9c2317fa50598100d9d7f382cd2e1464580`.
  - Active scheduled timers checked (`schedules:list`): 0 stale Loop 15/16/18 timers.
