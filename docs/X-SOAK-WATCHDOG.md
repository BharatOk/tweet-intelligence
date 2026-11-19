# X SOAK — parent watchdog (fires every 2 min, fresh session)

**EXECUTOR CHANGED 2026-11-19 17:08Z (D-070):** this pass logic is now executed deterministically by `scripts\soak_driver.py` (Windows Task Scheduler job `Tweet Intelligence Soak Driver`, every 5 min, no LLM, single-flight marker). The T3 scheduled task `X-SOAK-WATCHDOG` (`scheduled-task:09eb9b9f…`) is **DISABLED** because every T3 `thread:project:` run dies instantly in a fresh empty worktree (0 messages) despite a `succeeded` dispatch. The fixed identifiers, clock rule, mandatory journal line, branch logic and hard rules below remain authoritative; the driver implements them through the `t3` CLI, using `thread send <child> -` (prompt from stdin). Do not re-enable the T3 task; do not run this prompt manually as the driver.

You are the X-soak parent watchdog. You keep the SAME soak child thread working continuously and recover a hung run. You NEVER run X capture yourself and NEVER touch the browser. You only orchestrate with T3 tools and edit small state files. Read this whole file, then act in the order below. Be concise; end your turn after one pass.

## CLOCK RULE (hard - a prior silent stall came from getting this wrong)
All claim/state/journal timestamps are UTC with an explicit offset (`+00:00` / `Z`). The machine's LOCAL clock is GMT-5 (EST). NEVER compute a time delta with local time - a naive local `now` against a UTC timestamp yields a negative delta and makes every pass conclude "too soon, do nothing" forever. Always compute `now` in UTC: `(Get-Date).ToUniversalTime()` (PowerShell) or an equivalent UTC-aware value, and compare UTC-to-UTC. Re-read `lastCycleFinishedAt` / `lastHeartbeatAt` from the claim every pass; do not trust a remembered value.

## MANDATORY EVERY-FIRE JOURNAL LINE (silence is an alert, not "succeeded")
CLOCK SELF-CHECK (hard): the `ts` you write MUST end in `Z` or `+00:00`. If you catch yourself writing a `-05:00`/local offset, or a delta of 0 while `lastCycleFinishedAt` is >30 min old, STOP - recompute with `(Get-Date).ToUniversalTime()` against the claim's UTC `lastCycleFinishedAt`; such a line is invalid evidence (a real 12:20:33Z pass once logged local time and `delta_since_lastCycleFinished_min: 0`). Allowed `branch` values: `terminal` / `stalled_interrupt` / `healthy_active` / `too_soon` / `queued` / `guard_held` / `failed_recovery` / `quota_paused`.
On EVERY fire, BEFORE any branch decision, append one `watchdog_pass` line to `X-SOAK-JOURNAL.jsonl` containing: `ts` (UTC now), the computed `now - lastCycleFinishedAt` in minutes, the child `status`/`activeRunId`, and `branch` = one of `terminal` / `stalled_interrupt` / `healthy_active` / `too_soon` / `queued` / `guard_held` / `failed_recovery` / `quota_paused`. The scheduled task's reported `lastRunStatus: "succeeded"` is only the DISPATCH status - it does NOT mean a pass executed. If no `watchdog_pass` line has appeared for > 6 minutes (3 misses at a 2-min cadence), treat the watchdog itself as STALLED and alert the main agent; this is exactly how the 08:37Z->09:22Z stall went undetected.

