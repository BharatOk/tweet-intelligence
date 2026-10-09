# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-09. Read at session start and after context compaction.

## How to maintain this file

Maintain PROJECT_NOTES.md in the project root as a lean, current-state instructions file - not a diary.

- Belongs: standing user instructions, goals and acceptance criteria, key invariants and paths, settled decisions (one line: what, when, why), current state (max ~10 lines), current next steps.
- Never goes in: session narration, dated logs, "about to do" entries. Git history is the record of what changed and why. Content owned by a more specific file (failures, evidence, reference docs) goes there, with a one-line pointer here.
- Edit in place: correct stale lines, delete superseded ones, commit each change.
- Size budget: ~10,000 characters. Over budget means detail belongs in a topic-owning file - cut narration first, never instructions or decisions.
- Read at session start and after every compaction; also read the current-session verbatim prompts log after compaction.

See the responsibility split at the bottom; follow the failure protocol in ObservedFailures.md.

## Current user instructions and preferences

- Bharat runs Shark Outreach/SharkOutbound/SharkGTM on Windows11.
- Use the simplest complete solution; state material assumptions/tradeoffs; make only surgical changes and preserve unrelated edits.
- Define verifiable outcomes; build/fixture passes do not prove live behavior. PASS/FAIL/PARTIAL/NOTRUN must describe actual scope.
- Read requested files in the main task with Get-Content -LiteralPath "path" -Raw; complete truncated coverage.
- Log actual user prompts verbatim plus referenced paths in current-session verbatim prompts.md, outside project/global folders. Exclude AGENTS.md instruction injections.
- Later direct decisions supersede planning documents; pasted critiques are evidence to evaluate, not automatic truth.
- Commit every repository file change; inspect status and stage only intended edits.
- Use current browser-use skill and signed-in Brave Profile5. Assert app and existing X Home share browserContextId; new_tab default can select another profile.
- Follow ObservedFailures.md protocol. Completion requires written live evidence for every user acceptance criterion.
- X automation must tolerate future DOM changes: detect expansion controls by user-facing text, not CSS classes/test identifiers; preserve post/quote scope and fail explicitly when identity/completeness cannot be established. See considerations.md.
- Actively observe X; STOP immediately on skipped Show more/Show this thread/article, stuck capture or missing intended action. Fix and verify that case before restarting the broad200run; never continue a known failure to reach an item count.
- Own one complete behavior at a time: reproduce → surgical fix → focused regression/build → exact installed-collector/storage case → known feature cases → broad gate. Do not substitute documentation, repeated environment diagnosis or isolated fixture passes for acceptance. Keep one browser operator/observer and compact per-item expected/observed outcomes.

## Project goal and acceptance requirements

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles and tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval.

1. Inventory and exercise every clickable/interactable control in popup.html and every app tab on the installed extension. Follow each action through UI state, extension messaging, Core, storage, errors/retries, persistence and navigation. Record unique evidence for each row; fix and retest failures.
2. During an actual X Run now, observe screenshots/DOM every few seconds, including Show more/ellipsis, Show this thread on timeline cards, detail extraction, full continuation, tab/navigation recovery, terminal progress/error and Stop. Temporarily bypass last-saved stopping for traversal tests; verify final intended stop behavior before release. Test the actual automation rather than manually reproducing its work.
3. Adding a YouTube channel should automatically fetch the configured number of available videos/transcripts. Channel settings, full parent transcript, cues and ordered chunks must persist through service and machine restart. Unavailable captions/language states must be explicit.
4. Keep full parent text for transcripts/articles; retrieval chunks never replace the complete source. Verify actual model/dimensions and source spans.
5. Eligible live stored content must receive embeddings. Check vector dimensions/norms, missing-vector counts, correct spans, semantic paraphrases and negative searches for each content kind. Literal keyword overlap alone does not prove semantic retrieval.
6. Windows should start Core reliably at logon/restart. The extension Start backend control must launch it when absent and report ready or an actionable failure.
7. Max-post and max-video controls must actually limit collection, not merely save a value. Settings schedules, account, Shorts/live/language and policy choices must reach runtime consumers.
8. Keep original plan and release evidence honest. The original 23 gates and supplemental L01–L20 remain the release criteria; partial examples do not close whole gates.

## Architecture, locations, and invariants

