# Master Autonomous Tasks & Audit Loop Protocol — v4.0

**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat)
**Scope:** Global Tasks Protocol (`workflows/tasks_protocol`) & Repo Audit Loop Protocol (`context/AUDIT_LOOP_PROTOCOL.md`)
**Primary External Auditors:** 3 Sequential Windows 11 Threads — `SubQ Savant 1.4 'Max' Effort` (Auditor 1: Area E; Auditor 2: Areas B/C/F/G/H; Auditor 3: Areas A/X-BM/D/I/J)
**Authoring Rule (`D-133`):** Neon (Main Agent) is the **SOLE author** of 100% of code and living `.md` edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files` (pure LF `\n`, never `\r\n`; files `> 30–35 KB` in their own dedicated `push_files` call; never parallel `push_files` calls against `master`). T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner — zero T3 code or `.md` authoring (except committing rebuilt `bin/ti-{core,mcp,bridge}.exe` as `BIN_SHA`).

---

## Core Goal & Stop Condition

- **Goal:** Go hard. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness and quality of the deliverable.
- **End-Goals Over Deliverable:** The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x.
- **Stop Condition:** All **3 sequential External Auditors** (`SubQ Savant 1.4 'Max' Effort`) score **`> 96`** on every deliverable area and every locked area (tracking `D-127 >= 99/100` x2), with **0 P0**. Keep looping autonomously until the stop condition is met. Do not stop early.

---

## 3-Ring Deliverable Boundary Contract (Mandatory Scope Containment)

Every plan step, build task, and auditor finding MUST be classified into one of three rings:

- **Ring 1 — Core Deliverable (50x DEPTH ZONE):** The local Tweet Intelligence engine (`go/` binaries `ti-core.exe`, `ti-mcp.exe`, `ti-bridge.exe`, cloud collectors `scripts/x_*`, `scripts/linkedin_*`, YouTube sync/transcripts/Topic Boxes, SQLite + IVF16/FTS5 retrieval & 23 MCP tools, localhost `:3011/` UI, Windows zero-window scheduled tasks & backups).
- **Ring 2 — Embedded End-Goal Levers Inside Ring 1 (50x DEPTH ZONE):** Direct reliability, retrieval precision/recall, latency, RAM/idle-exit discipline, error self-healing (e.g., `go/internal/youtube/rss_retry.go`), and targeted verification strictly required to catch real Ring 1 failure modes.
- **Ring 3 — Hard Fence / DO NOT BUILD OR BLOAT (`later_suggestions/` + capped 5-bullet `Adjacent Idea Parking Lot — DO NOT EXECUTE` in `ACTIVE_PLAN.md §0`):**
  1. Do NOT add synthetic meta-gates, doc-header regex lint loops, or decorative proof-script features to `scripts/agent_loop_check.py` unless directly required to catch a real Ring 1 product failure mode.
  2. Do NOT iterate on decorative standalone proof/narrative docs (such as further expansions of `docs/real_gtm_session_proof.md` beyond its already-working baseline).
  3. Park any unrequested adjacent deliverables (standalone web dashboards, LLM-as-a-judge eval pipelines, cloud SaaS rewrites, adjacent GTM apps) in `later_suggestions/` and as 1-line entries in `Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE)`.
- **Format/Surface Lock & Grey-Zone Tie-Breaker:** Never launder a Ring-3 meta-tool or standalone doc as "Ring 2 because it helps verify Ring 1." When in doubt between Ring 2 and Ring 3, classify as Ring 3 unless a real Ring 1 production defect is empirically demonstrated.
- **Main-Agent Ring-3 Rejection Valve:** On every `external_audit.md` ingestion, classify every incoming `L{N}-*` item as Ring 1/2 vs. Ring 3. Execute all Ring 1/2 items; shunt any auditor-demanded Ring-3 item to `later_suggestions/` and the Parking Lot with a 1-line justification citing this Boundary Contract instead of executing it.

---

## Non-Negotiable Anti-Cheating, Ownership & Blocker Rules

- **No Shortcuts:** Inside a loop, updating the deliverable without doing the work, or skipping a step / doing any shortcut at all, is cheating/failure.
- **Blocker Invariant:** A blocker is never a reason to skip something nor a reason to bump a score. If you hit a blocker, find a way to do that same thing.
- **Unconstrained Tool Ambition (Inside Ring 1 & Ring 2):** For `ACTIVE_PLAN.md` ideas or steps within Ring 1 & Ring 2, do not feel constrained at all. Use `'google searches'`, `'web page reader'`, `'sub-agents'`, `'remote browsers'`, `'full-access t3 tools for desktop agent/agent swarms'`, and the `'tweet intelligence tools layer'`.
- **Mandatory Full Protocol Read:** At the start of every loop, the Orchestrator reads this exact audit protocol (`context/AUDIT_LOOP_PROTOCOL.md` / `workflows/tasks_protocol`) in full before taking any step.
- **Single-Writer Plan Ownership + Subagent `+patch` Gate:** The main agent remains the sole writer of `ACTIVE_PLAN.md`, while an independent read-only subagent audits `ACTIVE_PLAN.md` against `external_audit.md`, `eric_jordan_office.md`, `ti_reference_ledger.md`, and `research_findings.md` and emits a mandatory `+patch` for anything missed or softened.
- **Unchanged Auditor Prompt:** The prompt sent to all 3 External Auditors must be the exact same prompt every time (see **Exact External Auditor Prompt** below).

---

## The Two Permanently Locked Areas (Included on Every Loop)

1. **Locked Area 1 — Intent & End-Goals Fidelity:** *"From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, and what every single one of his end goals actually are."*
2. **Locked Area 2 — `ACTIVE_PLAN.md` Ambition & Traceability:** *`ACTIVE_PLAN` fidelity, comprehensiveness, ambition, gaps, low-reward plan steps that need to be either corrected/improved to trace better to Bharat's end goals or deleted/replaced, and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x — strictly inside Ring 1 & Ring 2.*

---

## Mandatory Intelligence Layer Ledger (`ti_reference_ledger.md`)

1. **Permanent Append-Only Ledger:** Maintain `ti_reference_ledger.md` with:
   - **Part A (1-Line Dedup Index):** `TI-L{N}-{seq} | Exact Ref ID | Kind | Author | Core Concept Tag | Status (ACTIVE / SUPERSEDED / REJECTED)`. Never delete old rows; only status-tag.
   - **Part B (Round-by-Round Verbatim Quote Extracts):** 2–4 line verbatim quote extracts for every net-new ref pulled in Loop `{N}`.
2. **Hard Ban on Summary Citations:** Every `ACTIVE` row MUST include a verbatim quote receipt from `pull(budget=20000..30000)`, `read_source(ref=..., cursor=...)`, or `read_media(ref=...)` — never `search()`, `research()`, `playbook_synthesis()`, or `compare_experts()` summaries alone.
3. **Coverage-Axis Completion (Zero Artificial Ref-Count Quotas):** Each round, sweep unexplored axes relative to `ti_reference_ledger.md`: `pinned_playbooks`, `search(bookmarked_only=true)`, `weekly_pulse`/`whats_new`/`daily_brief`/`trending_topics`, `search(kind="article"|"youtube"|"linkedin"|"tweet", offset=...)`, `list_boxes(video_id=...)` -> `@box:bN`, `related_content(ref=...)` on top 2–3 `ACTIVE` refs, `read_media(ref=...)`, `hook_bank`, `campaign_diagnose`. Enforce both exact `Ref ID` and semantic/cross-kind deduplication; log `SATURATED` or `ARCHIVE_GAP` only after exhausting `offset` + `related_content`.

---

## Two-Layer Evolutionary 24-Hour GTM Office Simulation (`eric_jordan_office.md`)

- **3x+ Organic Comprehensiveness (Zero Hardcoded Char Limits):**
  1. **Deliverable-Component Decomposition:** Decompose the deliverable into its active Ring 1/2 components (X/Bookmarks Capture, YouTube Sync/Transcripts/Topic Boxes, LinkedIn & Vision, Retrieval/MCP Ranking & Latency, Windows Zero-Footprint Ops & Backups) and attack every component with open gaps.
  2. **Dynamic Specialist Roster (4–8 Rooms) with Competing KPIs:** Assign each Specialist Room an explicit competing optimization target (e.g., Capture Recall vs. Zero-Footprint Idle RAM vs. Sub-Second Latency/Token Budget vs. Fault-Tolerant Error Self-Healing) so Block 3 pushback resolves real engineering tradeoffs.
  3. **Vivid Simulation + 5-Slot Room Decision Cards:** Preserve vivid Jordan & Eric dialogues, distinct specialist voices, chronological handoffs, and Block 5 end-user/agent red-penning — and end every Specialist Room block with a 5-slot Room Decision Card: `[TI-L{N}-{seq}]`, `Deliverable Component`, `Failure Mode / Inversion`, `Decision Rule / Threshold` (tagged `[SOURCE-BACKED]` or `[HEURISTIC — NEEDS EMPIRICAL TEST]`), and `Exact Plan / Artifact Spec`.
- **Two-Layer Upgrade-in-Place Architecture (Zero-Uproot):**
  - **Layer 1 (`## Living Office Blueprint — Active Decisions, Scenarios & Next Steps`):** Immutable `WAR-01`, `WAR-02`, ... IDs with append-only bodies for `KEEP & EXPAND` (never rewritten from scratch or silently thinned).
  - **Layer 1B (`## Purged Graveyard`):** Permanent 1-line log of removed/low-confidence/Ring-3 items so dead ideas never resurrect.
  - **Layer 2 (`## Round {N} — 1-Hour Whole-Office Conference Critique & Upgrade`):** Run Bharat's exact static prompt EVERY round before updating Layer 1 or `ACTIVE_PLAN.md`:
    > *"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-Ref]`s. Then lay out in detail: (1) `KEEP & EXPAND`, (2) `ADJUST`, (3) `CHANGE` (and why), and (4) `REMOVE / PURGE`."*
  - **Mandatory Sacred-Cow Re-Attack:** Stress-test at least 2 previously `KEEP` `WAR-ID`s every round against net-new refs/empirical data.
  - **Mechanical Gates & Rolling Archive:** Stage 4 enforces Missing-Round Auto-Fail, Zero-Silent-Deletion Gate, and `WAR-ID` <-> `ACTIVE_PLAN.md §3` Sync Gate. Keep Layer 1 + Graveyard + latest 2 rounds inline and archive older round transcripts to `archive/war_room_rounds/round_{K}.md`.

