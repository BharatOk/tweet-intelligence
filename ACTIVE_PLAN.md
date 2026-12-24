# ACTIVE_PLAN — v21 (Tier: M)

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **Priority Pivot & Scope Mode (Bharat Directive 2026-12-24):**
  - Full-product rough-edges polish Loop 18 is **PAUSED**. This audit loop is **strictly and exclusively scoped to ONE high-leverage engineering feature** in `BharatOk/tweet-intelligence` (`master`): **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** across the MCP discovery/search surface.
  - **NON-GTM SCOPE NOTICE (MANDATORY FOR MAIN AGENT & EXTERNAL AUDITOR):** This is a **non-GTM engineering deliverable**. Per `context/AUDIT_LOOP_PROTOCOL.md`, `TI Ledger` (`ti_reference_ledger.md`) and `24-Hr War Office` (`eric_war_office.md` / `eric_jordan_room.md`) are `[CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]` and are **intentionally skipped** for this feature loop. Do **NOT** use the Tweet Intelligence MCP layer as a GTM info/research layer here; use the live Tweet Intelligence MCP tools **strictly for empirical testing and verification of the `exclude_refs` / `exclude_ledger_path` feature itself**.
  - **Single External Auditor (Explicit Bharat Override 2026-12-24):** **`T3 Helium at High Effort`** (`antigravity` / `gemini-helium`, `thought_level: high`) ONLY. Stop condition: **`> 98.9`** (on `0.0–100.0` scale) on every locked and deliverable area.
