# Work Area F - Operations, backups, resources (RAM/disk) & packaging (Project & Session Notes)

Owning file for Area F's live state and next actions. Definition: `work areas/F - operations (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`.

## 1. Project identity (area)

The part that must never be noticed: verified restorable backups, disk that never gets critical, memory that stays inside the machine's envelope, and packaging that starts after a reboot without him.

## 2. Goals register (area)

**Explicit:** backups that restore and are verified by row counts; disk never near-full; only verified reclaimable caches cleared, autonomously (D-042); RAM last and never at the cost of retrieval or concurrency (D-003); packaging that self-starts without a terminal.
**Implicit:** success is the absence of an event, not a dashboard; one provable restore beats nightly unverified copies; disk dialogs are his least tolerable interruption; he would rather the app run heavier than answer worse.

## 3. Current state

- **PASS - archive-scale backup proven and verified by row counts**; latest verified snapshot `backup_20261123_051237_549851` (receipt `last_verified_backup.json` resolves; 611.3 MiB on disk) — kept, along with 2 evidence-cited backups `_233004_708613` and `_050155_271207`. **2026-11-23 disk cleanup:** deleted the interrupted `.tmp_backup_20261123_050235_646312` (+ `.tmp`/`.wal`/`.tmp_batch` parquet) and 3 unreferenced old backups (`_003428_838077`, `_081429_931976`, `_051247_462532`) plus 4 zero-reference historical `docs/` JSONLs (`X-CONFIGURED-CAP-LIVE-OCT15`, `X-LIVE-V20`, `X-ACCEPTANCE-OCT10`, `X-LIVE-V22`) = **2.39 GB freed** (C: 15.18 → 17.51 GB). Core healthy, live DB + verified backup untouched. User-verbatim basis: "Any old backup ... if you think that they can't be possibly needed in the future for anything at all, then please delete them" (F intelligence D-042 amendment).
- **PASS - the unattended daily boundary is proven (2026-11-19).** The scheduler's own thread fired at **00:02:51** (first 15-minute tick after local midnight, one snapshot per local day), finished **00:07:24** during the LLM drain, receipt byte-exact, nothing pruned early, and the snapshot opens read-only with 1,315 tweets / 31 articles / 840 transcripts / 915 videos / 145 threads / 125 boxed tracks. This closes the "prove the scheduled backup unattended" loop; only the low-disk UI case remains (bounded by OF-135).
- **RESOLVED as of 2026-11-21 13:34Z (transcript live evidence): disk `free_bytes=10,311,237,632` (~9.6 GB), `disk_space.status=ok`, `ingestion_paused=false`; the G1 gap line was reconciled against this, so the "now BLOCKED" state below is a 2026-11-20 historical event, NOT current.** Detail: `work areas\2026-11-21 - gap sweep & current state (notes).md`.
- **WATCH/ESCALATED (HISTORICAL, 2026-11-20 ~21:4xZ) - disk below the warn line, daily backup then BLOCKED.** 1.93 GB free on a 149.59 GB drive that is 98.7% full (was 2.51 GiB on 11-19, declining). **Root-caused: `DAILY_BACKUP_FAILED` every ~15 min since 2026-11-20T20:48Z** — `db_owner.py:503` preflight requires `source_size (1.6 GB live DB) + RESUME_FLOOR_BYTES (1 GiB) ≈ 2.6–2.79 GB` free, but only 1.94–2.2 GB is available, so NO new snapshot has been written since `backup_20261119_050155_271207` (receipt local 11-19 00:07, file present + verified by row counts). This is the safety guard working AS DESIGNED (line 23), not a code defect; the restore guarantee still holds via the verified 11-19 snapshot. **No safe autonomous lever:** TEMP's largest dir is my own live 144 MB `opencode`; all `ti_*`/`pytest` temps total <15 MB; the 3 backups (1.87 GB) are superseded copies whose deletion is hard-no (Do Not Revisit + D-042/D-062); ~147 GB of the full drive is non-project data outside my scope. Need Bharat's disk decision (free drive space, or explicitly approve pruning an old backup). Clear verified caches only, never collected data (D-042). Re-escalate hard if free drops below the 1 GiB floor.
- **PASS - backups are usable for real work:** all drain rehearsals and index measurements run against backup copies because the live 954 MB archive is locked by Core.
- **PASS - the automatic backup is wired and has now run during an active drain** (2026-11-18). The scheduler's own backup thread calls `backup_if_due` every 15 minutes (`scheduler.py:809-818`), which takes one verified snapshot per local day and leaves failures eligible for retry; the 18:30 EST snapshot came from that path. A controlled `POST /v1/backups` at 19:34 EST, with the LLM drain writing, finished in **219.5 s** and the receipt matched the file byte for byte (`593,244,160`), with `mtime == last_verified_at` and no WAL left behind.
- **CORRECTED - "automatic backup blocked on the connection-replacement defect" is stale.** `DatabaseOwner.backup` no longer closes and reopens the archive: it opens a cursor on the live connection and holds one read transaction (`db_owner.py:407-467`), so in-flight readers are never invalidated. The blocker recorded in the notes was true of the old mechanism and is now gone; what was missing was a proof, not a fix.
- **FIXED and LIVE - retention was count-only** (`d2df986`). "Keep 7" silently becomes several gigabytes of copies on a laptop that must keep room for the live archive. Retention now also stops at three times the archive size (2 GiB floor), and the space preflight reserves the archive's 1 GiB resume floor instead of 10 MB, so a backup can never take the archive below the space it needs to keep writing. Tests: 28/28 in `test_maintenance` + `test_schema_and_owner`. **Verified LIVE in installed `db_owner.py` 2026-11-19: `RESUME_FLOOR_BYTES = 1 GiB` reserved, `BACKUP_SIZE_FLOOR_BYTES = 2 GiB`, `size_budget = max(source_size*3, 2 GiB)`, count-and-size prune; Core restarted since.** This is why disk at 2.58 GiB (below the 5 GiB warn line) is safe: the next scheduled backup reserves the 1 GiB floor and prunes to budget instead of starving the archive. Supersedes the earlier "needs next restart" note.
- **OBSERVED one-off / still WATCH - backup artifact size vs old receipt (re-verified read-only 2026-11-23).** `data\backups\backup_20261118_233004_708613.duckdb` still exists at **811,085,824 bytes** (dir listing 11-23), LastWriteTime 11/18/2026 6:37:15 PM. The "receipt says 590,622,720" figure is recorded **only in this notes line / F intelligence** - no per-backup receipt file survives; the sole receipt artifact on disk is `data\backups\last_verified_backup.json`, now pointing to the 11-23 backup (`backup_20261123_051237_549851.duckdb`, 640,954,368 B, `last_verified_at 2026-11-23T05:22:19Z`). Re-opened **read-only today** with DuckDB: all 8 tables present, counts articles 31 / authors 207 / runs 518 / threads 145 / transcripts 840 / tweets 1315 / videos 915 / youtube_channels 19 - identical to the historical record, so it is a valid restore point and the ~220 MB gap is bloat from heavy UPDATE traffic, not corruption. It was **kept deliberately** in the 11-23 cleanup as an evidence-cited backup (F intelligence line 101), and is superseded by the verified 11-23 snapshot. No standing defect, no action beyond the existing WATCH; the historical post-receipt mtime mechanism remains unknown (a controlled backup reproduced an exact match).
- **PASS - disk reclaimed without touching data:** 2.05 GB of my own drain-rehearsal copies in `%TEMP%` (`ti_live_probe`, `ti_live_probe2`, `ti_baseline`) removed per D-042; free space 3.62 -> 5.67 GB, 5.13 GB after the new backup. Backups currently total 3.7 GB across 6 files.
- **STILL OPEN - packaging (NOTRUN end-to-end; toolchain + artifacts present, partly live-proven).** Read-only 11-23: full toolchain exists - `scripts/package.ps1` (Vite/npm build + strict manifest-key/permission/native-host validation), `scripts/install.ps1` (doctor preflight; refuses to touch a healthy/foreign/active Core; builds, init-db, merges Claude config, registers startup, selects archive last), `scripts/install-startup.ps1` (per-user AtLogOn task + fixed native-host registry key), `scripts/install-contract.ps1` (shared identity), plus `verify.ps1`/`uninstall.ps1`/`build-native-host.ps1`. `dist\` is populated (manifest.json, worker.js, content_x.js, assets, `TweetIntelligenceNativeHost.exe` 12,800 B, native-host JSON), the native-host registry key resolves to `dist\com.sharkoutbound.tweet_intelligence.json`, and the live logon task/action/native host are verified (Area C). **Why it cannot be closed here:** no end-to-end proof of "clean `install.ps1` -> reboot -> Core self-starts -> native-host roundtrip -> zero console windows on his desktop." `install.ps1` itself prints `[PENDING] Verify the native host roundtrip ... by clicking Start backend`, and the live task was registered/updated in place, not observed from a clean install followed by a reboot. Reboots and browser clicks are out of this subagent's scope. Next action (owner: main, maintenance window): run `install.ps1`, reboot, verify task `Running` + `/health ready` + no terminal window + native-host roundtrip, then close.
- **STILL OPEN - whole-family RAM target deferred (D-003); ceiling step-down precondition met but experiment gated.** No whole-family RAM target was set or worked on - RAM stays last by his standing order. DuckDB half is measured, not done: clean backup+build precondition met (11-23 verified backup, zero OOM in `core.stderr.log`) and disk healthy (14.09 GB free), but `/v1/diagnostics` shows the pool at **484.7 / 488.2 MiB** with an **active run** in progress, so no config was changed. Full numbers, mechanism (`db_owner.py:207`) and the one-level-at-a-time plan live in `work areas\C - core (notes).md` §3 / §7 item 3 (shared with Area E §7 item 4). Next action (owner: main): after the active soak/run reaches terminal, rehearse on a backup copy, step 512->384->256 with cold build + live search + backup at each level, keep the smallest stable ceiling, report numbers.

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

1. **Deploy and prove the retention fix:** `d2df986` is tested but not live; after the next restart confirm one unattended scheduled backup runs, prunes by size and leaves the receipt matching the file.
2. **Live backup-window re-measurement under queue load** (`tools/queue_load_backup_window_check.py`); measured 219.5 s for a 593 MB snapshot during the active drain on 2026-11-18.
3. **Packaging** - toolchain + `dist\` + live task/registry are present and verified (see §3); the clean-install -> reboot -> self-start -> no-console -> native-host-roundtrip proof is still NOTRUN (reboot/browser out of scope here). Owner: main, maintenance window.
4. **Keep the restore proof current** after every schema change.
5. **Disk watch / BLOCKED BACKUP - RESOLVED, no Bharat decision needed (live 11-23).** The 11-20 guard failure was historical (root cause: free space below `source_size + RESUME_FLOOR_BYTES`, `db_owner.py:502`). Live `/v1/diagnostics`: `disk_space.free_bytes = 15,124,795,392` (14.09 GB), `status=ok`; verified receipt matches its file (`_051237_549851`, 640,954,368 B). 11-23 cleanup freed 2.39 GB. Keep the threshold watch only - re-escalate below the 5 GiB warn / 1 GiB floor. Supersedes the 11-20 "Bharat's disk decision only" line.
6. **Ceiling step-down 512 -> 384 -> 256** - clean-cycle precondition now met (11-23 verified backup, zero OOM warnings, 14.09 GB free) but experiment NOTRUN: active run in progress, pool 484.7/488.2 MiB, RAM last (D-003), config edit + restart required. Full plan/numbers in `work areas\C - core (notes).md` §3 / §7 item 3 (shared with Area E §7 item 4). Owner: main, after soak terminal.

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
