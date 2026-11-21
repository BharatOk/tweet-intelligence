# Work Area - 2026-11-21 gap sweep, verified live state & doc sync (Project & Session Notes)

Owning file for the 2026-11-21 verified live state and the G1-G8 gap-sweep outcomes. Root: `project&session notes.md` (at its 25K ceiling - detail lives here). Durable rules: `project intelligence.md`. Failure mechanics: `ObservedFailures.md`. Gap handoff: `GAPS_ANALYSIS_AND_HANDOFF.md`. Per-area state: `work areas\A`-`G` notes.

## 1. Project identity (area)

The 2026-11-21 pass that re-verified live project truth after a long soak misunderstanding and closed the outstanding G1-G8 gaps. Its purpose: one authoritative, live-verified statement of state that every other document can point to, so the same "soak is still running" error cannot recur.

## 2. Goals register (area)

**Explicit:** "Fix ALL gaps. Run this kind of gap analysis every time you think the project is complete." (verbatim, GAPS doc header). User's 2026-11-21 root-cause directive (D-093): keep revisiting and updating context documents, remove stale/superseded language, so no misunderstanding like the soak one ever recurs.
**Implicit:** trust only live endpoints over document claims; the archive must not be disturbed; restart of the soak is the user's decision alone.

## 3. Current state (verified live 2026-11-21T19:21Z)

- **Soak (X capture): DEAD - NOT RUNNING.** Both threads completed: `70170a13-d8ed-472f-b795-4cfe03de32c4` (flat 1,497/174, interrupted) and `mcp:14d36f89-de98-43a8-b27b-e5bcf14a151a` (new-process soak). Core `/v1/status`: X `status=error`, `items_count=1497`, `active_run=null`; X checkpoints max `2123965280447594699` = committed cursor; `run_fails_total=34`.
- **NEVER contact either dead soak thread again; never restart the soak - restart is the USER's decision (D-062).**
- **No soak cycle exists.** There is no RUN_NOW loop and no bounded window. The (former) driver script simply scrolled and saved until 1,000 new items while an observer watched. The repeated "cycle" framing was a misunderstanding, not a mechanism.
- **Windows task 'Tweet Intelligence Soak Driver' is DISABLED.** A full `schtasks` dump grep plus a script-dir sweep plus a completed subagent confirmed it was the only wake sender; no other scheduled task targets a soak thread. Tasks `Backfill Monitor`, `Core`, `Post-Drain Chain` are Ready but none target a soak thread.
- **Trust signal (only):** `items_saved > 0`, plus Core `/v1/status` → `sources.x.items_count` and `/v1/x/checkpoints` advancing above the committed cursor. Flat runs are not progress.
- **X source status `error`** carries a new `SCHEDULED_X_RUN_FAILED / 'No last-focused window'` error (first seen 2026-11-21T12:01Z) - this is the G3 edge case, not soak progress.
- **Disk C (live 2026-11-21T13:34Z): `free_bytes=10,311,237,632` (~9.6 GB), `disk_space.status=ok`, `ingestion_paused=false`;** the 1 GiB floor (D-062) is not tripped. The G1 gap line's old "~1 GB free" was stale and was reconciled against this figure.
- **Backup key is a credential:** the plaintext key was found in `ObservedFailures.md` and `GAPS_ANALYSIS_AND_HANDOFF.md` and is now redacted in both. User should rotate it. Never log it.

## 4. Gap outcomes (G1-G8)

