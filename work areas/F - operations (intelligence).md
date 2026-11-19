# Work Area F - Operations, backups, resources (RAM/disk) & packaging (Project Intelligence)

Owning file for Area F's durable record. Root: `project intelligence.md`. Sibling: `work areas/F - operations (notes).md`.
Evidence: `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`, `docs/LIVE-INTERACTION-CHECKS.md`.

## 1. Standing directives & user standards (area-scoped)

- **D-042 [disk] (F).** When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking; then proceed without stopping.
- **D-003 [project] (global, lands here).** RAM comes LAST. Never trade retrieval quality, capture fidelity or concurrency to hit a RAM number.
- **D-012 [git] (global).** Commit/push each intended change, named files only; the working tree carries pre-existing dirty work plus pure CRLF noise, so never mass-stage.
- **D-028 [database] (C, touches F).** A backup never opens a second owner; it goes through Core's own backup path.

## 2. Area overview (his terms)

He never worries about it. Backups exist and actually restore; his disk is never near-full; the app does not quietly eat his machine.

This area's success is measured by what never reaches him - no "disk full" dialog, no lost archive, no fan spinning up during a call.

## 3. What "Done" looks like to him & how things are supposed to work

He never worries about it. That is the whole standard, and it is measured by what never reaches him.

- A backup taken at archive scale restores to an identical archive - row counts, vectors and all - and he can prove that because verification records the counts rather than asserting success.
- Backups run on demand and on schedule without disturbing a running collection, without replacing the live connection and without waiting on YouTube work.
- His disk never approaches critical. When space is needed, only verified reclaimable caches are cleared, and nothing he collected is lost to make room.
- Memory stays in a sane envelope while the app is doing real work on a machine he also uses for his business.
- If memory is the last thing that is still wrong, that is acceptable for a while. Trading retrieval quality, capture fidelity or concurrency to hit a RAM number is not.
- His machine is his office. Nothing here may hog it, heat it up or surprise him while he is on a call.
- What he would call a failure: a backup that exists but has never been restored, a disk that got to critical without warning, an app that eats his laptop to look efficient.

## 4. All user standards

- Backups are independent snapshots: they must not replace the live connection or wait on YouTube work.
- A backup is not real until it has been restored and verified; verification writes `last_verified_backup.json` with row counts.
- Preserved thresholds: stop at 512 MiB free, resume at 1 GiB, warn at 5 GiB.
- When disk is needed, clear only verified reclaimable caches with no data loss (D-042).
- RAM work comes LAST and never changes retrieval or concurrency to hit a number (D-003).
- His laptop is production. Nothing may be scheduled, packed or checkpointed in a way that degrades it for him.
- Packaging keeps the app installable and self-starting after a reboot without a terminal, a console window or a manual step.

## 5. Requirements & constraints

**Hard requirements**
- Backup verification writes row counts; an unverified backup is never reported as good.
- The live connection is never replaced by a backup operation, and a backup never waits on YouTube ingest.
- Disk thresholds 512 MiB stop / 1 GiB resume / 5 GiB warn are preserved.
- Only verified reclaimable caches are ever cleared.

**Functional**
- On-demand backup, restore-to-identical proof, and a schedule that can run without his involvement.
- Backup must not invalidate in-flight readers (the reason automatic scheduling is not yet enabled).
- Packaging: installable, self-starting after reboot, no terminal, no console window.

**Non-functional**
- No CPU/heat surprise during his working day; no window, prompt or dialog.
- Memory inside the machine's envelope; DuckDB ceiling 512 MB standing.
- Disk headroom maintained without him noticing.

**Non-negotiables**
- Never delete collected data to make room.
- Never present an unverified backup as a restore point.
- Never trade retrieval quality or capture fidelity for a RAM number.

**Soft preferences**
- Prefer a measured, verified cleanup over asking him about disk.
- Prefer deferring RAM/packaging polish over touching product behavior.

## 6. Problem landscape

**Resolved**
- Archive-scale backups proven and verified by row counts rather than assertion - the standing restore proof.
- Disk pressure handled by verified cache cleanup only, with the app continuing afterwards (D-042), no data loss and no question to him.
- Memory ceiling work landed in Area C (512 MB + streaming backstop + eviction) so the app no longer OOMs under a real archive.

**Unresolved**
- **No automatic daily backup.** `run_daily_backup` only runs on click. Calling it from the scheduler is risky as written: `DatabaseOwner.backup` closes and reopens the connection, which can invalidate in-flight search cursors that read in batches without holding the lock. Fix the mechanism before scheduling it.
- **The backup window was measured at 414 s** during an early check, and a live re-measurement under active queue load is still owed (`tools/queue_load_backup_window_check.py`).
- **Packaging is NOTRUN** - installer, self-start after reboot, no console window; explicitly outside the A-F rebuild map.
- **The whole-family RAM target is deferred by design** (last in the D-003 order) and must never be reached by degrading retrieval or concurrency.