---

## Project-Agnostic Phased `ACTIVE_PLAN.md` Structure

```markdown
# ACTIVE_PLAN — v{N}

## 0. End-Goal Traceability Matrix, 3-Ring Boundary Contract & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):** `EG-1..EG-K` + Observable 50x "Holy F*ck" Moments
- **3-Ring Deliverable Boundary Contract:** Ring 1 (Core), Ring 2 (Embedded Levers), Ring 3 (Hard Fence -> `later_suggestions/`)
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE, max 5 bullets):** 1-line parked entries only
- **Locked & Deliverable Areas + P0–P3 Rubric + Closed Truth Ledger**
- **Delta Ledger (`v{N-1}` -> `v{N}`):** Every new/upgraded/deleted step cites `Audit-Gap-ID`, `WAR-ID`/`TI-L{N}-*`, or `Research-ID`.

## 1. Load-Bearing Assumptions & Inversion Register
- `Assumption` | `What breaks if wrong` | `Empirical test / disproof check` | `Conclusion delta`

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)
### Phase 1: Discovery, Intelligence & Evidence Gathering (`ti_reference_ledger.md`, `eric_jordan_office.md`, `research_findings.md`)
### Phase 2: Architecture, Strategy & Deep Design
### Phase 3: Build, Execution & Production Craft (Ring 1 & Ring 2 Only — Direct GitHub MCP `push_files`)
### Phase 4: Independent Subagent Empirical Verification & Sequential 3-Auditor Gate

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger — Synced with `WAR-ID`s)
## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
```

