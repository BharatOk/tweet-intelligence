# Observed Failures

Living, evidence-linked ledger for Tweet Intelligence app failures and verification blockers. Entries distinguish observed product behavior, user-reported behavior, hypotheses, and tool/sandbox blockers. A passing code or fixture test does not establish live behavior.

## Mandatory update protocol

- Every worker who observes any app-related failure must update this file immediately, before moving to another task. Record concrete facts, timestamp or sequence, exact evidence source, affected layer, and whether the observation is a product failure, user report, or a tool/sandbox-only verification blocker.
- Immediately after proposing or trying a fix, or instructing another worker to try one, update the same numbered entry with the current best hypothesis, what was proposed/done, exact result if available, status, remaining dependency, and smallest next action. Do not wait for the fix to succeed before recording it.
- Challenge and revise hypotheses and plans whenever new evidence arrives. Keep prior hypotheses/results in the entry history with dates; mark superseded conclusions instead of erasing them. Never promote a hypothesis to confirmed cause without evidence.
- Use stable sequential IDs (`OF-001`, `OF-002`, ...). Link related observations rather than multiplying root causes. Preserve NOTRUN and BLOCKED where live evidence is absent. Include enough source paths/identifiers for another worker to resume without reconstructing prior diagnosis.
- Commit each change to this file. Project-level `AGENTS.md` requires workers to update and commit the relevant entry before moving on; stage only the intended file/hunk and never include unrelated dirty files.

## OF-001 — Core backend goes offline or fails to stay available after startup

- **Observed facts:** During this session the core was offline on multiple occasions (user reports two or three recurrences). `docs/LIVE-CORE-RESTART-EVIDENCE.md` records a sandboxed foreground start where DuckDB emitted `Access is denied` wrapped as `DatabaseLockError`, while the process still exposed health/status and run creation returned HTTP 503; an elevated background start reported a PID but did not become healthy within 60 seconds. A later elevated foreground run opened DuckDB and reported `/health ready:true`, `/v1/status storage_state=ok`, DB connected, and no active runs. That process later disappeared after its unified exec session became unavailable. The cause of the intermittent/background failure is not established. `subagent-core-live-restart.md` records the installed `\Tweet Intelligence Core` task (Bharat / Interactive / Limited); its action was changed for one test from `scripts/start.ps1 -Background -Port 3010` to foreground `scripts/start.ps1 -Port 3010`.
- **Evidence sources:** `docs/LIVE-CORE-RESTART-EVIDENCE.md`; `subagent-core-live-restart.md`; user report in current task context. Last documented concrete backend observations are dated 2026-09-23.
- **Current best hypothesis:** The background launcher/task lifecycle may fail to retain a healthy core child; this remains unconfirmed. The one scheduled-task foreground test did not produce a listener, but Task Scheduler reported `Queued` and `LastTaskResult=0`, so it did not establish that the foreground process actually ran. The earlier elevated foreground success disproved the narrower hypothesis that elevated foreground startup necessarily reproduces the access-denied failure. A limited-principal access issue remains unconfirmed.
- **Actions tried/results:** Elevated foreground startup succeeded once; elevated background startup failed readiness within 60 seconds; prior sandboxed foreground start showed degraded DuckDB/run-create behavior. One scheduled-task test changed only the action from `start.ps1 -Background -Port 3010` to foreground `start.ps1 -Port 3010`, retained Bharat / Interactive / Limited, and requested `Start-ScheduledTask` once. Readback: State `Queued`, LastRunTime `2026-09-23 23:41:25`, LastTaskResult `0`; no listener on port 3010; `/health` and `/v1/status` both connection-refused. No retry or further changes. This is not a successful startup and does not prove the task action ran.
- **Status:** OPEN; the single scheduled-task test did not establish startup or persistence because the task remained `Queued` and there was no listener. Result `0` is recorded as observed, not interpreted as proof of success.
- **Next smallest action/dependency:** Diagnose the queued state with read-only Task Scheduler queue/history and principal/action metadata; distinguish a queued request from an executed task (`LastTaskResult=0` did not correspond to a listener). The task action is currently foreground `start.ps1 -Port 3010`. Startup remains unverified; no second task start is part of this read-only step.
- **History:** 2026-09-23 initial ledger entry. Earlier observations include distinct launch modes and contexts; none alone establishes root cause.

### Latest update — 2026-09-24

This update supersedes the earlier `Queued` / `LastTaskResult=0` snapshot as the latest task observation; it does not establish why the task result and listener diverge.

- **Observed facts:** Read-only checks found `\Tweet Intelligence Core` in `Ready`, `LastRunTime=2026-09-23 23:54:05`, `LastTaskResult=2147943467` (1067). Task Scheduler Operational logging was disabled. At 23:54:08, a healthy port-3010 listener was PID 14332 running the repository `.venv` core command, with parent PID 3116; a subsequent parent PID 19276 exited. `/health` returned ready and `/v1/status` reported `storage_state=ok` and DB connected. The timestamps align, but task ownership of PID 14332 and the cause of result 1067 are unproven.
- **Current best hypothesis:** The task's recorded 1067 and the healthy listener are conflicting signals. The listener may have been created by a separate launch path, but no process ancestry evidence establishes that. Do not infer that the scheduled task succeeded or caused the listener.
- **Actions tried/results:** Read-only task, process, listener, health, and status observations only. No task/backend operation was performed. Task Scheduler Operational logging was found disabled; it was not enabled.
- **Status:** OPEN; core is currently evidenced healthy, while scheduled-task startup ownership/result remains unresolved.
- **Next smallest action/dependency:** Read-only compare the task action/principal and process ancestry for listener PID 14332 to determine whether it descended from the scheduled task; inspect only already available task/process evidence because Operational logging is disabled. No restart or task modification is included.

## OF-002 — X run remains active with zero measurable progress and no terminal failure

- **Observed facts:** `docs/X-LIVE-FAILURE-CHECKS.md` records run `run_20260923_064531_6cd6b8` still `running` at 12:24:44 +05:30 with all four item counts zero despite source count 56 and 14 unresolved errors. A later manual run `run_20260923_171031_bb2854`, started 22:40:31 +05:30, remained running across status reads at 22:44:27 and 22:46:42 with `items_total/saved/updated/failed=0`, empty counts/coverage/errors and null stop reason; core storage and DB were healthy. It was later deliberately cancelled after another zero-progress precheck; readback showed `interrupted`, `user_cancelled`, and no active run. This proves the run monitor did not surface a terminal failure during the observed intervals, not which lower layer stalled.
- **Evidence sources:** `docs/X-LIVE-FAILURE-CHECKS.md`; `docs/LIVE-INTERACTION-CHECKS.md` run addenda; run IDs above.
- **Current best hypothesis:** A collection/worker/content-script progress path can stall while the run record remains `running` and emits no item counters or errors. Layer/root cause is not localized. User additionally reports earlier observation of cascading content-script/backend failures without surfaced failure/progress; that prior live evidence is not present in the currently inspected files and remains a user-reported observation until recovered.
- **Actions tried/results:** Two read-only status observations established no progress; the second run was cancelled through its documented API after confirming it was the only active zero-progress run. No content collection or duplicate run was triggered in those observation packets.
- **Status:** OPEN; collection failure propagation and terminalization not live-verified.
- **Next smallest action/dependency:** During an explicitly authorized live run, correlate run-specific counters/status with the content-script dispatch and batch/outbox checkpoints; stop at the first layer that fails to advance and capture its exact error. Ensure the run ends in a visible terminal state with counts/reason. Do not infer collection success from `pending=0` alone.
- **History:** 2026-09-23 initial entry links two zero-progress runs; cancellation is a mitigation/cleanup result, not a fix.

## OF-003 — View progress does not display active-run progress or run-specific stop control

- **Observed facts:** At 2026-09-23 12:41 +05:30, clicking View progress from Overview navigated to Diagnostics. UI showed connection/storage, outbox, and recent errors but no active run ID, counters, or run-specific Stop/Cancel action. Read-only GET for `run_20260923_064531_6cd6b8` still returned `running` with empty counts/coverage/errors and null stop reason.
- **Evidence source:** `docs/X-LIVE-FAILURE-CHECKS.md`, observed run failure table and linked screenshot hash `C2135A...DC253`.
- **Current best hypothesis:** The View progress route is wired to general Diagnostics rather than run details, or Diagnostics does not render active-run state. The observation alone does not distinguish routing from missing view data.
- **Actions tried/results:** One live View progress click; route and visible content recorded. No fix tried.
- **Status:** OPEN; UX/API behavior after another active run is not rechecked.
- **Next smallest action/dependency:** Inspect the existing View progress handler and Diagnostics data/render path, then verify one actual active run shows its ID, counters, last progress/error and run-specific stop action. Do not change routing before confirming the desired existing contract/source.
- **History:** 2026-09-23 initial entry.

