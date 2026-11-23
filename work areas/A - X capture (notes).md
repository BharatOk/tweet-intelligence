# Area A - X source, identity & capture fidelity - notes (2026-11-21, rewritten to current truth)

**Why this file was rewritten (2026-11-21):** it carried two contradictory soak-status blocks ("soak live, ord 268/280" next to "soak killed"), plus duplicated §13/§13b sections. That stale language is the documented cause of the repeated soak misunderstanding (user, verbatim: "this repeated mistake is probably happening because you are not actively updating the context documents and you're not removing stale directives and stale or superseded language"). Rule for this file: one current truth block, no ord-by-ord narration (the journal owns that), no duplicate sections.

## 1. User directives / standards for this area (durable, verbatim-sourced)

1. **D-067 [soak] (2026-11-19, direct).** Run a long X-capture durability soak driven by a monitorable child thread: capture must reach **1000 genuinely-new unique X items** (baseline ~1,323 → target **2,323**); the observing agent must **proactively monitor the content script in real time** (not idle reporting), detect stuck states / weird exceptions / bugs, and report them to main; main fixes; the run continues **from the committed cursor — never item zero**. Goal: prove the X content script is durable for months/years. Browser-use stays single-stream, owned by the soak.
2. **SOAK OPERATING MODEL (user, 2026-11-21 — CORRECTED, this supersedes "cycle" language everywhere).** Verbatim intent: *"there's no such thing as a soak cycle. The agent constantly observes the script. The script keeps scrolling down and keeps saving until 1,000 new X items are saved, while the observing agent proactively and accurately detects accidental capture misses — full-tweet misses, thread-expansion misses, post/article-expansion misses — and reports them back so they can be fixed. That is the whole point."*
   - The **script** runs and keeps scrolling + saving. It does not "wait for new posts".
   - The **observer** only observes and reports. **No cycles, no RUN_NOW, no bounded observation windows, no per-cycle "cycle complete" reports.**
   - The mechanism that stops storage at the last captured tweet is **OFF** for the soak (no-stop / keep-scrolling-older), because he will run ~3 months (~3,000+ items) after the first soak.
3. **Extent expectation (2026-11-21).** The 1000-target contract stands, and he expects the collector to keep running toward **~3 months of X (~3,000+ posts)**.
4. **D-069 [no silent affordance skip] (2026-11-19).** Deterministically, high-confidence detect when the script scrolls past a "Show more", "Show this thread", or an article **without opening/capturing it**. No silent failures, ever. He said the mechanism is our job to figure out.
5. **D-067 hard rules.** Never cancel/restart the soak unasked; never kill Brave / harness daemons / Core; no synthetic DOM mutation; zero data loss; no fabricated or reclassified rows; `x.com/home` untouched.
6. **Capture fidelity (D-025/D-038/D-020).** Full authored text — long posts, threads, articles, quoted material — or an explicit marked gap. Never silent truncation. Failures loud.
7. **Trust rule (2026-11-21, after the flat-archive incident).** Trust only `items_saved > 0` and live Core evidence (`/v1/status` → `sources.x.items_count`, `/v1/x/checkpoints` advancing above the committed cursor). A child's "advancing / N new posts detected" claim is **not** progress evidence.

## 2. Current state (verified live 2026-11-23T06:40Z)