- **3-Ring Deliverable Boundary Contract (Locked from `BHARATS_VERBATIM_PROMPTS.md` 2026-12-24 Directive + Addendum + Pre-Audit `v21`):**
  - **Ring 1 (Core Deliverable & Direct Craft — 50x Zone):**
    1. Shared Go exclusion engine (`go/internal/search/exclude.go`) supporting BOTH optional `exclude_refs: string[]` AND optional `exclude_ledger_path: string` (read-only file read with hard 5 MiB cap, `io.LimitReader(f, 5MiB+1)`, `filepath.EvalSymlinks`, Windows reserved device-name block `CON`/`NUL`/`PRN`/`AUX`/`COM1-9`/`LPT1-9`, UNC/device-namespace block `\\`/`//`, first-512-byte NUL binary sniff, uniform non-oracle warning `"exclude_ledger_path unreadable or invalid"`, regex `(?i)\b(?:tweet|thread|article|youtube|linkedin):[A-Za-z0-9_:@.#-]+` with trailing punctuation/`--` stripping, union merge with inline `exclude_refs`, O(1) map lookup, batched `ExpandThreads(db)` in chunks of 200 so `thread:` refs exclude all 759+ non-root member `tweet_id`s with zero SQLite variable-limit errors at 500+ refs).
    2. Pre-truncation filtering (STRICTLY BEFORE `limit`, `rows_per_query`, `offset`, `per_author`, `per_source`, `max_tokens`, `rankCap`, `convergence`, and all 7 interior candidate caps) across ALL discovery/search MCP tools: `search` (hybrid FTS+vector, browse-newest `queries=[]`/`[""]`, `bookmarked_only=true`, `kind=linkedin`, all kinds), `related_content` (merging `SeedSource` into `ExcludeSet` so 50/93 colliding article/tweet IDs never self-leak), `expert_dossier`, `research` (standard + bookmarked + browse), `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, `pinned_playbooks`, AND all legacy discovery wrappers (`search_tweets`, `search_youtube_transcripts`, `search_all`, `get_tweets_by_author`, `get_recent_tweets`, `get_channel_videos`).
    3. Exact Cross-Format Normalization Matrix:
       - **X (`tweet:`/`thread:`/`article:` + bare numeric IDs):** Numeric IDs cross-exclude across all three kinds AND expand via `ExpandThreads(db)` to all member `tweet_id`s; non-numeric article IDs (e.g. `art_1789782865367_06zmx`, `art_1789782865368_8hnv1`) stored verbatim (lowercased) so never dropped; chunk anchors like `tweet:ID#2@4ab0f391` strip `#...` and exclude the whole X item.
       - **YouTube (`youtube:`):** Base64url `<video_id>` is **CASE-PRESERVED** (never `strings.ToLower(wholeRef)`), while prefix `youtube:`, `:lang:gen` (`:en:true`/`:en:false`), and `@box:bN` are case-folded. `youtube:<vid>` / `youtube:<vid>:en:False` excludes the whole video + all boxes/chunks; `youtube:<vid>@box:bN` / `youtube:<vid>:en:False@box:bN` excludes ONLY box `bN` (sibling boxes still returned); `youtube:<vid>:en:True#4@62700` strips `@62700` and excludes ONLY chunk `#4` (never nukes whole video or unrelated boxes!).
       - **LinkedIn (`linkedin:`):** Lowercased post IDs + trailing numeric activity ID from `urn:li:...` URNs.
       - **Telemetry & Exhaustion:** Compact zero-bloat telemetry header (`[exclude_refs: N unique (excluded M known hits)]`), accurate `emptyQueryBrowseMulti` exhaustion notice (`0 net-new rows — excluded M known hits`), zero overhead (`0 ns` / `0 extra SQL`) when omitted or empty.
    4. Clean Windows Go build (`scripts/build-go.ps1` -> `bin/ti-core.exe`, `bin/ti-mcp.exe`, `bin/ti-bridge.exe` preserving `0 net/http`, `0 crypto/*`, PE `Subsystem == 2`, `HWND=0`, `ti-mcp.exe < 24 MiB`, `vcs.modified=false`) and live dual-transport parity (stdio `bin/ti-mcp.exe` AND Streamable HTTP `POST http://127.0.0.1:3011/mcp`, with Bearer-authenticated `GET http://127.0.0.1:3011/health = 200`).
    5. Live empirical verification suite + Go unit/integration tests proving all 6 + 3 mandatory criteria + 5 adversarial proofs live against the running servers.
  - **Ring 2 (Embedded End-Goal Levers Inside Ring 1 — 50x Zone):**
    - In-callback filtering at the earliest source-ID site across all 7 previously-hidden interior caps (`chunkLexicalHits` `LIMIT 35`/`LIMIT 25`, `engine.go` `IVF 350`/`semList[:150]`/`kwOrder[:150]`/`scoreExtraVecs`, `research.go` `extraHits[:100]`/`merged[:260]`/`SeedSource 120,100`/`queryYTTitleHits LIMIT 12`/`researchLinkedIn LIMIT 24`/`linkedInManifestHits min(rpq,4)`/`mediaManifestHits min(rpq,8)`/`head-80`/`famCount[1]>=25`/`bookmarkedManifestSearch` SQL `LIMIT/OFFSET`+`LIKE` fallback, `gtm_intel.go` `mediaManifestHits 6/12`, `BriefBundle` 7 pools before `rankCap` & `convergence`).
    - Windows `exclude_ledger_path` security hardening (device names, UNC/SMB, `EvalSymlinks`, `io.LimitReader`, NUL-byte binary check, uniform non-oracle warning).
    - Zero-regression verification: `go vet ./...`, `go test ./...`, Bearer-auth `GET :3011/health = 200`, `HWND=0`, PE `Subsystem=2`, and `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` exit `0`.
  - **Ring 3 (Adjacent Deliverables — HARD FENCE / DO NOT BUILD):**
    - Stateful server-side "session memory" or DB tables tracking seen refs.
    - UI dashboard changes, extension code, `AGENTS.md` rewrites, or `PulseData` HTTP-only refactoring.
    - Full-product Loop 18 polish items unrelated to `exclude_refs` / `exclude_ledger_path`.
    - GTM `ti_reference_ledger.md` or `eric_war_office.md` simulation rounds (non-GTM scope).