## OF-004 — Unexpected manual X run appeared without user Run now click

- **Observed facts:** A manual-trigger X run appeared active before the browser worker clicked Run now; current user explicitly confirmed: “No, I am not using it. I have not clicked it.” Run `run_20260923_171031_bb2854` had trigger `manual`. `docs/AGENTS.md` technical reference describes an alarm path that can invoke manual runs (exact scheduling/runtime semantics require code verification). No exact event/source that created this run is proven. A sub-agent click is possible but not established by evidence.
- **Evidence sources:** Current user reply; `docs/X-LIVE-FAILURE-CHECKS.md`; `extension/src/worker.ts:329-336`; `extension/src/api.ts:240-246`; run record/status observations.
- **Current best hypothesis:** A code-proven alarm path can create an X run labeled `manual`: `extension/src/worker.ts` calls `defaultApiClient.startRun('x')` for schedule/preflight alarms, and `extension/src/api.ts` defaults the trigger argument to `manual`. This makes the alarm path a concrete possible origin, not proof that this specific alarm fired at the recorded time. A worker/test dispatch also remains possible. User action is ruled out for this run by direct confirmation.
- **Actions tried/results:** Prior observation packets avoided clicking Run now or starting a duplicate. Existing stale zero-progress run was cancelled with readback. No dispatch-origin trace was captured.
- **Status:** OPEN; unexpected-run origin unproven. Do not attribute it to the user, an agent, or an alarm without event-level evidence.
- **Next smallest action/dependency:** Correct the scheduled collector path so the schedule alarm starts X only when due, uses the scheduled trigger, and records/finalizes its outcome; then verify those behaviors. The code-proven alarm path calls `startRun('x')` and the API defaults its trigger to `manual`. The exact alarm/event that created this run remains unproven; tracing alone does not resolve the scheduled-run defect.
- **History:** 2026-09-23 initial entry; user confirmation incorporated and narrows the cause set, not the exact cause.

### Latest update — 2026-09-24

This update supersedes the earlier hypothesis that tracing the unexplained run is the only next step. It records a new run and an independent source-level finding; neither proves a duplicate scheduled collection occurred live.

- **Observed facts:** Read-only run readback found `run_20260923_190457_b00f40` active with trigger `manual` at 2026-09-24 00:34:57 +05:30; the user did not click Run now. The updated alarm build had not been reloaded, so old browser code remained active; the exact event that created this run is still unproven. Alarm source fixes in commits `0ac80e4`, `712818c`, `751a384`, and `f3588cb` are built/tested, but live alarm behavior remains NOTRUN. Independent source review found the manual `core.py` path coalesces active X, while the newer scheduled path checks due/date and calls `prepare_automatic_attempt` without an active-X check; scheduler preparation checks date but not an active run. A due alarm during a long manual X run could therefore create a second scheduled X row/collector on the same tab and consume the scheduled date. This is a source-level risk, not a live reproduction.
- **Current best hypothesis:** The previous alarm dispatch issue has source fixes, but live browser code had not yet been reloaded during this observation. Separately, the scheduled backend path may lack an active-X guard before date claim, allowing overlap with a long manual run. The exact origin of `run_20260923_190457_b00f40` remains unknown.
- **Actions tried/results:** Read-only status observation and independent source review. No browser reload, API mutation, or live trigger occurred. Existing alarm fixes are committed and built/tested; the overlapping manual/scheduled case has not been tested.
- **Status:** OPEN; live alarm dispatch is NOTRUN, and the scheduled/manual overlap risk is source-reviewed but unimplemented and not live-reproduced.
- **Next smallest action/dependency:** Proposed minimal fix: backend checks for an active X run before claiming the scheduled date and returns a quiet no-op; the extension worker must honor that outcome and avoid dispatching a second collector. Add a focused test for a due scheduled attempt while a manual X run is active, verifying no second scheduled row/collector and no date consumption. Mark this fix unimplemented until a code commit; only then reload the build and perform separately authorized live verification.

## OF-005 — X capture completeness and navigation recovery are not reliably evidenced

- **Observed facts:** User reports earlier in this session that Show more expansion, thread handling, and Back navigation have failed; this is user-reported and the exact failed items/errors are not in the inspected evidence. `docs/X-LIVE-FAILURE-CHECKS.md` has tweet enumeration, full/truncated text, Show more, thread traversal, Back recovery, saved checkpoint, outbox persistence, restart persistence and terminal counts as NOTRUN. A limited browser JSON observation showed `Show more` but was truncated and did not verify any item. `data/x_live_observation_evidence.json` reports selected aggregate pass fields including `F4 (Thread Back Button return to /i/timeline): PASS`, but `entered_thread_status:false` and thread delta 0; that artifact does not establish the reported complete real-item flow and conflicts with broad NOTRUN gates. Preserve both facts pending reconciliation.
- **Evidence sources:** User report in current context; `docs/X-LIVE-FAILURE-CHECKS.md`; `data/x_live_observation_evidence.json`.
- **Current best hypothesis:** Collection can encounter truncation/thread/navigation paths whose completeness and recovery are not consistently captured; no single mechanism is established. Existing project AGENTS documents known hazards around click dispatch, route polling, and history.back, but these design notes do not prove the current live failure cause.
- **Actions tried/results:** Limited read-only DOM observation; no item-by-item text capture, Show more action, thread navigation or Back exercise in the cited failure-check packet. Separate artifact claims a route return pass without entering a thread; do not treat it as a full pass.
- **Status:** OPEN; user-reported failures plus incomplete/conflicting live evidence.
- **Next smallest action/dependency:** In the next authorized real extension run, track one item end-to-end: stable ID, pre/post Show more text, thread URL/content if present, UI Back return and position, submitted batch, committed server row. Reconcile the aggregate F4 claim against actual steps before changing code.
- **History:** 2026-09-23 initial entry; separates user report from observed NOTRUN status.

## OF-006 — X batch/content pipeline may report success without saved content (reported; unverified)

- **Observed facts:** The orchestrator supplied this as an already observed failure category: “content batch false-success.” No concrete batch ID, response, UI message, or readback evidence was included in the available project records inspected for this ledger. Record as inherited report pending source recovery, not as independently verified behavior.
- **Evidence source:** Parent task brief; supporting incident evidence not found after reading `docs/X-LIVE-FAILURE-CHECKS.md` and `docs/LIVE-INTERACTION-CHECKS.md`.
- **Current best hypothesis:** The source-level false-success path was confirmed and changed: missing worker response was treated as success and a rejected batch result was ignored. The code correction does not prove the live UI→worker→core→persistence path now reports the correct result.
- **Actions tried/results:** Commit `e459545` changes the X batch-result path (+16/-3): `sendBatchToWorker` missing-response is no longer treated as success, and rejected batch results are handled. Live confirmation remains NOTRUN.
- **Status:** OPEN for live verification; source defect and code correction are recorded, but the user-visible batch/persistence result is not yet live-passed.
- **Next smallest action/dependency:** On an authorized real batch, observe the response through worker/UI and verify matching item IDs in core readback; confirm missing response and explicit rejection cannot be surfaced as successful persistence.
- **History:** 2026-09-23 initial entry was an unverified orchestrator report. 2026-09-24 update: source defect confirmed; commit `e459545` records correction; live behavior still NOTRUN.

## OF-007 — Run now behavior has been described as inert; current app click remains NOTRUN

- **Observed facts:** Orchestrator reports “all-source Run now originally inert.” The files inspected document popup/app Run now as NOTRUN in the relevant packets; app Overview exposed the button after stale-run clearance, but no click occurred. Source-level all-source orchestration/UI error handling was subsequently changed in commits `76cb00b`, `dacc399`, `9c4148f`, and `4ec0bbc`; X finish/dispatch handling was changed in `136254e` and `61a49d8`. Thus the earlier inert behavior is a reported incident, code fixes exist, and current live behavior remains unverified.
- **Evidence sources:** Parent task brief; `docs/LIVE-INTERACTION-CHECKS.md`; `docs/X-LIVE-FAILURE-CHECKS.md`.
- **Current best hypothesis:** The listed commits address source-level orchestration, visible error reporting, and X dispatch/finish behavior; they do not prove all-source Run now works live or explain the original inert report by themselves.
- **Actions tried/results:** Commits `76cb00b`, `dacc399`, `9c4148f`, `4ec0bbc`, `136254e`, and `61a49d8` contain the reported code fixes. No live Run now click after stale-run clearance is recorded.
- **Status:** OPEN; Run now remains NOTRUN in the live app.
- **Next smallest action/dependency:** One authorized app Run now click with a unique run ID; capture UI result, worker dispatch, X/YouTube outcomes, core readback, and visible terminal result.
- **History:** 2026-09-23 initial entry. 2026-09-24 update: source fixes committed; live Run now remains NOTRUN.

