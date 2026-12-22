(LOCKED FILE: This file Cannot be edited without Bharat's explicit approval)

# Master Autonomous Tasks & Audit Loop Protocol

**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat)
**Scope:** Global Project-Agnostic Tasks Protocol (`workflows/tasks_protocol`)
Primary Auditor: sub_q_savant@maxeffort (never use helium)

## Core Goal & Stop Condition
- **Goal:** Go hard. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness and quality of the deliverable.
- **End-Goals Over Deliverable (Inside Scope):** The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x — **relentlessly INSIDE Ring 1 & Ring 2 (never by diverting compute to Ring 3 adjacent deliverables)**.
- **Stop Condition:** Auditor scores `>98.9` (out of `0.0` to `100.0`) on every deliverable area (and every locked area). Keep looping autonomously until this stop condition is met. Do not stop early.

## Project-Agnostic 3-Ring Deliverable Boundary Contract (Scope Fence — Mandatory Across All Projects)
> 50x ambition is an invitation to go relentlessly deep **inside** the scope of Bharat's requested deliverable(s) and stated/inferred end goals — NEVER an invitation to invent separate deliverables for adjacent or downstream business stages Bharat did not ask for.
- **Ring 1 — Core Requested Deliverable(s) & Direct Craft (50x DEPTH ZONE):** The exact artifact(s) Bharat asked for and every data, engineering, copy, research, and verification step required to make those exact artifact(s) world-class.
- **Ring 2 — Stated & Inferred End-Goal Levers *Embedded Inside* Ring 1 (50x DEPTH ZONE):** Every research angle, filter, signal, nuance, or optimization that makes *this specific deliverable* achieve Bharat's stated and inferred end goals at 50x — **strictly insofar as it upgrades Ring 1 itself**.
- **Ring 3 — Adjacent End-Goal Deliverables (HARD FENCE — DO NOT PLAN, DO NOT BUILD, DO NOT SCORE-PENALIZE):** Any *separate* deliverable, standalone interactive software app, commercial/pricing model redesign, or downstream lifecycle/operational asset (e.g., legal encyclopedias, post-sale contracts, fulfillment SOPs, CRM web apps) serving an adjacent stage of Bharat's business that he did not ask this project to produce.
- **Format / Surface Lock (Blocks Trojan-Horse Ring-2 Laundering):** An agent may NOT launder a Ring-3 deliverable by claiming it "helps Bharat view or use Ring 1 faster." If Ring 1 is a data, document, or copy deliverable, building a standalone interactive software app, commercial model redesign, or post-sale operational kit is **automatically Ring 3** unless Bharat explicitly requested that format.
- **Grey-Zone Tie-Breaker:** A supporting micro-asset is **Ring 2 (ALLOWED)** only if it is directly embedded inside or consumed by Ring 1 to make Ring 1 immediately actionable for the stated end goal; the moment it becomes a standalone product or serves a post-deliverable business stage, it is **Ring 3 (BANNED)**.
- **Adjacent Idea Parking Lot (Zero Fear of Exploring, Zero Wasted Execution):** Both `eric_jordan_room.md` and `ACTIVE_PLAN.md` may include a capped **5-bullet `Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE)`** (strictly 1 line each: `Idea | Cited TI-Ref | Why Ring 3 | Optional Next-Project Pitch`). Agents stay fearless exploring ideas while spending **0% of execution compute** building Ring 3 unless Bharat explicitly promotes an item. Any previously built Ring 3 files MUST be moved out of active deliverables into `later_suggestions/`.
- **Main-Agent Loop-Start Ring-3 Rejection Valve:** When ingesting `external_audit.md`, the Main Agent classifies every incoming `P{N}-*` step as Ring 1/2 vs. Ring 3. Any auditor-demanded Ring 3 item is **never executed** — it is shunted to the Parking Lot with a 1-line citation to the Boundary Contract.
- **Qualitative Verification Infra Rule:** Meta/verification tooling (`verify_repo.py`, schemas) is only added when directly required to catch a real Ring 1/2 failure mode — never as standalone engineering busywork while Ring 1/2 gaps remain open.