- **Grey-Zone Decisions (Explicitly Logged):**
  1. `get_recent_tweets` (`server.go:849`), `get_channel_videos` (`server.go:870`), and `pinned_playbooks` (`server.go:234`): **INCLUDED** (all 3 are discovery/list surfaces; trivial 5-line wiring each, zero risk, complete coverage).
  2. Remote Funnel `exclude_ledger_path` handling: `exclude_ledger_path` uses strict Windows device/UNC/binary/5MiB hardening + uniform non-oracle warning (`exclude_ledger_path unreadable or invalid`) that never leaks file contents or existence across any caller; local T3 agents call `:3011/mcp` over loopback (`127.0.0.1`) so keeping loopback enabled with uniform non-oracle hardening preserves 100% local T3 utility with zero secret/path disclosure.
  3. `TI_SHOW_LEGACY_TOOLS=1`: Legacy tools are hidden from default `tools/list` by design (`server.go:508-519`); Stage 4 verifies both default `tools/list` (all 23 visible tools on stdio & `:3011/mcp`) AND `TI_SHOW_LEGACY_TOOLS=1` on stdio + direct legacy dispatch.
- **Method-Switch Log & Non-Cosmetic Rule:**
  - `MS-1 (Pre-Audit -> v21)`: Switched from naive `want`-widening (`200 + min(ex.Len()*2, 600)`) to **in-callback filtering at the earliest source-ID site + `FetchLimit(want, capMax)` + `ExpandThreads(db)`** after Pre-Audit proved `chunkLexicalHits` hardcoded `LIMIT 35`/`LIMIT 25`, `merged[:260]` sliced widened pools, and 759/3,384 tweets are non-root thread members.
  - Non-Cosmetic Rule: Every change in `v21` directly fixes a verified pre-truncation, normalization, thread-leakage, or security bug; zero cosmetic churn.
- **Guards #1–#16 Compact Status:**
  - `#1–#4` (Scope/Ring/No-Bloat/Non-GTM): Locked (`P1` skipped; zero Ring 3). `#5–#8` (Empirical Proofs/No-Skim/Falsification): 7 live proofs + 5 adversarial proofs + injected-defect canary in P4. `#9` (Committed-Blob Receipt): Verified after every push. `#10–#13` (Single-SHA/Pure-LF/`D-133`/No-Secrets): Enforced (Bearer token never printed). `#14–#16` (Single Auditor Override `T3 Helium at High Effort`, `>98.9` stop, verbatim `external_audit.md` + `audit_log.md`): Enforced.
- **End-Goals Map:**
  - `EG-F1` (True Net-New Pre-Truncation Backfill): Full `limit`/`rows_per_query` net-new ranked results with **0% overlap** across 8–500+ excluded refs, composing with `offset`, `kind`, `author`, `bookmarked_only`, `days`, and browse-newest (`queries=[]`).
  - `EG-F2` (Complete Multi-Tool Coverage & Backward Compatibility): Every MCP discovery/search tool (including `get_recent_tweets`, `get_channel_videos`, `pinned_playbooks`, and legacy `search_*`) advertises and executes `exclude_refs` + `exclude_ledger_path` with 100% backward compatibility when omitted/empty.
  - `EG-F3` (Cross-Format Normalization, Thread Expansion & Safe Ledger Ingestion): X numeric + non-numeric + `ExpandThreads(db)` member expansion; YT case-preserved `<vid>` + `@box:bN` (box-only) vs whole-video vs `#<idx>` (chunk-only); `linkedin:<id>` + URN tail; hardened read-only `exclude_ledger_path` + union merge.
  - `EG-F4` (Scale, Latency & Zero-Regression Runtime Parity): 200–500+ refs fast with zero SQLite variable-limit errors, `ti-mcp.exe < 24 MiB`, `ti-bridge.exe` PE `Subsystem=2` / `HWND=0`, Bearer-auth `/health = 200`, dual-transport parity (stdio + `:3011/mcp`), and `--bharat-proof --repeat 2` exit `0`.
