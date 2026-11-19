# Work Area B - X run lifecycle, delivery, observation & scheduling (Project Intelligence)

Owning file for Area B's durable record. Root: `project intelligence.md`. Sibling: `work areas/B - run lifecycle (notes).md`.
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
