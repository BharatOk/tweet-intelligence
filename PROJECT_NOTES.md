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
- Follow the exact ObservedFailures.md protocol below.
- Do not call the project complete until the user's live acceptance criteria have written evidence. PASS, FAIL, PARTIAL, and NOTRUN describe actual verification scope.

## ObservedFailures.md protocol

Purpose, kept in the file header: this ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch.

- Capture trigger: the moment you observe any app-related failure, however small, record it in this file before moving to anything else. This is mandatory.
- The file is EDIT-IN-PLACE. A new observation about an existing failure updates that failure's fields directly. Never append dated update subsections. Never create a second entry for a known failure.
- New failure = new entry with the next stable sequential ID (OF-0NN) and an Index row. Nothing else ever appends to the bottom of the file.
- Entry contract. Every entry always shows, each in its named field: (1) Status; (2) Hypothesis / established cause; (3) Evidence; (4) what has been tried, with results; (5) what has not yet been tried, if anything; (6) Dependencies; (7) the single smallest Next action. When a new observation changes none of these, it does not belong in this file.
- Hypothesis discipline: always state the current best hypothesis the evidence supports, never stronger. Revise it in place the moment new evidence arrives. Never promote a hypothesis to a confirmed cause without evidence. When a hypothesis is superseded, replace it with the new one and mention the superseded one in a single line (the full prior text is in git history).
- Preserve NOTRUN and BLOCKED wherever live evidence is absent. A passing code or fixture test never establishes live behavior.
- Every observation is classified exactly once: product failure, user-reported, or tool/sandbox-only verification blocker. State it in the right field; do not re-disclaim it elsewhere.
- Link related observations rather than multiplying root causes. One underlying failure keeps one entry; use the Related field and stable IDs to connect them.
- Include enough source paths, run IDs, and identifiers for a future session to resume without reconstructing prior diagnosis.
- Record results, not intentions. No "pre-retry" or "about to try" entries; update the entry after the result exists.
- Git history is the audit trail. Never preserve narration inside this file to prove what was done; commit messages do that.
- Keep the existing git commit discipline: update and commit the relevant entry as part of the same change as the code it describes.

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

## Current X resume point — v9 stopped; diagnose before rerun

- Actual run `run_20261007_090849_714612` interrupted by the real Diagnostics Stop click at `2026-10-07T05:26:27.369551-04:00`. 123 committed records = 0 new + 123 updates; 123 atomic receipts reconcile. 525 observer samples, 11 bounded HTTP timeouts. No terminal `timeline_items_examined` after interruption: **200-item gate NOTPASSED**. Saved records/thread members are not unique timeline parents.
- OF-003 active-error propagation is **live verified for the account-mount error class** through Core HTTP and Diagnostics (27 UI samples498–524). Stop callback `collector_stop_acknowledged:false`: backend terminalization and owned-window cleanup are verified, content-script Stop acknowledgement is not.
- OF-041 **FAIL/UNBUILT**: canonical article-backed root `2106847718639632443` stored empty raw/clean text as complete; source-end/member traversal complete does not establish article body. Source-confirmed early classification/forced-complete branch bypass; rendered article schema not yet inspected.
- Four `X_CAPTURE_FAILED` / `DETAIL_EXTRACTION_FAILED` account errors occurred for `2106107972846063850`, `2106103174117347630`, `2106039963846578340`, `2106061667935334753` despite original notifications retaining `Bharat/@OverTimeBharat`. During run detail was ready-complete/cards0. Same failed URL later loaded four cards and signed-in account in original window and a matching native-focus popup: permanent URL failure/logout is not supported at probe time. Exact transient mount/network/resource cause remains UNKNOWN. Preflight8s maps missing account UI to NOT_LOGGED_IN; do not blindly extend it.
- **Next X-only action:** capture page/network lifecycle in one bounded reproduction of blank detail before another ≥200 actual collector run. No new full run or unrelated subsystem work until diagnosis supports a surgical repair.
- Collection-window cleanup PASS: only original window `1705396376` remains. Original window was minimized during a later diagnostic probe; user/extension attribution unknown. Keep collection window unminimized; user working tabs remain untouched by the approved design.
- Evidence: `docs/X-BACKGROUND-V9-RESULT.json`, `docs/X-ARTICLE-EMPTY-COMPLETE-V9.json`, `docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl`; failure ledger is current-state/edit-in-place, Git carries prior history. Existing cap220 and checkpoint bypass remain temporary live-test settings; restore/verify saved checkpoint behavior before release.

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

## Resumption — 2026-10-06

The user asked to resume full project implementation in this same session. First prerequisite completed: rebuilt `C:\Users\mohit\Documents\Codex\2026-09-22\all-right-in-another-codex-conversation\verbatim prompts.md` from 44 canonical userMessage records across this chat's five continuation rollouts, preserving 49,447 prompt characters. Every body and SHA-256 was compared against source, including original line endings. Metadata is in the session outputs `verbatim-prompts-provenance.json`. The pre-existing partial session log was backed up; the polluted project-directory prompt log was neither read nor changed. Verification quirk: ordinary Python text reading normalizes CRLF; use newline='' when checking literal prompt fidelity.

The following attachment is user-provided material to think through, not settled architectural decisions or automatic feature requirements. Evaluate every concern as its relevant implementation is reached; write the chosen approach and one line of reasoning here. If it does not apply, record why. Mark its original bullet with ✅ only when it has genuinely been addressed, with rationale and applicable implementation/live evidence recorded below. Keep adding relevant new considerations while working. No concern is marked resolved merely because the attachment was appended.

## User-provided thoughts and considerations

Source: `C:\Users\mohit\.codex\attachments\bb54b17f-5337-448a-95b9-8f7d4850e762\Pasted text.txt`.
These are concerns to THINK THROUGH while you work. They are not decisions, not a checklist to mark off, and not optional reading. For each one, work out your own approach while implementing, write what you chose in the project notes with one line of reasoning, and never silently skip one. If you conclude a concern doesn't apply, say why in the notes.

The destination: X itself

- Parsing what a post's canonical text even is when the timeline card shows an ellipsis: the truncated DOM string or the fully expanded one, and how to know which you have.
- Deciding whether the ellipsis on a card is a truncation, a thread indicator, or both, before trusting any capture from it.
- ✅ Reading absolute post times from the time element's datetime attribute instead of the displayed "3h ago", which is worthless in an archive.
- ✅ Capturing the canonical status URL for every post instead of whatever shared-link form (?s=20, query params) it was reached through, so the same post is never two archive entries.
- Deciding how a post captured last week behaves everywhere in the app after it's deleted on X.
- Deciding whether a quoted post inside another post is its own archive record, a reference, or only prose inside the parent, and what search should return for it.
- Deciding whether a repost creates any record at all, and what the counter should count if not.
- Deciding whether images and videos in captured posts are archived, referenced by URL, or dropped, and what the library shows for each choice.
- Working out what t.co links should become in stored text: the wrapper or the real destination.
- Handling posts behind sensitive-content walls, age gates, or login prompts that appear mid-run on an otherwise signed-in profile.
- Deciding what happens to a capture when the signed-in profile's session expires partway through a run.
- Accounting for X's virtualized timeline recycling DOM nodes while you read them, so text read is text actually bound to the post you think it is.
- Anticipating the day X changes its card markup, and what the app should say versus silently mis-capture.
- Deciding how polls, link cards, and "prompt expands" UI inside a post are represented in stored text, or consciously declared out of scope in the notes.
- Handling emoji, unicode, RTL text, and multi-line posts through the full pipeline - DOM to message to Core to DuckDB to search results - without one layer mangling them.
- Deciding what "capture" means for a post whose author you block or who blocks the account mid-run.

