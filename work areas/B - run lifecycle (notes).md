# Work Area B - X run lifecycle, delivery, observation & scheduling (Project & Session Notes)

Owning file for Area B's live state and next actions. Definition: `work areas/B - run lifecycle (intelligence).md`.
Root: `project&session notes.md`. Evidence: `ObservedFailures.md` for the open set; `docs/X-SCHEDULED-*`, `docs/X-PAUSED-*`, `docs/X-STAGED-ACK-*`. Verification runs through an `opencode/beam` subagent at medium effort, high only for diagnosis.

## 1. Project identity (area)

The run half of the archive: scheduled, unattended X collection that tells the truth about what it collected, what it skipped and what failed, and can retry without re-scraping.

## 2. Goals register (area)

**Explicit:** it runs without him; truthful state on return; terminal failures immutable with a linked retry; pause/resume continues the same run; 200+ roots survive continuation; no silent restart/re-scrape/recount (D-019-D-024).
**Implicit:** he judges engineering quality here; a run record that diverges from reality is worse than a failed run; he will interfere (sleep, reboot, lock, Wi-Fi) and the run must survive him; "unattended" includes his own tampering.

## 3. Current state

- **2026-11-21 (transcript window): G6 IMPLEMENTED** - `trace_missed_x_runs()` in `backend/tweet_intelligence/scheduler.py` (watchdog loop) appends `X_MISSED_SCHEDULED_RUN` to `DATA_DIR/X-MISSED-RUN-TRACE.jsonl` (deduped per date); `tests/unit/test_scheduler.py` 10/10 pass. G3 scheduled-X window fallback found at `worker.ts:894-907` (counsel A/9.4; extension-side `windows.create` only for `trigger==='scheduled'`; implementation is main-thread work). Full: `work areas\2026-11-21 - gap sweep & current state (notes).md`.

