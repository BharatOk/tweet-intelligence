# Observed Failures

Living, evidence-linked ledger for Tweet Intelligence app failures and verification blockers. Entries distinguish observed product behavior, user-reported behavior, hypotheses, and tool/sandbox blockers. A passing code or fixture test does not establish live behavior.

## Mandatory update protocol

- Every worker who observes any app-related failure must update this file immediately, before moving to another task. Record concrete facts, timestamp or sequence, exact evidence source, affected layer, and whether the observation is a product failure, user report, or a tool/sandbox-only verification blocker.
- Immediately after proposing or trying a fix, or instructing another worker to try one, update the same numbered entry with the current best hypothesis, what was proposed/done, exact result if available, status, remaining dependency, and smallest next action. Do not wait for the fix to succeed before recording it.
- Challenge and revise hypotheses and plans whenever new evidence arrives. Keep prior hypotheses/results in the entry history with dates; mark superseded conclusions instead of erasing them. Never promote a hypothesis to confirmed cause without evidence.
- Use stable sequential IDs (`OF-001`, `OF-002`, ...). Link related observations rather than multiplying root causes. Preserve NOTRUN and BLOCKED where live evidence is absent. Include enough source paths/identifiers for another worker to resume without reconstructing prior diagnosis.
- Commit each change to this file. Project-level `AGENTS.md` requires workers to update and commit the relevant entry before moving on; stage only the intended file/hunk and never include unrelated dirty files.

## OF-001 — Core backend goes offline or fails to stay available after startup

- **Observed facts:** During this session the core was offline on multiple occasions (user reports two or three recurrences). `docs/LIVE-CORE-RESTART-EVIDENCE.md` records a sandboxed foreground start where DuckDB emitted `Access is denied` wrapped as `DatabaseLockError`, while the process still exposed health/status and run creation returned HTTP 503; an elevated background start reported a PID but did not become healthy within 60 seconds. A later elevated foreground run opened DuckDB and reported `/health ready:true`, `/v1/status storage_state=ok`, DB connected, and no active runs. That process later disappeared after its unified exec session became unavailable. The cause of the intermittent/background failure is not established. `subagent-core-live-restart.md` records the installed `\Tweet Intelligence Core` task (Bharat / Interactive / Limited, action uses `scripts/start.ps1 -Background -Port 3010`) and a single-variable diagnostic plan to remove `-Background` for one scheduled-task run.
- **Evidence sources:** `docs/LIVE-CORE-RESTART-EVIDENCE.md`; `subagent-core-live-restart.md`; user report in current task context. Last documented concrete backend observations are dated 2026-09-23.
- **Current best hypothesis:** The background launcher/task lifecycle may fail to retain a healthy core child; this remains unconfirmed. The one scheduled-task foreground test did not produce a listener, but Task Scheduler reported `Queued` and `LastTaskResult=0`, so it did not establish that the foreground process actually ran. The earlier elevated foreground success disproved the narrower hypothesis that elevated foreground startup necessarily reproduces the access-denied failure. A limited-principal access issue remains unconfirmed.
- **Actions tried/results:** Elevated foreground startup succeeded once; elevated background startup failed readiness within 60 seconds; prior sandboxed foreground start showed degraded DuckDB/run-create behavior. One scheduled-task test changed only the action from `start.ps1 -Background -Port 3010` to foreground `start.ps1 -Port 3010`, retained Bharat / Interactive / Limited, and requested `Start-ScheduledTask` once. Readback: State `Queued`, LastRunTime `2026-09-23 23:41:25`, LastTaskResult `0`; no listener on port 3010; `/health` and `/v1/status` both connection-refused. No retry or further changes. This is not a successful startup and does not prove the task action ran.
- **Status:** OPEN; the single scheduled-task test did not establish startup or persistence because the task remained `Queued` and there was no listener. Result `0` is recorded as observed, not interpreted as proof of success.
- **Next smallest action/dependency:** Determine why the one requested task start stayed `Queued` despite LastTaskResult `0`, using read-only Task Scheduler operational evidence and current task metadata. Since the persistence test did not start a listener, do not claim persistence or repeat/change the task action until the queued state is explained and the parent authorizes the next step.
- **History:** 2026-09-23 initial ledger entry. Earlier observations include distinct launch modes and contexts; none alone establishes root cause.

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
- **Next smallest action/dependency:** Read-only inspect the run-creation paths and correlate existing service-worker alarm/debug logs for the run start timestamp. If no durable log exists, add a bounded provenance trace in a separately authorized code task before another live trigger test.
- **History:** 2026-09-23 initial entry; user confirmation incorporated and narrows the cause set, not the exact cause.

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
- **Current best hypothesis:** A success state may be emitted before durable core persistence is confirmed, but this is only a possible failure shape and not a confirmed cause.
- **Actions tried/results:** No new test or fix. Existing X checks explicitly state that zero pending outbox alone is insufficient; matching submitted batch and committed result are required.
- **Status:** OPEN, unverified incident details.
- **Next smallest action/dependency:** Recover the original exact batch/run evidence from the earlier session/worker artifact. For any future run, compare batch ID and submitted item IDs with core commit/readback before declaring success.
- **History:** 2026-09-23 initial entry, sourced to orchestrator report; no invented payload/result.

