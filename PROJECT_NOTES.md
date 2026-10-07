# Tweet Intelligence — Project Instructions and Working Notes

Last updated: 2026-10-06. Project: `C:\Users\mohit\OneDrive\Documents\Gemini CLI`. This is the maintained project-root record for all sessions working on this project. Read it at session start and after context compaction.

## How to maintain this file

Keep important and semi-important context here as work progresses: user instructions and preferences, decisions and their reasons, verified facts, hypotheses, failures, attempted fixes and results, partial work, dependencies, useful commands, evidence locations, and the next useful actions. Session memory alone is insufficient because context compaction can lose this material.

Edit the file dynamically as understanding changes. Correct stale statements, distinguish current facts from historical observations, and preserve useful evidence and reasoning when consolidating. Use whatever structure best supports the project; there are no required phases, permanent zones, numbered correction procedures, or append-only rules for this file. Read the relevant notes when resuming so already investigated failures are not diagnosed again from scratch.

The user removed mandatory delegation and the restriction that the main model could only plan or gather context. Execution method is chosen according to the task. This does not prohibit using subagents when useful.

## Current user instructions and working preferences

- Bharat runs Shark Outreach / SharkOutbound / SharkGTM on Windows 11.
- Use the simplest approach that meets the user's full explicit and implicit intent. State material assumptions and tradeoffs; avoid speculative abstractions or mechanisms.
- Make surgical changes: every edited line should serve the request. Preserve unrelated edits and match existing style.
- Define verifiable outcomes, then check the actual behavior. A build or fixture test does not establish a live feature pass.
- Read requested files directly with `Get-Content -LiteralPath "path" -Raw` in the main task. If output is truncated, complete coverage before drawing conclusions.
- Append every user prompt exactly verbatim, with referenced file paths, to `verbatim prompts.md` in the current Codex session folder. Keep that per-session log outside the project root and global Codex folder.
- Later direct user decisions supersede older planning documents. Pasted critiques and retrospective claims are reference material to evaluate against evidence, not automatic truth.
- Maintain Git commit discipline for each project-repository file change, including documentation. Inspect status and stage only intended changes.
- Browser interaction uses the current installed browser-use skill and the user's signed-in Brave profile. Read its current documentation before using commands; obsolete CLI or raw-CDP workarounds should not substitute for the supported method.
- Record each app-related failure in `ObservedFailures.md`, with facts/evidence, current hypothesis, attempted fix/result, status, dependencies, and the smallest next action. Revise hypotheses when new facts arrive rather than keeping a disproven cause.
- Do not call the project complete until the user's live acceptance criteria have written evidence. PASS, FAIL, PARTIAL, and NOTRUN describe actual verification scope.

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

## Architecture and locations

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

Core is the sole production DuckDB owner. Inspect live storage through Core HTTP; use temporary/in-memory DBs for tests. Do not start a duplicate daemon or open the production DB from another inspection process. Access-denied observations in one sandboxed launch are separate evidence from DuckDB process-lock behavior; do not collapse them into an assumed single cause.

The later session used FastMCP SSE at `/sse`; the original plan had stdio. Verify actual current transport and contracts before changing them. Historical live extension ID: `jfifbdkieikenoclifikagoibdekehpf`, Brave Profile 5, signed-in X `@OverTimeBharat`. Recheck these before interaction.

Build invocation used successfully: `npm --prefix config run build` from the repository. Confirm Core and loaded `dist` versions before live retesting; source fixes can exist while the running system remains old.

## Last established project state — historical, not refreshed on 2026-10-06

The handoff evidence reflects the September session. This document edit did not run the application, query current Core, reload the extension, or establish a new runtime pass.

