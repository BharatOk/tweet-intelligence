# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-11-14.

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

- X-first failure reproduction (docs/TRANSFORMATION-FAILURE-RETEST.json): Batches 1–2 complete. OF-137 FIXED (HTTP projections byte-exact, docs/X-SOURCE-PROJECTION-NOV12.json); OF-067 FIXED (reversed response order PASS, docs/X-OVERVIEW-RESPONSE-ORDER-NOV12.json); OF-021 PASS (idle non-collector reload, docs/X-RECEIVER-RELOAD-NOV12.json); OF-004 due-attempt suppressed/no-op observed (docs/X-SCHEDULED-DUE-ATTEMPT-NOV12.json); OF-052 NOTRUN branches refused (no natural Retry-eligible interaction). Commits 36777e2..a8eaf2e.
- Disk: freed ~9.6 GB of verified reclaimable caches (D-042: codex-runtimes/huggingface/pip/npm/opencode/openwhispr/Brave caches/temp); 0.91→10.1 GiB free. OF-135 thresholds unchanged (512 MiB stop / 1 GiB resume / 5 GiB warning).
- run_20261030_011101_66447c resumed same run via app Resume (docs/X-PAUSED-RUN-RESUME-NOV12.json), advanced 14→106 saved (x_count 1047), then TERMINAL failed: OF-166 — temporary detail tab exceeded the 40s online dispatch budget capturing quoted-thread member 2120268768215511283 (X_CAPTURE_FAILED, retryable=true; commit 8c425cb). Terminal row immutable; retry the failed member explicitly.
- OF-137 deferred display preference implemented: LibraryView.tsx prefers raw_text over clean_text in openItem and thread member text (commit 07483a4; 484 vitest OK, tsc clean).
- OF-165 root cause fixed code-level in backend/tweet_intelligence/search.py (duplicate-handle exact matches collapse with author_ids; membership filter in all four branches; commit 9d1dc2d; 19 search/alias tests OK; full-suite failures confirmed pre-existing with fix stashed). Live activation pending sanctioned Core restart (never restart a healthy Core — defer to maintenance window).
- Durable invariants: preserve 204 observed X roots (docs/X-ACCEPTANCE-OCT10.jsonl holds older proof); historical terminal YouTube e1d8db never resumed; old Core binary predates the Claude-edition LLM layer until sanctioned restart (/v1/llm/* 404).
- OF-166 recurred: scheduled run run_20261114_014148_a98972 failed 2026-11-13 20:43 on @coldemailchris quoted post 2121349111941337196 (QUOTED_POST_INCOMPLETE, stage content_response; article_chars=34494 in both occurrences). Ledger commit 16c5ff2.
- OF-167 fixed code-level: /v1/status need_attention/unresolved_error_count now count only unresolved errors attached to the active/latest run per source (source-card surface), deduped; failed error read stays None, never 0 (commit e4beb40; regression test added; 5/5 OK). Live activation pending sanctioned Core restart, same as OF-165.
- OF-168 established: error-card Retry is a silent no-op for failed scheduled runs - RUN_NOW retry:true reads only the latest MANUAL run checkpoint (LATEST_MANUAL_RUNS_STORAGE_KEY), so the failed scheduled run's checkpoint (5 roots, after=2121331037569425656) was never used; three retry runs all success/saved 0; failed members 2121376828665606618/2121349111941337196 stay 404 in archive. Fix next: record the failed X run id in chrome.storage on run failure; retry uses it regardless of trigger.
- Batches 3-6 remain: Batch 3 rendering gates (OF-042/OF-129) need user permission to minimize the app window during collection; Batches 4-6 delivery gates need a terminal run (satisfied); OF-104/OF-040-physical-quota/OF-136 user-permission gated. OF-166 retry is meaningful only after the OF-168 fix.

## Goals-driven Tasks

1. Known source dispositions/offline work are reconciled; reproduce the remaining installed X failures, reopen source work only for evidenced survivors. Reproduce EVERY open failure afterward, repair survivors and retire only evidenced resolutions; radical ledger reduction must never drop unverified cases. Source decisions: docs/GOALS-FIRST-REASSESSMENT-OCT16.md and docs/GOALS-FIRST-FILE-DISPOSITIONS-OCT16.json. Current traversal repair: docs/X-PRODUCTION-TRAVERSAL-OCT19.json; terminal history/prefix state above. Offline scope is not installed proof. Then resume X-first failure reproduction through docs/TRANSFORMATION-FAILURE-RETEST.json, preserving archive/settings/IndexedDB and204observed roots.
2. Preserve actual saved YouTube policies (current45/en/include_shorts=false/include_live=true), archive and valid unacknowledged staging (OF091). Finish recovery/caption/model-outage gates: OF008/011/081. Source-integrity scope: docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json (owner reports 525 transcripts; not fresh canonical-caption equivalence).
3. X exceptional cases: docs/X-CONTENT-ACCEPTANCE.md; injected DOM rate/challenge failures/visible errors/zero delivery/owned cleanup PASS (docs/X-SOURCE-BLOCKERS-LIVE-OCT15.json); natural restrictions remain NOTRUN. Preserve prior evidence, no replay.

4. RAM LAST: resume OF070 measured/rejected/installed evidence after functional/integration completion. Never restart diagnosis or count the experimental partial process boundary as whole-service PASS.