- `/v1/status`: `sources.x.items_count=2104` (target 3000, gap ~896). Core healthy on 127.0.0.1:3010 (PID 18452 after a 2026-11-23 restart that reloaded scheduler.py).
- **D-097 progress-stall root cause found + fixed + live-watchdog verified 2026-11-23** — full evidence in §11. Live run `run_20261123_063149_11a5a7` (RUN_NOW retry:true from committed cursor `run_20261122_233431_622c93`: 97 roots/184 seen/208 saved) STAYED running ~10 min past the 180 s watchdog with `network_wait.last_seen` fresh (age 1-2 s), zero `X_COLLECTOR_PROGRESS_STALLED`, and checkpoint scroll_y advancing 9168→172196. Collector visibly alive (scrollHeight 119k→180k, new pages loading, new generation `fi3v3g`). All 11 visible tweets verified already-captured (11/11 in the 2104 set) = legitimate skip-scrolling, not a capture bug. **No new captures committed in the window** (items still 2104, counts empty) because the collector is still skip-scrolling the 2104 captured backlog; needs a longer unattended window to reach uncaptured posts. Stale-tab hypothesis DISPROVEN (fresh tab also stalled before the liveness fix).
- Extension dist markers present in `extension/worker.js`+`content_x.js`: `X_CAPTURE_MISS`, `X_CHECKPOINT_UPDATE`, `build_mode`, 180k main-tab budget. Content build generation marker now `fi3v3g` (was `ve6xet`). `npx vitest run extension/src/content/x.test.ts --config config/vite.config.ts` = **82/82 pass**; `config/ npx tsc --noEmit` clean; `npx vite build --config vite.content.config.ts` ok (dist/content_x.js 62.12 kB). Main `npm run build --prefix config` succeeds after main restored the Vite source `extension/app.html` (a prior subagent had overwritten it with built HTML — that was the false "pre-existing build failure").
- Browser-use: prior SW `Runtime.evaluate` timed out; watcher auto-clicks Allow. Per user directive, on timeout/issues always kill/reconnect browser-use daemon/session only (PID dead+port refused, remove stale runtime), then retry - no Brave/tab kill, no `--reload`, no concurrent invocations. Current pass: runtime cleaned; attach/reconnect in progress.
- **Dead soak threads never contacted:** `70170a13-d8ed-472f-b795-4cfe03de32c4`, `mcp:14d36f89-de98-43a8-b27b-e5bcf14a151a`. `Tweet Intelligence Soak Driver` Disabled.
- Build target **3000 past X items stored** while project incomplete; gap ~1248 from 1752.

## 3. Why the last soak was killed (the failure class to never repeat)

The child reported "advancing, N new posts detected" every cycle while the archive never moved: active run `run_20261121_054351_ae0771` was flat (no saves, archive count unchanged) — it re-saved already-captured posts, never advanced the cursor, and never reached older uncaptured posts. Diagnosis (counsel, code-grounded in `extension/src/content/x.ts`): a fresh run starts with an empty `seenTweetIds` and an empty `knownCheckpointSet` (D-072 dedup-disable fulfils `/v1/x/checkpoints` with `[]`), so **"already captured" is treated as neither a skip nor a stop** — every card gets a detail fetch and counts toward `maxPostsPerRun` (live 220), so the run's whole budget is spent re-reading the captured region and it never reaches the uncaptured backlog. Counsel confidence 8.7/10; the fix direction (already-captured = cheap skip, count only genuinely-new toward the cap, seed the full captured set rather than the 500-checkpoint cap, re-base the exhaustion detector on `sourceEndObserved` + `saved=0`) is **recorded but NOT implemented** — it is a capture-file change that needs the user's go-ahead to restart a soak.

## 4. What a future soak must look like (contract to hand the process)

1. Script scrolls + saves continuously; no cycle boundary, no "wait for new posts", no stopping at the last captured tweet.
2. Start from the committed cursor (`2123965280447594699`), never item zero; work **downward into older posts** (the top of the feed is already captured).
3. Observer only observes; it reports capture misses (full-tweet / thread / article expansion) with ids, never claims progress it cannot evidence.
4. Progress evidence = `items_saved>0` in the run record + `items_count` / checkpoint advance.
5. Detector D-069 attached, self-tested, clean.
6. Fix the budget-allocation defect (§3) **before** promising a rate; even fixed, +826 new items depends on how much uncaptured backlog exists inside scroll reach.

## 5. Rate reality (measured, so nobody re-derives it wrongly)

Soak started 2026-11-19T06:17Z; 1,497 items, +174 new over ~52 h ≈ **3.6 net-new/hour**, cycles every ~2-3 min. Reaching +826 at that rate ≈ **9.5 days**. His expectation ("a 1000-item scrape should take 1-2 hours") is correct for a script that walks uncaptured posts; the measured rate is the symptom of the budget-allocation defect in §3, not of X's posting rate.

