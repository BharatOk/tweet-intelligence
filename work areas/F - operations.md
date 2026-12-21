# Work Area F - operations

> **Live Status (2026-12-20 - Mega-Wave 118 / Audit Loop 45 verified @ `2eb247c` · `BIN_SHA 0751605` / `SOURCE_SHA c1427fa` -> Audit Loop 46 Ready):**
> - **Wave 110:** live `backup` `10,133 ms` (`verified=true`, `integrity_check=ok`, `19 tables`); `ti-mcp` peak WS/Private `< 24 MiB` (`D-125`; last measured peak `19.84` / `22.84 MiB`); Bridge WS `< 10 MiB` steady-state (`6.4–7.6 MiB` measured); `DiagnosticsView` renders `warn` + `unknown` badges.
> - **Mega-Wave 112 closures:** Go SQLite `backup` live-timed at **10,133 ms** (`exit 0`, `verified=true`, **19 tables verified**); `/health` distinguishes `"core":"busy"` (`core_busy_timeout`, `probeHealthTimeout=500ms` dial, `probeReadTimeout=1500ms` read) vs `"core":"sleeping"` (`94 ms` asleep); Bridge `HWND=0`, WS `< 10 MiB` steady-state (`6.4–7.6 MiB` measured) (`< 10 MiB`); **8/8** `\TweetIntel*` tasks `Hidden=True`; `ti-mcp` 3×36 RAM peak WS `13.25–13.39 MiB`, Private `17.02–17.23 MiB` (`< 24 MiB`); all 12 `ti-core` batch subcommands run `BelowNormal`.
> - **Mega-Wave 113 restore rehearsal (live, non-destructive):** newest verified backup `ti_backup_20261219_213820.sqlite` (217,632,768 B, verified_at `2026-12-19T21:38:20Z`) copied to `%TEMP%`: `PRAGMA integrity_check` = `ok`, `PRAGMA foreign_key_check` = `0` violations, table counts identical to live (`tweets 3369`, `videos 908`, `transcripts 842`, `tweet_media 1305`, `linkedin_posts 50`, `linkedin_media 30`); rehearsal file deleted.
> - **Known gates (`NOTRUN`):** cold-start/reboot & packaging clean-install e2e gates remain `NOTRUN` (user-gated on live laptop).

## 1. Standing directives & user standards (area-scoped)

- **D-042 [disk] (F).** When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking; then proceed without stopping.
- **D-003 [project] (global, lands here).** RAM comes LAST. Never trade retrieval quality, capture fidelity or concurrency to hit a RAM number.
- **D-012 [git] (global).** Commit/push each intended change, named files only; the working tree carries pre-existing dirty work plus pure CRLF noise, so never mass-stage.
- **D-028 [database] (C, touches F).** A backup never opens a second owner; it goes through Core's own backup path.

## 2. What "Done" looks like to him & how things are supposed to work

He never worries about it. That is the whole standard, and it is measured by what never reaches him.

- A backup taken at archive scale restores to an identical archive - row counts, vectors and all - and he can prove that because verification records the counts rather than asserting success.
- Backups run on demand and on schedule without disturbing a running collection, without replacing the live connection and without waiting on YouTube work.
- His disk never approaches critical. When space is needed, only verified reclaimable caches are cleared, and nothing he collected is lost to make room.
- Memory stays in a sane envelope while the app is doing real work on a machine he also uses for his business.
- If memory is the last thing that is still wrong, that is acceptable for a while. Trading retrieval quality, capture fidelity or concurrency to hit a RAM number is not.
- His machine is his office. Nothing here may hog it, heat it up or surprise him while he is on a call.
- What he would call a failure: a backup that exists but has never been restored, a disk that got to critical without warning, an app that eats his laptop to look efficient.



He never worries about it, and it is measured by what never reaches him. A backup taken at archive scale restores to an identical archive - row counts, vectors and all - provable because verification records counts instead of asserting success. Backups run on demand and on schedule without disturbing a running collection, replacing the live connection, or waiting on YouTube work. His disk never approaches critical; when space is needed only verified reclaimable caches are cleared and nothing collected is lost. Memory stays sane on a machine he also uses for business, and if RAM is the last thing still wrong that is acceptable - trading retrieval quality, capture fidelity or concurrency for a RAM number is not. His machine is his office: nothing may hog it, heat it or surprise him on a call. Failures to him: a backup never restored, a disk that reached critical without warning, an app that eats his laptop to look efficient.

## 3. All user standards

- Backups are independent snapshots: they must not replace the live connection or wait on YouTube work.
- A backup is not real until it has been restored and verified; verification writes `last_verified_backup.json` with row counts.
- Preserved thresholds: stop at 512 MiB free, resume at 1 GiB, warn at 5 GiB.
- When disk is needed, clear only verified reclaimable caches with no data loss (D-042).
- RAM work comes LAST and never changes retrieval or concurrency to hit a number (D-003).
- His laptop is production. Nothing may be scheduled, packed or checkpointed in a way that degrades it for him.
- Packaging keeps the app installable and self-starting after a reboot without a terminal, a console window or a manual step.

## 4. Requirements & constraints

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

## 5. Do not revisit

- Deleting collected data or old archives to free space. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts to look lean. Hard no.
- Presenting an unverified backup as a restore point. Hard no.
- Reordering RAM ahead of product work. Hard no (D-003).
- Stopping to ask him about routine disk cleanup. Hard no (D-042/D-062).

## 6. Open loops / tasks / jobs

- **Go SQLite backup timing & integrity - VERIFIED (Mega-Wave 112):** `bin/ti-core.exe backup` completed in **10,133 ms** (`exit 0`, `verified=true`, `integrity_check=ok`, **19 tables verified** including `extra_vecs`, `fts`, `chunk_meta`, `tweet_media_fts`, `settings`).
- **Packaging & cold-start/reboot e2e:** Toolchain, `dist/`, and 8/8 `Hidden=True` tasks are verified; clean-install -> reboot -> self-start -> no-console e2e remains `NOTRUN` (user-gated on live laptop).
- **Disk threshold watch:** Preserved thresholds (`512 MiB` stop / `1 GiB` resume / `5 GiB` warn); clear verified reclaimable caches only per `D-042` if headroom drops below `5 GiB`.
