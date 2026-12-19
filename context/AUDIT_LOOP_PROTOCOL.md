# Mandatory Audit Loop Protocol (`D-126`) & 2× Consecutive Honest >= 9.9/10 Release Gate (`D-127`)

**Version:** `v1.6`  
**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat, 2026-12-18)  
**Owner:** Gemini (Primary Codebase & Context Owner) + All T3 Code Auditors (`Gemini 4 Helium` (`antigravity/gemini-helium`, `xhigh`) starting Loop 23+ per `D-132`; temporary fallback `SubQ Savant 1.4` (`max`) ONLY when Helium 5h quota runs out)  
**Companion Docs:** [`context/AUDIT_LOOP_LOG.md`](AUDIT_LOOP_LOG.md) (permanent ledger & streak counter), [`docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`](../docs/T3-SYNC-AND-AUDIT-PROTOCOL.md) (`D-119`/`D-120` 3-way SHA lock), [`project intelligence.md`](../project%20intelligence.md) (`D-118`, `D-119`, `D-124`, `D-126`, `D-127`).

> **Invocation Rule:** Read and execute this protocol **BEFORE EVERY SINGLE AUDIT ROUND** without miss, exception, or shortcut. Skipping any rule below invalidates the audit round and resets affected streaks to `0/2`.

---

## 1. The Four Mandatory Audit Loop Rules (`D-126`)

### Rule 1 — Latest Product + Latest Full Context Lock (`D-119` + `D-120`)
Every T3 auditor MUST receive the **absolute latest working product** AND read the **absolute latest living context docs in full** before auditing a single line or endpoint:
1. **3-Way Single-SHA Lock:** Verify that **Gemini VM**, **GitHub `origin/master`**, and **Bharat's Windows 11 laptop** (`C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`) are on the **exact same 40-character commit SHA** with zero uncommitted context-doc drift.
2. **Fresh Clean Artifacts on Disk:** All compiled Go binaries (`bin/ti-core.exe`, `bin/ti-bridge.exe`, `bin/ti-mcp.exe` with `vcs.modified=false`), built extension bundle (`dist/worker.js`, `dist/app.js`, etc.), and installed Windows Scheduled Tasks must match that locked state. When compiled Go binaries are committed in Commit #2 immediately after source Commit #1 (standard clean-build flow), `go version -m` `vcs.revision` matches the parent source commit SHA (Commit #1) while `vcs.modified=false` and `git diff --name-only <parent> HEAD` contains only `bin/*.exe`.
3. **Full Global Context Read (Zero Truncation):** Every auditor MUST read ALL latest global context docs in full before starting:
   - `CONTEXT_INDEX.md`
   - `project intelligence.md`
   - `project&session notes.md`
   - `context/USER_PROMPTS_VERBATIM.md`
   - `context/LIVING_PLAN_AND_BRAINSTORM.md`
   - `context/RAM_AND_CPU_PLAN.md`
   - `context/AUDIT_LOOP_PROTOCOL.md` (this file)
   - `context/AUDIT_LOOP_LOG.md`
   - `docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`
   - Active feature plans relevant to the round (`context/x-listening-initial-plan.md`, `context/X_BOOKMARKS_INITIAL_PLAN.md`, `context/LINKEDIN_INITIAL_PLAN.md`).
4. **Full Work-Area Docs Read (Zero Truncation):** Every auditor MUST read the **absolute latest owning `work areas/*.md` files** for its assigned work areas (and adjacent cross-cutting areas) completely from start to finish before running any probe.

### Rule 2 — Mandatory Independent Gemini Empirical Audit (`D-124`)
At **every single audit round**, aside from T3 workers, **Gemini itself MUST run its own independent adversarial empirical audit and gap hunt without being asked**:
- Never treat T3 Code auditor reports as sufficient on their own.
- Gemini (Neon) independently audits live runtime behavior, SQLite state, HTTP/MCP endpoints, scheduled task state, extension dist/UI behavior, binary hygiene, RAM/CPU footprint, and doc-vs-reality parity against every active directive (`D-001`–`D-129+`).
- **Mandatory Bharat Disappointment Hunt (2026-12-18 20:24 IST):** At **every single self-audit loop**, Neon MUST explicitly hunt and ask: ***"Are there any gaps that would disappoint Bharat?"*** — never rubber-stamping a green checklist.
- Both Gemini's independent score AND the T3 auditor score (`SubQ Savant 1.4 max` starting Loop 16+; `DeepSeek 4.1 Flash max` through Loop 15) are logged separately per work area in [`context/AUDIT_LOOP_LOG.md`](AUDIT_LOOP_LOG.md).