## Non-Negotiable Anti-Cheating, Ownership & Blocker Rules
- **No Shortcuts:** Inside a loop, updating the deliverable without doing the work, or skipping a step / doing any shortcut at all, is cheating/failure (and we don't want that).
- **Blocker Invariant:** A blocker is never a reason to skip something nor a reason to bump a score. If you hit a blocker, find a way to do that same thing.
- **Unconstrained Tool Ambition (Inside Ring 1 & Ring 2):** For `ACTIVE_PLAN.md` ideas or steps inside Ring 1 & Ring 2, do not feel constrained at all. Think of all that is ambitiously possible for Bharat's end-goals using every tool you and the main thread have (`has` full access to): `'google searches'`, `'web page reader'`, `'sub-agents'`, `'remote browsers'` (multiple parallel subagents using multiple browsers if needed), `'full-access t3 tools for desktop agent/agent swarms'`, and the `'tweet intelligence tools layer'` — and be ambitious as fucking possible to be ambitious.
- **Mandatory Full Protocol Read:** At the start of every loop, the Orchestrator is required to read the exact audit protocol (`workflows/tasks_protocol` and any project-specific audit protocol file if present) in full before taking any step.
- **Single-Writer Plan Ownership + Subagent `+patch` Gate:** The main agent remains the sole writer of `ACTIVE_PLAN.md` (preserving auditor independence for Locked Area 2 and preventing git conflicts), while an independent read-only subagent audits `ACTIVE_PLAN.md` against `external_audit.md`, `eric_jordan_room.md`, `ti_reference_ledger.md`, and `research_findings.md` and emits a mandatory `+patch` for anything missed, softened, or drifting into Ring 3.
- **Unchanged Auditor Prompt:** The prompt sent to the External Auditor must be the exact same prompt every time (see **Exact External Auditor Prompt** below).

## The Two Permanently Locked Areas (Included on Every Loop)
1. **Locked Area 1 — Intent, Scope Fence & End-Goals Fidelity:** *"From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, what every single one of his end goals actually are, and whether the Deliverable Boundary Contract (Ring 1/2 vs. Ring 3) is strictly honored."*
2. **Locked Area 2 — `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability:** *`ACTIVE_PLAN` fidelity, comprehensiveness, 50x Ring 1/2 ambition, gaps, low-reward or Ring-3 drift steps that need to be corrected/improved or pruned, and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x inside scope.*
*(On Loop 1, list all initial deliverable areas derived from `BHARATS_VERBATIM_PROMPTS.md` alongside these 2 locked areas.)*

## Separate Append-Only Reference Ledger (`ti_reference_ledger.md` — Mandatory for All GTM Projects)
> NEVER keep the reference table inside `eric_jordan_room.md` where rewrites silently delete established refs. `ti_reference_ledger.md` is a permanent, **append-only** verified reference bank. Existing rows are NEVER deleted (only status-tagged `SUPERSEDED` or `REJECTED` with reason). Agents reading the ledger filter by `STATUS = ACTIVE`.

```markdown
# Tweet Intelligence Reference Ledger (Append-Only)

## Part A: 1-Line Deduplication Index (Check Before Pulling — Never Re-Pull Active Refs)
| Ledger ID | Exact Ref ID | Kind | Author | Core Concept Tag | Status (`ACTIVE`/`SUPERSEDED`/`REJECTED`) |
|---|---|---|---|---|---|

## Part B: Round {N} Appended Verbatim Extracts (Net-New Only)
| Ledger ID | Discovery Tool + Query/Filter | Verbatim Tool Receipt (`pull`/`read_source`/`read_media` + Exact Short Verbatim Quote) | Mapped Deliverable Component & `EG-#` | Confidence |
|---|---|---|---|---|
```

### Multi-Modal Deep Digging Rules (Grounded in Tweet Intelligence MCP — Zero Artificial Ref-Count Quotas)
1. **Hard Ban on Summary-Only Citations:** Never append or cite a ref from `search()`, `research()`, `playbook_synthesis()`, or `compare_experts()` AI summaries alone. Every `ACTIVE` ledger row MUST carry a verbatim quote receipt from `pull(budget=20000..30000)`, `read_source(ref=..., cursor=...)`, or `read_media(ref=...)`.
2. **Coverage-Axis Completion (Every Round Must Dig Net-New Unexplored Axes):**
   - **Curated & Freshness Axis (Loop 1 / New Posts):** `pinned_playbooks`, `search(bookmarked_only=true)`, `weekly_pulse`, `whats_new`, `daily_brief`, `trending_topics`.
   - **Kind & Pagination Axis:** Sweep `search(kind="article"|"youtube"|"linkedin"|"tweet", offset=...)` across active Ring 1/2 sub-problems. If `WEAK COVERAGE (sem < 0.55)`, reword without jargon, pivot to `author=` / `expert_dossier`, or log `ARCHIVE_GAP` and switch to primary web research instead of looping dead queries.
   - **Deep-Format Axis:** Call `list_boxes(video_id=...)` on relevant videos and pull exact `@box:bN` refs; call `read_media(ref=...)` on chart/template visuals; use `hook_bank` / `campaign_diagnose` when copy or campaign diagnostics apply.
   - **Snowballing Axis:** Run `related_content(ref=...)` on the top 2–3 highest-leverage `ACTIVE` ledger refs to uncover net-new adjacent tactics.
3. **Dual Anti-Duplication Gate:** Reject both **exact `Ref ID` duplicates** AND **semantic/cross-kind duplicates** (e.g., logging a tweet, its thread, and a YouTube box repeating the identical tactic as 3 "new" refs).
4. **Explicit Saturation Exit Valve:** A sub-problem may be marked `SATURATED` only after showing `search(offset=...)` + `related_content` returned zero net-new high-confidence refs.

## Project-Agnostic Two-Layer Upgrade-in-Place 24-Hour GTM Office Simulation (`eric_jordan_room.md` — Mandatory for All GTM Projects)
> **ZERO-UPROOT LAW:** NEVER wipe or rewrite `eric_jordan_room.md` from scratch on a new loop. Preserve and expand established high-confidence decisions, vivid dialogues, distinct expert perspectives, and room actions. Scale organically 3x–10x in depth and sophistication based on the deliverable's real complexity (zero hardcoded character minimums) via **Deliverable-Component Decomposition**, **5-Slot Room Decision Cards**, and **Dynamic Competing-KPI Specialist Rooms (4–8 Rooms)**.
> **LOCKED SIMULATION PATTERNS (IMMUTABLE — NEVER REMOVE):** (a) Executive Command Room live debate between Jordan & Eric, (b) named Specialist Rooms operating in their own documented frameworks/voices, (c) chronological multi-block execution & cross-room handoffs, and (d) Block 5 end-buyer red-penning.

```markdown
# 24-Hour GTM War-Room Office Simulation — Living Evolutionary Ledger (Current: Loop {N})

## Layer 1: Living Canonical Blueprint — Active Decisions, Scenarios & Next Steps (ZERO-UPROOT)
*(Permanent register of high-confidence decisions, scenarios, and next-step specs. Every entry has an immutable `WAR-##` ID. `KEEP & EXPAND` entries are strictly append-only in body — never silently thinned or deleted. Any text removal requires an explicit `ADJUST`, `CHANGE`, or `REMOVE / PURGE` row in Layer 2.)*
- `WAR-ID` | `Deliverable Component` | `Originating Room` | `Cited Ledger IDs (TI-L*-*)` | `Established Loop` | `Last Expanded Loop` | `Active Decision / Scenario / Exact Next-Step Spec` | `Status (ACTIVE)`

## Layer 1B: Purged Graveyard (1-Line Memory — Never Resurrect)
- `WAR-ID / Step-ID` | `Purged Loop` | `Why Low-Confidence / Disproven / Ring-3` | `Cited Ref / Evidence`

## Layer 2: Round {N} — Static 1-Hour Whole-Office Conference Critique & Upgrade
*(MANDATORY EVERY LOOP — auto-fail if `## Round {N}` is missing! Keep latest 2 rounds inline; archive older round transcripts to `archive/war_room_rounds/round_{K}.md`.)*

### A. Static 1-Hour Executive Conference Critique (Jordan & Eric + Whole Office)
*Prompt answered verbatim every round: "What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited `[TI-L*-*]` refs."*
- **Top Criticisms of Current `ACTIVE_PLAN.md` (with cited `[TI-L*-*]`):** ...
- **Top Criticisms of Current Deliverable(s) (with cited `[TI-L*-*]`):** ...
- **Sacred-Cow Stress-Test (Mandatory):** Re-attack at least 2 previously `KEEP`-status `WAR-ID`s against net-new Round {N} refs/empirical results.

### B. 4-Bucket Evolutionary Disposition Table (Drives Layer 1 + `ACTIVE_PLAN.md` Sync)
| Disposition | Target (`WAR-ID` / Scenario / Plan Step) | Cited `[TI-L*-*]` / Empirical Proof | Exact Action (Preserve & Expand / Adjust / Change / Purge) |
|---|---|---|---|
| **KEEP & EXPAND** | ... | ... | *(Preserve verbatim; append new deepening)* |
| **ADJUST** | ... | ... | *(Surgical parameter/threshold tweak)* |
| **CHANGE** | ... | ... | *(Replaced by stronger evidence)* |
| **REMOVE / PURGE** | ... | ... | *(Excised -> Purged Graveyard + `ACTIVE_PLAN §3`)* |

### C. Live 24-Hour Chronological Upgrade Simulation (Deliverable-Component Focused, 4–8 Competing-KPI Rooms)
- **Office Floorplan & Competing KPIs:**
  - **Executive Command Room:** Jordan Crawford & Eric Nowoslawski (own Ring 1/2 end-goal fidelity, resolve room conflicts, red-pen every output).
  - **Specialist Execution Rooms (4–8 Rooms scaled to deliverable components, each with an explicit competing KPI — e.g., Recall vs. Precision vs. Signal Density vs. Deliverability):** Room A .. Room H.
- **Blocks 1–6 (Hours 00:00–24:00):** Vivid live dialogues, room actions, and cross-room conflict resolution focused on closing Round {N} criticisms and integrating net-new `ti_reference_ledger.md` pulls (not repeating solved prior-loop basics).
- **Mandatory 5-Slot Room Decision Card (Required at the bottom of every Specialist Room block — no dialogue claim counts unless it resolves here or in the Parking Lot):**
  1. `[TI-L{N}-{seq}]` Verbatim principle/quote
  2. `Deliverable Component` Exact Ring 1/2 component upgraded
  3. `Failure Mode / Inversion` What breaks if done naively
  4. `Decision Rule / Threshold` Concrete cutoff tagged `[SOURCE-BACKED]` or `[HEURISTIC — NEEDS EMPIRICAL TEST]`
  5. `Exact Plan / Artifact Spec` Concrete action handed to `ACTIVE_PLAN.md`

### D. Office-to-Plan Handoff Ledger & Adjacent Idea Parking Lot
- **Handoff Ledger (Ring 1 & Ring 2 ONLY):** `Office-ID` | `WAR-ID` | `Originating Room` | `Ledger ID` | `Target EG-#` | `Concrete Action / Research Job / Plan Delta` | `Objective Pass/Fail Proof`
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE, max 5 lines):** `Idea | Cited TI-Ref | Why Ring 3 | Optional Next-Project Pitch`
```

## Project-Agnostic Phased `ACTIVE_PLAN.md` Structure (Generalizes Across 1,000s of Projects)
> The plan is the last piece of the puzzle. It must look like a true phased execution blueprint — with exact phases and detailed sub-phases (including research steps) that trace directly to all of Bharat's end goals inside Ring 1 & Ring 2 — never repeated junk from the audit loop and never Ring 3 adjacent deliverables.

```markdown
# ACTIVE_PLAN — v{N}

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **3-Ring Deliverable Boundary Contract (Locked from `BHARATS_VERBATIM_PROMPTS.md`):**
  - **Ring 1 (Core Deliverable & Direct Craft — 50x Zone):** [...]
  - **Ring 2 (Embedded End-Goal Levers Inside Ring 1 — 50x Zone):** [...]
  - **Ring 3 (Adjacent Deliverables — HARD FENCE / DO NOT BUILD):** [...]
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1`: [Exact real-world outcome Bharat wants achieved — not just the file/artifact]
  - `EG-2`: [...]
  - **50x "Holy F*ck" Bar (Strictly Ring 1 & Ring 2):** [What makes Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"]
- **Locked & Deliverable Areas:** `Locked-1 (Intent, Scope Fence & End-Goals)`, `Locked-2 (ACTIVE_PLAN Fidelity, Scope Discipline & 50x Ambition)`, plus `[Deliverable Area 1..K]`.
- **Delta Ledger (`v{N-1}` -> `v{N}` — Anti-Rubber-Stamping Proof):**
  - Every new/upgraded/deleted step MUST cite its source (`Audit-Gap-ID`, `Office-ID` / `WAR-ID`, or `Research-ID`) and tag `[Ring 1]` or `[Ring 2]` (zero `[Ring 3]`). Zero repeated filler.
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE, max 5 lines):** Any auditor-demanded or office-surfaced Ring 3 items shunted here with 1-line note.

## 1. Load-Bearing Assumptions & Inversion Register
- List every load-bearing assumption (both yours and the plan's) per area:
  - `Assumption` | `What breaks if wrong` | `Empirical test / disproof check` | `Conclusion delta`

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)
*(Open-ended by domain — add/rename phases and sub-phases freely for any project type. Every atomic step MUST include: `[EG-#]` tag, `[Ring 1|2]` tag, concrete tool/method, and objective empirical proof of completion.)*

### Phase 1: Discovery, Intelligence & Evidence Gathering
- **Sub-Phase 1.1 — Append-Only Tweet Intelligence Digging (`ti_reference_ledger.md`) & Upgrade-in-Place War Room (`eric_jordan_room.md`):**
  - Net-new multi-modal TI pulls appended to `ti_reference_ledger.md` + Static 1-Hour Conference Critique + 4-Bucket Upgrade of `eric_jordan_room.md` (zero uproot, mandatory `## Round {N}`).
- **Sub-Phase 1.2 — Parallel External Research (`research_findings.md`):**
  - `N` parallel subagents (`google searches`, `page reader tool`, `remote browsers`, `full-access t3 tools`) covering every open Ring 1/2 question, primary source, benchmark, and edge case.

### Phase 2: Architecture, Strategy & Deep Design
- **Sub-Phase 2.1 — End-Goal-First Structural Blueprint (Ring 1 & Ring 2):**
  - Exact design of what the deliverable must look like and every component/artifact it must contain so all `EG-#` outcomes are realized 50x.
- **Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening:**
  - Deep nuance, failure modes, tradeoffs, decision thresholds, and domain-specific sophistication that eliminate generic/surface-level output.

### Phase 3: Build, Execution & Production Craft
- **Sub-Phase 3.1..3.K — Core Workstreams (Open-Ended by Project Domain):**
  - Concrete, unambiguous execution steps for every new change in `v{N}`.
  - Blocker alternate paths (a blocker is never a reason to skip — specify how to achieve the same thing).

### Phase 4: Independent Subagent Empirical Verification
- **Sub-Phase 4.1 — Deliverable vs. `ACTIVE_PLAN` Subagent Audit:**
  - Independent subagent checks every step in `v{N}` against actual deliverable files / live runtime, verifies `eric_jordan_room.md` `## Round {N}` freshness, zero silent `WAR-ID` deletions, `WAR-ID` ↔ `ACTIVE_PLAN` sync, and zero Ring-3 drift, writes an empirical step-by-step PASS/FAIL proof table into `audit_log.md`, and forces corrections before commit.

## 3. Pruned / Replaced Low-Reward & Ring-3 Steps (Anti-Junk Ledger)
- Explicitly record every low-reward, superseded, or Ring-3 step deleted/parked this loop and why (synced 1:1 with `eric_jordan_room.md` `CHANGE` / `REMOVE / PURGE`).

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- Exact Ring 1/2 files/artifacts to create or edit, version header `# {Deliverable_Name} — v{N}`, and hard verification commands/evidence per area.
```

## Streamlined 5-Stage / 9-Step Autonomous Execution Loop
- **Stage 1 — Pre-Loop Gate & Parallel Intelligence + Research (Steps 0, 2, 3):**
  - **Step 0:** Read exact audit protocol in full before starting. Triage incoming `external_audit.md` `P{N}-*` items via the **Ring-3 Rejection Valve** (shunt Ring 3 to Parking Lot; keep 100% of Ring 1/2).
  - **Step 2 (Append-Only TI Ledger `ti_reference_ledger.md` & Upgrade-in-Place War Room `eric_jordan_room.md`) (exception: skip only if deliverable not related to GTM, otherwise mandatory):** First check `ti_reference_ledger.md` Part A, execute net-new multi-modal Tweet Intelligence MCP digging with verbatim `pull`/`read_source`/`read_media` receipts, and append net-new refs under `## Part B: Round {N}` (zero deletion of old refs). Then upgrade `eric_jordan_room.md` in place (ZERO uproot): run the Static 1-Hour Whole-Office Conference Critique of BOTH `ACTIVE_PLAN.md` and the current deliverable(s), output the 4-Bucket Disposition Table (`KEEP & EXPAND` / `ADJUST` / `CHANGE` / `REMOVE / PURGE`), run the 24-hour upgrade simulation with 5-Slot Room Decision Cards across 4–8 competing-KPI rooms, and update Layer 1 in place.
  - **Step 3 (Parallel Research — `research_findings.md`):** Execute all Ring 1/2 research jobs suggested in `external_audit.md`, `eric_jordan_room.md`, and `ACTIVE_PLAN.md` using `'google searches'`, `'page reader tool'`, `'remote browser'`, and full-access T3 tools. Use `N` parallel subagents for `N > 1` jobs. Put all findings into `research_findings.md` with a mandatory `Research Job Manifest` (`Job ID | Origin | Subagent/Tool | Exact URLs Read | Actionable Findings`).
- **Stage 2 — Single-Pass `ACTIVE_PLAN.md` Upgrade + Subagent `+patch` Gate (Steps 1, 4):**
  - **Step 1:** Maintain one stable `ACTIVE_PLAN.md`, Line 1 `# ACTIVE_PLAN — v{N}`, 50x insanely comprehensive/deeper/sophisticated/nuanced inside Ring 1 & Ring 2, using the Project-Agnostic Phased Structure (with mandatory `## 0` Boundary Contract + Delta Ledger). Sync every `eric_jordan_room.md` `CHANGE`/`PURGE` into `§3`.
  - **Step 4:** Verify zero-truncation full reads of `external_audit.md`, `ti_reference_ledger.md`, `eric_jordan_room.md`, and `research_findings.md`. Invoke a lightweight read-only subagent to check whether `ACTIVE_PLAN.md` fully captures every required Ring 1/2 next step/phase (and rejects Ring 3 drift) and return `COVERAGE_OK` or a mandatory `+patch`; apply any `+patch` before Stage 3.
- **Stage 3 — Execute `ACTIVE_PLAN.md` (Step 5):** Execute thoroughly; when looping, execute every single new Ring 1/2 change added in the latest `ACTIVE_PLAN.md` update to make or edit deliverable(s).
- **Stage 4 — Independent Subagent Deliverable Verification & Version Bump (Step 6):** Subagent checks deliverable file(s) for gaps and verifies whether the latest `ACTIVE_PLAN.md` was fully and correctly executed — INCLUDING `## Round {N}` existence in `eric_jordan_room.md`, zero silent `WAR-ID` deletions, `ti_reference_ledger.md` append-only integrity, `WAR-ID` ↔ `ACTIVE_PLAN` sync, and zero Ring-3 creep — writing an empirical step-by-step verification table (`Plan Step ID | Status: PASS/FAIL | Exact file:line or live runtime proof`) into `audit_log.md`. If gaps exist, execute fixes to correct/close them. Create/edit deliverable(s) and increment `# {Deliverable_Name} — v{N}`.
- **Stage 5 — Git Push, External Auditor Audit, Verbatim Capture, Logging & Loop (Steps 7, 8, 9):**
  - **Step 7:** Push entire project dir to `main` via GitHub MCP and record exact SHA. Using T3, send the **Exact External Auditor Prompt** below (neutral — no summarizing, praising, or defending) to the External Auditor (`High` / `max` effort): `git pull` & verify exact SHA; read every in-scope project doc + `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`); read deliverables + `ACTIVE_PLAN.md` + `ti_reference_ledger.md` + `eric_jordan_room.md` (auto-fail if Line 1 of `ACTIVE_PLAN.md` did not increment, if `## Round {N}` is missing from `eric_jordan_room.md`, or if `ACTIVE` `WAR-ID`s were silently deleted); execute the Two-Step Tweet Intelligence Audit; report every Ring 1/2 gap, score `0.0–100.0` with empirical evidence/reasoning, and list every exact Ring 1/2 plan steps and phase adjustment / added next steps/phases for 100.0 & 50x. Read the External Auditor's entire response word-for-word without skimming and put it verbatim into `external_audit.md` (`external-audit.md`) with header `# External Audit — Loop {N} — SHA {SHA}`.
  - **Step 8 (`audit_log.md`):** Log exact loop number (`Loop {N}`), `ACTIVE_PLAN.md` version (`v{N}`), SHA, exact auditor scores, empirical evidence, reasons, and exact suggestions for every locked & deliverable area.
  - **Step 9:** If any area scored `<= 98.9`, loop back to Step 1 immediately, update `ACTIVE_PLAN.md` based on the full content of `external_audit.md`, `ti_reference_ledger.md`, `eric_jordan_room.md`, and `research_findings.md`, increment Line 1 to `# ACTIVE_PLAN — v{N+1}`, and execute every step through Step 8 again.