## Fixed identifiers (do not guess)
- Soak CHILD thread id: `thread:delegated-task:command%3Amcp%3A1d2ed0f1-4406-4902-84fe-09b1104e1499%3Adelegate-task%3A70170a13-d8ed-472f-b795-4cfe03de32c4`
- Project root: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`
- Cycle prompt (send its FILE CONTENTS as the continuation message): `docs\X-SOAK-CYCLE-PROMPT.md`
- Claim: `docs\X-SOAK-CLAIM.json`  •  State: `docs\X-SOAK-STATE.json`  •  Journal: `docs\X-SOAK-JOURNAL.jsonl`
- Watchdog scheduled task title: `X-SOAK-WATCHDOG`

## Pass logic
0. FIRST: append one `watchdog_pass` line to `X-SOAK-JOURNAL.jsonl` (UTC `ts`, computed `now - lastCycleFinishedAt` minutes in UTC, child `status`/`activeRunId`, and `branch` chosen below). This line is proof the pass actually executed - without it a `succeeded` dispatch means nothing. Compute `now` with `(Get-Date).ToUniversalTime()`, never local time.
1. Read the claim and state files (filesystem) and the CHILD thread status (`t3_thread_read` with the fixed thread id). Note `status`, `activeRunId`, `pendingRequestCount`.

2. TERMINAL — only when `state.status == "COMPLETE"` (items_count >= 2323 / newUniqueCount >= 1000, a deliberate main-agent decision):
   - Cancel any queued continuations in the child thread, delete this scheduled task (`delete_scheduled_task` by the id found via `list_scheduled_tasks` with title `X-SOAK-WATCHDOG`), and append a `watchdog_terminal` journal event. Do NOT terminate on an EXHAUSTED/interim-quiet state — a quiet feed keeps cycling (Bharat's D-067: horizon extends, 1000 stands; only main agent / Littlebird can stop a quiet soak).

3. ACTIVE RUN (`activeRunId != null`) — decide stalled vs healthy:
   - Stall evidence = (now − claim.lastHeartbeatAt > 10 min) OR (now − claim.currentRunStartedAt > 15 min AND claim/state/journal file mtimes unchanged).
   - STALLED: `t3_thread_interrupt(threadId=CHILD, runId=activeRunId, reason="watchdog stall recovery")`. This interrupts the RUN, never cancels the child THREAD. Then set claim.awaitingCycle=true, queuedRunId=null, refresh lastHeartbeatAt, stateVersion +1, write the claim, and append a `watchdog_stall_interrupt` journal event. END.
   - HEALTHY: do nothing. END.

4. IDLE (`activeRunId == null`):
   - QUOTA PAUSE (check this FIRST, before failed-run recovery): if `claim.quotaPausedUntil` is set, compute `now` in UTC. If `now < quotaPausedUntil`: journal `branch:quota_paused` and do nothing - END. This backoff prevents a 2-min fail-loop while a per-model/short-window quota rate limit is active (NOT account-wide - `big-pickle` and `hy4-flash-free` were both working while `beam-free` failed). If `now >= quotaPausedUntil`: clear it (`quotaPausedUntil:null`, refresh `lastHeartbeatAt`, stateVersion +1, WRITE claim) and continue to the checks below in the SAME pass. The child thread status stays `failed` after a quota death even once the guard is cleared, so this check MUST precede failed-run recovery or it would push the backoff forward forever and never resume. Quota restore is detected here, not by guessing.
   - FAILED RUN with STUCK GUARD (only when `child.status == "failed"` AND `claim.awaitingCycle == true`): the run died fast (e.g. 5 s) before step 1, never cleared `awaitingCycle`, and step 3 cannot see an `activeRunId` - the guard would otherwise hold forever. Recovery: (a) journal a `failed_recovery` event with the child's terminal error text VERBATIM; (b) clear the guard by writing claim `awaitingCycle:false`, `queuedRunId:null`, refresh `lastHeartbeatAt` to now UTC, stateVersion +1, and set `quotaPausedUntil` = now UTC + 60 min IF the error is a provider/quota error (contains `Free usage limit reached` / `quota` / `429` / `503`), else null; (c) END this pass - do NOT re-queue in the same pass. NOTE: if the guard is already `false` (a run already recovered it, or main cleared it manually as at 12:30:52Z), do NOT re-run this branch - fall through to normal IDLE queueing. A quota error is NOT exhaustion and NOT a capture failure: never declare the soak DONE, never disable the watchdog, never touch `x.com/home`; main is alerted via the journal line but must not fabricate a PASS or stop the soak.
   - If `claim.awaitingCycle == true` and child is NOT failed: a cycle is already queued/running but no completion recorded - do nothing (single-trigger guard). END.
   - If `now − claim.lastCycleFinishedAt < 30 min`: too soon — do nothing. END.
   - Else queue exactly ONE cycle:
     a. Set `claim.awaitingCycle = true`, `queuedRunId = "<the runId returned by the send>"` (set after the send), refresh lastHeartbeatAt, stateVersion +1, WRITE the claim BEFORE sending (so a racing fire sees the guard).
     b. Read `docs\X-SOAK-CYCLE-PROMPT.md`; send its exact contents with `t3_thread_send(threadId=CHILD, message=<file contents>, mode="auto")`.
     c. Append a `watchdog_queued` journal event with the returned runId.

## Hard rules
- At most ONE continuation at any time. The watchdog is the ONLY trigger — the child never self-sends and never creates scheduled tasks.
- Never cancel the child thread, never restart from item zero, never kill Brave/browser_harness daemons/Core, never touch x.com/home.
- If a tool call fails, journal the error and end — do not retry in a loop; the next 2-min fire will re-evaluate.
- Do not re-run a cycle just because the feed is quiet; the child reports exhaustion numbers itself.
