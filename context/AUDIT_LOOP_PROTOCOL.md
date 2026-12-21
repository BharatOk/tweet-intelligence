# Master Autonomous Tasks & Audit Loop Protocol

**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat)
**Scope:** Global Tasks Protocol (`workflows/tasks_protocol`) & Repo Audit Loop Protocol (`context/AUDIT_LOOP_PROTOCOL.md`)
Primary Auditor: SubQ Savant 1.4 'Max' Effort

---

## Core Goal & Stop Condition

- **Goal:** Go hard. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness and quality of the deliverable.
- **End-Goals Over Deliverable:** The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x.
- **Stop Condition:** Auditor scores `>96` on every deliverable area (and every locked area). Keep looping autonomously until this stop condition is met. Do not stop early.

---

## Non-Negotiable Anti-Cheating, Ownership & Blocker Rules

- **No Shortcuts:** Inside a loop, updating the deliverable without doing the work, or skipping a step / doing any shortcut at all, is cheating/failure (and we don't want that).
- **Blocker Invariant:** A blocker is never a reason to skip something nor a reason to bump a score. If you hit a blocker, find a way to do that same thing.
- **Unconstrained Tool Ambition:** For `ACTIVE_PLAN.md` ideas or steps, do not feel constrained at all. Think of all that is ambitiously possible for Bharat's end-goals using every tool you and the main thread have (`has` full access to): `'google searches'`, `'web page reader'`, `'sub-agents'`, `'remote browsers'` (multiple parallel subagents using multiple browsers if needed), `'full-access t3 tools for desktop agent/agent swarms'`, and the `'tweet intelligence tools layer'` — and be ambitious as fucking possible to be ambitious.
- **Mandatory Full Protocol Read:** At the start of every loop, the Orchestrator is required to read the exact audit protocol (`context/AUDIT_LOOP_PROTOCOL.md` / `workflows/tasks_protocol`) in full before taking any step.
- **Single-Writer Plan Ownership + Subagent `+patch` Gate:** The main agent remains the sole writer of `ACTIVE_PLAN.md` (preserving auditor independence for Locked Area 2 and preventing git conflicts), while an independent read-only subagent audits `ACTIVE_PLAN.md` against `external_audit.md`, `eric_jordan_room.md`, and `research_findings.md` and emits a mandatory `+patch` for anything missed or softened.
- **Unchanged Auditor Prompt:** The prompt sent to the External Auditor must be the exact same prompt every time (see **Exact External Auditor Prompt** below).

---

## The Two Permanently Locked Areas (Included on Every Loop)

1. **Locked Area 1 — Intent & End-Goals Fidelity:** *"From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, and what every single one of his end goals actually are."*
2. **Locked Area 2 — `ACTIVE_PLAN.md` Ambition & Traceability:** *`ACTIVE_PLAN` fidelity, comprehensiveness, ambition, gaps, low-reward plan steps that need to be either corrected/improved to trace better to Bharat's end goals or deleted/replaced, and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x.*

*(On Loop 1, list all initial deliverable areas derived from `BHARATS_VERBATIM_PROMPTS.md` alongside these 2 locked areas.)*

---

## Project-Agnostic Phased `ACTIVE_PLAN.md` Structure (Generalizes Across 1,000s of Projects)

> **Design intent:** The plan is the last piece of the puzzle. It must look like a true phased execution blueprint — with exact phases and detailed sub-phases (including research steps) that trace directly to all of Bharat's end goals — never repeated junk from the audit loop. These exact structural rules are clearly effective yet generalize, remain project-agnostic, and works across hundreds and thousands of different, non-similar types and ranges of future workflow delegations and threads.

```markdown
# ACTIVE_PLAN — v{N}

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1`: [Exact real-world outcome Bharat wants achieved — not just the file/artifact]
  - `EG-2`: [...]
  - **50x "Holy F*ck" Bar:** [What makes Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"]
- **Locked & Deliverable Areas:** `Locked-1 (Intent & End-Goals)`, `Locked-2 (ACTIVE_PLAN Fidelity & 50x Ambition)`, plus `[Deliverable Area 1..K]`.
- **Delta Ledger (`v{N-1}` -> `v{N}` — Anti-Rubber-Stamping Proof):**
  - Every new/upgraded/deleted step MUST cite its source (`Audit-Gap-ID`, `EJ-Ref`, or `Research-ID`). Zero repeated filler.

## 1. Load-Bearing Assumptions & Inversion Register
- List every load-bearing assumption (both yours and the plan's) per area:
  - `Assumption` | `What breaks if wrong` | `Empirical test / disproof check` | `Conclusion delta`

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)
*(Open-ended by domain — add/rename phases and sub-phases freely for any project type. Every atomic step MUST include: `[EG-#]` tag, concrete tool/method, and objective empirical proof of completion.)*

### Phase 1: Discovery, Intelligence & Evidence Gathering
- **Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room (`eric_jordan_room.md`):**
  - High-confidence tactics, audience mindset orientation, tools, and counter-intuitive angles from Jordan, Eric, and 4–5 most relevant domain experts.
- **Sub-Phase 1.2 — Parallel External Research (`research_findings.md`):**
  - `N` parallel subagents (`google searches`, `page reader tool`, `remote browsers`, `full-access t3 tools`) covering every open question, primary source, benchmark, competitor/prior art, and edge case.

### Phase 2: Architecture, Strategy & Deep Design
- **Sub-Phase 2.1 — End-Goal-First Structural Blueprint:**
  - Exact design of what the deliverable must look like and every component/artifact it must contain so all `EG-#` outcomes are realized 50x.
- **Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening:**
  - Deep nuance, failure modes, tradeoffs, decision thresholds, and domain-specific sophistication that eliminate generic/surface-level output.

### Phase 3: Build, Execution & Production Craft
- **Sub-Phase 3.1..3.K — Core Workstreams (Open-Ended by Project Domain):**
  - Concrete, unambiguous execution steps for every new change in `v{N}`.
  - Blocker alternate paths (a blocker is never a reason to skip — specify how to achieve the same thing).

### Phase 4: Independent Subagent Empirical Verification
- **Sub-Phase 4.1 — Deliverable vs. `ACTIVE_PLAN` Subagent Audit:**
  - Independent subagent checks every step in `v{N}` against actual deliverable files / live runtime, writes an empirical step-by-step PASS/FAIL proof table into `audit_log.md`, and forces corrections before commit.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)
- Explicitly record every low-reward step deleted or replaced this loop and why.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- Exact files/artifacts to create or edit, version header `# {Deliverable_Name} — v{N}`, and hard verification commands/evidence per area.
```

---

## Streamlined 5-Stage / 9-Step Autonomous Execution Loop

*(Preserves 100% of all 9 steps while eliminating triple-editing of `ACTIVE_PLAN.md` and running intelligence + research in parallel — cutting orchestrator complexity 20–30% while making the deliverable 100% stronger.)*

### Stage 1 — Pre-Loop Gate & Parallel Intelligence + Research (Steps 0, 2, 3)

- **Step 0 — Read Exact Audit Protocol:** In every loop, the Orchestrator is required to read this exact audit protocol in full before starting.
- **Step 2 — Tweet Intelligence Layer & 24-Hour Expert Room (`eric_jordan_room.md`):**
  - Run in parallel with Step 3 when possible. Use Tweet Intelligence MCP tools (`search`, `research`, `playbook_synthesis`, `compare_experts`, `expert_dossier`, `hook_bank`, `pull`) as a research and idea layer for next research steps, ideas, audience mindset orientation ideas, and tools that serve Bharat's goals.
  - **24-Hour Expert Room:** Dig context to think: *"What would Jordan & Eric do if both of them were coordinating with each other and working as a team relentlessly for 24 hours solely for Bharat's end-goals & deliverable — those 2, along with a team of 4–5 more most relevant experts (for the Tweet Intelligence context layer)?"* State what this team would do over 24 hours in **phases, sub-phases, and steps inside each sub-phase**, and write **what exactly the deliverable should look like and all the things it should contain**.
  - **Strict High-Confidence Filter:** Only recommend ideas that **both trace directly to Bharat's end goals and are high confidence** (zero low-to-medium confidence filler; zero recommendations is valid if nothing passes the bar, with a brief explanation why).
  - **Hardcoded Anti-Rubber-Stamping Proof (`eric_jordan_room.md`):** Record a mandatory `Sources Checked` receipt table (`MCP tool` | `Query` | `Exact ref IDs` | `High-Confidence? Yes/No + reason`) and concrete findings in `eric_jordan_room.md` (or `ACTIVE_PLAN.md`) — zero refs = invalid, no rubber-stamping.
- **Step 3 — Parallel Research (`research_findings.md`):**
  - Perform all required research jobs suggested in `external_audit.md`, `eric_jordan_room.md`, and `ACTIVE_PLAN.md` using `'google searches'`, `'page reader tool'`, and `'remote browser'` (and full-access T3 tools / agent swarms as needed).
  - If there is more than 1 research job, use **parallel subagents** (e.g., `N` jobs = `N` parallel subagents).
  - **Hardcoded Anti-Rubber-Stamping Proof (`research_findings.md`):** Put all findings into `research_findings.md` with a mandatory `Research Job Manifest` (`Job ID` | `Origin` | `Subagent/Tool` | `Exact URLs Read` | `Actionable Findings`) so every job maps to concrete steps/phases added or improved in `ACTIVE_PLAN.md`.

### Stage 2 — Single-Pass `ACTIVE_PLAN.md` Upgrade + Subagent `+patch` Coverage Gate (Steps 1, 4)

- **Step 1 — Create or Update `ACTIVE_PLAN.md`:**
  - Maintain **one stable file** named `ACTIVE_PLAN.md` (never create duplicate `v1`/`v2` plan files).
  - **Line 1 must always be** `# ACTIVE_PLAN — v{N}`, where `{N}` matches the current version.
  - Make it at least **50 times more insanely comprehensive** than Bharat would expect — at least **50x deeper, non-surface-level**, and at least **50x more sophisticated & nuanced** than Bharat would expect.
  - Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness of `ACTIVE_PLAN.md` — that will lead to Bharat's expectation being exceeded by at least 50x when it comes to the thoroughness and quality of the deliverable — and write all of that into `ACTIVE_PLAN.md` using the **Project-Agnostic Phased Structure** above (including the mandatory `## 0. Delta Ledger` citing `Audit-Gap-ID` / `EJ-Ref` / `Research-ID` for every added, upgraded, or pruned step).
  - On **Loop 1**, list the initial deliverable areas (along with the **2 locked areas**) derived from `BHARATS_VERBATIM_PROMPTS.md`.
  - Add more steps or phases according to all useful things found in `research_findings.md`, and update/improve any steps/phases useful for end-goals.
- **Step 4 — Zero-Truncation Full Read + Independent Subagent `+patch` Gate:**
  - Make sure `ACTIVE_PLAN.md` steps and phases are thoroughly updated based on the **fully read** content of `external_audit.md`, `eric_jordan_room.md`, and `research_findings.md` (verify that content you read wasn't truncated).
  - **Subagent `+patch` Gate (Confirmation-Bias Killer):** Invoke a lightweight read-only subagent that reads `external_audit.md`, `eric_jordan_room.md`, `research_findings.md`, and `ACTIVE_PLAN.md` and checks whether `ACTIVE_PLAN.md` fully captures every exact next step/phase required. If anything is missing or softened, the subagent returns a concrete `+patch` block (or `COVERAGE_OK` if complete), and the main agent MUST apply any `+patch` to `ACTIVE_PLAN.md` before entering Stage 3.

### Stage 3 — Execute `ACTIVE_PLAN.md` (Step 5)

- **Step 5 — Execute Thoroughly:**
  - Execute `ACTIVE_PLAN.md` thoroughly.
  - When looping, execute **every single new change** added in the latest `ACTIVE_PLAN.md` update in order to make or edit the deliverable(s).

### Stage 4 — Independent Subagent Deliverable Verification & Version Bump (Step 6)

- **Step 6 — Independent Subagent Check & Corrections:**
  - **Subagent needs to do this:** Invoke an independent subagent to check the deliverable file(s) for any gaps and verify whether the latest `ACTIVE_PLAN.md` was fully and correctly executed or not.
  - **Hardcoded Anti-Rubber-Stamping Proof (`audit_log.md`):** The subagent writes an empirical step-by-step verification table (`Plan Step ID` | `Status: PASS/FAIL` | `Exact file:line or live runtime proof`) into `audit_log.md` under the current loop section.
  - If the deliverable does not accurately reflect the intended results of `ACTIVE_PLAN.md`, execute the fixes to correct and close every gap.
  - Create or edit the deliverable file(s) based on the completed work and **increment the version number** inside the deliverable header/title (`# {Deliverable_Name} — v{N}`).

### Stage 5 — Git Push, External Auditor Audit, Verbatim Capture, Logging & Loop (Steps 7, 8, 9)

- **Step 7 — Git Push, Hardcoded External Auditor Protocol & Verbatim Capture:**
  - **Git Push:** Stage, commit, and push the entire project directory to `master` using GitHub MCP (`git add`, `git commit`, `git push`). Record the exact pushed commit SHA.
  - **Hardcoded External Auditor `'High'` Effort Audit Protocol (non-negotiable):** Using T3, send the **Exact External Auditor Prompt** below — a neutral audit prompt; do **not** summarize, praise, or defend your work. Have the External Auditor do:
    - Run `git pull` and match the repo SHA to verify it matches the latest pushed commit character-for-character that you provide it.
    - Read every project document and `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`) before starting the audit to deeply understand Bharat's every intention and end-goal. *(What the External Auditor does not get: any doc outside its intent scope.)*
    - Read the deliverable(s) and `ACTIVE_PLAN.md` to hunt empirically for every single gap against every nuanced user intention. **Auto-fail the loop if Line 1 of `ACTIVE_PLAN.md` did not increment since the last loop.**
    - Report every gap in each locked deliverable area, score each area `0–100` with empirical evidence and reasoning, and list every exact plan adjustment / next meta-step required to push that area to `100` and exceed Bharat's expectations by `50x`.
  - **Verbatim Capture (`external_audit.md` / `external-audit.md`):** Read the External Auditor's entire response word-for-word without skimming or summarizing away details, and put the verbatim External Auditor response into `external_audit.md` (with header `# External Audit — Loop {N} — SHA {SHA}`).
- **Step 8 — Log Audit & Proof of Work (`audit_log.md`):**
  - Update `audit_log.md` at each loop with:
    - The exact loop number (`Loop {N}`).
    - The `ACTIVE_PLAN.md` header version (`v{N}`) and pushed commit SHA.
    - Full audit details: exact auditor scores, empirical evidence, reasons, and exact suggestions given by the auditor for every locked area and deliverable area (etc.).
- **Step 9 — Loop Back to Step 1:**
  - If **any** locked area or deliverable area scored `<= 96`, loop back to Step 1 immediately (do not stop early).
  - Update `ACTIVE_PLAN.md` based on the full content of the External Auditor's latest full response (`external_audit.md`), `eric_jordan_room.md`, and `research_findings.md`.
  - Increment Line 1 to `# ACTIVE_PLAN — v{N+1}` and execute every step through Step 8 again.

---

## Exact External Auditor Prompt (Send Verbatim Every Loop — Never Alter)

> **Usage:** Replace only `<PUSHED_COMMIT_SHA>` and `<LOOP_NUMBER>`. Never summarize, praise, or defend your work.

```text
Audit Loop <LOOP_NUMBER> — Locked Commit SHA: <PUSHED_COMMIT_SHA>

1. Run `git pull` and verify that your checked-out repo SHA matches `<PUSHED_COMMIT_SHA>` character-for-character.
2. Read every in-scope project document and `BHARATS_VERBATIM_PROMPTS.md` (`verbatim_prompts.md`) before starting the audit to deeply understand Bharat's every intention and end-goal. (Do not read any doc outside your intent scope.)
3. Read the deliverable(s) and `ACTIVE_PLAN.md` in full. Auto-fail this loop if Line 1 of `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v{N}`) did not increment since the last loop.

From Verbatim prompts, deeply understand Bharat's intent and all that I'm saying, and think deeply: **What plan steps will help exceed Bharat's expectations by at least 50 times?** Go hard. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness, sophistication, and nuance of `ACTIVE_PLAN.md`. Think what exactly will exceed Bharat's expectations by at least 50x when it comes to the thoroughness and quality of the final deliverable. Think of every single thing that Bharat wants this deliverable to achieve for him. Then think of the exact things the deliverable will need to contain in order for Bharat's end goals (there isn't just one, but multiple) to be realized by 50x. Thinking this will also help you think what exact steps need to be done in the next `ACTIVE_PLAN.md`.

The deliverable itself is not Bharat's end goal. Bharat's end goals are what all the things the deliverable will achieve for Bharat. And that's also where his expectations have to be exceeded by at least 50x.
- Mandatory test: After seeing the deliverable, would Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"? If you don't think that, lay out what must be done in next steps.

According to Bharat's directions, `ACTIVE_PLAN.md` must be at least 50 times more insanely comprehensive than Bharat would expect. Must be at least 50x deeper, non-surface-level than Bharat would expect. At least 50x more sophisticated & nuanced than Bharat would expect. Think what exactly will exceed Bharat's expectation by at least 50x when it comes to the thoroughness of `ACTIVE_PLAN.md` — that will lead to Bharat's expectation being exceeded by at least 50x when it comes to the thoroughness and quality of the deliverable.

Think: would Bharat's expectations truly be exceeded 50x by the current plan and deliverable? If no, state all the exact next steps that would make it so.

A blocker is never a reason to skip something nor a reason to bump a score — if there is a blocker, find a way to do that same thing.

For `ACTIVE_PLAN.md` ideas or steps: do not feel constrained at all. Think of all that's ambitiously possible for Bharat's end-goals using the tools you and the main thread have: 'google searches', 'web page reader', 'sub-agents', 'remote browsers (multiple parallel subagents using multiple browsers if needed)', 'full-access t3 tools for desktop agent/agent swarms', and the 'tweet intelligence tools layer' — and be ambitious as fucking possible to be ambitious.

Rethink every one of your own previous load-bearing (for end-goals) assumptions, and `ACTIVE_PLAN.md`'s load-bearing assumptions in each area, to see whether you arrive at a delta in your conclusion; if yes, in your final response state what and how much your conclusion changed, if anything did.

Required `ACTIVE_PLAN.md` Structure (Exact Reference Schema Used by the Main Agent):
---
# ACTIVE_PLAN — v{N}

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1`: [Exact real-world outcome Bharat wants achieved — not just the file/artifact]
  - `EG-2`: [...]
  - **50x "Holy F*ck" Bar:** [What makes Bharat honestly say "Holy f*ck! My expectations are exceeded 50x"]
- **Locked & Deliverable Areas:** `Locked-1 (Intent & End-Goals)`, `Locked-2 (ACTIVE_PLAN Fidelity & 50x Ambition)`, plus `[Deliverable Area 1..K]`.
- **Delta Ledger (`v{N-1}` -> `v{N}` — Anti-Rubber-Stamping Proof):**
  - Every new/upgraded/deleted step MUST cite its source (`Audit-Gap-ID`, `EJ-Ref`, or `Research-ID`). Zero repeated filler.

## 1. Load-Bearing Assumptions & Inversion Register
- List every load-bearing assumption (both yours and the plan's) per area:
  - `Assumption` | `What breaks if wrong` | `Empirical test / disproof check` | `Conclusion delta`

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)
*(Open-ended by domain — add/rename phases and sub-phases freely for any project type. Every atomic step MUST include: `[EG-#]` tag, concrete tool/method, and objective empirical proof of completion.)*

### Phase 1: Discovery, Intelligence & Evidence Gathering
- **Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room (`eric_jordan_room.md`):**
  - High-confidence tactics, audience mindset orientation, tools, and counter-intuitive angles from Jordan, Eric, and 4–5 most relevant domain experts.
- **Sub-Phase 1.2 — Parallel External Research (`research_findings.md`):**
  - `N` parallel subagents (`google searches`, `page reader tool`, `remote browsers`, `full-access t3 tools`) covering every open question, primary source, benchmark, competitor/prior art, and edge case.

### Phase 2: Architecture, Strategy & Deep Design
- **Sub-Phase 2.1 — End-Goal-First Structural Blueprint:**
  - Exact design of what the deliverable must look like and every component/artifact it must contain so all `EG-#` outcomes are realized 50x.
- **Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening:**
  - Deep nuance, failure modes, tradeoffs, decision thresholds, and domain-specific sophistication that eliminate generic/surface-level output.

### Phase 3: Build, Execution & Production Craft
- **Sub-Phase 3.1..3.K — Core Workstreams (Open-Ended by Project Domain):**
  - Concrete, unambiguous execution steps for every new change in `v{N}`.
  - Blocker alternate paths (a blocker is never a reason to skip — specify how to achieve the same thing).

### Phase 4: Independent Subagent Empirical Verification
- **Sub-Phase 4.1 — Deliverable vs. `ACTIVE_PLAN` Subagent Audit:**
  - Independent subagent checks every step in `v{N}` against actual deliverable files / live runtime, writes an empirical step-by-step PASS/FAIL proof table into `audit_log.md`, and forces corrections before commit.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)