- **Deliverable Areas Scored by `T3 Helium at High Effort` (`0.0–100.0`, stop `> 98.9`):**
  1. `Locked-1`: Intent, Scope Fence & End-Goals Fidelity (`BHARATS_VERBATIM_PROMPTS.md` 2026-12-24 Directive + Addendum).
  2. `Locked-2`: `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability.
  3. `Area F-1`: Core Exclusion Engine, Normalization, Thread Expansion & Hardened `exclude_ledger_path` (`exclude.go`).
  4. `Area F-2`: Pre-Truncation Backfill & Multi-Tool Integration (all discovery/search tools + 7 interior caps closed).
  5. `Area F-3`: Dual-Transport Live Runtime, Scale Hardening & Zero-Regression Empirical Proof (stdio + `:3011/mcp`, 200–500 ref latency, 5 adversarial proofs, `--bharat-proof --repeat 2`).
- **Delta Ledger (`v20` -> `v21` — Pre-Audit Findings #1–#7 Applied):**
  - `DL-21.1`: Applied all 7 empirical Pre-Audit catches (`Locked-1: 96.5`, `Locked-2: 89.0` at `739e3ebd`): `chunkLexicalHits` `LIMIT 35/25`, 7 interior caps (`engine.go`/`research.go`/`gtm_intel.go`/`BriefBundle`), `ExpandThreads(db)` (759 member tweets), non-numeric `article:` IDs (`art_...`), 50/93 `SeedSource` collision merge, case-preserved YT `<vid>` + `#chunk@ts` rule, Windows device/UNC/NUL-byte/non-oracle ledger hardening, `get_recent_tweets`/`get_channel_videos`/`pinned_playbooks`, `TI_SHOW_LEGACY_TOOLS=1`, Bearer-auth `/health = 200`, and 5 adversarial proofs.
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE):**
  1. Stateful SQLite `seen_refs` session table | Violates 100% stateless design
  2. Dashboard UI filter toggle for `exclude_refs` | Out of MCP server scope
  3. Full-product Loop 18 rough-edges polish | Explicitly paused by Bharat's 2026-12-24 Priority Pivot

## 1. Load-Bearing Assumptions & Inversion Register
| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| In-callback O(1) `ExcludeSet` filtering + `FetchLimit(want, capMax)` + batched `ExpandThreads(db)` (200/batch) avoids SQLite param limits AND closes all 7 interior caps | `LIMIT 35`, `semList[:150]`, `merged[:260]`, `min(rpq,4)` silently truncate pools; SQL `NOT IN` breaks at 500+ refs | Live 200–500 ref backfill + latency benchmark + thread-member exclusion proof (`thread:2104572840175714434` -> `tweet:2104655799230546346` absent) | Switched from naive `want`-widening (`MS-1`) |
| X normalization covers numeric cross-kind (`tweet:`/`thread:`/`article:`), non-numeric `article:` (`art_...`), and `thread:` -> member `tweet_id` expansion | 759/3,384 member tweets leak; 2 non-numeric articles drop; 50/93 `related_content` articles self-leak as `tweet:` | Unit + live proofs on `thread:2104572840175714434`, `article:art_1789782865367_06zmx`, and colliding `related_content` article | Adjusted from `v20` per Pre-Audit #3 |
| YouTube `<video_id>` is case-preserved while `:en:true`/`:en:True` and `@box:bN` are lowercased; `#4@62700` excludes chunk `#4` only (not whole video) | Lowercasing base64url `<vid>` causes collisions/misses; naive regex truncating `#4@62700` nukes whole videos | Unit + live proofs on `youtube:HW882ky-744:en:true@box:b10` (b16 kept) and `youtube:gVtnCF3mmPE:en:True#4@62700` | Adjusted from `v20` per Pre-Audit #4 |
| `exclude_ledger_path` blocks Windows device names (`CON`/`NUL`/`COM*`/`LPT*`), UNC (`\\`/`//`), symlinks to unsafe paths, binary NUL bytes, and `>5 MiB`, returning uniform non-oracle warning | Opening `CON` hangs goroutine; UNC triggers SMB hang; binary/DB spikes RAM; distinct errors leak path existence | Unit + live proofs with `NUL`, `CON.md`, `\\127.0.0.1\c$\x`, `data/ti.sqlite`, `>5 MiB`, missing, dir, empty | Hardened per Pre-Audit #7 |
| Rebuilding 3 binaries (`scripts/build-go.ps1`) + restarting `ti-bridge.exe` updates both stdio & `:3011/mcp`; `GET :3011/health` requires `Authorization: Bearer <token>` | Stale daemon serves old schemas; unauthenticated `/health` returns `401` | Live `tools/list` on stdio (default + `TI_SHOW_LEGACY_TOOLS=1`) & `:3011/mcp` + Bearer-auth `/health = 200` + PE `Subsystem=2` | Corrected auth note per Pre-Audit #6 |