Thread completeness

- Working out the terminal condition of a thread traversal: what proves there is no further post, other than "the page stopped showing more."
- Designing the behavior when a thread's middle post is deleted on X: partial archive, marked gap, or rejection - and what the user is told either way.
- Preserving each post's position inside a thread so the library can always show member sequence, not just a bag of posts.
- Deciding whether a thread captured before a new reply exists should ever be re-extended later, or is permanently frozen at capture time.
- Working out what the app shows for a thread whose capture was rejected as partial: nothing, a stub, or an explicit failed-capture record.
- Deciding whether the eight-numbered-posts settling behavior seen in the probe generalizes, or was luck of that thread's length.
- Handling "Show more replies" and the reply/new-post distinction so a thread traversal never wanders into the reply section and calls it thread.

Runs, progress, and stopping

- Designing what Run now shows within the first second of clicking, so it can never again look inert while it thinks.
- Making every run a first-class thing with an identity: ID, start time, source, counters, errors, terminal state - visible later, not just during.
- Deciding where run history lives in the app, since the user should be able to answer "what did last night's run actually do" without touching files.
- Designing a stall definition: how long with zero progress before the run itself declares something wrong, and what it says.
- Ensuring Stop is an acknowledged handshake, not a button that changes color while the collector keeps breathing.
- Deciding what a run interrupted by a reboot shows the next day: running forever, failed, interrupted - and whether it's resumable.
- Designing the failure path so one poisoned item cannot wedge the whole run, and the run reports the poison instead of swallowing it.
- Working out what the counters mean before displaying them: posts found, posts new, posts updated, failures - since 22 acknowledgments meaning 2 new posts must be explainable in the UI, not discovered in a ledger.
- Deciding whether a failed capture is retried automatically within the same run, retried next run, or never retried without the user asking.
- Designing what the user sees when a run completes but some items failed, so "done" can never masquerade as "all succeeded."

Scheduling and the account

- Deciding what happens when the machine was off at the scheduled time: skip, catch-up at logon, or run-late - and what the app says about it.
- Preventing a scheduled run from stacking onto an active manual run, and deciding what the user sees about the suppressed one.
- Designing due-gate behavior against clock changes, timezone settings, and long sleep/wake cycles.
- Making the actually-configured account the one the collector walks, so the saved handle and the crawling account can never disagree silently.
- Deciding what happens when a saved handle no longer exists, renamed, or suspended on X.
- Considering what the user experiences the first morning a scheduled run fires: does he learn it happened from the app, or only by noticing new rows?
- Considering a visible "last successful collection" timestamp per source somewhere permanent, so trust can be checked at a glance.
- Considering whether a completed or failed overnight run should announce itself at all, or whether silence is acceptable if the library is current.

YouTube lifecycle

- Resolving channels by handle, ID, and URL, then deciding which one is stored so a channel rename never orphans the record.
- Designing transcript unavailability so "no captions", "unsupported language", "auto-captions only", and "fetch failed" are distinct, recorded reasons, not one grey shrug.
- Deciding whether auto-generated captions are acceptable captures, degraded captures, or non-captures - and labeling them accordingly in the archive.
- Designing what Add does when the channel has fewer videos than the configured cap, and what it says about it.
- Designing behavior when a stored channel is deleted, made private, or becomes member-only on YouTube.
- Deciding whether Shorts exclusion happens at discovery or at fetch time, and what the counts show either way.
- Handling live streams and premieres: capture-worthy, skip-worthy, or wait-until-VOD - and where that's configured.
- Designing the channel row after a reboot proves nothing: the row itself should show its own health (video count, last fetch, last success) so persistence is visible without a test.
- Working out what happens when two runs (or a run and a manual action) fetch the same video concurrently.
- Deciding what a re-added channel does to its existing transcripts: dedupe, update, or duplicate - before the first re-add ever happens.

Transcripts, chunks, and embeddings

- Choosing chunk boundaries so a sentence cut in half is still findable by the words that were split across the seam.
- Deciding what happens to all stored vectors when the embedding model or its dimensions ever change, before that change is first made.
- Designing a semantic test that cannot pass on shared words: paraphrase queries, negative controls, and wrong-source controls.
- Deciding how posts, threads, and transcripts are mixed in one ranked result list, and whether the user can tell which kind he's looking at without reading.
- Working out whether cue-level timing is worth storing, and what would ever use it, before silently dropping it.
- Designing search results for long transcripts: which chunk is shown, whether matches are highlighted, how the user reaches the moment in the video.

Library and the app's everyday moments

- Designing the day-one empty library: what a new user with zero captures sees, and what it invites him to do.
- Designing the loading, empty, and error states for every filter and search path, since a blank panel is a lie about the archive.
- Working out search-as-you-type against a round-trip to Core: debounce, cancellation, and what happens to a stale response.
- Designing thread rows versus single-post rows so they're distinguishable at a glance, in every theme.
- Deciding what the detail view of an unavailable transcript shows instead of nothing.
- Designing every article and video detail action's real behavior, including what fails when the content is gone from the source.
- Working out the interaction of search, filters, and pagination so a filter change can never show rows from the previous query.
- Deciding what the app does when Core is offline while he's browsing the library, and how that's different from an empty result.
- Considering sort orders, date grouping, and sticky headers against how he'll actually hunt for an old tweet during outreach work.

Settings that actually do things

- Wiring every settings field to a runtime consumer, since a field that saves but changes nothing is a lie with a checkbox.
- Deciding whether each settings change applies to the next run immediately or needs a Core reload, and making the UI say which.
- Designing field-level validation feedback at the moment of typing, not just a save that fails.
- Working out the alias chain end to end - saved handle through collector behavior - with one source of truth and a live-verified readback.
- Designing the destructive-merge protection so one null schedule can never erase another setting again.
- Deciding what the policy selector's stored value means when the options list changes between versions.

Core, startup, and the machine

- Designing the extension's first call after logon to survive Core still waking up: retry with visible state, never an instant error he has to interpret.
- Designing a health state model that distinguishes not-started, starting, degraded, and ready, so Diagnostics never shows one word for four situations.
- Working out what OneDrive sync does to a live DuckDB file mid-write, and whether the archive should live outside a synced folder at all.
- Deciding the system's behavior when Brave auto-updates and relaunches mid-run.
- Working out what happens when two Core instances race at logon, and designing against it before it ever happens.
- Designing the Start backend button's failure feedback when the native host is missing, so the button never clicks into silence.
- Keeping collection work off his lap while he's using the machine: priority, pacing, and what a run costs his battery on an i3.
- Deciding whether scheduled runs should defer while he's actively working, or run regardless and stay quiet.
- Working out backups and recovery for the archive before any schema change ever touches it, so a migration can never be a one-way door.

Data integrity across months

- Designing recapture semantics from day one: same post seen again is an update, not a duplicate, and the counts say which happened.
- Deciding what the archive does when two sources report the same content with different text (edited posts, deleted-then-restored).
- Designing a reconciliation habit: after every run, the archive delta is checked against the run's claims, and any mismatch is loud.
- Working out how the app behaves at 10x and 100x the current archive: library speed, search speed, popup responsiveness on his machine.

