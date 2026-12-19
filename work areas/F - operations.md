# Work Area F - operations

> **Live Status (2026-12-19 - Mega-Wave 102 @ `78a24d74` (`BIN_SHA`), source `2349049f` · Loop 29 P2/P3 closed):**
> - **Wave 101A (`D-134`) closures:** restore rehearsal `7/7` exact; `cloud_trigger.log` `64 B` & `daily_backup.log` `2,511 B` clean UTF-8; `\TweetIntelCloudTrigger` `rc=0`; `\TweetIntelDailyBackup` uses `ti-bridge.exe` + `-Hidden` + `-no-register-task`; stale `errors.log`/`windowless.log` deleted.
> - **Mega-Wave 102:** `media_sync.log` `9,791 B`; `wakeTimeout=60s`; `/health` upstream dial+probe capped at `500ms` (200 in `96 ms` with Core asleep); 10/10 loopback requests `200` during concurrent `backfill-vectors`+`drain-llm` (max `455 ms`, 0 timeouts); 7/7 SQLite backups `quick_check=ok`; 8/8 tasks `Hidden=True` (7 via `--exec-hidden`, bridge `HWND=0`).
> - **Known gap:** cold-start/reboot & packaging e2e gates NOT RUN.

## 1. Standing directives & user standards (area-scoped)

- **D-042 [disk] (F).** When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking; then proceed without stopping.
- **D-003 [project] (global, lands here).** RAM comes LAST. Never trade retrieval quality, capture fidelity or concurrency to hit a RAM number.
- **D-012 [git] (global).** Commit/push each intended change, named files only; the working tree carries pre-existing dirty work plus pure CRLF noise, so never mass-stage.
- **D-028 [database] (C, touches F).** A backup never opens a second owner; it goes through Core's own backup path.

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
- Memory inside the machine's envelope; RSS stays under the `< 50 MiB` active budget.
- Disk headroom maintained without him noticing.

**Non-negotiables**
- Never delete collected data to make room.
- Never present an unverified backup as a restore point.
- Never trade retrieval quality or capture fidelity for a RAM number.

**Soft preferences**
- Prefer a measured, verified cleanup over asking him about disk.
- Prefer deferring RAM/packaging polish over touching product behavior.

## 9. Do not revisit

- Deleting collected data or old archives to free space. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts to look lean. Hard no.
- Presenting an unverified backup as a restore point. Hard no.
- Reordering RAM ahead of product work. Hard no (D-003).
- Stopping to ask him about routine disk cleanup. Hard no (D-042/D-062).

## 11. Open loops / tasks / jobs

- **Prove the scheduled backup unattended after the next restart** (`d2df986` is tested, not yet live): one daily snapshot taken by the scheduler itself, pruned by size, receipt matching the file. **DONE 2026-11-19** - fired 00:02:51, finished 00:07:24, byte-exact receipt, 5 backups retained, snapshot readable.
- **Live re-measurement of the backup window under queue load** 219.5 s measured once during a drain.
- **Packaging:** installer, self-start after reboot, no console window - NOTRUN.
- **Keep the restore proof current** after every schema change.
- **Disk headroom watch:** currently 5.24 GB free (above the 1 GiB resume floor, near the 5 GiB warn line) - verified caches only when it drops.

## 7. Open questions & next steps

1. **Deploy and prove the retention fix:** `d2df986` is tested but not live; after the next restart confirm one unattended scheduled backup runs, prunes by size and leaves the receipt matching the file.
2. **Live backup-window re-measurement under queue load** measured 219.5 s for a 593 MB snapshot during the active drain on 2026-11-18.
3. **Packaging** - toolchain + `dist\` + live task/registry are present and verified (see §3, and read-only contract closure in §11 loop 3); the clean-install -> reboot -> self-start -> no-console -> native-host-roundtrip proof is still NOTRUN (reboot/browser out of scope here). Owner: main, maintenance window.
4. **Keep the restore proof current** after every schema change.
5. **Disk watch / BLOCKED BACKUP - RESOLVED, no Bharat decision needed (live 11-23).** The 11-20 guard failure was historical (root cause: free space below `source_size + RESUME_FLOOR_BYTES`, `db_owner.py:502`). Live `/v1/diagnostics` (re-read 2026-11-23 20:24Z): `disk_space.free_bytes = 15,425,339,392` (14.37 GB), `status=ok`; verified receipt matches its file (`_051237_549851`, 640,954,368 B). 11-23 cleanup freed 2.39 GB. Keep the threshold watch only - re-escalate below the 5 GiB warn / 1 GiB floor. Supersedes the 11-20 "Bharat's disk decision only" line.
6. **Ceiling step-down 512 -> 384 -> 256** - clean-cycle precondition now met (11-23 verified backup, zero OOM warnings, 14.37 GB free) RESOLVED Wave 3: keep 512MB (256MB OOMs YouTube search, 384MB OOMs concurrent commits; float16 cut PrivateMemory 1,749->737 MiB). Full plan/numbers in `work areas\C - core.md` §3 / §7 item 3 / §11 loop 4 (shared with Area E §7 item 4). Owner: main, after soak terminal.

## 10. What "Done" looks like to him & how things are supposed to work

He never worries about it, and it is measured by what never reaches him. A backup taken at archive scale restores to an identical archive - row counts, vectors and all - provable because verification records counts instead of asserting success. Backups run on demand and on schedule without disturbing a running collection, replacing the live connection, or waiting on YouTube work. His disk never approaches critical; when space is needed only verified reclaimable caches are cleared and nothing collected is lost. Memory stays sane on a machine he also uses for business, and if RAM is the last thing still wrong that is acceptable - trading retrieval quality, capture fidelity or concurrency for a RAM number is not. His machine is his office: nothing may hog it, heat it or surprise him on a call. Failures to him: a backup never restored, a disk that reached critical without warning, an app that eats his laptop to look efficient.
