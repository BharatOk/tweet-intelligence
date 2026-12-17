# Work Area B - run lifecycle

> **Unified Authoritative Work Area Document** (merged from `B - run lifecycle (intelligence).md` + `B - run lifecycle (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-17 — Mega-Wave 69 `e721c11` Loop 10 `8.2/10` → Mega-Wave 70, `D-118`/`D-119`/`D-120`/`D-123`):**
> - **Waves 64–68.1 (`e53dd5b3` → `644b438`):** Fixed `SyncFromCloud` `runs` schema, `D-022` immutable terminal runs (`409`), deduped `capture-errors`, honest `collector_status`, live `media_vision/drain` runs, `youtube/sync.go` defer crash finalizer.
> - **Mega-Wave 69 (`70a38df` / `e721c11`, Loop 10 `8.2/10`):** Verified live: `enrich_incomplete` records `runs` rows (`3` success rows, `data/task-logs/enrich.log` JSON, `LastTaskResult=0`); zero-success `failed` vs `partial` code verified in `youtube/sync.go` & `media_vision.go`; last 48h `83 success / 15 partial / 1 failed / 1 running`.
> - **Mega-Wave 70 (Closing Loop 10 P0/P1/P2s):** Eliminates `\TweetIntelMediaSync` 30m orphan `ti-core.exe` via `D-123` `ti-bridge.exe --exec-hidden` (Win32 Job Object `KILL_ON_JOB_CLOSE` + hard timeout); adds missing unit tests for `SYNC_INTERRUPTED`, `TRANSCRIPT_FETCH_FAILED`, `VISION_ITEM_FAILED`, and `enrich_incomplete`; marks 404 enrich candidates so they are not re-fetched every 6h; resolves transient stuck `running` run.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area B's durable record. Root: `project intelligence.md`. Sibling: `work areas/B - run lifecycle.md`.
Evidence: `docs/X-SCHEDULED-*`, `docs/X-PAUSED-*`, `docs/X-STAGED-ACK-*`, `docs/X-PRODUCTION-BOUNDARY-*`.

## 1. Standing directives & user standards (area-scoped)

- **D-019 [observation] (B).** Observe the source and pipeline every couple of seconds. Hold or fix the first missed expansion, thread, article or stall without supervision.
- **D-020 [volume] (A/B).** Preserve 200+ observed committed roots across continuation; never replay a verified prefix for a narrow fix.
- **D-021 [observer] (B).** On observation loss, actually pause and verify, retain item/tabs/counts/deadlines, and resume the SAME run after recovery. Expiry is not termination.
- **D-022 [history] (B).** Terminal failed rows are immutable; a successor is an explicit linked retry with the committed cursor.
- **D-023 [stream] (B/G).** One browser command stream. Read files/HTTP during observation; pause before separate inspection; then resume the same run.
- **D-024 [saved-stop] (B).** Bypass only the tests that need it; preserve complete checkpoints; restore and verify production stopping and the configured cap afterwards.
- **D-027 [network] (A/B).** Pause online budgets, retain state, recover; a responsive Stop during an outage; never an end or logout from an outage.
- **D-033 [attribution] (B).** Confirmed human actions (Wi-Fi, minimization, notice, restoration) are not app faults without new evidence.
- **D-034 [iteration] (A/G).** Never reload an active run for convenience.

## 2. Area overview (his terms)

It runs in the morning without him. He comes back to a truthful account of what happened - what was collected, what was skipped, what failed and why - and a failed run can be retried without corrupting or re-scraping what already succeeded.

This area is where he judges engineering quality most directly. His own standard: "substrate difficulty explains 2-3x, the rest is the model" - shortcuts here are visible to him instantly.

## 3. What "Done" looks like to him & how things are supposed to work

- The 07:00 run starts with nobody involved, and when he bothers to look he gets one truthful line: what ran, what arrived, what failed and why.
- A failed row stays failed and immutable; a linked successor resumes exactly where it stopped, with the committed cursor and the roots already collected preserved.
- Pause and resume continue the same run; an expired deadline is not a termination.
- Nothing is ever silently restarted, re-scraped or recounted. His words for the class: a run that "stops and restarts from the top, silently re-scraping the same tweets", and his conclusion from seeing one - "this one visible bug implies many more similar uncaught mistakes". That is why this area's bar is behavioural, not a pass/fail ticket.
- Delivery of what was already collected survives restarts, sleep and his own tampering; the outbox is a receipt, not a hope.
- A saved stop is a complete overlap, not a dedup opportunity, and the configured cap is restored after any test bypass.
- Interruption mid-render, a source over 25 records, and a production mid-write are proven safe rather than assumed.
- He comes back after days away and the record of what happened while he was gone is complete, without him asking.
- What he would call a failure: anything that needs him to watch, nudge or manually re-run; any recount; any run record that turns out to have lied.

## 4. All user standards

- Terminal failed rows are immutable; a retry is a new run linked to the old one, with the committed cursor and prior roots preserved (D-022).
- Pause preserves the item, tabs, counts and deadlines; Resume continues the same run, and expiry is not termination (D-021).
- One browser command stream; pause before separate inspection (D-023).
- 200+ observed committed roots survive continuation; verified prefixes are never replayed for a narrow fix (D-020).
- A saved stop is a complete overlap, not continuation dedup (D-024).
- Counts stay separated by meaning - roots, examined, processed, new, updated, archive - so "saved" can never be confused with "delivered".
- Dispatch is per source, so a YouTube failure can never swallow an X run.
- No state is recounted or re-acknowledged silently, and every recovery path preserves collection-window truth.
- Scheduled runs survive reboot, sleep and a locked machine.
- A productive run that loses an item finishes `partial`; a run that saved nothing fails.

## 5. Requirements & constraints

**Hard requirements**
- Stop truth must be durable: `stopped`, `stop_unacknowledged`, `no_local_collector`, `lost` - never a guess.
- A run's saved count comes from the journal (single source), not from a mutable copy.
- ACK/checkpoint persisted before outbox deletion; a partial source cannot advance the complete cursor.
- Terminal rows immutable; retry is a new linked run.

**Functional**
- Scheduler triggers at the configured time with an explicit offset, survives reboot/sleep/lock.
- Pause/resume, stop/acknowledge, linked retry, reconciliation on startup.
- Per-source dispatch; YouTube failure cannot starve or abort X.
- Counts separated by meaning; run summary derived from events.
- Dead-collector detection: a worker that dies mid-run is reconciled, not left `running` forever.

**Non-functional**
- Works minimized/inactive; no focus theft; no user-window state change.
- No silent restart, no re-scrape, no recount.
- A 25+-record source and a mid-write interruption are safe by construction, not by luck.

**Non-negotiables**
- Never fabricate stop/complete state; never clear an acknowledgement the user has not given.
- Never replay a verified prefix; never re-acknowledge silently.

**Soft preferences**
- Marked partial over a failed run when material was saved.
- Bounded waiting over blocking; the queue and runs keep working while a long process finishes.

## 6. Problem landscape

**Resolved**
- A productive run terminalising as `failed` because one item failed (`d40ba7a`) - now `partial`; the failed item stays in errors and the linked retry can re-attempt it.
- A lost run wearing a stopped costume - Pattern 3 (`3a3f2bf`): `xStopReport()` returns `stop_acknowledged` / `stop_unacknowledged` / `no_local_collector`; `reconcileLostXRuns()` marks a worker-dead run `lost`.
- A detail dispatch failure with no cause - Pattern 2 (`e3c3de8`): `cause_code` + `retryable`, query strings stripped.
- Stop truth that died with the worker - Pattern 1 (`a812d26`): the journal survives a worker restart, so a stop that was requested but not acknowledged reads `stop_unacknowledged`, never `stopped`.
- Pattern 1's prerequisite (`764e60e`): `extension/src/runJournal.ts`, one append-only journal per run in its own IndexedDB database, whose `replayJournal` is the single derived truth - saved = committed, an unacknowledged stop never reads `stopped`, a stale run reads `lost`, and a terminal summary that disagrees with the events is reported as `divergence`. It was deliberately landed **without** touching `worker.ts`, which is exactly the ordering Littlebird required for that window; the wiring came later in `a812d26`.
- Reconciliation overwriting a terminal event - `reconcileLostXRuns` will not mark lost when the journal holds a terminal event.
- Observer cancellation replaying verified work - Pause now preserves source and deadlines.

**Unresolved**
- **Interruption mid-write, the rendering transition, the genuine >25-record gate and a production mid-write** are NOTRUN. The truthful-state-on-return bar is the one he judges hardest.
- **Resume/continuation still reads the checkpoint object**, not the journal (OF-106/OF-121), so a resume can disagree with the journal's derived truth.
- **A dead collector is still only failed by the 35-minute watchdog** (Claude's Oct-13 review). Automatic resume needs a checkpoint probe on worker startup; not built.
- **Rejected outbox batches replay every 2 minutes forever** (Claude's review). A permanently rejected batch should become a terminal, named failure, not an infinite replay.

## 7. Solutions archive

- **[TESTED - PASS] Per-source dispatch.** A YouTube failure cannot swallow an X run.
- **[TESTED - PASS] Pause/resume preserving item, tabs, counts, deadlines.** Expiry is not termination.
- **[TESTED - PASS] Linked retry with committed cursor.** Old run immutable; successor resumes.
- **[TESTED - PASS] Durable ACK before outbox deletion.** The outbox is a receipt.
- **[TESTED - PASS] Journal-derived stop truth** (`a812d26`), pinned by `extension/src/worker.journal.test.ts` (8 tests).
- **[TESTED - PASS] Partial run on partial success** (`d40ba7a`).
- **[ACCEPTED] Counts separated by meaning.** "saved" can never stand for "delivered".
- **[ABANDONED] Auto-resume of a dead collector by restarting the run.** Rejected - it re-scrapes and recounts; the honest fix is a checkpoint probe plus a `lost` state.
- **[UNTESTED] Checkpoint probe on worker startup.** Claude's suggested shape; still the right one for OF-106/OF-121.

## 8. Decision log (area)

- **A partial run is `partial`, not `failed`.**
  - Reasoning: failing the run erased the success and hid what was collected. He prefers a marked partial; the failed item remains visible and retryable.
  - Alternatives: fail the run (rejected - erases success); silently drop the item (rejected - a lie).
  - Drove: Assistant, validated live. Status: firm.
- **Stop truth comes from the journal, not from memory or a mutable field.**
  - Reasoning: a worker can die between "stop requested" and "stop acknowledged"; the only honest answer is `stop_unacknowledged`. A comfortable `stopped` is the exact class he hates.
  - Alternatives: trust the last written field (rejected - survives a crash as a lie); infer from tab state (rejected - tabs outlive workers).
  - Status: firm.
- **Typed dispatch outcomes before the journal.**
  - Reasoning: the journal needs an event vocabulary; typed outcomes give it one. Littlebird ordered Pattern 3 -> 2 -> 1 for this reason.
  - Status: firm (shipped).
- **Never mark a run lost when a terminal event exists.**
  - Reasoning: reconciliation is a guess; a recorded terminal event is evidence. Evidence wins.
  - Status: firm.
- **Keep per-source dispatch.**
  - Reasoning: a shared dispatch made a YouTube failure able to abort an X run, which is a silent loss across sources.
  - Status: firm.

## 9. Do not revisit

- Observer restart or exact-anchor requirement. Hard no.
- Replaying a verified prefix for a narrow fix. Hard no (D-020).
- Partial-as-complete / queued-as-saved. Hard no.
- Restoring or focusing a minimized user window to make a run work. Hard no.
- Silent restart/re-scrape/recount. Hard no.
- Automatic resume that restarts the run from the top. Hard no - superseded by checkpoint-probe + `lost`.

## 10. What was understood but not said

- He does not want a run log he must interpret. One truthful line is the product surface of this area.
- He is more harmed by a silent re-scrape (double work, duplicate rows, broken trust) than by an honest failure he can retry.
- "Unattended" includes his own interference: sleep, reboot, locked screen, closing a tab, losing Wi-Fi. The run must survive him, not require him.
- A run that saved real material but lost one item is a success with a defect, not a failure - and he will notice which framing the app chooses.
- His hardest judgment is on return: does the record match what actually happened? Any divergence is the failure, even if the data is fine.

## 11. Open loops / tasks / jobs

- **Prove interruption and rendering-transition honesty.** Known: state machine exists. Unknown: behaviour when the renderer is replaced mid-write. Next: reproduce without his window; record NOTRUN until then.
- **Genuine >25-record source and production mid-write gates.** Not run.
- **Move resume/continuation onto the journal** (OF-106/OF-121). Known: journal holds terminal truth. Next: replay the journal on resume, keep the checkpoint object only as a fallback.
- **Checkpoint probe at worker startup.** Turns a 35-minute watchdog into a fast, honest `lost`.
- **Terminal-ise a permanently rejected outbox batch.** Replace the 2-minute infinite replay with a named failure and a manual retry.

## 12. Shared language (area)

- **Root** - a timeline candidate; descendants and updates are not roots.
- **ACK** - durable receipt/checkpoint; the outbox is not deleted before it.
- **Outbox** - retained delivery queue in IndexedDB.
- **Saved stop** - a stop where the collected set completely overlaps what was already stored.
- **Linked retry** - a successor run with immutable prior history.
- **Journal** - append-only per-run event log; single derived truth for saved/stopped/lost.
- **Divergence** - a terminal summary that disagrees with the journal's events.
- **Lost** - worker dead, run not terminal; must never read as stopped.

## 13. Quality fingerprint (observed)

- Run work is judged behaviourally: "would this lie to him on return?" precedes "does it pass?".
- Depth: state machines, IndexedDB durability, ACK ordering, reconciliation races are discussed directly.
- What worked: naming the exact lie class and proving the fix with a live run id and journal sequence.
- What he pushed back on: any recount, any silent restart, any green build presented as run proof.

## 14. Conversation tone & relationship map (area)

- He leads with the experience of returning to a broken record; the assistant translates that into state-machine invariants.
- Feedback is a concrete anecdote ("it stopped and restarted from the top"), and he generalises immediately ("this one visible bug implies many more similar uncaught mistakes").
- He accepts NOTRUN with a named reason; he does not accept an unproven PASS.
- Register: blunt, specific, low tolerance for ceremony.

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area B's live state and next actions. Definition: `work areas/B - run lifecycle.md`.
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
- **2026-12-16 (Waves 55–56 `25e0963`/`d140d35`):** `runs.go` enforces D-022 terminal run immutability (`409 RUN_ALREADY_TERMINAL`) and skips duplicate `capture-errors` inserts (incrementing `occurrences`); `DiagnosticsView.tsx` treats `'cancelled'` as terminal; `/v1/status` derives live `x_state`/`youtube_state` via `deriveSourceState`.

## Live State Snapshot (2026-12-17 — Mega-Wave 69 `e721c11` Loop 10 `8.2/10` → Mega-Wave 70)
- **Run Lifecycle Health (Loop 10 Live):** Last 48h distribution = **83 success, 15 partial, 1 failed, 1 running** (`run_20261217_040913_6a4c09` in-flight during audit window); `enrich_incomplete` live-verified (`3` success rows in `runs`, `data/task-logs/enrich.log`, `LastTaskResult=0`); zero-success `failed` status code verified in `youtube/sync.go` & `media_vision.go`.
- **Mega-Wave 70 Closures:** Adds unit tests for `SYNC_INTERRUPTED` defer finalizer, `TRANSCRIPT_FETCH_FAILED`, `VISION_ITEM_FAILED`, and `enrich_incomplete`; skips repeated 404 enrich candidates; wraps all 7 scheduled tasks in `D-123` `ti-bridge.exe --exec-hidden` (Win32 Job Object `KILL_ON_JOB_CLOSE` + hard timeout) so timed-out `MediaSync` never leaves an orphan `ti-core.exe` without a `runs` row.