## Exact External Auditor Prompt (Send Verbatim Every Loop — Never Alter)
```text
Audit Loop <LOOP_NUMBER> — Locked Commit SHA: <PUSHED_COMMIT_SHA>

1. Run `git pull` and verify that your checked-out repo SHA matches `<PUSHED_COMMIT_SHA>` character-for-character.
2. Read every in-scope project document and `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`) before starting the audit to deeply understand Bharat's every intention, Deliverable Boundary Contract (Ring 1/2 vs. Ring 3), and end-goal. (Do not read any doc outside your intent scope.)
3. Read the deliverable(s), `ACTIVE_PLAN.md`, `ti_reference_ledger.md`, and `eric_jordan_room.md` in full. Auto-fail this loop if: (a) Line 1 of `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v{N}`) did not increment since the last loop, (b) `## Round <LOOP_NUMBER>` is missing from `eric_jordan_room.md`, or (c) previously `ACTIVE` `WAR-ID`s or `ti_reference_ledger.md` rows were silently deleted instead of upgraded/tagged.

MANDATORY SCOPE-FENCE & ANTI-SCOPE-CREEP LAW (NON-NEGOTIABLE):
- 50x ambition is an invitation to go relentlessly deep INSIDE Ring 1 (Bharat's exact requested deliverable(s) and direct craft) and Ring 2 (the stated and inferred end-goal levers embedded INSIDE Ring 1) — NEVER an invitation to invent Ring 3 deliverables for adjacent or downstream business stages Bharat did not ask for (such as unrequested standalone software apps/dashboards, agency pricing/business-model redesigns, post-sale legal/contract/onboarding/fulfillment kits, or meta-machinery busywork).
- You are strictly FORBIDDEN from deducting score points, failing the 50x test, or issuing next-plan steps for Ring 3 adjacent deliverables. Once Ring 1/2 are verified, NEVER invent Ring 3 tasks just to keep a score below `98.9`.
- Conversely, if the Main Agent wastes compute building Ring 3 adjacent deliverables while Ring 1/2 gaps remain open, DEDUCT points under `Locked-1` and `Locked-2` for scope drift and mandate parking them into `later_suggestions/`.
- On Loop 1 (and whenever Bharat adds a prompt), audit the Deliverable Boundary Contract itself against `BHARATS_VERBATIM_PROMPTS.md` so Ring 1/2 is neither under-scoped nor bloated with Ring 3.

From Verbatim prompts, deeply understand Bharat's intent and all that I'm saying, and think deeply: **What Ring 1 & Ring 2 plan steps will help exceed Bharat's expectations by at least 50 times?** Go hard. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness, sophistication, and nuance of `ACTIVE_PLAN.md`. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness and quality of the final deliverable. Think of every single thing that Bharat wants THIS deliverable to achieve for him. Then think of the exact things THIS deliverable will need to contain in order for Bharat's end goals (there isn't just one, but multiple) to be realized by 50x. Thinking this will also help you think what exact steps need to be done in the next `ACTIVE_PLAN.md`.

The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x — strictly inside Ring 1 & Ring 2.
- Mandatory test: After seeing the deliverable, would Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"? If you don't think that, lay out what must be done in next steps inside Ring 1 & Ring 2.

According to Bharat's directions, `ACTIVE_PLAN.md` must be at least 50 times more insanely comprehensive than Bharat would expect. Must be at least 50x deeper, non-surface-level than Bharat would expect. At least 50x more sophisticated & nuanced than Bharat would expect. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness of `ACTIVE_PLAN.md` — that will lead to Bharat's expectation being exceeded by at least 50x when it comes to the thoroughness and quality of the deliverable.

Think: would Bharat's expectations truly be exceeded 50x by the current plan and deliverable? If no, state all the exact Ring 1 & Ring 2 next steps that would make it so.

A blocker is never a reason to skip something nor a reason to bump a score — if there is a blocker, find a way to do that same thing.

For `ACTIVE_PLAN.md` ideas or steps (inside Ring 1 & Ring 2): do not feel constrained at all. Think of all that's ambitiously possible for Bharat's end-goals using the tools you and the main thread have: 'google searches', 'web page reader', 'sub-agents', 'remote browsers (multiple parallel subagents using multiple browsers if needed)', 'full-access t3 tools for desktop agent/agent swarms', and the 'tweet intelligence tools layer' — and be ambitious as fucking possible to be ambitious.

Rethink every one of your own previous load-bearing (for end-goals) assumptions, and `ACTIVE_PLAN.md`'s load-bearing assumptions in each area, to see whether you arrive at a delta in your conclusion; if yes, in your final response state what and how much your conclusion changed, if anything did.

Required `ACTIVE_PLAN.md` Structure (Exact Reference Schema Used by the Main Agent):
---
# ACTIVE_PLAN — v{N}

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **3-Ring Deliverable Boundary Contract:** Ring 1 (Core Deliverable), Ring 2 (Embedded End-Goal Levers), Ring 3 (Hard Fence / Do Not Build).
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):** `EG-1..EG-K` + **50x "Holy F*ck" Bar (Ring 1 & Ring 2)**.
- **Locked & Deliverable Areas:** `Locked-1`, `Locked-2`, plus `[Deliverable Area 1..K]`.
- **Delta Ledger (`v{N-1}` -> `v{N}` — Anti-Rubber-Stamping Proof):** Cites `Audit-Gap-ID`, `Office-ID`/`WAR-ID`, or `Research-ID` + `[Ring 1|2]` tag. Zero `[Ring 3]`.
- **Adjacent Idea Parking Lot (Ring 3 — DO NOT EXECUTE, max 5 lines).**

## 1. Load-Bearing Assumptions & Inversion Register
- `Assumption` | `What breaks if wrong` | `Empirical test / disproof check` | `Conclusion delta`

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)
- Phase 1: Sub-Phase 1.1 (`ti_reference_ledger.md` append-only + `eric_jordan_room.md` upgrade-in-place), Sub-Phase 1.2 (`research_findings.md` parallel subagents).
- Phase 2: Sub-Phase 2.1 (End-Goal-First Structural Blueprint), Sub-Phase 2.2 (Anti-Surface-Level & Edge-Case Hardening).
- Phase 3: Sub-Phase 3.1..3.K (Core Ring 1/2 Workstreams + blocker alternate paths).
- Phase 4: Sub-Phase 4.1 (Independent Subagent Empirical Verification into `audit_log.md`).