## OF-008 — YouTube channel add, persistence, and transcript pipeline remain unresolved / unverified

- **Observed facts:** Orchestrator identified prior issues involving YouTube add/persistence/transcripts. The inspected live interaction matrix lists preview/add, persisted channel row, sync/ingestion, transcript and saved data gates as NOTRUN. One earlier Channels route-only observation showed `TRACKED CHANNELS (0)` while core was offline; it proves the route rendered, not an add or persistence failure. Existing evidence reports three channels and 25 transcripts in an aggregate artifact, but no item-specific add→database/API readback or transcript completion for the reported failure is established here. Backend fixes for manual YouTube sync and late progress handling are recorded in commits `2d9166a`, `ee2322e`, `172342b`, `25eb406`, `aee920c`, and `e8d16ec`; focused temporary-database tests passed, but live add/persistence/transcript checks remain NOTRUN.
- **Evidence sources:** Parent task brief; `docs/LIVE-INTERACTION-CHECKS.md`; `data/x_live_observation_evidence.json`.
- **Current best hypothesis:** The cited backend fixes address manual sync and delayed progress, but extension add/persistence and the complete transcript pipeline still lack live proof. Focused temporary-DB test passes do not establish real-channel persistence or transcript availability.
- **Actions tried/results:** Commits `2d9166a`, `ee2322e`, `172342b`, `25eb406`, `aee920c`, and `e8d16ec` contain the reported backend fixes; focused tests used temporary databases and passed. Earlier route-only UI observation was offline. No end-to-end live add/readback/transcript test is recorded.
- **Status:** OPEN; live channel add, persistence, sync, and transcript checks remain NOTRUN.
- **Next smallest action/dependency:** With core healthy and an authorized safe channel/video, follow preview → confirm add → API readback → sync result → transcript availability, recording the first failing boundary.
- **History:** 2026-09-23 initial entry. 2026-09-24 update: backend fixes and focused temporary-DB test results recorded; live gates remain NOTRUN.

## OF-009 — Extension Start backend control failed in two distinct ways

- **Observed facts:** `docs/LIVE-INTERACTION-CHECKS.md` records a live click at 03:48:23 UTC where Start backend returned “Specified native messaging host not found” and health remained connection-refused. After a per-user registration, a later click showed `Starting…` but timed out after 20 seconds with “The bundled launcher did not finish within 20 seconds”; health remained connection-refused. The current Codex plan treats a fixed-function Native Messaging host for the explicit Start button as an agent implementation decision, NOTRUN; the Gemini critique is feedback, not a user prohibition. The user did not order Native Messaging to be prohibited.
- **Evidence source:** `docs/LIVE-INTERACTION-CHECKS.md`, startup bridge roundtrip gate; startup registrations/recovery noted there.
- **Current best hypothesis:** The first observed failure was missing host registration; the second shows the registered host did not make the core healthy before timeout. Exact launcher failure cause is unknown. These are distinct results in one startup path, not proof of one root cause.
- **Actions tried/results:** User-approved registry registration reportedly made host discoverable; one later live click still timed out. No subsequent fix/result found.
- **Status:** OPEN; last live attempt failed.
- **Next smallest action/dependency:** If the fixed-function-host plan is pursued, verify its implementation and full Start-button roundtrip live, including host discovery, launch, `/health`, and `/v1/status`; prior live evidence still shows timeout, so do not treat the design decision as a working fix.
- **History:** 2026-09-23 initial entry. 2026-09-24 update: removed an inaccurate claim that project architecture prohibits Native Messaging; the current plan is an untested agent decision, not a user directive.

## OF-010 — Browser tooling blocked extension UI inspection (verification blocker)

- **Observed facts:** `docs/X-LIVE-FAILURE-CHECKS.md` records browser-use JSON state on Overview and `chrome://extensions` returning `Empty DOM tree (you might have to wait for the page to load)` with successful process exit; a screenshot attempt returned code `-32603`, `Internal error`, with no pixels. Later browser-use `eval` read the extension DOM and `tab new` loaded the exact `chrome-extension://...` URL. Browser-use `open` malformed the URL into `https://brave-extension//...`. Normal `state`/screenshot limitations persist, while `eval` and click coordinates are available. These are browser-tool access facts, not proof of an app defect.
- **Evidence source:** `docs/X-LIVE-FAILURE-CHECKS.md`, extension page access stop addendum; `docs/LIVE-INTERACTION-CHECKS.md` browser-use checkpoint.
- **Current best hypothesis:** The blocker applies to browser-use normal DOM state/screenshot paths for internal pages; `eval` and coordinate clicks provide available alternatives. The malformed `open` URL is a browser-tool navigation failure, not an app failure.
- **Actions tried/results:** Initial normal state calls returned empty DOM and screenshot returned `-32603`. Later browser-use `eval` successfully read extension DOM; `tab new` loaded the exact extension URL. Browser-use `open` transformed it to `https://brave-extension//...`. No app defect is inferred from the malformed URL or inaccessible screenshot.
- **Status:** PARTIALLY UNBLOCKED for inspection/action via browser-use eval and coordinates; normal state/screenshot path remains BLOCKED; app features under test remain NOTRUN.
- **Next smallest action/dependency:** Use browser-use `eval` and fresh DOM-derived click coordinates only; retain normal state/screenshot as unavailable unless they recover. Record browser navigation/tool errors separately from product behavior.
- **History:** 2026-09-23 initial entry. 2026-09-24 update: eval/tab-new can read extension DOM; normal state/screenshot gap remains; `open` malformed the extension URL.

## OF-011 — Live UI checks show stale/inconsistent Diagnostics status during degraded storage

- **Observed facts:** At 09:56:07 +05:30, clicking Diagnostics Check Status updated Core API to Connected while DuckDB Storage showed Error; stale launcher-timeout banner remained. Direct `/health` returned ready, while `/v1/status` reported `storage_state=degraded`, `db.status=error`, `core_available=true`, `pending_outbox_count=0`, `unresolved_error_count=0`. This is a confirmed mismatch between displayed stale banner and current reachability, alongside a backend storage error; the actual DB error cause was not established in this observation.
- **Evidence source:** `docs/LIVE-INTERACTION-CHECKS.md`, Diagnostics Check Status row.
- **Current best hypothesis:** UI retains a prior launcher error while refresh updates health/status fields; independently, status reported storage degraded. Need fresh evidence to distinguish stale UI state from current backend error persistence.
- **Actions tried/results:** One live status refresh and read-only health/status calls. No fix.
- **Status:** OPEN; subsequent restart evidence later showed healthy storage, so this exact state is historical and must not be asserted as current.
- **Next smallest action/dependency:** On the next naturally observed degraded state, compare banner timestamp/source with fresh diagnostics response and backend error details; do not alter status or DB to reproduce it.
- **History:** 2026-09-23 initial entry; later `docs/LIVE-CORE-RESTART-EVIDENCE.md` records a healthy foreground startup, which supersedes any claim that storage remains degraded continuously, not the historical observation.

## OF-012 — Live extension/browser checks are largely NOTRUN despite code/fixture evidence

- **Observed facts:** `docs/LIVE-INTERACTION-CHECKS.md` explicitly records many controls and flows as NOTRUN. The project AGENTS anti-pattern section records past fixture-based checks being marked passed despite live browser defects. `data/x_live_observation_evidence.json` contains aggregate passes and zero null embeddings, but the cited X failure-check document still leaves item enumeration, persistence, back recovery and terminal counts NOTRUN. This is an evidence-quality gap, not a claim that each unchecked feature currently fails.
- **Evidence sources:** `docs/LIVE-INTERACTION-CHECKS.md`; root `AGENTS.md`; `docs/X-LIVE-FAILURE-CHECKS.md`; `data/x_live_observation_evidence.json`.
- **Current best hypothesis:** Prior verification mixed route-level/fixture/aggregate observations with end-to-end product behavior. The simplest prevention is to preserve per-control and per-item live gates with evidence from the user's actual path.
- **Actions tried/results:** Existing matrix tracks controls; no new app test or code fix in this task.
- **Status:** OPEN as verification gap. Embedding null-count evidence from the aggregate artifact is not live proof of ingestion embeddings; embedding end-to-end verification remains NOTRUN.
- **Next smallest action/dependency:** Keep each live check NOTRUN until its specified UI→worker/API→persistence evidence is recorded. For embeddings, verify a newly ingested real record by supported API/search and evidence of vector coverage before marking the gate passed.
- **History:** 2026-09-23 initial entry.


