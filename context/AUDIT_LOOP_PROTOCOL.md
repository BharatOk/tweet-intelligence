(LOCKED FILE: This file Cannot be edited without Bharat's explicit approval)
# AUDIT_LOOP_PROTOCOL
**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat). **Scope:** Global (`workflows/tasks_protocol`, GTM/non-GTM, simple–80x). Auditor: T3 Helium at High Effort.

<Restricted-Area-1>
## Core Goal & Stop Condition
- **Goal:** Go hard. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness and quality of the deliverable.
- **End-Goals Over Deliverable (Inside Scope):** The deliverable itself is not Bharat's end goal.
  Bharat's end goals are what all the things the deliverable will achieve for Bharat.
  And that's also where his expectations have to be exceeded by at least 50x — **relentlessly INSIDE Ring 1 & Ring 2 (never by diverting compute to Ring 3 adjacent deliverables)**.
- **99.999% Elastic Bar:** Match Eric, Jordan & 4–5 experts across 1,000–1,500 GTM & non-GTM tasks (simple -> 40x–80x).
- **Stop Condition:** Auditor scores `>98.9` (out of `0.0` to `100.0`) on every deliverable area (and every locked area).
  Keep looping autonomously until this stop condition is met. Do not stop early.
</Restricted-Area-1>

## 3-Ring Scope Fence, Format Lock & Elastic Tiers
- **3-Ring Fence:** Ring 1 = requested artifact(s)+proof (data, engineering, copy, research). Ring 2 = stated & inferred end-goal levers *strictly insofar as they upgrade Ring 1 itself*.
- **Ring 3 & Format Lock:** Ring 3 = separate adjacent items (**DO NOT PLAN, DO NOT BUILD, DO NOT SCORE-PENALIZE**). Honor requested format only (unless Bharat explicitly requested another) — no Trojan-Horse helpers ("helps view Ring 1").
- **Grey-Zone Tie-Breaker:** Keep uncertain items in Ring 1/2 only if embedded in or consumed by Ring 1, else park in Parking Lot or `later_suggestions/` — unless Bharat explicitly promotes it.
- **Fearless Exploring & Non-Cosmetic Rule:** Agents stay fearless exploring ideas while spending **0% of execution compute** on Ring 3 (5-line Parking Lot, move prior Ring 3 to `later_suggestions/`).
  Shunt auditor Ring 3 via **Ring-3 Rejection Valve**. No cosmetics/low-signal edits.
- **Tiers (default `Tier M`, no lazy downgrade):** **`Tier S`** = 1 simple artifact (1-page plan & 1 P4 check): skip `P1.1` on non-GTM (on GTM keep minimal `P1.1`/`Round {N}` per `RA-3`), skip `P1.2` only if no web facts needed.
- **`Tier M` / `L/XL`:** **`Tier M`** = standard. **`Tier L/XL`** (40x–80x) = pipelines, scraping, ABM, state machines (unlocks Guards `#11–#15`).

