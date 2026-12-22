# 24-Hour GTM War-Room Office Simulation — Two-Layer Evolutionary Blueprint (Round 14 / v15)

**Project & Deliverable:** Tweet Intelligence GTM Knowledge Engine (`BharatOk/tweet-intelligence`, `# Tweet Intelligence — v15`)
**Protocol Version:** `context/AUDIT_LOOP_PROTOCOL.md` v4.0 (Two-Layer Upgrade-in-Place + 3-Ring Boundary Contract + Append-Only `ti_reference_ledger.md`)
**Timestamp:** 2026-12-22
**Reference Ledger:** Every `[TI-L{N}-{seq}]` citation below maps 1-to-1 to a verbatim `pull`/`read_source`/`read_media` extract in **`ti_reference_ledger.md`**. Zero summary-only citations, zero hallucinated quotes.

---

## Layer 1 — Living Office Blueprint (Active Decisions, Scenarios & Next Steps)

*(Immutable `WAR-ID`s. `KEEP & EXPAND` appends new round lines without rewriting or thinning prior substance. Removed items move to Layer 1B Purged Graveyard.)*

### `WAR-01` — Proprietary 4-Platform GTM Knowledge Engine & Zero-Blind-Manifest Recall (`EG-1`, `EG-2`) — `KEEP & EXPAND`
- **Deliverable Component:** Retrieval / MCP + X/Bookmarks + YouTube + LinkedIn/Vision (`go/internal/search/`, `go/internal/mcp/`).
- **Grounded Refs:** `[TI-L7-01]`, `[TI-L7-03]`, `[TI-L7-08]`, `[TI-L9-01]`, `[TI-L9-03]`, `[TI-L9-04]`, `[TI-L10-03]`, `[TI-L11-01]`.
- **Active Decision:** Maintain complete, fresh, zero-gap multi-source indexing (`3,299` complete X tweets, `34/34` watchlist handles with `watchlist_unembedded=0` on complete rows, `26/26` X Bookmarks + `17/17` Vision, `55/55` LinkedIn posts + `32/32` Vision & `linkedin_media_fts`, `923` YouTube videos / `845` complete transcripts / `344/346` canonical Topic Boxes) with deterministic ~220-rune previews + `[img:N vision]` tags so terminal agents hit 90–95% accuracy on pass 1 without wasting tokens.
- **Round 9 Expansion (`[TI-L9-03]`, `[TI-L9-04]`):** Verified live multi-modal pull across bookmarks, LinkedIn + `read_media` Vision charts (`linkedin:7538347119644954625` returning 4,690 contacts / 15 use cases / 8-vs-620 contacts per positive response chart), YouTube Topic Box (`@box:b11`), X Articles, and `related_content` hops (`15,925/24,000` tokens, `isError=false`). Aligned `wl_missing` SQL predicate (`COALESCE(content_state,'complete')='complete'`) with `backfill-vectors` so `partial` tweet `2126706557950034213` (`@cbwritescopy`) is not falsely flagged as an unembedded complete tweet.
- **Round 10 Expansion (`[TI-L10-03]`, `[TI-L10-04]`):** Reconciled exact live unembedded tweet breakdown (`58 = 57 non-watchlist + 1 partial watchlist`, `watchlist_complete=0`) and `2,765 extra_vecs` across living docs (`G-L9-3`/`P3-4`), aligning data-pipeline + warehouse + agent layer (`[TI-L10-03]`).
- **Round 11–13 Expansion (`[TI-L11-01]`, `[TI-L11-03]`, `G-L12-2`, `A2-L12-2`, `A1-L12-P3-1`):** Verified `30/30` verbatim-backed `ACTIVE` ledger rows (including exact verbatim `TI-L7-10` pull), drained live YouTube partial-span embeddings via `ti-core.exe backfill-vectors` (`44` spans / `2` videos -> `transcripts: complete=852 | without embeddings: 0`, `3,177 extra_vecs`), and locked exact SQL `RSS_SYNC_FAILED` action accounting (`12` `auto_resolved_on_http_200_recovery` + `4` `"Auto-retries on next YouTube sync; auto-resolves on HTTP 200"` + `753` `"Check logs and retry"` + `202` `<NULL>`).

### `WAR-02` — Deterministic Proof Harness Scope Discipline (`scripts/agent_loop_check.py`) (`EG-5`) — `ADJUST` *(Sacred-Cow Re-Attacked in Round 9)*
- **Deliverable Component:** Verification & Reliability (`scripts/agent_loop_check.py`, `78.8 KB / 64 gates`).
- **Grounded Refs:** `[TI-L7-06]`, `[TI-L7-09]`, `[TI-L7-11]`, `[TI-L9-02]`.
- **Active Decision (Adjusted Round 9):** Retain the existing 64-gate `--bharat-proof --check-docs --repeat 2` suite as a **FROZEN Ring-2 baseline** — hard-gate `unresolved_blocking == 0` while honestly reporting `retryable_transient_errors={N}`, and STOP adding synthetic meta-gates or doc-header regex chase loops. Any future change to `agent_loop_check.py` requires an empirically proven Ring 1 production defect.
- **Round 13–14 Expansion (`G-L12-1`, `A1-L13-P2-1`, `G-L13-1`, `A2-L13-STEP-15.4.1`):** Converted live-growing archive counters inside existing gates (0 new gates — stays 64) to label-tethered monotonic floor parity (`0 <= live - doc <= 50`, zero over-claiming, zero unlabeled regexes) while keeping exact equality for static invariants, and logged `lock_holder_pid` in `bp1_core_idle`.

### `WAR-03` — Zero-Footprint Idle Windows 11 Discipline (`EG-3`) — `ADJUST` *(Sacred-Cow Re-Attacked in Round 11)*
- **Deliverable Component:** Core/Bridge/MCP Runtime & Windows Scheduled Tasks (`go/cmd/ti-bridge/`, `go/cmd/ti-core/`, `go/cmd/ti-mcp/`, `scripts/build-go.ps1`).
- **Grounded Refs:** `[TI-L7-06]`, `[TI-L7-07]`, `[TI-L7-13]`, `[TI-L11-04]`.
- **Active Decision (Adjusted Rounds 11–12):** Enforce `ti-core.exe` `0.0 MiB` idle (`60s` auto-exit verified first before wake), `ti-bridge.exe < 10 MiB` (`D-110`) with BOTH build-time PE `Subsystem == 2` (`-H=windowsgui`, hard-asserted in `scripts/build-go.ps1`) AND runtime `MainWindowHandle=0`, `ti-mcp.exe < 24 MiB` across 36 calls (`D-125`), all 8 `\TweetIntel*` tasks hidden with state-aware `7/7` non-daemon `LastTaskResult=0` at quiescence (`0x41301` `SCHED_S_TASK_RUNNING` when actively executing; `\TweetIntelLLMDrain` & `\TweetIntelDailyBackup` hardened with `RestartCount=2 / PT5M`), and sequential Stage 5 3-auditor execution (zero shared-host contention).

### `WAR-04` — Real 4-Platform GTM Session Proof Baseline (`docs/real_gtm_session_proof.md`) (`EG-7`) — `ADJUST` *(Sacred-Cow Re-Attacked in Round 9)*
- **Deliverable Component:** Operator ROI Proof (`docs/real_gtm_session_proof.md`).
- **Grounded Refs:** `[TI-L7-04]`, `[TI-L7-05]`, `[TI-L9-03]`, `[TI-L9-05]`, `[TI-L9-07]`.
- **Active Decision (Adjusted Round 9):** The archived 4-platform session (`< 3.0s` live MCP vs `30.0 min` itemized manual baseline / `25.0 min` floor -> `250.0 min/week` saved) plus CLI verification command and 3-step live agent reasoning trace is **COMPLETE AND FROZEN** as baseline. Further decorative narrative expansions are Ring 3 and parked in `later_suggestions/README.md`.

### `WAR-05` — Dual-Window Latency & Token Telemetry (`EG-1`, `EG-3`, `EG-7`) — `KEEP`
- **Deliverable Component:** Retrieval / MCP Latency (`data/mcp_telemetry*.json`, `bp7_real_session_telemetry`).
- **Grounded Refs:** `[TI-L7-10]`, `[TI-L7-13]`, `[TI-L7-14]`.
- **Active Decision:** Keep live per-run warm p95 (`http < 1500 ms`, `stdio < 2500 ms`) gated separately from cumulative historical ring-buffer integrity (`< 8192 B`), with transparent untimed cold-wake priming (`search` + `compare_experts`) on both HTTP and stdio and fresh 5s `/v1/status` TTL priming.

