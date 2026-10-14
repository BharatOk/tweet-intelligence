# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-14.

## How to maintain this file

Maintain PROJECT_NOTES.md in the project root as a lean, current-state instructions file - not a diary.

- Belongs: standing user instructions, goals and acceptance criteria, key invariants and paths, settled decisions (one line: what, when, why), current state (max ~10 lines), current next steps.
- Never goes in: session narration, dated logs, "about to do" entries. Git history is the record of what changed and why. Content owned by a more specific file (failures, evidence, reference docs) goes there, with a one-line pointer here.
- Edit in place: correct stale lines, delete superseded ones, commit each change.
- Size budget: ~10,000 characters. Over budget means detail belongs in a topic-owning file - cut narration first, never instructions or decisions.
- Read at session start and after every compaction; also read the active session-local verbatim prompts.md or session-intelligence.md after compaction.

Failures → ObservedFailures.md; control/gate evidence → docs/LIVE-INTERACTION-CHECKS.md; concerns → considerations.md. Keep their content out of these notes.

## Current user instructions and preferences

- Bharat runs Shark Outreach/SharkOutbound/SharkGTM on Windows11.
- Use the simplest complete solution; state material assumptions/tradeoffs; make only surgical changes and preserve unrelated edits.
- Define verifiable outcomes; build/fixture passes do not prove live behavior. PASS/FAIL/PARTIAL/NOTRUN must describe actual scope.
- Read requested files in the main task with Get-Content -LiteralPath "path" -Raw; complete truncated coverage.
- Log actual user prompts verbatim plus referenced paths in session-local verbatim prompts.md; exclude AGENTS.md injections. Over30,000characters, convert with conversation-to-project-claude to session-intelligence.md and use it as the active log. The named Claude skill is currently absent; preserve original log until conversion is available.
- Later direct decisions supersede planning documents; pasted critiques are evidence to evaluate, not automatic truth.
- Commit and push each intended repository change to existing GitHub origin via Git CLI (user2026-10-13); preserve unrelated edits and shallow history.
- A shell tool session ID means the command is still running. Wait for its exit before any dependent edit/build/reload/interaction; verify prerequisites directly.
- Use browser-use/signed-in browser and preserve working tabs. MUST match app/manager/worker browserContextId before reload/testing. Create owned tabs from pinned app/windowId; new_tab can choose a different profile when user focus changes. Fetched disk source is not executing-worker proof (OF110).
- Browser view access: load restored owned manager with Page.navigate; extension app needs Page.navigate transitionType='typed' in observed profile (OF114). Verify actual DOM before control clicks.
- Browser: run C:\Scripts\Watcher.ps1 first (-BrowserProcess chrome,brave); verify endpoint owner. Use BU_CDP_URL=http://127.0.0.1:9222 and BH_REQUIRE_EXISTING_DAEMON=1 for existing daemon. Default discovery previously chose windowless Chrome; docs/BROWSER-ACCESS-OCT12.json.
- Follow ObservedFailures.md protocol. Written live evidence required for all acceptance criteria.
- X automation must tolerate future DOM changes: detect expansion controls by user-facing text, not CSS classes/test identifiers; preserve post/quote scope and fail explicitly when identity/completeness cannot be established. See considerations.md.
- X network outages must pause online-time budgets, preserve the current item/committed archive, resume automatically after reconnection, and keep Stop responsive. Brief and >40s outage live evidence required; never infer source end while offline.
- Actively observe X. Observation/tool access failure: pause the actual collector, preserve tabs/current item/seen IDs/deadlines, recover observation, then resume the SAME run; never restart from the top by default. Confirmed capture failure: hold and fix the exact case before proceeding; Stop only when the run cannot safely be retained.
- One browser command stream: while the observer runs, inspect its file output or HTTP only; pause the actual collector before a separate browser CLI inspection, then resume the same run.
- Finish one behavior: reproduce → fix → focused regression/build → exact installed collector/storage → feature cases → broad gate. Documentation/environment diagnosis/fixtures cannot replace live acceptance. One browser operator; per-item evidence.

## Project goal and acceptance requirements

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles and tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval.

Acceptance: every live control/pipeline, at least200observed X items, complete persisted YouTube sources/chunks, real embeddings, startup and applied settings limits. Full standing criteria: docs/PROJECT-ACCEPTANCE-REQUIREMENTS.md; evidence: original23+L01–L20 release matrix.

## Architecture, locations, and invariants

| Component | Path / interface |
|---|---|
| Repository | `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` |
| Python Core | `backend\tweet_intelligence`; loopback `127.0.0.1:3010` |
| Production archive | `data\tweet_intelligence.duckdb` |
| Extension source / built extension | `extension`, `src` / `dist` |
| Build configuration / scripts / tests | `config` / `scripts` / `tests` |
| Original specs | `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs` |
| Failure ledger | repository `ObservedFailures.md` |
| UI evidence matrix | repository `docs\LIVE-INTERACTION-CHECKS.md` |
| Browser documentation | `C:\Users\mohit\.agents\skills\browser-use\SKILL.md` |
| Handoffs | project-brief.md/session-intelligence.md in `C:/Users/mohit/Documents/Codex/2026-09-22/all-right-in-another-codex-conversation/outputs` |

