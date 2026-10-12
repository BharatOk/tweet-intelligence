# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-12.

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
- Commit every repository file change; inspect status and stage only intended edits.
- A shell tool session ID means the command is still running. Wait for its exit before any dependent edit/build/reload/interaction; verify prerequisites directly.
- Oct11 user: use the accessible signed-in browser; profile selection is not a blocker. Use browser-use and the latest installed extension. Preserve working tabs; pin each test target/context to its actual owning extension.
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
| Repository | `C:\Users\mohit\OneDrive\Documents\Gemini CLI` |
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

FastMCP later used SSE `/sse`, original plan stdio; verify current contracts before change. Verify extension `jfifbdkieikenoclifikagoibdekehpf` and observed `@OverTimeBharat`; no fixed-profile requirement.

Fast X iteration: source tests → `npm --prefix config run build:content` → reload → installed collector/storage. Full build for UI/worker/type-checking/release; never reload active runs. Equivalence: docs/X-FAST-ITERATION-CHECKS-OCT09.json; watch:content NOTRUN/no auto reload.

## Settled decisions

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- Finish X before other parts, then integration; avoid subsystem oscillation.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-09: Owned collection windows/tabs close on terminal/Stop/failure; working tabs stay untouched. Capture must work while minimized; never auto-restore windows.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- Tests: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>; npm --prefix config test can fail file loading before collection. Python unittest: repo cwd, no PYTHONPATH override (duplicate imports break mocks). Explicit UTF-8 writes.

- 2026-10-11: Same pinned fp32 MiniLM ONNX replaces unused Torch stack; vectors/spans unchanged. DuckDB256MB/2threads/data/tmp/256MBtemp bounds survive reconnect; search scores vectors in8-row batches. Package cap PASS; BLAS2/search equivalence PASS; RAM open. docs/BLAS-RESOURCE-LIVE-OCT12.json.

## Current state

- X220retained/219observed roots; production saved stopping restored, same-run Pause/Resume scoped PASS. Preserve later43-root cursor; no prefix replay. docs/X-ACCEPTANCE-OCT10.jsonl.
- Core recovery/absent-Core Start scoped PASS; reboot/logon/soak NOTRUN. docs/CORE-RELIABILITY-CHECKS-OCT09.md.
- Controls: docs/LIVE-INTERACTION-CHECKS.md; nav PASS: NAV-ACCESSIBILITY-LIVE-OCT12.json; upgrade PASS: UPGRADE-LIVE-OCT12.json (docs/).
- YouTube owner now reports182transcripts (exact source retry181→182); four-channel artifact summaries agree. Exact failed-source recovery/full parent/cues/vector PASS: docs/YOUTUBE-EXACT-RECOVERY-OCT12.json. Premiere rediscovery eligibility PASS; post-release/caption exceptions open: docs/YOUTUBE-PREMIERE-RECOVERY-OCT12.json.
- Retrieval repairs installed PASS; oversized worker interruption/automatic replay/full parent equality PASS: docs/OVERSIZED-BATCH-LIVE-OCT12.json. Host scope: docs/RELEASE-GATES.md.
- Local311backend collected/2skips and327frontend PASS: docs/LOCAL-REGRESSION-AUDIT-OCT12.json. Remaining features vs gates: docs/RELEASE-GATES.md.
- Transcript search/MCP retained-state and bounded8track projection installed PASS; alternate-track ranking/optional MCP selectors repaired (natural multi-track live NOTRUN). native replay/3overlapping requests preserve baseline responses. docs/TRANSCRIPT-SEARCH-STATE-OCT12.json; LIBRARY-SEARCH-REPLAY-OCT12.json.
- Transcript missing-vector reporting/history recovery installed;44focused regressions PASS. Healthy native Retry preserves checked sources; deliberate outage NOTRUN: docs/EMBEDDING-RECOVERY-OCT12.json.
- Transcript modal200cue paging installed: all16668cues/84native pages/text/timestamps, Previous/Next boundaries, reopen reset and short-source behavior PASS; parent unchanged. docs/TRANSCRIPT-CUE-PAGING-LIVE-OCT12.json.

## Current next steps

1. Complete remaining features/controls and exceptional tests separately in docs/RELEASE-GATES.md and docs/LIVE-INTERACTION-CHECKS.md.
2. Preserve YouTube archive/45/bothtrue/en. Finish installed model outage/source-card recovery and exceptional caption gates; OF008/011/081. Use current owner counts rather than the stale184track note.
3. Preserve X220/219 and43-root continuation; no replay. Exceptional cases: docs/X-CONTENT-ACCEPTANCE.md.