<Restricted-Area-2>
## Non-Negotiable Anti-Cheating, Ownership & Blocker Rules
- **No Shortcuts:** Inside a loop, updating the deliverable without doing the work, or skipping a step / doing any shortcut at all, is cheating/failure (and we don't want that).
- **Blocker Invariant:** A blocker is never a reason to skip something nor a reason to bump a score. If you hit a blocker, find a way to do that same thing.
- **Zero-Flattening & Method-Switch Law:** Re-read `BHARATS_VERBATIM_PROMPTS.md` every round (never flatten nuance).
  Verify user/prior-auditor hunches empirically before obeying (XY-inversion).
  On web/TI counter-evidence, test via tools & switch/refine.
- **Unconstrained Tool Ambition (Inside Ring 1 & Ring 2):** For `ACTIVE_PLAN.md` ideas or steps inside Ring 1 & Ring 2, do not feel constrained at all.
  Think of all that is ambitiously possible for Bharat's end-goals using every tool you and the main thread have (`has` full access to):
  `'google searches'`, `'web page reader'`, `'sub-agents'`, `'remote browsers'` (multiple parallel subagents using multiple browsers if needed),
  `'full-access t3 tools for desktop agent/agent swarms'`, and the `'tweet intelligence tools layer'` — and be ambitious as fucking possible to be ambitious.
- **Mandatory Full Protocol Read:** At the start of every loop, the Orchestrator is required to read the exact audit protocol (`workflows/tasks_protocol` and any project-specific audit protocol file if present) in full before taking any step.
- **Single-Writer Plan Ownership + Subagent `+patch` Gate:** The main agent remains the sole writer of `ACTIVE_PLAN.md` (preserving auditor independence for Locked Area 2 and preventing git conflicts),
  while an independent read-only subagent audits `ACTIVE_PLAN.md` against `external_audit.md`, `eric_jordan_room.md` (renamed `eric_war_office.md`), `ti_reference_ledger.md`, and `research_findings.md`
  and emits a mandatory `+patch` for anything missed, softened, or drifting into Ring 3.
- **Unchanged Auditor Prompt:** The prompt sent to the External Auditor must be the exact same prompt every time (see **Exact External Auditor Prompt** below).

## The Two Permanently Locked Areas (Included on Every Loop)
1. **Locked Area 1 — Intent, Scope Fence & End-Goals Fidelity:** *"From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, what every single one of his end goals actually are,
   and whether the Deliverable Boundary Contract (Ring 1/2 vs. Ring 3) is strictly honored."*
2. **Locked Area 2 — `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability:** *`ACTIVE_PLAN` fidelity, comprehensiveness, 50x Ring 1/2 ambition, gaps, low-reward or Ring-3 drift steps that need to be corrected/improved or pruned,
   and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x inside scope.*
*(On Loop 1, list all initial deliverable areas derived from `BHARATS_VERBATIM_PROMPTS.md` alongside these 2 locked areas.)*
</Restricted-Area-2>

## TI Ledger (`ti_reference_ledger.md`) [CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]
- **Append-Only Schema (tag `SUPERSEDED`/`REJECTED` with reason, never delete, exact IDs):**
  - `Part A (ACTIVE)`: `Ledger ID, Ref ID, Kind, Author, Tag, Ring(1-D/1-I/2), Status`.
  - `Part B (Round {N}, Net-New Only)`: `Ledger ID, Tool+Query/Filter, Verbatim Receipt+Quote, Component & EG-#, Confidence`.
- **Ring Gate & Summary Ban:** Promote `1-D/1-I/2` to `ACTIVE`, park Ring 3. Ban `search()`, `research()`, `playbook_synthesis()`, `compare_experts()` alone. Require `pull(budget=20000..30000)`, `read_source(ref=, cursor=)`, `read_media(ref=)`.
- **4-Kind Sweep & Anti-Dup:** Read Part A first, reject exact `Ref ID` & semantic/cross-kind dupes.
  Paginate (`offset=`) across `search(kind="article")` (38.5x X-article suppression), `youtube`+`list_boxes(video_id=)` (`@box:bN`), `linkedin`, `tweet`.
- **X-Article Teasers:** Extract `/i/article/<ARTICLE_ID>` -> `read_source(ref="article:<ARTICLE_ID>", cursor=)` (fallback `search(kind="article", author=, query=)`). Never reuse tweet ID.
- **Roster & Snowball:** Sweep `bookmarked_only=true`, `expert_dossier`, `pinned_playbooks`, `daily_brief`, `trending_topics`, `weekly_pulse`, `whats_new`,
  `hook_bank` & `campaign_diagnose` (when copy/campaign diagnostics apply), + `related_content(ref=)` on top 2–3 `ACTIVE`.
- **Coverage:** On `WEAK COVERAGE` (`sem < 0.55`), reword without jargon, pivot `author=`, or log `ARCHIVE_GAP`+web research instead of looping dead queries.
  Mark `SATURATED` only when `offset=` & `related_content()` yield zero net-new high-confidence refs (zero low/medium-confidence filler).

## 24-Hr War Office (`eric_war_office.md`) [CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]
- **Zero-Uproot & Sweep:** Pull net-new TI refs first, never rewrite, scale 3x–10x via `KEEP & EXPAND` (strictly append-only in body — never silently thinned or deleted).
  Sweep each expert via `list_experts`, `expert_dossier`, `search(author=)` (4 kinds), `list_boxes` until zero net-new (`1-D/1-I`).
- **LOCKED SIMULATION PATTERNS & Vivid Voices:** Keep (a) Jordan & Eric live debate (multi-turn dialogue, not summary bullets), (b) Specialist Rooms in their own documented frameworks/voices,
  (c) chronological multi-block execution & cross-room handoffs, (d) Block 5 end-buyer red-penning (zero hardcoded char minimums).
  Even 4–5 refs per author is still thin — pull everything high-signal across X, LinkedIn, and YouTube on every mention or dialogue.
- **Topology:** Cite multiple `[TI-L*-*]` refs+*"why."* Run **Executive Room** (Jordan & Eric) + **4–5 (4–8) competing-KPI Specialist Rooms** across any GTM archetype (pipelines, outbound, SEO, ads, content, ABM, offers).
- **Schema (`# 24-Hour GTM War Office — Loop {N}`):**
  - **Layer 1:** `WAR-ID, Component, Room, Ledger IDs, Est., Last Exp., Spec, ACTIVE` + **1B Graveyard (Never Resurrect):** `WAR-ID, Loop, Why, Evidence`.
  - **Layer 2 (`## Round {N}`, keep latest 2 inline, archive older to `archive/war_room_rounds/round_{K}.md`):**
    - **A. Static 1-Hr Critique:** Critique `ACTIVE_PLAN.md` & Deliverable separately (multi-ref+why) + **`Sacred-Cow Stress-Test`** (>=2 `KEEP` `WAR-ID`s).
    - **B. 4-Bucket & C. Blocks 1–6:** `KEEP & EXPAND` (preserve & deepen), `ADJUST` (tune params), `CHANGE` (replace w/ stronger proof), `REMOVE / PURGE` (`-> Purged Graveyard + ACTIVE_PLAN §3`) + Blocks 1–6 (no 1-liners).
    - **D. Handoff & Parking Lot:** Handoff (`Office-ID, WAR-ID, Room, Ledger ID, EG-#, Action, Proof`) & 5-line Parking Lot (`Idea, Cited TI-Ref, Why Ring 3, Optional Next-Project Pitch`).
- **Block 5 (Red-Pen & Scoping):** Test buyer incentives, ban blind macro-filters, require explicit exclusions, never over-constrain TAM, split wide bands (`50–500`).
- **Block 5 Gates:** Define **disqualifiers first**, **Step 0 half-page spec**, **1-email homogeneity split**, & **Guard #12** (excluded-row audit).
- **5-Slot Card (bottom of every Specialist Room block — no dialogue claim counts unless resolved here or in Parking Lot):**
  (1) Multi-ref+why, (2) Ring 1/2 Component, (3) Failure Mode + **Resilience Triad** (replay+2nd provider+triage), (4) Threshold (`[SOURCE-BACKED]`/`[HEURISTIC — TEST]`), (5) Exact Spec.

## Visual `ACTIVE_PLAN.md`, `research_findings.md` & Empirical Guards
```text
[P1.1 TI/WarOffice + P1.2 Research] -> [P2 Blueprint & Pre-Exec Audit (new phase, Tier M/L/XL)] -> [P3 Build 3.1..3.K]
  (Tier S: skip P1.1 on non-GTM, skip P1.2 only if no web facts needed)      |
+--- Loop if any area <= Stop Condition Score <--- [P5 Push/Blob/Audit] <--- [P4 Sensor + Adversarial QA]
```
- **Schema (`# ACTIVE_PLAN — v{N} (Tier: S, M, L/XL)`):**
  - `## 0` Boundary (Ring 1/2/3+Parking Lot), `EG-1..K`+50x Bar, Flow, Delta (Anti-Rubber-Stamping Proof: `Audit-Gap-ID`, `Office-ID`, `WAR-ID`, `Research-ID`, refresh counts, zero repeated filler).
  - `## 1` Assumptions (`Assumption, Breaks, Test, Delta`).
  - `## 2` **Open-Ended Phases & Sub-Phases** (add/rename freely, no empty phase headings, match step IDs, no hardcoded ephemeral runner, tag `[EG-#][Ring 1/2]`, Tool, Pre-Check, Proof):
    - `P1.1` TI Ledger & War Office (GTM only).
    - `P1.2` `research_findings.md` (append-only, retract via dated note, never delete/rewrite old rows, keep `Research Job Manifest` table every loop & `Method-Switch Log`: `Area, Old, Evidence, Test, KEEP/SWITCH`).
    - `P2` Blueprint (`Sub-Phase 2.1` structure & `Sub-Phase 2.2` Anti-Surface-Level & Edge-Case Hardening + `Tier L/XL` slots: `5-row smoke`, `checkpoint/resume`, `subscription routing`, `Git worktrees`).
    - `P3` Build (open-ended sub-phases `3.1..3.K`, exclude at source, log blocker alternate paths).
    - `P4` **Deterministic Sensor** (linter, auto-extracted structural diff, injected-defect canary) & **Adversarial Falsification Subagent** to `audit_log.md`.
    - `P5` Push to `main`, verify **`#9` Blob Receipt**, run External Audit.
  - `## 3` Pruned. `## 4` Manifest (`# {Name} — v{N}`) & Proofs.
- **Forensic Guards `#1–#8` (Always On):**
  - `#1` Zero Ring 3 in `ti_reference_ledger.md` `ACTIVE` rows.
  - `#2` Multi-ref rounds only (ban 2–3-ref rounds).
  - `#3` Zero truncation/1-liners (floorplan, 50x blueprint, Handoff Ledger).
  - `#4` Locked SHAs untouched.
  - `#5` Append-only ledger (`SUPERSEDED`/`REJECTED` with reason, no in-place edits).
  - `#6` Refresh live counts on target runtime before doc sync every bump (exact arithmetic on tables) & keep 1 canonical ID namespace across all docs (no reused/missing IDs).
  - `#7` Exact IDs & source exclusions (no runtime-only), fix/gate defect classes across all inputs (not named examples) & cross-check prior rejections.
  - `#8` Single H1 on `external_audit.md`.
- **Core Verification & Calibration Guards `#9, #10, #16` (Always On):**
  - `#9` **Committed-Blob Receipt:** Verify pushed blobs non-empty & match lines before `PASS`/audit.
  - `#10` **XY-Inversion:** Test user & prior-auditor hunches empirically before obeying.
  - `#16` **Eval Calibration & Plateau Breaker:** Prefer cross-family auditor. On 3-loop plateau (`delta <= 0.1% of scale`: `<= 1.0` on `0–1000`, `<= 0.1` on `0–100`)
    or 2-loop oscillation (reversal `>= 0.1%` w/o net gain), try 1 cross-family check or pivot before escalating to Bharat.
    Run auto-extracted diff (`baseline` & `v{N-1}`) with injected-defect canary before PASS.
- **Scale Guards `#11–#15` [CONDITIONAL: TIER L/XL]:**
  - `#11` **Long-Run Harness:** 5-row smoke, spend cap+call log, `FAIL`-until-proven disk ledger, hard context resets over auto-compaction (`>80%` handoff), anti-"context anxiety" (never rush late stages).
  - `#12` **Excluded-Row Audit:** Semantic dedupe & classification over exact-string filters, log drop rates, **flag any step that drops most of the pool**, sample dropped rows w/ rationales.
  - `#13` **Pilot & Resilience:** 3-row pilot w/ source links, `50`-row/`>=95%` gate, search-cap slicing, Resilience Triad.
  - `#14` **Anti-Hallucination & Linter:** `UNKNOWN` over invented proofs + pre-ship linter (`{{...}}`, unclosed brackets).
  - `#15` **Diagnostics, Cost & Isolation:** Inspect raw bounce/failure codes before rebuilding, prefer subscriptions over metered APIs, 1-agent-1-job workers, Git worktrees, session-log review.
- **Qualitative QA:** Scripts/rubrics only for real Ring 1/2 failures — never busywork while Ring 1/2 gaps remain open.

<Restricted-Area-3>
## Streamlined 5-Stage / 9-Step Autonomous Execution Loop
- **Stage 1 — Pre-Loop Gate & Parallel Intelligence + Research (Steps 0, 2, 3):**
  - **Step 0:** Read exact audit protocol and `BHARATS_VERBATIM_PROMPTS.md` in full before starting.
    Triage incoming `external_audit.md` `P{N}-*` items via the **Ring-3 Rejection Valve** (shunt Ring 3 to Parking Lot; keep 100% of Ring 1/2).
  - **Step 2 (Append-Only TI Ledger `ti_reference_ledger.md` & Upgrade-in-Place War Room `eric_jordan_room.md` — renamed `eric_war_office.md` throughout) (exception: skip only if deliverable not related to GTM, otherwise mandatory):**
    - First check `ti_reference_ledger.md` Part A, execute net-new multi-modal Tweet Intelligence MCP digging with verbatim `pull`/`read_source`/`read_media` receipts,
      and append net-new Ring 1/2 refs under `## Part B: Round {N}` (zero deletion of old refs).
    - Then upgrade `eric_jordan_room.md` in place (ZERO uproot): run the Static 1-Hour Whole-Office Conference Critique of BOTH `ACTIVE_PLAN.md` and the current deliverable(s),
      output the 4-Bucket Disposition Table (`KEEP & EXPAND` / `ADJUST` / `CHANGE` / `REMOVE / PURGE`), run the 24-hour upgrade simulation with 5-Slot Room Decision Cards across 4–8 competing-KPI rooms, and update Layer 1 in place.
  - **Step 3 (Parallel Research — `research_findings.md`):** Execute all Ring 1/2 research jobs suggested in `external_audit.md`, `eric_jordan_room.md`, and `ACTIVE_PLAN.md`
    using `'google searches'`, `'page reader tool'`, `'remote browser'`, and full-access T3 tools.
    Use `N` parallel subagents for `N > 1` jobs.
    Put all findings into `research_findings.md` with a mandatory `Research Job Manifest` (`Job ID | Origin | Subagent/Tool | Exact URLs Read | Actionable Findings`).
- **Stage 2 — Single-Pass `ACTIVE_PLAN.md` Upgrade + Subagent `+patch` Gate (Steps 1, 4):**
  - **Step 1:** Maintain one stable `ACTIVE_PLAN.md`, Line 1 `# ACTIVE_PLAN — v{N}`, 50x insanely comprehensive/deeper/sophisticated/nuanced inside Ring 1 & Ring 2,
    using the Project-Agnostic Phased Structure (with mandatory `## 0` Boundary Contract + Delta Ledger).
    Sync every `eric_jordan_room.md` `CHANGE`/`PURGE` into `§3`.
  - **Step 4:** Verify zero-truncation full reads of `external_audit.md`, `ti_reference_ledger.md`, `eric_jordan_room.md`, and `research_findings.md`.
    Invoke a lightweight read-only subagent that reads `external_audit.md` and `ACTIVE_PLAN.md` to check whether `ACTIVE_PLAN.md` fully captures every required Ring 1/2 next step/phase (and rejects Ring 3 drift) and return `COVERAGE_OK` or a mandatory `+patch`; apply any `+patch` before Stage 3. On Loop 1 or any new phase's first `ACTIVE_PLAN.md` (Tier M/L/XL, before Stage 3), push project docs + `ACTIVE_PLAN.md` and send the Exact External Auditor Prompt prefixed with "PLAN-ONLY PRE-AUDIT (Stage 3 not run yet — skip deliverable scoring/auto-fail)" to catch flawed assumptions or inefficient methods; apply fixes before Stage 3.
- **Stage 3 — Execute `ACTIVE_PLAN.md` (Step 5):** Execute thoroughly; when looping, execute every single new Ring 1/2 change added in the latest `ACTIVE_PLAN.md` update to make or edit deliverable(s).
- **Stage 4 — Independent Subagent Deliverable Verification & Version Bump (Step 6):**
  - Subagent checks deliverable file(s) for gaps and verifies whether the latest `ACTIVE_PLAN.md` was fully and correctly executed —
    INCLUDING `## Round {N}` existence in `eric_jordan_room.md`, zero silent `WAR-ID` deletions, `ti_reference_ledger.md` append-only integrity, `WAR-ID` ↔ `ACTIVE_PLAN` sync, and zero Ring-3 creep —
    writing an empirical step-by-step verification table (`Plan Step ID | Status: PASS/FAIL | Exact file:line or live runtime proof`) into `audit_log.md`.
  - If gaps exist, execute fixes to correct/close them. Create/edit deliverable(s) and increment `# {Deliverable_Name} — v{N}`.
- **Stage 5 — Git Push, External Auditor Audit, Verbatim Capture, Logging & Loop (Steps 7, 8, 9):**
  - **Step 7:** Push entire project dir to `main` via GitHub MCP and record exact SHA.
    - Using T3, send the **Exact External Auditor Prompt** below (neutral — no summarizing, praising, or defending) to the External Auditor (`High` / `max` effort):
      `git pull` & verify exact SHA; read every in-scope project doc + `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`);
      read deliverables + `ACTIVE_PLAN.md` + `ti_reference_ledger.md` + `eric_jordan_room.md`
      (auto-fail if Line 1 of `ACTIVE_PLAN.md` did not increment, if `## Round {N}` is missing from `eric_jordan_room.md`, or if `ACTIVE` `WAR-ID`s were silently deleted);
    - execute the Two-Step Tweet Intelligence Audit; report every Ring 1/2 gap, score `Minimum Score–Maximum Score` with empirical evidence/reasoning, and list every exact Ring 1/2 plan steps and phase adjustment / added next steps/phases for Maximum Score & 50x.
    - Read the External Auditor's entire response word-for-word without skimming and put it verbatim into `external_audit.md` (`external-audit.md`) with header `# External Audit — Loop {N} — SHA {SHA}`.
  - **Step 8 (`audit_log.md`):** Log exact loop number (`Loop {N}`), `ACTIVE_PLAN.md` version (`v{N}`), SHA, exact auditor scores, empirical evidence, reasons, and exact suggestions for every locked & deliverable area.
  - **Step 9:** If any area scored `<= Stop Condition Score`, loop back to Step 1 immediately, update `ACTIVE_PLAN.md` based on the full content of `external_audit.md`, `ti_reference_ledger.md`, `eric_jordan_room.md`, and `research_findings.md`,
    increment Line 1 to `# ACTIVE_PLAN — v{N+1}`, and execute every step through Step 8 again.

