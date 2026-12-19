# Work Area B - run lifecycle

> **Live Status (2026-12-19 - Mega-Wave 104 @ `64493588` (`BIN_SHA`), source `e5dc0297` · Loop 30: `9.0/10` -> Audit Loop 32 Ready):**
> - **Mega-Wave 104 closures:** `8/8` `\TweetIntel*` tasks `Hidden=True` (`0` direct `powershell.exe`; 7 via `ti-bridge.exe --exec-hidden`, bridge direct `-H=windowsgui`); Bridge `HWND=0`, WS `7.64 MiB` (`< 10 MiB`); all 12 `ti-core.exe` batch/sync subcommands run `BelowNormal`.
> - **Known gates (`NOTRUN`):** live mid-render interruption, genuine >25-record source, and production mid-write interruption gates remain user-gated `NOTRUN`.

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

## 9. Do not revisit

- Observer restart or exact-anchor requirement. Hard no.
- Replaying a verified prefix for a narrow fix. Hard no (D-020).
- Partial-as-complete / queued-as-saved. Hard no.
- Restoring or focusing a minimized user window to make a run work. Hard no.
- Silent restart/re-scrape/recount. Hard no.
- Automatic resume that restarts the run from the top. Hard no - superseded by checkpoint-probe + `lost`.

## 11. Open loops / tasks / jobs

- **Prove interruption and rendering-transition honesty.** Known: state machine exists. Unknown: behaviour when the renderer is replaced mid-write. Next: reproduce without his window; record NOTRUN until then.
- **Genuine >25-record source and production mid-write gates.** Not run.
- **Move resume/continuation onto the journal** (OF-106/OF-121). Known: journal holds terminal truth. Next: replay the journal on resume, keep the checkpoint object only as a fallback.
- **Checkpoint probe at worker startup.** Turns a 35-minute watchdog into a fast, honest `lost`.
- **Terminal-ise a permanently rejected outbox batch.** Replace the 2-minute infinite replay with a named failure and a manual retry.

## 7. Open questions & next steps

1. **Prove interruption and rendering-transition honesty** without needing his window; keep NOTRUN until reproduced (2026-11-23: live Core active_runs=0, no run to interrupt; needs a real browser/run - owner after-build live). Not testable read-only.
2. **Genuine >25-record source and production mid-write gates.** 2026-11-23: >25 cap is code-VERIFIED removed (31-record test passes; legacy Python `core.py` retired under `D-134`), but a real >25-record source and a production mid-write are still NOTRUN - need a real source/run. Owner after-build live.
3. ~~Move resume/continuation onto the journal~~ **CODE DONE 2026-11-23** (OF-106/OF-121): journal MERGE wired into all three resume sites; `worker.resume-journal.test.ts` + full suite green (189/189), tsc clean; adversarial self-review 9/10 in the test header. Design/risk in §3a. REMAINING (owner main): build + dist-sync + installed-dist live repro (restart mid-run, journal kept, checkpoint stale -> confirm no re-scrape/recount and divergence warning if facts conflict). No Area B code work pending unless the live repro finds a gap.
4. **Checkpoint probe on worker startup** so a dead collector becomes `lost` in seconds, not 35 minutes. STILL OPEN; the 35-min deadline/stall watchdog is time-bound by design (D-107 flag in §3a) - mechanism is post-build, do not change now.
5. ~~Terminal-ise a permanently rejected outbox batch~~ **DONE (verified 2026-11-20):** `blocked` quarantine + non-forced automatic replay + explicit-force manual recovery are implemented and test-pinned (see current state above). No further work.

## 10. What "Done" looks like to him & how things are supposed to work

The 07:00 run starts with nobody involved. He comes back to one truthful line: what ran, what arrived, what failed and why. A failed row stays immutable and a linked successor resumes from the committed cursor. Pause/resume continues the same run; expiry is not termination. Nothing is silently restarted, re-scraped or recounted. Delivery survives restarts, sleep and his own tampering. A saved stop is a complete overlap, and the configured cap is restored after any test bypass. Interruption mid-render, a >25-record source and a mid-write are proven safe, not assumed. What fails him: anything needing him to watch, nudge or re-run; any recount; any record that lied.
- **2026-12-16 (Waves 55–56 `25e0963`/`d140d35`):** `runs.go` enforces D-022 terminal run immutability (`409 RUN_ALREADY_TERMINAL`) and skips duplicate `capture-errors` inserts (incrementing `occurrences`); `DiagnosticsView.tsx` treats `'cancelled'` as terminal; `/v1/status` derives live `x_state`/`youtube_state` via `deriveSourceState`.
