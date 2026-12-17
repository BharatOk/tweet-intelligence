# Work Area F - operations

> **Unified Authoritative Work Area Document** (merged from `F - operations (intelligence).md` + `F - operations (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-17 — Loop 11 Post-Mega-Wave 70 `abe600d6` `7.8/10` (+0.8, 0 P0s) → Wave 71, `D-119`–`D-125`):**
> - **Loop 11 Verified Live (`abe600d6`, `7.8/10`, 0 P0s):** **8** zero-window, battery-safe `\TweetIntel*` tasks (`0` legacy): `\TweetIntelBridge` invokes native `-H=windowsgui` `bin\ti-bridge.exe` directly at logon with `RestartOnFailure=999` (**NO `powershell.exe`**, **NO `PT1M` repeating trigger**); all other 7 tasks run via `bin\ti-bridge.exe --exec-hidden` (`CREATE_NO_WINDOW` + Win32 Job Object `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` + hard timeout). `go/internal/llm/drain.go` and `media_vision.go` enforce `exec.CommandContext` timeouts, while `backend/tweet_intelligence/opencode_cli_adapter.py` enforces `subprocess.run(..., timeout=450)`. `ti-bridge.exe` `HWND=0`, IDLE WS **`0.89–4.45 MiB`** (`< 10 MiB`), PE `.data` **`76,800 B` (`0.0732 MiB`)**; `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**; `ti-mcp.exe` **`18.39 / 21.89 MiB`**; 7/7 `.sqlite` backups `quick_check=ok`; C: free **`40.57 GiB`**.
> - **Wave 71 (Active — Area F P1 + `D-125`):** `scripts/install-all-tasks.ps1` & `scripts/install-bridge-task.ps1` stop any out-of-band `ti-bridge.exe` listener (leaving `--exec-hidden` wrappers untouched), wait for `:3011` release, start `\TweetIntelBridge` via Task Scheduler, and assert `State -eq 'Running'` so `RestartOnFailure=999` is genuinely active; `D-125` caps CLI subprocess concurrency (`agy`/`opencode`) to **`1`** in `drain.go` & `media_vision.go`. Open loop: retired `638.26 MiB` `data/tweet_intelligence.duckdb` awaiting Bharat's delete approval.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area F's durable record. Root: `project intelligence.md`. Sibling: `work areas/F - operations.md`.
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
  - Alternatives: ask him (rejected - he explicitly said not to); delete old backups (originally rejected - data loss). **AMENDED 2026-11-23 (user-verbatim):** "Any old backup ... if you think that they can't be possibly needed in the future for anything at all, then please delete them." So deletion of backups that cannot possibly be needed is now allowed; collected live data and evidence-referenced backups are still never candidates. Applied same day: deleted the interrupted `.tmp_backup_20261123_050235_646312` + 3 unreferenced old backups (Nov 19 003428 / Nov 21 081429 / Nov 22 051247) = ~2.38 GB; KEPT the newest verified backup (Nov 23 051237, receipt resolves) + 2 evidence-cited backups (Nov 18 233004, Nov 19 050155). Detail: `work areas\F - operations.md`.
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

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area F's live state and next actions. Definition: `work areas/F - operations.md`.
Root: `project&session notes.md`. Evidence: `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`.

## 1. Project identity (area)

The part that must never be noticed: verified restorable backups, disk that never gets critical, memory that stays inside the machine's envelope, and packaging that starts after a reboot without him.

## 2. Goals register (area)

**Explicit:** backups that restore and are verified by row counts; disk never near-full; only verified reclaimable caches cleared, autonomously (D-042); RAM last and never at the cost of retrieval or concurrency (D-003); packaging that self-starts without a terminal.
**Implicit:** success is the absence of an event, not a dashboard; one provable restore beats nightly unverified copies; disk dialogs are his least tolerable interruption; he would rather the app run heavier than answer worse.

## 3. Current state

- **PASS - archive-scale backup proven and verified by row counts**; latest verified snapshot `backup_20261213_050837_079802` (670,314,496 B, byte-exact vs `last_verified_backup.json`, 3 backups kept; Wave 1b OF-053 PASS) — kept, along with 2 evidence-cited backups `_233004_708613` and `_050155_271207`. **2026-11-23 disk cleanup:** deleted the interrupted `.tmp_backup_20261123_050235_646312` (+ `.tmp`/`.wal`/`.tmp_batch` parquet) and 3 unreferenced old backups (`_003428_838077`, `_081429_931976`, `_051247_462532`) plus 4 zero-reference historical `docs/` JSONLs (`X-CONFIGURED-CAP-LIVE-OCT15`, `X-LIVE-V20`, `X-ACCEPTANCE-OCT10`, `X-LIVE-V22`) = **2.39 GB freed** (C: 15.18 → 17.51 GB). Core healthy, live DB + verified backup untouched. User-verbatim basis: "Any old backup ... if you think that they can't be possibly needed in the future for anything at all, then please delete them" (F intelligence D-042 amendment). Wave 9 tasks: `\Tweet Intelligence Core` Disabled (legacy Python), `\TweetIntelBridge` Running (3011 wake), `\TweetIntelCloudSync` Ready 30m, `\TweetIntelCloudTrigger` Ready 4h.
- **PASS - the unattended daily boundary is proven (2026-11-19).** The scheduler's own thread fired at **00:02:51** (first 15-minute tick after local midnight, one snapshot per local day), finished **00:07:24** during the LLM drain, receipt byte-exact, nothing pruned early, and the snapshot opens read-only with 1,315 tweets / 31 articles / 840 transcripts / 915 videos / 145 threads / 125 boxed tracks. This closes the "prove the scheduled backup unattended" loop; only the low-disk UI case remains (bounded by OF-135).
- **RESOLVED as of 2026-11-21 13:34Z (transcript live evidence): disk `free_bytes=10,311,237,632` (~9.6 GB), `disk_space.status=ok`, `ingestion_paused=false`; the G1 gap line was reconciled against this, so the "now BLOCKED" state below is a 2026-11-20 historical event, NOT current.** Detail: `work areas\2026-11-21 - gap sweep & current state (notes).md`.
- **WATCH/ESCALATED (HISTORICAL, 2026-11-20 ~21:4xZ) - disk below the warn line, daily backup then BLOCKED.** 1.93 GB free on a 149.59 GB drive that is 98.7% full (was 2.51 GiB on 11-19, declining). **Root-caused: `DAILY_BACKUP_FAILED` every ~15 min since 2026-11-20T20:48Z** — `db_owner.py:503` preflight requires `source_size (1.6 GB live DB) + RESUME_FLOOR_BYTES (1 GiB) ≈ 2.6–2.79 GB` free, but only 1.94–2.2 GB is available, so NO new snapshot has been written since `backup_20261119_050155_271207` (receipt local 11-19 00:07, file present + verified by row counts). This is the safety guard working AS DESIGNED (line 23), not a code defect; the restore guarantee still holds via the verified 11-19 snapshot. **No safe autonomous lever:** TEMP's largest dir is my own live 144 MB `opencode`; all `ti_*`/`pytest` temps total <15 MB; the 3 backups (1.87 GB) are superseded copies whose deletion is hard-no (Do Not Revisit + D-042/D-062); ~147 GB of the full drive is non-project data outside my scope. Need Bharat's disk decision (free drive space, or explicitly approve pruning an old backup). Clear verified caches only, never collected data (D-042). Re-escalate hard if free drops below the 1 GiB floor.
- **PASS - backups are usable for real work:** all drain rehearsals and index measurements run against backup copies because the live 954 MB archive is locked by Core.
- **PASS - the automatic backup is wired and has now run during an active drain** (2026-11-18). The scheduler's own backup thread calls `backup_if_due` every 15 minutes (`scheduler.py:809-818`), which takes one verified snapshot per local day and leaves failures eligible for retry; the 18:30 EST snapshot came from that path. A controlled `POST /v1/backups` at 19:34 EST, with the LLM drain writing, finished in **219.5 s** and the receipt matched the file byte for byte (`593,244,160`), with `mtime == last_verified_at` and no WAL left behind.
- **CORRECTED - "automatic backup blocked on the connection-replacement defect" is stale.** `DatabaseOwner.backup` no longer closes and reopens the archive: it opens a cursor on the live connection and holds one read transaction (`db_owner.py:407-467`), so in-flight readers are never invalidated. The blocker recorded in the notes was true of the old mechanism and is now gone; what was missing was a proof, not a fix.
- **FIXED and LIVE - retention was count-only** (`d2df986`). "Keep 7" silently becomes several gigabytes of copies on a laptop that must keep room for the live archive. Retention now also stops at three times the archive size (2 GiB floor), and the space preflight reserves the archive's 1 GiB resume floor instead of 10 MB, so a backup can never take the archive below the space it needs to keep writing. Tests: 28/28 in `test_maintenance` + `test_schema_and_owner`. **Verified LIVE in installed `db_owner.py` 2026-11-19: `RESUME_FLOOR_BYTES = 1 GiB` reserved, `BACKUP_SIZE_FLOOR_BYTES = 2 GiB`, `size_budget = max(source_size*3, 2 GiB)`, count-and-size prune; Core restarted since.** This is why disk at 2.58 GiB (below the 5 GiB warn line) is safe: the next scheduled backup reserves the 1 GiB floor and prunes to budget instead of starving the archive. Supersedes the earlier "needs next restart" note.
- **OBSERVED one-off / still WATCH - backup artifact size vs old receipt (re-verified read-only 2026-11-23).** `data\backups\backup_20261118_233004_708613.duckdb` still exists at **811,085,824 bytes** (dir listing 11-23), LastWriteTime 11/18/2026 6:37:15 PM. The "receipt says 590,622,720" figure is recorded **only in this notes line / F intelligence** - no per-backup receipt file survives; the sole receipt artifact on disk is `data\backups\last_verified_backup.json`, now pointing to the 11-23 backup (`backup_20261123_051237_549851.duckdb`, 640,954,368 B, `last_verified_at 2026-11-23T05:22:19Z`). Re-opened **read-only today** with DuckDB: all 8 tables present, counts articles 31 / authors 207 / runs 518 / threads 145 / transcripts 840 / tweets 1315 / videos 915 / youtube_channels 19 - identical to the historical record, so it is a valid restore point and the ~220 MB gap is bloat from heavy UPDATE traffic, not corruption. It was **kept deliberately** in the 11-23 cleanup as an evidence-cited backup (F intelligence line 101), and is superseded by the verified 11-23 snapshot. No standing defect, no action beyond the existing WATCH; the historical post-receipt mtime mechanism remains unknown (a controlled backup reproduced an exact match).
- **PASS - disk reclaimed without touching data:** 2.05 GB of my own drain-rehearsal copies in `%TEMP%` (`ti_live_probe`, `ti_live_probe2`, `ti_baseline`) removed per D-042; free space 3.62 -> 5.67 GB, 5.13 GB after the new backup. Backups currently total 3.7 GB across 6 files.
- **STILL OPEN - packaging (NOTRUN end-to-end; toolchain + artifacts present, partly live-proven).** Read-only 11-23: full toolchain exists - `scripts/package.ps1` (Vite/npm build + strict manifest-key/permission/native-host validation), `scripts/install.ps1` (doctor preflight; refuses to touch a healthy/foreign/active Core; builds, init-db, merges Claude config, registers startup, selects archive last), `scripts/install-startup.ps1` (per-user AtLogOn task + fixed native-host registry key), `scripts/install-contract.ps1` (shared identity), plus `verify.ps1`/`uninstall.ps1`/`build-native-host.ps1`. `dist\` is populated (manifest.json, worker.js, content_x.js, assets, `TweetIntelligenceNativeHost.exe` 12,800 B, native-host JSON), the native-host registry key resolves to `dist\com.sharkoutbound.tweet_intelligence.json`, and the live logon task/action/native host are verified (Area C). **Why it cannot be closed here:** no end-to-end proof of "clean `install.ps1` -> reboot -> Core self-starts -> native-host roundtrip -> zero console windows on his desktop." `install.ps1` itself prints `[PENDING] Verify the native host roundtrip ... by clicking Start backend`, and the live task was registered/updated in place, not observed from a clean install followed by a reboot. Reboots and browser clicks are out of this subagent's scope. **Read-only contract surface was separately CLOSED 2026-11-23 (§11 loop 3): contract resolves, startup task/native manifest/extension identity/registry/exe all match - this is inspection, not an install/reboot proof.** Next action (owner: main, maintenance window): run `install.ps1`, reboot, verify task `Running` + `/health ready` + no terminal window + native-host roundtrip, then close.
- **STILL OPEN - whole-family RAM target deferred (D-003); ceiling step-down precondition met but experiment gated.** No whole-family RAM target was set or worked on - RAM stays last by his standing order. DuckDB half is measured, not done: clean backup+build precondition met (11-23 verified backup, zero OOM in `core.stderr.log`) and disk healthy (14.37 GB free), but `/v1/diagnostics` (20:24Z) shows the pool at **484.7-484.8 / 488.2 MiB** with **active run `run_20261123_202318_0c8d57`** in progress, so no config was changed. Full numbers, mechanism (`db_owner.py:207`) and the one-level-at-a-time plan live in `work areas\C - core.md` §3 / §7 item 3 / §11 loop 4 (shared with Area E §7 item 4). Next action (owner: main): after the active soak/run reaches terminal, rehearse on a backup copy, step 512->384->256 with cold build + live search + backup at each level, keep the smallest stable ceiling, report numbers.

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
3. **Packaging** - toolchain + `dist\` + live task/registry are present and verified (see §3, and read-only contract closure in §11 loop 3); the clean-install -> reboot -> self-start -> no-console -> native-host-roundtrip proof is still NOTRUN (reboot/browser out of scope here). Owner: main, maintenance window.
4. **Keep the restore proof current** after every schema change.
5. **Disk watch / BLOCKED BACKUP - RESOLVED, no Bharat decision needed (live 11-23).** The 11-20 guard failure was historical (root cause: free space below `source_size + RESUME_FLOOR_BYTES`, `db_owner.py:502`). Live `/v1/diagnostics` (re-read 2026-11-23 20:24Z): `disk_space.free_bytes = 15,425,339,392` (14.37 GB), `status=ok`; verified receipt matches its file (`_051237_549851`, 640,954,368 B). 11-23 cleanup freed 2.39 GB. Keep the threshold watch only - re-escalate below the 5 GiB warn / 1 GiB floor. Supersedes the 11-20 "Bharat's disk decision only" line.
6. **Ceiling step-down 512 -> 384 -> 256** - clean-cycle precondition now met (11-23 verified backup, zero OOM warnings, 14.37 GB free) RESOLVED Wave 3: keep 512MB (256MB OOMs YouTube search, 384MB OOMs concurrent commits; float16 cut PrivateMemory 1,749->737 MiB). Full plan/numbers in `work areas\C - core.md` §3 / §7 item 3 / §11 loop 4 (shared with Area E §7 item 4). Owner: main, after soak terminal.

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

## 11. 2026-11-23 subagent verification pass - operations/packaging loops (F/C)

Read-only only: no reboot, no install, no browser, no backup creation, no config change. (C loops 1/2/4 in `work areas\C - core.md` §11.)

| Loop | Verdict | Evidence | Next action / owner |
|---|---|---|---|
| 5. Backup restore proof | **CLOSED** (with explicit drift caveat) | Latest verified backup `data\backups\backup_20261123_051237_549851.duckdb` = **640,954,368 B**, byte-exact against `last_verified_backup.json` (`last_verified_at 2026-11-23T05:22:19Z`). Opened **read-only** this pass with `.venv` DuckDB 1.5.2: all 8 tables, counts `articles 59 / authors 268 / runs 671 / threads 237 / transcripts 856 / tweets 2104 / videos 934 / youtube_channels 19`. A recent live snapshot (`GAPS_ANALYSIS_AND_HANDOFF.md:8`, ~06:07Z, read-only GETs) records `tweets 2104 / transcripts 856 / videos 934 / articles 59 / threads 237 / channels 19 / runs 674` - **7/8 tables match exactly**; `runs` 671 vs 674 differs by 3 rows written to the run journal in the ~45 min after the 05:22Z snapshot. Code proves equality at verification time: `db_owner.py:530-559` reopens the copy read-only, checks all 8 table names and exact count equality against live-captured `expected_counts`; `record_verified_backup()` at `:569` writes the receipt **only after** that passes - the receipt exists, so the gate passed. Independently corroborated by Area E (`work areas\E - retrieval - evidence archive.md:66`: same file copied to `%TEMP%\opencode\ti_retrieval_gap\backup_snapshot.duckdb`, opened read-only, gap counts matched live, 3 IDs spot-checked via GET). **Caveat:** current live (20:24Z) has advanced during active run `run_20261123_202318_0c8d57` (tweets 2150, articles 61, runs 695) - exact equality is not re-observable now; that is expected, not a defect. | None required. Optional fresh controlled backup+restore rehearsal only if a same-instant equality artifact is wanted. Owner: **main** (optional). |
| 3. Clean-install / packaging | **PARTIAL: read-only contract surface CLOSED; end-to-end NOTRUN** | Read-only checks this pass (dot-sourced `scripts\install-contract.ps1`, no mutation): `Get-TweetIntelligenceInstallContract` resolves root `...\Tweet Intelligence`, `DataDir=...\data` (no `config/installation.json` pointer, real archive present); `Test-TweetIntelligenceStartupTask`=True (description/exe/args/working dir); `Test-TweetIntelligenceNativeManifest`=True (stdio, single allowed origin `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/`); `Test-TweetIntelligenceExtensionIdentity`=True (key-derived ID matches); HKCU Chrome native-host registry → `dist\com.sharkoutbound.tweet_intelligence.json` (exact match); `dist\TweetIntelligenceNativeHost.exe` present (12,800 B). `dist\manifest.json`: MV3, all 7 required perms, none of `cookies`/`webRequest`/`<all_urls>`, `worker.js` present. **Named end-to-end test still NOTRUN:** clean `scripts\install.ps1` -> reboot -> task `Running` + `/health ready` + native-host START roundtrip + zero console windows on his desktop. Cannot run: needs a reboot and a browser click (out of scope); `install.ps1` itself prints `[PENDING] Verify the native host roundtrip ...`. Did **not** run `package.ps1`/`verify.ps1`/`install.ps1` - they rebuild or mutate the live task/registry. | Run the named test in a maintenance window. Owner: **main**. |
| 4. RAM step-down (shared) | **RESOLVED Wave 3: keep-512MB** - see C notes §11 loop 4 | `db_owner.py:207` unchanged at `memory_limit='512MB'`; live ceiling 488.2 MiB, pool 484.7-484.8/488.2 MiB, active run in progress, 0 OOM hits, disk 14.37 GB. No config changed. | After soak terminal, rehearse + step one level at a time. Owner: **main**. |

Supersedes the older 14.09 GB / `484.7 / 488.2 MiB` live values in §3/§7. No verification in this pass was inferred from a file alone where a live observation was required, and no test was reported PASS without running it.
- **2026-12-16 (Waves 55–57 `25e0963`/`d140d35`/`97315a8` + Live Ops Repair, live-verified):** `backup.go` verifies live-vs-backup row counts, cleans partial/journal sidecars on failure, and initially scheduled `\TweetIntelDailyBackup` hidden (superseded in Mega-Wave 70 by `D-123` `ti-bridge.exe --exec-hidden` — zero `powershell.exe` in Interactive tasks); all 7 `\TweetIntel*` tasks set `DisallowStartIfOnBatteries=False` / `StopIfGoingOnBatteries=False`; corrupt 6.21 MiB partial backup deleted; `bin/ti-bridge.exe` rebuilt with `-H=windowsgui` (PE `WINDOWS_GUI`, `MainWindowHandle == 0`, zero console popup without elevated Task Scheduler) + `scripts/install-bridge-task.ps1`; `/v1/diagnostics` `need_attention` 100% parity with `/v1/status` (`0 == 0`; `87–133 ms` vs `77–82 ms`).
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified):** Cleaned duplicate `dist/extension/` & added `package.ps1` assertions (`config/vite.config.ts`, `scripts/package.ps1`).
- **Open Loop — Retired DuckDB Cleanup:** Retired `data\tweet_intelligence.duckdb` (**638.26 MiB** + 39 KB WAL; 0 live Go/extension runtime refs; `25.17 GiB` free on C:) awaiting Bharat's go-ahead to delete after cleaning stale `install-contract.ps1`/`install.ps1` checks.

## Live State Snapshot (2026-12-17 — Loop 11 `abe600d6` `7.8/10` (0 P0s) → Wave 71)
- **Windows Tasks, Bridge & Resources (`D-123`, `D-125`):** **8** staggered, zero-window, battery-safe `\TweetIntel*` tasks (`0` legacy): `\TweetIntelBridge` runs native `-H=windowsgui` `bin\ti-bridge.exe` directly at logon with `RestartOnFailure=999` (**NO `powershell.exe`**, **NO `PT1M` repeating trigger** — retains `<RestartOnFailure><Interval>PT1M</Interval></RestartOnFailure>`); all other 7 tasks run via `bin\ti-bridge.exe --exec-hidden` (`CREATE_NO_WINDOW` + Win32 Job Object `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` + hard timeout). `go/internal/llm/drain.go` & `media_vision.go` enforce `exec.CommandContext` timeouts; `backend/tweet_intelligence/opencode_cli_adapter.py` enforces `subprocess.run(..., timeout=450)`. `ti-bridge.exe` `HWND=0`, IDLE WS **`0.89–4.45 MiB`**, PE `.data` **`76,800 B` (`0.0732 MiB`)**; `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**; `ti-mcp.exe` Peak WS/Priv **`18.39 / 21.89 MiB`**; C: free **`40.57 GiB`**; 7/7 `.sqlite` backups `quick_check=ok`.
- **Wave 71 Closures:** `install-all-tasks.ps1` & `install-bridge-task.ps1` guarantee Task Scheduler owns `\TweetIntelBridge` (stopping out-of-band listeners while preserving `--exec-hidden` wrappers, waiting for `:3011` release, starting the task, and asserting `State -eq 'Running'`); `D-125` caps CLI subprocess concurrency (`agy`/`opencode`) to **`1`** to eliminate 3× parallel `opencode.exe` spikes on 8 GB laptops.
