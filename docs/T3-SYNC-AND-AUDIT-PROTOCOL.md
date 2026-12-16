# T3 Code Three-Way Sync & Mandatory Audit Protocol (`D-119` + `D-120`)

**Status:** MANDATORY, PERMANENT, NON-NEGOTIABLE (mandated by Bharat, 2026-12-17)  
**Scope:** Every T3 Code thread (auditor, builder, verifier, steward, deploy) and every sync between the **Gemini VM**, **GitHub (`origin/master`)**, and **Bharat's Windows 11 laptop** (`C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`).

---

## 1. Zero-Prompt Three-Way Git Auto-Sync Protocol (`D-120`)

Syncing the repository between the **VM**, **GitHub (`origin/master`)**, and **Bharat's Windows 11 laptop** MUST happen automatically with **zero confirmation / Allow popups** in the Gemini UI and **zero destructive git commands**:

### A. Gemini VM Sync (Never Triggers UI Confirmation Prompts)
- **FORBIDDEN in VM bash:** `git reset --hard`, `git clean -fd`, `git push --force`, `rm -rf`.
- **REQUIRED VM fast-forward/re-sync command:**
  ```bash
  git add -A && git stash push -m "auto-sync" || true
  git fetch origin master && git checkout -B master FETCH_HEAD && git rev-parse HEAD
  ```
- Verify the resulting commit hash matches `origin/master` before doing any work or generating any patch.

### B. Windows 11 Laptop Sync (via T3 Code Deploy Thread `TI Glm`)
- Pull cleanly without force or destructive resets:
  ```powershell
  git fetch origin master
  git pull --ff-only origin master
  git rev-parse HEAD
  ```
- Stage only explicit/intended files (`git add ...`), commit cleanly (`git commit -m "..."`), rebuild Go binaries **post-commit** if binaries are part of the wave (or commit binaries with clean `vcs.modified=false`), and push cleanly (`git push origin master`).
- Never leave uncommitted drift on `master` after a deploy or docs sync.

### C. Three-Way Lock Verification
A sync is **NOT complete** until all three environments report the **exact same 40-char commit SHA**:
1. **GitHub `origin/master`** (`git rev-parse origin/master`)
2. **Bharat's Windows 11 laptop** (`C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` -> `git rev-parse HEAD`)
3. **Gemini VM checkout** (`git rev-parse HEAD`)

---

## 2. Mandatory Single-SHA Pre-Flight Lock for ALL T3 Threads (`D-119`)

**NEVER** launch, message, or steer **ANY** T3 Code thread (auditor, builder, verifier, or steward) until ALL of the following pre-flight checks are verified true:

1. **Latest Context Docs Already Landed on Disk:** Every updated living context document (`project intelligence.md`, `project&session notes.md`, `context/USER_PROMPTS_VERBATIM.md`, `context/LIVING_PLAN_AND_BRAINSTORM.md`, `context/RAM_AND_CPU_PLAN.md`, `CONTEXT_INDEX.md`, `docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`, and all touched `work areas/*.md`) is **already committed, pushed to `origin/master`, and pulled onto Bharat's laptop**.
2. **Exact Same SHA Everywhere:** VM, GitHub `origin/master`, and Bharat's laptop are verified on the **exact same `HEAD` SHA** (`<EXPECTED_SHA>`).
3. **Zero Steering Against Stale Disk State:** Never tell an active or new T3 thread to "read the latest context docs" if those edits only exist in the VM or have not yet landed in `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` on Bharat's laptop.

---

## 3. Mandatory Prompt Header for Every T3 Audit / Work Thread

Every prompt sent to ANY T3 Code thread MUST include this mandatory verification and full-context-read block at the top:

```text
PRE-FLIGHT SHA & CONTEXT LOCK (MANDATORY — D-119):
1. Verify `git rev-parse HEAD` equals `<EXACT_40_CHAR_SHA>` and `git status -s` has no stale context-doc drift. If HEAD does not match `<EXACT_40_CHAR_SHA>`, STOP IMMEDIATELY and report the mismatch instead of running against stale files.
2. Read ALL of the following latest living context documents IN FULL before starting your audit or implementation so you compare the live product against 100% of Bharat's intent, standards, and open loops (vertically and horizontally deep — never narrow):
   - `CONTEXT_INDEX.md`
   - `project intelligence.md`
   - `project&session notes.md`
   - `context/USER_PROMPTS_VERBATIM.md`
   - `context/LIVING_PLAN_AND_BRAINSTORM.md`
   - `context/RAM_AND_CPU_PLAN.md`
   - `docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`
   - Every `work areas/*.md` file owned by your scope (and adjacent cross-cutting areas).
```

---

## 4. T3 Model & Effort Policy (Locked)

- **Deep Reasoning, Audits, Open-Ended & Best-Effort Tasks:** **DeepSeek 4.1 Flash** (`perch` / `openrouter-deepseek-deepseek-v4-1-flash-crusoe` or `opencode/deepseek-v4.1-flash-free` or `freepi/deepseek-v4.1-flash`) on **`max` effort** (NEVER `high`).
- **Fast Mechanical / Build / Verification Tasks:** **Muse Ember 1.1** (`opencode/muse-ember-1.1-free`) on **`max` effort** (fallback: DeepSeek 4.1 Flash `max`).
- **Full-Text Read Discipline:** Always read every T3 thread's final response **100% verbatim** (`textTruncated: false`, `hasMore: false`) — never summarize or truncate findings.
