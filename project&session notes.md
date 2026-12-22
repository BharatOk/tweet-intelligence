# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows (`HWND=0`, `ti-bridge.exe` MUST be built with `-H=windowsgui` PE `Subsystem=2`); never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).
- **GitSync Authoring Rule (`D-133`, Bharat `2026-12-22 08:04 IST`):** Neon is the SOLE author of all code and living `.md` doc edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files`. T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner (`git fetch origin master && git pull --ff-only origin master`, Windows tests, `--bharat-proof --repeat 2`) — ZERO code or `.md` doc authoring on T3.

## Current state (`D-119` / `D-133`)
- **Source SHA (Go binary build):** `e1f5cb2c7b3fa625363e59dcff7dc0df568aaab8` (`f6c11d0d` + `9c570e8d` + `e1f5cb2c`; `git diff e1f5cb2c..HEAD -- go/` empty)
- **Single Final Bin SHA (Loops 11–12):** `0447b6f827e84fe9a0bcfaf13f7253430a539c2e` (clean-tree `%TEMP%\ti-clean-bin-l11-gui\` build from `e1f5cb2c`, `CGO_ENABLED=0`, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, **`vcs.modified=false` on ALL THREE binaries**, **PE `Subsystem=2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) verified on `bin/ti-bridge.exe`**):
  - `bin/ti-core.exe`: `63BA4B6EF07B08293C4C55EF4F499E8641D0E8DDE6BF62BF8AC52A856345DFB6`
  - `bin/ti-mcp.exe`: `2577E12D0EA7F09A998323EB2F1138CC25982B69481F6A815569F652AB78DA77`
  - `bin/ti-bridge.exe`: `87F1E24BFF21302EDCFF365DB994460B18D61DC45EC374E362D537253A34CB35`