### OF-004 update — 2026-09-24: alarm call path confirmed as a source class; fix proposed, event attribution still unknown
- **New user evidence:** User confirmed they did not click Run now. This rules out a user Run now click for the reported run; it does not identify the exact alarm event that created it.
- **Code evidence:** `extension/src/worker.ts` routes both `ALARM_SCHEDULE_CHECK` and `ALARM_PREFLIGHT_RETRY` through `runPreflightCheck`, then calls `defaultApiClient.startRun('x')` when allowed. `extension/src/api.ts` defaults an omitted trigger to `manual`. That alarm path does not call the X content-script collector or finish endpoint. The backend scheduled start at `backend/tweet_intelligence/core.py` uses `SchedulerManager.prepare_automatic_attempt`; existing `finish_manual_x_run` rejects a scheduled run with HTTP 409, as asserted by `tests/unit/test_api_core.py::test_manual_x_run_finish_failed_persists_error_and_rejects_unsupported_runs`.
- **Current best hypothesis:** The alarm path is a proven mechanism capable of creating a phantom `manual` X run and can block later manual Run now by leaving the row active. It remains unproven that this exact mechanism created the historical run; the exact event attribution remains unknown.
- **Proposed fix:** Keep explicit UI Run now on its existing manual branch. For alarms, use a backend-owned due/date-once guard before reserving an X run, pass an explicit scheduled trigger, dispatch the existing worker X content-script collector for that reserved run ID, and allow the finish route to persist scheduled X terminal counts/errors with the same validation and idempotency guarantees. Preserve the five-check, 15-minute preflight retry behavior. Do not create a run when schedule is not due. If local-date once/retry semantics cannot be safely preserved in this packet, leave that acceptance item OPEN.
- **Pending dependencies/results:** Implementation and focused temporary-DB/API plus extension build checks have not yet run. Live alarm behavior remains NOTRUN because browser/core operation is out of scope. No exact historical alarm event is attributed.
- **Status:** OPEN; code-proven phantom-run path has a scoped proposed correction, but runtime behavior and full schedule/retry acceptance remain NOTRUN.
- **Next smallest action:** Implement and verify the bounded backend due/claim plus worker collector/finish flow, then retain live alarm verification as NOTRUN.

### OF-004 update — 2026-09-24: narrowed implementation path and retry gate
- **Orchestrator decision:** Use the existing `POST /v1/runs` scheduled-X branch as the due-check and claim boundary: check `sched.is_source_due('x')` before `prepare_automatic_attempt`; not-due and already-consumed alarms create no row and are quiet. Reuse the existing `startRun('x', 'scheduled')` API method, share one private worker collector/finish routine between manual and scheduled X, and permit guarded finish for scheduled X while preserving manual Run now behavior. No separate due-read route/client call or new table/transport.
- **Preflight retry gate:** The current worker routes both the five-minute schedule alarm and the fifteen-minute retry alarm through the same retry counter. Therefore periodic alarms can perform preflight checks more frequently than the specified 15-minute interval; behavior after five failures until the next local date is also not established. This packet will preserve the current preflight checks and visibly leave strict 15-minute/five-check/same-attempt date semantics OPEN unless they can be fixed with existing state without broadening the design.
- **Status:** Proposed implementation scope is narrower and bounded to existing scheduler/collector/finish paths. No code edit has begun under this decision. Live behavior remains NOTRUN.

### OF-004 update — 2026-09-24: focused verification blocked before tests loaded
- **Actions tried/results:** Ran the three focused `tests.unit.test_api_core.TestApiCore` cases for scheduled lifecycle/date-once, scheduled finish, and pre-due no-row behavior. The command exited 1 before test discovery/execution while importing `backend.tweet_intelligence.core`: `TypeError: FastMCP.sse_app() got an unexpected keyword argument 'sse_path'` from `backend/tweet_intelligence/mcp_server.py:get_sse_app()` during module-level `app = create_app()`. No scheduled-X assertion ran.
- **Current hypothesis:** The installed FastMCP API may not match the argument used by the app. This is an environment/import blocker hypothesis, not a confirmed cause of the scheduled-X behavior. No retry or unrelated MCP change is authorized in this packet.
- **Status:** Scheduled-X backend tests NOTRUN due to import-time FastMCP failure. Extension build pending. The strict 15-minute/five-check/same-attempt retry contract and live alarm behavior remain OPEN/NOTRUN.
- **Next smallest action:** Run the already-scoped extension build once; report the backend import blocker without broadening this fix.

## OF-013 — Focused scheduled-X API tests blocked by FastMCP import-time TypeError
- **Observed facts:** On 2026-09-24, `python -m unittest tests.unit.test_api_core.TestApiCore.test_runs_lifecycle tests.unit.test_api_core.TestApiCore.test_manual_x_run_finish_failed_persists_error_and_scheduled_x_can_finish tests.unit.test_api_core.TestApiCore.test_scheduled_x_start_before_due_creates_no_run_or_consumed_date` exited 1 before unittest test execution. Runtime was `C:\Python314\python.exe`. Importing `backend.tweet_intelligence.core` instantiated module-level `app = create_app()`, which called `backend/tweet_intelligence/mcp_server.py:get_sse_app()` and raised `TypeError: FastMCP.sse_app() got an unexpected keyword argument 'sse_path'`.
- **Evidence source:** Exact focused unittest command and traceback returned by the shell on 2026-09-24; failure occurred during import, before the targeted tests loaded.
- **Current hypothesis:** The installed FastMCP API may not match the `sse_path` argument used in `mcp_server.py`. This is unconfirmed and may affect app startup as well as test imports; it does not establish a scheduled-X code defect.
- **Actions tried/results:** One unittest invocation; exit 1 before test discovery. No retry, dependency change, MCP change, or startup operation performed.
- **Status:** OPEN verification blocker; scheduled-X assertions remain NOTRUN.
- **Next smallest action/dependency:** In a separately scoped startup/import diagnosis, inspect the installed FastMCP version and `sse_app` signature against the repository's pinned dependency/docs, then decide whether this is environment drift or a code compatibility issue. No action in this scheduled-X packet.

### OF-004 update — 2026-09-24: backend test import and build-command location block verification
- **Actions tried/results:** The focused backend test command exited before test execution on the FastMCP `sse_path` TypeError recorded in OF-013. A single `npm run build` from `C:\Users\mohit\OneDrive\Documents\Gemini CLI` exited 1 because that directory has no `package.json`; npm could not write its diagnostic log under the user cache. No extension compilation result is established.
- **Status:** Code changes are not build-verified. Focused scheduled-X backend assertions remain NOTRUN. The strict 15-minute/five-check/same-attempt retry contract and live alarm behavior remain OPEN/NOTRUN.
- **Next smallest action:** Locate the existing repository extension build manifest/command; do not retry npm until its intended working directory is established.

## OF-014 — Extension build command invoked from a directory without package.json
- **Observed facts:** On 2026-09-24, `npm run build` from `C:\Users\mohit\OneDrive\Documents\Gemini CLI` exited 1 with `ENOENT` opening `C:\Users\mohit\OneDrive\Documents\Gemini CLI\package.json`. npm reported it could not write its log under `C:\Users\mohit\AppData\Local\npm-cache\_logs`.
- **Evidence source:** Exact shell command and npm output on 2026-09-24.
- **Current hypothesis:** The command was run from a directory without the extension build manifest. This is not evidence of a TypeScript compile failure.
- **Actions tried/results:** One npm invocation only; no retry.
- **Status:** OPEN verification blocker; no build result.
- **Next smallest action/dependency:** Locate any existing `package.json` or project build script, confirm its intended scope, then run the supported build command once if it applies to the extension files.

### OF-004 update — 2026-09-24: another manual run observed before any fix is built or loaded
- **New read-only evidence:** Orchestrator reports startup-worker readback of healthy core (`/health ready`, `/v1/status storage_state:ok`, DB connected) and active X manual run `run_20260923_190457_b00f40`, started 2026-09-24 00:34:57 +05:30. User reports they are not using the extension. This is another old-code observation; the exact event remains unknown.
- **Status:** The observed run is not attributed to this packet's changes: the extension has not been built/reloaded, and the run was already active in read-only evidence. No cancellation or live action performed.

### OF-004 update — 2026-09-24: configured extension build reached esbuild but was blocked
- **Actions tried/results:** Located `config/package.json`; its `build` script is `tsc && vite build`. Ran `npm run build` once from `config`. TypeScript completed far enough to invoke Vite, but the build exited 1 while loading `config/vite.config.ts`: esbuild `ChildProcess.spawn` raised `Error: spawn EPERM` at `node_modules/esbuild/lib/main.js:1978` in `ensureServiceIsRunning`. No compiled extension result is established.
- **Status:** Focused backend tests remain NOTRUN due to OF-013. Extension build remains BLOCKED by the esbuild spawn error. The strict 15-minute/five-check/same-attempt retry contract and live alarm behavior remain OPEN/NOTRUN.
- **Next smallest action:** In a separate authorized environment/build-diagnostics step, determine whether the sandbox permits esbuild child-process creation. No retry or build workaround in this packet.

