# D-067 soak evidence pack — live assembly

Purpose: Littlebird's D-067 DONE condition requires an **evidence pack** — run IDs, count deltas, cursor IDs, anomaly inventory, journal path — and states "green flags alone count for nothing." This file is that pack, assembled from the authoritative journal. It is a **living document, updated in place**; this is NOT a DONE claim. The only DONE/2323 or honest-exhaustion declaration belongs to the SAME soak child; main never declares it and never steers the child to fake it.

**Status: IN PROGRESS — 1413 items (+90 of the needed +1000 toward 2323).** Last updated 2026-11-19 ~21:49Z. Counts are journal-authoritative and drift each cycle. **ordinals 38-44 = 7 `tooling-blocked` cycles at temp-X detail-tab load (no data loss; new AND captured ids -> tooling, not dedup). ord 45 = FIRST YIELD (`run_20261119_210633_daa10b`, saved 8/updated 391/examined 399, hitOverlap=false, +7 net, ended on 30-online-min cap — honest deep-scroll time stop, not a crash). Cursor `2123503156453859538` -> `2123522705261736333`.** **D-073 tab mandate MET at ord 45: START swept 18 owned popups -> popup_tabs_after=0 (commit 754176a).** **Tab-absence after ord 45 RESOLVED (Bharat ~21:4xZ): he closed the x.com tabs himself incl. x.com/home; Browser Use reassigns tab ids each cycle — expected, not a defect/restart; nothing to restore; continue (D-071). Cycle prompt corrected, commit `776b41a`.** **Littlebird goal ruling 21:00Z (D-041): blockage NEVER exhaustion; blocked cycles count toward NEITHER yield NOR exhaustion; 5-condition honest-exhaustion standard adopted; unfixable blockage -> distinct "soak HELD" report to Bharat. Unblock experiment = ACTIVE FRONT TASK. Never fabricate/stop; 1000 stands.**

## Authoritative sources

- Journal: `docs/X-SOAK-JOURNAL.jsonl` — **authoritative**. 103 rows, strict-JSONL parse clean (verified 20:39Z: 0 bad bytes). Read with `utf-8-sig`; always strict-parse before treating as evidence (a single bad byte once made the whole file fail).
- Claim: `docs/X-SOAK-CLAIM.json` — single-flight queue guard; v92 at 20:38Z, awaiting=false, ordinal 39 queued/dispatched.
- State: `docs/X-SOAK-STATE.json` — `items_count_now 1405`, `new_unique_count 82`, `committed_cursor 2123503156453859538`, `zero_yield_count 0` (consistent with journal as of 20:35Z).

## Volume / count deltas (journal `new_unique_count`, cumulative net)

Baseline **1323** → current **1405** = **+82 net new**; target **2323** (needs +918 more). `new_unique_count` is cumulative, not per-run.