### `WAR-06` — Single-Writer Direct GitHub-MCP Authoring (`D-133`) & Clean-Tree Binary Provenance (`EG-6`, `EG-8`) — `ADJUST` *(Sacred-Cow Re-Attacked in Round 10)*
- **Deliverable Component:** Repo & Build Governance (`workflows/vm_git_sync`, `D-133`, `D-138`, `bin/ti-{core,mcp,bridge}.exe`).
- **Grounded Refs:** `[TI-L7-06]`, `[TI-L7-07]`, `[TI-L10-02]`.
- **Active Decision (Adjusted Rounds 10–11):** Neon authors & pushes 100% of code and `.md` edits directly via GitHub MCP `push_files` (pure LF `\n`, dedicated calls for `> 30–35 KB` files, never parallel pushes to `master`). For Go binary rebuilds, `TI Glm` MUST run `pwsh -File scripts/build-go.ps1` (building all 3 binaries into `%TEMP%\ti-clean-bin-*\` while `git status -s` is empty, compiling `ti-bridge.exe` with `-ldflags="-s -w -H=windowsgui"`, hard-asserting PE `Subsystem == 2` + `go list -deps` `0/0` `net/http`/`crypto/*`, and committing a single final `BIN_SHA` with published §4 `sha256` triplet — immutable `BIN_SHA 0447b6f8` from `e1f5cb2c`, `vcs.modified=false` x3). Zero Helium routing across repo and live config (`D-138`).

### `WAR-07` — YouTube RSS Exponential Backoff & Fault-Isolated Error Classification (`EG-2`, `EG-4`) — `KEEP & EXPAND` *(NEW in Round 9)*
- **Deliverable Component:** YouTube Sync & Self-Healing (`go/internal/youtube/rss_retry.go`, `go/internal/youtube/sync.go`, `go/internal/youtube/rss_retry_test.go`).
- **Grounded Refs:** `[TI-L7-01]`, `[TI-L7-10]`, `[TI-L9-02]`, `[TI-L9-04]`.
- **Active Decision:** Replace fragile 1x `600ms` YouTube RSS retry with bounded exponential backoff (`800ms`, `2000ms`, `4000ms`) in `fetchRSSWithBackoff` for transient errors (`fe != nil || st == 0 || st == 429 || st >= 500`), zero retries on terminal 4xx, and classify every failure cleanly in `classifyRSSError` (zero `<nil>`, `retryable=1` + auto-retry action for transient vs `retryable=0` + operator verification action for terminal 4xx) persisted via `upsertYouTubeErrorWithMeta` on both `INSERT` and `UPDATE`.
- **Round 10 Expansion (`[TI-L10-01]`, `[TI-L10-05]`, `G-L9-2`, `G-L9-4`, `G-L9-5`):** Added deterministic `applyRSSEscalation` (`>= 5` unresolved occurrences or `> 48h` escalates `retryable` `1 -> 0` with explicit escalation `action`) + 3 stdlib unit tests (`1a73fc86`), removed dead unused `upsertYouTubeError` (`G-L9-2`), and stamped `action='auto_resolved_on_http_200_recovery'` + `last_seen_at=now` on HTTP 200 auto-resolution (`92201f77`).
- **Round 11–13 Expansion (`[TI-L11-02]`, `G-L10-3`, `A1-L12-P3-1`):** Added startup sweep `escalateStaleRSSErrors(db, now)` (`e1f5cb2c`, `TestEscalateStaleRSSErrorsStartupSweep` PASS, `go test 10/10`), drained live RSS error ledger to `0` unresolved blocking and `0` unresolved retryable (`12` `auto_resolved_on_http_200_recovery` + `4` `"Auto-retries on next YouTube sync; auto-resolves on HTTP 200"` + `753` `"Check logs and retry"` + `202` `<NULL>`).

### `WAR-08` — 3-Ring Deliverable Boundary Contract & Ring-3 Rejection Valve (`Locked-1`, `Locked-2`) — `KEEP & EXPAND` *(NEW in Round 9)*
- **Deliverable Component:** Scope Governance (`ACTIVE_PLAN.md §0`, `context/AUDIT_LOOP_PROTOCOL.md`, `later_suggestions/README.md`).
- **Grounded Refs:** `[TI-L7-04]`, `[TI-L7-09]`, `[TI-L9-07]`.
- **Active Decision:** Hard-fence Ring 3 (synthetic meta-gates, doc-header regex lint loops, decorative standalone doc expansions, unrequested adjacent apps/SaaS/LLM-as-a-judge) in `later_suggestions/README.md` and `ACTIVE_PLAN.md §0` Parking Lot so 100% of compute stays inside Ring 1 & Ring 2.

---

## Layer 1B — Purged Graveyard (Permanent — Never Resurrect)

- `PG-01` (Loop 7): **LLM-as-a-judge inside `--bharat-proof`** — Purged (`[TI-L7-04]`, `[TI-L7-09]`): non-deterministic flake, latency & token waste.
- `PG-02` (Loop 7): **Loosening `core live_p95` threshold above `1500 ms`** — Purged (`[TI-L7-10]`): never weaken steady-state gates; prime cold OS page-cache cleanly instead.
- `PG-03` (Loop 7): **Delegating code or `.md` edits to T3 workers** — Purged (`D-133`, `[TI-L7-06]`): violates single-writer direct GitHub MCP `push_files` discipline.
- `PG-04` (Round 9): **Expanding `scripts/agent_loop_check.py` with synthetic meta-gates or doc-header regex chase loops** — Purged into Ring 3 (`later_suggestions/README.md`, `[TI-L7-09]`, `[TI-L7-04]`): 3 consecutive loops (Loops 6–8) burned compute on meta-machinery (`78.8 KB / 64 gates`) instead of Ring 1 engine value.
- `PG-05` (Round 9): **Further decorative expansions of `docs/real_gtm_session_proof.md`** — Purged into Ring 3 (`later_suggestions/README.md`, `[TI-L7-05]`): baseline proof + CLI command + 3-step trace is complete and frozen.

---

## Layer 2 — Round 9: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v10` / `# Tweet Intelligence — v10`)

> **Static Conference Prompt Executed:** *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*

### Dynamic Specialist Roster (5 Rooms with Competing KPIs)

| Room | Specialist | Primary Component(s) | Competing KPI / Optimization Target |
|---|---|---|---|
| **Executive Suite** | **Jordan Crawford** (`@BlueprintGTM`) & **Eric Nowoslawski** (`@outboundphd`) | All Ring 1 & Ring 2 + `ACTIVE_PLAN.md` | Maximize economic output per token & real operator ROI (`[TI-L7-02]`, `[TI-L7-04]`, `[TI-L9-03]`) while killing Ring-3 theater |
| **Room 1** | **Mitchell Keller** (`@MitchellKeller_`) | Core/YouTube Sync State Machine & Single-Writer Sync | Maximize deterministic reliability & zero cleanup debt (`[TI-L7-06]`, `[TI-L9-04]`) |
| **Room 2** | **Christian Plascencia** (`@coldemailchris`) | Retrieval/MCP Recall & Living Context Parity | Maximize first-pass 90–95% terminal context accuracy (`[TI-L7-08]`, `[TI-L9-05]`, `[TI-L9-07]`) |
| **Room 3** | **Nick Abraham** (`@NickAbraham12`) | Fault Isolation & Anti-Theater ROI Filter | Kill every synthetic meta-gate & isolate infra vs payload cleanly (`[TI-L7-09]`, `[TI-L7-10]`) |
| **Room 4** | **Dean Fiacco** (`@DeanFiacco`) | Capture Completeness & SQLite Data Purity | Maximize 95%+ verified data purity & explicit exclusion accounting (`[TI-L7-11]`, `[TI-L9-02]`) |
| **Room 5** | **Treg** (`@treg_ai`) | Windows Footprint, Latency & Token Metering | Minimize idle RAM (`0.0 MiB`), latency (`< 1500 ms`), and unbudgeted compute (`[TI-L7-12]`, `[TI-L7-13]`) |

### Block 1 — Executive Suite 1-Hour Conference Teardown (Separate Critiques of `ACTIVE_PLAN.md` vs. Deliverable)

**Jordan Crawford (`[TI-L7-01]`, `[TI-L7-03]`):** "Hold everything. I just read `ACTIVE_PLAN.md` at `e54d7b2a` and `eric_jordan_office.md` at `1827f4b2` side by side. We have two embarrassing self-inflicted wounds right before Stage 4, AND a deeper structural disease that's been quietly burning loops."

**Eric Nowoslawski (`[TI-L7-04]`, `[TI-L9-03]`):** "Name them cleanly — plan first, deliverable second, zero hand-waving:"

#### Top Criticisms of `ACTIVE_PLAN.md` (at `e54d7b2a`)
1. **Stale Regression in Phases 1–3 & §3 (`[TI-L7-06]` — cleanup debt):** Commit `e54d7b2a` updated `§0` to Loop 9 (`DL-10.1..DL-10.4`) and `Phase 4` to `STEP-9.1..STEP-9.4`, but accidentally reverted `Sub-Phase 1.1–1.2`, `Sub-Phase 2.1`, `Sub-Phase 3.1–3.5` (back to `STEP-7.1..STEP-7.5` and `# ACTIVE_PLAN — v8`!), and `§3 Pruned` back to Loop 7 wording. Any Stage 4 verifier or External Auditor would instantly flag the internal contradiction (`Locked-2` auto-dock).
2. **Missing 3-Ring Boundary Contract (`[TI-L7-09]`, `[TI-L7-04]` — "dumb use of dead presidents and silicon"):** Without an explicit Ring 1/2/3 fence in `§0`, Loops 6, 7, and 8 spent 3 consecutive loops bloating `scripts/agent_loop_check.py` to `78.8 KB / 64 gates` (larger than every cloud collector!) and chasing doc-header regexes (`Loop [2-7]` / `v[3-8]`).
3. **Zero Net-New TI Refs in Loops 8–9 (`[TI-L7-01]`, `[TI-L9-01]`):** `eric_jordan_office.md` recycled the same 6–7 Loop 7 refs for two straight loops without sweeping bookmarks, `whats_new`, LinkedIn Vision (`read_media`), YouTube `@box:bN`, or `related_content`.

#### Top Criticisms of the Deliverable (`BharatOk/tweet-intelligence` at `5e531478`)
1. **Real Ring-1 Win Delivered (`[TI-L9-04]` — building reliable systems):** Loop 9's YouTube RSS exponential backoff (`go/internal/youtube/rss_retry.go`, `sync.go`, `rss_retry_test.go`) and clean `classifyRSSError` (`retryable=1` + `action`, zero `<nil>`) is genuine Ring 1/2 engineering that actually healed live transient `HTTP 503` failures (`ids 2755, 2757` auto-resolved via live `POST :3011/v1/youtube/sync`, `unresolved_blocking=0`).
2. **Partial-Tweet Predicate Mismatch Caught & Fixed (`[TI-L9-02]` — messy data causes costly mistakes):** Row `2126706557950034213` (`@cbwritescopy`, `content_state='partial'`) was skipped by `backfill-vectors` by design (`remaining_tweets=0`), yet `agent_loop_check.py`'s `wl_missing` query lacked `AND COALESCE(content_state,'complete')='complete'`, causing a false `61/64` failure until `5e531478`.
3. **Two Stale Work-Area Headers & `v8` Regression in `eric_jordan_office.md` (`[TI-L7-08]` — 1 source-of-truth doc):** `work areas/E - retrieval-mcp.md:3` and `work areas/J - linkedin.md:3` still carried `Loop 8 / ACTIVE_PLAN v9` (now fixed at `97b0eb4d`), and `eric_jordan_office.md:116` reverted to `# Tweet Intelligence — v8` (fixed here to `v10`).

### Block 2 — Specialist Room Execution, Tradeoff Collisions & 5-Slot Room Decision Cards

- **Room 1 — Mitchell Keller (Competing KPI: Deterministic Reliability & Zero Cleanup Debt):**
  *"Look at `youtube:zmZi70uM668:en:True@box:b11` (`[TI-L9-04]`): "...really guide you through the process of building reliable systems as well as running a reliable system." Loop 9's `fetchRSSWithBackoff` + `upsertYouTubeError` (`800ms -> 2000ms -> 4000ms`, zero retry on 4xx) is the exact right Ring 1 fix. Where we slipped was pushing `e54d7b2a` without checking that `Sub-Phase 3.1–3.5` matched `STEP-9.1..9.4`. Fix `ACTIVE_PLAN.md` completely right now before Stage 4."*
  - **Room 1 Decision Card:**
    - **Ref:** `[TI-L7-06]`, `[TI-L9-04]`
    - **Deliverable Component:** YouTube RSS Sync (`go/internal/youtube/`) & `ACTIVE_PLAN.md` Phase 3 Sync
    - **Failure Mode / Inversion:** Unbounded retries hang the sync worker (`EG-3` RAM/time breach); stale `STEP-7.*` in `ACTIVE_PLAN.md` fails Stage 4 traceability.
    - **Decision Rule / Threshold:** 3-step exponential backoff (`800ms`, `2000ms`, `4000ms`) on transient `5xx/429/net` only, `0` retries on `4xx` `[SOURCE-BACKED]`; `100%` of `Phase 3` steps match `DL-10.*` `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Verified in `edf85173` (`BIN_SHA` `87d5cf9b`); repair `ACTIVE_PLAN.md` `Sub-Phase 1.1–3.5` to `STEP-9.1..STEP-9.5`.

- **Room 2 — Christian Plascencia (Competing KPI: First-Pass 90–95% Terminal Context Accuracy):**
  *"Sean Longden's article (`[TI-L9-05]`) and related hop (`[TI-L9-07]`) nail why Bharat's archive matters: buyers buy proof, and agents produce proof only when they pull clean, multi-modal context from one source of truth (`[TI-L7-08]`). Migrating all Loops 1–7 refs + 7 net-new Loop 9 refs into `ti_reference_ledger.md` stops reference fragmentation across two files."*
  - **Room 2 Decision Card:**
    - **Ref:** `[TI-L7-08]`, `[TI-L9-05]`, `[TI-L9-07]`
    - **Deliverable Component:** Context Layer (`ti_reference_ledger.md`, `work areas/E`, `work areas/J`)
    - **Failure Mode / Inversion:** Split/stale refs and headers cause agents to cite outdated state or hallucinate summaries.
    - **Decision Rule / Threshold:** Zero summary-only `ACTIVE` ledger rows; `100%` verbatim `pull`/`read_source`/`read_media` quote receipts `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Push `ti_reference_ledger.md` + historical pointer `eric_jordan_room.md` + updated `work areas/E` & `J` (`97b0eb4d`).

- **Room 3 — Nick Abraham (Competing KPI: Brutal Operator ROI & Anti-Theater Isolation) — Collision with Room 4:**
  *"I'm calling out the elephant in the room (`[TI-L7-09]`): `scripts/agent_loop_check.py` is now `78.8 KB` and `64` gates — bigger than EVERY SINGLE COLLECTOR IN THIS REPO! Three loops of polishing synthetic lock-contention and doc-header regexes is pure vanity theater. Freeze `agent_loop_check.py` right now and put a hard Ring-3 fence in `ACTIVE_PLAN.md §0` and `context/AUDIT_LOOP_PROTOCOL.md`."*
  - *Dean Fiacco (Room 4 pushback):* "Wait — we still need `unresolved_blocking == 0` and `watchlist_unembedded == 0` on complete rows (`[TI-L7-11]`, `[TI-L9-02]`), or messy partial rows like `@cbwritescopy` will silently corrupt our accuracy count."
  - *Eric Nowoslawski (arbitrating):* "Both are right. Keep the 64-gate suite as-is after `5e531478`'s `COALESCE(content_state,'complete')='complete'` fix — that fixes a real SQLite parity bug (`WAR-01`/`WAR-02`). Freeze ALL new synthetic meta-gates from this point forward (`PG-04`)."
  - **Room 3 Decision Card:**
    - **Ref:** `[TI-L7-09]`, `[TI-L7-10]`
    - **Deliverable Component:** 3-Ring Scope Fence & Fault Isolation (`ACTIVE_PLAN.md §0`, `later_suggestions/README.md`)
    - **Failure Mode / Inversion:** Auditors or main agent spiral into endless Ring-3 meta-machinery instead of closing real Ring 1/2 defects.
    - **Decision Rule / Threshold:** Zero new `agent_loop_check.py` meta-gates unless a live Ring 1 failure is reproduced `[SOURCE-BACKED]`; `later_suggestions/` captures all Ring-3 ideas `[HEURISTIC — NEEDS EMPIRICAL TEST]`.
    - **Exact Plan / Artifact Spec:** Lock 3-Ring Boundary Contract in `ACTIVE_PLAN.md §0` & `context/AUDIT_LOOP_PROTOCOL.md` v4.0 + create `later_suggestions/README.md`.

- **Room 4 — Dean Fiacco (Competing KPI: 95%+ Verified Data Purity & Explicit Exclusion Accounting):**
  *"Alex Jones's bookmark (`[TI-L9-02]`) proves how messy account data causes costly mistakes. In SQLite, `2126706557950034213` (`@cbwritescopy`) is `content_state='partial'` with `usable=0`, so `backfill-vectors` intentionally skips it. Aligning `wl_missing` in `5e531478` makes our exclusion accounting 100% truthful (`watchlist_unembedded=0` on complete rows, `1` partial tracked honestly)."*
  - **Room 4 Decision Card:**
    - **Ref:** `[TI-L7-11]`, `[TI-L9-02]`
    - **Deliverable Component:** SQLite Vector/Watchlist Purity (`bp5_archive_scope`, `parity_E`)
    - **Failure Mode / Inversion:** Counting `partial` rows as missing vectors creates false-positive failures against `backfill-vectors` (`remaining_tweets=0`).
    - **Decision Rule / Threshold:** `wl_missing` filters `COALESCE(content_state,'complete')='complete'` matching `backfill-vectors` `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Pushed at `5e531478`; verify `64/64` x2 PASS on `TI Glm`.

- **Room 5 — Treg (Competing KPI: Zero-Footprint Idle RAM & Sub-Second Latency/Token Budget):**
  *"Eric's live LinkedIn chart (`[TI-L9-03]`, pulled via `read_media`) shows autonomous agents only scale when every run is metered against real output (`8` vs `620` contacts per positive response). On Windows 11, our rebuilt `BIN_SHA` `87d5cf9b` kept `0 net/http`, `0 crypto/*`, `vcs.modified=false`, and `61.5s` live YouTube sync — now verify `64/64` x2 on `TI Glm` so `ti-core.exe` returns to `0.0 MiB` idle, `ti-bridge.exe < 10 MiB`, and `ti-mcp.exe < 24 MiB`."*
  - **Room 5 Decision Card:**
    - **Ref:** `[TI-L7-13]`, `[TI-L9-03]`
    - **Deliverable Component:** Windows 11 Runtime Footprint & Dual-Transport Telemetry
    - **Failure Mode / Inversion:** Rebuilt binaries or live sync leave background memory/handle leaks or regress warm p95.
    - **Decision Rule / Threshold:** `ti-core` `0.0 MiB` idle, `ti-bridge < 10 MiB` (`HWND=0`), `ti-mcp < 24 MiB`, `http_live_p95 < 1500 ms`, `stdio_live_p95 < 2500 ms` `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Run `--transport both --check-docs --bharat-proof --repeat 2` on `TI Glm` after pushing Loop 9 doc upgrades -> `64/64` x2 PASS (`exit 0`).

### Mandatory Sacred-Cow Re-Attack (Round 9 — 2 Previously `KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-02` (`scripts/agent_loop_check.py` 64-gate proof harness):** Previously `KEEP & EXPAND` across Loops 6–8. **Re-Attack Verdict (`ADJUST`):** At `78.8 KB`, it outgrew every collector (`x_bookmarks_collector.py` `52.7 KB`, `x_cloud_collector.py` `51.7 KB`, `linkedin_cloud_collector.py` `25.5 KB`). Freeze as Ring-2 baseline; zero new synthetic meta-gates (`PG-04`).
2. **Sacred Cow 2 — `WAR-04` (`docs/real_gtm_session_proof.md`):** Previously `KEEP & EXPAND` in Loops 7–8. **Re-Attack Verdict (`ADJUST`):** Already proves `< 3.0s` 4-platform synthesis vs `30.0 min` manual baseline + CLI command + 3-step reasoning trace. Freeze baseline; any further narrative expansion is Ring 3 (`PG-05`).

### Round 9 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-01` (4-platform multi-modal recall + partial-tweet alignment), `WAR-07` (YouTube RSS exponential backoff & clean `classifyRSSError` persistence), `WAR-08` (3-Ring Boundary Contract + Ring-3 Rejection Valve + Two-Step Auditor TI Audit).
2. **`ADJUST`:** `WAR-02` (freeze `agent_loop_check.py` at 64-gate baseline after `5e531478`), `WAR-04` (freeze `docs/real_gtm_session_proof.md` at working baseline).
3. **`CHANGE` (and why):** Upgrade `context/AUDIT_LOOP_PROTOCOL.md` from v3.1 to v4.0, migrate all refs into append-only `ti_reference_ledger.md`, and repair `ACTIVE_PLAN.md` (`STEP-7.*` -> `STEP-9.*`) & `eric_jordan_office.md` (`v8` -> `v10`) — because Loops 8–9 drifted into stale headers, recycled refs, and Ring-3 meta-bloat.
4. **`REMOVE / PURGE`:** `PG-04` (synthetic meta-gates & doc-header regex chases in `agent_loop_check.py`) and `PG-05` (decorative expansions of `docs/real_gtm_session_proof.md`) -> permanently parked in `later_suggestions/README.md`.

---

## Layer 2 — Round 10: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v11` / `# Tweet Intelligence — v11`)

> **Static Conference Prompt Executed:** *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*

### Block 1 — Executive Suite 1-Hour Conference Teardown (Separate Critiques of `ACTIVE_PLAN.md` vs. Deliverable)

**Jordan Crawford (`[TI-L10-03]`, `[TI-L10-04]`):** "Loop 9 was a massive breakthrough: **all 3 External Auditors independently passed `--bharat-proof --repeat 2` (`64/64` x2, `exit 0`) with `0 P0`, `0 P1`, and zero Ring-3 deductions**! We are literally 1–2 points away from `> 96` on every single area (`EG-2:95`, `EG-5:94/95`, `EG-8:95`, `Locked-2:96`). Let's dissect the exact 5 surgical Ring 1/2 gaps and finish this cleanly."

**Eric Nowoslawski (`[TI-L10-01]`, `[TI-L10-02]`):** "Cody Schneider (`[TI-L10-03]`) nails it: you need the data pipeline, warehouse, and agent working in lockstep or the agent makes terrible decisions. And Chris (`[TI-L10-01]`) + Dean (`[TI-L10-02]`) remind us that infrastructure hygiene before you send is what separates permanent 5xx blacklisting from compounding reliability. Here is our exact teardown:"

#### Top Criticisms of `ACTIVE_PLAN.md` (at `v10` / `c07998b6`)
1. **Stale `57` / `2,766` Count Drift in `§0` & `project&session notes.md` (`[TI-L10-03]` — pipeline/warehouse/agent parity):** Live SQLite holds `58` tweets without embeddings (`57` non-watchlist + `1` partial watchlist `2126706557950034213`) and `2,765` `extra_vecs`, while `v10` `§0` and `project&session notes.md` still wrote `57` and `2,766` (`G-L9-3` / `P3-4`).
2. **Incomplete Build-Order Proof Spec (`[TI-L10-02]` — pre-send infra setup):** `v10` required `vcs.modified=false` and `0 net/http`/`crypto/*`, but didn't mandate the `%TEMP%\ti-clean-bin-*\` build-order rule (so sequential `go build -o bin\...` dirtied `ti-mcp.exe` and `ti-bridge.exe` with `vcs.modified=true`) or `go list -deps` instead of vacuous `go tool nm` on stripped binaries (`G-L9-1` / `P3-3`).

#### Top Criticisms of the Deliverable (`BharatOk/tweet-intelligence` at `c07998b6`)
1. **Dirty `vcs.modified=true` on `ti-mcp.exe` & `ti-bridge.exe` (`G-L9-1` P2, `[TI-L10-02]`):** Building sequentially into tracked `bin/` dirtied the git worktree after `ti-core.exe` finished. Fixed in `BIN_SHA ffd4262a` by building all 3 binaries into `%TEMP%\ti-clean-bin-l10\` while `git status -s` is empty -> `vcs.modified=false` verified via `go version -m` on ALL THREE binaries!
2. **Unbounded Transient RSS Retries + Dead `upsertYouTubeError` + `action=NULL` on Auto-Resolve (`G-L9-2/4/5` P3, `[TI-L10-01]`, `[TI-L10-05]`):** Permanent 5xx rejections need an explicit escalation bound instead of retrying forever. Fixed in `1a73fc86` + `92201f77`: `applyRSSEscalation` (`>= 5` occurrences or `> 48h` flips `retryable` `1 -> 0` with escalation `action`, 3 new stdlib unit tests), removed dead `upsertYouTubeError`, and stamped `action='auto_resolved_on_http_200_recovery'` + `last_seen_at=now` on HTTP 200 recovery.
3. **Two Minor Verbatim Quote Imprecisions in `eric_jordan_office.md` (`P3-1`, `P3-2`):** Auditor 1 caught `"contacts/reply"` vs `"contacts per positive response"` (`TI-L9-03`) and Room 1's paraphrase of `TI-L9-04`. Both corrected verbatim above.

### Block 2 — Specialist Room Execution & Round 10 Decision Cards

- **Room 1 — Mitchell Keller (`[TI-L10-01]`, `[TI-L10-02]`):** *"Building into `%TEMP%\ti-clean-bin-l10\` before copying into `bin/` eliminated `vcs.modified=true` permanently (`ffd4262a` from `92201f77`), and `applyRSSEscalation` (`>= 5` occurrences or `> 48h`) turns endless 503 retries into deterministic operator escalation (`1a73fc86`)."*
  - **Decision Card:** Ref `[TI-L10-01]`, `[TI-L10-02]` | Component: `go/internal/youtube/` & `bin/` build order | Threshold: `>= 5` occurrences or `> 48h` -> `retryable=0`, `vcs.modified=false` x3 `[SOURCE-BACKED]` | Spec: Pushed `1a73fc86`, `92201f77`, `BIN_SHA ffd4262a`.
- **Room 2 — Christian Plascencia (`[TI-L10-03]`):** *"Zero quote drift and exact `58 = 57 non-watchlist + 1 partial watchlist` / `2,765 extra_vecs` parity across `ACTIVE_PLAN.md`, `eric_jordan_office.md`, and `project&session notes.md` closes `P3-1`, `P3-2`, and `G-L9-3`."*
  - **Decision Card:** Ref `[TI-L10-03]` | Component: Living Docs Parity | Threshold: `0` verbatim quote mismatches, `0` SQLite count mismatches `[SOURCE-BACKED]` | Spec: Push Loop 10 docs via GitHub MCP `push_files`.
- **Room 3 — Nick Abraham (`[TI-L10-05]`):** *"Zero Ring-3 churn! Notice all 3 Loop 9 auditors respected the Anti-Scope-Creep Lock and gave zero Ring-3 deductions. Keep `scripts/agent_loop_check.py` (`PG-04`) and `docs/real_gtm_session_proof.md` (`PG-05`) 100% frozen."*
  - **Decision Card:** Ref `[TI-L10-05]` | Component: 3-Ring Fence | Threshold: `0` lines added to frozen Ring-3 targets `[SOURCE-BACKED]` | Spec: Zero edits to `agent_loop_check.py` or `real_gtm_session_proof.md`.
- **Room 4 — Dean Fiacco (`[TI-L10-04]`):** *"Removing dead `upsertYouTubeError` (`G-L9-2`) and stamping `action='auto_resolved_on_http_200_recovery'` (`G-L9-5`) keeps SQLite error history 100% auditable without orphan rows or dead code."*
  - **Decision Card:** Ref `[TI-L10-04]` | Component: `go/internal/youtube/sync.go` | Threshold: `0` dead functions, `0` NULL actions on new auto-resolutions `[SOURCE-BACKED]` | Spec: Pushed at `92201f77`.
- **Room 5 — Treg (`[TI-L10-02]`):** *"Using `go list -deps ./cmd/ti-core ./cmd/ti-mcp ./cmd/ti-bridge` (`deps_net_http=0`, `deps_crypto=0`) replaces vacuous `go tool nm` on stripped binaries (`P3-3`). Now run `--repeat 2` on `TI Glm` at `BIN_SHA ffd4262a`."*
  - **Decision Card:** Ref `[TI-L10-02]` | Component: Binary Dependency Proof & `--repeat 2` | Threshold: `deps_net_http=0`, `deps_crypto=0`, `64/64` x2 PASS `[SOURCE-BACKED]` | Spec: Verified on `TI Glm` `ordinal:581`; run `--repeat 2` next.

### Mandatory Sacred-Cow Re-Attack (Round 10 — 2 Previously `KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-06` (Single-Writer & Windows Binary Build Discipline):** Previously `KEEP` in Round 9. **Re-Attack Verdict (`ADJUST`):** Sequential `go build -o bin\*.exe` inside the tracked repo dirtied `git status` mid-build, stamping `vcs.modified=true` onto `ti-mcp.exe` and `ti-bridge.exe` (`G-L9-1`). Adjusted permanently: build ALL 3 binaries into `%TEMP%\ti-clean-bin-*\` while `git status -s` is empty, then copy & commit, and verify `net/http`/`crypto/*` via `go list -deps` (`P3-3`).
2. **Sacred Cow 2 — `WAR-03` (Zero-Footprint Idle Windows 11 Discipline):** Previously `KEEP` in Round 9. **Re-Attack Verdict (`KEEP` — Defended):** All 3 Loop 9 auditors passed `bp1_core_idle` (`0.0 MiB`), `ti-bridge.exe < 10 MiB` (`HWND=0`), and `ti-mcp.exe < 24 MiB` across `6/6` runs with sequential dispatch. No adjustment needed; keep exact thresholds locked.

### Round 10 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-01` (exact `58 = 57 + 1` & `2,765 extra_vecs` parity), `WAR-07` (`applyRSSEscalation` `>= 5` / `> 48h`, dead code removed, HTTP 200 auto-resolve `action` stamped), `WAR-08` (3-Ring Boundary Lock proven zero Ring-3 deductions).
2. **`ADJUST`:** `WAR-06` (mandatory clean-tree `%TEMP%\ti-clean-bin-*\` build order for `vcs.modified=false` x3 + `go list -deps` dependency proof).
3. **`CHANGE` (and why):** Replace vacuous `go tool nm` proof claim with `go list -deps` (`P3-3`), and correct verbatim quote precision on `TI-L9-03` & `TI-L9-04` (`P3-1`/`P3-2`) so every single audit check is non-vacuous and 100% verbatim.
4. **`REMOVE / PURGE`:** Dead unused `upsertYouTubeError` in `go/internal/youtube/sync.go` (`G-L9-2`) — permanently deleted in `92201f77`.

---

## Layer 2 — Round 11: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v12` / `# Tweet Intelligence — v12`)

> **Static Conference Prompt Executed:** *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*

### Block 1 — Executive Suite 1-Hour Conference Teardown (Separate Critiques of `ACTIVE_PLAN.md` vs. Deliverable)

**Jordan Crawford (`[TI-L11-01]`, `[TI-L11-03]`):** "Loop 10 put Auditor 1 at **`99 / 98 / Area E 99·98` (`0 P0–P3`)** and Auditor 3 at **`98 / 98` (`0 P0–P2`, Mandatory 50x Test = YES on Ring 1/2)**. Only ONE real operational defect kept Auditor 2 at `Locked-2: 96`: `\TweetIntelLLMDrain` returning `0xC000013A` — and Bharat's live screen recording just proved the exact root cause: our manual `go build` in Loop 10 omitted `-H=windowsgui` on `ti-bridge.exe`! Reply's 4-part pre-send checklist (`[TI-L11-03]`) and GlockApps/Mailreach placement checks (`[TI-L11-01]`) teach the exact same lesson: never ship an infrastructure binary without an automated subsystem check."

**Eric Nowoslawski (`[TI-L11-02]`, `[TI-L11-04]`):** "`@Shaursbtw` (`[TI-L11-04]`) says sending isn't the hard part — it's everything that comes with operating the system silently without touching every single inbox. A visible terminal window popping up over Bharat's desktop breaks that promise instantly. Rebuilding `ti-bridge.exe` with `-H=windowsgui` (PE `Subsystem == 2`), locking a permanent PE subsystem assertion into `scripts/build-go.ps1`, and adding startup `escalateStaleRSSErrors` closes every remaining gap cleanly."

#### Top Criticisms of `ACTIVE_PLAN.md` (at `v11` / `bc740893`)
1. **Missing `-H=windowsgui` PE Subsystem Guard & Release Attestation (`[TI-L11-01]`, `[TI-L11-03]`):** `v11` mandated `vcs.modified=false` and `go list -deps` `0/0`, but did not require PE `Subsystem == 2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) on `bin/ti-bridge.exe` or publish the verbatim `sha256` triplet + reproducible rebuild command in §4 (Auditor 1's 50x suggestion & `G-L10-1`).
2. **Pre-v4 Summary-Only Ledger Rows Still Tagged `ACTIVE` & Unstated `bp6` Host Scope (`G-L10-2`, `G-L10-4`):** `TI-L1-01..04`, `TI-L3-01..04`, and `TI-L7-15` lacked verbatim quotes in Part B yet stayed `ACTIVE`, and Closed Truth Ledger omitted that `config.json`/`.env` are absent on host (`live_scanned=['AGENTS.md']`).

#### Top Criticisms of the Deliverable (`BharatOk/tweet-intelligence` at `bc740893`)
1. **`bin/ti-bridge.exe` Built as CUI (`Subsystem=3`) Instead of GUI (`Subsystem=2`) (`[TI-L11-04]`):** Manual `go build -ldflags="-s -w"` dropped `-H=windowsgui`, causing visible Windows Terminal popups and `0xC000013A` (`3221225786`) on `\TweetIntelBridge` and `\TweetIntelLLMDrain`. Fixed immediately at `BIN_SHA 0447b6f8` (`Subsystem=2`, `MainWindowHandle=0`, `ws_mib=7.52 MiB`, `\TweetIntelLLMDrain LastTaskResult=0`) + permanent PE `Subsystem == 2` assertion in `scripts/build-go.ps1`.
2. **Per-Channel-Only RSS Escalation Missed Disabled/Untouched Channels (`G-L10-3`, `[TI-L11-02]`):** Added `escalateStaleRSSErrors(db, now)` startup sweep in `go/internal/youtube/rss_retry.go`, wired into `sync.go`, and verified with SQLite-backed `TestEscalateStaleRSSErrorsStartupSweep` (`go test 10/10` PASS; live sync also auto-resolved all 16 prior transient HTTP 503 rows -> `0` unresolved RSS errors).

### Block 2 — Specialist Room Execution & Round 11 Decision Cards

- **Room 1 — Mitchell Keller (`[TI-L11-04]`):** *"Rebuilt `bin/ti-bridge.exe` with `-ldflags="-s -w -H=windowsgui"` in `%TEMP%\ti-clean-bin-l11-gui\` (`BIN_SHA 0447b6f8` from `e1f5cb2c`), verified `Subsystem=2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) + `vcs.modified=false` x3 + `go list -deps` `0/0`, and wired `escalateStaleRSSErrors` at sync startup (`G-L10-3`)."*
  - **Decision Card:** Ref `[TI-L11-04]` | Component: `bin/ti-bridge.exe`, `scripts/build-go.ps1`, `go/internal/youtube/` | Threshold: PE `Subsystem == 2`, `MainWindowHandle=0`, `vcs.modified=false` x3, `go test 10/10` `[SOURCE-BACKED]` | Spec: `e1f5cb2c` + `BIN_SHA 0447b6f8`.
- **Room 2 — Christian Plascencia (`[TI-L11-03]`):** *"Re-tagging `TI-L1-01..04`, `TI-L3-01..04`, and `TI-L7-15` as `SUPERSEDED (summary-only pre-v4)` guarantees `30/30` `ACTIVE` rows in `ti_reference_ledger.md` have verbatim quotes (`G-L10-2`), and §4 now publishes the exact `sha256` triplet + rebuild command (`G-L10-1`)."*
  - **Decision Card:** Ref `[TI-L11-03]` | Component: `ti_reference_ledger.md`, `ACTIVE_PLAN.md §4` | Threshold: `100%` (`30/30`) `ACTIVE` rows verbatim-backed `[SOURCE-BACKED]` | Spec: Pushed in Loop 11 docs.
- **Room 3 — Nick Abraham (`[TI-L11-01]`):** *"Zero Ring-3 churn across Loops 10 and 11. Both `scripts/agent_loop_check.py` (`PG-04`) and `docs/real_gtm_session_proof.md` (`PG-05`) remain 100% frozen."*
  - **Decision Card:** Ref `[TI-L11-01]` | Component: 3-Ring Fence | Threshold: `0` lines added to frozen Ring-3 targets `[SOURCE-BACKED]` | Spec: Zero edits.
- **Room 4 — Dean Fiacco (`[TI-L11-02]`):** *"Hardened `\TweetIntelLLMDrain` with `RestartCount=2 / PT5M` and verified live `LastTaskResult=0` alongside all 7/7 non-daemon tasks green and `0` unresolved YouTube RSS errors."*
  - **Decision Card:** Ref `[TI-L11-02]` | Component: Windows 11 Scheduled Tasks & YouTube Sync | Threshold: `7/7` non-daemon tasks `LastTaskResult=0`, `0` unresolved RSS errors `[SOURCE-BACKED]` | Spec: Verified live on `TI Glm`.
- **Room 5 — Treg (`[TI-L11-01]`):** *"Run `--transport both --check-docs --bharat-proof --repeat 2` on an idle host after pushing `v12` docs so HTTP p95 stays comfortably `< 500 ms` with zero host contention."*
  - **Decision Card:** Ref `[TI-L11-01]` | Component: Idle-Host `--repeat 2` Proof | Threshold: `64/64` x2 PASS, `http_live_p95 < 1500 ms`, `stdio_live_p95 < 2500 ms` `[SOURCE-BACKED]` | Spec: Execute on `TI Glm` before Stage 4/5.

### Mandatory Sacred-Cow Re-Attack (Round 11 — 2 Previously `KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-06` (Clean-Tree Binary Build Discipline):** Previously `ADJUST` in Round 10 for `%TEMP%\ti-clean-bin-*\`. **Re-Attack Verdict (`ADJUST`):** Even a clean-tree build silently breaks `EG-3` if manual `go build` omits `-H=windowsgui` on `ti-bridge.exe` (producing CUI `Subsystem=3` popups). Adjusted permanently: require `-H=windowsgui` + automated PE `Subsystem == 2` post-build assertion inside `scripts/build-go.ps1` + verbatim `sha256` attestation in `ACTIVE_PLAN.md §4`.
2. **Sacred Cow 2 — `WAR-03` (Zero-Footprint Idle Windows 11 Discipline):** Previously `KEEP` in Round 10. **Re-Attack Verdict (`ADJUST`):** Checking `MainWindowHandle=0` only at runtime wasn't enough to prevent a CUI build from slipping into `bin/` between loops. Tightened `WAR-03` to enforce BOTH build-time PE `Subsystem == 2` AND runtime `MainWindowHandle=0` + `7/7` tasks `LastTaskResult=0`.

### Round 11 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-01` (`30/30` verbatim `ACTIVE` ledger rows + `TI-L11-01..04`), `WAR-07` (`escalateStaleRSSErrors` startup sweep + `0` unresolved RSS errors), `WAR-08` (3-Ring Boundary Lock).
2. **`ADJUST`:** `WAR-03` & `WAR-06` (mandatory `-H=windowsgui` + automated PE `Subsystem == 2` assertion in `scripts/build-go.ps1` + §4 `sha256` attestation + `RestartOnFailure` on `\TweetIntelLLMDrain`).
3. **`CHANGE` (and why):** Re-tag pre-v4 summary-only rows (`TI-L1-01..04`, `TI-L3-01..04`, `TI-L7-15`) to `SUPERSEDED (summary-only pre-v4)` (`G-L10-2`) and state `live_scanned=['AGENTS.md']` host absence explicitly (`G-L10-4`).
4. **`REMOVE / PURGE`:** Ad-hoc manual `go build -ldflags="-s -w"` for `ti-bridge.exe` without `-H=windowsgui` — permanently forbidden and mechanically blocked by `scripts/build-go.ps1`.

---

### Round 12 — 1-Hour Whole-Office Conference Critique (`ACTIVE_PLAN — v13` / `# Tweet Intelligence — v13`)
- **Context Ingested:** Loop 11 3-Auditor Verbatim Scorecard at `83b9356ce0071fa12e30698a0ac62449682be869` (`0 P0`, `0 P1`, `0 AUD-L11-*`, ALL 3 passed `64/64` x2 `exit 0`; A1 `99/98/Area E 99·98`, A2 `98/97/Mean 97.4` with `EG-4: 97` & `EG-5: 96`, A3 `98/99` + **Mandatory 50x Test: YES on Ring 1/2** with `EG-9: 96` & `D: 9.6`). Zero Ring 1/2 code defects remain; `BIN_SHA 0447b6f8` is final and untouched (`vcs.modified=false` x3, PE `Subsystem=2`).
- **Room 1 — Executive Suite (Jordan & Eric, `[TI-L11-01]`, `[TI-L11-04]`):** *"Zero Ring-1 code regressions remain. Do NOT touch `go/` or `bin/` (`BIN_SHA 0447b6f8` stays immutable). Fix the exact two P3 wording inaccuracies (`G-L11-1`: 16 resolved = 12 stamped + 4 legacy `action=NULL`; `A1-L11-P3`: state-aware `LastTaskResult=0` at quiescence or `0x41301` when active), archive Loop 11's `97.4` A2 scoreboard so `EG-5` isn't anchored to Loop 10's stale `94/95`, and verify deterministic idle-host `npx vitest run` (`326/326`) + `--repeat 2` (`64/64` x2)."*
  - **Decision Card:** Ref `[TI-L11-01]` | Component: Living Docs & Release Attestation | Threshold: `0` Go/bin edits, `16 = 12 + 4` exact split, state-aware `(0, 0x41301)` wording `[SOURCE-BACKED]` | Spec: Push `v13` docs via GitHub MCP `push_files`.
- **Room 2 — Outbound Ops & Reliability (`[TI-L11-02]`):** *"Keep `scripts/agent_loop_check.py` (`PG-04`) and `docs/real_gtm_session_proof.md` (`PG-05`) 100% frozen. Capture exact Vitest output on idle host so any flake is impossible to hide."*
  - **Decision Card:** Ref `[TI-L11-02]` | Component: Idle-Host Suite Verification | Threshold: `41/41 (326/326) exit 0` + `64/64` x2 `exit 0` `[SOURCE-BACKED]` | Spec: Execute sequentially on `TI Glm`.
- **Room 3 — Architecture & Boundary Control (`[TI-L11-03]`):** *"Confirm `bp3_lock_contention_test blocked_with_pid=True` and zero concurrent proof overlap during Stage 5 sequential dispatch (`EG-9`)."*
  - **Decision Card:** Ref `[TI-L11-03]` | Component: Sequential Serialization (`EG-9`) | Threshold: `blocked_with_pid=True`, `0` parallel auditor overlap `[SOURCE-BACKED]` | Spec: Enforce strictly sequential Auditor 1 -> 2 -> 3 dispatch.

### Mandatory Sacred-Cow Re-Attack (Round 12 — 2 Previously `KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-01` (Verbatim Grounding & Exact Count Discipline):** Previously `KEEP & EXPAND` in Round 11. **Re-Attack Verdict (`ADJUST`):** Even after achieving `30/30` verbatim-backed `ACTIVE` ledger rows, loose prose ("all 16 prior rows stamped") introduced `G-L11-1` because 4 legacy Loop 9 rows carried `action=NULL`. Adjusted `WAR-01`: every numerical claim about DB rows must state exact SQL sub-counts (`16 resolved = 12 stamped + 4 legacy`).
2. **Sacred Cow 2 — `WAR-05` (Idle-Host Sequential Verification & Deterministic Suites):** Previously `KEEP`. **Re-Attack Verdict (`ADJUST`):** Running `npx vitest run` under concurrent background activity caused a one-off `2/326` flake on Auditor 2 before passing `326/326`. Adjusted `WAR-05`: run Vitest and `--repeat 2` on a verified idle host and always log failing test names immediately if any test ever fails.

### Round 12 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-03` (state-aware `(0, 0x41301)` task health + PE `Subsystem=2`), `WAR-06` (immutable `BIN_SHA 0447b6f8`), `WAR-08` (3-Ring Fence).
2. **`ADJUST`:** `WAR-01` (exact SQL sub-counts `16 = 12 stamped + 4 legacy`) & `WAR-05` (idle-host deterministic Vitest + failure-name logging).
3. **`CHANGE` (and why):** Archive Loop 11's verbatim 3-auditor scorecard (`A1 99/98`, `A2 98/97/Mean 97.4`, `A3 98/99/50x YES`) into `external_audit.md` and `audit_log.md` to clear Loop 10's stale A2 `94/95` anchor.
4. **`REMOVE / PURGE`:** Imprecise `"all 16 stamped"` and continuous-state `"7/7 == 0"` claims (`G-L11-1`, `A1-L11-P3`).

---

## Layer 2 — Round 13: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v14` / `# Tweet Intelligence — v14`)

> **Static Conference Prompt Executed:** *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*

### Dynamic Specialist Roster (5 Rooms with Competing KPIs)

| Room | Specialist | Primary Component(s) | Competing KPI / Optimization Target |
|---|---|---|---|
| **Executive Suite** | **Jordan Crawford** (`@BlueprintGTM`) & **Eric Nowoslawski** (`@outboundphd`) | All Ring 1 & Ring 2 + `ACTIVE_PLAN.md` | Maximize economic output per token & kill systemic failure classes (`[TI-L7-02]`, `[TI-L7-04]`, `[TI-L9-03]`) |
| **Room 1** | **Mitchell Keller** (`@MitchellKeller_`) | Proof Harness Parity & Backfill Pipeline | Maximize deterministic reliability & zero false-red churn (`[TI-L7-06]`, `[TI-L9-04]`) |
| **Room 2** | **Christian Plascencia** (`@coldemailchris`) | Living Context Parity & Verbatim Ledger | Maximize 100% verbatim quote integrity & append-only office discipline (`[TI-L7-08]`, `[TI-L11-03]`) |
| **Room 3** | **Nick Abraham** (`@NickAbraham12`) | Fault Isolation & 3-Ring Fence | Enforce zero Ring-3 gate bloat while fixing real Ring-2 parity failure (`[TI-L7-09]`, `[TI-L7-10]`) |
| **Room 4** | **Dean Fiacco** (`@DeanFiacco`) | Capture Completeness & Embedding Drain | Guarantee `0` unembedded transcripts (`852/852`) & exact SQL error accounting (`[TI-L7-11]`, `[TI-L11-02]`) |
| **Room 5** | **Treg** (`@treg_ai`) | Idle-Host Sequential Verification & Footprint | Preserve immutable `BIN_SHA 0447b6f8` (`PE Subsystem=2`), `64/64` x2, `326/326` Vitest (`[TI-L7-12]`, `[TI-L11-01]`) |

### Block 1 — Executive Suite 1-Hour Conference Teardown (Separate Critiques of `ACTIVE_PLAN.md` vs. Deliverable)

**Jordan Crawford (`[TI-L7-01]`, `[TI-L7-03]`):** "Loop 12 proved two huge things at once: first, our core Go engine, binaries (`BIN_SHA 0447b6f8`, PE `Subsystem=2`), and test suites (`10/10` Go, `326/326` Vitest, `58/58` Python) are rock-solid across all 3 auditors (`0 P0`, `0 P1`, `0 AUD-L12-*`). Second, the 5-hour gap between Auditor 2 and Auditor 3 exposed a real systemic design flaw: Bharat's 24/7 ingestion captured 9 new YouTube videos and 1 new LinkedIn post, and our exact-equality doc parity checks immediately flipped `57/64`! As `[TI-L7-01]` warns, real-world data is messy and live — testing a live 24/7 archive with frozen exact-equality strings guarantees false-red loops."

**Eric Nowoslawski (`[TI-L7-04]`, `[TI-L11-04]`):** "And we also scored two completely avoidable self-inflicted doc wounds in Loop 12: compressing Round 12 of `eric_jordan_office.md` to 3 rooms while thinning Layer 1 (`A2-L12-1`, `G-L12-3`, `A1-L12-P3-2`), and leaving a paraphrased quote on `TI-L7-10` (`A2-L12-2`). Fix all four cleanly right now — zero Go/bin churn, zero new gates, 100% Ring 1/2 precision."

#### Top Criticisms of `ACTIVE_PLAN.md` (at `v13` / `23ca668e`)
1. **Unaddressed Live-Growth Parity Treadmill (`G-L12-1`, `[TI-L7-01]`, `[TI-L7-06]`):** `v13` focused purely on wording fixes while leaving exact-equality parity checks intact against a live 24/7 growing archive, causing 6 parity gates to fail (`57/64`) the moment YouTube grew `923 -> 932` and LinkedIn grew `55 -> 56`.
2. **Inaccurate Legacy Error-Action Claim (`A1-L12-P3-1`, `[TI-L7-11]`):** `v13` claimed the 4 legacy Loop 9 `RSS_SYNC_FAILED` rows had `action=NULL`, whereas live SQL proves `12` `auto_resolved_on_http_200_recovery` + `4` `"Auto-retries on next YouTube sync; auto-resolves on HTTP 200"` + `753` `"Check logs and retry"` + `202` `<NULL>`.
3. **Stale `344/346` Closed Truth Ledger Snapshot (`G-L12-1`, `[TI-L10-03]`):** Live canonical `>=13m` videos grew to `344/353` (`9` unboxed = `2` original + `7` live-growth pending upstream LLM `429` quota); `v14` must record `344/353` with monotonic `boxed >= 344` semantics.

#### Top Criticisms of the Deliverable (`BharatOk/tweet-intelligence` at `23ca668e`)
1. **Live-Growth False Failures in `scripts/agent_loop_check.py` (`G-L12-1`, `[TI-L7-06]`):** `bp5_canonical_yt_box`, `parity_E/D/J/PI`, and `parity_sqlite` used exact string equality on growing counters (`923`, `845`, `55`, `344/346`), breaking whenever live capture added rows. Fixed in `v14` via monotonic floor parity (`doc_val <= live_val`, lag `<= 200`, 0 new gates) while preserving exact equality for static invariants.
2. **2 Partial-Span YouTube Transcripts Unembedded (`G-L12-2`, `[TI-L11-02]`):** Live ingestion added 2 long YouTube transcripts with partial spans (`transcripts_without_embeddings=2`). Drained live via `.\bin\ti-core.exe backfill-vectors -data-dir data` (`44` spans / `2` videos in `28.3s` -> `remaining_youtube_spans=0`, `852/852` complete).
3. **Office Thinning & `TI-L7-10` Paraphrase (`A2-L12-1`, `A2-L12-2`, `G-L12-3`, `A1-L12-P3-2`, `[TI-L7-08]`):** Layer 1 thinned Round 11 lines and retained superseded `TI-L1-01/02` & `TI-L3-04` cites, Round 12 compressed to 3 rooms, and `TI-L7-10` used a compressed paraphrase. All four are fixed verbatim in `v14`.

### Block 2 — Specialist Room Execution, Tradeoff Collisions & 5-Slot Room Decision Cards

- **Room 1 — Mitchell Keller (Competing KPI: Deterministic Reliability & Zero False-Red Churn):**
  *"Convert only the growing counters in `scripts/agent_loop_check.py` to monotonic floor parity (`0 <= live - doc <= 200`), keeping exact 64 gates and exact equality on every static invariant (`watchlist=0`, `26/26 bookmarks`, `32/32 LinkedIn Vision`, `unresolved_blocking=0`). Zero Go/bin edits (`BIN_SHA 0447b6f8` remains immutable)."*
  - **Room 1 Decision Card:**
    - **Ref:** `[TI-L7-06]`, `[TI-L9-04]`
    - **Deliverable Component:** `scripts/agent_loop_check.py` (`bp5_canonical_yt_box`, `parity_E/D/J/PI`, `parity_sqlite`)
    - **Failure Mode / Inversion:** Exact-equality checks on growing live tables flip `57/64` during 15-minute sequential auditor runs (`G-L12-1`); loosening static invariants would hide regressions.
    - **Decision Rule / Threshold:** Growing counters require `0 <= live - doc <= 200` (zero over-claim, zero regression); static invariants remain exact equality; total gates stay `64` `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Push surgical Ring-2 fix via GitHub MCP `push_files` (`STEP-13.1`).

- **Room 2 — Christian Plascencia (Competing KPI: 100% Verbatim Ledger & Append-Only Office Integrity):**
  *"Re-pulled `TI-L7-10` (`linkedin:7540803370304040961`) live and replaced the paraphrase with exact verbatim sentences (`You're good to go` / `investigate your infrastructure` / `make changes to copy`). Restored full Layer 1 lines (`WAR-01/03/06/07`), purged superseded `TI-L1/TI-L3` cites, and ran the full 5-room Round 13 conference."*
  - **Room 2 Decision Card:**
    - **Ref:** `[TI-L7-08]`, `[TI-L11-03]`
    - **Deliverable Component:** `ti_reference_ledger.md`, `eric_jordan_office.md`
    - **Failure Mode / Inversion:** Paraphrased quotes fail Step A verbatim audit (`A2-L12-2`); thinned Layer 1 or 3-room compression docks `Locked-2` to `96` (`A2-L12-1`, `G-L12-3`).
    - **Decision Rule / Threshold:** `30/30` `ACTIVE` rows 100% verbatim; `0` superseded `TI-L1/L3` cites in Layer 1; full 5-room competing-KPI Round 13 `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Push `ti_reference_ledger.md` & `eric_jordan_office.md` via GitHub MCP `push_files` (`STEP-13.3`, `STEP-13.4`).

- **Room 3 — Nick Abraham (Competing KPI: Fault Isolation & 3-Ring Fence) — Collision with Room 1:**
  *"I challenged Room 1 on touching frozen `scripts/agent_loop_check.py` (`PG-04`). Verdict: this passes the Boundary Contract's strict exception because it adds **zero new gates** (stays 64 gates) and fixes an **empirically reproduced Ring-2 failure** (`57/64` x2 on Auditor 3, `G-L12-1`) without adding any synthetic meta-machinery."*
  - **Room 3 Decision Card:**
    - **Ref:** `[TI-L7-09]`, `[TI-L7-10]`
    - **Deliverable Component:** 3-Ring Boundary Contract (`ACTIVE_PLAN.md §0`, `scripts/agent_loop_check.py`)
    - **Failure Mode / Inversion:** Adding new meta-gates violates `PG-04`; ignoring an empirically reproduced 7-check live-growth failure leaves `EG-5`/`EG-8` red.
    - **Decision Rule / Threshold:** `0` new gates added (`total == 64`), `0` edits to `docs/real_gtm_session_proof.md`, `0` Go/bin churn `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Enforce inside `ACTIVE_PLAN.md §0` & `§3` (`DL-14.1`).

- **Room 4 — Dean Fiacco (Competing KPI: 100% Embedding Completeness & Exact SQL Truth):**
  *"Ran `.\bin\ti-core.exe backfill-vectors -data-dir data` live: `44` missing YouTube spans across `2` videos embedded in `28.3s` -> `remaining_youtube_spans=0`, `transcripts: complete=852 | without embeddings: 0` (`G-L12-2` closed). Also fixed `A1-L12-P3-1` to exact SQL `RSS_SYNC_FAILED` counts (`12/4/753/202`)."*
  - **Room 4 Decision Card:**
    - **Ref:** `[TI-L7-11]`, `[TI-L11-02]`
    - **Deliverable Component:** Live SQLite Archive (`data/archive.db`) & `ACTIVE_PLAN.md` / `project&session notes.md`
    - **Failure Mode / Inversion:** Unembedded partial-span transcripts break `EG-1`; approximate SQL action prose causes `P3` doc deductions (`A1-L12-P3-1`).
    - **Decision Rule / Threshold:** `transcripts_without_embeddings == 0`, `watchlist_unembedded == 0`, exact `12/4/753/202` SQL breakdown `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Verified live on `TI Glm` `ordinal:611` (`STEP-13.2`, `STEP-13.4`).

- **Room 5 — Treg (Competing KPI: Idle-Host Sequential Proof & Zero Binary Churn):**
  *"Keep `BIN_SHA 0447b6f8` untouched (`vcs.modified=false` x3, PE `Subsystem=2`, `MainWindowHandle=0`). Run Stage 4 `--repeat 2` (`64/64` x2) + `npx vitest run` (`326/326`) on an idle host, archive Loop 12 scores + Stage 4 pass in `audit_log.md`, and run sequential Stage 5 Auditor 1 -> 2 -> 3."*
  - **Room 5 Decision Card:**
    - **Ref:** `[TI-L7-12]`, `[TI-L11-01]`
    - **Deliverable Component:** Stage 4/5 Verification (`TI Glm` & 3 Sequential External Auditors)
    - **Failure Mode / Inversion:** Concurrent host activity spikes HTTP p95 or Vitest flakiness (`EG-5`, `EG-9`).
    - **Decision Rule / Threshold:** Idle-host `64/64` x2 (`exit 0`) + `326/326` Vitest + `bp3_lock_contention_test blocked_with_pid=True` + sequential Auditor 1 -> 2 -> 3 `[SOURCE-BACKED]`.
    - **Exact Plan / Artifact Spec:** Execute `STEP-13.5` and `Phase 4`.

### Mandatory Sacred-Cow Re-Attack (Round 13 — 2 Previously `ADJUST`/`KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-02` (Frozen Proof Harness Discipline):** Previously `ADJUST` in Round 9 (`scripts/agent_loop_check.py` completely frozen). **Re-Attack Verdict (`ADJUST`):** An absolute zero-edit freeze left exact-equality doc parity checks broken whenever live 24/7 capture added rows (`G-L12-1`, `57/64` x2). Refined `WAR-02`: gate count stays strictly capped at `64` (zero new synthetic meta-gates), while empirically reproduced false-red defects in existing gates (monotonic floor parity for growing counters) are fixed surgically as Ring-2 reliability work.
2. **Sacred Cow 2 — `WAR-08` (3-Ring Deliverable Boundary Contract):** Previously `KEEP & EXPAND` in Rounds 9–12. **Re-Attack Verdict (`KEEP` — Defended):** All 3 Loop 12 auditors respected the 3-Ring lock with zero Ring-3 deductions and zero Ring-3 compute waste; `docs/real_gtm_session_proof.md` (`PG-05`) and `go/`/`bin/` stayed untouched. Keep `WAR-08` locked unchanged.

### Round 13 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-01` (`852/852` embedded transcripts, `30/30` verbatim `ACTIVE` ledger rows, exact `12/4/753/202` SQL action split), `WAR-03` (PE `Subsystem=2` + state-aware `(0, 0x41301)`), `WAR-06` (immutable `BIN_SHA 0447b6f8`), `WAR-07` (`0` unresolved RSS errors), `WAR-08` (3-Ring Boundary Lock).
2. **`ADJUST`:** `WAR-02` (64-gate cap preserved; surgical Ring-2 monotonic floor parity fix for live-growing counters in `scripts/agent_loop_check.py`).
3. **`CHANGE` (and why):** Replace exact-equality checks on growing counts with monotonic floor parity (`0 <= live - doc <= 200`) so live 24/7 ingestion never causes false-red parity failures mid-audit (`G-L12-1`); restore full Round 11+12 Layer 1 lines and 5-room competing-KPI conference standard (`A2-L12-1`, `G-L12-3`).
4. **`REMOVE / PURGE`:** Paraphrased `TI-L7-10` quote (`A2-L12-2`), superseded `TI-L1-01/02` & `TI-L3-04` cites in Layer 1 (`A1-L12-P3-2`), and inaccurate `"4 legacy action=NULL"` wording (`A1-L12-P3-1`).

---

## Layer 2 — Round 14: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v15` / `# Tweet Intelligence — v15`)

> **Static Conference Prompt Executed:** *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*

### Dynamic Specialist Roster (5 Rooms with Competing KPIs — Round 14)

| Room | Specialist | Primary Component(s) | Competing KPI / Optimization Target |
|---|---|---|---|
| **Executive Suite** | **Jordan Crawford** (`@BlueprintGTM`) & **Eric Nowoslawski** (`@outboundphd`) | All Ring 1/2 + `ACTIVE_PLAN.md` v15 | Cross unanimous `> 96` across all 3 auditors (`EG-9` & `D` from `96 -> >= 97`) with zero Ring-3 bloat (`[TI-L7-02]`, `[TI-L7-04]`) |
| **Room 1** | **Mitchell Keller** (`@MitchellKeller_`) | Label-Tethered Parity & Immutable `BIN_SHA 0447b6f8` | Zero falsifiability regressions in existing gates, zero unnecessary binary rebuilds (`[TI-L7-06]`, `[TI-L11-04]`) |
| **Room 2** | **Christian Plascencia** (`@coldemailchris`) | Living Docs Parity & Verbatim Ledger (`30/30`) | Exact monotonic-parity semantics documented & `0` drift beyond `<= 50` lag (`[TI-L7-08]`, `[TI-L11-03]`) |
| **Room 3** | **Nick Abraham** (`@NickAbraham12`) | 3-Ring Anti-Scope-Creep Lock | Enforce `0` new gates (`64` cap) and zero decorative doc churn (`[TI-L7-09]`, `[TI-L7-10]`) |
| **Room 4** | **Dean Fiacco** (`@DeanFiacco`) | YouTube / LinkedIn / SQLite Data Purity | Keep `852/852` embedded transcripts, `0` unresolved errors, and tight `<= 50` lag bound (`[TI-L7-11]`, `[TI-L11-02]`) |
| **Room 5** | **Treg** (`@treg_ai`) | Windows Footprint & Concurrent-Proof Lock Attribution | Keep `0.0 MiB` idle, `HWND=0`/`Subsystem=2`, and explicit `lock_holder_pid` attribution (`[TI-L7-13]`, `[TI-L11-01]`) |

### Block 1 — Executive Suite 1-Hour Conference Teardown (Separate Critiques of `ACTIVE_PLAN.md` vs. Deliverable)

**Jordan Crawford (`[TI-L7-02]`, `[TI-L11-01]`):** "Look at the Loop 13 scoreboard: **ALL THREE External Auditors independently passed `64/64` x2 (`exit 0`), `0 P0`, `0 P1`, and `0 AUD-L13-*`!** Auditor 1 scored `99 / 97 / Area E 99·98` (ALL `> 96`), Auditor 2 scored `98 / 97 / Mean 97.7` (ALL `> 96` unanimous!), and Auditor 3 jumped `Locked-2 95 -> 98`, `EG-8 92 -> 97`, `EG-5 94 -> 97` — leaving ONLY two exact `96`s (`EG-9=96` and `Area D=9.6`) plus Auditor 1's sharp `P2-1` on unlabeled floor regexes and Auditor 3's `G-L13-1` on the `200` lag bound."

**Eric Nowoslawski (`[TI-L7-04]`, `[TI-L11-03]`):** "Auditor 1 caught a real precision bug in our Loop 13 parity fix — `_floor_ok(t, r'\b(\d{2,4})\b', li_posts)` matched 19 unrelated numbers in `J`, and `PI`'s video regex matched `845` (transcripts) instead of `923` (videos)! That's why independent external audits exist. Tightening every floor regex to its exact label and cutting `max_lag` from `200` to `50` takes 15 lines inside existing gates (0 new gates) and makes our parity gate genuinely falsifiable AND growth-safe."

#### Top Criticisms of `ACTIVE_PLAN.md` (at `v14` / `b9c6e295`)
1. **Unstated Monotonic-Parity Semantics (`A1-L13-P2-1`, `[TI-L7-08]`):** `v14` equated `EG-8` "zero-drift" with monotonic floor parity without stating the exact semantic contract (`0 <= live - doc <= 50` on label-tethered growing counters, exact equality on all static invariants). Clarified explicitly in `v15` `§0` & `§1`.
2. **Loose `200` Lag Bound (`G-L13-1`, `[TI-L7-11]`):** At ~9 videos/loop, `<= 200` would tolerate ~20 loops of silent doc staleness. Tightened to `<= 50` in `v15` (`DL-15.1`).

#### Top Criticisms of the Deliverable (`BharatOk/tweet-intelligence` at `b9c6e295`)
1. **Unlabeled Floor Regexes in `scripts/agent_loop_check.py` (`A1-L13-P2-1` P2, `[TI-L7-06]`):** `D`, `J`, and `PI` floor checks lacked semantic labels, allowing unrelated numbers to satisfy the predicate. Fixed in `STEP-14.1` by anchoring every regex (`videos`, `videos.description`, `posts`, `media`, `YT videos`, `LinkedIn posts`) and tightening `max_lag` `200 -> 50` (0 new gates).
2. **Idle Lock-Holder Attribution (`A2-L13-STEP-15.4.1`, `EG-9=96`, `[TI-L7-13]`):** Added `lock_holder_pid={os.getpid()}` to `bp1_core_idle` detail string alongside `bp3_lock_contention_test` (`blocked_with_pid=True`) so concurrent-proof serialization is self-evident in logs.

### Block 2 — Specialist Room Execution & Round 14 Decision Cards

- **Room 1 — Mitchell Keller (`[TI-L7-06]`, `[TI-L11-04]`):** *"Anchoring every floor regex to its semantic label closes `A1-L13-P2-1` without touching a single Go file or breaking immutable `BIN_SHA 0447b6f8`."*
  - **Decision Card:** Ref `[TI-L7-06]`, `[TI-L11-04]` | Component: `scripts/agent_loop_check.py` parity predicates | Failure Mode: Unlabeled regex passes even if real count line is deleted | Threshold: 100% label-tethered regexes + `0` new gates `[SOURCE-BACKED]` | Spec: `STEP-14.1`.
- **Room 2 — Christian Plascencia (`[TI-L7-08]`, `[TI-L11-03]`):** *"`30/30` ACTIVE ledger rows passed Step A verbatim across all 3 auditors; documenting exact monotonic-parity semantics (`0 <= live - doc <= 50`) in `ACTIVE_PLAN.md` v15 closes the semantic gap."*
  - **Decision Card:** Ref `[TI-L7-08]`, `[TI-L11-03]` | Component: `ACTIVE_PLAN.md` v15 & `external_audit.md` | Failure Mode: Ambiguous parity contract between exact and monotonic checks | Threshold: Explicit `<= 50` growing vs exact static invariants `[SOURCE-BACKED]` | Spec: `STEP-14.2`.
- **Room 3 — Nick Abraham (`[TI-L7-09]`, `[TI-L7-10]`):** *"Zero Ring-3 deductions across all 3 auditors in Loop 13. Keep `64` gates hard-capped and `docs/real_gtm_session_proof.md` untouched."*
  - **Decision Card:** Ref `[TI-L7-09]`, `[TI-L7-10]` | Component: 3-Ring Fence | Failure Mode: Adding new gates for P2/P3 fixes | Threshold: `0` added `reporter.add` calls `[SOURCE-BACKED]` | Spec: `STEP-14.1`.
- **Room 4 — Dean Fiacco (`[TI-L7-11]`, `[TI-L11-02]`):** *"Tightening `max_lag` from `200` to `50` closes Auditor 3's `G-L13-1` while absorbing 24/7 live YouTube/LinkedIn ingestion (`932` videos, `852/852` embedded, `56` posts)."*
  - **Decision Card:** Ref `[TI-L7-11]`, `[TI-L11-02]` | Component: Live Archive Parity Bounds | Failure Mode: 20-loop silent staleness under `max_lag=200` | Threshold: `0 <= live - doc <= 50` `[SOURCE-BACKED]` | Spec: `STEP-14.1`.
- **Room 5 — Treg (`[TI-L7-13]`, `[TI-L11-01]`):** *"Adding `lock_holder_pid` to `bp1_core_idle` detail gives instant lock-holder attribution when concurrent proofs serialize, pushing `EG-9` cleanly above `96`."*
  - **Decision Card:** Ref `[TI-L7-13]`, `[TI-L11-01]` | Component: `bp1_core_idle` & Stage 4/5 Proof | Failure Mode: Unattributed idle wait under concurrent proof | Threshold: `lock_holder_pid` logged + `64/64` x2 PASS `[SOURCE-BACKED]` | Spec: `STEP-14.1`, `STEP-14.3`.

### Mandatory Sacred-Cow Re-Attack (Round 14 — 2 Previously `KEEP` `WAR-ID`s)
1. **Sacred Cow 1 — `WAR-02` (Loop 13 Monotonic Floor Parity Implementation):** Previously adjusted in Round 13 to `max_lag=200` with unlabeled regexes in `D`, `J`, `PI`. **Re-Attack Verdict (`ADJUST`):** Auditor 1 proved unlabeled regexes weakened falsifiability (`P2-1`), and Auditor 3 proved `200` was looser than needed (`G-L13-1`). Tightened to label-tethered regexes + `max_lag=50` (0 new gates).
2. **Sacred Cow 2 — `WAR-05` (Dual-Window Latency & Telemetry Discipline):** Previously `KEEP`. **Re-Attack Verdict (`KEEP` — Defended):** All 3 Loop 13 auditors passed `http_live_p95` (`256–357 ms < 1500 ms`) and `stdio_live_p95` (`336–389 ms < 2500 ms`) cleanly across all 6 runs. Keep exact windows untouched.

### Round 14 Final 4-Way Disposition
1. **`KEEP & EXPAND`:** `WAR-01` (`852/852` embedded, `30/30` verbatim ledger), `WAR-02` (label-tethered `<= 50` monotonic floor parity + `lock_holder_pid` attribution, 0 new gates), `WAR-08` (3-Ring Fence proven zero Ring-3 deductions).
2. **`ADJUST`:** `WAR-02` (tighten `max_lag` `200 -> 50` and label-tether every floor regex).
3. **`CHANGE` (and why):** Replace unlabeled `D`/`J`/`PI` floor regexes with semantic-label regexes (`A1-L13-P2-1`) so deleting a doc counter line is guaranteed to fail the gate.
4. **`REMOVE / PURGE`:** Loose `200` lag bound and unlabeled numeric floor regexes in `scripts/agent_loop_check.py`.

---

## Rolling Archive Note
- Loops 1–6 historical room entries migrated to `ti_reference_ledger.md`; Loop 7–8 office decisions preserved inside Layer 1 (`WAR-01..WAR-06`) & Layer 1B (`PG-01..PG-03`). Round 10+ will archive older Layer 2 transcripts to `archive/war_room_rounds/round_{K}.md`.