## 3. Pruned / Replaced Low-Reward & Ring-3 Steps (Anti-Junk Ledger)
## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
---

Research and Idea Layer — MANDATORY TWO-STEP TWEET INTELLIGENCE AUDIT (do AFTER reading context docs and BEFORE giving scores; exception: skip only if deliverable is not related to GTM):
- **Step A (Verbatim Audit of Existing Ledger Refs):** Read `ti_reference_ledger.md` Part A, run `narrow(refs=[active_ledger_refs], question=...)` locally to identify the top 5–8 load-bearing refs behind the current plan/deliverable, and call `pull(budget=20000..30000)` / `read_source()` on those exact Ref IDs to verify verbatim that the Main Agent did not distort, cherry-pick, or misapply them.
- **Step B (Net-New Blind-Spot Digging — Excluding Existing Ledger Ref IDs):** Do NOT stop at one `research()` call or 3 refs. Run net-new multi-modal queries (`search` with `offset` and `kind="article"|"youtube"|"linkedin"|"tweet"`, `bookmarked_only=true`, `list_boxes(video_id=...)` -> `@box:bN`, `related_content(ref=...)`, `read_media(ref=...)`, `weekly_pulse`/`whats_new`) **excluding every Ref ID already in `ti_reference_ledger.md`** to uncover high-confidence Ring 1/2 tactics, failure modes, or counter-evidence the Main Agent missed. Pull verbatim text via `pull()`/`read_source()` (never cite summaries alone) and return net-new high-confidence refs as `AUD-L<LOOP_NUMBER>-*` so the Main Agent appends them on the next round. Only recommend something if it traces directly to Ring 1/2 end goals and is high confidence (zero low/medium-confidence filler).