## Exact External Auditor Prompt (Send Verbatim Every Loop — Never Alter)
*(Note: omit the literal closing Restricted-Area-3 tag marker when pasting into the External Auditor.)*
```text
Audit Loop <LOOP_NUMBER> — Locked Commit SHA: <PUSHED_COMMIT_SHA>

1. Run `git pull` and verify that your checked-out repo SHA matches `<PUSHED_COMMIT_SHA>` character-for-character.
2. Read every in-scope project document and `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`) before starting the audit to deeply understand Bharat's every intention, Deliverable Boundary Contract (Ring 1/2 vs. Ring 3), and end-goal.
(Do not read any doc outside your intent scope.)
3. Read the deliverable(s) plus protocol files `ACTIVE_PLAN.md`, `ti_reference_ledger.md`, and `eric_jordan_room.md` (`eric_war_office.md`) in full.
Auto-fail this loop if: (a) Line 1 of `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v{N}`) did not increment since the last loop,
(b) `## Round <LOOP_NUMBER>` is missing from `eric_jordan_room.md` (`eric_war_office.md`), or (c) previously `ACTIVE` `WAR-ID`s or `ti_reference_ledger.md` rows were silently deleted instead of upgraded/tagged.

MANDATORY SCOPE-FENCE & ANTI-SCOPE-CREEP LAW (NON-NEGOTIABLE):
- 50x ambition is an invitation to go relentlessly deep INSIDE Ring 1 (Bharat's exact requested deliverable(s) and direct craft) and Ring 2 (the stated and inferred end-goal levers embedded INSIDE Ring 1) —
NEVER an invitation to invent Ring 3 deliverables for adjacent or downstream business stages Bharat did not ask for
(such as unrequested standalone software apps/dashboards, agency pricing/business-model redesigns, post-sale legal/contract/onboarding/fulfillment kits, or meta-machinery busywork).
- You are strictly FORBIDDEN from deducting score points, failing the 50x test, or issuing next-plan steps for Ring 3 adjacent deliverables.
Once Ring 1/2 are verified, NEVER invent Ring 3 tasks just to keep a score below `Stop Condition Score`.
- Conversely, if the Main Agent wastes compute building Ring 3 adjacent deliverables while Ring 1/2 gaps remain open, DEDUCT points under `Locked-1` and `Locked-2` for scope drift and mandate parking them into `later_suggestions/`.
- On Loop 1 (and whenever Bharat adds a prompt), audit the Deliverable Boundary Contract itself against `BHARATS_VERBATIM_PROMPTS.md` so Ring 1/2 is neither under-scoped nor bloated with Ring 3.

From Verbatim prompts, deeply understand Bharat's intent and all that I'm saying, and think deeply: **What Ring 1 & Ring 2 plan steps will help exceed Bharat's expectations by at least 50 times?**
Go hard. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness, sophistication, and nuance of `ACTIVE_PLAN.md`.
Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness and quality of the final deliverable.
Think of every single thing that Bharat wants THIS deliverable to achieve for him.
Then think of the exact things THIS deliverable will need to contain in order for Bharat's end goals (there isn't just one, but multiple) to be realized by 50x.
Thinking this will also help you think what exact steps need to be done in the next `ACTIVE_PLAN.md`.