---

## Streamlined 5-Stage / 9-Step Autonomous Execution Loop

- **Stage 1 (Steps 0, 2, 3):** Read `context/AUDIT_LOOP_PROTOCOL.md` in full -> run Coverage-Axis TI queries into `ti_reference_ledger.md` -> execute Round `{N}` 1-Hour Whole-Office Conference Critique & Two-Layer Upgrade in `eric_jordan_office.md` -> run parallel research into `research_findings.md`.
- **Stage 2 (Steps 1, 4):** Update `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v{N}`) in a single pass with 3-Ring Boundary Contract & Delta Ledger -> run read-only Subagent `+patch` Coverage Gate.
- **Stage 3 (Step 5):** Execute every Ring 1/2 step in `ACTIVE_PLAN.md` via direct GitHub MCP `push_files` -> pull & verify on Windows 11 (`TI Glm`).
- **Stage 4 (Step 6):** Independent read-only Subagent audits every `STEP-{N}.*`, `WAR-ID` <-> `ACTIVE_PLAN.md §3` sync, Zero-Silent-Deletion, and live proof -> appends PASS/FAIL table to `audit_log.md`.
- **Stage 5 (Steps 7, 8, 9):** Push locked SHA via GitHub MCP `push_files` -> pull cleanly on `TI Glm` -> dispatch the **Exact External Auditor Prompt** sequentially to Auditors 1 -> 2 -> 3 (`SubQ Savant 1.4 'Max'`) -> read full responses verbatim -> archive into `external_audit.md` + `audit_log.md` -> classify findings via Ring-3 Rejection Valve -> stop ONLY when all 3 auditors score `> 96` on every locked and deliverable area; otherwise loop immediately to `v{N+1}`.