| Component | Path / interface |
|---|---|
| Repository | `C:\Users\mohit\OneDrive\Documents\Gemini CLI` |
| Python Core | `backend\tweet_intelligence`; loopback `127.0.0.1:3010` |
| Production archive | `data\tweet_intelligence.duckdb` |
| Extension source / built extension | `extension`, `src` / `dist` |
| Build configuration / scripts / tests | `config` / `scripts` / `tests` |
| Original twelve planning/spec files | `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs` |
| Failure ledger | repository `ObservedFailures.md` |
| UI evidence matrix | repository `docs\LIVE-INTERACTION-CHECKS.md` |
| Browser documentation | `C:\Users\mohit\.agents\skills\browser-use\SKILL.md` |
| Handoff documents | [project brief](<C:/Users/mohit/Documents/Codex/2026-09-22/all-right-in-another-codex-conversation/outputs/project-brief.md>), [session intelligence](<C:/Users/mohit/Documents/Codex/2026-09-22/all-right-in-another-codex-conversation/outputs/session-intelligence.md>) |

Core is the sole production DuckDB owner. Inspect through HTTP; tests use temporary/in-memory DBs. Never open production DB from a second process or start duplicate Core. DatabaseLockError wraps all DuckDB I/O failures; verify cause rather than assuming lock/permissions.

FastMCP later used SSE `/sse`, original plan stdio; verify current contracts before change. Before interaction verify extension ID `jfifbdkieikenoclifikagoibdekehpf`, Brave Profile5 and signed-in `@OverTimeBharat`.

Fast X iteration: run exact source-test files first; for content-script-only changes use `npm --prefix config run build:content`, then reload the extension and verify installed collector/storage. It skips UI/worker rebuilding and type checking; use the full `npm --prefix config run build` for worker/UI changes and phase/release gates. Never reload during an active run. Equivalence evidence: docs/X-FAST-ITERATION-CHECKS-OCT09.json. Optional `watch:content` is not yet verified; it does not reload the extension.

## Settled decisions

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- 2026-10-07: Finish X fully before other parts, then integrated tests; avoid subsystem oscillation.
- 2026-10-07: Require ≥200 unique timelineitems in one observed actual run; saved records/thread members cannot prove this gate.
- 2026-10-07: cap220/checkpoint bypass temporary for traversal tests; restore/live-verify intended stopping before release.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-07: Approved unfocused1000x800 owned normal window/run; timeline/detail active inside only, close on terminal/Stop/failure, working tabs untouched. 2026-10-09 supersedes this: capture must work while collection/browser windows remain minimized; never auto-restore them.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- 2026-10-09: Root Vitest: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <exact repository-relative test files>;24preflight/worker tests passed in3s. Use -t within those files when narrowing further; whole-repo title filtering scanned209skipped tests/90s. npm --prefix config changes test cwd. Explicit UTF-8 document writes.

## Current state

- Execution-method critique: docs/INDEPENDENT-INVESTIGATION-2026-10-09.md. Subordinate code findings: docs/IMPLEMENTATION-AUDIT-2026-10-09.md; old reports are scoped claims, not release passes.
- X lifecycle12tests/build PASS after first-member/duplicate regressions FAIL-before; docs/X-FIRST-FAILURE-OWNERSHIP-CHECKS.md. Python157:7failures/1error. V22 interrupted; no200PASS.
- Core healthy after existing scheduled-task start; durable startup/exit cause remains unverified (OF-001).
- Installed collector verified combined authored/quoted thread, minimized viewport, exact Yassin recommendation boundary and natural Show more/storage cases. Article-end/200 gates remain OPEN. Core status timeout repeated on a>10s transaction; nonblocking last-verified status/current-phase repair passes regressions, installed/live verification pending. Observer lifecycle variants require confirmed target absence. OF-033/005; docs/X-CAPTURE-OCT09.jsonl.
- Keep verified JSON vector binding repair. Embedding logger/scheduled transcript false-success reproduced; details in implementation audit.
- Other parts parked. Failures: ObservedFailures.md; controls: docs/LIVE-INTERACTION-CHECKS.md; concerns: considerations.md.

## Current next steps

1. Continue the actual minimized collector with exact8s Core timing and target-specific browser failure evidence; stop on first failure.
2. Verify lazy article source end through actual collector/storage; then lifecycle and timeline counts. Natural Show more scoped case: docs/X-SHOW-MORE-LIVE-OCT09.json.
3. Matching build/Profile5 and Core; feature cases then >=200 observed run; stop first failure, restore/verify checkpoint.
4. Complete each other part, then integration; keep unfinished features separate from unpassed gates.

## Responsibility split (permanent)

- Failures, hypotheses, fixes, NOTRUN/BLOCKED states -> ObservedFailures.md only.
- Per-control interaction/gate evidence -> docs/LIVE-INTERACTION-CHECKS.md and the handoff docs.
- Bharat's considerations attachment -> considerations.md (own file).
- This file holds ONLY: preferences, goal/acceptance, architecture/invariants, settled decisions, current state, current next steps.
