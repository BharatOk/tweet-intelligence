# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows (`HWND=0`, `ti-bridge.exe` MUST be built with `-H=windowsgui` PE `Subsystem=2`); never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).
- **GitSync Authoring Rule (`D-133`, Bharat `2026-12-22 08:04 IST`):** Neon is the SOLE author of all code and living `.md` doc edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files`. T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner — ZERO code or `.md` doc authoring on T3.
- **Audit Protocol v8 (Bharat `2026-12-23`, Commit `9d4426a9`):** `context/AUDIT_LOOP_PROTOCOL.md` upgraded verbatim from native memory `"Tasks Protocol"` v8 (`27,175 B`, `231` lines) with ONLY `<STOP_SCORE>=98.9`, `<MIN_SCORE>=0.0`, `<MAX_SCORE>=100.0` filled; Primary Auditor **`T3 SubQ-Savant-1.4 @ max_effort`** (never helium). `eric_jordan_room.md` carries canonical Two-Layer Living Evolutionary Ledger (inline `## Round 14`, `## Round 15`, `## Round 16`; Rounds 9–13 preserved in `eric_jordan_office.md`).

## Current state (`D-119` / `D-133`)
- **Source SHA (Go binary build):** `e1f5cb2c7b3fa625363e59dcff7dc0df568aaab8` (`git diff e1f5cb2c..HEAD -- go/` empty)
- **Single Final Bin SHA (Loops 11–15):** `0447b6f827e84fe9a0bcfaf13f7253430a539c2e` (clean-tree `%TEMP%\ti-clean-bin-l11-gui\` build from `e1f5cb2c`, `CGO_ENABLED=0`, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, **`vcs.modified=false` on ALL THREE binaries**, **PE `Subsystem=2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) verified on `bin/ti-bridge.exe`**):
  - `bin/ti-core.exe`: `63BA4B6EF07B08293C4C55EF4F499E8641D0E8DDE6BF62BF8AC52A856345DFB6`
  - `bin/ti-mcp.exe`: `2577E12D0EA7F09A998323EB2F1138CC25982B69481F6A815569F652AB78DA77`
  - `bin/ti-bridge.exe`: `87F1E24BFF21302EDCFF365DB994460B18D61DC45EC374E362D537253A34CB35`
- **Historical baseline (2026-12-20, pre-Loop-2 @ `2eb247c`):** 0 P0 / 0 P1, Area E `9.9/9.9` x3, Repo `9.61`, Prod `9.48` (archived in `audit_log.md`).
  - Area A (`29/34` in SQLite, `24/34` in latest rolling `feed.json`): **no case/normalization bug** (`watchlist` all lowercase, `skipped_non_watchlist=0`); 5 quiet handles with `0` DB tweets & `0` feed errors: `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`. `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, HTTP `200`).
  - Area D: **`344/353`** (canonical SQL as of 2026-12-22: `9` unboxed `>=13m` = `2` original `3ELTgwA1VX0`/`Ghu6Od2nCuA` + `7` live-growth videos pending upstream LLM `429` quota; growth-safe symmetric gate `boxed >= 344`, `(boxed - b) <= 50`, `(tot - t) <= 50`; never claim `100%` while `boxed < total`); `75` upstream-empty YouTube descriptions confirmed genuinely empty upstream.
  - Area I (`114` undownloaded): `58` `skipped_policy_class` (`46` `story`, `12` `ad`) + `56` empty-error **100% `non_watchlist`** (`0` eligible watchlist/bookmarked/404 retry loops).
- **Mega-Wave 117b (2026-12-20, MANDATORY X Bell Sync & Cookie Self-Heal LIVE-PROVEN):**
  - Cookie self-heal & X Bell Sync (`D-121`/`D-130`) are **mandatory, not optional**. Brave Allow-prompt storm root cause fixed permanently via `cdp-share` relay (`127.0.0.1:9333`, `CdpShareSupervisor` running, `noFocus: true`); `scripts/x_cookie_self_heal.py` locked to `BU_CDP_URL`/`:9333`. Live workflow run **`50579907012`** passed (`43s`, `ok: true`, `handles_count: 34`).
- **Loops 5–13 Summary (archived in `audit_log.md`):**
  - Loops 5–11: `0` unembedded transcripts, `\TweetIntelDailyBackup` `LastTaskResult=0`, sequential 3-auditor Stage 5, `3-Ring Boundary Contract`, `ti_reference_ledger.md`, YouTube RSS exponential backoff + `applyRSSEscalation` + `escalateStaleRSSErrors`, `-H=windowsgui` PE `Subsystem=2` (`BIN_SHA 0447b6f8`), `8/8` hidden tasks.
  - Loops 12–13: Closed `G-L12-2` (`backfill-vectors` -> `852/852` embedded), `G-L12-1` (growth-safe monotonic floor parity, 0 new gates), `A2-L12-2` (verbatim `TI-L7-10`), `A1-L12-P3-1` (exact SQL `12/4/753/202` split); Loop 13 passed `64/64` x2 across all 3 auditors (`0 P0`, `0 P1`, `0 AUD-L13-*`).
- **Loop 14 (`ACTIVE_PLAN — v15`, Locked SHA `7470713d5b649d111d2519d25389bb95a563f331`, 2026-12-22 — Unanimous `> 96` under v4.0):** Label-tethered every `_floor_ok` regex (`A1-L13-P2-1`), tightened floor `max_lag` `200 -> 50` (`G-L13-1`), added `lock_holder_pid` to `bp1_core_idle` (`A2-L13-STEP-15.4.1`, 0 new gates). ALL 3 sequential External Auditors passed `64/64` x2 (`0 P0`, `0 P1`, `0 AUD-L14-*`): A1 **`99/98/Area E 99·98`** (`0 P0–P2`, P3s `P3-1`/`P3-2`), A2 **`98/97/Mean 97.6`** (sole P2: `C:` free `3.09 GiB`), A3 **`98/99/Mean 97.7`** (`0 P0–P2`, P3s `G-L14-1` fixed at `11ef0de7`, `G-L14-2`).
- **Loop 15 (`ACTIVE_PLAN — v16`, 2026-12-22/23 — Upgraded to Tasks Protocol v8 `9d4426a9`):**
  - Closed `P3-1` (`(boxed - b) <= 50` in `bp5_canonical_yt_box`, 0 new gates — stays 64), `P3-2`/`G-L14-2` (`WAR-09` -> `WAR-05`), and `A2-L14-P2` (`C_free=40.637 GiB >> 5 GiB`); appended `TI-L15-01`/`TI-L15-02` (`32/32` ACTIVE).
  - Auditor 1 (`0a0718d4` pre-outage): **`99.0 / 99.0 / Area E 99.0`** (`0 P0–P3`, `64/64` x2). Auditors 2 (`95/95/Mean 90.1`) & 3 (`98/95/9.6`) at `9d4426a9` caught overnight Windows Defender quarantine `G-L15-1` (`ThreatID 2147731250`) + `0/8` tasks.
- **Loop 16 (`ACTIVE_PLAN — v17`, 2026-12-23 — Host AV/Task Recovery + Zero-P3 Hardening for `> 98.9`):**
  - Resolved `G-L15-1` via Bharat-authorized `\T3AdminRunner` scoped Defender exclusions (`bin\`, `.t3\scratch`), restored attested `bin/ti-bridge.exe` (`87F1E24B...`, PE `Subsystem=2`, `HWND=0`), re-registered `8/8` hidden `\TweetIntel*` tasks, verified `:3011/health` `200`, created `ti_backup_20261223_030625.sqlite` (`222,531,584 B`), appended `TI-L16-01`/`TI-L16-02` (`34/34` ACTIVE) and `## Round 16` in `eric_jordan_room.md`.