| ts (Z) | run id | cumulative new | note |
|---|---|---|---|
| 08:37 | `run_20261119_083655_de3658` | 0 | correct dedup |
| 09:24 | `run_20261119_092304_f5ab12` | 3 | first real content; items 1323→1326 |
| 09:34–11:45 | 5 runs (…fc69a0, …80777c, …22cd9c, coalesced, …e1da0c) | 3 | quiet feed, correct dedup |
| 16:38 | `run_20261119_163435_66fffa` | 41 | big step-up |
| 17:10 | `run_20261119_170900_47c1c0` | 48 | |
| 17:46 | `run_20261119_174522_dba42c` | 48 | |
| 18:20 | `run_20261119_181905_a57b60` | 49 | |
| 18:35 | `run_20261119_183420_c32881` | 50 | |
| 18:40–19:04 | 4 runs (…d33988, …d43c78, …84c0f7, …4fd612) | 50 | clean zero-yields (ordinals 24–27) |
| 19:04 | `run_20261119_190352_f8bdd9` | 52 | yield resumed, zero_yield reset |
| 19:09–19:19 | 3 runs (…ce0397, …f8a725, …af39fe) | 52 | |
| 19:24–19:44 | 4 runs (…549355, …3e77af, …b8ff11, …2d2ac8, …e9a071) | 53 | |
| 20:18 | `run_20261119_195127_4ecf7d` | **82** | ordinal 37: D-072 dedup-disable proof; 35 new + 298 upserts (167 examined), items 1376→1405 |
| 20:36 | `run_20261119_203418_d705eb` | 82 | ordinal 38: D-073 proof OK; run failed early on collector-tab load (0 saved), no data loss |
| 20:41 | `run_20261119_203909_f7e027` | 82 | ordinal 39: D-073 proof OK; D-072 SW-target absent (no interception); failed early on detail-dispatch wait_for_load (0 saved/1 failed), no data loss |
| 20:46 | `run_20261119_204400_c4a890` | 82 | ordinal 40: D-072 SW absent; failed on same detail-dispatch post (0 saved/1 failed), no data loss; child escalated "deterministic hard blocker" |
| 20:51 | `run_20261119_204935_32ec26` | 82 | ordinal 41: DECISIVE — D-072 PROOF_OK (child found popup-first wakes cold SW, dedup OFF) yet detail dispatch fails on a DIFFERENT new post `2123518984201121857` (0 saved/1 failed), no data loss -> blocker is detail dispatch, not dedup/stuck-post/exhaustion |
| 20:55 | `run_20261119_205351_9bc83e` | 82 | ordinal 42: SW-wake PROOF_OK (PING->SW seen 33ms->intercept installed), `detail_abort_persists_with_interception=true`; 5th consecutive detail-load failure on new post `...121857`, 0 saved/1 failed, no data loss -> blocker definitively detail-tab tooling |
| 20:58 | `run_20261119_205829_ea4649` | 82 | ordinal 43: 6th detail-load failure, now on a CAPTURED post `2123418727710347668` (`in_checkpoints=true`) -> pure tooling failure independent of dedup/new-vs-captured; D-072/D-073 PROOF_OK, 0 saved/1 failed, no data loss |
| 21:03 | `run_20261119_210327_776d83` | 82 | ordinal 44: 7th detail-load failure, new post `...644449`; 18->18 (old prompt); 0 saved/1 failed, no data loss |
| 21:06 | `run_20261119_210633_daa10b` | 89 | ordinal 45: FIRST YIELD — saved 8/updated 391/examined 399, hitOverlap=false, +7 net; cursor advanced to `2123522705261736333`; ended on 30-online-min cap (honest deep-scroll stop); D-073 cleanup SUCCESS (18 owned popups swept, popup_tabs_after=0); child then flagged absent x.com tabs as critical — RESOLVED by Bharat: he closed them himself, ids change each cycle, not a defect |
| 21:44 | `run_20261119_214406_cb4e74` | 89 | ordinal 46: OLD prompt; 8th detail-load failure (popup count 0 yet failed -> ord 45 success was X-side flakiness, NOT cleanup); no data loss |
| 21:49 | `run_20261119_214902_1ccf21` | 90 | ordinal 47: FIRST CORRECTED-PROMPT cycle — clean YIELD saved 1/updated 313/examined 153, hitOverlap=false, +1 net; step-0 tab inventory benign, D-069 RE-ESTABLISHED on worker-created tab (self-test PASS), no re-flag/restore; ended on retryable detail-nav timeout after progress, no data loss |
| 22:19 | `run_20261119_221909_ff805f` | 90 | ordinal 48: `tooling-blocked` — detail tab never loaded, 0 saved/0 examined, no data loss, cursor unchanged. D-072 PROOF_OK, D-073 popup 0->0. D-069 re-establishment HONEST MISS (`detector.js` injection timed out, tab mid-navigation; retry found worker had removed it) — no fabricated PASS. Shows detector re-attach is intermittent, not guaranteed |
| 22:24 | `run_20261119_222416_072ba0` | 90 | ordinal 49: `tooling-blocked` — detail `wait_for_load` timeout on GENUINELY-NEW post `2123542541257572775` (`in_checkpoints=false`), interception installed yet aborted (`detail_abort_persists_with_interception=true`) -> confirms tooling, not dedup. 0 saved/1 failed/1 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0. D-069 re-established=true (found on focused retry at `x.com/i/timeline`, self-test PASS) |
| 22:29 | `run_20261119_222917_4a74e1` | 90 | ordinal 50: `tooling-blocked` — detail `wait_for_load` timeout on the SAME post `2123542541257572775` as ord 49 (`in_checkpoints=false`); recurring stuck-post signal, not pure random flakiness. 0 saved/1 failed/1 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=true on retry, self-test PASS |
| 22:33 | `run_20261119_223358_0c4544` | 90 | ordinal 51: `tooling-blocked` — detail tab never loaded, 0 saved/0 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0. D-069 re-established=false (honest miss: collector found at `x.com/notifications` readyState=complete but `detector.js` eval timed out; tab vanished on retry) |
| 22:40 | `run_20261119_224041_688f7a` | 90 | ordinal 52: `tooling-blocked` - detail `wait_for_load` timeout on SAME new post `2123542541257572775` (3rd recurrence, ords 49/50/52); reproducible tooling on a specific post, not random flakiness. 0 saved/1 failed/1 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=true first attempt (self-test PASS) |
| 22:48 | `run_20261119_224856_b94518` | 90 | ordinal 53: `tooling-blocked` - detail `wait_for_load` timeout on SAME post `2123542541257572775` (4th recurrence); id is NEWEST feed top and NEWER than cursor, so each dedup-off run hits it first and aborts before any save. 0 saved/1 failed/1 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=true (readyState interactive->complete, self-test PASS) |
| 22:54 | `run_20261119_225400_9d790c` | 90 | ordinal 54: `tooling-blocked` at TAB-LOAD stage (before detail dispatch) - "temporary X tab did not finish loading within its online-time budget"; 0 saved/0 failed/0 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=false (honest miss: collector found exact url, readyState=complete, but detector.js eval timed out; host gone on retry) |
| 22:59 | `run_20261119_225859_f8ba28` | 90 | ordinal 55: `tooling-blocked` at TAB-LOAD stage (before detail dispatch), 0 saved/0 failed/0 examined, no data loss; one transient Core HTTP request-abort during polling, self-recovered. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=false (honest miss: detector.js eval timed out, host gone on retry) |
| 23:08 | `run_20261119_230507_7191b8` | 90 | ordinal 56: `tooling-blocked` at TAB-LOAD stage (before detail dispatch), 0 saved/0 failed/0 examined, no data loss. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=false (no collector tab in initial window; run finished before retry). **LOAD-DIAG DONE (Littlebird Step 0, one-time, done-flag set): poison post `2123542541257572775` permalink reached `readyState=complete` at 77716ms (~77.7s), challenge=false -> page DOES load but far beyond the 30s detail budget; timeout-bump path NOT refuted, ~2x worst-case ~155s available. Main/Littlebird decide on protected worker.ts change; child patches nothing.** |
| 23:16 | `run_20261119_231633_0c72c7` | 90 | ordinal 57: `tooling-blocked` at TAB-LOAD stage (before detail dispatch), 0 saved/0 failed/0 examined, no data loss. Core error = `MANUAL_RUN_FAILED` generic "temporary X tab did not finish loading within its online-time budget", NO stage/item_id -> MAIN collector-tab 60s class (`worker.ts:896`), same as ords 54/56. D-072 PROOF_OK, D-073 popup 0->0, D-069 re-established=false (collector at exact URL but readyState=None, host gone on retry). One-time load-diag guard held (`LOAD_DIAG_SKIP already_done`) - no re-probe. |
| 23:26 | `run_20261119_232455_f1a343` | 90 | ordinal 58: `tooling-blocked` at DETAIL dispatch (0 saved/1 failed/1 examined, no data loss). Core `X_CAPTURE_FAILED`, stage `wait_for_load`, item `2123505368357564449` -> DETAIL 30s class. Collector DID load this cycle (D-069 detector re-established PASS, self-test PASS). **MAIN-TAB LOAD-DIAG DONE (Littlebird Step 0 corrected, one-time, done-flag): `x.com/notifications` interactive 31526ms, complete 35918ms (~36s), challenge=false, online=true, hidden -> main tab completes BELOW its 60s online budget as a wall-clock proxy. Trimmed patch scope under fresh counsel re-verification before any protected change.** |
| 23:33 | `run_20261119_233353_9741a8` | 90 | ordinal 59: `tooling-blocked` at TAB-LOAD stage (before detail dispatch), 0 saved/0 failed/0 examined, no data loss. MAIN collector-tab 60s class (bare tab-load error, no stage/item), NOT touched by the detail-only patch. Both one-time diag guards skipped cleanly (`LOAD_DIAG_SKIP`, `MAIN_TAB_LOAD_DIAG_SKIP already_done`). D-072 PROOF_OK (SW 77ms), D-073 popup 0->0, D-069 re-established=false (no collector tab in initial window or focused retry; honest). Transient Core `/v1/runs` fetch with no `data` field self-recovered. |
| 23:40 | `run_20261119_234007_95cc5b` | 90 | ordinal 60: Core `success` but `0 saved / 1 examined`, UNVERIFIED anomaly - no errors, `stop_reason=null`; D-069 not installed and the reload fired mid-run, so hitOverlap / DOM-mounted / newest-visible-id could not be verified -> NOT a clean zero-yield (zero_yield stays 0), no data loss. D-072 PROOF_OK (SW 33ms), D-073 popup 0->0. **ONE-TIME EXTENSION RELOAD DONE (23:40:20Z journal `extension_reload`): `chrome.runtime.reload()` eval OK from a fresh owned popup, `reload_called=true, worker_budget_ms=180000`, STATE `extension_reload_done=true`; popups still 0->0, no daemon/Brave/Core killed, no protected patch. Ord 61 = first live validation of the patched 180s detail budget.** |

