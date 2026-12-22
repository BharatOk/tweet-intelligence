# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows (`HWND=0`, `ti-bridge.exe` MUST be built with `-H=windowsgui` PE `Subsystem=2`); never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).
- **GitSync Authoring Rule (`D-133`, Bharat `2026-12-22 08:04 IST`):** Neon is the SOLE author of all code and living `.md` doc edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files`. T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner (`git fetch origin master && git pull --ff-only origin master`, Windows tests, `--bharat-proof --repeat 2`) — ZERO code or `.md` doc authoring on T3.

## Current state (`D-119` / `D-133`)
- **Source SHA (Go binary build):** `e1f5cb2c7b3fa625363e59dcff7dc0df568aaab8` (`f6c11d0d` + `9c570e8d` + `e1f5cb2c`; `git diff e1f5cb2c..HEAD -- go/` empty)
- **Single Final Bin SHA (Loops 11–14):** `0447b6f827e84fe9a0bcfaf13f7253430a539c2e` (clean-tree `%TEMP%\ti-clean-bin-l11-gui\` build from `e1f5cb2c`, `CGO_ENABLED=0`, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, **`vcs.modified=false` on ALL THREE binaries**, **PE `Subsystem=2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) verified on `bin/ti-bridge.exe`**):
  - `bin/ti-core.exe`: `63BA4B6EF07B08293C4C55EF4F499E8641D0E8DDE6BF62BF8AC52A856345DFB6`
  - `bin/ti-mcp.exe`: `2577E12D0EA7F09A998323EB2F1138CC25982B69481F6A815569F652AB78DA77`
  - `bin/ti-bridge.exe`: `87F1E24BFF21302EDCFF365DB994460B18D61DC45EC374E362D537253A34CB35`