- **Auditors (`D-137`):** 3 dedicated T3 Code threads on `sub_q_savant@maxeffort` (`SubQ Savant 1.4` max), dispatched **sequentially** (Auditor 1 -> Auditor 2 -> Auditor 3), empirical verification only.

## Verified (Loop 16 Pre-Flight @ `BIN_SHA 0447b6f8`)
- Go `10/10` (`go vet 0`, `TestEscalateStaleRSSErrorsStartupSweep` PASS, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, `vcs.revision=e1f5cb2c`, `vcs.modified=false` on ALL THREE binaries, PE `Subsystem=2` `IMAGE_SUBSYSTEM_WINDOWS_GUI` on `bin/ti-bridge.exe`), Vitest `41/41 (326/326)`, Python `58/58`, `PRAGMA quick_check=ok`, `foreign_key_check=0`.
- Live Archive (`ordinal:624`, 2026-12-22): `tweets: complete=3300, partial=33 | without embeddings: 58 (57 non-watchlist + 1 partial watchlist 2126706557950034213, watchlist_complete_unembedded=0)`; `tweet_media: 1,312/1,196/730`; `articles: complete=91, preview=2 | without embeddings: 4 (watchlist=0)`; `yt_videos=936, transcripts: complete=852 | without embeddings: 0`; `linkedin: experts=2, posts=56, media=32 (vision=32), linkedin_media_fts=32`; `bookmarks=26 (17/17 Vision)`; `canonical yt_ge13m_box: 344/353` (`boxed >= 344`); `unresolved_blocking_errors=0`; `unresolved_retryable_errors=0`; `RSS_SYNC_FAILED` resolved by action: `12/4/753/202`.
- Live Windows 11 Ops: `C_free=40.637 GiB >> 5 GiB`; `\TweetIntelBridge` `State=Running`, `MainWindowHandle=0`, `PE Subsystem=2`, `ws_mib < 10 MiB`, `GET :3011/v1/status` HTTP `200`; `8/8` `\TweetIntel*` tasks `Hidden=true`, `7/7` non-daemon tasks `LastTaskResult=0` at quiescence (`0x41301` when active).

## Open loops
- `UserByRestId` resolution + `404` `queryId` self-heal shipped in Loop 1 (`scripts/x_notifications_watchlist.py`, Python `58/58` OK).
- `C:\Users\mohit\.codex\AGENTS.md` is absent and `browser-use\SKILL.md` copies in `.claude`/`.codex`/`.agents` still need syncing with the `cdp-share` section (global user-level files outside repo scope).
- `bp6_helium_ban_check` host scope (`G-L10-4`): `config.json` and `.env` are absent on this host, so live runtime scan covers `live_scanned=['AGENTS.md']` alongside all repo files.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN` (requires physical host reboot).

## Loop 16 Host AV & Task Recovery (`2026-12-23`)
- **Resolved `G-L15-1` (P1):** Bharat authorized scoped Defender exclusions (`bin\` and `.t3\scratch`) via `\T3AdminRunner` (`SYSTEM`, zero UAC). Restored attested `bin/ti-bridge.exe` (`SHA256 87F1E24B...`, PE `Subsystem=2`, `MainWindowHandle=0`), re-registered `8/8` hidden `\TweetIntel*` tasks, verified `:3011/health` HTTP `200`, and created fresh backup `ti_backup_20261223_030625.sqlite` (`222,531,584 B`).
- **Protocol v8 Live:** `context/AUDIT_LOOP_PROTOCOL.md` upgraded verbatim to Tasks Protocol v8 (`9d4426a9`, `>98.9`, `0.0–100.0`, `T3 SubQ-Savant-1.4 @ max_effort`).