## 2. Open-Ended Phases & Sub-Phases

### Phase P1 — `[SKIPPED — non-GTM]`
- Per Bharat's 2026-12-24 Pre-Flight Checklist and `context/AUDIT_LOOP_PROTOCOL.md`, GTM `ti_reference_ledger.md` and `eric_war_office.md` rounds are intentionally skipped.

### Phase P2 — Blueprint & Plan-Only Pre-Audit (`COMPLETED -> v21`)
- **Step 2.1 (`DONE`):** Upgraded `context/AUDIT_LOOP_PROTOCOL.md` (`80e22113`), deleted duplicate `context/external_audit.md` (`1759e9c2`), appended verbatim prompts (`739e3ebd`), verified 0 stale timers.
- **Step 2.2 (`DONE`):** Ran `PLAN-ONLY PRE-AUDIT` on `T3 Helium at High Effort` (`mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`, `ordinal:1`, `Locked-1: 96.5`, `Locked-2: 89.0`), logged findings to `audit_log.md`, upgraded plan to `v21`.

### Phase P3 — Implementation (Stage 3, Direct GitHub-MCP Authoring `D-133`)
- **Step 3.1 (`[EG-F1, EG-F3][Ring 1]` — `go/internal/search/exclude.go` + `exclude_test.go`):**
  - Implement hardened `ExcludeSet`, `NewExcludeSet`, `Add`, `ExpandThreads(db)`, `Match`, `MatchXID`, `MatchThread`, `MatchLinkedIn`, `MatchYouTubeVideo`, `MatchYouTubeBox`, `HasYouTubeBox`, `FetchLimit(want, capMax)`, `TelemetryLine(excludedHits)`, Windows device/UNC/NUL-byte/5MiB/non-oracle `readLedgerRefs`.
  - Proof: `go test -v ./internal/search -run TestExclude` passes 100%.
- **Step 3.2 (`[EG-F1, EG-F2][Ring 1]` — Core Search & Research: `engine.go`, `research.go`, `research_bookmarked.go`):**
  - Wire `Exclude *ExcludeSet` on `SearchParams`, `ManifestParams`, `ResearchParams`; call `p.Exclude.ExpandThreads(e.DB)` at entry.
  - Close ALL 7 interior caps via in-callback filtering + adaptive widening:
    - `engine.go`: `843` (`IVF.Search` `350 -> FetchLimit`), `863` (`scoreExtraVecs` in-callback skip), `885` (`semList[:150]` skip before append), `907/923/927` (`kwOrder` FTS `LIMIT 150` skip inside callback + widened SQL `LIMIT`), `1108` (`[Offset:Offset+Limit]`), `1364/1417` (`emptyQueryBrowseMulti` bounded chunk-loop + accurate `ExcludedHits`/exhaustion annotation).
    - `research.go`: `357/372/376/385` (`chunkLexicalHits` pass `ex`, skip inside callback BEFORE `len(srcs) >= 35` & `< 10`, widen SQL `LIMIT`), `610/622/632-652` (`Research` IVF/extraHits/merged[:260] skip before cap), `717/735` (`SeedSource` `120`/`100` widened + unified `ExcludeSet` with `SeedSource`), `1099` (`queryYTTitleHits` `LIMIT 12`), `1177` (`researchLinkedIn` `LIMIT 24`), `1618/1629/1636-1655` (`ManifestSearch` IVF/`scoreExtraVecs`/`extraHits`/`merged[:260]`), `1769/1798/1877/1929` (`head-80`/`famCount[1]>=25` pre-filter + widen when `HasYouTubeBox()`), `2036/2051` (`linkedInManifestHits`/`mediaManifestHits` pass `ex` inside), `2537/2559/2587` (`bookmarkedManifestSearch` + `linkedInManifestSearch` bounded SQL loop/widened LIMIT before offset/rpq + `LIKE` fallback).
    - `research_bookmarked.go`: `LIMIT 64` x2 widened + filtered in-callback before scoring/budget.