## Cycle-class taxonomy (Littlebird ruling 21:00Z — permanent evidence format)

Every cycle is labeled **`yielded`** (feed examined, D-069 clean, items saved), **`examined-zero-yield`** (feed examined, only already-captured posts, D-071 clean), or **`tooling-blocked`** (failed before examination — e.g. the current detail-load failures). **Blocked cycles count toward NEITHER yield NOR exhaustion math** — a cycle that never examined the feed proves nothing about feed state. Ordinals 38-44's 7 detail-load failures are `tooling-blocked`; they are additionally **resume-integrity evidence** (cursor unchanged, no data loss, detectors live). Ordinal 46 is `tooling-blocked` (8th detail-load failure). Ordinals 45 and 47 are **`yielded`** (ord 45: 399 rows/8 new; ord 47: 153 rows/1 new, both hitOverlap=false). Ordinals 48/51/54/55/56 are `tooling-blocked` (detail/tab never loaded), 49/50/52/53 `tooling-blocked` on a specific new post `2123542541257572775` (4x recurrence - newest feed top, newer than cursor, so every dedup-off run hits it first). Ord 47 is the first cycle on the corrected prompt (commit `776b41a`) and proves the tab-health self-healing fix: benign step-0 inventory, no re-flagging; D-069 re-attach on the worker-created tab is timing-sensitive (PASS 47/49/50/52/53, miss 48/51/54/55/56, retry-recoverable). Ordinals 48-60 = 13 cycles with no new items (49-59 `tooling-blocked`, 60 `success`/unverified), no data loss - resume-integrity evidence, NOT exhaustion (feed productive). Patch note: ord 60's reload fires at cycle end; ord 61 onward run the patched 180s detail budget (main 60s untouched). Ord 58 = DETAIL 30s class (collector loaded, D-069 PASS). New datum: main-tab proxy completes at ~36s (< 60s budget), so child proposed detail-only patch; main challenges that ords 54-57 failed at the real main-tab path (0 examined) and a single fast owned-tab sample cannot prove that path never exceeds 60s - patch scope under fresh counsel re-verification (see §8d/Area A). Ord 56 load-diagnostic (Littlebird Step 0) measured 77716ms to `readyState=complete`, challenge=false -> the blocker is a load-duration/tooling issue, not dedup/exhaustion. **TWO DISTINCT FAILURE CLASSES share the same error text (emitted by `waitForTabComplete`, `worker.ts:253-292`): (1) MAIN collector-tab 60s load at `worker.ts:896` - Core shows bare `MANUAL_RUN_FAILED`, 0 counts, no stage/item_id (ords 54/55/56/57, 0 examined); (2) DETAIL-tab 30s load at `worker.ts:1675/1710/1734` - Core shows `X_CAPTURE_FAILED` with `stage=wait_for_load` + item_id (ords 39-46/49/50/52/53). The ACTIVE blocker (ords 54-57) is class 1, so a detail-only timeout patch would NOT clear it; the 77.7s diagnostic measured a DETAIL permalink, not the main collector tab Littlebird's Step 0 asked about - patch scope is under fresh counsel verification before any protected change.** Honest exhaustion requires the 5-condition standard in `work areas\A - X capture (notes).md` §8d.