Startup: scripts/start.ps1 -Background requests fixed task; Managed owns one child/retries15s. Maintenance: stop task → identity-guarded stop → confirm child gone → start once. Readiness /health; loading is not an outage. Details: docs/CORE-RELIABILITY-CHECKS-OCT09.md.

Only Core owns production DuckDB. Inspect HTTP; tests use temp/in-memory DBs. No second DB owner/daemon. DatabaseLockError wraps all DuckDB I/O failures: verify cause; do not infer lock/permissions.

YouTube transcript acquisition uses the isolated API worker, never browser tabs. Only explicit original-source/timestamp clicks open YouTube; close owned test tabs after link verification.

FastMCP later used SSE `/sse`, original plan stdio; verify current contracts before change. Verify migrated/pinned extension `abcckjflghfoiodbijgppbkfbojalidk` and observed `@OverTimeBharat`; no fixed-profile requirement.

X iteration: source tests → `npm --prefix config run build:content` → idle reload → installed collector/storage. Full build for UI/worker/release; never reload active runs. docs/X-FAST-ITERATION-CHECKS-OCT09.json.

## Settled decisions

- 2026-10-13: Pin the existing migrated unpacked ID abcckjflghfoiodbijgppbkfbojalidk via manifest key; Core/native host trust that sole origin. Preserves current profile-local IndexedDB across future folder moves; original jfif ID evidence is historical (OF108).

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- Finish X, then other parts and integration; no subsystem oscillation.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-14: Restored-page continuation deduplicates against all committed seen IDs; anchor position is diagnostic, not a capture prerequisite. X omitted the exact anchor in80observed samples; skip verified prefix and allow unseen new/reordered cards. Retain prior roots/counts and atomic ACK semantics.
- 2026-10-14: X runs use owned background tabs in the current existing browser window; NEVER create a collection window or close a user window. Close only owned timeline/detail tabs. Supersedes temporary-window approval. Minimized/background reliability and user focus/state preservation remain required.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- Tests: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>; npm --prefix config test can fail file loading before collection. Python unittest: repo cwd, no PYTHONPATH override (duplicate imports break mocks). Explicit UTF-8 writes.

- 2026-10-11: Pinned fp32 MiniLM ONNX replaces Torch without changing vectors/spans. DuckDB256MB/2threads/256MBtemp;8-row vector batches/BLAS2. Package PASS/RAM open: docs/BLAS-RESOURCE-LIVE-OCT12.json.

## Current state

- Migrated/pinned abcc identity and one allowed Core/native origin installed; existing archive/IndexedDB preserved. Deployment: docs/MERGED-DEPLOYMENT-OCT13.json. Native cold Start remains NOTRUN (approval review).
- X paused run/current repair details below; older220roots/219observed proof and43-root cursor retained in docs/X-ACCEPTANCE-OCT10.jsonl. Worker-interruption gate open (OF116).
- YouTube370stored records; API RSS/discovery/IP-blocking errors retained, full source/recovery gates open. Backup8tables preserves two full parents/cues/vectors/spans; natural/concurrent/failure backup scopes open.
- Release/UI gates: docs/RELEASE-GATES.md and docs/LIVE-INTERACTION-CHECKS.md. Merged PR findings: docs/CLAUDE-RELIABILITY-REVIEW.md (OF096–108).
- RAM progress in OF070; deferred until functional/integration complete. Aesthetics deferred.

## Current next steps

1. Linked X150812_f2a156 observed through113roots/49new ACKs from64-root predecessor; same-run Pause/Resume acknowledged; app1BD3A2BC25278ECB5DA140053D14E35F, window3737 fullscreen. Worker04b12a8/contentca03412 executing bytes verified. Resume SAME run with x_recovery_observer_oct14.py in session; inspect file/API during observer, no concurrent browser commands. Article body-end source PASS2.25s/14074chars; formerly failing parent2109797263732273621/quote/article delivered with exact source text/blocks (OF124 scoped PASS).200-root gate open. Saved-stop TEMPORARILY LIFTED; restore/test before release. OF118 older article parser readback pending.
2. Preserve YouTube archive/45/bothtrue/en and valid unacknowledged staging (OF091). Finish recovery/caption/model-outage gates: OF008/011/081.
3. Preserve X220/219 and43-root continuation; no replay. Exceptional cases: docs/X-CONTENT-ACCEPTANCE.md.

4. RAM gate LAST (user,2026-10-12): deferred until functional work/integration is complete. Resume OF070 from its measured results, rejected hypotheses, installed fixes and evidence pointers; do not restart diagnosis or claim the experimental partial process boundary passes the whole-service gate.