Testing without waste

- Rehearsing reboot persistence in a way that proves channel and settings survival without ever opening the production database outside Core.
- Designing each live run to yield evidence for many gates at once, by observing every few seconds and tracing each item through every layer.
- Deciding what evidence distinguishes "feature works" from "today's thread happened to be easy."
- Planning the negative cases as deliberately as the positive ones: search with an empty archive, transcript for a captionless video, schedule saved with an invalid time, Stop pressed before any item is collected.
- Deciding what a PASS requires for interactions that need a real thread, a real Shorts-heavy channel, or a real unavailable transcript to exist that day, and what PARTIAL honestly looks like instead.
- ✅ Keeping a testing bypass like the last-saved stop on a visible list of things that must be restored, instead of in memory.

The user's actual goal

- Designing every status label so green always means something he could bet outreach work on.
- Deciding what the app tells him the moment it knows something failed, versus what it logs quietly, so silence is never ambiguity.
- Working out the first ten minutes after he opens the app cold: does it answer "is everything working and current?" faster than he can ask it.

## Current implementation/evidence — October 6 resumption

- Live Core was ready, sole PID 6352; X Home account matched @OverTimeBharat. Scheduled X run run_20261007_004246_540453 had remained active for over an hour with zero progress. View progress showed its ID and Stop control; the live Stop click changed the exact Core record to interrupted/user_cancelled, but the UI explicitly reported no collector acknowledgment. Stop handshake remains PARTIAL.
- Safe Core reload blocker: Windows exposes the configured base Python image for the venv launcher. stop.ps1 now checks the exact repo venv command/port against corresponding venv or pyvenv.cfg base images, including pythonw, preserving PID/start/creation checks. Eight identity tests pass, including unrelated-process rejection. Live stop/reload is next. Commit 283ee4e.
- Run-stall concern approach: retain the existing 30-minute collector budget and independently fail overdue X runs after 35 minutes in Core, even while YouTube is busy. Reason: an extension-worker timer cannot recover its own lost worker, whereas Core can enforce the already-existing budget without a speculative heartbeat protocol. Two focused temporary-database tests pass; live verification and earlier no-progress detection remain open, so the concern has no green tick yet.
- Added consideration: Windows venv redirectors can resolve to a different executable image than their command line; process ownership checks must handle that without broadening to arbitrary Python processes.
- 22:00 EDT Core reload live verification: stop.ps1 stopped only verified PID 6352; port became empty. One existing Scheduled Task start reached ready/connected on sole PID 16676, with no active runs. OF-032's foreground redirector stop/reload is now evidenced; background pythonw live stop remains NOTRUN.
- Temporary testing settings: at 22:03 EDT changed Max Posts Per Run from 220 to **8** using the visible Settings input and Save. UI reported saved; HTTP readback confirmed all top-level/x/accounts copies = 8. **Restore 220 through UI immediately after this bounded X run.** Existing worker bypass of last-saved stopping remains enabled and must be restored/verified before release.
- Browser caveat: a previously listed Extensions target disappeared; refreshing inventory yielded its new ID. Its DOM evaluation timed out; a subsequent app attach/read was slow but eventually succeeded. No browser reinstall/reconnect occurred. Do not call the slow app response a second failed call.
- Test efficiency finding: importing test_scheduler eagerly imports Core and loads the embedding model, delaying a non-embedding test. Isolated the new deadline tests in test_run_deadline.py so they finish in under a second without a model load or live DB access.
- Current bounded X run: run_20261007_020251_3e800b, manual, started 22:02:51 EDT. Timeline navigation works; actual Show this thread cards are present. Full thread extraction is unconditionally rejected by source. While batching, live health/status requests time out with the listener alive. Controlled test confirmed synchronous embeddings block the async ingestion route's event loop. Source corrected to a synchronous FastAPI worker route; also removed conditional import shadowing that threw before primary embedding calculation. Three focused tests pass; Core must be reloaded again after this run is terminalized, then live responsiveness retested.
- 22:07–22:09 EDT bounded run outcome: local worker marked X failed (root-not-mounted/thread failures), but finish request timed out at 8 seconds, leaving Core running. Live Diagnostics Stop changed it to interrupted/user_cancelled and warned no collector acknowledgment. Core counts 6 processed / 3 new / 3 updated; three corresponding tweet IDs have complete text and one 384-dimensional vector each. This is replay activity, not six new tweets. YouTube sibling run run_20261007_020251_b3655d succeeded with four channels/four completed transcripts; source total rose 70→74. Parent/chunk/reboot checks remain open.
- Temporary Max Posts cap was restored **8→220 through visible Settings Save**, confirmed by DOM and Core readback. The visible restoration list is the chosen approach for testing bypasses because session memory cannot preserve cleanup obligations. The green tick on that consideration means the list is maintained, not that last-saved release behavior is restored: **last-saved stop bypass remains OPEN for restoration before release**.
- A diagnostic detail page's background scroll timed out; the browser-use skill's documented activate-tab + same-scroll-once procedure succeeded and mounted author continuations/replies. The first detail page's root-not-mounted error may involve background rendering/virtualization; this remains a hypothesis, separate from the proven unconditional thread rejection. Diagnostic tab created by this task: 38E8A6CAAF7243469657E07E4898B0EC; close it after DOM investigation.
- b5e265d corrects configured-account dispatch/preflight and the off-by-one cap, with two focused regressions and passing production build. Loaded app script hash app-B0uyZeU- matches dist; loaded worker/content bundles expose the new expected-account fields. The exact extension Reload control was clicked. Task-created diagnostic detail tab was closed. Background Extensions/app reads can remain blocked until activated; once visible the same reads succeeded without reconnecting. Do not repeatedly diagnose the daemon for this observed visibility behavior.
- Second bounded retest temporarily changes Max Posts from220 to3 through visible Settings Save. **Restore220 immediately after this run.** Purpose: verify the final allowed item is attempted, Core health stays responsive during ingestion, and a real thread failure persists visibly. This retest does not claim thread capture success.
- Second live cap3 retest run_20261007_021830_8cbaeb failed visibly at22:19:51 after two thread failures and one normal recapture. Core remained responsive (8–96ms sampled reads), terminal error persisted, Run now re-enabled; cap restored220 through visible Settings Save. X count124 unchanged: worker saved=1 was an acknowledgment, not a new row. Thread completion remains FAIL.
- OF-035 source fixes preserve committed new/update/processed counts at terminalization, select success for last successful collection, show both active source runs, use actual attempt timestamps, and calculate due times from canonical per-source local schedules. Six isolated temporary-DB tests pass in2.392sec, including concurrent ingestion/health and deadline recovery. Live updated reporting requires Core reload; no live PASS yet.
- cb12703 Core reload live: safe stop onlyPID14788, existing task restarted. Current HTTP reporting correctly shows X attempted22:18:30, YT successful22:18:36, X next07:00 America/New_York. YT is presently overdue/unclaimed for today's automatic date, so earliest due legitimately reports now; manual success does not consume an automatic date. Both active source rows covered by isolated test; concurrent live schedule still open.
- OF-036 link-ellipsis distinction: live third thread member's ellipsis was an aria-hidden decoration inside a fully represented URL label, not missing prose. Strip only that decoration; genuine prose ellipsis remains partial pending canonical verification. Keep source dates unknown when absent, instead of substituting capture time.
- Test invocation: npm --prefix config changes process cwd toconfig and caused file resolution failures. The recorded successful root invocation is node node_modules/vitest/vitest.mjs run --config config/vite.config.ts -t '<exact title>'. Use it directly; do not repeat npm test resolution diagnosis.
- Thread source approach: accumulate canonical items before DOM recycling; bounded650px/0.8viewport steps; require three unchanged bottom checks without loading/unresolved continuation before source end. Keep authored prefix separate from all later context (including author's responses to outsiders); parent IDs stay null rather than invented. Store members/tweet_ids and individual canonical-verified tweets for vectors. Worker checks each member's direct page before complete; failure retains explicit partial thread, run reports failure. Source tests24 PASS, build pending; live end-rule generalization still OPEN.
- Live hidden detail pages mounted onlyroot, then foreground activation+scroll mounted continuations and replies. Production now temporarily activates its own detail tab and restores prior active tab only when the user has not changed focus. Reason: demonstrated rendering pause; never commandeer unrelated tabs. Quiet/background collection performance and focus-intervention live gates remain open.
- Live third test temporarily changes Max Posts220→2 through visible Settings Save; loaded worker confirms member_detail_verified contract. **Restore220 after this run.** App now correctly displays actual YouTube last success and actual last attempted; pending automatic YouTube due is reported now. Full schedule lifecycle remains open.
- Third cap2 live failure occurred at account preflight, not traversal; zero saved, two failed. Exact own-profile href fallback now has16 passing X regressions and a passing production build; old8sec wait was already present, so earlier wait hypothesis was corrected. Two HTTP3sec timeouts during sibling YT mean OF-033 remains OPEN. Cap2 remains temporarily active pending retest; restore220 afterward.
- Fourth actual cap2 run run_20261007_024206_b8c5f0 failed22:43:05; six committed records =four tweets plus two thread rows,0updates/1failed. First thread falsely markedcomplete and included author's anytime reply to another person while omitting third continuation. This is a defect in our Map insertion order, not a success. Source now merges later snapshots between observed neighbors and refuses complete on conflicting order/unparsed cards. Core startup narrowly reclassifies only revision1 of this exact known-invalid proof aspartial, preserving text and clearing unproved tweet associations. One repair fixture and two order fixtures PASS; production build PASS. Live repair/recapture next.
- Third/fourth observer evidence has gaps and changed target URLs when a temporary tab vanished. Fourth first read waited62sec and returned Clay; no Clay action occurred. Do not claim2sec observation across that gap. Future observations should retain session IDs per target and avoid reading soon-closing temporary tabs; current CLI default target fallback is a test-observation limitation, not a production collection proof.

- Fifth cap1 live run run_20261007_024811_c6796e succeeded22:48:38 (26.9sec). Correct ordered IDs[root2107471444917809292,2107476199949955312,2107501666916319233]; no anytime reply. Three canonical member pages directly verified, three settled source-bottom checks, revision2 consistent_order/parsed_every_card true. HTTP readback of each fulltext/date/URL and normalized384-vector recorded. Core counts4processed/1new/3updated match third member new plus root/self/thread updates.18 pinned browser-use samples~2.0–2.6sec observed root traversal/member pages/main timeline without target fallback; max sampled API592ms, no timeout. This is a scoped successful three-member example, not all-thread completeness or full release PASS.
- Source-date choice: parent's canonical time datetime emitted as posted_at; unknown remainsnull. Nested-quote/Unicode fixture plus live persisted root instant2026-10-06T14:02:02Z verify it. Canonical-URL choice: normalize parent status path, excludingmedia/analytics/querysuffixes; fixture andlive3URLs verify it. These two original concerns now have green ticks; t.co resolution remainsopen.
- Browser-use cdp supports session_id and _response_timeout. Pin bounded read-only sessions to ephemeral targets; this avoided helper fallback and gave actual2–2.6sec observations. A vanished tab cannot substitute an unrelated page.
- Settings1→220 restored through actual Save and HTTPreadback after successful scope. All bounded max-post changes are cleaned up. Last-saved-stop bypass remainsOPEN.
- Library Thread filter renders7realrows. First complete card click opened actual3-member modal withcorrectorderedfulltexts; modal result inJSONL. Secondthread stillpartial withexpandedroot. Five legacy complete records haveempty members/tweet_ids; OF-037 source repair and missing-content UI feedback pass7Python regressions and productionbuild. Live reload next.
- Remaining immediate work: verify OF-037 live; secondthread/deep/long/deletedmiddle/reorderedbranch cases; genuineprogress/stall/Stop; Core responsiveness underYT; semantic thread ranking; YouTube lifecycle/reboot/startup; outstanding84controls/gates. search.py presently sets threadcandidateembeddings=None despite membervectors, so semantic thread ranking is not implemented; vector presence does not prove semantic retrieval.
- Documentation-write recovery: Python's defaultWindows encoding rejected a green tick after opening PROJECT_NOTES forwriting. Restored exact committed UTF-8 bytes, then reconstructed only this turn's uncommitted additions. Always explicitly use UTF-8 and stage candidate before os.replace for Unicode document edits.
- OF-038 Thread-filter semantic ranking now consumes same-model stored member vectors and retains member matched spans in thread-relative character offsets. Isolated positive(no shared query words)/negative/incompatible-model regression PASS0.895sec. This is ranking plumbing evidence, not actual model-quality proof; live paraphrase next. Unified All-filter thread inclusion/expansion remains OPEN.
- Live actualmodel Thread paraphrase positive worked withzero shared querywords (semanticrank1, keywordranknull), but Antarctic geology negative returnedsame2threads. OF-038 is PARTIAL; cosine floor0.05 plusrank-onlyfusion yields identicalRRFscore despitedifferent relevance. Added actualsemantic_similarity reporting to measure first; choose boundedrelevance based on observed positive/negative controls, not a guessedthreshold. Core/extension currentlymatchinglastbuild except this additionalAPIscorefield needsreload.

- OF-039: live header recovered toConnected but Library remainedOFFLINE after Core restart. Pass connection boolean to Library effect so it retries current query/filter only on connection transitions; existing latest-request guard protects against stale results. Regression/build/live verification next; no full startup PASS.

- OF-039 four focused Library regressions PASS6.28sec; TypeScript/Vite/classic-script build PASS app-BfiW2n5g. Live reload/recovery remainsnext.

## Current focus — latest direct user steering
Finish X content script fully before moving to another subsystem. Capture/full thread, failure visibility, progress, Stop and restoration behavior need live observation and evidence. Other subsystem changes only when an evidenced dependency prevents this X verification. After parts are individually complete, run integrated tests. Library reconnect source committed fd7d65a; live reload NOTRUN. Semantic controls actualcosine positive0.271923/negative0.114098, threshold unchanged; search follow-up parked. Do not oscillate between unfinished subsystems.

- X-only retest preparation: extension Reload applied app-BfiW2n5g; Max Posts220→2 through visible Save, browserinput2 confirmed. Restore220 after terminal outcome. Use real worker RUN_NOW(source=x) via browser-use extension messaging to isolate X; do not claim globalbutton/integratedPASS. Secondroot canonical page2107458932851524089 shows2authoredposts, thenthird-party replies includingauthoranswer; DOM6cards. Spinner atfirstreadlaterhidden/removed; blockerhypothesis notyetproven.

- Sixth X-onlycap2 run run_20261007_032015_cd0074 took84.7sec, terminalsuccess/saved7 but no committedrecords: exact7payloadqueued attempts0 inIndexedDB. This is OF-040 false success. Source extraction produced correcttwo threadsequences(3/2members) withcanonicalfulltexts, but Corepersist/replay isblockingcompletion. Spinner hypothesisnotconfirmed; do notchangeit yet. Need fix queue/commit semantics and X delivery dependency, progressiveflushing. Some1secDOM/APItimeouts andinitialobservationgap mean continuousproofPARTIAL.

- Latest strict X acceptance: at least200timelineitems per live acceptance run, not7records/toptweets. Observeeveryfewseconds andtracedownstream, surfacearticles/Showmore/thread/blockers; absenceofanexceptioncasecannotbePASS. Savedcheckpointbypassmustremainlifted forrepeatedteststhroughthisphase, thenrestorebefore releasewithseparateevidence. Usercapcurrently220 restoredafterdiagnosticrun. Two-threadscopeneverfullPASS.

- X delivery atomicity/idempotency source testsPASS: injectedsecondrecord failure leavesnofirsttweet/noauthor/nocounts; samebatchretrygetsreceiptandnocountchange. Rawconnection usedthroughoutrealtransaction; embeddingsbeforelock. Frequentstatusroute syncworker protects eventloopwhileownerbusy. Latestliveoutboxeventuallyempty/secondthreadcomplete2members, but oldrun49processed fromrepeatedreplaycannotbeclaimedcorrect. Historicalfalsecounts remainflagged. Coremustreloadbeforelivefixedreceiptverification.

- OF-040 follow-upsource: X_BATCH durablywritesoutbox before network anddeletesonlyCoreack; IDB resolveswrite/delete ontransactioncomplete. Coordinatorflushespercaptureditem, separatescommittedsaved fromqueued, haltsonqueue; workerreportsqueued-only outcomePARTIAL ratherthanSUCCESS. APIacceptspartial andrepositorycannotfabricate saved/updated/processed withoutcommits. Focused22TS/5Python regressionsPASS; fullnewbuild/livepending. Queue recovery stillmustbeshown, partialhistorycurrentlyrecordsqueued_at_finish.

- X-only source tightening: everyordinarynewpost canonical-detailchecked, includingtextwithnoShowmore. Recheckaccount/challenge duringeachviewport; guardtext excludescapturedtweetprose so quotederrorphrasesarenotXrate/challenges. Parentthreadintent requiresexactcanonicalstatusanchor, excluding nestedquotecontrols. Canonicalsettledtextcanretainnaturalellipsiswithoutunresolvedexpand/data-truncated; timestampdetail_checked_at set. Actualarticlelinkspreservepreviewandfail explicitlyuntilfullbodybuilt; arbitraryexternalcardsnotarticles. Expandedscrollbound from60 toconfiguredcap. Newdocs/X-CONTENT-ACCEPTANCE.md keeps200volume/casesopen, nofullPASS.

- X-only19focusedregressionsPASS andproductionbuildPASS(content30.38k,worker26.74k). Livebefore reload: Corehealthy,noactive runs, max220 confirmedHTTP. Nextmatchedreload then≥200attemptobservedcontinuously; articlefullbody stillknownOPEN, acceptancecannotPASSuntilfixedandretaken.

- Wide X attempt run_20261007_034623_3d2743 (23:46 EDT, cap220/bypass enabled) FAIL/PARTIAL: only2 committed records, observed count unchanged over5minutes. Worker callback alreadyfailed with partialthread plus RUN_FINISH_FAILED (Core8000ms timeout), while liveDiagnostics stillrunning/errors[]. Exact source page becamehidden/root-only duringpasses4-9; fullthreadsourceend notverified. Browser-use JSONL wide-x-220-v1 preserves DOM/API evidence and read gaps. Next inspect version/visibility and terminate staleCore run through realStop; no new run or200PASS. Stalecoordinator reuse afterreinjection is source-supportedhypothesis, not proven cause.

- Diagnosis confirmed: Brave chrome.windows.getAll reports state=minimized/focused=false for solewindow1705395492. Hidden/root-only and zero-height DOM observations cannotprove completecapture. Current isolatedcoordinator source contains canonical-post guard, so stalecode hypothesis isnot supported for thisrun. Core finish route still ranblockingrepository/checkpoint onasync eventloop: test_health_responds_while_x_finish_waits_for_storage failed beforefix (health blocked0.5sec) vs prior sync-ingestion healthtest workingreference. Surgical fix dispatches unchangedfinish persistence throughStarlette threadpool; test resultpending. Stop UI interrupted staleCore run and correctlyreported no collectorack (collectoralreadyinactive), noowned detailtabs.

- X visibility/terminal fixes: 21 focused content regressions PASS after upgrading three detached-document fixtures to a rendered document; hiddenthread andzero-height canonicalcapture explicitlyrejected. 2 Core responsiveness regressions PASS, including failure-before/fix-after finish-storage wait. Browser-use activate_tab restored X visibility=visible/viewport826 withoutreconnecting. Minimization is now knownstate, not a browserconnection failure. Full200 acceptance pending; bypass/cap220 unchanged.

## X broad-run diagnosis and continuation — October 6/7

Working reference: cap1 run_20261007_024811_c6796e captured the first root plus two exact authored continuations, verified each canonical page, and persisted four records. Failing wide-v1 used the same root and revised capture build but had a minimized Brave window. Raw chrome.windows evidence: sole window1705395492 state=minimized/focused=false; DOM root-only/hidden and later innerHeight0. Browser-use activate_tab restored visibility=visible/innerHeight826; current wide-v2 then observed the same three canonical member pages and a four-record atomic receipt. This confirms rendering state as a capture dependency for this example; it does not guarantee all hidden pages behave identically.

| Variable | Failed wide-v1 | Working cap1 / new wide-v2 | Conclusion |
|---|---|---|---|
| Input/source | Same first root2107471444917809292 | Same root | Data identity held constant |
| Account/auth | Signed-in configuredhandle | Same handle | No observed auth failure |
| Browser lifecycle | Same connected Brave | Same connection | No reconnect needed |
| Window/rendering | Minimized, hidden, then zero viewport | Restored visible positive viewport | Confirmed dependency |
| Code version | Canonical-post guard present in isolated coordinator | Revised visibility guard | Stale-code cause not supported for v1 |
| Core finish | 8000ms timeout; stale running row | Sync threadpool persistence loaded for v2 | Deterministic regression confirmed event-loop blockage mechanism; exact live delay source remains partly unmeasured |

Network/resources/permissions are not categorically ruled out: intermittent1sec Core timeouts remain in raw evidence; no external ACL/DB process changes were made. Current relevant Core listener was safely verified/stopped PID8, one existing ScheduledTask restarted. Hidden capture now fails explicitly rather than fabricating source exhaustion. Commit253f145; 21TS/2Python focused checks and productionbuildPASS. No other subsystem resumed.

Current wide-v2 X-only run: run_20261007_035858_49d8af started23:58:58 EDT October6; cap220 via HTTP, saved-checkpoint bypass stillenabled. Observer session4097, script session outputs/observe-x-wide-v2.py, JSONL phasewide-x-220-v2-visible. As of~80sec13committedrecords (3new/10updated), two complete threads and normal canonical pages; progressing into another viewport. This is pending acceptance, not200PASS. Fullarticlecapture and unencounterednegativecases stillOPEN. Do not reload/stop the active run solely to update notes.

- Showmore utility deterministic FAIL: React replacingtweetText node afterclick yieldsfalsepartial; recycledsamecard withchangedstatusID andlongertext yieldsfalsecomplete. Two regressionsexecutedbeforefix andbothfailed. Smallestfix requerymountedtext andcheckcanonicalID before/after; currentlivewide-v2 stayson253f145 untilterminal. This is source/fixture evidence, not an observednewlivefailure.

- Showmore surgicalfix implemented: rereadcurrenttextnode afterclick andrefuse changedcanonicalID.25focusedTS testsPASS (twofailingfixturesnowPASS). Productionbuild/reload deliberatelypending untilwide-v2terminal, so newdetailtabs do not silentlymixcontentbuilds duringacceptance observation. Continueobserving253f145livebuild; sourcefix needsseparate livedemonstration.

- Wide-v2 terminalFAIL 00:03:52 EDT October7:41committedrecords=31new+10updated, failed2/queued0, durableCore errorhidden/no-rendered-viewport (not sourceexhaustion). Timeliney14460/h21885 withmorecards confirmspremature failure, notfinite36postfeed.147samples (~2sec),2HTTP1sectimeouts;40canonicalpagesobserved/36timelineIDcandidates (candidatecount includespossiblequotes, not a verified200count). Corefinish nowpersistedfailed insteadstalerunning. Source render guardis reporting a realvisibilitydependency, but activation/visibility recovery remains unresolved.25Showmorefix regressions/buildPASS; builtcontent30.95k afterterminal, reloadpending. Root-only nootherliveagentsrunning.

- User confirmed Bravewasminimized andwillkeepitrestored inbackground whilewatchingvideoinanotherbrowser. Do notinvestigate speculativewindow-processcauses; minimizedstateexplainsvisibilityloss. Separate wide-v2 root2107137264488722717 fulltext664chars/noShowmore butnormalverificationneverpassed; sample140-141 visible60x60progressbar nearviewportbottom, quotedvideo present. Candidate: media spinner incorrectlyblocksparenttextverification. Inspect its actualancestor beforechangingloadguard. Storageaudit40observedcanonicaltargets:38storedcomplete,eachvector384/unitnorm;2failedmemberIDs404explicitlyrecorded. Partialthreadparent retainsfullobservedmembers flaggeduncertain; nofakecomplete.

- Quotedvideo diagnosis confirmedlive: root2107137264488722717 hasfull664-characterbody/noShowmore while60x60progressbar belongs todata-testid=videoComponent insidetweet. Capturecurrentlytreatsmedia bufferingassource loading. Strongeratomicfixtures reproduce18sec mediawait andfalsecomplete aftergenuine source-loaderdeadline; initialfixturewaiting18sec hid thatdefect andwasstrengthened to3sec settlementassertion. Bothnewfixtures FAILbeforefix. Smallestfix ignoreonlyprogressbars underknownvideoPlayer/videoComponent, retain genuine source loaders, andreject canonical page whenstablepasses neverreached4. Livequoted-video evidenceJSONL phasequoted-video-spinner-diagnostic; owndiagnostic E76tabclosed.

- Captureloading source fix:27focusedTS regressions andproductionbuildPASS. Added explicit terminaltimeline_items_examined fromcoordinator uniqueparentcard count, separatefromtweet/thread memberstorage/retries; unknowncounter omitted ifcollector neverreturns. Needed toprove≥200 actualtimelineitems withoutinflatingmembercounts. Exactcapfixture nowasserts1timelineitem; fullchecks/buildpendingforcounteraddition. Visibilitydependency remains userconfirmedminimization, not speculativefocusrace.

- Quotedvideo/source-settlement/counter changes27focusedTS PASS; matchedproductionbuild pendingfinalreadback. Next reloadextension (Corefinishfixalreadyloaded), verifytimeline_items_examined existsinlivecoordinator beforewide-v3. Oldglobalcoordinator reusecanretainoldmethods afterreinjection; willverifyratherthanfreshhypothesisfix. UserwillkeepBraverestoredinbackground; no automaticfocus commandeering planned.

- Livebuild check afterextensionreload: oldisolatedcoordinator undefinedbeforeinjection; injecting currentcontent_x.js producedactiveRunIdnull/totalTimelineItems=true. Thus hot-reloadreuse didnotblock thismatchedload; no speculativecoordinatorrewrite made. Brave nowmaximized/focusedfalse whileuservideoinotherbrowser. Wide-v3 startcommand pendingunifiedsession55295; observer91431 phasewide-x-220-v3-volume initiallynoactive run. Neverdispatchsecondstartwhilefirstpending; observermayendbeforependingstartcompletes, soinitialgapsmustberecordedandrestartobservationwithoutrestartingrun.


## Current X continuation state — October 7, 00:18 EDT

Latest code commit5d04dc4: Show more current-node/identity fix, media buffering excluded from source loading, canonical deadline cannot falsely complete, and timeline_items_examined independent of archive records.27 focused content tests and productionbuild pass. Core finish persistence is already loaded with253f145's threadpool fix; no further Core restart needed for these content changes. Exact extension Reload and current content injection verified totalTimelineItems=true; no stale-coordinator rewrite was necessary.

Wide-v2 endedfailed after41commits (31new/10updated); all receipts reconcile.38 observed canonical targets have complete full text/date/URL and384-dimensional unit vectors in HTTP readbacks. Two unverified member IDs404 and their thread retains partial observed content. Wide-v3 failed immediately with0 timelineitems/0 records when X was active buthidden underanotherbrowser; no200PASS. Browser-use start session55295 and observer91431 havefinished; no active run remains. Ownapp target55F8F6DA4473A87C6BABC7A8ED33CF42; mainX4960AAB256AF3B4AEF9CB838CAA0A934; Extensions579D9CBD4C4D405A22376B2585CEDFCE. DiagnosticE76closed.

User confirmed minimizing Brave; now keeps it restored while watching another browser. Corrected earlier advice: fully covering Brave still yields hidden source state in this setup. Pending question asks for X partly visible (side-by-side) andready. Do not repeat long run while that condition is unresolved. Once ready, verify X visibility and launch exactlyone X-only cap220/bypass run with observationeveryfewseconds; verify actual≥200 unique timelineitems fromterminalcounter plus sourceevidence. Next quoted-video/rootrecapture must be observed; articles/longthreads/otherexceptions remainopen. StayonX; other subsystem work remainsparked. OF-042/043/044 now contain readable facts, hypotheses, changes andnextactions.

## Background collection requirement and approved native-focus exception — October 7

User needs production X collection while Brave is minimized, covered, unfocused or another tab is active; side-by-side readiness is superseded. Wide-v3's hidden guard failure alone did not prove X stopped loading. Direct live comparison now measures zero animation frames under real hidden state and JavaScript visibility spoof, versus 178 frames over approximately3sec with native focus emulation. Installed content detail handler extracted the same correct3-member thread in inactive/covered and fresh minimized tabs, with newly mounted DOM cards and3 source-end checks; member verification/ingestion and200-volume remainNOTRUN. All test tabs/overrides removed; Brave restored maximized. Full evidence/failed setup attempts: docs/X-BACKGROUND-CAPTURE.md, OF-042, JSONL background phases.

User explicitly approved a narrow exception to production CDP/debugger prohibition: extension chrome.debugger only for native focus emulation on X collection tabs during a run; detach on completion/Stop/failure. No browser-use or remote-debugging dependency in production; browser may show debugging notice. Next implement minimal lifecycle integration, inactive detail tabs, visible detach/permission errors, focused checks/build, then live production background run≥200 unique timelineitems. Scope remainsXonly; cap220 and temporary overlap bypass remain.

Native-focus implementation now built: extension manifest debugger permission; per-run XBackgroundFocus validates X URLs before/after attach, enables native focus, handles unexpected detach/navigation away, and disposes on terminal/Stop. Main timeline stays inactive; detail tabs are created inactive and never restore/steal focus. Stop during pending attachment cleans it up; run loses rendering → explicit failed Core result.42 focused tests and full TypeScript/Vite/classic-script build PASS (worker29.79k/content31.18k). Five original spec files surgically updated with approved exception; hashes/guard counts in docs/X-NATIVE-FOCUS-SPEC-AMENDMENT.json. Live production reload/native permission and200-run stillNOTRUN; no Core restart needed.

Production native-focus first run run_20261007_044247_649866 failed~10sec with native session disconnected; no records/200PASS. DirectCDP observer-displacement hypothesis was refuted by atomic attach/detach+eventread (zero events, focus stilltrue). Must record exact native onDetach reason/isolate minimization before retry; do not guess user cancelled. Current live app target579D9CBD4C4D405A22376B2585CEDFCE (reused ownExtensions testtab); manifest debugger nativeAPI available. ActualextensionReload clicked exact1193 hostID matches; Core unchangedhealthy. d3d48fe source42tests/buildPASS.

Native-focus diagnosis update: second production diagnostic run_20261007_044751_262b8f fails~6sec; bothmain1705395571 andowneddetail1705395947 onDetach=canceled_by_user within3ms. Precise events persistedJSONL background-production-v5-diagnostic. Atomic directCDP attach/detach, appsessionturnover, andsingle-sessionminimization allshowedno detach andnativefocusretained, so firstobserver-onlyhypothesisunsupported. Chromium warning destruction maps tothisreason; pendinguserquestion manualnoticeDismissal vsautomatic. Primarycollectionpaused aftertwofailures; no blindthirdrun. NativeproductionfeaturePARTIAL/source42testsPASS;200gateFAIL/NOTRUN. Allcallbacksfinished/noactivecollector; Currentapp579D9CBD4C4D405A22376B2585CEDFCE. NoCore restartneeded.


### Confirmed native cancellation cause — October 7

The user confirmed manually dismissing the debugging notice. This resolves the pending cause question for the observed simultaneous canceled_by_user detach events in run_20261007_044751_262b8f. Dismissing this notice cancels the extension debugger sessions, rather than merely hiding the notice. The installed worker promptly failed the run and cleaned its owned detail tab; no data/200-item success was claimed. No source change, browser reconnect or Core restart is required for this event. Do not suppress the notice or automatically reattach after cancellation. Next: leave the notice open and reuse the existing bounded browser-use observer for one X-only cap220 background run, with overlap bypass still active. Full background storage/200-item acceptance remains OPEN.


### OF-045 — Premature timeline exhaustion after four seen-card viewports

Observed run_20261007_045509_27fdde completed after24 unique timelineitems while minimized/unfocused; no native detach events. Last live DOM y25956.666+viewport826 <scrollHeight32090,11 mountedcards. This is not a source-end proof. Source executeTimelineScrape stops after four iterations containing only already-seen cards, without requiring bottom position or source-loading settlement. Long cards/virtualization can therefore end traversal before all timeline content is reached. Current hypothesis is this exact stopping branch; confirm with controlled long-card fixture before repair. Next smallest fix: continue scrolling seen cards until actual settled source bottom, report exhausted traversal budget as failure rather than complete. No200PASS. Core terminal/readback and every~2sec DOM sample persisted in JSONL background-production-v6. Quotedvideo post2107137264488722717 now complete664rawcharacters/detail_checked_at00:56:34.212 EDT;384dim finitevector norm1.0000000228. Run committed34records=25new/9updates (verify terminal Core counts below); counts.saved callback25 is newrecords, not totalprocessed.


OF-045 fix outcome: both new deterministic regressions failed before repair (tall-card continuation incorrectly saved1 instead2; stuck scroll falselyok). Collector now ends only after4 unchanged-height bottom observations with no visible source loader; seen cards above bottom keep scrolling. Exhausted scroll budget without cap/checkpoint/source-end becomes explicit failure. First repair test caught a local win variable shadowing ReferenceError; replaced with already-defined currentWin before any live reload.44 focused X/worker/native-focus/extract tests and full TypeScript/Vite/classic-script build PASS; content31.47k. No Core restart required. Live reload/retest remains next;200gate remains OPEN. Core terminal confirms v6 processed34=25new+9updates, receipt sums reconcile; source_end stop_reason stillnull in history (future explicit reason useful).


Current live retest b3521c4 — run_20261007_050523_a2fb44, JSONL background-production-v7. Exact Reload447 hostid verified; content31.47k. Reset existing source tab through notifications (no Home/coldtimeline), then realworker sourcex Run now. Main timeline began at0, Brave stayedminimized/unfocused; source cap220/checkpointbypass unchanged. OF-033 follow-up: status observation timedout atsteps7/18 with2sec bound, recovered nextsamples; noCore restart/duplicate, no categorical responsivenessPASS. New run active and observed everyfewseconds; do not startsecondrun/reloaduntilterminal. OF-045 actuallive traversalfix verification/200gate pending.


V7 observation update: run_20261007_050523_a2fb44 passed the old premature-ending region (timeline y28800 then32000;74 committedrecords). Nativefocus held with no detach. Brave changed fromminimized/unfocused tomaximized/focused; user directlyconfirmed manuallyrestoring it to observe script. Do notdiagnose thisasextensionfocus theft orattribute theentireruntominimization. Earlierminimizedsegment remainsvalid; laterstate recordedpersample. OF-045 source/livecontinuation scopedPASS,200gatepending. OF-033 intermittent2secstatus timeouts recovered; noCore restart/duplicate.


### OF-046 — Thread traversal budget ends during bottom settlement

V7 thread2106847718639632443 retainedpartial coverage despite bothobserved authoredmembers beingcanonicallyverified (2106847718639632443,2107154102635401664). ExactHTTPcoverage source_end_observed=false,bottom_checks=1,unresolved_continuation=false,consistent_order/parsed_every_card=true,revision2. Thus fullthreadPASS isabsent, notsilentlyfabricated. Source fixed26passes endsbefore the3bottomchecks required oncebottom reachedlate. Currenthypothesis: allow onlyboundedremainingbottomsettlement after normaltraversalbudget; firstinspect finalDOM heights/loading/signature toconfirm. Do notsimplymarkpartialcomplete orignorecontinuationcontrols. Otherlongerexample2106399902863597821 complete3members withbottomchecks3 andmemberverificationtrue. RawHTTP/everyfewsecDOM savedJSONL v7. Currentrunstillactive; no reload/codechange untilterminal, volumegatepending.


OF-003 recurrence in v7: afterpartialthread2106847718639632443 was stored withsource_end=false, active-run status continueserrors=[] (steps445-530) whileprocessed rises85→101. Source firstBatchError/totalFailed arelocaluntilfinish; no X_PROGRESS/error messagefound. This accuratelycounts committedrecords but hidescapturefailures duringlongruns. Nextsmallestfix afterterminal: reportper-itemfailure through existingworker/Coreerror persistence path (identifyroute beforeaddingone), keepactive statusrunningwithvisiblefailedcount/message, thenverifylive. Do notclaim activeerrors=[] meansnofailures. Currentrun mustfinishbefore matchedbuild/reload; ≥200items andarticlebody stillOPEN.


V7 terminalFAIL at~26minutes:119 unique timelineitems;153committedrecords=85new+68updates, receipt accepted/saved/updated sums reconcile. Native detacheventszero. Timeline y64800+viewport769 <height70186; no sourceend/200PASS. Source haltedon queuedbatch10records while earlierpartialthreadremained firsterror; Corehistory queued_at_finish10,failed1 and MANUAL_RUN_FAILED(partialthread), hiding queuecause. Thisis OF-040 recurrence +OF-003 lossoflatererror. Need exactoutbox last_error/IDs and whether Core latercommittedthose10; inspectHTTP andIDB, neverliveDB. Do notrestarthealthyCore. Immediate actions: repairlatebottomsettlement, visibleper-itemfailures, underlyingingestiontimeout andqueuederrorreporting; fresh≥200 retest afterward. Cleanup browserAPIread pendingunifiedsession76451; no new browsercalluntilreturns. No activeXrun according to terminalsnapshot.


OF-046 boundedrepair: reproduced exactbottom_checks1/source_endfalse withcontrolled26th-pass fixture beforefix. Allowsup to3additionalpasses onlyifbottomsettlementalreadybegan; newcontent/loading resetschecksandendsgrace. Sourcehandler intentionallyremainspartial untilworker verifieseachmember; initialfixturewronglyexpectedcomplete, corrected afterreadingbuildObservedThread (no productsemantics weakened).45focusedTS tests PASS; productionbuildpendingreadback. Liveexactrootverificationnext.

OF-040/OF-042 terminalfollow-up: browser-use IDB readbackoutboxempty; all9members ofthread2105976840456425509 plusparent areHTTPstoredcomplete/memberverified andreceiptcounts153. Thusqueued10 eventuallyacknowledged, notlost. Exactinitialqueuecause notyetknown (no last_error retainedaftercleanup); don'tinvent cause. The9members have119–266rawchars, soemptytext-embedding hypothesisdoesnotexplainthisbatch. Source upsert_threadonlystoresJSON, notnestedupsert/reembedding, rulingoutthatcandidate. Nativefocusfalsecommand rejects'Debugger isnotattached' fortimeline, provingextensionnativecleanup; ChromegetTargetsattached reflectsotherCDPclientsandcannotproveextensionleak. OnlysourceXtab remains. Corebatchalready sync/threadpool, so don'trepeatoldasync-routefix. Needmeasureembeddingvscommit beforetimeoutchange; statuslatency andqueuecauseremainOPEN.


Latebottom exactlive sourceprobe PASS on04b8907: freshinactive/minimized tab for2106847718639632443, actualinstalledcontenthandler nowreturns orderedIDs2106847718639632443,2107154102635401664,source_endtrue,bottomchecks3,consistentorder/parsedalltrue. Member_detail_verifiedfalse intentional: isolatedhandlerprobe didnotexerciseworker ingestion. Two originalmembers werecanonicallyverified inv7; newfullworker result stillNOTRUN. MatchedbuildPASS(content31.48k), exactReload447 verified. Taskcreatedprobeclosed/nativeemulationreleased; raw2secDOM evidenceJSONL late-thread-bottom-retake. NextXonly: persistper-itemerrors whileactive andmeasurebatchphase timings beforeguessingtimeoutcause, then≥200live run. Noother subsystem resumed.


X continuation: implement immediate capture-error persistence through the existing runs.errors array; preserve all failures instead of first-error-only. Add lightweight embedding/transaction timings to live status and batch receipts, without changing timeout or collector budget. Full worker/200-item acceptance remains OPEN.


October 7 active-error repair: reproduced missing pre-batch error with new content fixture; 47 focused TS checks pass (46 full focused set plus worker reporting regression). Four temp-DB Python tests pass. Root commit previously resolved partial-thread error; mixed member+partial-parent fixture failed before guard, now both capture and later queue messages stay unresolved/visible while status running. New capture-errors route validates active X run, bounded body/message/item ID and deduplicates. Failed report caches emergency error and collector stops explicitly. Batch-phase status and durable embedding/lock-wait/record-write timings added; runtime commit/total timing includes actual COMMIT. Timeout remains 8000ms. Production build PASS worker30.31k/content32.17k. Live matching reload/visibility/timing evidence next; 200-item gate and article capture still OPEN.


Matched b53a40b Core restart: verified/stopped sole PID22276, restarted existing ScheduledTask once; new redirector parent17312/base child20284. /health ready after about90sec, status storageok/active[]. Extension exact Reload445 hostjfif... loaded app-DUHrDPEs. Current targets changed: app955AFFA1EE7FC19E9BEE4DE28F57C1F7, X F45FC15F5F7CB0AF66543DDBD7A2153D; Chrome tabids app1705396499/X1705396768/window1705396376 minimized. Fresh browser-use permission accepted byuser. Wide v8 failed before any observed capture: Posts heading missing/notimeline; OF-047. Pending hidden-page helper read session14260; await/diagnose DOM before another actual run. Source cap220/bypass stillactive.


OF-047 current confirmed scope: new minimized inactive source haszero viewport/no notification cells despite nativefocus; viewportoverride didnotmountcards. Restoreonlydidnothelp inactive X; selectingXwhileminimized restoredsomeRAF butnotcards. Fresh own unfocused popup window rendered authentic notification card/15cells within6sec; probeclosedandallnativeoverridesreleased. Original Brave window1705396376 preservedminimized/unfocused, prioractive tab restored. Repeated-errors skill applied; diagnostics comparison in docs/X-BACKGROUND-CAPTURE.md. Awaiting user decision on temporary unfocused, nonminimized collectionwindow (main/detailtabs active solelyinownedwindow; close onterminal/Stop/failure). Do NOT treat this scoped rendering success as200-itemPASS, canonicalcapture/ingestion, or proof exactChromiuminternals. Source remainsb53a40b; no productionwindowchangeapplied. Observer stopped/noactiveXcollector. Cap220/lastsavedbypassstillactive.


October 7 user approved temporary unfocused collectionwindow. Source now createsone owned popup perrun (existingprofile,1000x800,focusedfalse), timelinefirsttab; canonicaldetail tabs activeonlywithinownedwindow. Workingtabsnotqueried/modified. Finally closesownedwindow onterminal/Stop/failure afterrelease.47focusedTS checks+productionbuildPASS (worker30.23k/content32.17k). Fiveoriginalspecs surgicallyamended; SHAprovenance docs/X-COLLECTION-WINDOW-SPEC-AMENDMENT.json. Liveactualfullrun next; no200PASS. Coreb53a40b stillmatchingnewerror/timingAPI, norestartneeded.
