# Live core restart evidence

## Diagnostic differential before the final startup check

- Working reference reported by the orchestrator: the prior core session opened this database successfully and ran before the current code changes.
- Attempt 1: `scripts/start.ps1 -Port 3010` in the sandboxed foreground. Python started as PID 7636; startup emitted `DuckDB ... Access is denied`, wrapped by application code as `DatabaseLockError`; the process nevertheless logged Uvicorn startup and answered `/health` and `/v1/status`, but a run-creation request returned HTTP 503. I interrupted only that known foreground session with Ctrl+C.
- Attempt 2: `scripts/start.ps1 -Background -Port 3010` with elevated execution. The launcher reported PID 20224 but did not pass `/health` within 60 seconds; it exited 1. `data/errors.log` remained unchanged at 648 bytes, last written 2026-09-21 06:41:27, so it supplied no current child error.
- Exact observed differences: execution permission context (sandboxed vs elevated), launch mode (foreground Python with stderr vs hidden `pythonw.exe` child), and current attempt timing/code versus the prior session. The endpoint outcome in attempt 1 was degraded (`storage_state` not yet established as `ok`; run creation returned 503); attempt 2 never exposed an endpoint.
- Candidate hypothesis for the one diagnostic test: the hidden background child path obscures a startup exception, while an elevated foreground launch will expose whether the same database access failure persists under the elevated context. This is a test hypothesis, not a confirmed cause.
- Pre-test listener check: no process was listening on port 3010.

## Final startup observation

Pending.
## Final startup observation (supersedes the pending note above)

- The single elevated foreground launch is still running in shell session 74122. The startup log identified Uvicorn PID 15024. An elevated listener query returned exactly one listener: 127.0.0.1:3010, PID 15024, `python.exe`, command line `"C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe" -m tweet_intelligence run-server --port 3010`.
- `GET /health` returned `ok: true`, `ready: true`, product `Tweet Intelligence`, version `0.1.0`.
- `GET /v1/status` returned `storage_state: ok`, `db.status: connected`, `core_available: true`, `active_runs: []`, `active_run: null`, and X/YouTube states `idle`.
- The startup log reported recovery of `run_20260923_064531_6cd6b8` as interrupted. `GET /v1/runs/run_20260923_064531_6cd6b8` returned status `interrupted`, stop reason `system_restart`, and finished_at `2026-09-23T22:36:57.21616+05:30`.
- Read-only `GET /openapi.json` lists `POST /v1/runs/{run_id}/finish` and `POST /v1/youtube/sync`. This confirms those routes are exposed by the running server; the reported API version `0.1.0` does not itself identify a source commit.
- The foreground diagnostic disproved the candidate that elevated foreground startup would reproduce the access-denied failure: it opened DuckDB and completed startup. The evidence does not establish why the background child failed.

## Latest controlled restart — 2026-09-24 01:44:05 +05:30 (supersedes the prior running-session state)

- Pre-stop read: exactly one listener, PID 14332, command line `"C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe" -m tweet_intelligence run-server --port 3010`; `/health` ready; `/v1/status` storage_state `ok`, DB connected, sole active X run `run_20260923_195943_5ff3d3` with empty counts/coverage/errors.
- Stopped only the verified listener with `Stop-Process -Id 14332`. The follow-up found port 3010 free and parent PID 3116 absent.
- Invoked the existing `\Tweet Intelligence Core` task once; its configured foreground action was `start.ps1 -Port 3010`. The bounded 60-second readiness poll ended at 2026-09-24 01:44:05 +05:30 with TaskState numeric `2`, LastRunTime `2026-09-24T01:42:27+05:30`, LastTaskResult `0`, zero listener rows, and `NO_READY_HEALTH_WITHIN_60_SECONDS`. No post-start `/v1/status` was available.
- Result: this one restart did not produce an evidenced serving core; commits `0ac80e4` and `15ccbb7` were not verified loaded. Recovery of `run_20260923_195943_5ff3d3` remains unverified. No retry or alternate launch was performed.
- The task action still differs from `scripts/install-startup.ps1`, which registers `start.ps1 -Background -Port 3010`; the installer was not changed.

## AC startup observation — 2026-09-24 08:16 +05:30

- On AC power (ACLineStatus=1), the existing \Tweet Intelligence Core task was Running. Its last run time was 2026-09-24 08:04:49, last task result was 267009, and its configured action was foreground scripts/start.ps1 -Port 3010. Both battery-related task flags were True. No task settings were changed.
- Exactly one port-3010 listener was observed: PID 15244, command line "C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe" -m tweet_intelligence run-server --port 3010.
- GET /health returned ready. The first /v1/status request timed out at 5 seconds; a second read at 2026-09-24 08:16:08 returned storage_state=ok, DB connected, pending_outbox_count=0, and unresolved_error_count=14.
- The task result 267009 is recorded without assigning a meaning or cause. The listener and task timestamps align, but task ownership of PID 15244 is unproven. This AC observation does not establish on-battery startup or durable task behavior.

