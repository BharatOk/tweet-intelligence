# Work Area F - Operations, backups, resources (RAM/disk) & packaging (Project & Session Notes)

Owning file for Area F's live state and next actions. Definition: `work areas/F - operations (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`.

## 1. Project identity (area)

The part that must never be noticed: verified restorable backups, disk that never gets critical, memory that stays inside the machine's envelope, and packaging that starts after a reboot without him.

## 2. Goals register (area)

**Explicit:** backups that restore and are verified by row counts; disk never near-full; only verified reclaimable caches cleared, autonomously (D-042); RAM last and never at the cost of retrieval or concurrency (D-003); packaging that self-starts without a terminal.
**Implicit:** success is the absence of an event, not a dashboard; one provable restore beats nightly unverified copies; disk dialogs are his least tolerable interruption; he would rather the app run heavier than answer worse.

## 3. Current state

- **PASS - archive-scale backup proven and verified by row counts**; latest verified snapshot `backup_20261118_233004_708613` (also `backup_20261118_152136_394847`, `_150606`, `_151439`, `_20261112_145401`).
- **PASS - disk healthy:** 5.24 GB free after verified cache cleanup only; above the 1 GiB resume floor, near the 5 GiB warn line - watch it, clear caches only.
- **PASS - backups are usable for real work:** all drain rehearsals and index measurements run against backup copies because the live 954 MB archive is locked by Core.
- **NOTRUN - automatic scheduled backup.** Blocked on a mechanism defect, not a decision: `DatabaseOwner.backup` closes and reopens the connection and can invalidate in-flight cursors.
- **NOTRUN - packaging** (installer, self-start after reboot, no console window).
- **DEFERRED - whole-family RAM target** (last by D-003), and the DuckDB ceiling step-down 512 -> 384 -> 256 after one clean backup-plus-build cycle.

## 4. Requirements, standards & constraints

**Hard requirements:** verified restore with row counts; live connection never replaced by a backup; thresholds 512 MiB / 1 GiB / 5 GiB; cache-only cleanup.
**All user standards**
- Backups are independent snapshots; they never replace the live connection or wait on YouTube work.
- A backup is not real until restored and verified (`last_verified_backup.json` with row counts).
- Stop 512 MiB / resume 1 GiB / warn 5 GiB - preserved.
- Clear only verified reclaimable caches, with no data loss, without asking (D-042).
- RAM last; never trade retrieval or concurrency for a number (D-003).
- His laptop is production: nothing scheduled, packed or checkpointed may degrade it for him.
- Packaging: installable, self-starting, no terminal, no console window.
**Functional:** on-demand backup; restore-to-identical proof; a schedule that can run unattended once safe; backup never invalidates in-flight readers.
**Non-functional:** no CPU/heat surprise; memory inside the envelope; disk headroom maintained silently.
**Non-negotiables:** never delete collected data to free space; never present an unverified backup; never trade product quality for RAM.
**Soft preferences:** measured cleanup over asking him; defer RAM/packaging polish rather than touch product behavior.

## 5. Decisions log (area)

- **A backup is not real until restored and verified.** Counts make it falsifiable. Firm.
- **Disk cleanup is cache-only and autonomous.** His directive is to clear verified caches and continue; collected data is never a candidate. Firm (D-042).
- **RAM last, never at product cost.** His ordering; leaner-but-worse is a net loss. Firm (D-003).
- **Backups must not replace the live connection.** That is why the automatic schedule is still off; fix first. Firm.
- **Rehearse on a backup copy.** The live archive is locked by Core; a copy also proves the backup is usable. Firm.

## 6. Do not revisit register

- Deleting collected data or old archives to free space. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts. Hard no.
- Unverified backup presented as a restore point. Hard no.
- RAM ahead of product work. Hard no.
- Asking him about routine disk cleanup. Hard no (D-042/D-062).

## 7. Open questions & next steps

1. **Make backup safe to schedule:** stop `DatabaseOwner.backup` from replacing the live connection (or make readers snapshot-safe); then prove a scheduled backup during an active run and enable it.
2. **Live backup-window re-measurement under queue load** (`tools/queue_load_backup_window_check.py`); earlier measurement was 414 s.
3. **Packaging** - installer, self-start after reboot, no console window (NOTRUN, outside the A-F map).
4. **Keep the restore proof current** after every schema change.
5. **Disk watch:** 5.24 GB free; verified caches only when it drops; never collected data.
6. **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle, with numbers (shared with Areas C/E).

## 8. User context & working style (area)

He raises operations only when something reaches him - a dialog, a slow machine, a lost file. He wants numbers when a risk is named and silence when there is none. He accepts a plainly deferred RAM target; he does not accept an unstated risk.

## 9. Quality fingerprint (area)

- Backup claims accepted only with counts and a restore.
- Depth: DuckDB connection lifecycle, cursor invalidation, Windows scheduled tasks, disk accounting.
- Proactivity: report headroom and the backup defect before he meets them.
- Push-back: no "disk is fine" without numbers; no RAM work before the product.
- Format: MiB/GB figures, backup file names, durations.
- Tone: practical, numbers-first, no ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

He never worries about it, and it is measured by what never reaches him. A backup taken at archive scale restores to an identical archive - row counts, vectors and all - provable because verification records counts instead of asserting success. Backups run on demand and on schedule without disturbing a running collection, replacing the live connection, or waiting on YouTube work. His disk never approaches critical; when space is needed only verified reclaimable caches are cleared and nothing collected is lost. Memory stays sane on a machine he also uses for business, and if RAM is the last thing still wrong that is acceptable - trading retrieval quality, capture fidelity or concurrency for a RAM number is not. His machine is his office: nothing may hog it, heat it or surprise him on a call. Failures to him: a backup never restored, a disk that reached critical without warning, an app that eats his laptop to look efficient.
