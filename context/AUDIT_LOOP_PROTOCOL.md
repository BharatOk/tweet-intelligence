# Mandatory Audit Loop Protocol (`D-126`) & 2x Consecutive Honest >= 9.9/10 Release Gate (`D-127`)

**Version:** `v2.0`
**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat)
**Owner:** Gemini (Primary Codebase & Context Owner) + all T3 Code auditors

> **Invocation Rule:** Read and execute this protocol **BEFORE EVERY SINGLE AUDIT ROUND** without miss, exception or shortcut. Skipping any rule invalidates the round and resets affected streaks to `0/2`.

## 1. The Mandatory Audit Loop Rules (`D-126`)

### Rule 1 - Latest Product + Latest Full Context Lock (`D-119` + `D-120`)
1. **3-Way Single-SHA Lock:** Gemini VM, GitHub `origin/master` and Bharat's Windows 11 laptop must be on the exact same 40-char commit SHA with zero uncommitted context-doc drift.
2. **Fresh clean artifacts:** all Go binaries (`vcs.modified=false`, 2-commit provenance: source commit then binary-only rebuild), built `dist/`, and installed `\TweetIntel*` tasks match that locked state.
3. **Lean auditor context (`D-135`):** auditors receive ONLY `project intelligence.md` + their assigned `work areas/*.md` file(s). NEVER feed `context/NEON_SELF_AUDIT.md`, `context/AUDIT_LOOP_PROTOCOL.md`, `context/RAM_AND_CPU_PLAN.md`, `context/AUDIT_LOOP_LOG.md`, or ANY unneeded file (prevents context rot).
4. **Full read:** every assigned file is read completely from start to finish before any probe.

### Rule 2 - Mandatory Independent Gemini Empirical Audit (`D-124`)
At every round, Gemini (Neon) MUST run its own independent adversarial empirical audit without being asked, and explicitly hunt: ***"Are there any gaps that would disappoint Bharat?"*** Never rubber-stamp a green checklist.

### Rule 3 - Relentless Empirical Live Gap Hunting (Zero Code-Only Audits)
Every gap must be proven live: real loopback HTTP (`:3010`/`:3011`), real Streamable HTTP `POST /mcp`, real stdio `ti-mcp.exe`, real SQLite, real scheduled tasks, real disk media, real RAM/CPU measurements. A green build or passing unit test proves intent, never runtime reality.

### Rule 4 - 100% Full A-to-Z Reading of Every T3 Final Response
Read every auditor response byte 0 to EOF. Zero truncation, zero summary-only shortcuts, zero workarounds.

