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
- **Automatic daily backup** (resolved 2026-11-18, proven unattended 2026-11-19). It was believed unsafe to schedule because `DatabaseOwner.backup` closed and reopened the live connection. That is no longer the mechanism: the copy runs on a cursor with its own read transaction, and the scheduler's backup thread has been calling `backup_if_due` every 15 minutes all along. What was actually missing was proof. **The natural boundary was observed 2026-11-19:** the unattended run fired at **00:02:51** (the first 15-minute tick after local midnight, one snapshot per local day), wrote `backup_20261119_050155_271207.duckdb`, and finished at **00:07:24** during the LLM drain with the receipt byte-exact (`receipt_size=600322048 file_size=600322048`). **5** backups on disk under `max_backups=7`, nothing pruned early, and the snapshot opens read-only with sane content: 1,315 tweets, 31 articles, 840 transcripts, 915 videos, 145 threads, 125 boxed tracks, 572.5 MiB.
- **Retention was a count, not a disk budget** (fixed `d2df986`). Keeping seven copies of an archive that keeps growing is several gigabytes on a laptop with ~5 GB free; the preflight also reserved only 10 MB, so a backup could take the archive below its own resume floor. Retention now stops at three times the archive size (2 GiB floor) and the preflight reserves the 1 GiB resume floor.
- **The backup window was measured at 219.5 s** for a 593 MB snapshot during an active drain (2026-11-18), replacing the earlier 414 s figure; `tools/queue_load_backup_window_check.py` remains available for a scripted re-measurement.
- **Packaging is NOTRUN** - installer, self-start after reboot, no console window; explicitly outside the A-F rebuild map.
- **The whole-family RAM target is deferred by design** (last in the D-003 order) and must never be reached by degrading retrieval or concurrency.

## 7. Solutions archive

- **[TESTED - PASS] Verified backup with row counts.** `last_verified_backup.json` records counts; a backup that has never been restored is a rumour.
- **[TESTED - PASS] Verified-cache-only disk cleanup.** Tool runtimes, pip/npm caches, browser Cache/Code Cache and temp dirs only; no collected data touched; work continued immediately after.
- **[TESTED - PASS] Backup on a copy for rehearsal.** Rehearsals (drain dry run, index measurements) run against a backup copy because the live archive is locked by Core - which also proves the backup is usable for real work.
- **[ACTIVE] Thresholds 512 MiB / 1 GiB / 5 GiB.** Preserved constants; they are the app's own guardrail, not a suggestion.
- **[TESTED - PASS] Automatic daily backup** (`backup_if_due`, scheduler backup thread): one verified snapshot per local day, failures stay eligible, proven during an active drain (219.5 s, 593 MB, exact receipt).
- **[TESTED - PASS] Retention bounded by count and size** (`d2df986`): at most `max_backups` and at most three times the archive size, never pruning the newest verified copy.
- **[TESTED - PASS] A backup reserves the archive's operating headroom:** the preflight requires the copy plus the 1 GiB resume floor, so a snapshot can never leave the live archive unable to write.
- **[DEFERRED] RAM tuning and packaging.** Last by his explicit order.

## 8. Decision log (area)

- **A backup is not real until restored and verified.**
  - Reasoning: an unverified snapshot is exactly the comfortable lie he hates; row counts make it falsifiable.
  - Alternatives: trust the file size (rejected - proves nothing about content); trust the exit code (rejected - a partial copy exits 0).
  - Status: firm.
- **Disk cleanup is cache-only and autonomous.**
  - Reasoning: his directive is to clear verified reclaimable caches and keep going, not to stop and ask. Collected data is never a candidate.
  - Alternatives: ask him (rejected - he explicitly said not to); delete old backups (originally rejected - data loss). **AMENDED 2026-11-23 (user-verbatim):** "Any old backup ... if you think that they can't be possibly needed in the future for anything at all, then please delete them." So deletion of backups that cannot possibly be needed is now allowed; collected live data and evidence-referenced backups are still never candidates. Applied same day: deleted the interrupted `.tmp_backup_20261123_050235_646312` + 3 unreferenced old backups (Nov 19 003428 / Nov 21 081429 / Nov 22 051247) = ~2.38 GB; KEPT the newest verified backup (Nov 23 051237, receipt resolves) + 2 evidence-cited backups (Nov 18 233004, Nov 19 050155). Detail: `work areas\F - operations (notes).md`.
  - Status: firm (D-042), amended 2026-11-23.
- **RAM last, and never at the cost of the product.**
  - Reasoning: his own ordering; a leaner process that retrieves worse is a net loss.
  - Alternatives: aggressive model unloading / prepacking / checkpoint shortcuts (rejected - closed paths).
  - Status: firm (D-003).
- **Retention is bounded by count and by size.**
  - Reasoning: the archive grows, so "keep seven" is not a disk policy - it is a promise to fill the laptop. Three times the archive (2 GiB floor) keeps a real recovery window and stays proportional to what is being protected. The newest verified copy is never a candidate.
  - Alternatives: count only (rejected - unbounded growth); a fixed byte cap (rejected - wrong on both a small and a large archive); one copy (rejected - a single corrupt copy is no window at all).
  - Status: firm.
- **A backup reserves the archive's operating headroom.**
  - Reasoning: the preflight's job is not "will this copy fit" but "will the archive still be able to write afterwards". Reserving only 10 MB let a backup leave the archive below its own 1 GiB resume floor.
  - Alternatives: 10 MB margin (rejected - the defect); no preflight (rejected - a half-written copy on a full disk); a percentage (rejected - the floor is a documented constant, not a ratio).
  - Status: firm.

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

- **Prove the scheduled backup unattended after the next restart** (`d2df986` is tested, not yet live): one daily snapshot taken by the scheduler itself, pruned by size, receipt matching the file. **DONE 2026-11-19** - fired 00:02:51, finished 00:07:24, byte-exact receipt, 5 backups retained, snapshot readable.
- **Live re-measurement of the backup window under queue load** (`tools/queue_load_backup_window_check.py`); 219.5 s measured once during a drain.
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