## Scheduled-task restart after the scheduled X run stopped — 2026-09-25 00:43–00:46 +05:30

- Exact GET for X run `run_20260924_181302_1f68fb` returned `interrupted`, finished 00:41:32.073222, `stop_reason=user_cancelled`; `/v1/status` showed no active runs, X/YT idle, storage `ok`, DB connected.
- Before restart there was exactly one listener, PID 10784, started 2026-09-24 23:39:13, running `.venv\Scripts\python.exe -m tweet_intelligence run-server --port 3010`. It predated commits `d2492c8` (00:03:52) and `2dec7a1` (00:07:55) on 2026-09-25.
- Verified PID 10784's command line, stopped only that process, and observed port 3010 close. The existing `\Tweet Intelligence Core` task was Ready. Issued one `Start-ScheduledTask` request at 00:43:59; the task reported Running. Exactly one listener returned: PID 3780, start time 00:44:03, same core command. `/health` returned ready; `/v1/status` returned `core_available=true`, `storage_state=ok`, DB connected, and no active runs.
- The task remains configured for foreground `scripts/start.ps1 -Port 3010`, Bharat / Interactive / Limited; LastTaskResult was `267009`. Power settings remain Stop On Battery Mode / No Start On Batteries. No settings were changed; on-battery startup and automatic recovery after future exits remain NOTRUN.
- PID 3780 started after the two YT commits were present, but no live YouTube add/sync/transcript was run. Their running behavior remains NOTRUN.
- This restart overlapped the browser worker's passive post-Stop observation. That observation cannot isolate collector cessation from the restart.

## Scheduled-task restart for channel-attribution endpoint — 2026-09-24 16:16–16:18 EDT

- **Pre-restart state:** The only port-3010 listener was PID 3780; process inspection verified `.venv\Scripts\python.exe -m tweet_intelligence run-server --port 3010`. `/v1/status` returned `storage_state=ok`, DB connected, `active_runs=[]`, and X/YouTube idle. `/v1/channels` returned the selected `@MitchellKeller_` row (ID `UCCGG9j6abrpdKNgKlMBh6Ag`) as enabled/idle with `last_checked_at` and `last_full_success_at` `2026-09-24T15:34:11.320131-04:00`; this was before the restart and is not post-restart persistence evidence. The new `GET /v1/channels/{channel_id}/videos` route returned HTTP 404 on this old process.
- **Single restart attempt:** Stopped only verified PID 3780; port 3010 then had zero listeners. Issued `Start-ScheduledTask -TaskName 'Tweet Intelligence Core'` once. After the 60-second readiness bound, no listener existed and `/health` plus `/v1/status` refused connections. Task Scheduler reported state `Running`, `LastRunTime=2026-09-24T16:16:44-04:00`, `LastTaskResult=267009`. No second launch was attempted.
- **Lowest-layer evidence / cause:** The installed task action is hidden PowerShell invoking `scripts/start.ps1 -Port 3010` (foreground branch); that branch directly invokes the repository venv `python.exe -m tweet_intelligence run-server --port 3010`. No process with the server command was present after the attempt. `data/errors.log` is unchanged at 648 bytes, last written 2026-09-20 21:11:27; it contains no evidence from this attempt. Task Scheduler Operational history yielded no matching records in the checked window; prior OF-001 evidence says Operational logging is disabled. The exact startup failure cause is therefore unknown; task state/result does not prove server readiness.
- **Gate result:** Live route availability after restart, channel persistence across this restart, channel video count/cap (45), per-video attribution, transcript parent/cues/chunk_spans/embeddings, and embedding behavior are all **NOTRUN**. No live DuckDB access occurred. Stop here; this packet authorizes no second process launch/restart.

## Follow-up read — 2026-09-24 16:20 EDT