## 7. Solutions archive

- **[TESTED - PASS] Verified backup with row counts.** `last_verified_backup.json` records counts; a backup that has never been restored is a rumour.
- **[TESTED - PASS] Verified-cache-only disk cleanup.** Tool runtimes, pip/npm caches, browser Cache/Code Cache and temp dirs only; no collected data touched; work continued immediately after.
- **[TESTED - PASS] Backup on a copy for rehearsal.** Rehearsals (drain dry run, index measurements) run against a backup copy because the live archive is locked by Core - which also proves the backup is usable for real work.
- **[ACTIVE] Thresholds 512 MiB / 1 GiB / 5 GiB.** Preserved constants; they are the app's own guardrail, not a suggestion.
- **[DEFERRED] Automatic scheduled backup.** Blocked on the connection-replacement defect above, not on a decision.
- **[DEFERRED] RAM tuning and packaging.** Last by his explicit order.

## 8. Decision log (area)

- **A backup is not real until restored and verified.**
  - Reasoning: an unverified snapshot is exactly the comfortable lie he hates; row counts make it falsifiable.
  - Alternatives: trust the file size (rejected - proves nothing about content); trust the exit code (rejected - a partial copy exits 0).
  - Status: firm.
- **Disk cleanup is cache-only and autonomous.**
  - Reasoning: his directive is to clear verified reclaimable caches and keep going, not to stop and ask. Collected data is never a candidate.
  - Alternatives: ask him (rejected - he explicitly said not to); delete old backups (rejected - data loss).
  - Status: firm (D-042).
- **RAM last, and never at the cost of the product.**
  - Reasoning: his own ordering; a leaner process that retrieves worse is a net loss.
  - Alternatives: aggressive model unloading / prepacking / checkpoint shortcuts (rejected - closed paths).
  - Status: firm (D-003).
- **Backups must not replace the live connection.**
  - Reasoning: it invalidates in-flight readers, which is why the automatic schedule is still off. The mechanism gets fixed before the schedule is enabled.
  - Status: firm; the fix is open.

## 9. Do not revisit

- Deleting collected data or old archives to free space. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts to look lean. Hard no.
- Presenting an unverified backup as a restore point. Hard no.
- Reordering RAM ahead of product work. Hard no (D-003).
- Stopping to ask him about routine disk cleanup. Hard no (D-042/D-062).

## 10. What was understood but not said

- "Never worries about it" means the absence of an event, not the presence of a dashboard. A backup UI would be a symptom.
- He values restorability over backup frequency: one provable restore beats nightly unverified copies.
- Disk warnings are his least tolerable interruption because they arrive while he is working on something else.
- He would rather the app run a little heavier than answer worse; RAM is genuinely last, not a polite deferral.
- Packaging matters to him only as "it still starts after a reboot without me".

## 11. Open loops / tasks / jobs

- **Make the backup safe to schedule**, then schedule it: stop `DatabaseOwner.backup` from replacing the live connection (or make readers snapshot-safe), prove a scheduled backup during an active run, and only then enable it.
- **Live re-measurement of the backup window under queue load** (`tools/queue_load_backup_window_check.py`).
- **Packaging:** installer, self-start after reboot, no console window - NOTRUN.
- **Keep the restore proof current** after every schema change.
- **Disk headroom watch:** currently 5.24 GB free (above the 1 GiB resume floor, near the 5 GiB warn line) - verified caches only when it drops.

## 12. Shared language (area)

- **Verified backup** - a snapshot that has been restored and compared by row counts; recorded in `last_verified_backup.json`.
- **Backup window** - the wall-clock span a backup holds resources; measured, not assumed.
- **Reclaimable cache** - a store that can be rebuilt with no data loss (tool runtime, pip/npm cache, browser cache, temp dir).
- **Thresholds** - 512 MiB stop / 1 GiB resume / 5 GiB warn.
- **Packaging** - installable, self-starting, console-free deployment.

## 13. Quality fingerprint (observed)

- Backup claims were only accepted with counts and a restore, never with an exit code.
- Depth: DuckDB connection lifecycle, cursor invalidation, Windows scheduled tasks, disk accounting.
- What worked: measure the window (414 s), then decide; clean verified caches and keep working.
- What he pushed back on: unverified backups, "disk is fine" without numbers, and RAM work before the product.

## 14. Conversation tone & relationship map (area)

- He raises operations only when something reaches him (a dialog, a slow machine, a lost file). The assistant keeps it from reaching him.
- Feedback is a consequence ("this is my office machine"), not a spec.
- He accepts a deferred RAM target stated plainly; he does not accept silence about a risk.
- Register: practical, numbers-first, zero ceremony.
