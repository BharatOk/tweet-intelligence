# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-14.

## How to maintain this file

Maintain PROJECT_NOTES.md in the project root as a lean, current-state instructions file - not a diary.

- Belongs: standing user instructions, goals and acceptance criteria, key invariants and paths, settled decisions (one line: what, when, why), current state (max ~10 lines), current next steps.
- Never goes in: session narration, dated logs, "about to do" entries. Git history is the record of what changed and why. Content owned by a more specific file (failures, evidence, reference docs) goes there, with a one-line pointer here.
- Edit in place: correct stale lines, delete superseded ones, commit each change.
- Size budget: ~10,000 characters. Over budget means detail belongs in a topic-owning file - cut narration first, never instructions or decisions.
- Read at session start and after every compaction; also read the current-session verbatim prompts log after compaction.

Failures → ObservedFailures.md; control/gate evidence → docs/LIVE-INTERACTION-CHECKS.md; concerns → considerations.md. Keep their content out of these notes.

## Current user instructions and preferences

- Bharat runs Shark Outreach/SharkOutbound/SharkGTM on Windows11.
- Use the simplest complete solution; state material assumptions/tradeoffs; make only surgical changes and preserve unrelated edits.
- Define verifiable outcomes; build/fixture passes do not prove live behavior. PASS/FAIL/PARTIAL/NOTRUN must describe actual scope.
- Read requested files in the main task with Get-Content -LiteralPath "path" -Raw; complete truncated coverage.
- Log actual user prompts verbatim plus referenced paths in current-session verbatim prompts.md, outside project/global folders. Exclude AGENTS.md instruction injections.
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
- Finish X before other parts, then integration; avoid subsystem oscillation.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-09: Owned collection windows/tabs close on terminal/Stop/failure; working tabs stay untouched. Capture must work while minimized; never auto-restore windows.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- Tests: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>; npm --prefix config test can fail file loading before collection. Python unittest: repo cwd, no PYTHONPATH override (duplicate imports break mocks). Explicit UTF-8 writes.

- 2026-10-11: Pinned fp32 MiniLM ONNX replaces Torch without changing vectors/spans. DuckDB256MB/2threads/256MBtemp;8-row vector batches/BLAS2. Package PASS/RAM open: docs/BLAS-RESOURCE-LIVE-OCT12.json.

## Current state

- Merged PR1/Core/extension+retry fix2efa1ad installed at migrated root; docs/MERGED-DEPLOYMENT-OCT13.json. Identity abcc pinned; one allowed origin. Stable browser storage retained; IDB queue0. Native Start click policy-blocked/NOTRUN; managed Core ready.
- Existing X220/219 observed proof and43-root cursor retained (docs/X-ACCEPTANCE-OCT10.jsonl). New root-atomicity/worker-recovery live gates open; failed13October detail mount is OF005.
- Archive/config/two full parents unchanged after deployment. Paused YouTube job recorded interrupted/system_restart with counts/errors retained; no automatic manual-pause resume.
- Installed newly generated8table backup preserves2full parents/cues/vectors/spans. Natural daily boundary/concurrent ingestion/failure scopes remain open.
- Gates: docs/RELEASE-GATES.md; UI: docs/LIVE-INTERACTION-CHECKS.md. PR findings/scopes: docs/CLAUDE-RELIABILITY-REVIEW.md; OF096–108.
- Installed malformed-response/network diagnostic fixes retained. New detail-channel recovery63tests/build PASS; deployment/live gate open (OF113). Newly initiated YouTube job paused with14channels/3transcripts retained. Source RSS500/discovery errors recorded; no broad source gate PASS.
- RAM experiments/fixes retained in OF070, deferred until end. Aesthetic work also deferred; no further styling work now.

## Current next steps

1. Browser access restored; Profile5 checkpoint found after fresh retry. Readiness fix0374c43 installed/hash9ed1332c; exact article25955chars/216blocks +3member thread and quote stored atomically in6record ACK (docs/X-ATOMIC-PARENT-STORAGE-OCT14.json). Native worker Stop caused user_cancelled terminal run; cancellation-marker timing unknown (OF116). Explicit Resume now clears old marker only after Core ACK;67tests/fullbuild PASS, nativeReload installed executing hash16eacbf7. Install → native same-run recovery test → broader X gates. Older220/219proof/43-root cursor retained. Saved stopping TEMPORARILY LIFTED for broad live validation; restore the checkpoint assignment and production regression before release.
2. Preserve YouTube archive/45/bothtrue/en and valid unacknowledged staging (OF091). Finish recovery/caption/model-outage gates: OF008/011/081.
3. Preserve X220/219 and43-root continuation; no replay. Exceptional cases: docs/X-CONTENT-ACCEPTANCE.md.

4. RAM gate LAST (user,2026-10-12): deferred until functional work/integration is complete. Resume OF070 from its measured results, rejected hypotheses, installed fixes and evidence pointers; do not restart diagnosis or claim the experimental partial process boundary passes the whole-service gate.