### OF-014 update — 2026-09-24: correct manifest located; scoped build blocked by spawn EPERM
- **New evidence:** `rg --files` located `config/package.json`, whose existing build script is `tsc && vite build`. The correctly scoped `npm run build` from `config` reached Vite but exited 1 because spawning esbuild returned `EPERM` (exact trace summarized above under OF-004).
- **Status:** The initial root-directory ENOENT was a command-location error; the actual configured build is blocked at esbuild process startup. No compilation result is established.
- **Next smallest action:** Verify process-spawn policy in a separately authorized build environment; do not change dependencies or retry in this packet.

### OF-014 update — pre-retry record, 2026-09-24
- **Failure:** `npm run build` from `config` exited 1 with `Error: spawn EPERM` while Vite/esbuild started its child service.
- **Hypothesis:** Sandbox process policy denied the child-process spawn; this remains unconfirmed.
- **One fix to try:** Retry the same `npm run build` from `config` once with `require_escalated`, as directed by the orchestrator. No dependency install, cache repair, or alternate build mechanism.
- **Stop condition:** If the elevated call is rejected or the same spawn failure remains, record that result and stop build attempts.

### OF-004 update — 2026-09-24: elevated configured extension build passed
- **Actions tried/results:** After recording the initial `spawn EPERM` and retry plan, reran the same documented `npm run build` from `config` once with `require_escalated`. Exit code 0. TypeScript completed; Vite transformed 1,612 modules and emitted `dist/worker.js` (14.84 kB), `dist/content_x.js` (20.84 kB), popup/app assets, and reported `built in 16.43s`.
- **Interpretation:** Success under elevation supports, but does not prove, the hypothesis that the first esbuild child spawn was sandbox-restricted. It is build evidence only; it does not establish live alarm dispatch or database terminalization.
- **Status:** Extension build PASS. Focused backend tests remain NOTRUN due to OF-013. Strict 15-minute/five-check/same-attempt retry behavior and live alarm behavior remain OPEN/NOTRUN.

### OF-014 update — 2026-09-24: elevated build retry succeeded
- **Actions tried/results:** The one pre-recorded `require_escalated` retry of `npm run build` from `config` exited 0; TypeScript and Vite completed. No dependency installation, cache repair, or alternate build path was used.
- **Status:** Initial root-directory ENOENT and sandboxed `spawn EPERM` are resolved as verification-command/environment blockers for this packet; extension build is verified by the successful elevated build.
- **Next smallest action:** No further build attempt in this packet.

### OF-013 update — 2026-09-24: failed test used global Python, not launcher virtualenv
- **Observed facts:** The failing unittest traceback came from `C:\Python314\Lib\runpy.py`, identifying the interpreter as global `C:\Python314\python.exe`. `scripts/start.ps1` resolves its runtime from `..\.venv\Scripts\python.exe`; that file exists at `C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe`.
- **Interpretation:** The FastMCP TypeError is not evidence about the interpreter used by the actual core launcher. The focused test command likely used the wrong interpreter; venv import/startup compatibility remains unverified. No test rerun was made.
- **Next smallest action:** If authorized, invoke the focused tests with the repository `.venv` Python once and record whether the import blocker reproduces.

### OF-013 update — pre-retry record, 2026-09-24
- **Failure:** The focused unittest run under global `C:\Python314\python.exe` exited 1 during import with `FastMCP.sse_app() got an unexpected keyword argument 'sse_path'` before any test ran.
- **Hypothesis:** The command used an interpreter different from the core launcher's repository venv, which may have a compatible FastMCP installation. This is unconfirmed.
- **One fix to try:** Rerun the same focused unittest selection once with `C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe`, the exact interpreter selected by `scripts/start.ps1`; change no packages or code.
- **Stop condition:** If the venv run fails, record the exact result and stop test attempts for this packet.

### OF-004 update — 2026-09-24: repository-venv tests imported successfully but temp DB access was denied
- **Actions tried/results:** Ran the same three focused API tests once with `.venv/Scripts/python.exe`, the interpreter selected by `scripts/start.ps1`. The app imported, but all three tests errored in `setUp` before assertions: DuckDB could not open `C:\Users\mohit\AppData\Local\Temp\test_core_api_*\test.duckdb` and raised `DatabaseLockError: IO Error: Cannot open file ... Access is denied.` Exit 1; process ended.
- **Status:** The focused scheduled-X assertions remain NOTRUN. This venv run distinguishes the earlier global-interpreter FastMCP TypeError from the shipped interpreter, but the temp DB sandbox blocker prevents test execution. Extension build passed under elevation. Strict retry contract and live alarms remain OPEN/NOTRUN.
- **Next smallest action:** Make one same-command elevated test attempt to determine whether sandbox temp-file access caused the DuckDB denial; stop if it fails.

## OF-015 — Focused API tests cannot create DuckDB files in sandbox temp directory
- **Observed facts:** On 2026-09-24, the focused unittest command with repository `.venv/Scripts/python.exe` imported the app and discovered three selected tests, but every test failed in `TestApiCore.setUp` before assertions. DuckDB could not open `C:\Users\mohit\AppData\Local\Temp\test_core_api_xtypgpov\test.duckdb`, `...test_core_api_ovzdwatz...`, and `...test_core_api_jvnm7j7u...`; exact error: `DatabaseLockError: IO Error: Cannot open file "...\\test.duckdb": Access is denied.` Command exited 1 after `Ran 3 tests` / `FAILED (errors=3)`.
- **Evidence source:** Focused command `.venv/Scripts/python.exe -m unittest tests.unit.test_api_core.TestApiCore.test_runs_lifecycle tests.unit.test_api_core.TestApiCore.test_manual_x_run_finish_failed_persists_error_and_scheduled_x_can_finish tests.unit.test_api_core.TestApiCore.test_scheduled_x_start_before_due_creates_no_run_or_consumed_date`; shell traceback on 2026-09-24.
- **Current hypothesis:** Sandbox write policy may deny DuckDB's temp-file creation under the Windows Temp directory. This is unconfirmed; DuckDB-specific access/locking behavior is also possible.
- **Actions tried/results:** One normal sandbox invocation. No production database was touched.
- **Status:** OPEN verification blocker; no test assertion ran.
- **Next smallest action:** Run this exact focused command once with `require_escalated`; if denied or still failing, stop and retain NOTRUN.

### OF-015 update — pre-retry record, 2026-09-24
- **Failure:** Three test setups failed to open temporary DuckDB files under `C:\Users\mohit\AppData\Local\Temp` with `Access is denied`.
- **Hypothesis:** Sandbox temp-file restriction; unconfirmed.
- **One fix to try:** Retry the same focused test selection once with `require_escalated`, changing no code or database path.
- **Stop condition:** If elevated access is denied or the same failure occurs, record the exact output and stop.

### OF-004 update — 2026-09-24: focused scheduled-X API checks passed in launcher venv
- **Actions tried/results:** After recording the temp-DB sandbox failure, ran the same focused selection once with `C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe` under `require_escalated`. Exit 0; `Ran 3 tests in 1.606s` / `OK`. Covered scheduled due/no-row/date-once, scheduled X completion/failure and scheduled YouTube rejection, plus existing manual X coalescing/lifecycle behavior.
- **Interpretation:** The earlier FastMCP import error was from global Python, not the interpreter used by `scripts/start.ps1`; the focused venv run imported the app and passed. Elevated access resolved the temp DuckDB access denial. These are unit/API checks, not live browser evidence.
- **Status:** Focused backend tests PASS; configured extension build PASS under elevation. The strict 15-minute/five-check/same-attempt retry contract remains OPEN; live alarm/content-script/core behavior remains NOTRUN.
- **Next smallest action:** Commit only the scoped code and test changes, one file per commit, and leave live/retry gates open.

### OF-015 update — 2026-09-24: elevated focused run passed
- **Actions tried/results:** The one pre-recorded elevated retry ran all three selected tests successfully (`Ran 3 tests in 1.606s`, `OK`) using the repository venv Python. Temporary DuckDB files opened successfully under elevation.
- **Status:** Initial sandbox temp-file access blocker resolved for this focused verification. No production database was accessed.
- **Next smallest action:** No further test attempt in this packet.

