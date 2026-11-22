# Work Area C - Core service, storage, config, ownership & startup (Project & Session Notes)

Owning file for Area C's live state and next actions. Definition: `work areas/C - core (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/CORE-*`, `docs/INDEX-OOM-EVIDENCE.txt`.
- **D-092 (2026-11-20):** full LLM model-routing / fallback-key / opencode-backlog spec lives in `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Core owns the provider config + `llm*.py` changes; quota 429 is NOT a hard gate — add fallback-key swap. Implementation pending counsel >9.4 + OF rows.

## 1. Project identity (area)

The invisible local service that owns the archive, applies his settings at startup, and answers the first request - the substrate every other area stands on.

## 2. Goals register (area)

**Explicit:** invisible startup; settings applied without him; archive intact; no attention; sole DuckDB owner; never restart a healthy Core (D-028/D-032); RAM last (D-003).
**Implicit:** "health" must mean ready to answer, not merely alive; any console window or prompt is a visible defect; heat/CPU on his office laptop is a defect; he will never diagnose a lock or a port.

## 3. Current state

- **PASS - sole owner, HTTP surface, managed startup, live LLM layer.** Derived work moved to startup; the opening request no longer answers "busy".
- **PASS - the first search after a start no longer pays the cold index build** (`07f4659`, live guard proof). Measured: 30.3 s end to end on the first search after a start (22 s of it the build) against the extension's 30 s abort - the first Library search after a restart answered with a timeout. The build now runs in a daemon thread at startup, gated on free memory (`GlobalMemoryStatusEx`, 1 GB floor) so it cannot take memory from an active drain; live during the drain the guard logged `Chunk index warm waiting: 0.87 GB free is below the 1.00 GB floor`. `tests.unit.test_index_warm` 5/5. The warm itself fires after the drain frees memory - verify then.
- **PASS - 512 MB ceiling + streaming backstop + eviction at 75%** (`455a625`, `a7ed8d5`): cold build completes, zero OOM warnings, pool ~238/488 MiB, `agent_loop_check` PASS, `segment_retrieval_check` PASS.
- **PASS - local-origin middleware, settings quarantine, blocking work off the event loop, heading/quote rendering, preflight native start** - all shipped from Claude's Oct-13 defect list.
- **FIXED - the whole Settings page could not be saved, and saving crashed it** (`6f48a34`, 2026-11-18, proven live on the installed extension). `short_tweet_batch` was capped at 100 in the UI while Core ships 150, so the form was invalid from first paint and `handleSave` returned at `reportValidity()`; the Save button looked enabled the whole time. With Save reachable, PUT returned the raw stored document instead of the merged one, dropping `llm.layers`, and the page crashed on `layers.topic_boxes`. Both fixed; GET and PUT now return byte-identical documents. See OF-181/OF-182.
- **NOTRUN - cold start and post-reboot behaviour judged as him** (first request succeeds, settings intact, nothing asks for attention); pinned-origin cold start; installed unattended/power behaviour.
- **PASS - data paths are cwd-independent** (`tests/unit/test_installation_paths.py`, 7/7 in 6.8 s, 2026-11-18): project root from `__file__`, archive selected by `config/installation.json`, relative pointer anchored to the installation, invalid/unavailable pointer raises instead of creating an empty archive, atomic pointer write that never modifies archive settings. Live install has no pointer, so `root/data` (the real archive) is in use.
- **PASS - native host START cannot spawn a second Core** (verified 2026-11-18 by inspection plus live scheduler state). `start.ps1 -Background` never spawns a server: it checks the port first, exits 0 when the listener is healthy *and* owns the selected archive, exits 1 with **no process started** when the port is occupied but unverified, and otherwise only calls `Start-ScheduledTask` when `$Task.State -ne 'Running'`. The live task `Tweet Intelligence Core` reports `MultipleInstances=IgnoreNew`, so a second trigger while an instance runs is discarded by Windows. The `-Managed` loop throws `Port is occupied after child exit; no duplicate Core was started.` if a child exits while something holds the port. The native host accepts only `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/` and only `{action:START}`. Residual: a duplicate *attempt* is possible in the sub-second window before a just-started instance registers as Running; the port bind contains it (the loser exits and the loop throws). Never observed.
- **FIXED - a healthy Core could be reported as a stranger on START.** `Test-CoreHealth` gave `/v1/diagnostics` a 1 s budget, but that endpoint measured **676-1688 ms** under the live LLM drain, so the check could answer "Port 3010 is in use, but a ready Tweet Intelligence owner of the selected archive was not verified" and exit 1 while Core was healthy - telling him startup had failed. Now 3 s per call with a 10 s bounded retry. Proof: a mock Core with a 1.5 s `/v1/diagnostics` - old check `healthy_core_verified=False` (1.35 s), new check `True` (2.12 s); live `start.ps1 -Background` 6/6 PASS before and 6/6 after, max 3.24 s against the native host's 20 s launcher budget, 0 parse errors.
- **FIXED - a sanctioned stop left Core down with nothing to bring it back, and the documented recipe said otherwise.** `stop.ps1` calls `Stop-ScheduledTask` for the startup task, so the managed launcher dies with it: the task ends `Ready` with `LastTaskResult 267014` (terminated by user) and **nothing restarts Core** until `Start-ScheduledTask`, logon or reboot. Observed 2026-11-18 19:44 EST: after a stop, 50 s of waiting produced no listener; the lifecycle log showed two further children launched and killed by the managed loop before it went with the task, and the second/third launches never reached uvicorn at all (no output in either log). The old recipe ("stop, wait ~55 s, the managed task relaunches Core") is therefore false, and following it looks exactly like an outage. New `scripts/restart.ps1` does stop -> `Start-ScheduledTask` -> bounded `/health` wait and prints the listening PID and task state. **Proven live: 12.2 s end to end, `[PASS] Core ready ... (PID 2320, task Running)`.** This is the restart path to use for every remaining sanctioned restart (post-drain provider restore, ceiling step-down, cold start).

## 4. Requirements, standards & constraints

**Hard requirements:** one owner; HTTP or a copy for every other reader; settings read-modify-write safe; absolute data paths; local-origin-only API; config applied before serving.
**All user standards**
- Sole DuckDB owner; never a second Core; never a direct production DB open (D-028).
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

1. **Cold start / post-reboot as him:** first request succeeds, settings applied, no attention; then pinned-origin cold start and installed unattended/power behaviour. This is also the only remaining way to prove START against an *absent* Core (OF-099) - it needs a sanctioned stop, so it waits until the backlog drain is clear.
2. **MCP sync path:** confirm no production caller blocks the event loop.
3. **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle; report numbers (with Areas E/F).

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