### Rule 3 — Relentless Empirical Live Gap Hunting (Zero Code-Only Audits)
Every single gap MUST be **empirically looked for, relentlessly hunted for, and proven live** — **NEVER** merely inferred from code inspection, unit test mocks, or file-existence checks:
- **Live Proof Standard:** Hit real loopback HTTP (`:3011`), real Streamable HTTP `POST /mcp`, real stdio `ti-mcp.exe`, real SQLite (`ti.sqlite` via read-only/temp copy or Core API), real Windows Scheduled Tasks (`Get-ScheduledTask` / `Get-ScheduledTaskInfo`), real `cloud-x-feed` branch artifacts, real disk media files, real Brave extension behavior, and real RAM/CPU process measurements.
- **Adversarial Mindset:** Actively try to break the system the way Bharat will actually encounter it (cold start, idle 60s+, rate limits, offline/reconnect, multi-image posts, long videos, stale refs, bad inputs, error banners, restart recovery).
- **Zero False Credit:** A green build, passing unit test, or clean diff proves *intent*, never *runtime reality*. Never declare a gap closed without live post-deploy empirical evidence on the locked SHA.

### Rule 4 — 100% Full A-to-Z Reading of Every T3 Final Response
Both **Gemini** and **every subagent handling T3 threads** MUST read every T3 final response **100% full A-to-Z**:
- Every single character, from byte 0 to EOF (`textTruncated: false`, `hasMore: false`).
- **Zero truncation**, **zero summary-only shortcuts**, **zero "skim the top/bottom"**, **zero workarounds**, **zero excuses**.
- If a tool response paginates or truncates a T3 thread message, fetch every remaining page/chunk before synthesizing, scoring, or filing fixes. Acting on a partial T3 response is a protocol violation.

---


