# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-11. Read at session start and after context compaction.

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
- Use current browser-use skill and signed-in Brave Profile5. Assert app and existing X Home share browserContextId; new_tab default can select another profile.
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
| Handoff documents | [project brief](<C:/Users/mohit/Documents/Codex/2026-09-22/all-right-in-another-codex-conversation/outputs/project-brief.md>), [session intelligence](<C:/Users/mohit/Documents/Codex/2026-09-22/all-right-in-another-codex-conversation/outputs/session-intelligence.md>) |

Startup: scripts/start.ps1 -Background requests fixed task; Managed owns one child/retries15s. Maintenance: stop task → identity-guarded stop → confirm child gone → start once. Readiness /health; loading is not an outage. Details: docs/CORE-RELIABILITY-CHECKS-OCT09.md.

Only Core owns production DuckDB. Inspect HTTP; tests use temp/in-memory DBs. No second DB owner/daemon. DatabaseLockError wraps all DuckDB I/O failures: verify cause; do not infer lock/permissions.

FastMCP later used SSE `/sse`, original plan stdio; verify current contracts before change. Verify extension `jfifbdkieikenoclifikagoibdekehpf`, Brave Profile5, `@OverTimeBharat`.

Fast X iteration: source tests → `npm --prefix config run build:content` → reload → installed collector/storage. Full build for UI/worker/type-checking/release; never reload active runs. Equivalence: docs/X-FAST-ITERATION-CHECKS-OCT09.json; watch:content NOTRUN/no auto reload.

## Settled decisions

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- 2026-10-07: Finish X fully before other parts, then integrated tests; avoid subsystem oscillation.
- 2026-10-10: Require ≥200 unique timeline roots with live observation; honor user-requested checkpoint continuation without prefix replay. Core-row continuity is a separate scope, not an added volume requirement. Saved records/thread members cannot prove volume.
- 2026-10-10: Production saved stopping restored in source/build Oct10;93focused tests/full build PASS before browser-restart repair. Installed5efdec final stopping PASS:5new roots/6examined/0errors; full quoted article9102chars161blocks exact readback/cleanup. docs/X-SAVED-CHECKPOINT-STOP-OCT10.json.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-09: Owned collection windows/tabs close on terminal/Stop/failure; working tabs stay untouched. Capture must work while minimized; never auto-restore windows.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- Tests: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>; npm --prefix config test can fail file loading before collection. Fast build: docs/X-FAST-ITERATION-CHECKS-OCT09.json. Explicit UTF-8 writes.

## Current state

- Retained220 scoped PASS; f5f63d interrupted at43 by observer fallback; b1a4d6 subsequently failed on vanished browser-restart tab IDs.43-root checkpoint retained; do not revive terminal history or replay prefix. Prior retained220 includes219 directly observed roots; actual Overview/popup Pause/Resume and paused-seek Diagnostics Stop scoped PASS; other stage-specific gates remain open. docs/X-ACCEPTANCE-OCT10.jsonl; checkpoint seed adjacent.
- Same-run pause/resume scoped PASS: docs/X-OBSERVER-PAUSE-RESUME-OCT10.json. Method: docs/INDEPENDENT-INVESTIGATION-2026-10-09.md.
- Core recovery/absent-Core Start scoped PASS; reboot/logon/soak NOTRUN. docs/CORE-RELIABILITY-CHECKS-OCT09.md. Never restart healthy Core for tool failures.
- Vector binding repair retained; logger temp-DB failure fixed; YouTube transcript pipeline next after current known X capture/lifecycle repairs verified.

## Current next steps

1. YouTube: Mitchell45 parents audit, Short/full long transcripts, language change/error/recovery and staged paused-owner restart live PASS.12c385 reused169961chars/2858cues/197vectors after restart;124 retained tracks; production45/bothtrue/en restored. Diagnostics latest receipts live verified; metric recovery regression repaired. RSS/policy repair installed;89d5a8 actual Add completed2/0 (manual podcast175543chars/2806cues/230vectors; generated Short1283chars/49cues/2vectors), full hash/count/vector audit PASS. Lex flags restored; Settings45 restored through UI. Natural304/redirect gates remain NOTRUN. Captions unavailable, archived-live and cooldown gates remain open. OF-008/011; docs/YOUTUBE-LANGUAGES-LIVE-OCT11.json.
2. Storage audit492tweets/11articles/124tracks: all606 nonempty parents passed spans/hash/vector checks.13empty legacy rows had fabricated spans; installed owner maintenance cleared only those vectors and preserved every other field. OF-049. Retrieval noise/date/whole-word/All-thread repairs tested; install/live Library next, then remaining controls/integration. Preserve X checkpoints; do not replay200 prefix. Scoped219 observed roots and final production stopping evidence remain valid.
3. Close remaining X exceptional lifecycle/DOM gates from docs/X-CONTENT-ACCEPTANCE.md during release verification; no whole-X/release claim.