### OF-004 update — 2026-09-24: scheduled X defers while another X run is active
- **New hypothesis from independent review:** A scheduled X request could pass the due check while a manual X run is active, then create a second run and dispatch a second collector before the manual run finished.
- **Action:** In the existing scheduled-X route, after the due check and before `prepare_automatic_attempt`, check `repository.get_active_run(db, "x")`. If one exists, return `SCHEDULED_X_ACTIVE_RUN` without creating a row or recording the automatic date. The alarm worker treats only this explicit code as a quiet defer and does not call the collector.
- **Verification result:** Focused repository-venv tests passed under the previously authorized elevated temp-DB environment: the existing pre-due/no-row/date-once test and the new active-manual-run test (`Ran 2 tests in 0.720s`, `OK`). The new test confirms no row/date consumption while manual X is active, successfully finishes the manual run, then confirms the still-due scheduled request creates a scheduled run and records the local date.
- **Remaining status:** Live concurrent alarm/browser behavior remains NOTRUN. The strict 15-minute/five-check/same-attempt retry contract remains OPEN. Extension build is pending because worker alarm error handling changed.

### OF-004 update — 2026-09-24: ledger write permission failure and recovery
- **Failure:** Initial `Add-Content -LiteralPath "ObservedFailures.md"` was denied with `Access to the path 'C:\Users\mohit\OneDrive\Documents\Gemini CLI\ObservedFailures.md' is denied.`
- **Hypothesis:** The current turn did not have write permission to the OneDrive repository; this is a sandbox access issue, not a file-content issue.
- **Action/result:** Requested scoped write access to the repository and `.git` metadata, then successfully appended this entry. No file rewrite was used.

### OF-004 update — 2026-09-24: active-run guard focused checks and worker build passed
- **Actions tried/results:** The focused venv API selection passed two tests (`test_scheduled_x_start_before_due_creates_no_run_or_consumed_date` and `test_scheduled_x_waits_for_active_manual_run_without_consuming_date`; `Ran 2 tests in 0.720s`, `OK`). The configured extension build from `config` exited 0 under the previously established elevated build environment; TypeScript completed, Vite transformed 1,612 modules, emitted `dist/worker.js` at 14.91 kB and `dist/content_x.js` at 20.84 kB, and reported `built in 3.38s`.
- **Status:** Active-run deferral, no date consumption while manual is active, post-finish schedule eligibility, and worker compilation are verified by focused tests/build. Live manual/scheduled race behavior remains NOTRUN. Strict 15-minute/five-check/same-attempt retry behavior remains OPEN.

### OF-003 update — 2026-09-24 01:24 +05:30: overview counter does not match active run; no safe cancel control observed
- **Observed facts:** On installed Brave extension tab 7 at `chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/overview`, browser-use eval showed X `RUNNING`, Overview text `Items captured: 56`, `Coverage: Never`, and `Last complete: Never`. The same DOM exposed top-level buttons `Pause` and `View progress`, with no explicit Stop/Cancel control. Read-only GET `/v1/runs/run_20260923_190457_b00f40` first at 2026-09-24T01:23:43 +05:30 and again at 2026-09-24T01:24:10 +05:30 returned the same run ID, `source=x`, `trigger=manual`, `status=running`, `started_at=2026-09-24T00:34:57.670569+05:30`, `counts={}`, `coverage={}`, `errors=[]`, and `stop_reason=null`. Treat the Overview's 56 as stale/unattributed UI data; it is not evidence that this run saved 56 items. A single browser-use read-only eval on the existing X Home tab at 01:24 +05:30 observed `https://x.com/home`, `scrollY=0`, five `article` elements, and zero dialogs; that single snapshot does not prove whether the collector progressed elsewhere or between snapshots.
- **UI action boundary:** The existing `View progress` button was clicked once with browser-use eval to inspect its route, but no post-click route/content readback was captured; its effect remains NOTRUN. `Pause` was not clicked because its effect on this run is undocumented and it is not an explicit cancellation control. No API mutation, Stop/Cancel click, Run now click, extension reload, X feed action, or database access occurred. The exact event that created this user-uninitiated manual run remains unproven.
- **Current best conclusion:** Run-monitor UI and exact run record disagree about item count; exact run record contains no counters and remains nonterminal. This is current evidence of a progress-display/data inconsistency, not proof that 56 items were saved or that the content script is currently running.
- **Status:** OPEN. Run remains active; no safe, explicit UI Stop/Cancel control was observed, so this packet stopped without mutating it. UI progress behavior, safe cancellation path, and run origin remain unverified.
- **Next smallest action/dependency:** Implement or identify an explicit run-specific safe Stop/Cancel control in the extension, then use browser-use on a separately authorized run and verify both the UI terminal state and exact-run API readback. Do not treat Pause as cancellation without a documented contract.

### OF-004 update — 2026-09-24 01:24 +05:30: latest user-uninitiated manual run and counter mismatch
- **New evidence:** User confirmed they did not click Run now. The installed extension Overview showed an X `RUNNING` card and `Items captured: 56`; exact-run API reads at 01:23:43 and 01:24:10 +05:30 for `run_20260923_190457_b00f40` both showed `trigger=manual`, `status=running`, empty counts/coverage/errors, and null stop reason. The browser-use X Home snapshot at 01:24 showed five articles at scrollY 0, but does not identify which event created the run. No event-level provenance was captured.
- **Actions/results:** No Run now or Pause click, API mutation, reload, or collector interaction. `View progress` was clicked once to inspect the route, but its post-click result was not read back and remains NOTRUN. No explicit Stop/Cancel control was visible on Overview; run was left active because Pause semantics were unknown.
- **Status:** OPEN; cause and exact originating event remain unproven. The Overview count is not attributable to this run and conflicts with its empty run counters.
- **Next smallest action:** Continue source/event provenance work under OF-004, and verify a documented run-specific cancellation UI before attempting to clear this or another run. Keep the manual/scheduled overlap source fix separate from this run's unknown origin.


### OF-003/OF-004 source clarification — 2026-09-24 01:25 +05:30
- **Pause semantics from source:** ``OverviewTab.tsx`` binds Pause to ``handlePauseRun``; ``app.tsx`` supplies ``status.active_run.run_id``; ``api.ts`` POSTs ``/v1/runs/{run_id}/pause``; ``core.py`` delegates to ``scheduler.pause_run``; ``scheduler.py:431-440`` changes the run status to ``paused`` and attempts a database checkpoint. This is suspension, not cancellation: it does not terminalize the run as ``interrupted`` or set ``user_cancelled``. It remains nonterminal/active by schema and diagnostics.
- **Correction to prior wording:** The previous OF-003 update said Pause semantics were undocumented. Source review now establishes the status transition above; no live Pause click was made, so runtime behavior remains untested. The conclusion is unchanged: Pause is not the safe cancellation control required to clear this run.
- **Status/next step:** Run ``run_20260923_190457_b00f40`` remains active. No UI Stop/Cancel control was found in Overview. Leave cleanup for a separately authorized operation; this packet made no API mutation.



### OF-003/OF-004 follow-up — 2026-09-24 01:27 +05:30: View progress route confirmed
- **New live evidence:** The single browser-use click on Overview's `View progress` button navigated to `chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/diagnostics`. Diagnostics showed Core API Connected, DuckDB Storage Connected, `0 batches` / `All batches committed to core`, and `Recent Error Logs: No recent errors logged in runs.errors.` Its visible buttons were Overview, Channels, Library, Settings, Diagnostics, Check Status, and Export diagnostics; there was no active run ID, run counter, run-specific Stop/Cancel button, or displayed run error. A post-route exact-run GET again returned `run_20260923_190457_b00f40`, `status=running`, empty counts/coverage/errors, and null stop_reason.
- **Interpretation:** This live route reproduces OF-003: View progress opens general Diagnostics and does not expose the active run or safe cancel. Diagnostics' `0 batches`/no-recent-errors summaries do not override the run-specific active status or establish saved content.
- **Actions/results:** One View progress click only; no Stop/Cancel found. No Pause click or API mutation. Run remains active for separate cleanup authorization.
- **Status/next action:** OF-003 confirmed for this observation; OF-004 origin remains unproven. Stop this packet; do not clear the row through API.


### OF-004 update — 2026-09-24 01:27 +05:30: exact phantom run safely terminalized through core endpoint
- **Precondition evidence:** Immediately before mutation, GET for run_20260923_190457_b00f40 returned status=running, trigger=manual, empty counts/coverage/errors, and null stop reason. GET /v1/status at 2026-09-24T01:27:03.063931+05:30 showed this exact row was the sole active_runs entry; active_run.items_total/items_saved/items_updated/items_failed were all 0; x_state=running, youtube_state=idle, storage_state=ok, DB connected. User had explicitly confirmed they did not click Run now. The X tab snapshot earlier showed five articles at scrollY 0; this was not proof of collector activity, but no progress evidence appeared in any run readback.
- **Action authorized by orchestrator:** A single POST to the documented exact-run endpoint /v1/runs/run_20260923_190457_b00f40/cancel; no other run was targeted.
- **Exact result:** API returned status=interrupted, stop_reason=user_cancelled, finished_at=2026-09-24T01:27:07.711916+05:30, empty counts/coverage/errors. Post-cancel GET returned the same terminal status and reason. Post-cancel GET /v1/status returned active_runs=[], x_state=idle, youtube_state=idle, storage_state=ok.
- **Causal limits:** This confirms the exact database run row was terminalized and no replacement run appeared in immediate status. It does not establish why the manual row was created, prove the content script process stopped, or verify subsequent Run now behavior.
- **Status/next dependency:** Phantom row cleared for the planned live test; unexpected-run provenance remains OPEN. Do not repeat this cleanup against any other run without its own exact precheck and authorization.