- Explicitly record every low-reward step deleted or replaced this loop and why.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- Exact files/artifacts to create or edit, version header `# {Deliverable_Name} — v{N}`, and hard verification commands/evidence per area.
---

Research and Idea Layer (do AFTER reading context docs and BEFORE giving scores):
Use Tweet Intelligence MCP tools as a research layer to see if there are any next `ACTIVE_PLAN.md` steps or recommendations that you can say with high confidence complementarily trace well directly to Bharat's end goals. Use this layer for: Next Research steps, Ideas, Audience mindset orientation ideas, and Tools that serve Bharat's goals. In your response, state what you checked through this layer and whether anything complementary and high confidence was found or not. If not, briefly state in your response why not. If yes, add it into the exact next plan steps or recommendations. Only recommend something if, according to your reasoning, it both traces directly to Bharat's end goals and is high confidence. Do not present any low-to-medium confidence Tweet Intelligence Layer ideas as recommendations. The next step(s) recommendation coming out of this layer might be zero, it might be something smaller, or it might be something bigger or sophisticated.

With this layer, dig context in order to think: "What would Jordan & Eric do if both of them were coordinating with each other and working as a team relentlessly for 24 hours solely for Bharat's end-goals & deliverable — those 2, along with a team of 4–5 more most relevant experts (for the Tweet Intelligence context layer)?" Dig into and think: "What exactly would this team of people do for me over the course of 24 hours?" And state all that in phases, sub-phases, and their steps inside each sub-phase over a course of 24 hours for the plan. And also write what exactly the deliverable should look like, and all the things it should contain.

