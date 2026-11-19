# Core reliability — installed checks, Oct09

## Confirmed defects and repair

- Installed task had PT72H duration and no crash retries, and differed from installer action. It now runs the fixed `scripts/start.ps1 -Managed -Port 3010`, with PT0S, current-user logon and battery-safe settings.
- Short Background/native/tool launchers previously owned the daemon. Background now only requests the exact fixed Windows task, returning STARTING promptly; readiness is exclusively `/health` with the product identity.
- First live failure test exposed null PowerShell Process.ExitCode and task result0. Retaining the process handle before waiting produced actual exit_code=-1/task result4294967295. Primary-source reference: https://github.com/PowerShell/PowerShell/issues/5421 .
- Windows' configured RestartOnFailure did not produce a retry during the observed >2-minute window. Recovery therefore lives explicitly in the existing managed launcher: wait for its child, log exit, dispose handle, delay15s, check port absent, launch replacement. Task retry settings are supplementary and are not claimed verified.
- Full Vite build deleted the native executable/manifest from dist. Full build now recreates them; package.ps1 consumes that same build and honors the user's approved narrow debugger exception. Full package build PASS before final native health predicate adjustment; native-only compilation PASS after adjustment.
- Native host no longer waits for a60s startup-polling script inside its20s launcher budget. Launcher returns promptly; the host uses a monotonic120s health polling deadline (individual requests can extend the edge by approximately1s). It requires the exact product identity and keeps binary stdout separate from captured PowerShell diagnostics.
- stop.ps1 once reported a residual listener immediately after a successful forced kill. It now waits up to5s for the exact verified process to exit before final inspection; the next actual stop PASS.

## Installed live evidence

Machine-readable evidence: CORE-RELIABILITY-CHECKS-OCT09.json.

| Check | Result | Exact scope |
|---|---|---|
| Sole installed managed owner | PASS | Fixed Windows task owns PowerShell → venv redirector → actual Core; no parallel daemon used. |
| Automatic child-crash recovery | PASS | Idle verified listener1908 force-terminated at21:31:21Z; lifecycle exit=-1 at21:31:23Z, replacement child8852 at21:31:38Z; healthy replacement listener21744 by21:32:15Z. No manual Start-ScheduledTask after this crash. A Background request while the task was already Running returned STARTING and launched no replacement itself. |
| Durable archive after crash | PASS scoped | HTTP counts before/after:391 X/74 YouTube; counters471 saved/106 attention/0 pending unchanged. No direct liveDB access. This is count/state persistence proof, not a full row/vector integrity audit. |
| Native START during startup | PASS protocol | Correct binary response, exit0, ready=true,37.609s, empty stderr. Windows task had already been requested before invocation; this does not prove the native call initiated an absent task. |
| Repeated healthy Background start / installer rerun | PASS | Healthy listener21744 unchanged; task registration refreshed idempotently and fixed allowed-origin registry verified. |
| Invalid caller / invalid action | PASS protocol | Both rejected with correctly framed ok=false, exit1; no arbitrary action/origin allowed. |
| PowerShell parser / native compiler | PASS | All five edited/build scripts parse; fixed native host compiles. |

## Interactive process priority

Task default priority7 actually ran Core BelowNormal; tool model probe ran Normal. Same-process HTTP workload measured0.670s warmed before versus0.292s after Normal, identical top result. Installer now specifies4 (Normal), verified current owned chain9784→1936→4292 Normal. The [Microsoft priority mapping](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings-priority) confirms7 BelowNormal/4 Normal. Evidence: CORE-PRIORITY-CHECKS-OCT09.json. Warming/system-load confounds remain; no claim this alone explains every timeout.

## Remaining gates

- Actual reboot/logon and battery transition NOTRUN; installed configuration inspected only. Do not reboot the user's working machine just to close this row.
- Actual absent-Core Start backend click launched the stopped task and returned ready. Initial UI recovery PARTIAL preserved in CORE-START-UI-OCT09.json; final installed click/shared header/current receipt recovery PASS64.384s in CORE-START-UI-SERIAL-RETEST-OCT09.json after explicit shared refresh/serialized reads.
- Native START initiating an absent managed task PASS through actual installed Start click; final shared UI recovery PASS in CORE-START-UI-SERIAL-RETEST-OCT09.json.
- Long-duration/PT72H prevention is configured;72-hour soak NOTRUN.
- Parent-task destruction, persistent startup errors and a live hung-but-listening Core are not covered by the child-exit test. A health timeout alone must never justify killing a busy ingest or launching another DB owner.
- The exact cause of older unexplained process disappearances remains unknown. These changes remove confirmed lifecycle/configuration defects; no claim that every historic exit cause is identified.

## Operational rule

Use `scripts/start.ps1 -Background` once, then `/health`. Startup may take roughly40-80s while imports/model load; absent port during an already Running task is not evidence to launch another Core. For deliberate maintenance use `scripts/restart.ps1`: `stop.ps1` stops the startup task itself, so Core does not come back on its own, and waiting for a "managed task relaunch" waits forever. `restart.ps1` stops, starts the task again and waits for a verified ready Core (proven 2026-11-18, 12.2 s). Logs are `%LOCALAPPDATA%\TweetIntelligence\core.lifecycle.jsonl`, `core.stdout.log`, `core.stderr.log`; each stream retains `.previous`. Read these before re-diagnosing an outage.

## Blocking output diagnosis

Live stack during run099ca3 GET/status >2s shows MainThread in logging.flush → Uvicorn response access log, while embeddings run separately. Another slow call sampled DuckDB cursor creation; do not attribute every timeout to output.

Paired output probe:20,000 stdout +20,000 stderr flushes through direct Windows file redirection completed2.178s, exit7, all40,000 lines. Existing PowerShell RedirectStandardOutput/Error did not exit within10.084s (17,744 stdout/20,000 stderr lines at deadline); it exited before subsequent cleanup. This confirms a slow redirected-pipe path, not an eternal deadlock.

Managed launcher now invokes the fixed quoted Python command through hidden cmd with native stdout/stderr file redirection, preserving task ownership, persistent logs, retained exit handle and15s retry. Installed chain23952 PowerShell → cmd12632 → venv3908 → Core22876 observed; updated-shape crash recovery is tracked in CORE-NATIVE-FILE-RECOVERY-OCT09.json.

Channels/Errors synchronous DB reads also moved out of the async event loop: two health barriers FAIL-before/PASS-after;5 methods PASS8.437s. Idle20 paired reads max status1.235s/health0.028s; collector timeout disproves a categorical fix claim. Evidence: CORE-STATUS-IDLE-PROBE-OCT09.json and X-CAPTURE-OCT09.jsonl. Stack method: https://github.com/benfred/py-spy#dump .

Diagnostics poll/export storage barriers also FAIL-before/PASS-after moving both handlers to worker pool;5 responsiveness methods PASS6.055s. Start handler now explicitly refreshes shared header and tracked receipts after health; UI regression FAIL-before/PASS-after. Full TypeScript/Vite/content/native build PASS; installed retest PASS in CORE-START-UI-SERIAL-RETEST-OCT09.json.

Updated native-file launcher crash recovery PASS: verified idle Core22876 killed; cmd12632 logged exit=-1 at02:03:36Z;15s retry launched cmd17084 at02:03:52Z; new listener6820 healthy02:04:11Z, no manual start. HTTP397 X/74 YouTube and all counters unchanged. Evidence: CORE-NATIVE-FILE-RECOVERY-OCT09.json. Reboot/logon/long soak remain NOTRUN.