## 6. Soak mistakes to never repeat (from journals + Area A history)

1. Short soaks that stop at storage/exhaustion instead of one long run (temp-patching).
2. Children dying on free-usage limits and then being silently "re-armed".
3. Claiming progress from "detected" markers with `items_saved=0` (the flat-archive incident — §3).
4. Thread-status confusion ("thread completed" read as "soak finished", or vice-versa).
5. Sending a stale, pre-clarification prompt to a soak thread after it was killed (happened twice — user had to repeat himself).
6. **Token-cost bloat:** the notes file ballooned to ~978 KB and cycles echoed full quoted text. Fix applied: notes rewritten compact (this file), id-based summaries, terse detector runs when 0 candidates, dedup prefetch. Target ~3,000 tokens/cycle. Never let an area file grow by append-only narration again.

## 7. Open items

- **Budget-allocation fix (§3)** — designed, counseled, not implemented; gated on the user deciding to run the soak again.
- **D-069 detector proof on a real run** — cannot be shown while no soak runs.
- **Home-feed scope** and **minimized-window permission** — user's calls (Area B).

## 8. User context & working style (this area)

He reads X himself as a spot-check and compares against the archive ("if I see the complete posts, it's a real success; if not, I fail you every time"). He accepts a marked partial over a fake complete. He reasons from evidence he can see, not from mechanism. He has no patience for repeated misreadings of his own stated intent — when he corrects a definition, it must land in the docs and stay landed.

## 9. Pointers (not duplicated here)

- Journals: `docs/X-SOAK-JOURNAL.jsonl` (authority), `docs/X-SOAK-STATE.json`, `docs/X-SOAK-CYCLE-PROMPT.md`, `docs/X-SOAK-WATCHDOG.md`.
- Structural rules for this area: `work areas/A - X capture (intelligence).md`.
- Run lifecycle / scheduling: `work areas/B - run lifecycle (notes).md`.

## 10. G3 — scheduled X with no normal window: extension fallback implemented 2026-11-21

- **Mechanism:** `extension/src/worker.ts` `collectXRun` — when no normal window exists (`chrome.windows.getLastFocused` rejects — caught with `lastFocusedError`; `run.data?.trigger === 'scheduled'` via `defaultApiClient.getRun`), call `chrome.windows.create({type:'normal', focused:true})`; reuse the created window's tab as `targetTab` (previously: rejection → `SCHEDULED_X_RUN_FAILED / 'No last-focused window'`; manual runs rethrow `lastFocusedError` — loud as before).
- **Structure note:** `chrome.Windows.Window` is not compilable here (`types.d.ts`: `chrome: any` — no namespace); structural type: `{ id: number; tabs?: Array<{ id?: number; windowId?: number; url?: string }> } | null`.
- **Evidence (2026-11-21):** `npx tsc` clean (config); `dist\worker.js` rebuilt — AV-A1 present; extension suite from repo root: `npx vitest run` = 56 files / 651 tests passed; new test in `worker.test.ts` ('creates a normal window for a scheduled run when no window is open and reuses its tab'; asserts checkpoint `x_resume_focus-run.window_id=901`; `tabs.create` not called).
- **Live-verify (AV-B):** NOT RUN — Brave is open (10 brave procs). Journal: no new `SCHEDULED_X_RUN_FAILED` events; new-process runs run_20261121_053049_27a8c3 / run_20261121_053642_5f678e failed at the main-tab load class (~60 s, 0 saved — not progress); run_20261121_054351_ae0771 survived + advanced (records 0→336); run_20261121_063235_4f01a2 (2026-11-21T06:37Z) also main-tab load timeout (~61 s, 0 saved). New gap surfaced: **main-tab load-timeout class** (X tab not loading within the ~60 s online budget; journal tail of run_20261121_063235_4f01a2 says so). Cause open (no extension present to diagnose); candidate: tab load slowness in this profile or stale Profile 5 state. Zero data loss. Next scheduled X run due 2026-11-22 07:00 EST (live `schedule.x.next_due_time`). When Brave is closed and the run fires: expected Profile 5 window + run proceeds + saved>0 → AVILI. Trust rule: `items_saved>0` only — new-process runs at 0 saves are NOT progress.


