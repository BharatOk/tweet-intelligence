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
7. Journal the run: run_id, `sources.x.items_count` before/after, count delta, committed cursor id, first/last seen ids, detector state, anomalies, AND the exhaustion-evidence fields: `saved`, `examined`, `hitOverlap` (bool), `overlapId`, cursor changed (bool), newest visible DOM post id vs newest `/v1/x/checkpoints` id, DOM mounted (bool), any challenge / rate-limit / 429 text (bool). Target 1323 -> 2323 via genuinely new followed-feed rows. NEVER scrape outside the followed feed to force the count.
8. At the END of the cycle set `currentRunId: null`, refresh `lastHeartbeatAt`, set `lastCycleFinishedAt` to now, `stateVersion` +1, and write the claim. Append a `cycle_finished` journal event. Then END YOUR TURN. The parent watchdog will queue the next cycle on its ~5 min task tick (D-071: no hour/day gaps; short operational cooldown only).

## D-072 DEDUP-DISABLE PROOF — ACTIVE until main agent stands it down (first cycle is the proof)

Bharat authorized (D-072) temporarily disabling the built-in overlap dedup so the content script keeps scrolling into OLDER followed-feed posts instead of stopping at the first already-captured post. Counsel cleared this as the only constraint-respecting lever (8/10; becomes >9.4 only after THIS live proof). It is REVERSIBLE and touches NO file and NO DB. Apply it on every cycle until the main agent tells you to stop:

At the START of the cycle, BEFORE "Run now":
- Using the SAME CDP connection you already use for the D-069 observer, attach to the installed extension's SERVICE WORKER target (extension id `abcckjflghfoiodbijgppbkfbojalidk`, target type `service_worker`).
- Enable CDP `Fetch` on that target with URL pattern `*://127.0.0.1:3010/v1/x/checkpoints*`.
- For each paused matching request, fulfill it IMMEDIATELY with HTTP 200, header `Content-Type: application/json`, body `{"ok":true,"data":{"checkpoints":[],"total":0}}`, then continue. NEVER let a request stay paused.
- This makes the worker's `knownCheckpointIds` empty (worker.ts:822), so the content script's `knownCheckpointSet` is empty (x.ts:1131) and it will NOT stop at the first already-captured post — it keeps scrolling into older followed-feed posts.
- If your tooling cannot attach to the service-worker target or cannot fulfill the intercepted request: DO NOT fabricate a result and DO NOT fake `hitOverlap=false`. Journal `proof_status=INTERCEPTION_UNAVAILABLE`, run the normal cycle unchanged, and end the turn. The main agent decides how to proceed.

Mandatory teardown — AT THE END of the cycle, even on error:
- Call `Fetch.disable` on that target and detach it. No CDP request may remain paused when your turn ends, or the extension's checkpoint fetch will hang. Verify a plain `GET http://127.0.0.1:3010/v1/x/checkpoints` from a normal context still returns the real 100 IDs (proves Core and the DB are untouched).

Proof fields to journal on THIS cycle (in addition to the normal step-7 fields):
`proof_status` (PROOF_OK / INTERCEPTION_UNAVAILABLE / ERROR), `interception_installed` (bool), `interception_torn_down` (bool), `hitOverlap` (expect false), `examined` (expect >1), `saved`, cursor before/after, `items_count` before/after, count of genuinely-new ids above 1376, `sourceEndObserved` (did scrolling reach the authored end of the followed feed?), `maxScrolls` reached, and any challenge/429 text.

INVARIANTS UNCHANGED: genuinely-new followed-feed ids only; re-scanning an already-captured id updates one row (upsert keyed on tweet_id) and cannot inflate the count; no fabricated/reclassified rows; no Core restart; no protected-file patch; no second DB writer; single browser stream; owned collector tab only; `x.com/home` untouched; D-069 detector live; one browser-use invocation at a time, timeout >= 900000 ms.