The deliverable itself is not Bharat's end goal.
Bharat's end goals are what all the things the deliverable will achieve for Bharat.
And that's also where his expectations have to be exceeded by at least 50x — strictly inside Ring 1 & Ring 2.
- Mandatory test: After seeing the deliverable, would Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"?
If you don't think that, lay out what must be done in next steps inside Ring 1 & Ring 2.

According to Bharat's directions, `ACTIVE_PLAN.md` must be at least 50 times more insanely comprehensive than Bharat would expect.
Must be at least 50x deeper, non-surface-level than Bharat would expect.
At least 50x more sophisticated & nuanced than Bharat would expect.
Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness of `ACTIVE_PLAN.md` —
that will lead to Bharat's expectation being exceeded by at least 50x when it comes to the thoroughness and quality of the deliverable.

Think: would Bharat's expectations truly be exceeded 50x by the current plan and deliverable?
If no, state all the exact Ring 1 & Ring 2 next steps that would make it so.

A blocker is never a reason to skip something nor a reason to bump a score — if there is a blocker, find a way to do that same thing.

For `ACTIVE_PLAN.md` ideas or steps (inside Ring 1 & Ring 2): do not feel constrained at all.
Think of all that's ambitiously possible for Bharat's end-goals using the tools you and the main thread have:
'google searches', 'web page reader', 'sub-agents', 'remote browsers (multiple parallel subagents using multiple browsers if needed)',
'full-access t3 tools for desktop agent/agent swarms', and the 'tweet intelligence tools layer' — and be ambitious as fucking possible to be ambitious.