- **Historical baseline (2026-12-20, pre-Loop-2 @ `2eb247c`):** 0 P0 / 0 P1, Area E `9.9/9.9` x3, Repo `9.61`, Prod `9.48` (archived in `audit_log.md`).
  - Area A (`29/34` in SQLite, `24/34` in latest rolling `feed.json`): **no case/normalization bug** (`watchlist` all lowercase, `skipped_non_watchlist=0`); 5 quiet handles with `0` DB tweets & `0` feed errors: `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`. `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, HTTP `200`).
  - Area D: **`344/346`** (canonical SQL) — `2` unboxed `>=13m` transcripts (`3ELTgwA1VX0`, `Ghu6Od2nCuA`) pending LLM `429` quota; never claim `100%` until canonical SQL shows `0` unboxed `>=13m` complete videos (`336` `chunk_meta.box` + `8` newer indexed in `extra_vecs`); `75` upstream-empty YouTube descriptions confirmed genuinely empty upstream.
  - Area I (`114` undownloaded): `58` `skipped_policy_class` (`46` `story`, `12` `ad`) + `56` empty-error **100% `non_watchlist`** (`0` eligible watchlist/bookmarked/404 retry loops).
- **Mega-Wave 117b (2026-12-20, MANDATORY X Bell Sync & Cookie Self-Heal LIVE-PROVEN):**
  - Cookie self-heal & X Bell Sync (`D-121`/`D-130`) are **mandatory, not optional**. Brave Allow-prompt storm root cause fixed permanently via `cdp-share` relay (`127.0.0.1:9333`, `CdpShareSupervisor` running, `noFocus: true`); `scripts/x_cookie_self_heal.py` locked to `BU_CDP_URL`/`:9333`. Live workflow run **`50579907012`** passed (`43s`, `ok: true`, `handles_count: 34`).
- **Loops 5–10 Summary (archived in `audit_log.md`):**
  - Loops 5–8: `yt_ge13m_box` `344/346`, `0` unembedded transcripts, `\TweetIntelDailyBackup` `LastTaskResult=0`, sequential 3-auditor Stage 5, windowed live per-run warm p95 (`bp7`), frozen `docs/real_gtm_session_proof.md`, untimed `stdio` prime.
  - Loop 9 (`v10`, `c07998b6`): Protocol v4.0 (`3-Ring Boundary Contract`, `ti_reference_ledger.md`, Two-Layer `eric_jordan_office.md`), `64/64` x2 PASS across all 3 auditors (`0 P0`, `0 P1`, 0 Ring-3 deductions).
  - Loop 10 (`v11`, `bc740893`): `0 P0`, `0 P1`, A1 `99/98/Area E 99·98`, A2 `98/96/Mean 96.25`, A3 `98/98/50x YES`.
- **Loop 11 (`ACTIVE_PLAN — v12`, Locked SHA `83b9356ce0071fa12e30698a0ac62449682be869`, 2026-12-22 — Zero-Window Fix + 3/3 `64/64` x2 PASS):**
  - **Root-caused & permanently fixed visible Windows Terminal popups / `0xC000013A`:** Rebuilt `bin/ti-bridge.exe` cleanly at `BIN_SHA 0447b6f8` with `-ldflags="-s -w -H=windowsgui"` (PE `Subsystem=2`, `MainWindowHandle=0`), hardened `\TweetIntelLLMDrain` (`RestartCount=2 / PT5M`), and added permanent PE `Subsystem == 2` post-build assertion to `scripts/build-go.ps1`.
  - **Closed `G-L10-1..4`:** Added `escalateStaleRSSErrors(db, now)` startup sweep (`sync.go`/`rss_retry.go`, `go test 10/10` PASS), drained live RSS error ledger to **`0` unresolved** (`16` prior transient HTTP 503 rows resolved: `12` stamped `action='auto_resolved_on_http_200_recovery'` + `4` legacy Loop 9 rows `action=NULL`), published §4 `sha256` triplet attestation, and re-tagged pre-v4 ledger rows so `30/30` `ACTIVE` rows are verbatim-backed.
  - **Loop 11 3-Auditor Verbatim Scoreboard (`0 P0`, `0 P1`, `0 AUD-L11-*`, ALL 3 passed `64/64` x2 `exit 0`):**
    - Auditor 1 (Area E, `ordinal:69`): **`Locked-1: 99`, `Locked-2: 98`, `Area E: 99 Repo · 98 Prod (9.9/9.8)`** (`0 P0–P2`; 1 P3 `A1-L11-P3`: state task health as `LastTaskResult=0` at quiescence or `0x41301` when actively running).
    - Auditor 2 (B/C/F/G/H, `ordinal:70`): **`Locked-1: 98`, `Locked-2: 97`, `Mean: 97.4`** (`EG-1:98, EG-2:97, EG-3:98, EG-4:97, EG-5:96, EG-6:98, EG-7:97, EG-8:98, EG-9:97, EG-10:98`; `0 P0, 0 P1`; Vitest flaked `2/326` on Run 1 then passed `326/326` on Run 2).
    - Auditor 3 (A/X-BM/D/I/J, `ordinal:79`): **`Locked-1: 98`, `Locked-2: 99`, `Mandatory 50x Test: YES (Ring 1/2)`** (`EG-1/2/4/8:98, EG-3:99, EG-5/6/7/10:97, EG-9:96`; Prod `A 9.7, X-BM 9.7, D 9.6, I 9.7, J 9.7`; `0 P0–P2`; 1 P3 `G-L11-1`: exact `16 = 12 stamped + 4 legacy` split).
- **Loop 12 (`ACTIVE_PLAN — v13`, 2026-12-22 — Precision Closure for Unanimous `> 96`):**
  - Closed `G-L11-1` (`16` prior transient HTTP 503 rows resolved: `12` stamped `auto_resolved_on_http_200_recovery` + `4` legacy `action=NULL`), `A1-L11-P3` (quiescent `7/7` non-daemon `LastTaskResult=0` or `0x41301` when actively running), and `A2-L11-1/2` (archived Loop 11 `97.4` scoreboard + verified idle-host `npx vitest run` `41/41 (326/326)` + `--repeat 2` `64/64` x2 + `bp3_lock_contention_test` `blocked_with_pid=True`). Zero Go edits (`BIN_SHA 0447b6f8` unchanged & final).
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), dispatched **sequentially** (Auditor 1 -> Auditor 2 -> Auditor 3), empirical verification only.

## Verified (Loop 12 @ `BIN_SHA 0447b6f8`)
- Go `10/10` (`go vet 0`, `TestEscalateStaleRSSErrorsStartupSweep` PASS, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, `vcs.revision=e1f5cb2c`, `vcs.modified=false` on ALL THREE binaries, PE `Subsystem=2` `IMAGE_SUBSYSTEM_WINDOWS_GUI` on `bin/ti-bridge.exe`), Vitest `41/41 (326/326)`, Python `58/58`, `PRAGMA quick_check=ok`, `foreign_key_check=0`.
- Live Archive (2026-12-22): `tweets: complete=3299, partial=33 | without embeddings: 58 (57 non-watchlist + 1 partial watchlist 2126706557950034213, watchlist_complete=0)`; `articles: complete=91, preview=2 | without embeddings: 4 (watchlist=0)`; `transcripts: complete=845 | without embeddings: 0`; `linkedin: experts=2, posts=55, media=32 (vision=32), linkedin_media_fts=32`; `bookmarks=26 (17/17 Vision)`; `canonical yt_ge13m_box: 344/346`; `94349 IVF16 + 2765 extra_vecs`; `unresolved_blocking_errors=0`; `unresolved_rss_errors=0` (`16` prior transient HTTP 503 rows resolved: `12` stamped `action='auto_resolved_on_http_200_recovery'` + `4` legacy Loop 9 rows `action=NULL`).
- Live Windows 11 Ops: `\TweetIntelBridge` `State=Running`, `MainWindowHandle=0`, `PE Subsystem=2`, `ws_mib < 10 MiB`, `GET :3011/v1/status` HTTP `200`; `8/8` `\TweetIntel*` tasks `Hidden=true`, `7/7` non-daemon tasks `LastTaskResult=0` at quiescence (`0x41301` `SCHED_S_TASK_RUNNING` when actively executing).

## Open loops
- `UserByRestId` resolution + `404` `queryId` self-heal shipped in Loop 1 (`scripts/x_notifications_watchlist.py`, Python `58/58` OK).
- `C:\Users\mohit\.codex\AGENTS.md` is absent and `browser-use\SKILL.md` copies in `.claude`/`.codex`/`.agents` still need syncing with the `cdp-share` section (global user-level files outside repo scope).
- `bp6_helium_ban_check` host scope (`G-L10-4`): `config.json` and `.env` are absent on this host, so live runtime scan covers `live_scanned=['AGENTS.md']` alongside all repo files.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN` (requires physical host reboot).