- **Step 3.3 (`[EG-F2][Ring 1]` — Dossier & All Discovery Tools: `dossier.go`, `tools.go`, `gtm_intel.go`):**
  - Backward-compatible `*WithExclude(..., ex *ExcludeSet)` wrappers calling `ex.ExpandThreads(e.DB)`:
    - `dossier.go` (`250/277/315/380/426/468`): pins, articles, tweets, visuals, videos, linkedin.
    - `tools.go`: `WhatsNewWithExclude` (`498/514/529/544/554/610`), `WeeklyPulseWithExclude` (`1004/1044/1052/1073/1106`), `DailyBriefWithExclude`/`BriefBundleWithExclude` (`1422/1442/1481/1516/1560/1658` — filter all 7 pools BEFORE `rankCap` AND `convergence` at `1688`), `GetRecentTweetsWithExclude`, `GetChannelVideosWithExclude`, `FormatPinnedPlaybooksWithExclude`.
    - `gtm_intel.go`: `CompareExpertsWithExclude`, `PlaybookSynthesisWithExclude` (including `mediaManifestHits` at `550`), `TrendingTopicsWithExclude`, `CampaignDiagnoseWithExclude` (including `mediaManifestHits` at `1123`), `HookBankWithExclude`.
- **Step 3.4 (`[EG-F2, EG-F4][Ring 1]` — MCP Schema & Wiring: `go/internal/mcp/server.go` + `server_test.go`):**
  - Add `exclude_refs` and `exclude_ledger_path` to `ToolDefs()` & `mcpParamDescriptions` on ALL updated discovery tools (visible + legacy + `get_recent_tweets` + `get_channel_videos` + `pinned_playbooks`), wire shared `parseExclude(args)` in `callTool()`, `browseManifest()`, `legacySearch()`, and merge `SeedSource` into `ExcludeSet` for `related_content`.
- **Step 3.5 (`[EG-F4][Ring 1]` — Clean Windows Build & Service Restart on `TI Glm`):**
  - `git pull --ff-only` (`git status -s` empty), `go vet ./...`, `go test ./...`, `powershell -File scripts\build-go.ps1` (`0 net/http`, `0 crypto/*`, PE `Subsystem == 2`, `vcs.modified=false`), restart `\TweetIntelBridge` (`HWND=0`, Bearer-auth `GET :3011/health = 200`).

### Phase P4 — Mandatory Empirical Verification & Adversarial QA (Stage 4)
- **Step 4.1 (`[EG-F1..F4][Ring 1]` — Live Dual-Transport Empirical Proof Suite + 5 Adversarial Proofs):**
  - Run live JSON-RPC proofs on BOTH `bin/ti-mcp.exe` (stdio) AND `POST http://127.0.0.1:3011/mcp` (Bearer-auth):
    1. **Live Schema Proof:** Default `tools/list` on stdio & `:3011/mcp` + `TI_SHOW_LEGACY_TOOLS=1` on stdio + direct legacy dispatch.
    2. **Pre-Truncation Backfill Proof:** `search(query="cold email", limit=8, exclude_refs=[])` -> `[R1..R8]`; re-run with `exclude_refs=[R1..R8]` -> 8 brand-new `[R9..R16]` (0% overlap + telemetry).
    3. **Pagination + Filter Composition:** `offset=4`, `rows_per_query=6`, `kind=article/youtube/linkedin/tweet`, `author=`, `bookmarked_only=true`, browse-newest (`queries=[]`).
    4. **Cross-Format, Scale & 5 Adversarial Proofs:**
       - (a) Thread-member leakage: exclude `thread:2104572840175714434` -> verify non-root member `tweet:2104655799230546346` is excluded.
       - (b) YT case-sensitivity & `@box:bN` vs `#chunk@ts`: `youtube:HW882ky-744:en:true@box:b10` excludes `b10` while keeping `b16`; `youtube:gVtnCF3mmPE:en:True#4@62700` does NOT nuke whole video; `youtube:<vid>` excludes whole video + all boxes.
       - (c) Non-numeric article: exclude `article:art_1789782865367_06zmx` -> excluded.
       - (d) 50/93 X cross-kind collision: `related_content` on colliding article -> 0 self-leak as `tweet:`.
       - (e) Security & edge cases: `NUL`, `CON.md`, `\\127.0.0.1\c$\nonexistent`, binary `data/ti.sqlite`, `>5 MiB`, missing, dir, empty -> uniform non-oracle warning, `<10 ms`, zero crash; 200–500 ref latency (`p95` ms, `ti-mcp.exe < 24 MiB`, 0 SQLite errors); clean 0-row exhaustion.
    5. **`exclude_ledger_path` Live Proofs:** 50–300+ ref markdown ledger (0% overlap + full backfill + fast parse) + union merge with inline `exclude_refs` + missing/invalid/empty graceful handling.
    6. **Multi-Tool Live Proof:** All updated discovery tools (`search`, `related_content`, `expert_dossier`, `research`, `whats_new`, `daily_brief`, `weekly_pulse`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, `pinned_playbooks`, legacy wrappers).
    7. **Zero-Regression Proof:** `go vet ./...`, `go test ./...`, Bearer-auth `GET :3011/health = 200`, `HWND=0`, PE `Subsystem=2`, and `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` exit `0`.