Required Locked Areas & Scoring (0–100 per area):
- 1st locked area: "From `BHARATS_VERBATIM_PROMPTS.md`, what Bharat actually meant, and what every single one of his end goals actually are."
- 2nd locked area: `ACTIVE_PLAN` fidelity, comprehensiveness, ambition, gaps, low-reward plan steps that need to be either corrected/improved to trace better to Bharat's end goals or deleted/replaced, and every plan edit or upgrade that would exceed Bharat's expectations by at least 50x.
- Plus every deliverable area derived from `BHARATS_VERBATIM_PROMPTS.md`.

For EVERY locked area and deliverable area, report:
1. Every concrete gap against Bharat's nuanced intentions (empirical evidence required).
2. Honest score `0–100` with empirical evidence and reasoning.
3. Every exact plan steps and phase adjustment / added next steps/phases required to push that area to `100` and exceed Bharat's expectations by `50x`.
```

---

## Repo-Specific Engineering Invariants (`Tweet Intelligence` — `D-126` / `D-127` / `D-135` / `D-137`)

- **3-Way Single-SHA Lock (`D-119`):** VM, GitHub `origin/master`, and Windows 11 laptop must match the exact 40-char commit SHA with clean `git status` and fresh `vcs.modified=false` Go binaries (`bin/`).
- **Empirical Live Verification Only (`D-137`):** Zero code-only audits. Verify live loopback HTTP (`:3010`/`:3011`), Streamable HTTP `POST /mcp`, stdio `ti-mcp.exe` (`< 24 MiB` `D-125`), SQLite `quick_check`/FK, `\TweetIntel*` hidden tasks, `\CdpShareSupervisor` (`127.0.0.1:9333`), and live cloud collector runs.
- **Lean Context (`D-135`):** Never feed out-of-scope logs or scratch docs to auditors.
- **Provider-Before-Model Routing (`D-136`/`D-137`):** Exhaust alternate providers for the primary model before stepping down; mechanical tasks use `Muse Ember 1.1` (`max`).
- **Zero Raw Secrets:** Never print cookie values, `auth_token`, `ct0`, `twid`, or API keys to stdout, logs, or docs.
