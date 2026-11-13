# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-21.

## How to maintain this file

Maintain PROJECT_NOTES.md in the project root as a lean project instructions/brief/durable-notes file - not a diary.

- Belongs: standing user instructions, goals and acceptance criteria, key invariants and paths, current state (max ~10 lines), current next steps.
- Never goes in: session narration, dated logs, "about to do" entries. Git history is the record of what changed and why. Content owned by a more specific file (failures, evidence, reference docs) goes there, with a one-line pointer here.
- Edit in place: correct stale lines, delete superseded ones, commit each change. Actively revisit Goals-driven Tasks: alter, improve, supersede, delete or add tasks whenever user goals benefit. Keep topic-owned details out of this file.
- Size budget: ~15,000 characters. Over budget means detail belongs in a topic-owning file - cut narration first, never instructions or decisions.
- After compaction invoke conversation-to-project-claude incrementally; read only transcript since the previous compaction, surgically update session-intelligence.md without regeneration/new brief, then read these notes and the intelligence. Never extract AGENTS as a user prompt.

Failures → ObservedFailures.md; control/gate evidence → docs/LIVE-INTERACTION-CHECKS.md; concerns → considerations.md. Keep their content out of these notes.

## Current user instructions and preferences

- Bharat runs Shark Outreach/SharkOutbound/SharkGTM on Windows11.
- Full end-to-end mandate (2026-11-12): work and complete the entire project without routine stops; creative liberty in pursuit of all user goals. Ask the Little Bird app (continuous screen-context capture; via Windows MCP/windows-harness) for ANY past-context question or low confidence. Stop and ask Bharat only when something requires him.
- Serve user goals rather than overfixating on mechanisms. Keep Core unattended/reliable; report it only when actionable, never repetitive healthy-status updates. Use the simplest complete solution. The current transformation is explicitly exempt from surgical-only limits: restructure/rewrite wherever justified by user goals while preserving every useful behavior and unrelated work/data.
- Define verifiable outcomes; build/fixture passes do not prove live behavior. PASS/FAIL/PARTIAL/NOTRUN must describe actual scope.
- Read requested files in the main task with Get-Content -LiteralPath "path" -Raw; complete truncated coverage.
- Session Intelligence is maintained incrementally after compaction: durable prompt substance → scoped stable imperative ID/merge; one-time outcomes → current state, referenced paths retained; no history/verbatim append. Verify every new prompt's substance; PROJECT_NOTES owns the forward brief.
- Later direct decisions supersede planning documents; pasted critiques are evidence to evaluate, not automatic truth.
- Commit and push each intended repository change to existing GitHub origin via Git CLI (user2026-10-13); preserve unrelated edits and shallow history.
- Wait for running command exit before dependent edit/build/reload/click; verify prerequisites. Core terminal status can precede browser cleanup: verify executor response and owned-target inventory before claiming cleanup.
- Use browser-use/signed-in browser and preserve working tabs. MUST match app/manager/worker browserContextId before reload/testing. Create owned tabs from pinned app/windowId; new_tab can choose a different profile when user focus changes. Fetched disk source is not executing-worker proof (OF110).
- Browser reconnect: drop stale browser-use connections and connect fresh before diagnosis; preserve browser/tabs, avoid repeat watcher questions. If needed/permitted, C:\Scripts\Watcher.ps1 runs BEFORE connection. Pin Brave9222; verify context/executing bytes/controls.
- Follow the exact Mandatory update protocol in ObservedFailures.md: two tiers, root-cause deduplication, named current fields, verified retirement and NOTRUN/BLOCKED preservation. Written live evidence required.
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
| Default archive | `data\tweet_intelligence.duckdb` |
| Local archive selection | `config\installation.json` (ignored); contract: docs/INSTALLATION-PATH-CONTRACT-OCT18.json |
| Extension source / built extension | `extension`, `src` / `dist` |
| Build configuration / scripts / tests | `config` / `scripts` / `tests` |
| Original specs | `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs` |
| Failure ledger | repository `ObservedFailures.md` |
| UI evidence matrix | repository `docs\LIVE-INTERACTION-CHECKS.md` |
| Browser documentation | `C:\Users\mohit\.agents\skills\browser-use\SKILL.md` |
| Session intelligence — sole copy | `session-intelligence.md` in this project root; maintain this sole file here with GitHub diff history; never mirror into the Codex session folder or outputs |