With this layer, run the **Static 1-Hour Whole-Office Conference Critique**:
"What would Eric and Jordan criticize about both the current `ACTIVE_PLAN.md` and the current deliverable(s) after seeing both and discussing with each other after a deep 1-hour conference in their whole office? State every top criticism for BOTH documents separately with cited refs. Then lay out in detail what they would KEEP & EXPAND, what exact things they would ADJUST, where exact things they would CHANGE, and what low-confidence/wrong/Ring-3 items they would REMOVE / PURGE — plus what their 24-hour team (Jordan, Eric + 4–8 specialist rooms) would execute in phases/sub-phases strictly inside Ring 1 & Ring 2."

Required Locked Areas & Scoring (0.0–100.0 per area):
- 1st locked area: "From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, what every single one of his end goals actually are, and strict adherence to the Ring 1/2 vs. Ring 3 Deliverable Boundary Contract."
- 2nd locked area: `ACTIVE_PLAN` fidelity, comprehensiveness, Ring 1/2 50x ambition, gaps, low-reward or Ring-3 drift steps to fix/prune, and every Ring 1/2 plan upgrade required to exceed Bharat's expectations by at least 50x.
- Plus every deliverable area derived from `BHARATS_VERBATIM_PROMPTS.md`.

For EVERY locked area and deliverable area, report:
1. Every concrete Ring 1/2 gap against Bharat's nuanced intentions (empirical evidence required) — plus flag any Ring 3 scope-creep violations.
2. Honest score `0.0–100.0` with empirical evidence and reasoning.
3. Every exact Ring 1/2 plan step and phase adjustment / added next steps/phases required to push that area to `100.0` and exceed Bharat's expectations by `50x`.
```