- **Historical baseline (2026-12-20, pre-Loop-2 @ `2eb247c`):** 0 P0 / 0 P1, Area E `9.9/9.9` x3, Repo `9.61`, Prod `9.48` (archived in `audit_log.md`).
  - Area A (`29/34` in SQLite, `24/34` in latest rolling `feed.json`): **no case/normalization bug** (`watchlist` all lowercase, `skipped_non_watchlist=0`); 5 quiet handles with `0` DB tweets & `0` feed errors: `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`. `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, HTTP `200`).
  - Area D: **`344/353`** (canonical SQL as of 2026-12-22: `9` unboxed `>=13m` = `2` original `3ELTgwA1VX0`/`Ghu6Od2nCuA` + `7` live-growth videos pending upstream LLM `429` quota; growth-safe gate `boxed >= 344`; never claim `100%` while `boxed < total`); `75` upstream-empty YouTube descriptions confirmed genuinely empty upstream.
  - Area I (`114` undownloaded): `58` `skipped_policy_class` (`46` `story`, `12` `ad`) + `56` empty-error **100% `non_watchlist`** (`0` eligible watchlist/bookmarked/404 retry loops).
- **Mega-Wave 117b (2026-12-20, MANDATORY X Bell Sync & Cookie Self-Heal LIVE-PROVEN):**
  - Cookie self-heal & X Bell Sync (`D-121`/`D-130`) are **mandatory, not optional**. Brave Allow-prompt storm root cause fixed permanently via `cdp-share` relay (`127.0.0.1:9333`, `CdpShareSupervisor` running, `noFocus: true`); `scripts/x_cookie_self_heal.py` locked to `BU_CDP_URL`/`:9333`. Live workflow run **`50579907012`** passed (`43s`, `ok: true`, `handles_count: 34`).
- **Loops 5–11 Summary (archived in `audit_log.md`):**
  - Loops 5–10: `0` unembedded transcripts, `\TweetIntelDailyBackup` `LastTaskResult=0`, sequential 3-auditor Stage 5, Protocol v4.0 (`3-Ring Boundary Contract`, `ti_reference_ledger.md`, Two-Layer `eric_jordan_office.md`), YouTube RSS exponential backoff + `applyRSSEscalation` + `escalateStaleRSSErrors`.
  - Loop 11 (`v12`, `83b9356c`): Permanently fixed visible Windows Terminal popups / `0xC000013A` via `-H=windowsgui` (`BIN_SHA 0447b6f8`, PE `Subsystem=2`, `MainWindowHandle=0`), hardened `\TweetIntelLLMDrain`, added PE `Subsystem == 2` assertion in `scripts/build-go.ps1`, drained RSS error ledger to `0` unresolved; ALL 3 auditors passed `64/64` x2 (`0 P0`, `0 P1`, `0 AUD-L11-*`).
- **Loop 12 (`ACTIVE_PLAN — v13`, Locked SHA `23ca668ede5605e9944c3048503c29122f442d44`, 2026-12-22 — 3-Auditor Verbatim Scoreboard):**
  - All 3 auditors confirmed `0 P0`, `0 P1`, `0 AUD-L12-*`, Go `10/10` (`vet 0`), Vitest `41/41 (326/326) exit 0`, Python `58/58`, immutable `BIN_SHA 0447b6f8` (`vcs.modified=false` x3, PE `Subsystem=2`).
  - Auditor 1 (Area E, `ordinal:71`): **`Locked-1: 99`, `Locked-2: 98`, `Area E: 99 Repo · 98 Prod (9.9/9.8)`** (`64/64` x2 PASS, `0 P0–P2`; 2 P3 notes: `A1-L12-P3-1` exact SQL `RSS_SYNC_FAILED` action breakdown; `A1-L12-P3-2` office Layer 1 thinning).
  - Auditor 2 (B/C/F/G/H, `ordinal:72`): **`Locked-1: 98`, `Locked-2: 96`, `Mean: 97.4`** (`EG-1/2/3/4/6/10:98, EG-7/8/9:97, EG-5:96`; `64/64` x2 PASS; 1 P2 `A2-L12-1` Round 12 3-room compression + 1 P3 `A2-L12-2` `TI-L7-10` paraphrase).
  - Auditor 3 (A/X-BM/D/I/J, `ordinal:81`): **`Locked-1: 98`, `Locked-2: 95`** (`EG-3:99, EG-4/6/7/10:97, EG-2/9:96, EG-1/5:94, EG-8:92`; `57/64` x2 due to 5h live-growth drift `923->932` YT, `55->56` LI, `344/346->344/353` canonical box + `2` partial-span transcripts `G-L12-1/2/3`).
- **Loop 13 (`ACTIVE_PLAN — v14`, Locked SHA `b9c6e2956a4021811217bd551974cea994521a51`, 2026-12-22 — 3-Auditor Verbatim Scoreboard):**
  - ALL 3 auditors passed **`64/64` x2 (`exit 0`)**, `0 P0`, `0 P1`, `0 AUD-L13-*`, Go `10/10`, Vitest `41/41 (326/326)`, Python `58/58`, `852/852` embedded transcripts, `30/30` verbatim ledger rows, immutable `BIN_SHA 0447b6f8`.
  - A1 (`ordinal:73`): **`99/97/Area E 99·98`** (ALL `> 96`; 1 P2 `A1-L13-P2-1` unlabeled floor regexes); A2 (`ordinal:74`): **`98/97/Mean 97.7`** (ALL `> 96` unanimous); A3 (`ordinal:83`): **`98/98`** (`EG-1..8,10:97–99`, `EG-9:96`, `D:9.6`, 1 P3 `G-L13-1` loose `200` lag bound).
- **Loop 14 (`ACTIVE_PLAN — v15`, 2026-12-22):** Label-tethered every `_floor_ok` regex (`A1-L13-P2-1`), tightened floor `max_lag` from `200 -> 50` (`G-L13-1`), added `lock_holder_pid` to `bp1_core_idle` (`A2-L13-STEP-15.4.1`, 0 new gates), archived Loop 13 scores, and appended full 5-room Round 14 office. Zero Go/bin edits (`BIN_SHA 0447b6f8` unchanged).
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), dispatched **sequentially** (Auditor 1 -> Auditor 2 -> Auditor 3), empirical verification only.

## Verified (Loop 14 @ `BIN_SHA 0447b6f8`)
- Go `10/10` (`go vet 0`, `TestEscalateStaleRSSErrorsStartupSweep` PASS, `go list -deps` `deps_net_http=0`, `deps_crypto=0`, `vcs.revision=e1f5cb2c`, `vcs.modified=false` on ALL THREE binaries, PE `Subsystem=2` `IMAGE_SUBSYSTEM_WINDOWS_GUI` on `bin/ti-bridge.exe`), Vitest `41/41 (326/326)`, Python `58/58`, `PRAGMA quick_check=ok`, `foreign_key_check=0`.
- Live Archive (2026-12-22 snapshot after `backfill-vectors`): `tweets: complete=3300, partial=33 | without embeddings: 58 (57 non-watchlist + 1 partial watchlist 2126706557950034213, watchlist_complete_unembedded=0)`; `tweet_media: 1,312/1,196/730`; `articles: complete=91, preview=2 | without embeddings: 4 (watchlist=0)`; `yt_videos=932, transcripts: complete=852 | without embeddings: 0`; `linkedin: experts=2, posts=56, media=32 (vision=32), linkedin_media_fts=32`; `bookmarks=26 (17/17 Vision)`; `canonical yt_ge13m_box: 344/353` (`boxed >= 344`); `94,349 IVF16 + 3,177 extra_vecs` (`76,693 chunk_meta`); `unresolved_blocking_errors=0`; `unresolved_retryable_errors=0`; `RSS_SYNC_FAILED` resolved by action: `12` `auto_resolved_on_http_200_recovery` + `4` `"Auto-retries on next YouTube sync; auto-resolves on HTTP 200"` + `753` `"Check logs and retry"` + `202` `<NULL>`.
- Live Windows 11 Ops: `\TweetIntelBridge` `State=Running`, `MainWindowHandle=0`, `PE Subsystem=2`, `ws_mib < 10 MiB`, `GET :3011/v1/status` HTTP `200`; `8/8` `\TweetIntel*` tasks `Hidden=true`, `7/7` non-daemon tasks `LastTaskResult=0` at quiescence (`0x41301` `SCHED_S_TASK_RUNNING` when actively executing).

## Open loops
- `UserByRestId` resolution + `404` `queryId` self-heal shipped in Loop 1 (`scripts/x_notifications_watchlist.py`, Python `58/58` OK).
- `C:\Users\mohit\.codex\AGENTS.md` is absent and `browser-use\SKILL.md` copies in `.claude`/`.codex`/`.agents` still need syncing with the `cdp-share` section (global user-level files outside repo scope).
- `bp6_helium_ban_check` host scope (`G-L10-4`): `config.json` and `.env` are absent on this host, so live runtime scan covers `live_scanned=['AGENTS.md']` alongside all repo files.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN` (requires physical host reboot).