- **Step 4.2 (`[EG-F1..F4][Ring 2]` — Diff + Injected-Defect Canary + Verification Table in `audit_log.md`).**

### Phase P5 — Git Push, Committed-Blob Receipt & Single External Audit (Stage 5)
- **Step 5.1:** Push verified code/tests/docs via GitHub MCP `push_files` (pure LF), record `<LOCKED_SHA>`, verify Guard #9 Committed-Blob Receipt, sync Windows checkout (`git status -s` empty).
- **Step 5.2:** Send Exact Verbatim External Auditor Prompt (`context/AUDIT_LOOP_PROTOCOL.md`) to single **`T3 Helium at High Effort`** (`mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`), read 100% verbatim, write `external_audit.md` + `audit_log.md`, and loop autonomously until EVERY locked & deliverable area scores strictly **`> 98.9`**.

## 3. Pruned / Superseded Steps
- Full-product Loop 18 rough-edges polish (`v19` §2) — **PAUSED** per Bharat's 2026-12-24 Priority Pivot.
- 3-auditor sequential `SubQ-Savant-1.4` routing — **SUPERSEDED** for this feature loop by single **`T3 Helium at High Effort`**.
- GTM `ti_reference_ledger.md` & `eric_war_office.md` rounds — **SKIPPED** (non-GTM scope).
- Naive `want`-only widening without in-callback filtering (`v20` §2 Step 3.2) — **SUPERSEDED** (`MS-1`).

## 4. Deliverable Manifest & Verification Proofs
- **Primary Deliverable:** Server-side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval in `BharatOk/tweet-intelligence` (`go/internal/search/exclude.go`, `exclude_test.go`, `engine.go`, `research.go`, `research_bookmarked.go`, `dossier.go`, `tools.go`, `gtm_intel.go`, `go/internal/mcp/server.go`, `server_test.go`, and rebuilt Windows binaries `bin/ti-{core,mcp,bridge}.exe`).
- **Pre-Flight & Pre-Audit Receipts:**
  - `context/AUDIT_LOOP_PROTOCOL.md` (`41c09274`): `80e22113550dc71430f154bd6b1c62b767627301`.
  - Stale `context/external_audit.md` deleted: `1759e9c2317fa50598100d9d7f382cd2e1464580`.
  - `BHARATS_VERBATIM_PROMPTS.md` updated: `739e3ebd5a6ca6f64a22cc79c25be24781607160`.
  - `PLAN-ONLY PRE-AUDIT` (`T3 Helium at High Effort`, `ordinal:1` @ `739e3ebd`): `Locked-1 = 96.5`, `Locked-2 = 89.0`; all 7 findings integrated into `v21`.