## D-073 TAB HYGIENE — ACTIVE every cycle (user directive: tabs reused or closed always, save RAM)

Reuse the owned X collector tab (x.com/notifications) and the single owned detail tab as today; NEVER close either, and NEVER touch x.com/home (Bharat's personal tab) or any user tab. The extension popup is the ONLY tab that must not accumulate. Counsel-cleared 9.6/10 2026-11-19.

Per cycle:
1. Open a FRESH popup tab: new_tab("chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/popup.html"). Do NOT reuse a stale popup (proved: stale popup returned a cached prior RUN_NOW callback and registered no run; reloading a popup URL can land on chrome-error://chromewebdata). Immediately record its exact targetId (new_tab() return / current_tab()).
2. Fire RUN_NOW from that popup as today. Run registration and monitoring are via Core HTTP (/v1/status, /v1/runs/{id}); the popup's own callback is NOT used for run id or monitoring.
3. GUARD BEFORE CLOSING: poll Core GET /v1/status until a NEW X run_id (not present before firing) appears in active_run/active_runs with status running or queued. Only after Core authoritatively shows the run registered may you close the popup. If within a short bounded wait no new run registers, DO NOT close: leave the popup open, journal popup_run_not_registered, and re-fire on another fresh popup.
4. At cycle end, after all popup interaction is complete and after the D-072 Fetch.disable + service-worker detach, close ONLY the popup targetId from step 1: call list_tabs(), re-verify that targetId's url is exactly chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/popup.html, then close_tab(targetId). If it is already gone, its url differs, or you are uncertain, leave it open (one extra tab is safer than closing a needed/user tab). Never close the collector tab, the detail tab, x.com/home, or any tab you did not create this cycle.
5. One browser-use invocation at a time, timeout >= 900000 ms; no new CDP connection, no "Allow" click, no daemon/Brave/Core restart, no protected-file patch.

INVARIANTS unchanged: 1323->2323 or honest exhaustion; single browser stream; owned collector tab only for capture; x.com/home untouched; D-069 detector live; no protected capture-file patch.

NEXT-CYCLE VERIFICATION (journal one line, field popup_hygiene): opened_tid=<targetId>, closed_tid=<targetId> (must MATCH), popup_tabs_before=<n>, popup_tabs_after=<n> (count list_tabs() entries whose url starts with chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/ and ends with /popup.html). Proof of no accumulation = closed_tid == opened_tid AND popup_tabs_after == popup_tabs_before; the pre-existing ~37 leftover tabs are intentionally left untouched and are not this cycle's leak.

## Exhaustion / completion (do not terminate yourself)
- If `items_count >= 2323` OR `newUniqueCount >= 1000`: set state status `COMPLETE`, write a final evidence report (run ids, count deltas, cursors, anomalies, detector status), and notify the main agent. The parent watchdog will then disable itself.
- D-071 supersedes the old time gate: 1000 STANDS and the target is NOT lowered. Drive cycles back-to-back on the ~5 min task tick (do not wait hours/days). Honest exhaustion is a valid terminal state. Maintain a zero-yield counter in state: a cycle counts as zero-yield ONLY if ALL of: `saved=0`, `examined=1`, `hitOverlap=true`, cursor unchanged, D-069 detector clean (0 candidates), DOM mounted, newest visible post id == newest checkpoint id, and NO challenge/rate-limit signal. Reset the counter to 0 immediately if any cycle yields `>0` new.
- At 6 consecutive clean zero-yield cycles: write an INTERIM EXHAUSTION REPORT to the journal with exact numbers (velocity, run ids, cursors, evidence fields) and notify the main agent — but DO NOT stop. At 12 consecutive clean zero-yield cycles: write a TERMINAL-EXHAUSTION-eligible report with the same evidence and notify the main agent. Only the main agent / Littlebird can decide to stop a quiet soak; the child never self-terminates.
