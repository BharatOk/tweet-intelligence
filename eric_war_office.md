# 24-Hour GTM War-Room Office Simulation — Two-Layer Evolutionary Blueprint (Round 14 / v15)

**Project & Deliverable:** Tweet Intelligence GTM Knowledge Engine (`BharatOk/tweet-intelligence`, `# Tweet Intelligence — v15`)
**Protocol Version:** `context/AUDIT_LOOP_PROTOCOL.md` v4.0 (Two-Layer Upgrade-in-Place + 3-Ring Boundary Contract + Append-Only `ti_reference_ledger.md`)
**Timestamp:** 2026-12-22
**Reference Ledger:** Every `[TI-L{N}-{seq}]` citation below maps 1-to-1 to a verbatim `pull`/`read_source`/`read_media` extract in **`ti_reference_ledger.md`**. Zero summary-only citations, zero hallucinated quotes.

---

## Layer 1 — Living Office Blueprint (Active Decisions, Scenarios & Next Steps)

*(Immutable `WAR-ID`s. `KEEP & EXPAND` appends new round lines without rewriting or thinning prior substance. Removed items move to Layer 1B Purged Graveyard.)*


**4-Tier Gates (bd5205c, added 2026-12-25 — provisional pending Loop 26 auditor confirmation; existing WAR statuses preserved verbatim below):**

| WAR-ID | Existing Status | 4-Tier Gate |
| :--- | :--- | :--- |
| `WAR-01` | `KEEP & EXPAND` | `[SOURCE-BACKED]` |
| `WAR-02` | `ADJUST` | `[INTEGRITY-INVARIANT]` |
| `WAR-03` | `ADJUST` | `[INTEGRITY-INVARIANT]` |
| `WAR-04` | `ADJUST` | `[SOURCE-BACKED]` |
| `WAR-05` | `KEEP` | `[PROMPT-MANDATED]` |
| `WAR-06` | `ADJUST` | `[INTEGRITY-INVARIANT]` |
| `WAR-07` | `KEEP & EXPAND` | `[SOURCE-BACKED]` |
| `WAR-08` | `KEEP & EXPAND` | `[PROMPT-MANDATED]` |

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

## Round 13: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v14` / `# Tweet Intelligence — v14`)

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

## Round 14: 1-Hour Whole-Office Conference Critique & Upgrade (`# ACTIVE_PLAN — v15` / `# Tweet Intelligence — v15`)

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

- **bd5205c topology (2026-12-25):** Rounds 9-12 moved verbatim to `archive/war_room_rounds/round_9_12.md`; this file keeps Layer 1, Layer 1B, and Rounds 13-14 only (latest 2 inline). Zero `WAR-ID` deletions (WAR-01..WAR-08 preserved in Layer 1).