---

## Exact External Auditor Prompt (Send Verbatim Every Loop — Never Alter)

> **Usage:** Replace only `<PUSHED_COMMIT_SHA>` and `<LOOP_NUMBER>`. Never summarize, praise, or defend your work.

```text
Audit Loop <LOOP_NUMBER> — Locked Commit SHA: <PUSHED_COMMIT_SHA>

1. Run `git pull` and verify that your checked-out repo SHA matches `<PUSHED_COMMIT_SHA>` character-for-character.
2. Read every in-scope project document and `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`) before starting the audit to deeply understand Bharat's every intention and end-goal. (Do not read any doc outside your intent scope.)
3. Read the deliverable(s), `ACTIVE_PLAN.md`, `ti_reference_ledger.md`, and `eric_jordan_office.md` in full. Auto-fail this loop if Line 1 of `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v{N}`) did not increment since the last loop.

From Verbatim prompts, deeply understand Bharat's intent and all that I'm saying, and think deeply: **What plan steps will help exceed Bharat's expectations by at least 50 times?** Go hard. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness, sophistication, and nuance of `ACTIVE_PLAN.md`. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness and quality of the final deliverable. Think of every single thing that Bharat wants this deliverable to achieve for him. Then think of the exact things the deliverable will need to contain in order for Bharat's end goals (there isn't just one, but multiple) to be realized by 50x. Thinking this will also help you think what exact steps need to be done in the next `ACTIVE_PLAN.md`.

The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x.
- Mandatory test: After seeing the deliverable, would Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"? If you don't think that, lay out what must be done in next steps.

AUDITOR ANTI-SCOPE-CREEP LOCK (3-RING DELIVERABLE BOUNDARY CONTRACT):
- Respect the 3-Ring Deliverable Boundary Contract in `ACTIVE_PLAN.md §0`: Ring 1 (Core Deliverable: Tweet Intelligence engine, Go binaries, cloud collectors, YouTube/LinkedIn/X/Bookmarks pipelines, SQLite + IVF16/FTS5 + 23 MCP tools, localhost UI, Windows tasks/backups) and Ring 2 (Embedded End-Goal Levers directly inside Ring 1) are the 50x DEPTH ZONE. Ring 3 (synthetic meta-gates in `scripts/agent_loop_check.py`, doc-header regex lint chases, decorative standalone narrative/proof doc expansions, or unrequested adjacent apps/SaaS/LLM-as-a-judge pipelines) is HARD-FENCED in `later_suggestions/`.
- You are STRICTLY FORBIDDEN from deducting points, failing the 50x test, or issuing next-plan steps for Ring-3 meta-machinery or adjacent deliverables once Ring 1 and Ring 2 are empirically verified.
- Conversely, you MUST deduct points under `Locked-1` and `Locked-2` if the Main Agent wastes compute on Ring-3 meta-machinery while real Ring 1 or Ring 2 product gaps remain open.

According to Bharat's directions, `ACTIVE_PLAN.md` must be at least 50 times more insanely comprehensive than Bharat would expect. Must be at least 50x deeper, non-surface-level than Bharat would expect. At least 50x more sophisticated & nuanced than Bharat would expect.

Think: would Bharat's expectations truly be exceeded 50x by the current plan and deliverable? If no, state all the exact next steps (strictly within Ring 1 & Ring 2) that would make it so.

A blocker is never a reason to skip something nor a reason to bump a score — if there is a blocker, find a way to do that same thing.

For `ACTIVE_PLAN.md` ideas or steps (within Ring 1 & Ring 2): do not feel constrained at all. Think of all that's ambitiously possible for Bharat's end-goals using the tools you and the main thread have: 'google searches', 'web page reader', 'sub-agents', 'remote browsers (multiple parallel subagents using multiple browsers if needed)', 'full-access t3 tools for desktop agent/agent swarms', and the 'tweet intelligence tools layer' — and be ambitious as fucking possible to be ambitious.

Rethink every one of your own previous load-bearing (for end-goals) assumptions, and `ACTIVE_PLAN.md`'s load-bearing assumptions in each area, to see whether you arrive at a delta in your conclusion; if yes, in your final response state what and how much your conclusion changed, if anything did.

MANDATORY TWO-STEP EXTERNAL AUDITOR TWEET INTELLIGENCE AUDIT (do AFTER reading context docs and BEFORE giving scores):
- **Step A (Verify Main-Agent Ledger Integrity):** Inspect `ti_reference_ledger.md`. Run `narrow(refs=[active_ledger_refs], question=...)` and call `pull()`/`read_source()` on the top 5–8 load-bearing `ACTIVE` ledger refs to verify that the Main Agent did NOT distort, cherry-pick, or misapply those verbatim principles in `eric_jordan_office.md` or `ACTIVE_PLAN.md`.
- **Step B (Net-New Blind-Spot Discovery):** Run net-new exclusion-filtered `search(offset/kind)` / `list_boxes` / `related_content` / `read_media` queries NOT already in `ti_reference_ledger.md` to uncover any high-confidence Ring 1/2 blind spots. Return any high-confidence blind-spot findings as `AUD-L<LOOP_NUMBER>-*` refs with exact Ref IDs and verbatim quotes (zero low/medium-confidence filler; if none pass the bar, explicitly state what axes were checked and why none qualified).

With this layer, dig context in order to think: "What would Jordan & Eric do if both of them were coordinating with each other and working as a team relentlessly for 24 hours solely for Bharat's end-goals & deliverable — those 2, along with a team of 4–5 more most relevant experts (for the Tweet Intelligence context layer)?" Audit whether `eric_jordan_office.md` genuinely satisfies the Two-Layer Evolutionary + 1-Hour Whole-Office Conference Critique standard.

Required Locked Areas & Scoring (0–100 per area):
- 1st locked area: "From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, and what every single one of his end goals actually are."
- 2nd locked area: `ACTIVE_PLAN` fidelity, comprehensiveness, ambition, gaps, low-reward plan steps that need to be either corrected/improved to trace better to Bharat's end goals or deleted/replaced, and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x.
- Plus every deliverable area derived from `BHARATS_VERBATIM_PROMPTS.md`.

For EVERY locked area and deliverable area, report:
1. Every concrete gap against Bharat's nuanced intentions (empirical evidence required; strictly Ring 1 & Ring 2).
2. Honest score `0–100` with empirical evidence and reasoning.
3. Every exact plan steps and phase adjustment / added next steps/phases required to push that area to `100` and exceed Bharat's expectations by `50x`.
```