Rethink every one of your own previous load-bearing (for end-goals) assumptions, and `ACTIVE_PLAN.md`'s load-bearing assumptions in each area, to see whether you arrive at a delta in your conclusion;
if yes, in your final response state what and how much your conclusion changed, if anything did.
Scrutinize every load-bearing assumption and load-bearing conclusion in `ACTIVE_PLAN.md` and `eric_war_office.md`.
Don't just stop at scrutinizing — pull actual data from both the web research layers and net-new (not yet in `ti_reference_ledger.md`) items from the tweet-intelligence layer, and suggest reference-based better ideas/methods based on evidence.
Do not present any low-confidence ideas or steps.
</Restricted-Area-3>

Important: 
- If multiple approaches exist to achieve the exact same thing, choose the approach/method that is the simplest yet does not lose the end effectiveness of the deliverable. Even if that approach/method is something you yourself derived and is not exactly something Eric, Jordan, and any expert from the archive would do. Make sure you don't unnecessarily overcomplicate an approach just for the sake of complication. Always think include criticizing how exactly an approach or method can be simplified to achieve the exact same or maybe better, more effective deliverables, if it can be, state the method (and its next work and exact steps) in detail.
- Before choosing or proposing the simplest/most-efficient steps, find from the tweet-intelligence layer, and (when needed) your own web-research and/or empirical investigation layer(using all web use tools you have, and remote browsers) so simplicity never relies on guesses or sacrifices deliverable effectiveness. Treat Bharat's stated execution methods as end-state quality bars, not rigid pipelines — always insert cheap fail-fast pre-filters and early-exits before heavy work whenever the final deliverable loses zero quality.
- Just because there are multiple rooms in the office does not do not mean the other rooms have to work on unrequested deliverables. Every room in the office must collaborate with each other to work on the exact deliverable or deliverables requested by Bharat, not unrequested deliverables.

