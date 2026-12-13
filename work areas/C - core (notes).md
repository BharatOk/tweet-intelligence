# Work Area C - Core service, storage, config, ownership & startup (Project & Session Notes)

Owning file for Area C's live state and next actions. Definition: `work areas/C - core (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/CORE-*`, `docs/INDEX-OOM-EVIDENCE.txt`.
- **D-092 (2026-11-20):** full LLM model-routing / fallback-key / opencode-backlog spec lives in `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Core owns the provider config + `llm*.py` changes; quota 429 is NOT a hard gate — add fallback-key swap. Implementation pending counsel >9.4 + OF rows.

## 1. Project identity (area)

The invisible local service that owns the archive, applies his settings at startup, and answers the first request - the substrate every other area stands on.

## 2. Goals register (area)

**Explicit:** invisible startup; settings applied without him; archive intact; no attention; sole store owner (Go/SQLite default); never restart a healthy Core (D-028 superseded Wave 9/D-032); RAM last (D-003).
**Implicit:** "health" must mean ready to answer, not merely alive; any console window or prompt is a visible defect; heat/CPU on his office laptop is a defect; he will never diagnose a lock or a port.

## 3. Current state

- **PASS - sole owner, HTTP surface, managed startup, live LLM layer.** Derived work moved to startup; the opening request no longer answers "busy". **Wave 9 cutover:** default core is now native `bin/ti-core.exe` (Go, 37.10 MiB peak WS, 60s idle auto-exit to 0.0/0.0); Python/DuckDB retained only via `-LegacyPython` rollback.
- **PASS - the first search after a start no longer pays the cold index build** (`07f4659`, live guard proof). Measured: 30.3 s end to end on the first search after a start (22 s of it the build) against the extension's 30 s abort - the first Library search after a restart answered with a timeout. The build now runs in a daemon thread at startup, gated on free memory (`GlobalMemoryStatusEx`, 1 GB floor) so it cannot take memory from an active drain; live during the drain the guard logged `Chunk index warm waiting: 0.87 GB free is below the 1.00 GB floor`. `tests.unit.test_index_warm` 5/5. The warm itself fires after the drain frees memory - verify then.
- **PASS - 512 MB ceiling + streaming backstop + eviction at 75%** (`455a625`, `a7ed8d5`): cold build completes, zero OOM warnings, pool ~238/488 MiB, `agent_loop_check` PASS, `segment_retrieval_check` PASS.
- **RESOLVED Wave 3/5: keep-512MB (256/384 OOM-proven) - ceiling step-down 512 -> 384 -> 256 closed by measurement.** Precondition appears met: the endorsed fix shipped 11-18 (`docs/INDEX-OOM-EVIDENCE.txt`), verified backups since (11-19 `_050155_271207`, 11-23 `_051237_549851`, receipt byte-exact `last_verified_backup.json` = 640,954,368 B), cold builds at each start, and **zero** `Index build ran out of memory` / `OutOfMemoryException` in `%LOCALAPPDATA%\TweetIntelligence\core.stderr.log` (re-checked 2026-11-23 20:2xZ: 0 hits in a 44,470 B log, last write 14:45:41). Live `/v1/diagnostics` (re-read 2026-11-23 20:24Z): `duckdb_resources.memory_limit = 488.2 MiB`, `buffer_pool.limit = 488.2 MiB`, `buffer_pool.used = 484.7-484.8 MiB` (~99.3% of ceiling) during **active run `run_20261123_202318_0c8d57`** (`status=running`, started 15:23:18 -05:00); `disk_space.free_bytes = 15,425,339,392` (14.37 GB, `status=ok`); backup `last_verified_at = 2026-11-23T05:22:19Z` -> `_051237_549851`. Mechanism confirmed read-only: `backend/tweet_intelligence/db_owner.py:207` hardcodes `memory_limit='512MB'`, `max_temp_directory_size='256MB'`; there is no HTTP setting/runtime route, so a step-down means editing that line + `scripts/restart.ps1` (~12.2 s), once per level. **Recommendation: do NOT step down now.** 384 MB leaves only ~145 MB over the historical cold-build settle (~238 MiB) and the live pool is already at 484.7 MiB under an active run; RAM is last (D-003). After the soak/active run reaches terminal: rehearse on a backup copy, step 512->384, restart, re-run cold build + live search + a backup, verify zero OOM and receipt/file match, then try 256 the same way and keep the smallest stable level (if 256 OOMs, keep 512 and report that as the measured pass). No config changed by this subagent (docs-only). Shared with Areas E/F.
- **PASS - local-origin middleware, settings quarantine, blocking work off the event loop, heading/quote rendering, preflight native start** - all shipped from Claude's Oct-13 defect list.
- **FIXED - the whole Settings page could not be saved, and saving crashed it** (`6f48a34`, 2026-11-18, proven live on the installed extension). `short_tweet_batch` was capped at 100 in the UI while Core ships 150, so the form was invalid from first paint and `handleSave` returned at `reportValidity()`; the Save button looked enabled the whole time. With Save reachable, PUT returned the raw stored document instead of the merged one, dropping `llm.layers`, and the page crashed on `layers.topic_boxes`. Both fixed; GET and PUT now return byte-identical documents. See OF-181/OF-182.
- **STILL OPEN - cold start / post-reboot judged as him (NOTRUN here; proven chain only).** Read-only inspection 2026-11-23: `scripts/restart.ps1` = stop -> `Start-ScheduledTask` -> bounded `/health` wait, already proven live 12.2 s `[PASS] Core ready ... (PID 2320, task Running)`. `scripts/stop.ps1` refuses to touch a listener it cannot verify as this repo's core (exe path + `... -m tweet_intelligence run-server --port 3010` command line + start-time/CreationDate re-check before `Stop-Process`). Live task (re-read 2026-11-23 20:2xZ): `Tweet Intelligence Core` `Running`/`Enabled`, `LastRunTime 11/23/2026 14:15:35`, `LastTaskResult 267009` (running), `LogonTrigger` for `LAPTOP-81P4B20O\Bharat`, `InteractiveToken`, `Limited`, `MultipleInstances=IgnoreNew`, `ExecutionTimeLimit=PT0S`, `StartWhenAvailable=true`, `RestartCount=3/1min`, action `powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "...\start.ps1" -Managed -Port 3010`; battery flags correct as XML `<DisallowStartIfOnBatteries>false</...>` / `<StopIfGoingOnBatteries>false</...>` (the PowerShell object renders them blank — not a gap). `start.ps1 -Managed` spawns the server with `-WindowStyle Hidden` + native file-handle logs, retries every 15 s, and throws if the port is occupied after a child exit (no second Core). **Why it cannot be closed here:** the outcome needs a real reboot/logon, a sanctioned stop+start against an *absent* Core (OF-099), and timing of the first request after boot; I am forbidden to reboot or touch scheduled tasks. Lifecycle log `%LOCALAPPDATA%\TweetIntelligence\core.lifecycle.jsonl` (last launch `2026-11-23T06:26:19Z`) shows only sanctioned restarts, no reboot. Historical packets agree: `subagent-core-live-restart.md` result "Pending"; `subagent-startup-battery-reliability.md` "NOTRUN: logon on battery, actual power transition, long duration stability, recovery after unexpected process exit." Next action (owner: main, maintenance window): sanctioned stop -> cold boot/logon -> first-request timing + settings check -> pinned-origin START against absent Core, then close.
- **PASS - data paths are cwd-independent** (`tests/unit/test_installation_paths.py`, 7/7 in 6.8 s, 2026-11-18): project root from `__file__`, archive selected by `config/installation.json`, relative pointer anchored to the installation, invalid/unavailable pointer raises instead of creating an empty archive, atomic pointer write that never modifies archive settings. Live install has no pointer, so `root/data` (the real archive) is in use.
- **PASS - native host START cannot spawn a second Core** (verified 2026-11-18 by inspection plus live scheduler state). `start.ps1 -Background` never spawns a server: it checks the port first, exits 0 when the listener is healthy *and* owns the selected archive, exits 1 with **no process started** when the port is occupied but unverified, and otherwise only calls `Start-ScheduledTask` when `$Task.State -ne 'Running'`. The live task `Tweet Intelligence Core` reports `MultipleInstances=IgnoreNew`, so a second trigger while an instance runs is discarded by Windows. The `-Managed` loop throws `Port is occupied after child exit; no duplicate Core was started.` if a child exits while something holds the port. The native host accepts only `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/` and only `{action:START}`. Residual: a duplicate *attempt* is possible in the sub-second window before a just-started instance registers as Running; the port bind contains it (the loser exits and the loop throws). Never observed.
- **FIXED - a healthy Core could be reported as a stranger on START.** `Test-CoreHealth` gave `/v1/diagnostics` a 1 s budget, but that endpoint measured **676-1688 ms** under the live LLM drain, so the check could answer "Port 3010 is in use, but a ready Tweet Intelligence owner of the selected archive was not verified" and exit 1 while Core was healthy - telling him startup had failed. Now 3 s per call with a 10 s bounded retry. Proof: a mock Core with a 1.5 s `/v1/diagnostics` - old check `healthy_core_verified=False` (1.35 s), new check `True` (2.12 s); live `start.ps1 -Background` 6/6 PASS before and 6/6 after, max 3.24 s against the native host's 20 s launcher budget, 0 parse errors.
- **FIXED - a sanctioned stop left Core down with nothing to bring it back, and the documented recipe said otherwise.** `stop.ps1` calls `Stop-ScheduledTask` for the startup task, so the managed launcher dies with it: the task ends `Ready` with `LastTaskResult 267014` (terminated by user) and **nothing restarts Core** until `Start-ScheduledTask`, logon or reboot. Observed 2026-11-18 19:44 EST: after a stop, 50 s of waiting produced no listener; the lifecycle log showed two further children launched and killed by the managed loop before it went with the task, and the second/third launches never reached uvicorn at all (no output in either log). The old recipe ("stop, wait ~55 s, the managed task relaunches Core") is therefore false, and following it looks exactly like an outage. New `scripts/restart.ps1` does stop -> `Start-ScheduledTask` -> bounded `/health` wait and prints the listening PID and task state. **Proven live: 12.2 s end to end, `[PASS] Core ready ... (PID 2320, task Running)`.** This is the restart path to use for every remaining sanctioned restart (post-drain provider restore, ceiling step-down, cold start).

## 4. Requirements, standards & constraints

**Hard requirements:** one owner; HTTP or a copy for every other reader; settings read-modify-write safe; absolute data paths; local-origin-only API; config applied before serving.
**All user standards**
- Sole store owner (Go `ti-core`/SQLite default); never a second core; never a direct production DB open (D-028 as superseded Wave 9).
- Never restart a healthy Core; verify port 3010 identity before any stop (D-032).
- A wrapped I/O error is not proof of a lock.
- Settings survive a transient read failure; never erase preferences to recover.
- Config at startup; expensive derived work at startup.
- Restarts are sanctioned events with preconditions and evidence.
- His laptop is his office: no misbehaviour, no hogging, no surprise.
- Backups never disturb this area; health never blocks a backup.
**Functional:** managed task + native host; logon start without a terminal; health distinct from storage readiness; atomic settings writes with quarantine; long builds never hold the lock; blocking work off the event loop.
**Non-functional:** first request within seconds; no console/attention; sane memory; 512 MB ceiling.
**Non-negotiables:** no second owner; no settings overwrite; no silent new/empty archive.
**Soft preferences:** explicit "reverted" error over a silent wipe; bounded wait over a blocking call.

## 5. Decisions log (area)

- **One owner; HTTP for everyone else.** A second handle causes lock errors that look downstream and can corrupt reads. Firm.
- **Startup owns expensive derived work.** The first response is the product's first impression. Firm.
- **512 MB standing ceiling, step down after one clean cycle.** 256 MB cannot hold a cold build (~238 MB settles). Firm; step-down open.
- **Local-origin middleware, not a token.** The threat is a random page POSTing to loopback. Firm.
- **Locked settings file raises; corrupt file is quarantined and rewritten.** A OneDrive lock is not corruption. Firm.
- **Never restart a healthy Core.** It interrupts runs and is a visible surprise. Permanent.

## 6. Do not revisit register

- Gemini HTTP-only Start. Hard no.
- Broad kill / duplicate Core. Hard no.
- "Longer readiness" alone. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts. Hard no.
- Restarting a healthy Core for convenience. Hard no.
- Wrapped I/O error treated as a lock. Hard no.

## 7. Open questions & next steps

1. **Cold start / post-reboot as him:** still NOTRUN (see §3 bullet + §11 loop 2 with live task/lifecycle evidence); blocked on a real reboot/logon + sanctioned absent-Core START (OF-099), which this subagent cannot do. Owner: main, maintenance window.
2. **MCP sync path:** confirm no production caller blocks the event loop.
3. **Ceiling step-down 512 -> 384 -> 256: RESOLVED Wave 3/5 - keep 512MB** (256MB OOMs YouTube search, 384MB OOMs concurrent commits; float16 cut PrivateMemory 1,749->737 MiB). Smallest stable ceiling kept per Littlebird condition; see ?3/?11.

## 8. User context & working style (area)

He talks about the machine as his office. He does not debug; if the app asks him to think about a port or a lock, it failed. He accepts a sanctioned restart with evidence and rejects restart-as-troubleshooting.

## 9. Quality fingerprint (area)

- Depth: DuckDB memory, ASGI, atomic writes, Windows startup mechanics.
- Proactivity: report readiness honestly, never "healthy" when it cannot answer.
- Push-back: no restart reflex; no green health as readiness.
- Format: first-response timing, memory numbers, exact PIDs.
- Tone: practical, invisible, no ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

He turns the machine on, or reboots, or returns after sleep, and Core is simply there, answering within seconds; the first request succeeds rather than saying "busy". Settings are applied without him, the archive is intact, and nothing asks for attention. Power loss mid-write leaves a consistent store. A lock is diagnosed by cause. Health is never conflated with storage readiness. Managed children and scheduled tasks recover on their own. Logs are written directly. Core is the sole owner and a healthy Core is never restarted for convenience. Done is negative: he never thinks about it.

## 11. 2026-11-23 subagent verification pass - Core/startup loops (C/F)

Read-only only: no reboot, no stop/start, no config change, no browser. Live Core `127.0.0.1:3010` answered `/health` `ready:true` and `/v1/diagnostics` throughout. Verdict table (F loops 3/5 in `work areas\F - operations (notes).md` §11):

| Loop | Verdict | Evidence | Next action / owner |
|---|---|---|---|
| 1. Native-host START idempotency vs **absent** Core | **NOTRUN live** (read-only mechanism PASS) | Named test: sanctioned stop -> `start.ps1 -Background` (native-host START) with no Core listening -> exactly one Core starts, no duplicate, no console. Cannot run: requires a sanctioned stop of a healthy Core (forbidden here; D-032). Inspected instead: `start.ps1 -Background` checks the port first, exits 1 with **no process started** if the occupant is unverified, calls `Start-ScheduledTask` only when `$Task.State -ne 'Running'`; task `MultipleInstances=2` (IgnoreNew); `-Managed` loop throws on child-exit-with-port-held. Live task `Running`, `LastTaskResult 267009`. | Run the named test in a maintenance window. Owner: **main**. |
| 2. Cold boot / logon as him | **NOTRUN** | Named test: real reboot/logon as `LAPTOP-81P4B20O\Bharat` -> task auto-starts -> `/health ready` within seconds -> first extension request succeeds (no "busy") -> zero console windows. Cannot run: needs a reboot (forbidden here). Read-only: logon trigger for that user, `InteractiveToken`, action `...\scripts\start.ps1 -Managed -Port 3010`, `StartWhenAvailable=true`, `RestartCount=3/PT1M`, battery flags false, `ExecutionTimeLimit=PT0S`, `LastRunTime 11/23/2026 14:15:35`. Lifecycle shows only sanctioned restarts, no reboot. | Run the named test in a maintenance window. Owner: **main**. |
| 4. RAM step-down 512->384->256 | **RESOLVED Wave 3: keep 512MB** (256/384 OOM-proven; float16 RAM cut) | `backend/tweet_intelligence/db_owner.py:207` still hardcodes `memory_limit='512MB'`, `max_temp_directory_size='256MB'`; no HTTP/runtime route. Live 20:24Z: ceiling 488.2 MiB, pool 484.7-484.8/488.2 MiB (~99.3%), active run `run_20261123_202318_0c8d57`; disk 15,425,339,392 B (14.37 GB, ok); 0 OOM hits in `core.stderr.log`. Precondition met; not safe to step while a run is active (D-003, RAM last). | After soak reaches terminal: rehearse on a backup copy, edit `:207`, `scripts/restart.ps1`, step one level at a time with cold build + live search + backup + receipt/OOM check; keep smallest stable level. Owner: **main**. |

Nothing in this pass closed by inference: loops 1/2/4 stay not-run, and the read-only inspections above are labelled as inspection, not live proof. Supersedes the older 14.09 GB / `LastRunTime 1:26:16 AM` live values in §3/§7.