- **PASS - dispatch, scheduling, pause/resume, ACK/checkpointing and delivery implemented and largely evidenced.** Per-source dispatch keeps a YouTube failure from swallowing an X run.
- **PASS - a productive run that loses an item finishes `partial`, not `failed`** (`d40ba7a`), with the failed item in errors and the cursor intact.
- **PASS - A.1 is three of three shipped at the state-machine level:** Pattern 3 (`3a3f2bf`, stopped/stop_unacknowledged/lost), Pattern 2 (`e3c3de8`, typed dispatch outcomes with `cause_code` + `retryable`), Pattern 1 wired (`a812d26`, journal is the single truth for saved and stop). Pattern 1's prerequisite was `764e60e`: `extension/src/runJournal.ts`, one append-only journal per run in its own IndexedDB database, with `replayJournal` as the single derived truth and `worker.ts` deliberately untouched in that window (Littlebird's ordering). Pinned by `extension/src/worker.journal.test.ts` (8 tests).
- **NOTRUN - interruption mid-write, the rendering transition and a production mid-write**; the >25-record gate is code-VERIFIED removed but a genuine >25-record source is still NOTRUN (see §3a).
- **FIX IMPLEMENTED 2026-11-23 (OF-106/OF-121) - journal MERGE on resume; LIVE journal/resume verified 2026-12-13 (runs 090934/091214/091452, zero duplicates; rows stay PARTIAL).** The resume source is no longer the bare `x_resume_<runId>` object. `worker.ts` now exports `mergeResumeFacts` (pure) + `loadResumeWithJournal` (I/O wrapper: bounded replay via `withTimeout` 8s, D-097), wired into all three resume sites: `recoverInterruptedXCollectors` (:218-226), `collectXRun` storage-checkpoint block (:1054-1069) and the `RESUME_RUN` handler (:1685-1702). The journal supplies committed/seen/failed facts; storage keeps every navigation/DOM/session/cursor field. Cursor (`captured_root_ids`/`after_tweet_id`) is NEVER advanced by the journal - committed ids are unioned into `seen_tweet_ids` (skip set) and failed ids into `retry_item_ids`, so no prefix replay (D-020) and no missed items (D-103). `saved_count = max(journal.saved, Core/checkpoint)` so an incomplete journal can never undercut committed progress; a divergence is surfaced to the D-104 channel via `cacheEmergencyError`. Automatic recovery STILL requires a valid storage checkpoint (journal-only is a helper capability, not an auto-resume trigger) - pinned by the reliability test. `replayJournal` remains source-of-truth logic in `runJournal.ts`. X source fix `8ebe7c1` did not touch worker resume. Backend resume still flips only a Core row (no journal); unaffected. Tests: `worker.resume-journal.test.ts` (6 tests) + all existing worker/journal suites green (189/189); `tsc -p config/tsconfig.json` clean. Adversarial self-review confidence 9/10 is in the new test header. NOT done: live installed-dist browser repro + build/dist-sync (main owns those); no code changed to backend. Exact design/risk history in §3a.
- **OF-184 (code + tests FIXED 2026-11-23 by subagent; INSTALLED-dist live repro PASSED Wave 1b; OF-184 closed).** Prior read-only audit called the missing flag a no-op; that was true only while nothing consumed it. Real gap found and closed in code: `RUN_NOW` threw away the coalesced-paused X result, and `status.active_run` can be a newer YouTube run, so the paused X run had no visible Resume path. Landed: `worker.ts:1142,1188,1193` add `needs_explicit_resume:true` to every coalesced-paused X return (live-collector, collector_local:false, and paused-row-with-checkpoint branches); `ui/shell.ts:243-251` consumes it from `data.sources.x`, stores `pausedXRunId` + an explicit "X collection is paused — Run now did not collect anything. Use Resume" notice, `handleRunControl(...,runId?)` (`:262,331-335`) sends RESUME_RUN for that exact run (works even when it is buried behind another active run) and clears the state on any acknowledged Resume; `OverviewTab.tsx:231-233,438,446` renders a bound "Resume X collection" control, also derived from `diagnostics.active_runs` so it survives a reload, wired via `app.tsx:235` / `popup.tsx:103`. Counsel 9.5 honoured: visible Resume only, NEVER auto-resume (D-101 Pause stickiness). Tests: `worker.test.ts:414-427` (first + repeated coalesced Run now both flag, zero collectors started) + `run-control.test.tsx:229-259` (app+popup: coalesced Run now → visible Resume → RESUME_RUN with paused id); `npx vitest run --config config/vite.config.ts extension/src/worker.test.ts extension/src/ui/run-control.test.tsx` = **161/161 PASS**, `npx tsc -p config/tsconfig.json` clean. One Node OOM flake on an identical rerun; clean after `--maxWorkers=1` + 4 GiB heap. DONE-BY: code/tests only. NOT done (main owns): build/dist-sync, Core restart, browser; installed paused→Resume proof still open, Wave 1b 2026-12-13: installed-dist live repro PASSED (Pause -> RUN_NOW coalesced/needs_explicit_resume -> Resume banner -> same-run Resume `run_20261213_091452_6585ae`); OF-184 closed. No backend file touched by that fix.
- **OPEN - a dead collector is only failed by the 35-minute watchdog** (`scheduler.py:649-679` deadline, `723-786` stall watchdog, `801` missed trace); no startup checkpoint probe. Time-bound by design - flag under D-107, do NOT change in build mode.

### 3a. Loop verdicts - read-only + live audit 2026-11-23 (evidence-led, no fabricated PASS)

| Loop | Verdict | Evidence | Minimal next action / owner |
|---|---|---|---|
| 1. Resume reads checkpoint object, not journal | **FIX IMPLEMENTED 2026-11-23 (code+tests); LIVE journal/resume verified Wave 1b** | `mergeResumeFacts` / `loadResumeWithJournal` added to `worker.ts`, wired into `recoverInterruptedXCollectors` / `collectXRun` / `RESUME_RUN`. MERGE (not swap): journal committed/saved/failed facts into the storage checkpoint; navigation/cursor fields preserved. Divergence surfaced to D-104. `worker.resume-journal.test.ts` 6/6, full suite 189/189, tsc clean. | Main: build + dist-sync + installed-dist live repro (restart mid-run with journal, confirm no re-scrape). No further code work from Area B unless live repro finds a gap. |
| 2. Interruption mid-write / rendering transition / >25-record gate / production mid-write | **3 NOTRUN + 1 code-VERIFIED** | Live Core `/health` 200 ready, `/v1/status` 200, `active_runs=0` - no live run to interrupt. >25 cap REMOVED in code: `core.py:1847` validates only nonempty array; 31-record envelope test passes (OF-106). No genuine >25-record source encountered. All four need a real browser/run + one command stream. | Keep NOTRUN honestly; run only when a real run is actively driven (build mode, D-107). Owner after-build live verification. |
| 3. OF-184 reconciliation | **Code + tests FIXED 2026-11-23; live repro PASSED Wave 1b; OF-184 closed** | Flag added + consumed: `worker.ts:1142,1188,1193`; `shell.ts:243-251,262,331-335`; `OverviewTab.tsx:231-233,438,446`; `app.tsx:235`/`popup.tsx:103`. 161/161 tests + tsc clean; no auto-resume (D-101/counsel 9.5). | Installed-dist browser repro: self-pause X → Run now → see explicit "paused / Resume X collection" → click → same-run RESUME_RUN. Owner main (build/dist-sync + browser). |
| 4. D-107 time-bound lifecycle mechanisms | **FLAGGED - no change** | `scheduler.py`: 35-min deadline (649-679), stall watchdog (723-786), missed-run trace (801), x_time 09:00 schedule, 15-min preflight retry (112); `alarms.ts:31-52` (outbox replay / schedule check / status poll / preflight retry); `worker.ts:624` `progress_stalled` pause. | Flag only; legitimate post-build mechanisms. In build mode drive runs actively, never wait on them. Owner none (no change). |