- `ObservedFailures.md` had 31 categories through OF-032, with OF-024 absent. The 84-control matrix had 12 PASS, 9 PARTIAL, 4 FAIL, 59 NOTRUN. Read current versions before planning tests.
- One Scheduled Task start reached ready/connected after 78 seconds. Repeated Core-offline incidents, true logon/reboot/battery persistence, and the offline extension Start path remained unresolved.
- OF-032 blocked reload: historical sole listener PID 17844 was healthy; command line named repo `.venv\Scripts\python.exe`, but resolved image was `C:\Python314\python.exe`. `scripts/stop.ps1` refused ownership; Stop-ScheduledTask left listener alive. No process was killed or duplicate launched. Recheck current PID/ownership before any stop/start.
- X run `run_20260924_035501_9a7540` reported 22 save/update acknowledgments while archive total rose by two. Exact new/update ID reconciliation remained open.
- Same-tab X detail navigation caused BFCache/pagehide and closed message ports. Separate detail-tab code kept the timeline mounted in a probe, but latest real thread attempt still rejected partial capture and left the target unsaved. Sender URL, exact-ID, classic content-script build, timeout and privacy fixes improved source handling without closing full capture.
- User clarified that Show this thread appears on Home/followed timeline cards, not direct status URLs. Supplied example: `https://x.com/NickAbraham12/status/2102819305502982626?s=20`. Test the timeline card's expansion and actual continuation end.
- Unexpected manual X runs appeared without user click. Alarm default-trigger/dispatch source was corrected, but live due/overlap/date-claim behavior remained unverified. Exact collector Stop acknowledgment and run-specific progress also remained open.
- @MitchellKeller_ (`UCCGG9j6abrpdKNgKlMBh6Ag`) was added; three complete transcript records and one deeper parent/cues/chunks/vector check were observed. A four-channel run reported 21 complete/two unavailable. Core-interruption survival was seen; full computer reboot was not tested. One hybrid query shared literal terms, so semantic paraphrase proof remains open.
- Diagnostics Check Status/Export JSON passed limited live checks. Library rendered 50/166 after a later reload, and one `Arthur Brooks` query/All/Tweet path matched Core. Thread filter failed, then source fixes `e26653a`/`b2350e6` passed focused checks without post-fix live proof.
- Settings handle/Shorts aliases diverged, then were source-synchronized in `899b841`; X runtime still hardcoded `@OverTimeBharat`. Several Shorts/live/language/policy settings lacked identified runtime consumers.
- Independent schedule fields and validation landed in `7b88737`, `cb71bcb`, `d016464`; focused Python/UI checks passed, but old Core was still running and live due behavior remained NOTRUN. Malformed values already stored outside the update path were a remaining fallback risk.
- Original all-green legacy reports conflict with these later observations. They do not establish current completion.

## Open functionality and verification work

**Functionality:** reliable Core/task lifecycle and Start control; complete X expansion/thread traversal and account/runtime limit handling; visible run progress/stall/Stop; scheduled/manual coordination; YouTube Add/persistence and capture filters; meaningful embedding retrieval; real Library Thread/detail; Settings schedule/runtime effects; remaining Diagnostics/UI behavior.

**Tests/gates:** all outstanding original 23 and supplemental 20 definitions; every current interaction-matrix row; live X per-item/cascade observation; YouTube parent/chunk/vector and actual reboot persistence; paraphrase/negative retrieval; startup/battery/offline Start; outbox, backup/recovery, MCP/API, privacy, accessibility and other exact acceptance cases. See the separate feature and test sections in the two handoff documents for detail.

## Next useful actions and dependencies

1. Read current repo status, failure ledger, interaction matrix and live Core state. Preserve pre-existing changes; historical PID/status must not be acted on as current.
2. Resolve OF-032 through process/venv/task ownership evidence and a safe single-owner stop/reload path.
3. Load matching Core and extension builds, then retest committed Thread, alias and schedule fixes live.
4. Run one bounded X timeline-card capture, observe each layer, record first failure, fix the identified cause and retest.
5. Finish remaining functionality and interaction evidence, then close release gates only on their specified evidence.

## Repository and test caveats

At the October document update the repo still showed pre-existing modifications/untracked audit files, including AGENTS.md, runtime settings, scripts and historical records. No project code or runtime change was part of this update.

One focused API route test was blocked by installed FastMCP rejecting `sse_path`; some Vitest path-targeted runs failed collection, while a documented title-filter invocation worked. Keep tests marked NOTRUN when their environment prevents execution. Do not repeatedly retry a failing command without evidence about its cause.

## Latest maintenance change

2026-10-06: Converted the former procedural task record into this editable project record. Retained product requirements, safety-relevant architecture, historical evidence, failures and next steps. Removed retired mandatory execution-role directions from the two handoff documents. Current instructions in this file and the user's latest messages govern future work.

2026-10-06: Removed full-conversation references from both handoff files at the user's request. The project brief and session intelligence provide continuation context; no full conversation is required. Their separate unfinished-feature and outstanding-test sections remain intact. Established this canonical PROJECT_NOTES.md in the project root under the updated user instructions.
