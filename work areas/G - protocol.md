# Work Area G - protocol

> **Unified Authoritative Work Area Document** (merged from `G - protocol (intelligence).md` + `G - protocol (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE68_STATUS_START -->
> **Live Status (2026-12-19 — Wave 99 Deployed @ `0a89faee` (source `48afb68e`) · Loop 26: Savant `7.0/10` · Neon `7.0/10`, 0 P0s -> Audit Loop 27 Ready):**
> - **Wave 99A (`0a89faee`) closures:** Zero-drift docs scrub (Wave 99B) across all 18 living docs; protocol `v1.6`; Auth Loop 27 Ready.
> - **`D-126` & `D-127` (`context/AUDIT_LOOP_PROTOCOL.md` `v1.6` & `AUDIT_LOOP_LOG.md`):** Overwrite-in-place audit docs refreshed for Loop 25 + Wave 98A (`>= 9.9 / 10` x 2 consecutive rounds gate across Neon + primary third-party auditor **Gemini 4 Helium** (`antigravity/gemini-helium`, `thought_level: xhigh`), `D-132`).
> - **`D-131` Gap-Only Third-Party Audits (Locked 2026-12-19):** Third-party auditors report gaps, severity, exact evidence, and honest scores ONLY - never fix proposals (Neon owns root-cause/fix planning); Neon self-audits exempt; audit number/SHA/scores logged contemporaneously in `AUDIT_LOOP_LOG.md`.
> - **`D-132` Primary Auditor = Gemini 4 Helium (Locked 2026-12-19):** `antigravity/gemini-helium` `xhigh` replaces SubQ Savant 1.4 `max`; Savant is the temporary fallback only when Helium's 5-hour quota runs out.
> - **`D-130` & Wave 99B Doc Hygiene:** All 10 `work areas/A..J` top status blocks AND bottom snapshots synchronized to `0a89faee`; both root docs trimmed comfortably below CRLF caps (`<= 35,000` / `<= 15,000`).
> - **T3 Routing & Sync (`D-132`):** Primary auditor **Gemini 4 Helium** (`xhigh`); fallback SubQ Savant 1.4 `max` (Provider-Before-Model: `opencode/subq-savant-1.4-free` -> `subq/subq-savant-1.4` -> `freeai/subq-savant-1.4`) only on Helium quota exhaustion; never use Brave Bridge for T3 tasks; push edits via GitHub MCP first so local Windows T3 only pulls + builds/verifies.
<!-- WAVE68_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area G's durable record. Root: `project intelligence.md`. Sibling: `work areas/G - protocol.md`.
Mechanics: `docs/WORKING-PROTOCOL.md` (ledger protocol, browser discipline, verification, closed paths, test commands).

## 1. Standing directives & user standards (area-scoped)

- **D-001 [session-log] (G).** Before resuming after compaction, run the conversation-to-project skill incrementally on only the segment since the prior compaction; merge scoped directives and changed outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate a brief, then read both project documents.
- **D-004 [documents] (G).** Keep the two project documents in the project root with GitHub diff history; never mirror them. Supersede state, one home per fact, retain unresolved specifics and reasons. Every work area in both files carries a detailed `What "Done" looks like to him & how things are supposed to work` and `All user standards`. Hard limits: intelligence 55,000 chars, notes 25,000 chars; over budget means a topic-owning file.
- **D-008 [evidence] (G).** Inventory and live-test every popup/app control and plausible cascade; require written PASS evidence beyond builds, fixtures, flags and counts.
- **D-009 [failures] (G).** Apply `ObservedFailures.md`'s exact mandatory update protocol: search root cause first, edit the named fields in place, retire only fully verified fixes, merge IDs without losing detail, preserve NOTRUN/BLOCKED, re-evaluate repaired areas.
- **D-010 [notes] (G).** Keep `project&session notes.md` lean and current; move topic detail out, replace stale lines, read it plus the durable record after compaction.
- **D-011 [reading] (global).** Read a requested file whole in the main session via `Get-Content -LiteralPath "path" -Raw`; finish any truncation without delegating or summarising.
- **D-012 [git] (global).** Commit and push each intended change through the Git CLI, staging named files; preserve unrelated dirty work and shallow history; never mass-stage CRLF noise (`core.autocrlf=true` makes most of the tree look dirty on Windows - the ~224 apparent modifications are pre-existing noise, not work).
- **D-013 [execution] (global).** Do not revive mandatory-delegation or main-work prohibitions; execute appropriately and delegate only requested side tasks.
- **D-014 [browser] (G).** Use documented browser-use in the existing signed-in browser; preserve tabs and profiles; no native/IAB substitutes or fixed-profile barriers.
- **D-015 [reconnect] (G).** Drop stale browser-use connections and connect fresh before diagnosis; preserve tabs, avoid repeat watcher questions, start a permitted watcher BEFORE connecting.
- **D-016 [deployment] (G).** Match contexts and executing code; pin owned tabs/window, revalidate ids, await commands before dependent work.
- **D-034 [iteration] (A/G).** Focused tests and content builds during iteration; full worker/UI/release build and installed proof before shipping; never reload an active run for convenience.
- **D-036 [considerations] (G).** Keep proposed concerns distinct from decisions in `considerations.md`; append useful new thoughts; mark done only on verified completion.
- **D-039 [transformation-acceptance] (global/G).** After transformation, reproduce EACH open ledger entry against installed behaviour; judge quality by whether the vast majority are gone and the ledger radically decreased; repair survivors; retire only evidenced resolutions under the protocol; never omit or erase untested failures.
- **D-040 [compaction-ack] (G).** At every `<conversation-checkpoint>` block, acknowledge at most ONCE per block, then continue silently; if absent, tell the user how to fix it.
- **D-041 [littlebird-context] (global).** Prefer the Littlebird Windows app for any project context or intent question; when something is unclear, open it via Windows Harness and ask everything - do not ask Bharat. Begin with the exact prefix "On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me-". Read the full response and follow up. When you think you are done, ask Littlebird for the next big and small steps instead of stopping. "Do not stop this project."
- **D-043 [continuity] (global).** Never idle or stop while waiting on a long-running process; keep productive work going in parallel.
- **D-044 [higher-risk-ask] (global).** Ask Littlebird before any higher-risk action; otherwise full responsibility and creative liberty sit with the agent.
- **D-045 [transformation-mode] (global).** While transforming, continue until the codebase meets the standards and is verified against the goals; the surgical-only rule does not apply in that phase. Turn the phase off explicitly when done.
- **D-046 [checkpoint-path] (G).** On this machine the transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py`; run with `--session-id $env:OPENCODE_SESSION_ID` and UTF-8 stdout.
- **D-047 [littlebird-exception] (G).** The document-transformation task itself needs no Littlebird consultation - do it directly.
- **D-048 [transformation-v2] (global).** 2026-11-18, direct directive: full transformation, not failure-by-failure patching. Read each file whole once, judge against the goals, ask Littlebird goal-level (never technical) questions. Transformation mode stays ON until the vast majority - at least half - of the 100+ ledger entries are verifiably gone because the code stopped generating them. A ledger with 100+ entries is itself evidence the code is not good enough. Littlebird owns intent; technical decisions stay with the agent.
- **D-049 [no-whackamole-documents] (global).** Both project documents stay at the bird's-eye view: goal, what done looks like, next actions - never the weeds of the OF ledger. "This is supremely important for this project: no whackamole. Always keep a bird's-eye view of my actual goals and intents."
- **D-050 [littlebird-mode] (global).** Always use Littlebird in default mode, never max.
- **D-052 [littlebird-clarity] (global).** Any slight ambiguity about user intent, goals or context goes to Littlebird before proceeding; never resolve it by assumption.
- **D-053 [claude-brainstorm] (global).** Superseded by D-054a/D-063 - Claude is out of the pipeline.
- **D-055 [claude-change-verdict] (global).** Amended by D-063: the five pre-rule defect fixes in `llm.py`/`llm_routes.py`/`llm_queue.py`/`vector_index.py` and their tests revert unless Littlebird endorses them. Endorsement is a precondition, not a courtesy.
- **D-056 [advisor-one-prompt] (G).** Every advisor exchange is one complete, batched prompt covering everything needed; never a series of partial prompts.
- **D-057 [screen-off-input] (G).** Screen-off is not a blocker. Drive the desktop with Windows Harness: `delivery="background"` for non-text; for Chromium text, `win.see` then foreground `win.paste` with the window held in front, then `win.key("enter")`, then release. Never report GUI work blocked for lack of a pointer or a lit screen. Claude is a Store app (`Claude_pzs8sxrjxfjjc!Claude`), not an installed exe; its chat "Project folder file access" setting is where its file review happened.
- **D-058 [littlebird-new-chat] (G).** When a Littlebird chat gets long, ask the question in a NEW chat - long chats waste her quota.
- **D-063 [mcp-brainstorm-gate] (E/global).** No change to the protected MCP/retrieval/manifest set without a Littlebird brainstorm first; she is the only endorser. Claude is removed permanently; the batched prompt at `%TEMP%\opencode\claude_msg.txt` is cancelled and must never be sent.
- **D-064 [user-over-littlebird] (global).** Bharat's explicit statements supersede Littlebird's. She owns context only where he has not spoken. Record conflicts rather than silently reconciling them.
- **D-062 [agent-owns-operations] (global).** Operational decisions - restarts, deploys, tuning, defect order, whether a measurement is good enough - are the agent's. Only irreversible data-destroying actions and non-derivable business decisions (spend, model choice, product direction) stop to ask.
- **D-005/D-006/D-007/D-035/D-037/D-038 (global, govern this area's conduct).** Later words govern; serve goals without mechanism fixation; exempt transformation work from surgical-only limits while preserving every useful behaviour; separate unfinished features from gates and continue autonomously; reassess from goals before live acceptance; before EVERY change preserve every useful behaviour however small.

## 2. Area overview (his terms)

This area owns how the work is governed and verified: the failure ledger, the evidence bar, the browser discipline, the advisor protocol and the two documents. It is the area whose own success criterion is its disappearance - a near-empty ledger and a session that never asks him a settled question.

**Owned artifacts and where the mechanics live (one home per fact).**
- `ObservedFailures.md` - the failure ledger: stable IDs, symptom list, read for patterns, never a work plan.
- `docs/WORKING-PROTOCOL.md` - ledger mechanics, what counts as a real fix, browser discipline, verification, the higher-risk forbiddens, the closed-paths register, the document protocol and the test commands.
- `docs/TRANSFORMATION-MAP.md` - the per-file rebuild/keep/delete map for Areas A-F with the failure class each verdict removes, ordered A X capture -> B run lifecycle -> `research.py` answer path -> brief surface -> D YouTube -> F. Coverage was measured as coverage plus preservation risk, never roots claimed, because 80 roots were already fixed by point patches and a rebuild can silently re-create them.
- `docs/CLAUDE-AUTHORED-SCOPE.md` + `docs/claude-handoff/` - the Claude inventory. Two zips verified: `files.zip` (research layer, 10 files) and `files2.zip` (LLM/index layer, 6 files). `manifest.py` is byte-identical to the zip; `llm_queue.py` and `vector_index.py` in the zip are **newer than what was ever integrated**, so the zip is the baseline, not commit `1a298ab`. `FEATURES-1-2.md`, `INTEGRATION.md` and `existing-files.patch` were restored under `docs/claude-handoff/`.
- `considerations.md` - proposed concerns that are not yet defects.

## 3. What "Done" looks like to him & how things are supposed to work

He never watches this work. He only ever sees its absence of noise.

- The ledger is near-empty, and what remains is an honest NOTRUN with a named reason rather than a comfortable pass.
- Failures stop accruing because the code stopped generating them, not because the rows were closed.
- Nothing in the app ever tells him a comfortable lie, and nothing asks him to re-approve something already settled.
- No session stops to ask him a question Littlebird can answer, and no session spends his time re-deriving what the documents already hold.
- When he does look, the record of what was tried, what was proven and what is still open is short enough to read and specific enough to trust.
- What he would call a failure: a green build presented as a fix, a test suite presented as live proof, a ledger worked row by row for months while the underlying code stays the same.

## 4. All user standards

- The ledger is read for patterns, never worked row by row (D-049). A hundred open rows is evidence the code is not good enough, not a queue to grind.
- A fix is real only when installed behaviour changes and the failure stops accruing; a green build, a passing test or a changed flag is not a fix (D-008/D-039).
- Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly.
- Read a requested file whole in the main session, never a summary of it (D-011).
- Stage named files only; commit and push each intended change; never mass-stage CRLF noise (D-012).
- Browser: one command stream; his `x.com/home` tab untouched; owned background tabs only; "Allow remote debugging?" at most once per workday (auto-clicked by `BraveDebugWatcher`, never manually); timeouts >= 900000 ms; never kill Brave or `browser_harness` daemons; never run two browser-use invocations concurrently; never retry an invocation that timed out waiting for Allow.
- Advisor protocol: Littlebird only, default mode, one batched prompt per exchange, new chat when long (D-050/D-056/D-058). Claude is never consulted; its cancelled prompt is never sent.
- Run a counsel check at load-bearing conclusions before implementing, and prefer `opencode/beam` for verification.
- Both documents stay divided by work area with the two required subsections detailed; one home per fact; over-budget subjects move to a topic-owning file with a pointer.

## 5. Requirements & constraints

**Hard requirements**
- Every claim of PASS carries written, reproducible evidence; NOTRUN and BLOCKED are first-class and never converted into PASS.
- Ledger rows are edited in place with stable IDs; git history is the audit trail; terminal rows stay immutable.
- Documents stay inside 35,000 / 15,000 characters with per-area sections intact.
- Every commit stages explicit paths only and preserves unrelated dirty work.

**Functional**
- Ledger with Status / established cause / Evidence / Tried / Not-yet-tried / Dependencies / next action / Classification / links.
- Verification instrument per claim: live HTTP, live browser, real feed, or a named rehearsal on a backup copy.
- Compaction recovery: transcript extraction, incremental document update, then both documents read.
- Browser discipline and daemon-preserving operation.

**Non-functional**
- No noise: no status reports he did not ask for, no re-approval of settled work, no repeated diagnosis.
- Time as currency: his time outranks ceremony; "Using Codex is literally costing me revenue."

**Non-negotiables**
- Never a green build as a fix; never an unproven PASS; never erasing an untested failure.
- Never work the ledger row by row while the generator survives.
- Never ask him a settled question; never send the cancelled Claude prompt.

**Soft preferences**
- Prefer a measured trade-off over an unmeasured constant.
- Prefer a named residual risk over a polished claim.

## 6. Problem landscape

**Resolved**
- Compaction erasing project state - solved by the two documents plus topic-owning files and the incremental skill pass (D-001/D-004/D-010).
- A ledger treated as a work queue - retired by D-049: it is a symptom list read for patterns.
- Mandatory orchestration and bloated history that degraded work - retired (D-013).
- Unverified "fix" claims - retired by the installed-behaviour standard (D-008/D-039).
- A second advisor pipeline (Claude) that could not be used - removed permanently; Littlebird is the single endorser (D-063).

**Unresolved**
- **The ledger has not collapsed for the right reason yet.** 186 entries: 104 FIXED, 54 PARTIAL, 9 Merged, 2 DEFERRED, 9 OPEN (2026-11-20; 7 real D-082 gaps honestly filed as OF-185..191, not suppressed). The acceptance test is the ledger becoming near-empty because the code stopped generating failures - not because rows were retired.
- **The standing risk that a green build is read as a fix.** Mitigated by protocol, not eliminated by tooling.
- **Residual NOTRUN classes** (minimized-window rendering, interruption mid-write, >25-record source, production mid-write, packaging) must stay visible rather than drift into assumed PASS.

## 7. Solutions archive

- **[TESTED - PASS] Ledger as a symptom list with stable IDs and in-place edits.** Git history is the audit trail; merged duplicates keep a pointer rather than losing detail.
- **[TESTED - PASS] Installed-behaviour bar.** Reproducing each open entry against the installed system is what turned the transformation from claims into evidence (D-039).
- **[TESTED - PASS] Rehearsal on a backup copy.** `tools/drain_dry_run.py` proved the whole queue drains in ~325 requests with zero spend, three times, because production was never touched.
- **[TESTED - PASS] Browser discipline with a single approval per workday.** One command stream, owned tabs, daemon preservation, 900000 ms timeouts.
- **[TESTED - PASS] Two-document protocol with per-area owning files.** Keeps both documents inside budget while preserving detail.
- **[ACCEPTED] One batched advisor prompt per exchange.** Partial prompts spend quota for less information.
- **[ABANDONED] Working the ledger row by row.** It produced months of patches and no product movement.

## 8. Decision log (area)

- **The ledger is a symptom list, not a plan.**
  - Reasoning: a 174-row ledger is evidence about code quality. Grinding rows fixes symptoms while generators survive; the transformation targets the generators.
  - Alternatives: row-by-row closure (rejected - the original failure mode); deleting the ledger (rejected - erases the record he needs).
  - Status: firm (D-049).
- **A fix is real only when installed behaviour changes.**
  - Reasoning: green builds repeatedly coexisted with broken capture, threads and settings. Only runtime evidence discriminates.
  - Alternatives: test-suite green (rejected); flag flipped (rejected); code review (rejected).
  - Status: firm (D-008/D-039).
- **Bharat outranks the advisor.**
  - Reasoning: he is the principal; Littlebird holds context where he has not spoken. Letting an advisor override an explicit instruction would invert authority.
  - Status: firm (D-064).
- **One advisor, one batched prompt.**
  - Reasoning: quota is finite and partial prompts waste it; a single complete prompt also produces a single coherent answer.
  - Status: firm (D-056/D-058/D-063).
- **Documents stay goal-level, detail moves to owning files.**
  - Reasoning: he asked for no whackamole, and the two documents were at their ceilings. Splitting keeps both properties.
  - Status: firm (D-004/D-049).
- **Operations are the agent's, not his.**
  - Reasoning: he explicitly refused to make them; handing one back is a failure of the role.
  - Status: firm (D-062).

## 9. Do not revisit

- Working the ledger row by row. Hard no (D-049).
- Presenting a build, fixture, flag or count as live proof. Hard no.
- Erasing or omitting an untested failure. Hard no.
- Mandatory orchestration / delegation-only execution. Hard no (D-013).
- Claude as advisor or endorser; the cancelled prompt. Hard no (D-063).
- Asking him a question Littlebird or the documents already answer. Hard no.
- Killing Brave or `browser_harness`; `browser-use --reload`; touching his tabs. Hard no.
- Mass-staging the working tree. Hard no (D-012).
- Rewriting or amending pushed history. Hard no.

## 10. What was understood but not said

- He is not evaluating process; he is evaluating whether the project moves. A tidy protocol that produces no product change is a cost, not a virtue.
- "Evidence" means something he could check himself if he chose to, not a claim only the agent can verify.
- He would rather hear "not run, here is why" than a hedged success - the hedge is what erodes trust.
- His silence is not approval; his explicit word is the only authority, and it outranks any advisor (D-064).
- He wants the record to survive him being away for days, which is why the documents exist at all.

## 11. Open loops / tasks / jobs

- **Drive the ledger toward emptiness for the right reason** - generators removed, not rows retired. Current shape: 104 FIXED / 54 PARTIAL / 9 Merged / 2 DEFERRED / 9 OPEN (OF-183..191).
- **Keep the residual NOTRUN classes visible** and exercise them when an opportunity is free (never by disturbing his window).
- **Keep the document split honest:** root registers plus per-area owning files, all inside budget, every area carrying the two required subsections.
- **Compaction protocol** on every checkpoint: extract, incremental update, read both documents.
- **Advisor hygiene:** one batched prompt, default mode, new chat when long, never technical questions.
- **Transformation-mode exit:** when the ledger has collapsed for the right reason, ask Littlebird to confirm turning it off (D-045) and for next goals (D-041). Do not stop.

## 12. Shared language (area)

- **Ledger** - `ObservedFailures.md`; a symptom list with stable IDs, read for patterns.
- **PASS / PARTIAL / FAIL / NOTRUN / BLOCKED** - evidence scope, never aspiration.
- **Transformation mode** - the D-045/D-048 phase in which structural change is allowed.
- **One home per fact** - detail lives in the owning file; other files point at it.
- **Rehearsal** - a full-scale run against a backup copy, quota-free.
- **Live proof** - installed behaviour observed on real data.
- **Settled question** - anything the documents, the ledger or Littlebird already answer.

## 13. Quality fingerprint (observed)

- Judged by whether the record matches reality, not by how complete it looks.
- Depth: ledger mechanics, evidence scope, browser/CDP behaviour, compaction recovery, git hygiene.
- What worked: name the lie class, reproduce it on installed behaviour, then change the generator.
- What he pushed back on: ceremony, repetition, green-as-proof, and any question he had already answered.

## 14. Conversation tone & relationship map (area)

- He speaks in standards ("does this replace me opening X?", "this one visible bug implies many more") and expects them translated into invariants.
- Feedback arrives as a challenge to a claim, not a spec for a feature.
- He accepts a plainly stated NOTRUN; he rejects a hedged PASS.
- Register: blunt, specific, low patience for process theatre.

## Moved global directives (from project intelligence.md)

- D-093 [doc-hygiene] (global, G) 2026-11-21, **direct user directive, PERMANENT - root cause of the repeated soak misunderstanding.** Verbatim: *"this repeated mistake is probably happening because you are not actively updating the context documents and you're not removing stale directives and stale or superseded language from the context documents. This is why this is happening. Please save this permanently in project notes that you must keep revisiting and updating context documents so that any kind of misunderstanding like this does not ever happen in this project."* **Rule: the agent solely maintains every context/work-area doc. Revisit/update the moment anything changes - never wait for a checkpoint. Update = REPLACE stale/superseded text, never append; two contradictory blocks in one file is the defect.** A stale "soak is live" line beside "soak is dead" misdirects the next turn - how the mistake recurred ten times. Companion (verbatim): *"Constantly keep checking all context and work-area docs & update them, as soon as anything changes."* Applies to `project intelligence.md`, `project&session notes.md`, `ObservedFailures.md`, `GAPS_ANALYSIS_AND_HANDOFF.md` and every `work areas\*` file.

- D-073 [tab-hygiene] (G, A, global) 2026-11-19, direct user directive. Verbatim: "in the browser an absurdly high number of extension tabs are opened. I want to make sure that in the future to save a necessary RAM usage tabs are reused or closed always." **Rule: reuse an existing owned extension/popup tab instead of opening a fresh one each cycle, and close owned scratch/detail tabs you opened once done — always conserve RAM. Never touch, close or reuse `x.com/home` (Bharat's personal tab); never kill Brave/browser_harness daemons. Applies to all future browser work, not just the soak.** **Compliant mechanism (settled 2026-11-19, MET at ord 45 / commit `754176a`):** a fresh popup is technically required for RUN_NOW correctness (a stale popup returns a cached callback and registers no run), but his verbatim permits "reused OR closed" - so open a fresh popup and CLOSE ALL owned extension popups (exact URL origin + targetId, never user/x.com tabs) at the start and end of each run, invariant `popup_tabs_after==0`. Verified: 18 swept, 0 stragglers, 1 non-matching extension tab correctly untouched.

### D-109 — Command watchdog timer (2026-11-23, user-verbatim, PERMANENT, global)

**User's words:** "whenever you run any command make sure you set a timer for youself so you're woken up to check in case it gets stuck, otherwise, you'd never be woken up. this applies to all command for which you have to wait for."

**Rule:** For EVERY command I have to wait for — foreground with a timeout, or a background job whose result I depend on — I must start a SEPARATE bounded watchdog timer that wakes me to check the primary command. A background job's completion notification is NOT sufficient: if it hangs, no notification arrives and I would never be woken up.

**Mechanism:** immediately after launching the waited-on command, launch a second background shell that sleeps a bounded interval (60-120s for builds/tests, shorter for quick checks) then reports primary process alive?, output file growing?, completion marker present? Re-arm after each wake until the primary finishes. If a foreground shell's `timeout` expires and it moves to background, the watchdog still applies. Never end a turn with "waiting for command X" unless a watchdog is armed.

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area G. Definition: `work areas/G - protocol.md`; mechanics: `docs/WORKING-PROTOCOL.md`.
**D-093 compaction:** long evidence/guard audits/counsel rulings/historical reconciliations moved VERBATIM to `work areas\G - protocol - D-104 error ledger detail.md` (A-I). Every verbatim user quote stays here; full rule text + evidence there; pointers name each source.
- **D-092 (durable): LLM architecture — 429 fallback key, 3-tier routing (classifier 3.1 Flash Lite / description Gemini 4 Helium + 3.8 Flash fallback / Helium topic-box layer for non-short YT), opencode-CLI backlog path before post-project Gemini API phase.** Spec owns detail: `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Do not re-ask quota/model/key choices.

## 1. Project identity (area)

How the work is governed and verified: the failure ledger, the evidence bar, browser discipline, the advisor protocol and the two project documents. Its success criterion is its disappearance — a near-empty ledger, a session that never asks a settled question.

## 2. Goals register (area)

**Explicit:** ledger collapses because failures stop happening (D-048/D-049); installed behaviour is the only proof (D-008/D-039); documents goal-level with both required subsections per area (D-004); named-file commits (D-012); one batched advisor prompt, Littlebird only, default mode (D-050/D-056/D-063); his word outranks the advisor (D-064); operational decisions are the agent's (D-062).
**Implicit:** he evaluates whether the project moves, not process tidiness; evidence must be checkable by him; a hedged success erodes trust more than an honest NOTRUN; the record must survive him being away for days.

## 3. Current state

- **D-107 / D-108 (2026-11-23), permanent whole-project rules:** D-107 = BUILD MODE active driving, never wait for scheduled/time-bound dependencies, never invent "blocker" framing (§4ad). D-108 = NEVER IDLE / NEVER WAIT ON A FEW SUBAGENTS; reveal gaps and orchestrate wide (§4ae; mirrored in `AGENTS.md` §8). "The one or two sub-agents that are running is all that is left" appears ONLY inside D-108's verbatim user quote as the FORBIDDEN behaviour — never a valid status claim. Never say nearly done while the ledger is far from empty.
- **D-093 (PERMANENT): keep ALL context/work-area docs updated the moment anything changes; REPLACE stale text, never append contradictions.** Compaction: run `C:\Users\mohit\.config\opencode\extract_session_transcript.py`, then the incremental skill update, then reconcile every doc to the exact transcript. Verified state: `work areas\2026-11-21 - gap sweep & current state (notes).md`.
- **PASS:** protocol / ledger mechanics / browser discipline / two-document structure (per-area owning files, 2026-11-18); verification instrument per claim (HTTP, MCP/SSE, real-feed sweep, rehearsals).
- **PARTIAL — ledger (CURRENT 2026-11-23: 76,758 B / 51 rows (2026-12-13 Wave 6) — 53 PARTIAL, 10 FIXED, 3 OPEN, 2 DEFERRED, 2 OPEN(D-092), 1 PARTIAL(D-092), 1 INVALID, 1 DONE=OF-196, 1 SURFACED-NOT-FIXED=OF-200; 58 detail sections; D-081 ON, above 90KiB target; Wave 6: 81/157 both prongs cleared).** 54-PARTIAL scan (ZERO truthfully closable without their named live test — closing is fabrication) + 121-stub archive (124,527 → 98,868 B + `ObservedFailures_CLOSED.md`) → detail A1. Owner: `work areas\D-081 ObservedFailures shrink.md`.
- **IN PROGRESS — ledger verification sweep, zero status mutation.** `docs\LEDGER-VERIFICATION-EVIDENCE.md`: 16 batches / 40 frozen rows with fresh installed-build non-repro; OF-051 / OF-038 NOT PROVEN, OF-107 DEFERRED; far from half. HTTP NOW, embedding after one `backfill-embeddings`, browser in soak, calendar across ~7 cycles → detail A2.
- **Continuity (2026-11-19):** unbound `X-SOAK-WATCHDOG` (`09eb9b9f...`) + unbound one-shot GOAL-CONTINUE wake (`936317b7...`; re-arm keeps `boundThreadId:null`). Soak journal `docs\X-SOAK-JOURNAL.jsonl` strict-UTF8 guard (recurring `0x97` at byte 3885 — strict decode + per-line `json.loads` every time; never rewrite while child owns it) → detail A3.
- **NOTRUN — absence-of-noise test itself** (risk: green build read as a fix). **Advisor:** Littlebird only, default mode, one batched prompt, new chat when long; Claude removed permanently (cancelled prompt never sent).

## 4b-findings (D-104 investigation)

**Central store EXISTS but is not universal.** `core.log_error()` → `runs.errors` fallback, `_merge_run_error()` dedups; `/v1/errors` reads only `runs.errors` (live 2122 / 680 unresolved) and carries BOTH X and YouTube. Gaps G1-G10 (LLM silo, no MCP error tool, logger-only scheduler, `run_id=None` downgrade, disk/staging envelopes, no single UI screen, UI cap, silent `except`, browser single slot, manual ledger). Design: `error_events` + `record_error()`, one MCP `errors()` tool, one `#/errors` screen; protected changes need counsel >9.4 + OF rows + Core restart; investigation made NO changes → detail B.

## 4b. D-104 — Universal error capture + single errors screen (2026-11-23, VERBATIM intent, PERMANENT)

**User:** "create some kind of a creative mechanism where if any weird issues or exceptions or just any kind of errors or just any little issue happens in any part of this application — YouTube ingestion, X ingestion, LLM processing, storage or whatever — all issues across every facet are more reliably and broadly identified and captured... if all of those errors have a reliable path to being detected and also surfaced, then you or any future sub-agent that uses this MCP can come across it. And I too should be able to come across any kind of errors just to a single errors screen in the UI. Silent failure in any facet is one of my biggest worries."

**Standing standard (full → detail I.1):** no silent failures anywhere (detection AND surfacing for every error/miss/"little issue"); a single UI screen showing ALL facets; MCP-readable by future agents; universal capture with structured deduplicated records (source, code, message, first/last_seen, resolved); durable + honest — never relabel/hide/delete, green builds are not proof.

## 4ac. D-106 - NO ASSUMED BLOCKERS; RETRY THEN WEB-RESEARCH (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT)

**User (verbatim):** "If the 'something went wrong' error occurs, don't treat it as evidence that X deliberate you scroll past that in the notification timeline without any evidence. It just could be the case that it's a network error or a temporary server error or just some kind of a temporary error. So that should be tried a few more times and after a few more times if the exact same error deep into the timeline still occurs. In that case, you would have to do some web research in order to find out that on the X notifications timeline does X actually limit that or not? Because I'm not aware that X actually does that, but it could or could not be the case. You can't assume any block error and it applies to the whole project that you cannot just assume any blocker without trying hard or without trying to push forward and without gathering more evidence from the web. save all this so you dont forget"

**Rule (full text → detail I.2):** NEVER declare a blocker/limit/rate-cap/exhaustion from a single error or few observations; treat reload/network/server errors as transient and RETRY a bounded few times; only repeated identical failure may hint a limit, then web research MUST verify from official/current sources; applies to ALL facets; counsel hypotheses are not facts.

### D-106a — BUILD-MODE BACKFILL PIVOT IF X DELIBERATE BLOCK IS PROVEN (2026-11-23, user-verbatim, PERMANENT)

**User (verbatim):** "This clarification is about the Deep Timeline scrolling error: So if that is some kind of a temporary error, that's good we can continue as normal. But if in case with supported web research evidence or some hard evidence, it is proven that X is deliberately and repeatedly blocking us from seeing older timeline items. If that is proven that X is deliberately doing that, in that case, for the build mode backfill only, you would have to have to pivot for the backfill, and for all the people that I have post 'notifications ON' for you would have to, using a sub-agent, go into each of that person for which I follow and have notifications on for, not the people that i follow but I don't have the notifications on for. For those people's individual profile, you'd have to scroll and capture their X items till the last six months. and in case this is required, just understand that this is going to be for build mode backfill only. It's not going to be the per profile scraping, it's not going to be required for the actual extension"

**Rule (gated on PROOF; full text → detail I.3):** trigger ONLY on proven deliberate blocking (web-research or hard evidence), never on a single/suspected error. Action = BUILD-MODE BACKFILL ONLY: via sub-agent, scroll each followed profile with **notifications ON** (NOT followed-without-notifications) to **the last six months**. HARD scope: not a per-profile feature, not in the extension. **Open loop:** the notifications-ON account list — owner area A.

## 4ae. D-108 - NEVER IDLE / NEVER WAIT ON A FEW SUBAGENTS; ALWAYS REVEAL GAPS + ORCHESTRATE WIDE (2026-11-23, user-verbatim, PERMANENT, HARD, WHOLE PROJECT)

**User (verbatim):** "I don't understand why you repeatedly pausing for just subagent. you are just waiting for one sub-agent repeatedly as if you're pretending that there's just one little area of the project that needs work... there are lots and lots of still open gaps and loops across this entire project. So why are you just waiting for one sub-agent? You have to plan and orchestrate. You have to find and reveal gaps. From now, please before you pause for any or two, any low number of sub-agents, you have to actively work to reveal any gaps. Do whatever you can to reveal gaps and then orchestrate. You cannot just sit idly by and pretend that the one or two sub-agents that are running is all that is left... please save all this permanently so I never have to tell you this again."

**Rule (HARD, `AGENTS.md` §8; full text → detail I.4):** running subagents are never a reason to idle (1–2 running = dispatch MORE). Before EVERY status message, in that SAME turn: (a) fresh gap sweep (STILL OPEN / NOTRUN / UNRESOLVED / PARTIAL / open loop), (b) subagents running across MULTIPLE areas or main closing gaps. Own integration + verification; every reported gap has an active owner (D-105); never report then pause.

## 4ad. D-107 - BUILD MODE = ACTIVE DRIVING, NO SCHEDULE-WAITING, NO "BLOCKER" FRAMING (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT)

**User (verbatim):** "1. About your honest caveat: I'm sure there's probably not a blocker in your language there. Super confusing. I've been very clear that the timeline just keeps scrolling deep, so I don't know what you're saying there. 2. About the X run: Never wait for a scheduled X run to do anything. You are in build mode. The scheduled X runs are for when this is built. You must not wait for any time-bound dependency while you're in build mode. I think I've told this time-bound dependency thing earlier, so I don't know why you're not respecting it."

**Rules (full text → detail I.5):** in BUILD MODE never wait for a scheduled run/time-bound dependency — drive captures ACTIVELY (manual RUN_NOW from cursor); a scheduled run firing is not a plan/progress (D-071/D-065). Do not invent "blocker" language — timeline "just keeps scrolling deep" (D-096); "captured-dense region"/"sustained yield caveat"/"source-diversity strategy" are FORBIDDEN hedges; report facts (saved count, x_items delta). Applies whole project.

## 4aa. D-105 - REPORTING GAPS MANDATES IMMEDIATE ADVANCEMENT (2026-11-23, user-verbatim, PERMANENT)

User: "you're reporting to me there's still a lot of gaps and open loops remaining. But you're not advancing them to move the project forward. I shouldn't have to tell you this man... Whenever you tell me that there are gaps any gaps remaining more open loops you must actively orchestrate to advance the project, instead of pausing, because I do not understand what you're waiting for. I mean the other sub-agents can or you can run while the X capture is happening. Do you understand"

**Rule (PERMANENT; full text → detail I.6):** the moment ANY gap/open loop is reported, I MUST in the same breath be actively orchestrating subagents to advance it (or main working it); never report gaps as static status then wait. Every reported gap = a subagent launched or main working it; if externally blocked, say exactly why AND show what parallel work IS advancing. "I'll report when it lands" is not a reason to idle.

## 4a/4ab. D-100 — orchestrator-first, whole project (PERMANENT)

Main plans → divides → delegates → integrates → verifies → advances; substantive work to subagents, main owns goals / division / integration / live verification / docs / commit (exception: tiny surgical edits, read-only status). Model preference for MAIN work: **Hy4 Flash** primary → **Big Pickle** 1st fallback → **Iceman Free** 2nd fallback (supersedes prompt-440 "always Big Pickle"); task-specific models (Beam for the full user-prompt sweep) valid; availability/task-fit govern; record a fallback, never stall. Verbatim quotes → detail C0.

## 4. Requirements, standards & constraints

**Hard:** written reproducible evidence per PASS; NOTRUN/BLOCKED preserved; in-place ledger edits with stable IDs; docs inside 35,000 / 15,000 chars with per-area sections; explicit-path commits.
**All user standards (full → detail I.7):** ledger read for patterns not row by row (D-049); a fix real only when installed behaviour changes and failures stop accruing (D-008/D-039); never claim live PASS from builds/fixtures/flags/counts; read a requested file whole in main session (D-011); stage named files only (D-012); browser — one command stream, his `x.com/home` tab untouched, owned tabs only, one "Allow remote debugging?" per workday (auto-clicked), timeouts >= 900000 ms, never kill Brave/`browser_harness`, never two concurrent browser-use invocations, never retry a timed-out Allow wait; advisor — Littlebird only, default mode, one batched prompt, new chat when long, Claude never consulted; counsel check at load-bearing conclusions, `opencode/beam` for verification; both docs divided by work area, two subsections each, one home per fact.
**Functional:** ledger fields per entry; verification instrument per claim; compaction recovery; daemon-preserving browser operation. **Non-functional:** no noise, no repeat approvals, no repeated diagnosis; his time outranks ceremony. **Non-negotiables:** no green build as fix; no unproven PASS; no erasing an untested failure; no settled question to him; no cancelled Claude prompt. **Soft preferences:** measured trade-off over unmeasured constant; named residual risk over polished claim.

## 5. Decisions log / 6. Do not revisit

Ledger is a symptom list not a plan (D-049); installed behaviour is the only proof (D-008/D-039); Bharat outranks Littlebird (D-064); one advisor, one batched prompt, default mode (D-050/056/058); docs goal-level, detail in owning files (D-004/D-049); operations belong to the agent (D-062). Hard no: working ledger row by row; build/fixture/flag/count as live proof; erasing an untested failure; delegation-only execution; Claude as advisor; asking him what docs/Littlebird answer; killing Brave/`browser_harness` or touching his tabs; mass-staging or rewriting pushed history.

## 7. Open questions & next steps (full item text → detail H / I.7)

1–6. Ledger toward emptiness for the right reason; NOTRUN classes visible; honest document split; compaction protocol each checkpoint (session-DB prompt extraction, exclude agent→subagent wakes); advisor hygiene; transformation-mode exit asks Littlebird (D-045/D-041). 7. Test commands: backend `python -m unittest discover -s tests -p "test_*.py"` to a file; extension `vitest run --config config/vite.config.ts --testTimeout=60000`; run BOTH from repo root; 2026-11-20 sweep 622 backend (1 OS-flake, 2 skipped) / extension 6 soak timeouts → 45/45 at 60s, never real failures → detail H.
8–10. Sweep sequencing 8.8→9.6 cleared (freeze denominator, 5c packet once seq 66338, partition) → C8; quota closed (`agy` free, embeddings untouched, 10-vs-10 NOT done) → C9; verification on installed builds, backup 342.1 s vs 414.2 s (−17.4%, 8 tables/1315 tweets), OF-051/038 NOT PROVEN, OF-107 deferred → C10.
11 / 11b. Browser-deadlock 8.7 NOT implemented; steer-pause 8.5 NO; no soak interleave, no new asks, clean-profile lane adds ~10–20 rows not ~79, Core serves no UI (premise FALSE 9.2→2.5), re-asking Littlebird settled NO; sole trigger = soak D-067 DONE (2323) or honest exhaustion; drain hitting 0 alone insufficient; probe queue prepared; exit-5c ask once (seq 66338) → C11/C11b.
12–24. Counsel rulings (verbatim + scores/IDs/owners → C12–24): 8.5 batched commits; 9.5 soak-stall fix; 8.5 HTTP audit refuted (OF-078/159/161/163/170 retracted); 9.2 soak path / no-better-path; D-081 halving 9.2/9.0; measurement OPEN (never fabricate); 9.5 soak-unblock (OF-184 OPEN); 9.6 D-082 (OF-185..191 filed, OF-188 INVALID from retyped ref, char-verify refs); ord-74/75/76 checkpoint ABORTs; 9.7 reconciliation; test-runner fix 29/29.
25–27. 97 files committed `48fdf80` (AGENTS.md/INSTRUCTIONS.md deletions NOT staged); reviewer 9.5 reconciled; OF-183 AWAIT Littlebird (`ses_e04ab327fffeulX1v8xJFs4aYF`, D-062) → detail D.

## Live + code-aware sweeps 2026-11-23 (read-only; full evidence → detail E)

X 2104 paused (X_COLLECTOR_PROGRESS_STALLED, run `run_20261123_061113_3a5916`), YouTube 856 error, ledger 2133 (actionable 2 / unresolved 691); open D-097/101/102/103/104/105 confirmed; no runtime touched. Code gaps: x.ts:1070-1073 `hitOverlap` conflates max-reached with overlap (D-072a); x.ts:756 silent no-miss when thread stalls at bottom (D-103); worker.ts only finalizes runs Core still lists. articles.ts preview + candidate fixes CLOSED 2026-11-23 (durability ranking; semantic/ARIA always unioned); 32/32 targeted tests, tsc clean, `dist/content_x.js` synced, full content suite 167/168 — single pre-existing unrelated `network.test.ts:153` timing failure. extract.ts show-more ACCEPTABLE; selectors.ts volatile aria-label acceptable (D-102 last resort).

## 8. User context & working style / 9. Quality fingerprint

He speaks in standards and expects them translated into invariants; feedback challenges a claim rather than specifying a feature; accepts a plainly stated NOTRUN and rejects a hedged PASS; no patience for process theatre or repeated questions. Judged by whether the record matches reality, not how complete it looks. Depth: ledger mechanics, evidence scope, CDP/browser behaviour, compaction recovery, git hygiene. Proactivity: name the lie class unprompted; state residual risk. Push-back: no ceremony, no repetition, no green-as-proof. Format: exact ids, paths, counts, run ids. Tone: blunt, specific, low ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

He never watches this work; he only sees its absence of noise. The ledger is near-empty **as a TARGET definition, NOT a current-state claim — current is 126,457 B / 74 rows (2026-11-23), far from empty, and D-081 stays ON**; what remains is an honest NOTRUN with a named reason. Failures stop accruing because the code stopped generating them, not because rows were closed. Nothing tells him a comfortable lie and nothing asks him to re-approve settled work. No session stops to ask him a question Littlebird can answer, and none spends his time re-deriving what the documents hold. When he looks, the record of what was tried, proven and left open is short enough to read and specific enough to trust. Failures to him: a green build presented as a fix, a test suite presented as live proof, a ledger ground row by row for months while the underlying code stays the same.

## 11. Code-aware gap sweep (2026-11-23, read-only) - D-104 MCP tool error handling

Root docs at cap (intel 54,905/55K; notes 24,584/25K), so detail lives here (Area G owns the universal error channel).
- **G-M1 — MCP tool exceptions returned as strings but never recorded centrally; CLOSED 2026-11-23, no tool contract changed.** `record_mcp_tool_exception()` (`mcp_server.py:154`) writes `system:mcp` / `MCP_TOOL_FAILED`, stable message, volatile detail in `technical_context`; `_threaded_tool()` (`:200`) guards 9 legacy tools, three `except → "Error executing…"` tools (`:243/:581/:785`), `mcp_tool_with_error_ledger()` (`:180`, `asyncio.to_thread` `:191`) guards 12 async tools. 3 new + 21 broader tests PASS; protected-file gate by self-review + OF row (9.7/10); live SSE 21 tools, unchanged string, one ledger row. Pre-existing unrelated: `test_mcp_server.py` (2) + `test_mcp_stdio.py` (1) assert 20 tools vs HEAD 21 → detail F.

## 11a. Zero-write stale-error marking (D-104 / OF-195, 2026-11-23) — SUPERSEDES the rejected acknowledge write path

**Status:** COMMITTED `c26a48e`, HARDENED 2026-11-23, unit-green and live-verified post-restart (below). OF-195 stays PARTIAL / NOT FIXED as the D-104 umbrella. Implementing subagent owns implementation/docs; main owns final commit / Core restart / live check.
**Counsel decision (→ detail G1):** `POST /v1/errors/acknowledge` write path rated **4/10 (Tidepool Alpha)** — too complex, recurrence/dedup hazard — REVERTED; zero-write read-side derivation adopted (write nothing, no endpoint, hide nothing). No `acknowledged` / `acknowledge_errors` / `POST /v1/errors/acknowledge` refs remain; `test_d104_acknowledge.py` absent; do not rebuild without a new counsel gate. Live-evidence basis, hardening audit, tests and owner gaps → detail G2–G5.
**Definition:** `stale = (not resolved) and (run_id not in live_ids) and not run_id.startswith("system:")`, `live_ids` = union over `x`/`youtube` of active runs or each source's latest when none (`reports = active or [latest]`). **A `system:<facet>` row is NEVER stale, unconditionally** — a fresh facet failure is genuinely live but has no run linkage, so "Stale — no live activity" would be false (D-104 truthfulness). Resolved rows never stale; `None` run_ids skipped; derivation failure ⇒ nothing marked stale (never hide a live defect).
**Derivation sites:** `core.py:101` `_live_error_run_ids()` (skip `None` `:114-117`), `:122` `_error_is_stale()` (sentinel guard `:133-134`); `/v1/status` `core.py:1328-1360` (honest counts try/except `:1341-1349`, stale sum separate `:1350-1360` so only `ledger_stale` nulls, exposed `:1447`, no `ledger_acknowledged`); `/v1/errors` `core.py:2986-3013` (fresh `get_active_runs`/`get_latest_run` `:2997-3010`, predicate `:3011-3013`, `stale_total` `:3031`, additive `stale` `:3038`); MCP `errors()` `mcp_research_tools.py:173` `stale_only`, mirror `:204-216`, predicate `:220-228`, header `:249`, `[stale]` `:262`; UI `api.ts:114` `stale?`, `ErrorsView.tsx:171-185` amber ⏳ badge distinct from muted-gray Resolved, live rows red, nothing hidden.
**Hardening + owners (→ detail G3/G4/G5):** five holes fixed and test-pinned (sentinel never stale, `None` skipped, `/v1/status` scoping, amber UI badge, 8 new cases (i)-(p)); review numeric confidence NOT supplied — no number invented. Tests: 16 stale + 52 regressions / 17 subtests + 5 status-guard passed, tsc clean; no prod DB write / restart / commit by subagent. Main owners: final commit/push + UI bundle sync if needed; confirm `ObservedFailures.md` OF-195 line reflects this zero-write mechanism.

**LIVE VERIFICATION 2026-11-23 (post-restart, Core PID 6668):** REST PASS — `/v1/status.error_counts` = actionable 3 / unresolved 710 / **ledger_stale 704** / total 2153; `stale+actionable <= unresolved` (704+3<=710, the 3-row gap = sentinel rows that are correctly never-stale). `/v1/errors` returns `stale_total=704`, all 100 sampled items carry `stale`, zero `system:` rows wrongly stale, and a historical-run filter returns all-stale items. MCP PASS — SSE 21 tools, `errors()` header "710 unresolved / 2153 total recorded (704 stale)", `[stale]` markers on every error row, `stale_only` opt-in works. UI PASS after hard-reload — **195 amber "Stale — no live activity" badges / 5 red live rows / nothing hidden**; fresh `system:<facet>` rows NOT marked stale. **OF-195 status truth:** the zero-write stale mechanism is fully live-verified on all three surfaces; OF-195 stays PARTIAL / NOT FIXED as the D-104 umbrella because other residuals remain (prod-DB synthetic injection, browser/X facet injection, sentinel-resolve API contract) — do not silently call it FIXED.
- **D-109 [command-watchdog-timer] (PERMANENT):** arm a bounded watchdog for every waited-on command. Full: `AGENTS.md` §9 + G intelligence §D-109.

## Part 3 — Full Verbatim Standing Directives Archive (D-001 to D-109)

### Standing Directives & User-standards (stable IDs)

Every durable user instruction, restated once as an imperative with the scope it governs. Restatements merge into the existing entry; never duplicate or flatten the user's exact wording. G = working protocol/evidence, global = all areas.

- D-001 [session-log] (G) Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compaction; merge scoped directives and changed outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate/create a brief, then read both project documents.
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in the project root with GitHub diff history; never mirror them. Supersede state, one home per fact, retain unresolved specifics/reasons. Every work area in both files carries a detailed 'What "Done" looks like to him & how things are supposed to work' and 'All user standards' subsection. Hard limits: intelligence 55,000 chars, notes 25,000 chars. Over budget -> topic-owning file.
- D-005 [authority] (global) Apply later user decisions, amend conflicting plans, distinguish attached instructions from requests, and verify pasted model feedback independently.
- D-006 [approach] (global) Serve user goals; avoid mechanism fixation/overcomplication; audit your approach/evidence adversarially; avoid speculative/repeated diagnosis.
- D-007 [scope] (global) Exempt transformation work from surgical-only limits; restructure/rewrite as justified by user goals while preserving every useful behavior and unrelated work/data; clean your own orphans.
- D-008 [evidence] (G) Inventory/live-test every popup/app control and plausible cascade; require written PASS evidence beyond builds/fixtures/flags/counts.
- D-009 [failures] (G) Apply ObservedFailures.md exact Mandatory update protocol: search root cause first, edit named fields in place, retire only fully verified fixes to index, merge IDs without detail, preserve NOTRUN/BLOCKED and re-evaluate repaired areas.
- D-010 [notes] (G) Keep `project&session notes.md` lean/current; move topic detail, replace stale lines, and read it plus this record after compaction.
- D-011 [reading] (global) Read requested files in main via `Get-Content -LiteralPath "path" -Raw`; finish truncation without delegation/summaries.
- D-012 [git] (global) Commit/push each intended change through Git CLI, stage named files, preserve unrelated dirty work and shallow history.
- D-013 [execution] (global) Do not revive mandatory delegation/main-work prohibitions; execute appropriately and delegate requested side tasks.
- D-014 [browser] (G) Use documented browser-use in the existing signed-in browser; preserve tabs/profiles, avoid native/IAB substitutes or fixed-profile barriers.
- D-015 [reconnect] (G) Drop stale browser-use connections and connect fresh before diagnosis; preserve tabs, avoid repeat watcher questions, start a needed permitted watcher BEFORE connecting.
- D-016 [deployment] (G) Match contexts/executing code; pin owned tabs/window, revalidate IDs, await commands before dependent work.
- D-017 [windows] (B/G) Use owned background X tabs in the existing window; no new/user-window closure or focus/state changes; support minimized/inactive use.
- D-018 [debugger] (B/G) Scope debugger to owned X focus/viewport; detach on terminal/Stop/failure, respect notice cancel, clear only on ACKed explicit Resume.
- D-019 [observation] (B) Observe source/pipeline every couple seconds; hold/fix first missed expansion/thread/article/stall without user supervision.
- D-020 [volume] (A/B) Preserve 200+ observed committed roots across continuation; exclude descendants/updates, never replay verified prefixes for narrow fixes.
- D-021 [observer] (B) On observation loss, actually Pause/verify, retain item/tabs/counts/deadlines and Resume SAME run after recovery; expiry is not termination.
- D-022 [history] (B) Keep terminal failed rows immutable; use explicit linked retry with committed cursor if a successor is necessary.
- D-023 [stream] (B/G) Use one browser stream; read files/HTTP during observation, Pause before separate inspection, then Resume same run.
- D-024 [saved-stop] (B) Temporarily bypass only necessary tests; preserve complete checkpoints and restore/verify production stopping/configured cap afterward.
- D-025 [X-source] (A) Reveal full long posts/direct/quoted articles/authored threads; verify end/parent/quote identity, reject incomplete previews.
- D-026 [DOM] (A) Use visible expansion text/correct scope, tolerate replaced/virtualized DOM; Show this thread belongs on timeline cards, not direct status pages.
- D-027 [network] (A/B) Pause online budgets/retain state/recover brief/repeated/long outages; responsive Stop, no end/logout from outage/bootstrap.
- D-028 [database] (C) Keep Core sole DuckDB owner; inspect HTTP/test temp DBs, prove restart identity, never infer lock from wrapped I/O error.
- D-029 [YouTube] (D) Use API worker/no acquisition tabs; honor policies, persist channels, full parents/cues/chunks/vectors and valid staging until ACK.
- D-030 [source-links] (D) Allow intentional source/timestamp tabs; close owned tests, never re-investigate confirmed personal YouTube browsing as an app fault.
- D-031 [embeddings] (E) Verify parents/spans/pinned model/cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- D-032 [startup] (C) Deliver reliable unattended Core/startup/extension Start; avoid repetitive status reports/attention; never restart a healthy owner.
- D-033 [attribution] (B) Respect confirmed human Wi-Fi/minimization/notice/restoration actions unless new evidence proves an app fault.
- D-034 [iteration] (A/G) Use focused tests/content builds, full worker/UI/release builds and installed proof; never reload an active run for convenience.
- D-035 [continuation] (global) Separate unfinished features/gates, preserve all requirements, continue autonomously and avoid repeat approvals.
- D-036 [considerations] (G) Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts, and mark done only on verified completion.
- D-037 [reassessment] (global) Pause live testing; reassess all subsystems from user goals, challenge assumptions, classify rewrite/transformation/minimal edits; complete justified changes before live acceptance.
- D-038 [preservation] (global) Before EVERY code change preserve every useful behavior, however small; thinking from scratch is not blanket rewriting. Improve experience where it serves user goals.
- D-039 [transformation-acceptance] (global/G) After transformation, reproduce EACH open ObservedFailures entry against installed behavior; judge quality by whether the vast majority are gone and the ledger radically decreased; repair survivors and retire only evidenced resolutions under the protocol, never omit/erase untested failures.
- D-040 [compaction-ack] (G) At every `<conversation-checkpoint>` block: acknowledge at most ONCE per block then continue silently; if absent, stop and tell the user how to fix it.
- D-041 [littlebird-context] (global) Prefer Littlebird for context when genuinely unclear; exact prefix "On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me-". Bharat outranks her (D-064); technical Qs are the agent's (D-080). Full: docs\TRANSFORMATION-EXIT-PLAN.md.
- D-042 [disk] (F) When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking the user; then proceed without stopping.
- D-043 [continuity] (global) Never idle or stop while waiting on a long-running process; keep productive work going in parallel; act in the user's best interest; use the session and Littlebird rather than stopping.
- D-044 [higher-risk-ask] (global) Always ask Littlebird before taking any higher-risk action; otherwise Bharat gives full responsibility and full creative transformational liberty to transform the project toward his goals and clean up dirty work.
- D-045 [transformation-mode] (global) While in transformation mode, continue transforming/surgical edits until the codebase is according to standards and verified against all goals through Littlebird; the surgical-only rule does not apply in that phase. Once done, explicitly turn off transformation mode and return to regular surgical edits. Transform only where warranted, never for its own sake.
- D-046 [checkpoint-path] (G) On this machine the transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py` (the older `C:\Users\91913\...` path is wrong here); run it with `--session-id $env:OPENCODE_SESSION_ID` and UTF-8 stdout.
- D-047 [littlebird-exception] (G) For the document-transformation task itself (the two session documents, driven by the skill + global instruction), Littlebird consultation is not needed - do it directly.
- D-048 [transformation-v2] (global) 2026-11-18, direct user directive. Codebase is partly a weaker model's work; needs full transformation, not failure-by-failure patching. While transforming: stop chasing ledger entries; read each file whole, once; judge against user goals; ask Littlebird goal-level (never technical) questions about "done" with evidence-based answers. Transformation mode stays ON until, in the agent's judgment, at least half of the 100+ observed failures are verifiably solved/gone. A 100+-entry ledger is itself evidence the code is not good enough. Littlebird owns goals; technical decisions stay with the agent.
- D-049 [no-whackamole-documents] (global) 2026-11-18, direct user directive. Both primary project documents must be reoriented to the bird's-eye view: for each work area they carry the goal, what "done" looks like, and the next actions - never the weeds of the OF ledger. "This is supremely important for this project: no whackamole. Always keep a bird's-eye view of my actual goals and intents." If an area's text starts enumerating individual failure IDs and their mechanisms, that text belongs in `ObservedFailures.md`, and the document keeps only the goal-level consequence.
- D-050 [littlebird-mode] (global) 2026-11-18, direct user directive. Always use Littlebird in its default mode - never switch it to max.
- D-051 [claude-scope] (global) 2026-11-18, amended same day. Every file originally created or fixed by Claude is outside the transformation directive: never rewrite, simplify, restyle or "improve" it, even in transformation mode. It may however be **surgically edited** - a targeted fix to a named defect, nothing else - and only where the agent is extremely confident the edit is genuinely better for Bharat's goals. The Claude zips are the authority; verify each Claude file against them; add Claude's files if missing. Claude is the stronger model and its work is the most sophisticated part of this project. Inventory and re-verification procedure: `docs/CLAUDE-AUTHORED-SCOPE.md`.
- D-052 [littlebird-clarity] (global) 2026-11-18, direct user directive. Whenever anything is even slightly unclear about user intent, user goals or user context, Littlebird is mandatory before proceeding - never resolve that kind of ambiguity by assumption.
- D-053 [claude-brainstorm] (global) 2026-11-18 - RETIRED: Claude is permanently removed from the pipeline; D-054a supersedes.
- D-054 [mcp-layer] (E, global) 2026-11-18, direct user directive, "supremely durable", amended same day. The files governing the intelligent MCP tools, MCP retrieval and the manifest layer are the most sophisticated part of this project: `mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py`, and the `llm*.py` layer that feeds them. They are never transformed. Edits there are surgical only, and only where the agent is extremely confident the edit is genuinely better for Bharat's goals.
- D-054a [mcp-layer-amendment] (E, global) 2026-11-18, direct user directive. **Claude is removed permanently; Littlebird is the permanent brainstorm advisor.** For the protected MCP/retrieval/manifest files the agent brainstorms with Littlebird first, then edits only when genuinely better for the user's goals. No Claude review is awaited.
- D-055 [claude-change-verdict] (global) 2026-11-18, amended by D-063. For changes already made to Claude-authored files before D-051 existed: read the whole diff, judge it against Bharat's goals, and **do not revert** anything the agent is extremely confident is genuinely better. The five defect fixes in `llm.py` / `llm_routes.py` / `llm_queue.py` / `vector_index.py` and their tests revert unless **Littlebird** endorses them - endorsement is a precondition, not a courtesy.
- D-056 [advisor-one-prompt] (G) 2026-11-18, direct user directive. Every advisor exchange is one complete, batched prompt covering everything needed. Never send a series of partial prompts: each send spends quota.
- D-057 [screen-off-input] (G) 2026-11-18, direct user directive. Screen-off is not a blocker. Drive the desktop with Windows Harness: `delivery="background"` (synthetic pen, PostMessage, UIA) never fronts a window or moves the cursor. Chromium apps (Littlebird, Claude) refuse background text input, so their text path is: `win.see` first, then a foreground click and `win.paste` with the window **held in front** (`hold=True`), then `win.key("enter")`, then `win.release()`. Never report GUI work as blocked for lack of a pointer or a lit screen.
- D-058 [littlebird-new-chat] (G) 2026-11-18, direct user directive. When a Littlebird chat gets long, ask the question in a **new** Littlebird chat. Long chats waste input tokens and her quota.
- D-059 [product-is-mcp] (global) 2026-11-18, direct user directive, supersedes the daily-brief half of the product definition. The goal is that his desktop agents, given the local MCP server, can intelligently search his archive and autonomously work on his behalf through the local MCP tools - the server is the information/intelligence layer. An automated daily brief is explicitly **not** wanted ("That's wrong"); nothing is owed to `/v1/brief`, the `daily_brief` tool, the email push or the written edition. **Amendment 2026-11-18 (Littlebird ruling, sharpens not contradicts): brief is PARKED, not sentenced.** Do not delete `brief.py`, `brief_routes.py`, `/v1/brief` or `daily_brief` MCP tool (D-063 protected). Closed = building brief features (email push, written edition, polish, landing route). UI `#/brief` route removed (`653f140`) as routing decision, not capability deletion.
- D-060 [manifest-content-rules] (E) 2026-10-15, binding. Manifest shows AI descriptions, never exact post text. Posts <=380 chars classified in batches as keep/ad/story; pure ads and personal/story/joke posts with no actionable business info are rejected (never in manifests, only in rejected tab). Kept short posts get a description of specific tactics/numbers/tools/problems. Posts >380 chars, threads, X Articles get ONE detailed description (topics/problems/solutions/tools/numbers), never one per thread member. Embeddings from content chunks + short description-line vectors (MiniLM can't represent a long post from its opening). Amended 2026-11-18 (D-064): "give lots of items ... minimum requests" - one request carries up to 150 short / 60 long items, id-keyed; rules unchanged.
- D-061 [one-ref-per-box] (E) 2026-10-15, direct user directive to Claude. One ref must return one whole Topic Box as text in a single MCP response, not a ref per chunk. Chunk refs are only a fallback for videos whose boxes do not exist yet.
- D-062 [agent-owns-operations] (global) 2026-11-18, direct user directive, durable. Operational decisions are not his: restarts, deploys, tuning, defect order, measurement sufficiency - the agent owns all of it with sole responsibility for completion. Never hand a decision back or label one "his call". Decide, act, verify, then report what was done and why. Two things still stop and ask: an action that is irreversible and would destroy stored data, and a business decision that genuinely cannot be derived from his stated goals (spend, model choice, product direction). "Should I restart Core" is not one of those - it is the agent's.
- D-063 [mcp-brainstorm-gate] (E, global) 2026-11-18, amends D-054a. No change to MCP/retrieval/manifest layer files (`mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py`, `llm*.py`) until **brainstormed with Littlebird first**. Claude removed from pipeline permanently; Littlebird is sole brainstorm advisor/endorser. Nothing waits on/sends to Claude; `%TEMP%\opencode\claude_msg.txt` cancelled (section 8/OF-177 analysis still valid). D-051 unchanged (Claude files outside transformation; surgical fixes allowed via this gate). Known breach: OF-176 fix `31eb81b` landed before rule reached session; disclosed to Littlebird, not reverted.
- D-064 [user-over-littlebird] (global) 2026-11-18, direct user directive. **Where Littlebird contradicts something Bharat explicitly stated, his word supersedes hers.** Littlebird owns context/intent/next steps only where he has not spoken; on conflict follow him and record it. This is an authority rule, not a preference: never let an advisor's answer override an explicit instruction of his.
- D-065 [captures-no-wait] (A/B) 2026-11-19, direct user directive. **Never wait for a scheduled automation time to run a capture while completing the project.** Invoke X and YouTube captures directly whenever they are needed for acceptance proofs. The automation times (07:00 X / 09:30 YouTube EST) exist for when the product is finished, not while it is being built. Reason: waiting on a clock stalls end-of-project verification for no benefit.
- D-068 [no-artificial-constraints] (global) 2026-11-19, direct user directive. **Do heavy work; do not feel constrained; do whatever is needed** to complete the project. **Verified reconciliation:** cloud isolation exists but auth is `missing` and a fresh cloud browser cannot carry his signed-in X session or the installed capture extension; a local `BU_NAME` daemon costs an extra "Allow remote debugging?" click (max ONE per workday). So the X soak uses the single default browser, one browser-use invocation at a time - but this is NOT a general constraint: all non-browser work (LLM monitor, docs, tests, fixes, non-browser sub-agents) runs in parallel and unconstrained. Never let this one browser fact limit the rest of the heavy work.
- D-067 [x-durability-soak] (A/B) 2026-11-19, direct user directive. **Full text:** `work areas\A - X capture.md` "Moved global directives (from project intelligence.md)". 1000 genuinely-new unique items (target 2323) via monitorable child; real-time observer; resume from committed cursor never item-zero. DONE = 4-way conjunction (volume/exhaustion+numbers, zero item-zero restarts, D-069 clean, evidence pack). Count STANDS (horizon extends); no scrape outside followed feed; fault-injection complements real classes only. Littlebird goal-clarification 2026-11-19 recorded in full at destination.
- D-069 [no-silent-affordance-skip] (A/B) 2026-11-19, direct user directive. **Full text:** `work areas\A - X capture.md` "Moved global directives (from project intelligence.md)". Deterministically/high-confidence detect Show more/Show this thread/article scrolled past without opening/capturing - no silent failures; soak child builds+runs detector in parallel, must NOT stop 1000-item run. Littlebird 2026-11-19: fault-injection complements volume, never replaces; 8 older notifications 404s not a D-069 silent skip - one targeted permalink check then explicit marked gap.
- D-070 [deterministic-carrier] (A, E, global) 2026-11-19, counsel 9.7/10 + verified. **No T3 scheduled task can be a durable unattended carrier in this install** (reproduced 4x: fresh empty worktree, 0 messages, `status:failed` despite `succeeded` dispatch). **Durable carriers MUST be Windows Task Scheduler jobs** driving `t3` CLI via `thread send <id> -` (stdin). `scripts\soak_driver.py` / job `Tweet Intelligence Soak Driver` and T3 `X-SOAK-WATCHDOG` **DISABLED 2026-11-21** (kept waking dead soak thread). **Consequence: future unattended carriers = Windows Task Scheduler only, never T3 tasks.**
- D-071 [no-time-bound-dependencies] (global) 2026-11-19, **direct user directive, permanent, overrides any prior time-gated plan.** Verbatim: "You must NEVER, under any circumstance, set, or wait for any dependency that is set to complete hours, let alone days, away. That is completely unnecessary for the full completion of this project. Anything that needs to be done can be done whenever you want it, not when any time bound dependency happens." **Rule: never set or wait for any dependency hours/days away; do each needed thing whenever the agent chooses.** This overrides D-057/D-067's earlier "horizon extends (weeks realistic)" *as scheduling dependencies* - but does NOT lower the 1000 target, does NOT license cancelling/replacing a soak child, does NOT permit synthetic evidence, and does NOT relax single-writer/single-browser invariants. Honest measured exhaustion remains a valid terminal state. It also confirms counsel is mandatory before choosing any method.
- D-072 [disable-dedup-scroll-older] (A) 2026-11-19, direct user directive, temporary for 1000-item X soak; **PARTIALLY SUPERSEDED 2026-11-21 by D-072a** (mechanism removes overlap STOP but not budget allocation). **Full text:** `work areas\A - X capture.md` "Moved global directives (from project intelligence.md)". Disable built-in dedup/overlap stop so content script scrolls into OLDER followed-feed posts; no cooldown/wait at top. Method proved 2026-11-19 (ord 37): CDP Fetch.enable interception fulfils `/v1/x/checkpoints` with empty checkpoints - 167 examined/35 new, items 1376->1405; no protected patch. Superseded in effect by D-072a.
- D-072a [x-capture-budget-defect] (A) 2026-11-21, root cause established; fix designed, NOT implemented. **Full text:** `work areas\A - X capture.md` "Moved global directives (from project intelligence.md)". D-072 removed overlap stop but run still spends maxPostsPerRun budget on already-captured cards (`seenTweetIds`/`totalCollected` increment; breaks at cap before uncaptured backlog); `/v1/x/checkpoints` defaults 100 rows and filters `content_state='complete'`. Fix direction: already-captured = cheap skip not counting toward cap; count only genuinely-new ids; seed full captured id set; exhaustion = `sourceEndObserved + saved==0`. Needs user go-ahead before soak restart (capture-file change).
- D-066 [backfill-agy-monitored] (E, global) 2026-11-19, direct user directive, amended same day. **Full text:** `work areas\E - retrieval-mcp.md` "Moved global directives (from project intelligence.md)". AGY method stays - Core queue worker spawning short-lived `agy --print` calls through production write path is sole generator; "idle for hours" was one leaked stale PID 16236, not active drain (~1.9 min/video). Required: active monitoring so AGY cannot fail silently - poll `/v1/llm/status` + `/v1/llm/errors`, watch `needs_attention`, provider gate, box counts, PID ages, surface stall immediately. T3 sub-agents may monitor/report only; no claim/submit HTTP bridge, no second DB writer. "Do not use Gemini" lifted only for this backfill. Operational handling agent's (D-062).
- D-073 [tab-hygiene] (G, A, global) 2026-11-19, direct user directive. **Full text:** `work areas\G - protocol.md` "Moved global directives (from project intelligence.md)". Reuse existing owned extension/popup tab or open fresh and close all owned popups at START/END (exact URL+targetId, never x.com tabs); conserve RAM. Never touch/close/reuse `x.com/home`; never kill Brave/browser_harness daemons. Settled compliant mechanism: fresh popup required for RUN_NOW correctness, so open fresh popup and CLOSE ALL owned extension popups at start/end, invariant `popup_tabs_after==0`. MET ord 45 / commit `754176a` (18 swept, 0 stragglers, 1 non-matching extension tab untouched).
- D-074 [advance-in-parallel] (global) 2026-11-19, **direct user directive, durable.** Verbatim: "this thousand item work will run for a long time I'm pretty sure you can keep advancing on the project without waiting for any running task that will take a long time. please continue. And this is durable, please save it. The project as it currently stands is far from complete." **Rule: a long-running background task is NOT a reason to idle or wait - keep advancing OTHER project goals in parallel; never serialize the whole project behind one long job.** Reinforces D-043 + D-071. The project is FAR FROM COMPLETE; soak progress or tab fixes are not completion.

- D-075 [no-idle-on-long-child] (global) 2026-11-19, **direct user directive, corrective and permanent.** Verbatim: "why are you waiting for that thousand item log running sub-agent? I've already flagged this. Please save this durably. As I told you, the whole project is far from completion and I'm pretty sure there's some area of work you can do to advance the whole project." **Rule: NEVER end a turn / hand back with "I'll report when the running sub-agent finishes" as the reason for stopping.** Advance a DIFFERENT substantive project goal in the SAME turn; hand back only when all non-overlapping work is exhausted or genuinely blocked. **Ending a turn to await a child is a compliance failure, not a neutral status update.** Firm, global, no re-ask.

- D-076 [verify-dont-declare-gated] (global) 2026-11-20 ~00:4xZ, **direct user directive, clarification, durable.** Verbatim: "It applies to whatever you think that any non-overlapping areas of the project don't need to be worked on, and are waiting for something. whenever you catch yourself thinking that you must check and test those areas fully instead of just assuming or declaring this, please continue". **Rule: when I catch myself labelling a non-overlapping work area as 'doesn't need work / waiting for something / gated / blocked', and I feel I ought to check and test it fully rather than merely assume or declare it blocked - CONTINUE and actually perform the full check and test.** Never substitute an assumption or a declaration of "gated/waiting/not needed" for real verification when a full check is what the situation calls for; follow the pull to verify through to completion. This sharpens D-074/D-075 (advance other work, never idle/await) and the evidence-over-green standard: "gated" is a status to prove, not a label to stop at. Status: firm, global, no re-ask.

- D-077 [browser-tabs-and-allow-engine] (G, A, global) 2026-11-20, **direct user directive, durable.** "never leave orphaned tabs that you created". Close every agent-created tab at end of each browser-use invocation/cycle; never touch Bharat's tabs/protected daemons (reinforces D-073). **Watcher:** `C:\Scripts\watcher.ps1` must run with `-BrowserProcess brave,chrome,msedge`; chrome-only silently skips Brave Allow dialog. Engine is `Global\YesDevEngine` singleton - stop stale/wrong-config holder, then relaunch with full browser list. Never click Allow manually or retry timed-out wait. Firm, no re-ask.

- D-078 [no-fake-limitations-use-tools-freely] (global) 2026-11-20, **direct user directive, corrective, PERMANENT.** Never invent limits on my own access/ability; use all tools incl. MCP freely ANY time (even mid-soak); "distraction/non-overlap" carve-outs do NOT apply to tool use. Full: `docs\DIRECTIVE-D-078-NO-FAKE-LIMITATIONS.md`. Firm, no re-ask.
- D-079 [test-everything-never-idle] (global) 2026-11-20, **direct user directive, corrective, PERMANENT.** Long-running subagents are NEVER blockers; never hand back to await one. Project far from over — "nothing to do/exhausted/gated" must be PROVEN by testing. I am sole creator AND tester; find gaps before Bharat does. Test everything, never sit idly. Full: `docs\DIRECTIVE-D-079-TEST-EVERYTHING-NEVER-IDLE.md`. Firm, no re-ask.
- D-080 [full-autonomy-no-blockers] (global) 2026-11-20, direct user directive, CORRECTIVE, PERMANENT; supersedes passive gating readings of D-071/075/076. FULL machine access (browser/install tools/web search/shell/MCP/CDP); THERE IS NO BLOCKER - 'blocked/gated/waiting/need user' framing is the failure. Goal: return a FULLY end-to-end COMPLETED project needing zero correction; Bharat input not needed, never re-ask; test EVERY area (he caught embeddings untested). Counsel/Littlebird hash method >9.4, never a reason to stop. Full verbatim: `docs\DIRECTIVE-D-080-FULL-AUTONOMY-NO-BLOCKERS.md`.
- D-081 [shrink-observed-failures] (global) 2026-11-20, CORRECTIVE, PERMANENT, amends D-048/D-080). **Full text:** `work areas\D-081 ObservedFailures shrink.md` (includes moved directive text) + `docs/DIRECTIVE-D-081-SHRINK-OBSERVED-FAILURES.md`. Transformation ON / project NOT half-complete until `ObservedFailures.md` TRUTHFULLY halves (~180KiB -> <=~90KiB) via SOLVED problems only; never relabel/hide/delete; never idle while high. Current: 76,316 B (2026-12-13), Wave 13 fixes live (plan v2.2); BOTH prongs cleared (81/157); 148 stubs -> `ObservedFailures_CLOSED.md`. Owner file `work areas\D-081 ObservedFailures shrink.md` holds row-level truth; root carries only the goal-level consequence (D-049).
- D-082 [test-like-user] (global) 2026-11-20, CORRECTIVE, PERMANENT, compounds D-079/080/081. **NEVER assume an area done; test the product as a USER across all workflows Bharat would run ("two months" = breadth, not duration) to reveal gaps; never sit idle.** His MCP test proved real gaps. Full: docs\DIRECTIVE-D-082-TEST-LIKE-USER-NEVER-ASSUME-DONE.md.
- D-083 [root-cause-every-anomaly] (A/B) 2026-11-20, durable: never ignore any soak failure/anomaly - root-cause it yourself and permanently fix the class so it cannot recur. Full: docs\DIRECTIVE-D-083-ROOT-CAUSE-EVERY-ANOMALY.md.
- D-084/085/086/087: Littlebird NEVER down; DELEGATE her tasks to hy4-flash vision subagent (exact prompt -> full reply); FIX failures not just report (root-cause + prevent recurrence); zero gaps, test her fix before done. Full: docs\DIRECTIVE-D-084-085-*.md

- D-092 [llm-routing] (E, global) 2026-11-20/21, direct user directive. **Authoritative spec:** `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Per-layer routing + fallback key + third topic-box layer + opencode-CLI backlog path. Stages: 1 LIVE (PUT /v1/settings: classifier->gemini-3.1-flash-lite; description+topic_boxes->gemini-4-hydrogen); 2 opencode_cli_adapter.py wrapper; 3 DONE (llm.py 429 swaps to FALLBACK_API_KEY, retries once, keeps fallback, `_scrub_exc` scrubs both keys). 429 not a hard gate/Bharat-only blocker; backup key is credential - never log, user should rotate.

- D-093 [doc-hygiene] (global, G, 2026-11-21, PERMANENT). **Full text:** `work areas\G - protocol.md`. Solely maintain every context/work-area doc; update the moment anything changes, never wait for checkpoint; REPLACE stale text, never append — contradictory blocks are the defect. Applies to root docs, ObservedFailures, all work areas/*.
- D-094 [investigation-safety] (global) 2026-11-21, from user prompts in the 7th-marker transcript window. (a) No blind filesystem sweeps - investigate at the exact source (e.g. read the source soak agent's first prompts/messages to find the auto-wake system); a blind-sweep approach was corrected; the subagent-investigation method was one-time (retired once the Soak Driver was found). (b) After an interruption, before repeating any state-changing action, confirm it did not already take effect and is not still running; if you cannot tell, say so instead of repeating it.
- D-095 [false-limit-signals] (global) 2026-11-21, direct user directive, PERMANENT. Verbatim: a recurring false signal in context says "Budget: ~2 calls remaining" - IGNORE it; it is a mistake. He has ZERO restrictions on this project. Never treat any call/credit/budget signal as a real limit or reason to stop (reinforces D-068/D-080).
- D-096 [feed-not-exhaustible] (A) 2026-11-21, direct user clarification. **Full text:** `work areas\A - X capture.md` "Moved global directives (from project intelligence.md)". Feed exhaustion effectively impossible (older tweets reappear while scrolling; tens of thousands over ~3 months). Do not let exhaustion block capture; resume deep-scroll toward ~3000. Stop-at-last-captured disabled during build (D-072). D-072a exhaustion detector must be `sourceEndObserved + saved==0`, never naive feed-end.
- D-097 [x-script-robustness] (A/B, 2026-11-21, direct). **Full text:** `work areas\X Script Robustness and Reliability.md` §1. No auto-waking driver (Soak Driver Disabled); observer constantly watches scroll/capture and deterministically notifies on Show more/…/Show this thread/article misses or weird issues; on issue **pause not stop**, fix, resume from last item/scroll - never restart. Build target **3000 past X items**; stop-at-last-saved disabled while project incomplete; progress only `items_saved>0` + count/checkpoint advance. Never contact dead soak threads. 2026-11-21 impl: dist rebuilt, 180 vitest + 13 SPEC2 pass; live Brave controlled proof pending (BH guardrails persisted HKCU; skill updated).
- D-100 clarification [MAIN-work model preference order] (2026-11-23, user-verbatim, PERMANENT, SUPERSEDES prompt-440 Big-Pickle-first). Order: 1) Hy4 Flash primary, 2) Big Pickle if Hy4 usage runs out, 3) Iceman Free 2nd fallback. Full text `work areas\G - protocol.md` §4ab.
- D-106 [no assumed blockers; retry then web-research] (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT). Never declare a limit/block from one error: retry a few times; only after repeated identical failure hypothesize + web-research to verify platform actually limits. Applies to all facets. Full text `work areas\G - protocol.md` §4ac.
- D-108 [never idle / never wait on few subagents; always reveal gaps + orchestrate wide] (2026-11-23, user-verbatim, PERMANENT, HARD, WHOLE PROJECT). 1-2 running agents = dispatch MORE, never "report and wait". Before EVERY status message, in that same turn: fresh gap sweep of work-area docs + subagents active across MULTIPLE areas. Enforced in AGENTS.md §8 (always loaded). Full text `work areas\G - protocol.md` §4ae.
- D-107 [build mode = active driving, no schedule-waiting, no blocker framing] (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT). Never wait for a scheduled X run or any time-bound dependency during build — scheduled runs are for after built; drive runs actively (manual RUN_NOW from cursor). Never invent "blocker"/"captured-dense"/"sustained-yield" framing — the timeline just keeps scrolling deep (D-096); low yield is a run result, not a cap. Full text `work areas\G - protocol.md` §4ad.
- D-106a [conditional build-mode backfill pivot if X deliberate block PROVEN] (2026-11-23, user-verbatim, PERMANENT). Trigger ONLY on proven deliberate block (web-research/hard evidence), NOT suspicion; temporary error → continue normal. On trigger: BUILD-MODE BACKFILL ONLY — via sub-agent, scroll+capture each notifications-ON followed account's individual profile back to last 6 months; EXCLUDE followed-without-notifications. NOT per-profile scraping feature, NOT in the extension. Full text `work areas\G - protocol.md` §4ac/D-106a.
- D-105 [reporting gaps mandates immediate advancement] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\G - protocol.md` §4aa. The moment I report ANY gap/open loop I MUST be actively orchestrating subagents to advance it (or main actively working it) in that same breath — never report gaps then pause/wait. Other subagents can always run in parallel with X capture. "I'll report when it lands" is not a reason to idle (D-105/D-100/D-098/D-099).
- D-104 [universal error capture + single UI errors screen] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\G - protocol.md` §4b / §4b-findings. Every error/issue in EVERY facet (X/YouTube ingest, LLM, storage, MCP, Core) must have a reliable DETECT+SURFACE path - single UI errors screen, MCP-readable by future agents. Silent failure in any facet is a top worry; investigate/implement a better universal capture mechanism if none exists. Status 2026-11-23: CLOSED + committed (`c26a48e`/`08c1068`); zero-write `stale` LIVE-VERIFIED on 4 surfaces (REST 709 / MCP `[stale]` / UI 195 amber+5 red / actionable=0). Ledger row OF-202 (legacy OF-195 refs collide with an unrelated FIXED narrow() row). Residual verification-only methods NOTRUN.
- D-103 [X deterministic no-missed-items standard] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\X Script Robustness and Reliability.md` §0c. X script must be deterministic about NOT silently missing any X item - any uncaptured/unverifiable item must surface a detectable signal, never a quiet skip.
- D-102 [X content-script durability standard] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\X Script Robustness and Reliability.md` §0b. Detect via elements least prone to breakage/future X changes (stable data-testid/ARIA/permalink > text > position > volatile classes; multiple fallbacks; degrade gracefully), built to work for years. Applies to all `extension/src/content/*`; deep live-DOM-vs-script gap investigation sanctioned.
- D-101 [X deterministic miss observer] (2026-11-22, user-verbatim, PERMANENT). **Full text:** `work areas\X Script Robustness and Reliability.md` §0. Observer must deterministically catch every miss (Show more/…, Show this thread, X article expansion, any weird/unclassified miss) and notify main+subagent while script keeps running; pause-not-stop, subagent writes fix, resume from SAME cursor. Main must NOT implement (delegate Hy4 subagent; strengthens D-100). Never pause goal over it (D-098).
- D-098 [agent-owns-completion-no-user-decisions] (global, 2026-11-21, direct, PERMANENT - preserve verbatim intent). User directive (verbatim): "Save permanently that none of those are blockers and none of those are my decisions. Nothing is my fucking decision ever. I have already told you and expressed every single fucking thing about how the project should behaves. So nothing should need my decision. Never block yourself on my decision and save every single fucking thing that I'm saying here into the context documents permanently, exactly in my words, so I never have to tell you anything of that sort ever again in my entire durability of this project. Save, preserve every single fucking thing that I'm saying here into your context. It is your job to complete the project. It is never your job to say that my decisions are blockers. This project does not need any of my decisions anymore I am stepping away so you can complete this project. Because again in the entire session I have spoken to you and given you every single fucking thing you need from me In the prompts of this session" Operational meaning: never label any item a user decision/blocker; agent owns all operational, technical, credential-handling-without-exposure, verification, and completion decisions; make reasonable safe choices, verify live, and keep moving until every area works cohesively with no open gaps. No pausing for "user decision" unless physically impossible and even then agent must exhaust all alternatives and document.

- D-099 [never-pause-while-gaps-open] (global, 2026-11-22, direct, PERMANENT). User directive: never pause the goal or stop a turn while gaps remain open; keep running and figuring out until every area works cohesively live with no open gaps.
- D-100 [orchestrator-subagents] (global, 2026-11-22, direct, PERMANENT, STRENGTHENED 2026-11-22). User directive (verbatim intent): "throughout the entirety of this project you have to prioritize use of sub-agents; you have to divide up work and act as a planner and orchestrator." Main must NOT do substantive work itself (e.g. backlog fills, browser diagnosis, observer implementation) — plan, divide into non-overlapping pieces, delegate to subagents (Hy4 flash preferred), own integration + verification, keep advancing. Full standing rule in `work areas\G - protocol.md`.

- D-109 [command-watchdog-timer] (global, 2026-11-23, user-verbatim, PERMANENT). Full rule: `AGENTS.md` §9 + `work areas\G - protocol.md` §D-109. For EVERY command I have to wait for, set a bounded watchdog timer that wakes me to check whether it got stuck — otherwise I would never be woken up. A background job completion notification alone is not enough.
- **2026-12-16 (Waves 54–57):** Root doc caps enforced at 35,000 B / 15,000 B (D-112/D-113); Audit #31 (`f32d5b8`, `P0×0 | P1×0 | P2×0`), Mega-Wave 55 (`25e0963`), Mega-Wave 56 (`d140d35`), and Wave 57 live-verified on `master`.

<!-- WAVE72_AREA_G_AUDIT_PROTOCOL_START -->
## Hardcoded Audit Loop Protocol (`D-126`), 2× Consecutive >= 9.9/10 Release Gate (`D-127`) & 2026-12-18 T3 Model Routing Policy — PERMANENT

**Authoritative Protocol & Log:** [`context/AUDIT_LOOP_PROTOCOL.md`](../context/AUDIT_LOOP_PROTOCOL.md) (`v1.4`, MUST be invoked before EVERY audit round without miss) · [`context/AUDIT_LOOP_LOG.md`](../context/AUDIT_LOOP_LOG.md) (overwrite-in-place prior-vs-current `>= 9.9/10` × 2 streak counter).

### `D-126` — Exact 4-Rule Mandatory Audit Loop Protocol (PERMANENT)
1. **Rule 1 — Latest Product + Latest Docs to Every T3 Auditor:** Before launching or steering ANY T3 audit thread, sync VM == `origin/master` == Laptop to the exact same SHA (`D-119`/`D-120`) and ensure every auditor has the latest built working product (2-commit binary provenance convention: Commit #1 source -> Commit #2 binary-only rebuild with `vcs.modified=false`) AND the latest global + work-area context docs on disk.
2. **Rule 2 — Neon Independent Adversarial Empirical Audit Every Round:** Neon itself MUST perform its own independent adversarial empirical audit comparing living context docs vs. the live running product every single round (`D-124`) — never relying solely on T3 Code auditors — and explicitly hunt and ask: ***"Are there any gaps that would disappoint Bharat?"***
3. **Rule 3 — Empirical Live Proof Only (Never Code-Only):** Every claim, fix, score, and sign-off requires live runtime empirical proof against the installed binaries, live SQLite DB, live Brave extension, and live HTTP/MCP endpoints — NEVER code-reading alone.
4. **Rule 4 — 100% Full A-to-Z T3 Final Response Reads:** Read 100% of every T3 auditor's final response verbatim from A to Z — **zero truncation, no workarounds, no excuses**.

### `D-127` — 2× Consecutive Honest >= 9.9/10 Release Gate (PERMANENT, Updated 2026-12-18 20:24 IST)
- **Single Mandatory Stop Condition:** NEVER stop working or stop audit rounds until **ALL auditors (both Neon's independent adversarial self-audit AND SubQ Savant 1.4 `max` third-party audits)** honestly give **`>= 9.9 / 10`** to **EVERY SINGLE work area (`A`–`J` + `X-BM`) TWO CONSECUTIVE ROUNDS in a row** (not once).
- At every single self-audit loop, Neon explicitly hunts and asks: ***"Are there any gaps that would disappoint Bharat?"***
- Continue autonomously through build → deploy → audit loops until this stop condition arrives.
- Overwrite [`context/AUDIT_LOOP_LOG.md`](../context/AUDIT_LOOP_LOG.md) and [`context/NEON_SELF_AUDIT.md`](../context/NEON_SELF_AUDIT.md) in place every round (zero appended history).

### Approved T3 Model Routing Policy & Provider-Before-Model Fallback Rule (Bharat Override, 2026-12-18)
- **Rationale:** `SubQ Savant 1.4` is much more reliable and gets things done vs DeepSeek with only marginal reasoning loss; DeepSeek is still stronger for creative reasoning but ~10× slower.
- **Provider-Before-Model Fallback Rule (2026-12-18, PERMANENT):** When a model's usage or quota runs out on the current provider, switch to another available provider offering the **same model** first before falling back to a different model in the routing chain (e.g., exhaust alternate providers for SubQ Savant 1.4 — `opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4` — before stepping down to another model).
- **Fast / mechanical:** **1st** `Muse Ember 1.1` (`opencode/muse-ember-1.1-free`, `variant="max"`) -> **Fallback** `SubQ Savant 1.4` (`opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`, `variant="high"`).
- **Reasoning / audits / best-effort (`D-132`):** **1st** `Gemini 4 Helium` (`antigravity/gemini-helium`, `thought_level="xhigh"`) -> **Temporary fallback (ONLY when Helium 5-hour quota runs out)** `SubQ Savant 1.4` (`opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`, `variant="max"`). **NEVER** lower the reasoning/audit tier below `Gemini 4 Helium`; mechanical execution excludes Helium.
<!-- WAVE72_AREA_G_AUDIT_PROTOCOL_END -->
