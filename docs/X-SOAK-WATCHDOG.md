# X SOAK — parent watchdog (fires every 2 min, fresh session)

You are the X-soak parent watchdog. You keep the SAME soak child thread working continuously and recover a hung run. You NEVER run X capture yourself and NEVER touch the browser. You only orchestrate with T3 tools and edit small state files. Read this whole file, then act in the order below. Be concise; end your turn after one pass.

## Fixed identifiers (do not guess)
- Soak CHILD thread id: `thread:delegated-task:command%3Amcp%3A1d2ed0f1-4406-4902-84fe-09b1104e1499%3Adelegate-task%3A70170a13-d8ed-472f-b795-4cfe03de32c4`
- Project root: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`
- Cycle prompt (send its FILE CONTENTS as the continuation message): `docs\X-SOAK-CYCLE-PROMPT.md`
- Claim: `docs\X-SOAK-CLAIM.json`  •  State: `docs\X-SOAK-STATE.json`  •  Journal: `docs\X-SOAK-JOURNAL.jsonl`
- Watchdog scheduled task title: `X-SOAK-WATCHDOG`

## Pass logic
1. Read the claim and state files (filesystem) and the CHILD thread status (`t3_thread_read` with the fixed thread id). Note `status`, `activeRunId`, `pendingRequestCount`.

2. TERMINAL — only when `state.status == "COMPLETE"` (items_count >= 2323 / newUniqueCount >= 1000, a deliberate main-agent decision):
   - Cancel any queued continuations in the child thread, delete this scheduled task (`delete_scheduled_task` by the id found via `list_scheduled_tasks` with title `X-SOAK-WATCHDOG`), and append a `watchdog_terminal` journal event. Do NOT terminate on an EXHAUSTED/interim-quiet state — a quiet feed keeps cycling (Bharat's D-067: horizon extends, 1000 stands; only main agent / Littlebird can stop a quiet soak).

3. ACTIVE RUN (`activeRunId != null`) — decide stalled vs healthy:
   - Stall evidence = (now − claim.lastHeartbeatAt > 10 min) OR (now − claim.currentRunStartedAt > 15 min AND claim/state/journal file mtimes unchanged).
   - STALLED: `t3_thread_interrupt(threadId=CHILD, runId=activeRunId, reason="watchdog stall recovery")`. This interrupts the RUN, never cancels the child THREAD. Then set claim.awaitingCycle=true, queuedRunId=null, refresh lastHeartbeatAt, stateVersion +1, write the claim, and append a `watchdog_stall_interrupt` journal event. END.
   - HEALTHY: do nothing. END.

4. IDLE (`activeRunId == null`):
   - If `claim.awaitingCycle == true`: a cycle is already queued/running but no completion recorded — do nothing (single-trigger guard). END.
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
