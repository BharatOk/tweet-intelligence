# Work Area G - Working protocol, evidence, browser/verification & failure ledger (Project Intelligence)

Owning file for Area G's durable record. Root: `project intelligence.md`. Sibling: `work areas/G - protocol (notes).md`.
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
- Documents stay inside 55,000 / 25,000 characters with per-area sections intact.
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