### Rule 5 — Gap-Only Third-Party Audit Reporting (`D-131`, 2026-12-19)
Third-party T3 auditors relentlessly and empirically hunt for gaps that would disappoint Bharat and report **ONLY**:
1. Gaps found, severity (`P0`/`P1`/`P2`/`P3`), and exact empirical evidence/commands/outputs.
2. Honest numerical scores (`0.0–10.0`) per assigned work area.
- **NEVER ask third-party auditors for fix suggestions** (Neon plans all fixes; Neon's own self-audit is exempt).
- Log every loop's number, locked SHA, and scores contemporaneously in overwrite-in-place `context/AUDIT_LOOP_LOG.md` (and `context/NEON_SELF_AUDIT.md`).

### Rule 6 — GitHub MCP Push-First Execution (`D-133`, 2026-12-19)
- Neon pushes ALL pure documentation edits and source-code edits directly via GitHub MCP (`push_files` / `create_or_update_file`) — never delegating doc or source authoring to `TI Glm`.
- Local audit threads simply run `git pull --ff-only origin master` to receive the exact locked SHA.
- `TI Glm` is strictly reserved for Windows-only execution (compiling `bin/*.exe` with `vcs.modified=false`, `npm run build` for `dist/`, Windows test suites, restarting `\TweetIntelBridge`, live `:3011` probes, and live mutations on gitignored `data/ti.sqlite`).

---

## 2. The 2× Consecutive Honest >= 9.9/10 Release Gate (`D-127`, Updated 2026-12-18 20:24 IST)

**Single Mandatory Stop Condition:** NEVER stop working, declare victory, or end audit rounds until **ALL auditors (both Neon's independent adversarial self-audit AND SubQ Savant 1.4 `max` third-party audits)** honestly give **`>= 9.9 / 10`** to **EVERY SINGLE active work area (`A`–`J` + `X-BM`)** **TWO CONSECUTIVE ROUNDS in a row** (not once). Continue autonomously through build → deploy → audit loops until this stop condition arrives.

| Requirement | Threshold |
|---|---|
| **Auditors Required per Area per Round** | **ALL auditors:** T3 Reasoning Auditor (`SubQ Savant 1.4` `max` starting Loop 16+; fallback `Gemini 4 Hydrogen` `high` -> `DeepSeek 4.1 Flash` `max`) **AND** Neon Independent Adversarial Self-Audit (`D-124`) |
| **Required Score per Area** | **`>= 9.9 / 10`** from SubQ Savant 1.4 (`max`) **AND** **`>= 9.9 / 10`** from Neon |
| **Consecutive Streak Required** | **`2` consecutive full audit rounds** (`2/2 CERTIFIED`) on locked, clean SHAs with live empirical proof |
| **P0 / P1 / P2 Open Gaps Allowed at >= 9.9/10** | **`0` P0, `0` P1, `0` unaddressed P2**; zero doc overclaims; zero untested live surfaces; zero gaps that would disappoint Bharat |

### Streak Reset & Honesty Rules
1. **Strict Reset:** If ANY auditor (SubQ Savant 1.4 `max` OR Neon) scores an area **`< 9.9`** (e.g., `9.8/10`) or discovers a live gap, that area's consecutive streak immediately resets to **`0/2`**.
2. **Mandatory Self-Audit Disappointment Hunt:** At every single self-audit loop, Neon must explicitly hunt and ask: ***"Are there any gaps that would disappoint Bharat?"***
3. **Code-Change Re-Verification:** Any code change touching an area (or shared core/infra affecting it) requires fresh empirical verification in the next round; a prior `>= 9.9/10` cannot be carried forward blindly over unverified code changes.
4. **Zero Grade Inflation:** Neither Neon nor SubQ Savant may round up a `9.5` or `9.8` to `>= 9.9/10` to finish early. A `>= 9.9/10` means: if Bharat opens the app, runs any MCP query, inspects Task Manager, or checks logs right now, he encounters **zero defects, zero surprises, and zero missing capabilities** across every facet of that area's `What "Done" looks like` and `All user standards`.
5. **Automatic Loop Continuation (`D-099`, `D-105`):** While ANY area has streak `< 2/2`, do NOT pause or ask Bharat whether to continue — continue autonomously through build → deploy → audit loops until this stop condition arrives.

---

<!-- WAVE75_T3_ROUTING_START -->
## 2A. Approved T3 Model Routing Policy (`D-132`, Updated 2026-12-19)

- **Rationale:** `SubQ Savant 1.4` is much more reliable and gets things done vs DeepSeek with only marginal reasoning loss; DeepSeek is still stronger for creative reasoning but ~10× slower.
- **Provider-Before-Model Fallback Rule (2026-12-18, PERMANENT):** When a model's usage or quota runs out on the current provider, switch to another available provider offering the **same model** first before falling back to a different model in the routing chain (e.g., exhaust alternate providers for SubQ Savant 1.4 — `opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4` — before stepping down to Gemini 4 Hydrogen).
- **Fast / mechanical tasks (builds, deploys, fixes, doc sync, tests):**
  1. **1st:** `Muse Ember 1.1` (`opencode/muse-ember-1.1-free`, `variant="max"`) — exhaust other providers offering Muse Ember 1.1 first if quota runs out
  2. **Fallback:** `SubQ Savant 1.4` (`opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`, `variant="high"`)
- **Reasoning / audits / best-effort (starting Loop 16+):**
  1. **1st (`D-132`):** `Gemini 4 Helium` (`antigravity/gemini-helium`, `thought_level="xhigh"`)
  2. **Temporary fallback (ONLY when Helium 5-hour quota runs out):** `SubQ Savant 1.4` (`opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`, `variant="max"`)
  3. **NEVER revert `Gemini 4 Helium` to `Gemini 4 Hydrogen`.**
<!-- WAVE75_T3_ROUTING_END -->

---

## 3. Pre-Audit Flight Checklist (Run Before Every Round)

Complete every box **in order** before sending a single message to any T3 auditor:

- [ ] **Step 1 — Code & Docs Committed:** All wave fixes, binaries (`vcs.modified=false`), extension `dist/`, and updated living context docs are committed cleanly on `master`.
- [ ] **Step 2 — 3-Way SHA Lock (`D-119`/`D-120`):**
  - VM `git rev-parse HEAD` == `<LOCKED_SHA>`
  - GitHub `origin/master` == `<LOCKED_SHA>`
  - Laptop `git rev-parse HEAD` == `<LOCKED_SHA>` (and `git status -s` clean for context/tracked files)
- [ ] **Step 3 — Live Laptop Services Current:** `\TweetIntelBridge` running the `<LOCKED_SHA>` binary under Task Scheduler (`State=Running`, `RestartOnFailure=999`); extension reloaded/verified on `<LOCKED_SHA>` `dist/`.
- [ ] **Step 4 — Auditor Assignment Verified:**
  - `SubQ Savant 1.4` (`opencode/subq-savant-1.4-free`, **`max`** effort starting Loop 16+; fallbacks: `Gemini 4 Hydrogen` `thought_level="high"` -> `DeepSeek 4.1 Flash` `max`) on active audit threads:
    - Thread `08c3f068-7074-4642-8c62-a46249faed4d` → Areas **A, D, I** (and **J** or dedicated Area J thread once LinkedIn ships)
    - Thread `5e9cc145-1da4-4205-b36b-611042907bb0` → Areas **B, C, F, H**
    - Thread `c1919447-3f4f-4767-8500-9751ace52bd3` → Area **E**
  - Gemini Independent Empirical Audit (`D-124`) covering **ALL active areas** (`A`–`I`, + `J` when active) + **Area G** (protocol/doc integrity).
- [ ] **Step 5 — Mandatory Prompt Header Attached:** Every T3 auditor prompt starts verbatim with the §4 Pre-Flight Lock block below.

---

## 4. Mandatory T3 Auditor Prompt Header (Copy Verbatim Every Round)

```text
PRE-FLIGHT SHA, FULL-CONTEXT & EMPIRICAL AUDIT LOCK (MANDATORY — D-119 / D-126 / D-127):
1. SHA LOCK: Verify `git rev-parse HEAD` equals `<EXACT_40_CHAR_SHA>` and `git status -s` has zero stale context-doc drift. If HEAD does not match `<EXACT_40_CHAR_SHA>`, STOP IMMEDIATELY and report the mismatch.
2. FULL CONTEXT READ (NO TRUNCATION): Read ALL latest global context docs IN FULL before auditing:
   - `CONTEXT_INDEX.md`
   - `project intelligence.md`
   - `project&session notes.md`
   - `context/USER_PROMPTS_VERBATIM.md`
   - `context/LIVING_PLAN_AND_BRAINSTORM.md`
   - `context/RAM_AND_CPU_PLAN.md`
   - `context/AUDIT_LOOP_PROTOCOL.md`
   - `context/AUDIT_LOOP_LOG.md`
   - `docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`
   - Plus EVERY latest `work areas/*.md` file for your assigned areas and adjacent cross-cutting areas.
3. EMPIRICAL LIVE PROOF ONLY (RULE 3): Hunt relentlessly for gaps by testing the LIVE product (live HTTP/MCP endpoints, live SQLite DB, live binaries/RAM, live Scheduled Tasks, live cloud-x-feed, live media files, live UI/extension). NEVER score or clear an item based on code inspection alone.
4. HONEST >= 9.9/10 STANDARD (D-127): Score each assigned work area honestly out of 10.0 with explicit P0/P1/P2 gap lists and exact empirical proof commands/outputs. Explicitly hunt for any gap that would disappoint Bharat. Do NOT inflate scores — a >= 9.9/10 requires 0 P0, 0 P1, 0 unaddressed P2, and live-proven parity with every requirement in the owning work area doc.
```

---

## 5. Post-Round Mandatory Closure Steps

1. **Read 100% Verbatim (Rule 4):** Read every T3 auditor response from first character to last (`textTruncated: false`, `hasMore: false`). Record confirmation (`Full A-to-Z Read: YES`) in `context/AUDIT_LOOP_LOG.md`.
2. **Execute & Record Gemini Independent Audit (Rule 2):** Run Gemini's independent live empirical probes and assign Gemini's honest per-area scores.
3. **Update `context/AUDIT_LOOP_LOG.md` (Overwrite-in-Place):** Overwrite `context/AUDIT_LOOP_LOG.md` in place with the prior-vs-current round T3 Auditor + Neon scores, locked SHA, updated `2× >= 9.9/10` streak counters, and primary gaps (zero appended past-audit prose).
4. **Gate Decision (`D-127`):**
   - If **ANY** area has streak `< 2/2` → Immediately launch the next fix wave + deploy + SHA lock + next audit round.
   - Only when **EVERY** active area shows **`2/2 CERTIFIED`** from **BOTH** T3 Reasoning Auditor (`max`) and Gemini → Release Gate PASSED.

---

## 6. Version History

| Version | Date | Summary |
|---|---|---|
| `v1.0` | `2026-12-18` | Initial permanent codification of Bharat's 4-rule Audit Loop Protocol (`D-126`) and 2× Consecutive Honest 10/10 Release Gate (`D-127`). |
| `v1.1` | `2026-12-18` | Added mandatory overwrite-in-place persistence rule for `context/NEON_SELF_AUDIT.md` and `context/AUDIT_LOOP_LOG.md` (zero appended past-audit history). |
| `v1.2` | `2026-12-18` | Recorded Bharat's approved T3 Model Routing Policy override: `Muse Ember 1.1` (`max`) -> `SubQ Savant 1.4` (`high`) for fast/mechanical; `SubQ Savant 1.4` (`max`) -> `Gemini 4 Hydrogen` (`high`) -> `DeepSeek 4.1 Flash` (`max`) for reasoning/audits starting Loop 16+. |
| `v1.3` | `2026-12-18` | Added Bharat's **Provider-Before-Model Fallback Rule**: when a model's usage/quota runs out on the current provider, exhaust alternate providers for the **same model** first (e.g., `opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`) before stepping down to the next model (`Gemini 4 Hydrogen`). |
| `v1.5` | `2026-12-19` | Codified `D-131` (Gap-Only Third-Party Audit Reporting), `D-132` (`Gemini 4 Helium` `xhigh` primary auditor with `SubQ Savant 1.4` `max` 5h-quota fallback), and `D-133` (GitHub MCP Push-First rule). |
| `v1.6` | `2026-12-19` | Wave 98B restoration: re-established `v1.5` from `15f84c0`, re-confirmed Rule 5 (`D-131`) and Rule 6 (`D-133`, `TI Glm` strictly Windows-only), and cleaned §2A routing (primary auditor `Gemini 4 Helium` `xhigh`; 5h-quota fallback `SubQ Savant 1.4` `max`; mechanical execution `Muse Ember 1.1` `max` → `SubQ Savant 1.4` `high`, never Helium). |
| `v1.4` | `2026-12-18` | **Bharat 20:24 IST `D-127` Update:** Single mandatory stop condition set to **`>= 9.9 / 10` TWO CONSECUTIVE ROUNDS** across EVERY SINGLE work area from ALL auditors (both Neon independent adversarial self-audit AND SubQ Savant 1.4 `max`), plus mandatory self-audit question *"Are there any gaps that would disappoint Bharat?"* and autonomous build → deploy → audit looping. |

## Mandatory Neon Self-Audit Persistence Rule (Overwrite-in-Place)

- After EVERY Neon self-audit loop (Rule 2), Neon MUST save the complete self-audit in **`context/NEON_SELF_AUDIT.md`** titled **`# Neon Self-Audit Loop #`** with honest empirical scores across every work area (A-J + added scopes) and exact proven gaps.
- **Overwrite in full every loop**: Replace the entire previous contents of both `context/NEON_SELF_AUDIT.md` and `context/AUDIT_LOOP_LOG.md` each round (zero appended past-audit history; `AUDIT_LOOP_LOG.md` retains only the live Section 1 prior-vs-current streak table).
- **Context System First (Never Native Memory Alone)**: Every directive, score, plan change, or audit finding MUST be written into the living context document system, never left only in Gemini native memory.
