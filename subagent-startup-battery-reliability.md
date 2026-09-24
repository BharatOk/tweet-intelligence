# Startup battery reliability packet

### Command failure — 1st attempt
- Exact error: ParserError: Variable reference is not valid. ':' was not followed by a valid variable name character.
- Hypothesis: the interpolated PowerShell string interpreted $now: as a scoped variable token.
- One change for retry: delimit the interpolation as ${now}:.
- No file changes occurred in the failed invocation because parsing stopped before execution.

## Result

- Task before: both battery flags true; state Ready. One healthy core listener PID 20196; /health ready and /v1/status storage ok, DB connected, X/YouTube idle, no active runs.
- Installer change: added only -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries to the existing New-ScheduledTaskSettingsSet call in scripts/install-startup.ps1.
- Live task change: mutated only the two battery fields on the existing task's settings object and applied it with Set-ScheduledTask -Settings; the task remained Ready. No core/task restart, direct DuckDB open, native messaging, or browser activity.
- After readback: both battery flags false; StartWhenAvailable=True, MultipleInstances=IgnoreNew, ExecutionTimeLimit=PT72H, WakeToRun=False. Sole listener still PID 20196, /health ready, /v1/status reports core available, storage ok, DB connected, X/YT idle, active_runs=[].
- NOTRUN: logon on battery, actual power transition, long duration stability, recovery after unexpected process exit. Prior offline root cause remains unknown.
- Files changed: scripts/install-startup.ps1, ObservedFailures.md (OF-001 append), docs/LIVE-CORE-RESTART-EVIDENCE.md (evidence append), this report.

## Open reliability question

- ExecutionTimeLimit=PT72H remains configured. Task state was Ready while listener PID 20196 and Python parent PID 8956 remained alive; prior wrapper PID 4104 was absent. This is insufficient to establish whether Task Scheduler applies the time limit to the core. No alteration was made. Behavior at the 72-hour boundary remains NOTRUN; evidence is appended to OF-001 and docs/LIVE-CORE-RESTART-EVIDENCE.md.

### Corrective action note

- One bounded byte-repair command stopped before writing because `returned ready=true` occurred twice in ObservedFailures.md, while the guard expected one. No file changed in that invocation. The retry will explicitly require two occurrences and retain the one-occurrence guards for the other target fragments.