## OF-007 — Run now behavior has been described as inert; current app click remains NOTRUN

- **Observed facts:** Orchestrator reports “all-source Run now originally inert.” The files inspected document popup/app Run now as NOTRUN in the relevant packets; app Overview exposed the button after stale-run clearance, but no click occurred. Thus the earlier inert behavior is a reported incident, while current live behavior is unverified.
- **Evidence sources:** Parent task brief; `docs/LIVE-INTERACTION-CHECKS.md`; `docs/X-LIVE-FAILURE-CHECKS.md`.
- **Current best hypothesis:** Possible UI-to-worker/API dispatch or status-refresh gap. The evidence does not localize it, and the existence of the unexpected manual run does not establish that Run now dispatched it.
- **Actions tried/results:** No Run now click after stale-run clearance; no fix recorded.
- **Status:** OPEN; prior incident is user/orchestrator-reported and exact evidence not found in inspected docs; current gate NOTRUN.
- **Next smallest action/dependency:** Obtain original incident artifact/run IDs if possible, then one explicitly authorized UI click with a unique run ID, worker dispatch evidence, core readback and visible terminal result.
- **History:** 2026-09-23 initial entry.

## OF-008 — YouTube channel add, persistence, and transcript pipeline remain unresolved / unverified

- **Observed facts:** Orchestrator identified prior issues involving YouTube add/persistence/transcripts. The inspected live interaction matrix lists preview/add, persisted channel row, sync/ingestion, transcript and saved data gates as NOTRUN. One earlier Channels route-only observation showed `TRACKED CHANNELS (0)` while core was offline; it proves the route rendered, not an add or persistence failure. Existing evidence reports three channels and 25 transcripts in an aggregate artifact, but no item-specific add→database/API readback or transcript completion for the reported failure is established here.
- **Evidence sources:** Parent task brief; `docs/LIVE-INTERACTION-CHECKS.md`; `data/x_live_observation_evidence.json`.
- **Current best hypothesis:** The add-to-persistence and background sync/transcript chain has not been demonstrated end-to-end; do not infer root cause from the empty offline list or aggregate counts.
- **Actions tried/results:** Route render observed offline; no add confirmation or transcript failure reproduction in cited matrix. No fix tried.
- **Status:** OPEN as an evidence gap; specific prior failure report not independently verified.
- **Next smallest action/dependency:** With core healthy and a safe known channel/video, follow preview → confirm add → API readback → sync result → transcript availability, recording the exact first failing boundary. Respect any existing authorization for live mutations.
- **History:** 2026-09-23 initial entry.

## OF-009 — Extension Start backend control failed in two distinct ways

- **Observed facts:** `docs/LIVE-INTERACTION-CHECKS.md` records a live click at 03:48:23 UTC where Start backend returned “Specified native messaging host not found” and health remained connection-refused. After a per-user registration, a later click showed `Starting…` but timed out after 20 seconds with “The bundled launcher did not finish within 20 seconds”; health remained connection-refused. Separately, the later project architecture prohibits Native Messaging as backend startup mechanism; this control behavior and architecture need reconciliation, not an assumption that its registration fixes startup.
- **Evidence source:** `docs/LIVE-INTERACTION-CHECKS.md`, startup bridge roundtrip gate; startup registrations/recovery noted there.
- **Current best hypothesis:** The first observed failure was missing host registration; the second shows the registered host did not make the core healthy before timeout. Exact launcher failure cause is unknown. These are distinct results in one startup path, not proof of one root cause.
- **Actions tried/results:** User-approved registry registration reportedly made host discoverable; one later live click still timed out. No subsequent fix/result found.
- **Status:** OPEN; last live attempt failed.
- **Next smallest action/dependency:** Resolve the conflict between the live Start control/native-host path and current architecture directive before another click. Inspect current shipped UI/worker and authorized startup design; do not retry registration blindly.
- **History:** 2026-09-23 initial entry.

## OF-010 — Browser tooling blocked extension UI inspection (verification blocker)

- **Observed facts:** `docs/X-LIVE-FAILURE-CHECKS.md` records browser-use JSON state on Overview and `chrome://extensions` returning `Empty DOM tree (you might have to wait for the page to load)` with successful process exit; a screenshot attempt returned code `-32603`, `Internal error`, with no pixels. No Reload control could be inspected. This is a tool/access blocker, not proof of an app defect.
- **Evidence source:** `docs/X-LIVE-FAILURE-CHECKS.md`, extension page access stop addendum; `docs/LIVE-INTERACTION-CHECKS.md` browser-use checkpoint.
- **Current best hypothesis:** Browser-use accessibility/screenshot path did not expose those pages in that session; cause may be browser tooling or page integration and is not diagnosed.
- **Actions tried/results:** Limited state call, tab switch and one screenshot attempt; stopped rather than guessing at controls or mutating app state.
- **Status:** BLOCKED for that verification method; app behavior remains NOTRUN.
- **Next smallest action/dependency:** Use the next available authorized browser interaction method with visible, verifiable page evidence; record the exact UI state before acting. Keep blocker distinct from product failure.
- **History:** 2026-09-23 initial entry.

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