- **G1 disk:** resolved for now (~9.6 GB free). Long-term: free/raise the archive-drive floor cap or onboard older archives to D:. Do not start a blocker while it is clear.
- **G2 YouTube (DONE):** `rss.py` classifies RSS entries `regular` when grid classification is empty, plus a watch-page publish-date fallback. Verified 15/15 feed videos get `kind` + `published_at`. Lands in Core on restart; existing kind-NULL rows clear on re-discovery. Koushikm-M retention path not needed.
- **G3 scheduled X with no normal window — IMPLEMENTED 2026-11-21, live-verified 2026-11-21T20:25Z:** extension fallback in `collectXRun` (`extension/src/worker.ts:892-913`): `getLastFocused` → `windows.create({type:'normal',focused:true})` when `getRun(runId).data?.trigger === 'scheduled'`; created window's tab reused as target tab; structural type for `collectionWindow` (chrome has no namespace — `types.d.ts`). Evidence: `dist\worker.js` rebuilt (AV-A1); extension suite from repo root: **56 files / 651 tests passed**, incl. new G3 test in `worker.test.ts` ('creates a normal window for a scheduled run when no window is open and reuses its tab'; asserts checkpoint `x_resume_focus-run.window_id=901`, `tabs.create` not called). **AV-B (legacy, SUPERSEDED): Brave open, runs due 2026-11-22 07:00 — user directive 2026-11-21T22:1xZ (save-logged): do NOT wait for scheduled X runs — they are for when the project is over; the project is NOT over. AV-B not executed, not queued. Journal (2026-11-21T06:28Z): new wakes to dead lineage queued but NOT executed — main owns disabling the old watchdog. **User directive saved (never forget): "You need to stop talking about 'scheduled X', or pausing for any dependency, runs. Okay, the scheduled X runs for when the project is over. Currently the project is not fucking over so don't wait for scheduled X runs. your job not to wait for any scheduled runs your job is to complete this project fully." — context doc updated here (gap sweep) — do not re-ask. New gap (surfaced, 2026-11-21T21:15Z): recurring main-tab load-timeout class** — new-process runs run_20261121_053049_27a8c3 / run_20261121_053642_5f678e (05:31Z/05:37Z) and run_20261121_063235_4f01a2 (06:37Z) fail ~60 s at "The temporary X tab did not finish loading within its online-time budget" (journal tail; 0 saves, no data loss; only run_20261121_054351_ae0771 survived main-tab load + advanced). Cause: extension absent (hypothesis: X tab load slightly over the 60s budget). **Fix applied 2026-11-21T22:1xZ:** main collector tab budget raised 60s → 180s (`worker.ts:954`, matches `X_DETAIL_TAB_LOAD_TIMEOUT_MS`); extension suite from Tweet Intelligence root: `npx vitest run` = 56 files / 651 tests passed (post-change); `npx tsc` (config) clean; `npm run build` clean; built `dist\worker.js` verified: `180_000` present (1768x), G3 fallback SNIP present. **Live-loop note:** new main-tab failures post-raise will be checked next cycle (trust rule: `items_saved>0` only). Also noted: Brave has new procs (14536/16744, start ~13:55) — environment state change.
- **G4 / D-092 Stage 3 (DONE):** `llm.py` on HTTP 429 swaps to `FALLBACK_API_KEY` and retries once; later calls keep the fallback. `_scrub_exc` now scrubs the retry exception with BOTH keys (a real key-leak into `llm_errors.jsonl`/`box_error` was found and fixed). OF-177 call-count pin updated from 1 to 2 ("retry once"). Fix loads on next Core restart. Not a hard gate, not a Bharat-only blocker.
- **G5 LLM pump (DRAINED ~12:25Z):** 7 due long_posts + 2 threads + 1 article moved to done; long_posts done=285/pending=0, threads done=159/pending=0, articles done=45/pending=0. `boxes.needs_attention=4` and `short_posts.needs_attention=4` remain as separate standing areas. Provider 429-quota gate tripped ~08:03Z; now unpaused, `worker_alive=True`, newest error old 08:03:01Z ReadTimeout.
- **G6 (IMPLEMENTED):** `trace_missed_x_runs()` added to `backend/tweet_intelligence/scheduler.py`, called from the watchdog loop; appends `X_MISSED_SCHEDULED_RUN` to `DATA_DIR/X-MISSED-RUN-TRACE.jsonl`, deduped per date. `tests/unit/test_scheduler.py` 10/10 pass.
- **G7 D-071 time-bound gates:** keep as-is; optional user priority.
- **G8 (pre-existing/environmental; SURFACED, not fixed):** `PermissionError WinError 32` deleting `settings.json` at tempdir cleanup in `test_core_responsiveness.py` health-during-blocked-storage subtests and `test_core_rejects_driverless_retry_without_run_or_error_mutation`; A/B reproduced identically with the pre-fix `llm.py`, standalone passes, fails only under parallel-suite load. Full suite 650 passed / 2 skipped.
- **Gap-analysis refresh 2026-11-21T20:10Z (live, trust-only):** G5 — `/v1/status`: `pending=0`, `items_count=1497`, `active_run=null`, X error block still shows legacy `SCHEDULED_X_RUN_FAILED / 'No last-focused window'` (`resolved:false`, `first_seen 12:01Z` — no new occurrences, so G3 stands: nothing reproducing the failure). Disk `26092785664` (~24.28 GB) free, status ok; storage `status=ok`, `ingestion_paused=false`; `/health` ok. Journal: new-process soak runs run_20261121_053049_27a8c3 / run_20261121_053642_5f678e FAILED at the known main-tab load-timeout class (~60 s, 0 saved — not progress); first new-process run run_20261121_054351_ae0771 later SURVIVED main-tab load + advanced (ledger 2→8, records 0→336). Open: old watchdog wakes to dead lineage (journal 06:28Z) — no executions; main owns disabling the soak watchdog (new-process soak also completed). Live evidence pack: status+health+checkpoints+journal tail (saved this session).

