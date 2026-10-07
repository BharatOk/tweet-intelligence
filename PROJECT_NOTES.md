# Tweet Intelligence - Project Instructions and Notes

Last updated: 2026-10-07. Read at session start and after context compaction.

## How to maintain this file

Edit in place using the fixed sections below; Git is the audit trail.
Failures go to ObservedFailures.md, not here; follow its exact protocol.
Keep state and next steps current at natural milestones; see the responsibility split at the bottom.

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

- 2026-10-06: Mandatory delegation and main-model execution restriction retired; choose execution method for the task. Explicitly requested side tasks remain delegated.
- 2026-10-07: Finish X content script fully before other subsystems; verify each part before integrated tests. Avoid oscillating between unfinished parts.
- 2026-10-07: Require ≥200 unique timelineitems/observed actual extension run; saved records/thread members do not establish this gate.
- 2026-10-07: Temporarily bypass last-saved stopping for repeated traversal tests; restore and verify final checkpoint behavior before release. Current cap220 and bypass are temporary.
- 2026-10-07: Approved production chrome.debugger solely for native focus on X collection tabs; detach on terminal/Stop/failure. Addresses background rendering without production browser-use.
- 2026-10-07: Approved one owned unfocused1000x800 popup/run; timeline/detail active inside only, close on terminal/Stop/failure, leave working tabs untouched. Collection window stays unminimized.
- 2026-10-07: Manual dismissal of the debugging notice cancels native sessions; do not suppress it or automatically reattach after cancellation.
- 2026-10-06: Pin supported browser-use cdp session_id/_response_timeout reads to ephemeral targets; vanished tabs must not substitute unrelated pages.
- 2026-10-06: Focused Vitest invocation from repository root: node node_modules/vitest/vitest.mjs run --config config/vite.config.ts -t '<exact title>'; npm --prefix config changes test cwd. Use explicit UTF-8 for Unicode document edits.

## Current state

- No active X collector after actual v9 Stop at2026-10-07T05:26:27.369551-04:00; run run_20261007_090849_714612 committed123updates/123receipts; ≥200 gate NOTPASSED (unique parent counter absent after interruption).
- Current production collector590ec5a/Coreb53a40b;47focusedTS/4temp-DB Python checks and production build PASS, scoped only.
- Diagnose blank canonical detail before another full run; article full-body capture remains unfinished. Failures, hypotheses, verification states and smallest actions live in ObservedFailures.md (OF003/025/033/040–047).
- Evidence: docs/X-BACKGROUND-V9-RESULT.json, docs/X-BLANK-DETAIL-DIAGNOSIS-V9.json and docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl; per-control evidence is docs/LIVE-INTERACTION-CHECKS.md.
- Temporary cap220/checkpoint bypass remain; other subsystem work is parked until X is finished. Both handoff documents separate unfinished features from outstanding tests/gates.
- User-provided thoughts and considerations, original checkmarks and recorded rationale: considerations.md.

## Current next steps

1. Capture page/network lifecycle in one bounded blank-detail reproduction; use the resulting evidence for the smallest repair, not a blind8s preflight extension.
2. Finish canonical article body extraction and prevent empty/preview roots from being marked complete; verify actual rendered schema and downstream storage.
3. Run one matching-build X-only ≥200 unique timeline-item acceptance run, observed every few seconds through capture, delivery, storage, vectors and terminal errors; cover genuine Show more, timeline Show this thread, articles and blockers.
4. Verify collector Stop acknowledgement, cleanup, stall reporting and queue/receipt reconciliation; restore and live-verify saved-checkpoint stop behavior before release.
5. After X is fully built and verified, finish other subsystems one at a time, then integrated gates; use handoff unfinished-feature and outstanding-test sections plus the interaction matrix.

## Responsibility split (permanent)

- Failures, hypotheses, fixes, NOTRUN/BLOCKED states -> ObservedFailures.md only.
- Per-control interaction/gate evidence -> docs/LIVE-INTERACTION-CHECKS.md and the handoff docs.
- Bharat's considerations attachment -> considerations.md (own file).
- This file holds ONLY: preferences, goal/acceptance, architecture/invariants, settled decisions, current state, current next steps.