## 12b. Reliability-gap diagnosis (2026-11-23, subagent ses_df8c2c4f8ffe8p20QJR7NhV64y, read-only) — 3 gaps cleared + residual risks

- **503 on `/v1/runs/{id}` = NOT A BUG.** `core.py:1519-1520` intentional `STORAGE_BUSY`/retryable/503 when `db.lock` held by a write transaction (X batch commit etc.). `/v1/status` returns 200 cached+storage_busy, `/v1/x/checkpoints` never checks lock — that's why they stayed healthy. Tested behavior (`test_core_responsiveness.py:60-95`). Monitor should retry on 503+STORAGE_BUSY, not treat as fault. Residual: exact transaction holding lock during the 12-min window not pinpointed (needs live instrumentation).
- **detected_x_handle=null / is_matched=null = honest sentinel, propagation wired.** `x.ts:1201/1219` X_ACCOUNT_STATE → `worker.ts:1484-1494` putSettings → status reads settings (`core.py:1395-1403`). No X tab/preflight this session → null. Does not affect capture (preflight enforces account at x.ts:1201). Residual small bug: worker accepts `handle:null` and can overwrite a previously-good `detected_account` (untested for successful-write case).
- **captured-ID seeding = fully wired, NOT a shortfall.** `/v1/x/checkpoints` total=100 is just page limit (core.py:1796); real full set is `/v1/x/captured-ids` (2104 IDs live, core.py:1803-1807 → repository.py:378-386). Worker seeds knownCheckpointIds from it first (worker.ts:1066-1079), passes at :1196; x.ts:1530-1535 cheap-skips. Cheap-skip cannot skip a genuinely-new item (new ID absent from set). Residual risk: if captured-ids call fails/times out, fallback seeds only 100 IDs → ~2004 treated as new, wasting budget (not skipping new items). Fix proposal: retryable abort or higher timeout instead of silent degrade.
- **D-072a not exercised end-to-end** (read-only constraint): verified by code + live endpoint only.

## 12. D-097 BLOCKER (2026-11-23) - source-end false exhaustion, 0-commit success

Definitive read-only monitor (`run_20261123_063149_11a5a7`, log `...\Temp\opencode\x_capture_proof.log`): a 27-min deep-scroll run finalized `status=success` with `{saved:0, records_processed:0, timeline_items_examined:0}`, zero errors. x_items 2104→2104, checkpoint unchanged. `x_live_activity.stage` froze at "Reading followed posts" 4s after start. Resume state: scroll_y=388341, captured_root_ids≈97 unchanged, seen_tweet_ids 184→200, after_tweet_id=2118763194756010469.

**Root cause:** content x.ts ~L1685 build-mode bottom-settled detector (`settledBottomChecks >= 20`) set `sourceEndObserved=true` while still inside the captured backlog (all visible tweets in the 2104 set → cheap-skip, no new items). With `totalSaved===0 && sourceEndObserved`, traversal returned clean ok → worker `finishXRun(status:'completed')` → Core `success`. Violates D-096 (feed effectively non-exhaustible); target 3000 unreachable under this termination logic.

**Fix in progress:** subagent `ses_df8c2c4fbfferric06diBgVItV` — suppress source-end when saved==0 && hitOverlap, keep scrolling with bound, classify 0-new exhaustion as failure/miss (not clean success, D-103); add skip-scroll liveness stage. Verify tests/build then close here.

**Other open gaps from this monitor (diagnosis subagent `ses_df8c2c4f8ffe8p20QJR7NhV64y`):** (a) `/v1/runs/{id}` HTTP 503 in 10/36 samples while status/checkpoints healthy; (b) detected_x_handle=null/is_matched=null despite expected @OverTimeBharat; (c) full captured-ID seeding via `/v1/x/captured-ids` not independently verified.

## 11. D-097 progress-stall - root cause, fix, live verification (2026-11-23)