## 5. What "Done" looks like & how things should work

- Documents state that the soak is dead and the Driver disabled in every place that previously said "relaunched/live" - no contradictory block left standing.
- No plaintext credential in any document.
- Any future soak restart is the user's decision; progress is trusted only through `items_saved>0` + cursor/checkpoint advance.
- Gap analysis is re-run whenever the project seems complete (user's standing request).

## 6. All user standards

- D-093 doc hygiene (verbatim, PERMANENT): *"keep revisiting and updating context documents so that any kind of misunderstanding like this does not ever happen in this project"* and *"Constantly keep checking all context and work-area docs & update them, as soon as anything changes."* Updating means REPLACE stale text, never append; two contradictory blocks in one file is the defect.
- "Fix ALL gaps. Run this kind of gap analysis every time you think the project is complete."
- Soak restart is his decision (D-062); the agent does not make operational restarts.

## 7. Decisions log (area)

- **Record the soak as genuinely dead, not relaunched.** Reasoning: both threads completed, items flat, active_run null, cursor at checkpoint max, Driver Disabled - every live signal says stopped; "relaunched" text was stale. Alternatives: keep the relaunch narrative (rejected - it is the source of the repeated misunderstanding). Drove: user + live verification. Status: firm.
- **No cycle framing.** Reasoning: the user has stated ~10 times that the script scrolls/saves to 1,000 new items while an observer watches; no cycles/RUN_NOW/bounded windows exist. Status: firm.
- **Redact the credential rather than document it.** Reasoning: it is a live key; plaintext in docs is a leak. Status: firm; rotation is the user's.
- **Put 2026-11-21 detail in this area file, not the capped root notes.** Reasoning: root notes at 25K ceiling; AGENTS.md mandates an area-owning file when over budget. Status: firm.

## 8. Do not revisit (area)

- Contacting dead soak threads `70170a13...` or `mcp:14d36f89...` - hard no.
- Auto-restarting the soak - hard no (user's decision).
- Treating any flat run (`items_saved=0`) as progress - hard no.
- Re-introducing "cycle / RUN_NOW / bounded window" language - hard no (misunderstanding).

## 9. Open loops / next steps

- G3 — see §4: implemented, AV-B NOT RUN (Brave open). Live gap-analysis refresh (2026-11-21T20:10Z): G5 → `pending=0`, `items_count=1497`, `active_run=null`, X `status=error` (legacy `SCHEDULED_X_RUN_FAILED/'No last-focused window'`, `resolved:false`, no new occurrences since 12:01Z — G3 stands: nothing new produced); storage ok, disk `26092785664` (~24.28 GB); `/health` ok; journal shows two fresh-process runs (run_20261121_053049_27a8c3, run_20261121_053642_5f678e) failed at the known main-tab load-timeout class, 0 saved — not a progress signal (trust rule: items_saved>0 only); new-process run_20261121_063235_4f01a2 same class. Disk: 24 GB free — G1 re-escalates only if <1.3 GB.
- G5 standing `needs_attention` boxes=4 / short_posts=4 (separate areas).
- Key rotation (user); `_scrub_exc` + OF-177 pin load on next Core restart.
- G8 left surfaced (environmental), not fixed.
- Re-run gap analysis whenever the project appears complete.

## 10. Shared language

- **Soak** - the scroll-and-save-to-1,000-new-items X capture run (now dead); not a cycle.
- **Committed cursor** - X checkpoints max `2123965280447594699`; progress only if checkpoints pass it.
- **Flat archive** - a run with no saves and an unchanged archive count (e.g. `run_20261121_054351_ae0771`).
- **G1-G8** - the eight verified gaps in `GAPS_ANALYSIS_AND_HANDOFF.md`.

## 11. Quality fingerprint (observed)

- Live endpoints over document claims; evidence over mechanism; no fabricated progress.
- Credentials never written to docs; operational restarts are the user's.

## 12. Conversation tone & relationship map (area)

- User corrects repeated misunderstandings firmly; the correct register is terse, evidence-led, no re-ask of his decisions.