### OF-004 latest recurrence — 2026-09-24 01:31 +05:30: another manual X run appeared after exact prior-row cancellation
- **Observed facts:** Final read-only GET /v1/status at 2026-09-24T01:31:52.659185+05:30 showed a new sole active row, run_20260923_195943_5ff3d3, source=x, trigger=manual, status=running, started_at=2026-09-24T01:29:43.952223+05:30, with empty counts/coverage/errors and null stop_reason. X state was running, YouTube idle, storage ok. In the same readback, the specifically canceled run_20260923_190457_b00f40 remained interrupted with stop_reason=user_cancelled. This new row appeared after the previous exact-row cancellation and without this browser worker starting or reloading the extension; the originating event is not known.
- **Actions/results:** Read-only exact-run/status readback only. The new run was not clicked, canceled, reloaded, or otherwise mutated. No browser action or server operation caused by this worker between the earlier cleanup and this readback except documentation and Git commits.
- **Current best conclusion:** The manual-X-run recurrence is not explained by the canceled row remaining active. A distinct manual run was created after the earlier row terminalized, so the unknown-origin investigation remains active. Empty counts do not establish collector progress or lack of progress beyond the snapshot.
- **Status:** OPEN, higher priority. Do not start another run or clear this new row in this packet; orchestrator has been notified for a separately scoped decision. Do not infer user, agent, alarm, or extension event as the cause without provenance.
- **Next smallest action:** Correlate the new run's exact start time with available worker/alarm/browser dispatch evidence, first read-only. Preserve its ID and current state for orchestrator review.

### OF-001 update — 2026-09-24 01:39:16 +05:30: controlled reload plan and stop-script scope hazard
- **Observed facts:** The current port-3010 listener is PID 14332, command line `"C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe" -m tweet_intelligence run-server --port 3010`; parent PID 3116 has the same core command and both processes were created at 2026-09-23 23:54:08. `/health` returned ready; `/v1/status` returned `storage_state=ok`, DB connected. Task `\Tweet Intelligence Core` is Ready, LastRunTime 2026-09-23 23:54:05, LastTaskResult 2147943467 (1067), with foreground action `scripts/start.ps1 -Port 3010`. Its current healthy descendants' creation times align with the task run, but Task Scheduler Operational logging is disabled and the next parent PID 19276 is absent, so ownership remains unproven. The active core is needed to load backend commits `0ac80e4` and `15ccbb7` before live acceptance.
- **Current best hypothesis:** The core process tree started near the task invocation and outlived its tracked task process; the 1067 result may describe that process lifecycle, but no event record or complete ancestry proves the relation. This is not a confirmed cause.
- **Installer/task durability issue:** `scripts/install-startup.ps1` still registers `start.ps1 -Background -Port 3010`, whereas the current task action is foreground `start.ps1 -Port 3010`. A future installer run would not preserve this tested action. Leave the installer unchanged in this packet; reconcile only in a separately scoped, evidence-supported change.
- **Stop-script hazard:** `scripts/stop.ps1` reads `Get-NetTCPConnection -LocalPort $Port` without restricting to `State=Listen`, then force-stops each distinct owning PID. It can therefore target unrelated local client processes connected to port 3010, and a single owner list may omit a related process that does not own a socket. Do not use it for this controlled stop. A future stop must revalidate and target the exact verified core PIDs only.
- **Planned action / dependency:** Before stopping, revalidate that PID 14332 still has the exact repo core command and is the sole listener. Stop that PID once; then inspect port 3010 and parent PID 3116. Stop PID 3116 only if it remains with the exact same repo core command and its presence prevents safe restart. If identity differs, stop without mutation. Then request the existing scheduled task once; no alternate launch mode or retry. Any queued task/no listener/start failure ends this packet.
- **Status:** OPEN; healthy core currently available, but it is older than the backend commits. One controlled reload remains pending.

### OF-004 update — 2026-09-24 01:39:16 +05:30: pre-restart active-run recovery checkpoint
- **Observed facts:** The sole current active run is `run_20260923_195943_5ff3d3`, source X, trigger `manual`, status `running`, started 2026-09-24T01:29:43.952223+05:30, with empty counts/coverage/errors and null stop reason. User reported not clicking Run now; this run remains unclicked by this worker. Current status has `x_state=running`, `youtube_state=idle`, `storage_state=ok`, and DB connected.
- **Hypothesis / expected result:** If the existing startup recovery owns the database correctly, the one planned core restart should terminalize this exact active run as `interrupted` with `stop_reason=system_restart`, then return `active_runs=[]` while preserving `storage_state=ok`. This prediction is falsifiable by a read-only exact-run and status check after the task start.
- **Planned action / stop condition:** Preserve this run ID for recovery verification; do not cancel it or start another run. If a recheck finds a different run ID or more than one active run before stop, do not restart and notify the orchestrator. After the one task start, queued/no listener or any unhealthy storage result ends the packet with no retry.
- **Status:** OPEN; recovery result pending.

### OF-001 update — 2026-09-24 01:44:05 +05:30: one controlled foreground-task restart did not serve
- **Precondition:** Before stopping, read-only status showed the sole listener PID 14332 running the repo `.venv` core command; `/health` ready; `/v1/status` `storage_state=ok`, DB connected, and only active run `run_20260923_195943_5ff3d3`. The pre-restart ledger update was committed as `e004827`.
- **Action/result:** Stopped only verified listener PID 14332. Follow-up showed port 3010 free and parent PID 3116 absent. Requested the existing foreground `\Tweet Intelligence Core` task exactly once. Its 60-second readiness poll ended at 2026-09-24 01:44:05 +05:30 with `TaskState=2` (numeric value as returned), `LastRunTime=2026-09-24T01:42:27+05:30`, `LastTaskResult=0`, zero listener rows, and `NO_READY_HEALTH_WITHIN_60_SECONDS`. No `/v1/status` became available after this attempt. No retry or alternate launch was performed.
- **Current best hypothesis:** The one task start did not yield a serving listener during the bounded window. With Task Scheduler Operational logging disabled and no ready endpoint, this does not distinguish a queued/unstarted action from an action that exited without exposing startup output. Root cause remains unconfirmed.
- **Status:** OPEN; core is not evidenced serving after the single restart, and backend commits `0ac80e4` / `15ccbb7` were not verified loaded.
- **Next smallest action/dependency:** Obtain an approved way to capture the exact existing task action's startup output/exit before any new run; no further task start or backend launch in this packet.

### OF-004 update — 2026-09-24 01:44:05 +05:30: restart recovery remains unverified
- **Observed facts:** Before the controlled stop, the sole active X row was `run_20260923_195943_5ff3d3`, status `running`, with empty counts/coverage/errors and null stop reason. The one scheduled-task start did not produce a ready endpoint within 60 seconds, so no post-start exact-run or status read was possible.
- **Status:** OPEN; do not infer whether startup recovery changed this row or whether the row remains active. No direct database access or second startup was performed.
- **Next smallest action:** After core availability is restored under a separately authorized attempt, read this exact run ID and `/v1/status` over HTTP to verify terminal recovery before any new run.

### OF-001 latest update — 2026-09-24 08:16 +05:30: AC session is healthy while task reports 267009
- **Observed facts:** On AC power (`ACLineStatus=1`), `\Tweet Intelligence Core` was `Running`; last run was `2026-09-24 08:04:49`, result `267009`, configured foreground action, and both battery flags were `True`. One listener, PID 15244, was running the repository `.venv` core command. `/health` returned ready. The first status request timed out at 5 seconds; the second read at 08:16:08 reported `storage_state=ok`, DB connected, pending outbox 0, and 14 unresolved errors.
- **Current best hypothesis:** The core was serving on AC at the successful readback, but the result code and absence of process ancestry evidence do not establish that the scheduled task owns or durably maintains PID 15244. On-battery startup remains unverified; no cause is assigned to result `267009`.
- **Actions tried/results:** Read-only task, power-state, listener, health, and status observations. One 5-second status timeout was followed by a successful read; this is recorded as transient evidence, not a separate failure entry. No task settings changed.
- **Status:** OPEN; core health is confirmed for the AC readback only. Task ownership, result `267009`, on-battery behavior, and durability remain unresolved.
- **Next smallest action/dependency:** Preserve the healthy AC observation and, in a separately authorized read-only check, compare task/process ancestry. On-battery startup still requires evidence from an on-battery observation; do not change task settings based on this AC result.

