# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-07. Read at session start and after context compaction.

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
- Log every user prompt exactly verbatim plus referenced paths in current-session verbatim prompts.md, outside project/global folders.
- Later direct decisions supersede planning documents; pasted critiques are evidence to evaluate, not automatic truth.
- Commit every repository file change; inspect status and stage only intended edits.
- Use the current installed browser-use skill and signed-in Brave profile; read current documentation, never substitute obsolete CLI/raw-CDP workarounds.
- Follow ObservedFailures.md protocol. Completion requires written live evidence for every user acceptance criterion.
- Actively observe X; STOP immediately on skipped Show more/Show this thread/article, stuck capture or missing intended action. Fix and verify that case before restarting the broad200run; never continue a known failure to reach an item count.

## Project goal and acceptance requirements

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles and tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval.

1. Inventory and exercise every clickable/interactable control in popup.html and every app tab on the installed extension. Follow each action through UI state, extension messaging, Core, storage, errors/retries, persistence and navigation. Record unique evidence for each row; fix and retest failures.
2. During an actual X Run now, observe screenshots/DOM every few seconds, including Show more/ellipsis, Show this thread on timeline cards, detail extraction, full continuation, tab/navigation recovery, terminal progress/error and Stop. Temporarily bypass last-saved stopping for traversal tests; verify final intended stop behavior before release. Test the actual automation rather than manually reproducing its work.
3. Adding a YouTube channel should automatically fetch the configured number of available videos/transcripts. Channel settings, full parent transcript, cues and ordered chunks must persist through service and machine restart. Unavailable captions/language states must be explicit.
4. Keep full parent text for long transcripts and X articles; chunks are additional retrieval records, not replacements for the complete source. Earlier source notes cited a 290,179-character transcript and 384-dimensional `all-MiniLM-L6-v2` vectors; those are historical observations requiring current verification.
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

Build from repo: `npm --prefix config run build`; verify loaded Core/dist versions and reload extension after source build.

## Settled decisions

- 2026-10-06: Mandatory delegation/main-execution restriction retired; choose method for task. Delegate explicitly requested side tasks.
- 2026-10-07: Finish X fully before other parts, then integrated tests; avoid subsystem oscillation.
- 2026-10-07: Require ≥200 unique timelineitems in one observed actual run; saved records/thread members cannot prove this gate.
- 2026-10-07: cap220/checkpoint bypass temporary for traversal tests; restore/live-verify intended stopping before release.
- 2026-10-07: Approved chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-07: Approved unfocused1000x800 owned normal window/run; timeline/detail active inside only, close on terminal/Stop/failure, working tabs untouched. Keep collection window unminimized.
- 2026-10-07: Notice dismissal cancels native sessions; do not suppress or automatically reattach.
- 2026-10-06: Pin browser-use cdp session_id/_response_timeout reads to ephemeral targets; never substitute unrelated pages.
- 2026-10-06: Root Vitest: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts -t '<exact title>'; npm --prefix config changes test cwd. Explicit UTF-8 document writes.

## Current state

- X repair21833f1 built/reloaded: quoted thread native opening/member verification and original article expectation forwarding;57tests PASS; collector/storage verification pending.
- V14 quoted thread miss fixed; observer timeouts V15/V16; V17 stopped on visible/zero-viewport detail. 3s startup render wait:58tests PASS; live verification pending. No200PASS.
- Current failure state/actions: ObservedFailures.md OF003/025/033/040–047; article collector verification underway; blank detail cause remains unknown.
- Evidence: docs/X-BACKGROUND-V9-RESULT.json, docs/X-BLANK-DETAIL-DIAGNOSIS-V9.json, docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl and docs/LIVE-INTERACTION-CHECKS.md.
- Other parts parked; handoffs separate unfinished features from outstanding tests. Concerns/checkmarks/rationale: considerations.md.

## Current next steps

1. Strengthen article observation and verify full article/preview behavior before broad run; OF041. Blank-page cause remains open (OF025).
2. Keep original working window untouched; verify detail viewport and owned-window cleanup.
3. Matching-build X-only ≥200-item run: observe every few seconds through capture/delivery/storage/vectors/terminal errors; cover Show more, timeline Show this thread, articles/blockers.
4. Verify Stop acknowledgement/cleanup/stall/queue receipts; restore/live-verify checkpoint stopping before release.
5. Finish other parts individually, then integrated gates; use handoff feature/test sections and interaction matrix.

## Responsibility split (permanent)

- Failures, hypotheses, fixes, NOTRUN/BLOCKED states -> ObservedFailures.md only.
- Per-control interaction/gate evidence -> docs/LIVE-INTERACTION-CHECKS.md and the handoff docs.
- Bharat's considerations attachment -> considerations.md (own file).
- This file holds ONLY: preferences, goal/acceptance, architecture/invariants, settled decisions, current state, current next steps.