---

## Repo-Specific Engineering Invariants (`Tweet Intelligence` — `D-119` / `D-125` / `D-126` / `D-127` / `D-133` / `D-135` / `D-137` / `D-138`)

- **3-Way Single-SHA Lock (`D-119`):** VM, GitHub `origin/master`, and Windows 11 laptop must match the exact 40-char commit SHA with clean `git status` and fresh `vcs.modified=false` Go binaries (`bin/`).
- **Direct GitHub-MCP Authoring (`D-133`):** Neon authors & pushes 100% of code and `.md` edits directly via GitHub MCP `push_files`; T3 is a Windows-only pull/build/verify runner.
- **Empirical Live Verification Only (`D-137`):** Zero code-only audits. Verify live loopback HTTP (`:3010`/`:3011`), Streamable HTTP `POST /mcp`, stdio `ti-mcp.exe` (`< 24 MiB` `D-125`), SQLite `quick_check`/FK, `\TweetIntel*` hidden tasks, `\CdpShareSupervisor` (`127.0.0.1:9333`), and live cloud collector runs.
- **Lean Context (`D-135`):** Never feed out-of-scope logs or scratch docs to auditors.
- **Global Helium Ban & Routing (`D-136`/`D-137`/`D-138`):** Helium banned across all execution, reasoning, and auditing; `SubQ Savant 1.4 'Max'` primary for auditing/reasoning.
- **Zero Raw Secrets:** Never print cookie values, `auth_token`, `ct0`, `twid`, or API keys to stdout, logs, or docs.