Startup/maintenance: docs/CORE-RELIABILITY-CHECKS-OCT09.md. Fixed task/Managed owns one child, retries15s; stop task/verified child before one restart. /health readiness; loading is not outage.

Only Core owns production DuckDB. Inspect HTTP; tests use temp/in-memory DBs. No second DB owner/daemon. DatabaseLockError wraps all DuckDB I/O failures: verify cause; do not infer lock/permissions.

YouTube transcript acquisition uses the isolated API worker, never browser tabs. Only explicit original-source/timestamp clicks open YouTube; close owned test tabs after link verification.

FastMCP later used SSE `/sse`, original plan stdio; verify current contracts before change. Verify migrated/pinned extension `abcckjflghfoiodbijgppbkfbojalidk` and observed `@OverTimeBharat`; no fixed-profile requirement.

X iteration: source tests → `npm --prefix config run build:content` → idle reload → installed collector/storage. Full build for UI/worker/release; never reload active runs. docs/X-FAST-ITERATION-CHECKS-OCT09.json.

## Settled decisions

- 2026-10-13: Pin the existing migrated unpacked ID abcckjflghfoiodbijgppbkfbojalidk via manifest key; Core/native host trust that sole origin. Preserves current profile-local IndexedDB across future folder moves; original jfif ID evidence is historical (OF108).

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- 2026-10-16: LIVE TESTING PAUSED. Reassess all subsystems from user goals, challenge assumptions, classify rewrite/transformation/minimal edits; finish justified changes before live acceptance. Thinking from scratch is not blanket rewriting. Before EVERY code change preserve all useful behaviors, however small. Review: docs/GOALS-FIRST-REASSESSMENT-OCT16.md.
- Finish X, then other parts and integration; no subsystem oscillation.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-14: Restored-page continuation deduplicates all committed seen IDs; anchor is diagnostic. X omitted it in80samples. Allow unseen/reordered cards; retain roots/counts/atomic ACKs.
- 2026-10-14: X runs use owned background tabs in the current existing browser window; NEVER create a collection window or close a user window. Close only owned timeline/detail tabs. Supersedes temporary-window approval. Minimized/background reliability and user focus/state preservation remain required.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- Tests: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file> (npm test can fail collection). Python: repo cwd/no PYTHONPATH override. UTF-8 writes.

