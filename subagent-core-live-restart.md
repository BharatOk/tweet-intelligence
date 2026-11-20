# Subagent note: core startup persistence test

## Scope and gates

Scope: one controlled test of the existing `\Tweet Intelligence Core` task with only `-Background` removed from its action; no database, code, browser, scheduler, trigger, principal, or registry changes unless the single test confirms the installer fix is necessary.

- Gate A1 (skill read): criterion: follow `diagnosing-repeated-errors` Phase 4/5 before another launch. Why now: earlier background launch failed health, foreground core later disappeared. Simplest method: read the full skill before any startup action. Lowest-layer evidence: prior exact errors/session status already reported; no new service action. Bounded result: skill protocol read, one call.
- Gate A2 (current task/listener): criterion: recheck no listener and exact task before testing. Why now: must avoid duplicate core and target only the existing owned task. Simplest method: read listener and scheduled-task fields. Evidence: port 3010 had no listener; task `\Tweet Intelligence Core`, State Ready; action `powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "C:\Users\mohit\OneDrive\Documents\Gemini CLI\scripts\start.ps1" -Background -Port 3010`; workdir repo; principal `Bharat`, Interactive, Limited; StartWhenAvailable True; RestartCount 0; MultipleInstances IgnoreNew; last run 2026-09-23 22:14:55; LastTaskResult 2147943467.
- Gate A3 (worker note existence): criterion: preserve this worker's execution facts outside project-memory files. Why now: parent requires a note before task mutation. Simplest method: check the target path without overwriting. Evidence: `subagent-core-live-restart.md` was not found.
- Gate A4-A5 (trigger preservation): criterion: retain task trigger unchanged. Why now: parent reported a 20-second logon trigger; the trigger detail needed verification before mutation. Simplest method: export the existing task XML read-only. Evidence: XML contains `<LogonTrigger><UserId>LAPTOP-81P4B20O\Bharat</UserId></LogonTrigger>` and no Delay element. Preserve this actual trigger as-is; do not add or edit delay.

## Phase 3 self-audit and differential

Working reference: elevated foreground `scripts/start.ps1 -Port 3010` previously opened DuckDB and returned `/v1/status` with `storage_state: ok`; PID 15024 later disappeared after its unified exec session became unavailable. Failed background reference: elevated `scripts/start.ps1 -Background -Port 3010` launched PID 20224 but did not become healthy within 60 seconds. The installed task uses the same `-Background` mode under the task's limited interactive principal. System/Application logs had no matching process errors; `data/errors.log` remained stale.

Observable differences to test: launch mode (`-Background` versus foreground); actual task principal stays fixed at Bharat/Interactive/Limited; task is run by Task Scheduler instead of the agent's unified exec. All task identity, path, port, working directory, principal, settings, and actual no-delay logon trigger remain fixed.

## Phase 4: ranked hypothesis and falsifiable prediction

H1, highest: the background launch mode lets the scheduled task launcher exit while the core child is not retained as a durable task process. If this is causal, then after changing only the existing task action to foreground mode and starting that task once, Task Scheduler should report it Running; exactly one port-3010 listener should serve `/health ready:true` and `/v1/status storage_state:ok`, and that state should persist for 30 seconds after the test command returns.

H2: the task's Limited principal lacks access needed for DuckDB. If this is causal, the foreground task should emit an access-denied startup error or fail readiness under the same principal. Do not infer this from the prior elevated foreground result.

## Phase 5: one atomic test (pending)

One change: remove only `-Background` from the existing task action arguments. Start that task once. Observe Task State/LastTaskResult, exactly one listener PID and command line, `/health`, `/v1/status`, and after 30 seconds repeat those read-only checks. Do not retry. If failed, restore the exact pre-test arguments and stop; if successful, it supports H1 and authorizes a surgical installer update within the user's standing approval.

## Test result

Pending.