### Rule 5 - Gap-Only Third-Party Audit Reporting (`D-131`)
Third-party auditors report ONLY gaps (severity `P0`-`P3`, exact evidence) and honest scores `0.0-10.0`. They NEVER propose fixes (Neon plans all fixes; Neon's own self-audit is exempt).

### Rule 6 - GitHub MCP Push-First Execution (`D-133`)
Use the GitHub MCP push-first for repo operations. `TI Glm` is strictly Windows-only.

## 2. The 2x Consecutive Honest >= 9.9/10 Release Gate (`D-127`)
- **Single mandatory stop condition:** never stop until ALL auditors (Neon self-audit AND the third-party auditors) honestly give `>= 9.9/10` to EVERY work area (`A`-`J` + `X-BM`) TWO CONSECUTIVE ROUNDS in a row.
- **Strict reset:** any area `< 9.9` or any live gap resets that area's streak to `0/2`.
- **Zero grade inflation:** `>= 9.9` means Bharat could open the app, run any MCP query, inspect Task Manager or check logs right now and find zero defects, zero surprises and zero missing capabilities.
- Overwrite `context/AUDIT_LOOP_LOG.md` and `context/NEON_SELF_AUDIT.md` in place every round (zero appended history).

## 2A. Auditor Routing (`D-136`, supersedes `D-132` for Tweet Intelligence)
- **Primary auditors:** **3 Gemini Tasks web threads with `Neon` as the selected model** - create, steer and message those threads.
- **Full fallback auditor:** T3 **`SubQ Savant 1.4` (`max`)** - unchanged.
- **Mechanical / non-open-ended execution** (builds, deploys, file writes, doc sync): `opencode/muse-ember-1.1-free` (`max`), fallback `SubQ Savant 1.4` (`high`). Never use the reasoning auditors for mechanical work.
- **Provider-before-model fallback (PERMANENT):** when a model's quota runs out on one provider, exhaust other providers offering the same model first (`opencode/subq-savant-1.4-free` -> `subq/subq-savant-1.4` -> `freeai/subq-savant-1.4`).
- **`Gemini 4 Helium` is NOT an auditor for Tweet Intelligence.**

## 3. Pre-Audit Flight Checklist
- [ ] 3-way SHA lock verified (`D-119`).
- [ ] Binaries `vcs.modified=false` at the locked source SHA; `dist/` rebuilt; tasks registered.
- [ ] Lean context prepared: `project intelligence.md` + assigned `work areas/*.md` ONLY (`D-135`).
- [ ] Assigned files read fully; previous round's log read.
- [ ] Live probes planned per assigned area (HTTP, MCP, SQLite, tasks, RAM).

## 4. Mandatory T3 Auditor Prompt Header (copy verbatim every round)
> You are auditing Tweet Intelligence at locked SHA `<SHA>`. Read ONLY `project intelligence.md` and your assigned `work areas/<area>.md` - do NOT request or accept `NEON_SELF_AUDIT.md`, `AUDIT_LOOP_PROTOCOL.md`, `RAM_AND_CPU_PLAN.md` or `AUDIT_LOOP_LOG.md`. Hunt empirically for gaps that would disappoint Bharat. Report ONLY gaps (severity + evidence) and an honest score per area (`D-131`). Do not propose fixes.

## 5. Post-Round Mandatory Closure Steps
1. Neon merges scores, plans fixes, builds, deploys.
2. Overwrite `AUDIT_LOOP_LOG.md` and `NEON_SELF_AUDIT.md` in place.
3. Update `project intelligence.md` / `project&session notes.md` only when a durable fact changes.
4. Start the next round; never pause for permission while the gate is unmet.

## Tasks Protocol (Verbatim)

Step 1: Create 'ACTIVE_PLAN.md' (edit it when looping). An Insanely, Deeply Comprehensive, Non-surface level, and, Super- Sophisticated living Plan file

Step 2: Research

Step 3: Follow the current ACTIVE_PLAN.md. When in loop, execute what the latest plan version changed.

Step 4: Make/Edit the deliverable(s), and add/update the version number to deliverable file(s) header. (# {Deliverable_Name}.md — v{N})

Step 5: 
5.1: Read every context doc 
5.2: Perform adversarial self-audit to compare all user intentions with empirical deliverable(s), and create/over-write in place "Neon-Adversarial-Self-Audit.md" with version number in header.
5.3: Use Github MCP to git push project dir to master
5.4: Hardcoded External auditor audit protocol: 
 Using t3 tools, tell External auditor xHigh to- 
 - git pull repo, check repo SHA to verify latest. 
 - External auditor must read every context system doc, verbatim_prompts.md, & ACTIVE_PLAN.md before starting audit to deeply understand Bharat's every single intention/end-goals 
 (what External auditor does not : A. any doc outside it's intent scope) 
 - External auditor reads deliverables to Hunt empirically for every single gap,   comparing every Nuanced user intention vs the deliverables.
- Tell external auditor to report every single gap in each 'user-intention-area/deliverable-area', and have it give a score between 0-100 to each 'area' in the deliverable, along with empirical evidence, reason for the score, and have it list every single exact plan-adjustment/next-meta-step that would make that area score go to 100 and Exceed Bharat's expectations by at least 50x  based on Bharat's every intention/end-goal.

Step 6: Read External auditor full response verbatim

Step 7: Log the precise audit loop no. and the audit details in audit_log.md

Step 8: Loop back to 'Step 1', update ACTIVE_PLAN.md according to the Full content of both the latest 'Neon-audit', & External auditor latest full response. And update it's version in header (# ACTIVE_PLAN — v{N})


Go hard. Exceed my expectations 50x

after every self, and External auditor audit loop, and active plan update- execute what the active plan changes and work through each step though 'Step 8' - 

Rules: 
- Inside a loop, Updating the deliverable without doing the work, or 'skipping-a-step/doing-any-shortcut-at-all' is cheating/failure.(And we don't want that)
- Keep looping autonomously through all subsequent loops until the stop condition is met. Stop condition: External auditor scores >96 on every area. Do not stop until then.