**Loop 1 fix plan - IMPLEMENTED 2026-11-23 (was HIGH risk; adversarial self-review substitute used, no live run at code time):**
`worker.ts` exports `mergeResumeFacts` (pure) and `loadResumeWithJournal` (bounded replay + D-104 divergence surface), wired into `recoverInterruptedXCollectors`, `collectXRun`'s storage-checkpoint block, and `RESUME_RUN`. MERGE (never swap): base is the `x_resume_<id>` checkpoint (all nav/DOM/session/cursor fields preserved: `seen_tweet_ids`, `after_tweet_id`, `scroll_y`, `last_item_id`, `window_id`/`tab_id`/`detail_tab_id`, `browser_session_id`, `continued_from_run_id`, `prior_root_count`, `build_mode`, `acknowledged_batch_ids`); journal adds `committed_ids` (unioned into the skip set `seen_tweet_ids`), `failed_ids` (unioned into `retry_item_ids`), and `saved` (saved_count = max(journal, Core/checkpoint) - never undercut committed progress). Cursor is never advanced => no prefix replay (D-020). Divergence (saved mismatch, or checkpoint-root not corroborated by journal) is surfaced via `cacheEmergencyError`, never silently resolved. Empty/unavailable replay => checkpoint unchanged (no regression). Automatic recovery still requires a valid storage checkpoint; journal-only is a tested helper capability, not an auto-resume trigger. New file `worker.resume-journal.test.ts` pins (a) merge keeps nav seed + journal facts, (b) journal-only seed, (c) storage-only/empty replay fallback, (d) divergence surfaced, (e) no undercount, plus a singleton-replay integration case. WHY A SWAP IS UNSAFE (unchanged): the journal is a truth surface for counts/stop but not a complete resume seed; a straight replacement loses DOM navigation state and session identity and could re-scrape - exactly the D-020/D-022 failure class. REMAINING: installed-dist live repro (main owns build/dist-sync).
- **PASS - permanently rejected outbox batches are terminalised, not replayed forever.** `extension/src/outbox.ts` `markRejected` sets `blocked = isPermanentRejection(error)`; `replayBatch` returns early for `blocked` batches unless `force` (manual retry only), and the periodic `ALARM_OUTBOX_REPLAY` alarm calls non-forced `replayAll`. Pinned by `extension/src/outbox.rejection.test.ts` ("preserves permanent rejection without further automatic posts, but permits manual recovery": 3 automatic `replayAll` calls -> `postBatches` called once; one forced call -> committed). The older "replay every 2 minutes forever" note was stale; corrected 2026-11-20 after read-only source/test audit.
- **2026-11-21: extension-side scheduled window fallback found (live-read): `extension/src/worker.ts:894-907` — the run fails when there is no normal window: `getLastFocused` catch at 897, then scheduled-only `chrome.windows.create` at 905 (unguarded — its rejection also fails the run). The user's observed failure matches the pre-fallback code path; verify the running build has the 905 fallback (stale-build possibility). Top-3 #1 fix: harden 905 (try/catch + retry while browser is still opening).**

## 4. Requirements, standards & constraints

