# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-13.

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
- Oct11 user: use the accessible signed-in browser; profile selection is not a blocker. Use browser-use and the latest installed extension. Preserve working tabs; pin each test target/context to its actual owning extension.
- Oct12 browser: run C:\Scripts\Watcher.ps1 before connecting with -BrowserProcess chrome,brave. Default discovery picked windowless Chrome; verified Brave port9222 works with process-local BU_CDP_URL=http://127.0.0.1:9222. Reuse BH_REQUIRE_EXISTING_DAEMON=1; revalidate endpoint ownership after restart. docs/BROWSER-ACCESS-OCT12.json.
- Follow ObservedFailures.md protocol. Written live evidence required for all acceptance criteria.
- X automation must tolerate future DOM changes: detect expansion controls by user-facing text, not CSS classes/test identifiers; preserve post/quote scope and fail explicitly when identity/completeness cannot be established. See considerations.md.
- X network outages must pause online-time budgets, preserve the current item/committed archive, resume automatically after reconnection, and keep Stop responsive. Brief and >40s outage live evidence required; never infer source end while offline.
- Actively observe X. Observation/tool access failure: pause the actual collector, preserve tabs/current item/seen IDs/deadlines, recover observation, then resume the SAME run; never restart from the top by default. Confirmed capture failure: hold and fix the exact case before proceeding; Stop only when the run cannot safely be retained.
- Finish one behavior: reproduce → fix → focused regression/build → exact installed collector/storage → feature cases → broad gate. Documentation/environment diagnosis/fixtures cannot replace live acceptance. One browser operator; per-item evidence.

## Project goal and acceptance requirements

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles and tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval.

1. Live-test every popup/app control through UI, messaging, Core, storage, errors/retries, persistence/navigation. Unique written evidence per control; fix/retest failures.
2. During an actual X Run now, observe screenshots/DOM every few seconds, including Show more/ellipsis, Show this thread on timeline cards, detail extraction, full continuation, tab/navigation recovery, terminal progress/error and Stop. Temporarily bypass last-saved stopping for traversal tests; verify final intended stop behavior before release. Test the actual automation rather than manually reproducing its work.
3. Adding YouTube channels must fetch the configured available videos/transcripts automatically. Settings/full parent/cues/ordered chunks persist through service/machine restart; explicit unavailable captions/language states.
4. Keep full parent text for transcripts/articles; retrieval chunks never replace the complete source. Verify actual model/dimensions and source spans.
5. Verify embeddings for all eligible live content: dimensions/norms, missing counts, spans, semantic paraphrases and negative searches per kind. Keyword overlap is not semantic proof.
6. Windows should start Core reliably at logon/restart. The extension Start backend control must launch it when absent and report ready or an actionable failure.
7. Max-post and max-video controls must actually limit collection, not merely save a value. Settings schedules, account, Shorts/live/language and policy choices must reach runtime consumers.
8. Release requires original23 + L01–L20 gates. Partial examples cannot close whole gates; keep plan/evidence honest.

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

Fast X iteration: source tests → `npm --prefix config run build:content` → reload → installed collector/storage. Full build for UI/worker/type-checking/release; never reload active runs. Equivalence: docs/X-FAST-ITERATION-CHECKS-OCT09.json; watch:content NOTRUN/no auto reload.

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

- PR1 merged into migrated master03c6735; local checkout fast-forwarded after exact-blob/index validation. Installed Core/extension verification still pending: docs/CLAUDE-RELIABILITY-REVIEW.md; prior evidence does not verify new runtime.

- X220/219retained/observed; saved stopping/Pause-Resume PASS. Retain43-root cursor/no replay. docs/X-ACCEPTANCE-OCT10.jsonl.
- Core recovery/absent Start PASS; logon/soak open. docs/CORE-RELIABILITY-CHECKS-OCT09.md.
- Owner205transcripts/18channels; original4/config/source survive natural reboot. Native18row postboot visibility PASS (docs/CHANNELS-POSTBOOT-UI-OCT12.json). Extra14 acquisition unverified; commit fence installed (OF-089). docs/YOUTUBE-TARGETED-SUCCESS-OCT12.json.
- Gates: docs/RELEASE-GATES.md; UI: docs/LIVE-INTERACTION-CHECKS.md; browser access restored: docs/BROWSER-ACCESS-OCT12.json.
- Regression: docs/LOCAL-REGRESSION-AUDIT-OCT12.json. Contrast/status semantics and reduced-motion native routes repaired/verified: docs/ACCESSIBILITY-STATUS-CONTRAST-OCT12.json; spoken screen-reader/full-state review open.
- Cue indexing/search/coordinator retention fixed; full sources preserved. Latest installed source: 6b7c6c1; docs/YOUTUBE-COORDINATOR-RETENTION-OCT12.json. Whole RAM remains unmet (OF070).

## Current next steps

1. Deploy PR1 safely; verify installed startup, same-run X recovery/IndexedDB/independent backup behavior, preserving actual paused YouTube run/counts/source. Functional reliability first; purely aesthetic work LAST (user2026-10-13).
2. Preserve YouTube archive/45/bothtrue/en. Aged complete staging retention installed/preservation PASS (OF091), natural recovery gate open. Finish model outage/source-card recovery and exceptional caption gates; OF008/011/081.
3. Preserve X220/219 and43-root continuation; no replay. Exceptional cases: docs/X-CONTENT-ACCEPTANCE.md.

4. RAM gate LAST (user,2026-10-12): deferred until functional work/integration is complete. Resume OF070 from its measured results, rejected hypotheses, installed fixes and evidence pointers; do not restart diagnosis or claim the experimental partial process boundary passes the whole-service gate.
