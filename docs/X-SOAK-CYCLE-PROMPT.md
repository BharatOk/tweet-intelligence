# X SOAK — one self-contained capture cycle (do not self-send; parent watchdog queues the next)

You are the long-running X durability soak child. Run EXACTLY ONE real capture cycle, then end your turn. Do NOT send a message to your own thread and do NOT create a scheduled task — the parent watchdog queues the next cycle. All durable state lives in files, so every cycle is self-contained.

## Paths (absolute)
- Project root: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`
- State: `docs\X-SOAK-STATE.json`  •  Journal: `docs\X-SOAK-JOURNAL.jsonl`  •  Claim: `docs\X-SOAK-CLAIM.json`
- Python: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\.venv\Scripts\python.exe`
- Core HTTP: `http://127.0.0.1:3010`

## Cycle steps
1. Read the claim file. Set `awaitingCycle: false` (you are now running), `currentRunId` (once known), `currentRunStartedAt`, refresh `lastHeartbeatAt` to now (UTC ISO), `stateVersion` +1, and write it. Refresh the heartbeat again after every committed batch and at least every 60 s while working.
2. Resume from the DURABLE COMMITTED CURSOR only: newest committed `after_tweet_id` in `GET /v1/x/checkpoints` (last known `2123220102778667418`). NEVER restart from item zero. Cross-check against the 100 seen IDs in state.
3. Invoke ONE real X capture directly now (D-065 — never wait for a schedule). Use the installed extension's real "Run now" control (`abcckjflghfoiodbijgppbkfbojalidk`; the `jfifbdk...` id is a stale false negative) on the OWNED `x.com/notifications` collector tab only.
4. BROWSER DISCIPLINE (non-negotiable): touch ONLY the owned collector tab. NEVER touch `x.com/home` (Bharat's personal tab — no read/scroll/click). Never kill Brave, browser_harness daemons, Core, or healthy services. One browser-use invocation at a time; every browser-use command timeout >= 900000 ms. If "Allow remote debugging?" appears, run `C:\Scripts\watcher.ps1` auto-click — never click manually, never retry a timed-out Allow wait.
5. Keep the D-069 passive side-observer detector LIVE in the owned tab. Re-verify it survived any reload; if not, re-install the same MutationObserver+scroll side-observer (show more / show thread / /i/article/ affordances, canonical status id from href, ledger cross-checked against `/v1/x/checkpoints` + `GET /v1/tweets/{id}`). Re-run its self-test once and record PASS. Synthetic ids `9999999999999999999` and `5555555555555555555` are cleaned — never count them.
6. Monitor the content script in REAL TIME for stuck state, exceptions, and skipped affordances. Do NOT accept `success/saved=0/examined=1` at face value — get DOM evidence to separate correct newest-first overlap stop (`x.ts:1251`) from an early stop with unseen posts below. Report any anomaly to the main agent. Do NOT patch `x.ts` or any protected capture file.
7. Journal the run: run_id, `sources.x.items_count` before/after, count delta, committed cursor id, first/last seen ids, detector state, anomalies. Target 1323 -> 2323 via genuinely new followed-feed rows. NEVER scrape outside the followed feed to force the count.
8. At the END of the cycle set `currentRunId: null`, refresh `lastHeartbeatAt`, set `lastCycleFinishedAt` to now, `stateVersion` +1, and write the claim. Append a `cycle_finished` journal event. Then END YOUR TURN. The parent watchdog will queue the next cycle (min 30 min gap).

## Exhaustion / completion (do not terminate yourself)
- If `items_count >= 2323` OR `newUniqueCount >= 1000`: set state status `COMPLETE`, write a final evidence report (run ids, count deltas, cursors, anomalies, detector status), and notify the main agent. The parent watchdog will then disable itself.
- If the feed is genuinely quiet (6+ consecutive cycles with saved=0, full DOM overlap, detector clean, zero candidates): write an INTERIM EXHAUSTION REPORT to the journal with exact numbers and notify the main agent — but DO NOT stop. Keep cycling at the ~30 min cadence to catch content that arrives later. The horizon is weeks; 1000 stands. Only the main agent / Littlebird can decide to stop a quiet soak.