**Hard requirements:** durable stop truth; journal-derived saved counts; ACK before outbox deletion; immutable terminal rows; linked retry with committed cursor; per-source dispatch.
**All user standards**
- Terminal failed rows immutable; retry is a new linked run with cursor and roots preserved (D-022).
- Pause preserves item, tabs, counts, deadlines; resume continues the same run; expiry is not termination (D-021).
- One browser command stream; pause before separate inspection (D-023).
- 200+ committed roots survive continuation; no prefix replay (D-020).
- A saved stop is a complete overlap, not dedup (D-024).
- Counts separated by meaning; "saved" never means "delivered".
- No silent recount/re-ack; every recovery preserves collection-window truth.
- Scheduled runs survive reboot, sleep and a locked machine.
- Partial over failed when material was saved; a run that saved nothing still fails.
**Functional:** scheduler with explicit offset; pause/resume/stop/ack; linked retry; startup reconciliation; dead-collector detection.
**Non-functional:** works minimized/inactive; no focus theft; no silent restart.
**Non-negotiables:** never fabricate stop/complete; never clear an ungiven acknowledgement; never replay a verified prefix.
**Soft preferences:** marked partial over failed run; bounded waiting over blocking.

## 5. Decisions log (area)

- **Partial run on partial success** (`d40ba7a`). Failing erased the success; his preference is a marked partial. Firm.
- **Journal is the single stop/saved truth** (`a812d26`). A worker can die between request and acknowledgement; `stop_unacknowledged` is the only honest answer. Firm.
- **Typed outcomes before the journal** (`e3c3de8`). The journal needs an event vocabulary. Firm.
- **Never mark lost when a terminal event exists.** Evidence beats reconciliation. Firm.
- **Keep per-source dispatch.** A shared dispatch let YouTube abort X. Firm.
- **No auto-restart of a dead collector.** It re-scrapes and recounts; use a checkpoint probe plus `lost`.

## 6. Do not revisit register

- Observer restart / exact-anchor requirement. Hard no.
- Prefix replay for a narrow fix. Hard no.
- Partial-as-complete, queued-as-saved. Hard no.
- Restoring/focusing his minimized window to make a run work. Hard no.
- Silent restart/re-scrape/recount. Hard no.
- Auto-resume that restarts from the top. Hard no.

## 7. Open questions & next steps

1. **Prove interruption and rendering-transition honesty** without needing his window; keep NOTRUN until reproduced (2026-11-23: live Core active_runs=0, no run to interrupt; needs a real browser/run - owner after-build live). Not testable read-only.
2. **Genuine >25-record source and production mid-write gates.** 2026-11-23: >25 cap is code-VERIFIED removed (`core.py:1847`; 31-record test passes), but a real >25-record source and a production mid-write are still NOTRUN - need a real source/run. Owner after-build live.
3. ~~Move resume/continuation onto the journal~~ **CODE DONE 2026-11-23** (OF-106/OF-121): journal MERGE wired into all three resume sites; `worker.resume-journal.test.ts` + full suite green (189/189), tsc clean; adversarial self-review 9/10 in the test header. Design/risk in §3a. REMAINING (owner main): build + dist-sync + installed-dist live repro (restart mid-run, journal kept, checkpoint stale -> confirm no re-scrape/recount and divergence warning if facts conflict). No Area B code work pending unless the live repro finds a gap.
4. **Checkpoint probe on worker startup** so a dead collector becomes `lost` in seconds, not 35 minutes. STILL OPEN; the 35-min deadline/stall watchdog is time-bound by design (D-107 flag in §3a) - mechanism is post-build, do not change now.
5. ~~Terminal-ise a permanently rejected outbox batch~~ **DONE (verified 2026-11-20):** `blocked` quarantine + non-forced automatic replay + explicit-force manual recovery are implemented and test-pinned (see current state above). No further work.

## 8. User context & working style (area)

He returns after days away and reads one line. He cares whether the record matches reality more than whether the run succeeded. He is blunt about the failure class ("this one visible bug implies many more similar uncaught mistakes") and expects the fix to be systemic, not per-row.

## 9. Quality fingerprint (area)

- Depth: state machines, IndexedDB durability, ACK ordering, reconciliation races.
- Proactivity: name the lie class before being asked; show the run id and journal sequence.
- Push-back: never accept a green build as run proof; never accept "it usually works".
- Format: one truthful line, then exact evidence.
- Tone: blunt, evidence-led, no ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

The 07:00 run starts with nobody involved. He comes back to one truthful line: what ran, what arrived, what failed and why. A failed row stays immutable and a linked successor resumes from the committed cursor. Pause/resume continues the same run; expiry is not termination. Nothing is silently restarted, re-scraped or recounted. Delivery survives restarts, sleep and his own tampering. A saved stop is a complete overlap, and the configured cap is restored after any test bypass. Interruption mid-render, a >25-record source and a mid-write are proven safe, not assumed. What fails him: anything needing him to watch, nudge or re-run; any recount; any record that lied.