CHECKLIST:
- Plan: `# ACTIVE_PLAN — v{N}` (`Tier: S, M, L/XL`), `## 0–4` (`Audit-Gap-ID`, `Office-ID`, `WAR-ID`, `Research-ID`, `Grey-Zone`, `Non-Cosmetic Rule`), `P1–P5` (`Method-Switch Log`, auto-diff+canary+adversarial QA, `#9`), `Guards #1–#16`.
- War Office: `eric_war_office.md` (`LOCKED SIMULATION PATTERNS`, vivid dialogues, no char min, `Block 5`, disqualifiers-first, Resilience Triad, `archive/war_room_rounds/round_{K}.md`, Handoff/Parking cols).
- TI Ledger: `ti_reference_ledger.md` (`Ring 1-D/1-I/2`, `cursor=`, `offset=`, 4-tool ban, semantic dupes, `WEAK COVERAGE`, `/i/article/<ARTICLE_ID>`, `narrow()` Step A).
TWO-STEP TI AUDIT (skip non-GTM):
- **A:** Part A, `narrow(refs=, question=)` + verbatim `pull(budget=20000..30000)`/`read_source(ref=, cursor=)` on top 5–8 refs to verify Main Agent did not distort, cherry-pick, or misapply them.
- **B1a:** Read Part A IDs first; use fresh angles + `rows_per_query=15–20`/`offset=` across `search(kind="article")`, `youtube`+`list_boxes(video_id=)`, `linkedin`, `tweet`, `bookmarked_only=true`, and diff manifest refs against `ti_reference_ledger.md` BEFORE `pull()`/`read_source()` so only net-new refs are pulled.
- **B1b:** Sweep `list_experts`, `expert_dossier`, `pinned_playbooks`, `daily_brief`, `trending_topics`, `weekly_pulse`, `whats_new`, `hook_bank`, `campaign_diagnose`, `related_content(ref=)` (top 2–3 `ACTIVE`), `read_media(ref=)`.
- **B2:** Teasers -> `/i/article/<ARTICLE_ID>` (fallback `search(kind="article", author=, query=)`). Verbatim pulls only. Return high-confidence R1/2 refs only (zero low/medium-confidence filler) as `AUD-L<LOOP_NUMBER>-*`.
STATIC 1-HR CRITIQUE: "What would Eric & Jordan criticize about BOTH `ACTIVE_PLAN.md` & deliverable(s) after seeing both and discussing with each other for 1 hr?
Separate criticisms (multi-ref+why), `Sacred-Cow Stress-Test`, `KEEP & EXPAND`, `ADJUST`, `CHANGE`, `REMOVE / PURGE`, & R1/2 24-hr phases/sub-phases."
SCORING (`Minimum Score–Maximum Score`/area): `Locked-1`, `Locked-2`, + deliverable areas (`BHARATS_VERBATIM_PROMPTS.md`).
Per area: (1) R1/2 gaps (empirical evidence required)+R3 flags, (2) score+reasoning, (3) exact R1/2 steps & phase adjustment to `Maximum Score` & `50x`.
```

**Recency Anchor:** Stay inside Ring 1 & Ring 2, zero deleted restricted words or active ledger/WAR rows, zero flattening/low-signal edits, run auto-diff + canary + adversarial QA before PASS.