### OF-004 latest update — 2026-09-24 08:16 +05:30: another unclicked manual X row is active
- **Observed facts:** The prior manual run `run_20260923_195943_5ff3d3` now reads `interrupted`, `stop_reason=system_restart`, finished at 08:06:11 +05:30, with empty counts/coverage/errors. A new active manual X run, `run_20260924_024444_cb63e9`, started at 08:14:44 +05:30. The user has not clicked Run now. The updated alarm build had not yet been reloaded, so the old extension build was still active; the specific event that created this row remains unproven.
- **Current best hypothesis:** The unreloaded old extension build leaves the prior alarm path available, but timing alone does not prove it created this run. The source alarm fixes (`0ac80e4`, `712818c`, `751a384`, `f3588cb`) are built/tested, but live behavior remains NOTRUN until the updated build is loaded and observed.
- **Actions tried/results:** Read-only exact-run recovery and active-run observations. No Run now click, extension reload, or run mutation was performed in this observation.
- **Status:** OPEN; prior run recovery is verified, a new unclicked manual run is active, and its origin is unresolved.
- **Next smallest action/dependency:** Reload the updated extension build in a separately authorized browser step, then verify schedule-trigger behavior and run provenance. Until then, do not attribute this run to the user or a specific alarm event and do not treat the source fix as live-verified.

### OF-011 update — 2026-09-24 08:26 +05:30: Diagnostics reports Offline while core API is healthy
- **Observed facts:** On extension tab 22 at chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/diagnostics, browser-use eval showed Core API (127.0.0.1:3010) Offline, DuckDB Storage Unknown, and Start backend visible. A direct read-only GET /v1/status at 2026-09-24T08:24:16.612306+05:30 returned core_available=true, storage_state=ok, DB status=connected. It listed exactly one active X manual run, run_20260924_024444_cb63e9, started 08:14:44.208956+05:30, status=running, all four counts 0. Extension/runtime ID in the page URL matched the installed ID.
- **Current hypothesis:** The diagnostics view has stale connection/storage state or its health probe failed while the core API remains reachable. Cause is unlocalized. Do not press Start backend or treat the UI badge as current backend state.
- **Actions/results:** One browser-use read-only DOM read and one direct API status read. No button click, backend operation, extension reload, or run mutation yet.
- **Status:** OPEN; one controlled extension reload is authorized to check whether the new worker/UI refreshes this mismatch. If the badge remains Offline while direct API remains healthy, report and stop before any server action.


### OF-010 update — 2026-09-24 08:26 +05:30: existing X tab eval returned no result
- **Observed facts:** Browser-use default session PID 10020 remained phase=running. On X tab 13 at https://x.com/home, two browser-use eval calls requesting URL/scroll/article/dialog counts returned no stdout after approximately 10 seconds each. No structured browser-use error was captured because the shell call returned without printed output/session metadata. Session listing still showed the browser-use daemon running.
- **Current hypothesis:** The X tab may be unresponsive or the eval exceeded the command wait boundary; process-level session health does not establish page responsiveness. Do not infer collector activity or no activity from the absent result.
- **Actions/results:** Two read-only observations only; no X interaction. Parent authorized one extension reload and one subsequent X state/eval check; if still no result, stop.
- **Status:** OPEN verification blocker, not yet a proven X product failure.

### OF-011 follow-up — 2026-09-24 08:30 +05:30: extension reload cleared Offline badge, but counters still conflict
- **Observed facts:** One browser-use eval on the known extension-origin diagnostics tab called chrome.runtime.reload() and returned success=true/result null. A fresh browser-use tab new opened chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/overview; readback verified exact extensionId jfifbdkieikenoclifikagoibdekehpf, readyState complete, and body text Core Connected. Overview displayed X RUNNING, Items captured: 56, Coverage: Never; YouTube Channels READY, Items captured: 25. Exact-run GET after reload for run_20260924_024444_cb63e9 still returned running, trigger=manual, empty counts/coverage/errors, null stop_reason.
- **Interpretation:** The prior Diagnostics Offline / Storage Unknown display was refreshed to Core Connected after reload. This supports stale UI state for that badge but does not establish the exact cause. The Overview's X 56 counter remains uncorroborated by the exact run record.
- **Actions/results:** One authorized extension runtime reload and one new exact URL tab; no Start backend, run mutation, X interaction, cancellation, or Run now click. Exact pre-existing row remained unchanged.
- **Status/next smallest action:** Offline badge mismatch resolved in the reloaded UI snapshot; X counter/run-record discrepancy remains OPEN. Do not infer successful collection from 56. X page remains unobservable as separately recorded under OF-010, so collection testing stops here.


### OF-010 update — 2026-09-24 08:30 +05:30: post-reload X state call timed out
- **Observed facts:** After the single authorized extension runtime reload, browser-use --json state was run once with browser-use tab 13 (https://x.com/home) selected. It produced no output after 30 seconds. The parent-authorized termination targeted only the waiting shell/CLI session 17877; browser-use returned exit code 1 with Python traceback ending TimeoutError: timed out in browser_use.skill_cli.main.py:590 at sock.recv(4096). Browser-use sessions had previously shown the default session running; no later browser command was issued.
- **Hypothesis:** Browser-use's CLI socket request for X tab state timed out; this is a tool/page-observation blocker. It does not prove X itself or the content script is hung.
- **Actions/results:** One X state call only; canceled only that CLI command with Ctrl+C, leaving Brave open. Exact-run GET afterward still showed run_20260924_024444_cb63e9 running with empty counts/coverage/errors and null stop reason. No cancel or Run now click.
- **Status:** BLOCKED for live collection verification in this packet. Stop; do not start a run or cancel the old row until X can be observed safely.

### OF-010 differential follow-up — 2026-09-24 08:32 +05:30: fresh X tab answers browser-use eval but has no article DOM yet
- **Observed facts:** In the same Brave/browser-use default session, one documented browser-use tab new https://x.com/home succeeded and created tab ID 04D90A7B. One minimal browser-use eval returned url=https://x.com/home, readyState=complete, articles=0 in 1.80 seconds. Previously existing X tab 13's browser-use state timed out after 30 seconds with TimeoutError at sock.recv(4096). The old tab was left open.
- **Updated hypothesis:** The failure is not session-wide for a minimal X-domain eval; it may be specific to the existing tab, the requested state extraction, or page-specific load/DOM conditions. The fresh tab's complete document with zero article elements does not prove the timeline/feed has loaded or that collection would be observable.
- **Actions/results:** Exactly one fresh X tab and one read-only eval; no retries, clicks, scroll, API call, or interaction with the active run.
- **Status:** Browser-use eval connectivity is partially restored on a new X tab; live content-script observation remains BLOCKED/NOTRUN because zero articles were present and no further browser interaction was in scope.
- **Next smallest action:** In a separately scoped packet, inspect only whether this fresh tab reaches the expected logged-in timeline/feed, using one bounded read-only browser-use observation. Do not close old tab or start/cancel a run until the timeline is observable.

### OF-002 update — 2026-09-24 08:36 +05:30: exact old-code zero-progress run canceled after fresh X feed became observable
- **Precondition:** Fresh tab 04D90A7B had returned an authenticated X Home feed (readyState complete, 5 articles, @OverTimeBharat, login=false). The previously frozen X tab 13 had a browser-use state timeout at 30 seconds in the preceding packet and was still left open. Read-only /v1/status at 2026-09-24T08:35:51.499666+05:30 showed the sole active row was exactly run_20260924_024444_cb63e9, manual X, started 08:14:44.208956+05:30, empty counts/coverage/errors, null stop_reason; storage ok and DB connected.
- **Action/result:** One POST to /v1/runs/run_20260924_024444_cb63e9/cancel returned status=interrupted, stop_reason=user_cancelled, finished_at=2026-09-24T08:36:03.982109+05:30, empty counts/coverage/errors. Post-cancel GET confirmed the same terminal row; /v1/status at 08:36:12.573736+05:30 showed active_runs=[], x_state=idle, youtube_state=idle, storage_state=ok.
- **Causal limits:** This proves the exact run row was terminalized and no replacement row existed at the postcheck. It does not prove the old content script was no longer executing. No Run now or feed interaction occurred. The old tab remains open pending the authorized tab replacement step.
- **Status/next step:** Stale row cleared. The new tab is a candidate observation tab; proceed to close only tab 13 and reverify its five-article feed before any Run now click.