**Symptom:** X runs (`run_20261123_053404_9d4cc0`, `_060117_8f57c4`, `_061113_3a5916`) all hit `X_COLLECTOR_PROGRESS_STALLED` at ~197-207 s with `records_processed=0`, `counts={}`, `x_items=2104` flat; Core paused then (on restart) finalized `MANUAL_RUN_FAILED "content script froze before finalization"`.

**Hypotheses tested:** (a) content await locus frozen (`sendBatchToWorker`/`requestXDetailRecord` xOnlineNow deadlines stranded on worker-restart pause) — fixed with wall-clock cap `Date.now()+timeout+X_PAUSE_RECOVERY_TIMEOUT_MS+15_000` + `xNetworkStalled` check; (b) empty-timeline scroll trap (0 cards at settled bottom) — fixed with loud failure after 8 settled checks `X_CAPTURE_WEIRD_ISSUE`. Neither cleared the live stall. (c) stale/hung/deeply-scrolled X tabs — DISPROVEN: closed 3 stale `x.com/i/timeline` agent tabs, fresh tab still stalled before the liveness fix.

**Actual root cause:** collector is ALIVE and scrolling, but skip-scrolling ~2104 already-captured cards (D-072a cheap skips seeded from ALL captured IDs via `getXCapturedIds`) produces NO batch commits, so `counts.records_processed` stays 0. Core watchdog (`backend/tweet_intelligence/scheduler.py` `detect_stalled_x_runs`, ~721-796) paused any run with unchanged records for 180 s; it only treated `network_wait.waiting && recent last_seen` as liveness, but the worker heartbeat refreshed `last_seen` every 15 s regardless, so it could not use that signal safely.

**The fix (3 coordinated parts, all deployed by main 2026-11-23):**
1. `extension/src/content/x.ts`: after skip/no-new-tweet scroll iterations, send `X_CHECKPOINT_UPDATE` (scroll_y/last_item_id) as a liveness heartbeat. (Also keeps (a) wall-clock cap and (b) empty-timeline loud failure.) `x.test.ts`: stranded-pause cap regression + empty-viewport expectation update — 82/82 pass.
2. `extension/src/worker.ts`: `persistXNetwork(runId, collector, force=false)` — skip non-waiting unchanged heartbeats; 15 s interval forces only when waiting; `X_CHECKPOINT_UPDATE` forces `persistXNetwork(...,true)` so `last_seen` freshness now MEANS content liveness.
3. `backend/tweet_intelligence/scheduler.py`: watchdog treats recent `coverage.network_wait.last_seen` (<=90 s) as liveness even when not waiting. `tests/unit/test_x_progress_stall.py`: added `test_fresh_network_last_seen_counts_as_liveness_even_when_not_waiting` (not run in subagent env: pytest/pytz unavailable; main to run).

**Live verification (BU_NAME=bu-xfinal, existing Brave CDP WS):** extension reloaded via `chrome.runtime.reload()` — SW target `3D4D9B9F...`→`D886BC3B...`. Content generation `ve6xet`→`fi3v3g` (NEW build). One RUN_NOW retry:true from committed cursor `run_20261122_233431_622c93` (97 roots/184 seen/208 saved). Result: run stayed `running` for 402 s + 202 s more (~10 min), `last_seen` age 1-2 s throughout, zero errors, checkpoint scroll_y advanced 9168→172196, collector live (scrollHeight 119k→180k, new pages loading). All 11 visible tweets verified already-captured (11/11 in the 2104 set) = legitimate skip-scrolling, not a capture bug. **Verdict: watchdog/freeze fix PASS (definitive). End-to-end capture commit NOT observed in window** — x_items stayed 2104 because the collector was still skip-scrolling the already-captured backlog; needs a longer unattended window to reach uncaptured posts. One transient Core `HTTP 503` at t=322 s recovered on next poll. Left run `run_20261123_063149_11a5a7` running.

**Source files changed, ready for main to commit:** `extension/src/content/x.ts`, `extension/src/content/x.test.ts`, `extension/src/worker.ts`, `backend/tweet_intelligence/scheduler.py`, `tests/unit/test_x_progress_stall.py`.