Feed is productive (~40–80 new/day by archive by-day counts); counsel 2026-11-19 (8.5/10, hash-out pending, below the 9.4 implement bar) says there is **no deep older backlog** (ordinal 37's 35 new vs 298 upserts means the examined window was ~79% already captured) — so +918 is a ~3–5 week **organic accrual**, not a one-time backlog drain. Count STANDS; horizon extends over weeks; only the child may declare exhaustion.

## Cursor chain / resume integrity (D-067 condition 2 — "the actual durability claim")

- Checkpoint newest id advanced through `2123497444692660302` → **`2123503156453859538`** (ordinal 37, 20:18Z) — a real tweet id, not item zero. Ordinal 38 (failed early) left it unchanged.
- Zero item-zero restarts in the journal. Every interruption resumed from the committed `after_tweet_id` / durable seen-ID checkpoint.
- Plain "Run now" passes no resume (`worker.ts:1335-1338`), so each dedup-off cycle re-scans the top window; this is a tooling-window limit, NOT source-end exhaustion. `RUN_NOW {retry:true}` continuation exists but was not adopted (counsel 8.5, hash-out pending).

## D-069 no-silent-affordance-skip (condition 3)

- Detector installed 02:05Z in the owned X tab: passive MutationObserver + scroll listener, canonical status id from href, detects `show more` / `show thread` / `/i/article` affordances.
- Self-test PASS 02:10Z (synthetic card flagged, non-affordance not flagged); synthetic nodes removed 02:20Z, verified absent. Fault injection is a COMPLEMENT, never evidence on its own; no synthetic DOM counts as a real capture.
- Every real cycle since: "D-069 detector live, 0 candidates." No silent skip observed on the active feed (ordinals 37/38 confirmed live/0).

## D-072 dedup-disable / D-073 tab hygiene (temporary soak levers)

- **D-072** (user-directed, temporary): CDP `Fetch.enable` on the extension service-worker target fulfils `/v1/x/checkpoints` empty so the content script scrolls OLDER followed-feed posts; `Fetch.disable`+detach in `finally` each cycle. PROOF_OK ordinals 37 & 38; Core still returns 100 real checkpoints (DB untouched). Stays ACTIVE until stood down.
- **D-073** (user-directed, permanent for future browser work): fresh popup each cycle, confirm run registered via Core HTTP, close ONLY that popup by exact targetId after URL re-verify; reuse detail + collector tabs; never touch `x.com/home`. Counsel-cleared 9.6/10; **VERIFIED in production ordinal 38** (`opened_tid == closed_tid`, popup tabs 18→18, no accumulation).

## Anomaly inventory

| ts (Z) | event | disposition |
|---|---|---|
| 01:36 | stale extension id `jfifbdk…` → false "not installed" | correct id `abcckjflghfoiodbijgppbkfbojalidk` (counsel 9.5) |
| 01:46–01:47 | 4× zero-save runs | adjudicated CORRECT dedup (newest-first overlap stop `x.ts:1251`), counsel 9/10 + Littlebird; no protected patch |
| 02:15 | 8 old notification-feed ids (all 404) | legitimately outside followed-feed traversal, NOT D-069; explicit marked gap |
| 07:16 | ~67 min idle | main-agent housekeeping, not a capture failure, not item-zero restart |
| 11:12 | coalesced run | watchdog send coalesced into prior completed run; cursor still advanced |
| 12:16 | child run FAILED | `beam-free` hit terminal free-usage limit, died before step 1; guard held → recovered via guard-first design |
| ~19:51–20:18 | ordinal 37 | run marked FAILED at finish on retryable detail-nav timeout (@paulg thread member) AFTER 35 saves / 298 upserts / 0 failed saves — no data loss; D-069 clean |
| 20:23–20:28 | driver STALL | soak driver `json.loads(None)` (cp1252 decode of UTF-8 `t3 --json`) every tick; fixed `encoding="utf-8", errors="replace"` (commit `526594a`, counsel 9.5); unstalled 20:32Z |
| 20:36 | ordinal 38 | run FAILED early (~60s) `MANUAL_RUN_FAILED` "temporary X tab did not finish loading within its online-time budget" (retryable=false), 0 saved/processed, no data loss; not a clean zero-yield (examined=0) so zero_yield_count stays 0. Counsel 8/10: this was the FRESH COLLECTOR tab's initial x.com load (60s budget `worker.ts:896`), NOT the parked detail tab (red herring). |
| 20:41 | ordinal 39 | run FAILED early (~80s) `DETAIL_MESSAGE_FAILED/detail_dispatch_failed` at wait_for_load (@cbwritescopy status), 0 saved/1 failed/1 examined, no data loss; not a clean zero-yield so zero_yield_count stays 0. **D-072 INTERCEPTION_UNAVAILABLE: MV3 service-worker target absent at cycle start → dedup not disabled → normal overlap-stop cycle.** 3rd consecutive failed run → counsel reopened (cold-SW wake/re-attach via cycle prompt under investigation). NOT exhaustion (feed productive). |

Journal schema note: watchdog telemetry lines use inconsistent delta keys; cycle lines carry the volume/cursor facts.

## Watchdog / driver health (carrier, not DONE evidence)

Deterministic Windows Task Scheduler `Tweet Intelligence Soak Driver` (5-min tick, single-flight claim marker, `t3 thread send` to the fixed child) replaced the dead T3 `thread:project:` scheduled tasks (D-070). After the 20:23–20:28 encoding stall was fixed (20:32Z), ordinal 38 dispatched 20:32:38Z, ordinal 39 dispatched 20:38:01Z — driver self-sustaining, no further `watchdog_driver_error`. D-066 backfill monitor alive, provider gate not paused. Disk 2.41 GiB (>1 GiB floor).

## What completes this pack

- The SAME child records volume reaching 2323 OR honest exhaustion with numbers (feed state, elapsed time, cycles run, cursor id) in the journal.
- Then: zero item-zero restarts (§ cursor), D-069 clean (§ D-069), and this pack's status line flipped to DONE with the child's numbers — main only records them.
- `x.com/home` untouched throughout; nothing scraped outside the followed feed.

## Do not

- Do not declare exhaustion or DONE from main; do not steer the child to do so; do not set a premature numeric exhaustion threshold (would game Littlebird's alternative).
- Do not treat `X-SOAK-STATE.json` counters/cursor as authoritative over the journal.
- Do not rewrite the journal while the child appends; strict-parse it every time before use.