- 2026-10-11: fp32 MiniLM ONNX preserves vectors/spans. DuckDB256MB/2threads/256MBtemp;8-row batches/BLAS2. Package PASS/RAM open: docs/BLAS-RESOURCE-LIVE-OCT12.json.
- 2026-11-12: Claude edition fully integrated (Oct 13-19 conversation): settings-driven LLM layer (llm/llm_queue/llm_routes), in-memory vector_index, manifest-first retrieval wiring (manifest/research/mcp_research_tools/semantic_chunking), rejected-posts store/restore, topic boxes. All files supplied by user (Downloads\files.zip); wiring: config.py DEFAULT_SETTINGS["llm"], core.py llm_routes.register(app) + mcp_research_tools.warm_index, search.py canonical semantic-chunk hook, mcp_server registers 18 tools (bottom-of-module import). Tool counts updated in config/README + __main__.py + MCP unit tests. Edition tests 39 OK; MCP trio 31 OK. vector_index fix: ai_ signatures count done/cleared/rejected results with max(ai_done_at) last; non-ai signatures put max(ts) last; incremental cutoffs old[-1] (ai_) / old[2] (non-ai). See docs/FEATURES-1-2.md and docs/gtm-agent-playbook.md.
- 2026-11-12: Claude-edition UI brief (docs/FEATURES-1-2.md section B) built and pushed (commit 63d3933): Rejected tab (#/rejected, filter+restore), LLM settings card in Settings (masked key, headers_json/request_json validation, status strip, errors tail, Test connection, rebuild confirm), topic-boxes viewer in DocumentDetailModal; api.ts LLM types/methods. Extension suite 484 tests OK; tsc -p config/tsconfig.json clean. Note: running Core predates the layer until restart, so settings.llm is absent and /v1/llm/* 404 - card shows the restart hint gracefully.

## Current state

- Latest X90f384 native popup successor retained2 roots, added1 exact392char post without recount; app variant passes (docs/X-POPUP-PARTIAL-CONTINUATION-OCT21.json). Actual staged malformed ACK retains prefix; real automatic recovery advances it. Native popup failed/successful Retry preserves all7 real records/root metadata byte-exact and avoids recount (docs/X-STAGED-ACK-CONTRACT-VERIFIED-OCT21.json). OF113/162/164 retired. Old42-root terminal/cursor evidence remains preserved; current profile lacks that cursor. Interrupted/minimized/network and other X gates remain.
- X204-root traversal intentionally stopped after native cleanup test; current checks below; older220roots/219observed proof and43-root cursor retained in docs/X-ACCEPTANCE-OCT10.jsonl. Worker-interruption/rendering gate open (OF129).
- YouTube audited baseline370; current owner reports525transcripts; source-integrity scope: docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json (not fresh canonical-caption equivalence). API/source/recovery and backup concurrency/failure gates remain open; preserve archive and verified snapshots.
- Release/UI gates: docs/RELEASE-GATES.md and docs/LIVE-INTERACTION-CHECKS.md. Merged PR findings: docs/CLAUDE-RELIABILITY-REVIEW.md (OF096–108).
- Live activity precedes Core durable counts. Native preflight/article/ordinary/thread Stop and cleanup pass in scoped evidence. OF134 late delivery after Stop repaired/installed: actual direct rejection/full retained source/native Retry once PASS; oversized native Stop/Retry same digest/staging cleanup/exact descendants also PASS (docs/X-STAGED-SAVE-STOP-LIVE-OCT15.json), OF134 retired. Native member Pause/Resume preserved seven root ACKs; busy-snapshot control repair passes installed app/popup (docs/X-BUSY-LIFECYCLE-CONTROLS-LIVE-OCT15.json). Other lifecycle/rendering gates remain open.
- X403571 finished with eight atomic updated records after native same-run Resume; quote thread/article proof: docs/X-QUOTED-ARTICLE-THREAD-REPAIR-OCT15.json. Normal guard/configured cap rebuilt and executing-byte verified; cold identity guard is30online seconds. Historical held YouTube e1d8db is now terminal failed (16channels synced); never resume that terminal row.
- Native configured4-root cap/final atomic delivery and12numeric invalid Save cases verified; original220/all preferences and production saved-stop restored (docs/X-CONFIGURED-CAP-VERIFIED-OCT15.json).
- OF135: shared512MiB stop/1GiB resume/5GiB warning guard built/tested/pushed; Core installation/live threshold gate BLOCKED by automatic approval review. Installed worker actual-source hold/native same-run Resume/four-record readback/one ACK/cleanup PASS; no installed Core threshold claim (docs/X-LOW-DISK-WORKER-LIVE-OCT15.json).
- Core25-record cap conflicts with full-root delivery;54tests pass for repair/direct+staged31records/abrupt temp-owner rollback. Installed after scheduled YouTube059791 ended; settings/eight sources unchanged, live long-source proof NOTRUN (docs/X-COMPLETE-ENVELOPE-REPAIR-OCT15.json).
- RAM progress in OF070; deferred until functional/integration complete. Aesthetics deferred.

## Goals-driven Tasks

1. Known source dispositions/offline work are reconciled; reproduce the remaining installed X failures, reopen source work only for evidenced survivors. Reproduce EVERY open failure afterward, repair survivors and retire only evidenced resolutions; radical ledger reduction must never drop unverified cases. Source decisions: docs/GOALS-FIRST-REASSESSMENT-OCT16.md and docs/GOALS-FIRST-FILE-DISPOSITIONS-OCT16.json. Current traversal repair: docs/X-PRODUCTION-TRAVERSAL-OCT19.json; terminal history/prefix state above. Offline scope is not installed proof. Then resume X-first failure reproduction through docs/TRANSFORMATION-FAILURE-RETEST.json, preserving archive/settings/IndexedDB and204observed roots.
2. Preserve actual saved YouTube policies (current45/en/include_shorts=false/include_live=true), archive and valid unacknowledged staging (OF091). Finish recovery/caption/model-outage gates: OF008/011/081.
3. X exceptional cases: docs/X-CONTENT-ACCEPTANCE.md; injected DOM rate/challenge failures/visible errors/zero delivery/owned cleanup PASS (docs/X-SOURCE-BLOCKERS-LIVE-OCT15.json); natural restrictions remain NOTRUN. Preserve prior evidence, no replay.

4. RAM LAST: resume OF070 measured/rejected/installed evidence after functional/integration completion. Never restart diagnosis or count the experimental partial process boundary as whole-service PASS.
