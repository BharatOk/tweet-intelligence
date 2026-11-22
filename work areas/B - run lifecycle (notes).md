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
- **NOTRUN - interruption mid-write, the rendering transition, the genuine >25-record gate and a production mid-write.**
- **OPEN - resume/continuation still reads the checkpoint object, not the journal** (OF-106/OF-121).
- **OF-184 code reconciliation (2026-11-20, read-only source audit - no speculative change landed).** The backend `needs_explicit_resume` flag the ledger row asks for is ALREADY effectively present in the shipped code: `extension/src/worker.ts:780,819,824` returns `{status:'paused', coalesced:true}` for a coalesced self-paused run; `OverviewTab.tsx:82` derives `isPaused` from `status.active_run.status==='paused'`; the Resume control exists at `OverviewTab.tsx:271-279` wired in `shell.ts:310`. Adding a second flag would be a no-op. Backend/UI-half is therefore built, not missing. What remains genuinely open: a browser-live repro against the INSTALLED dist (blocked while the soak owns the single browser stream, D-068) and honest confirmation the paused→Resume path is user-visible. Counsel 9.5 direction (from OF-184 row): surface coalesced-paused + explicit Resume, do NOT auto-resume (breaks Pause stickiness).
- **OPEN - a dead collector is only failed by the 35-minute watchdog**; no startup checkpoint probe.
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

1. **Prove interruption and rendering-transition honesty** without needing his window; keep NOTRUN until reproduced.
2. **Genuine >25-record source and production mid-write gates.**
3. **Move resume/continuation onto the journal** (OF-106/OF-121); checkpoint object only as fallback.
4. **Checkpoint probe on worker startup** so a dead collector becomes `lost` in seconds, not 35 minutes.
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