- After the preceding 16:16–16:18 no-listener observation, read-only inspection found task `\Tweet Intelligence Core` still Running (`LastRunTime=16:16:44`, `LastTaskResult=267009`). Wrapper PID 4104 was created 16:16:44; it spawned Python PID 8956 at 16:16:55, with child PID 20196 holding the sole `127.0.0.1:3010` listener. The exact command lines matched the scheduled PowerShell launcher and `.venv\Scripts\python.exe -m tweet_intelligence run-server --port 3010`.
- `GET /health`: `ok=true`, `ready=true`, message `OK`. `GET /v1/status`: `core_available=true`, `storage_state=ok`, DB connected, no active runs, X/YouTube idle.
- The task/process/API evidence establishes a healthy task-launched service at this later read. It conflicts with the preceding no-child/no-listener snapshot; the discrepancy remains unexplained. No fix or relaunch was made. `267009` appeared alongside the Running task and healthy listener here and must not alone be interpreted as failure.
- Battery startup and recovery after a future unexpected exit remain NOTRUN; no task settings were changed.

## Battery task policy correction — 2026-09-24

- **Before:** Existing \Tweet Intelligence Core task readback and exported XML both showed DisallowStartIfOnBatteries=True, StopIfGoingOnBatteries=True; the task was Ready. Before mutation, exactly one 127.0.0.1:3010 listener existed (PID 20196); /health returned ready=true; /v1/status returned core_available=true, storage_state=ok, DB connected, no active runs, X/YouTube idle.
- **Action:** Updated only the existing task Settings object fields DisallowStartIfOnBatteries=False and StopIfGoingOnBatteries=False using Set-ScheduledTask -Settings. No task start/stop, core restart, action/principal/trigger change, or database access occurred. scripts/install-startup.ps1 now sets the corresponding switches -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries in its settings constructor.
- **After:** Task readback and exported task XML report both battery flags false. Other checked settings remained StartWhenAvailable=True, MultipleInstances=IgnoreNew, ExecutionTimeLimit=PT72H, WakeToRun=False. Task remained Ready; the sole listener was still PID 20196. /health remained ready; /v1/status remained core available, storage ok, DB connected, no active runs, X/YouTube idle.
- **Evidence boundary:** This verifies the configured policy and immediate service continuity only. Actual logon on battery and an AC-to-battery transition were not performed (NOTRUN); unexpected-exit recovery remains NOTRUN. The change does not establish the cause of earlier outages.

## 72-hour task limit applicability — 2026-09-24

- Get-ScheduledTask reports ExecutionTimeLimit=PT72H, task State=Ready; Get-ScheduledTaskInfo reports LastRunTime=2026-09-24 16:16:44 and LastTaskResult=2147943467 (recorded without assigning a cause). The current sole listener remained PID 20196 with Python parent PID 8956, both created at 16:16:55; the previously observed PowerShell wrapper PID 4104 was no longer present.
- This does not establish whether the configured execution limit applies to the core process: the task is Ready while the server process remains present, and no 72-hour boundary observation exists. No task or core setting was changed for this question. Whether a long-lived core can be terminated at the limit remains NOTRUN; do not alter the limit without stronger evidence.
## Stop script owner selection guard - 2026-09-24 17:29:15 -04:00

- Source review found scripts/stop.ps1 previously enumerated every TCP connection for the port and force-stopped all positive OwningProcess values. Established client-side sockets could select unrelated client processes. This was not reproduced live.
- scripts/stop.ps1 now considers State=Listen rows and stops only owners whose Win32_Process ExecutablePath matches this repository's .venv\Scripts\python.exe and whose CommandLine exactly matches -m tweet_intelligence run-server --port <requested port>. Other owners are left untouched; an uninspectable or non-matching listener is not stopped. No-listener behavior returns success.
- Static verification: PowerShell parser reported zero errors; both TCP queries require State Listen; the only Stop-Process call uses the verified PID variable; no unfiltered local-port query remains; git diff --check reported no errors.
- No live process/listener query or stop/restart was performed. Live selection behavior, client preservation, startup recovery, and core availability remain NOTRUN.
## Stop script query failure and PID identity review - 2026-09-24 17:34:35 -04:00

- Review found that suppressed Get-NetTCPConnection errors could be mistaken for an empty listener set, and that stopping by PID after an earlier check left a PID-reuse window.
- scripts/stop.ps1 now treats initial, pre-stop, and final TCP query errors as failures. It captures Win32_Process CreationDate and Get-Process StartTime, then immediately before stop rechecks current listener ownership, executable path, command line, creation date, and start time. The revalidated Process object is passed to Stop-Process -InputObject. Microsoft documents this parameter at https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/stop-process?view=powershell-7.5.
- The process object approach narrows PID-reuse risk; no live stop or PID-reuse test was run, and no atomic guarantee is claimed.
- Static verification passed: parser reported zero errors; all three TCP queries use State Listen and ErrorAction Stop; creation identity is compared; the fresh Process object is passed to the stop call.
- Live process/listener behavior, startup recovery, and core availability remain NOTRUN.
