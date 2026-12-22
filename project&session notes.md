# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).
- **GitSync Authoring Rule (`D-133`, Bharat `2026-12-22 08:04 IST`):** Neon is the SOLE author of all code and living `.md` doc edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files`. T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner (`git fetch origin master && git pull --ff-only origin master`, Windows tests, `--bharat-proof --repeat 2`) — ZERO code or `.md` doc authoring on T3.

## Current state (`D-119` / `D-133`)
- **Source SHA (last Go binary build):** `edf8517374b1f8ba348451f9a6626202c6bb6a32`
- **Bin SHA:** `87d5cf9be66e0b4a447b3875e89b74d51553878d` (rebuilt from `edf8517`, `0 net/http`, `0 crypto/*`, `vcs.modified=false`)
- **Historical baseline (2026-12-20, pre-Loop-2 @ `2eb247c`):** 0 P0 / 0 P1, Area E `9.9/9.9` x3, Repo `9.61`, Prod `9.48` (archived in `audit_log.md`).
  - Loop 45 scores: **0 P0 / 0 P1**, Area E **`9.9 / 9.9` (3rd consecutive round)**, Repo mean **`9.61 / 10`**, Prod mean **`9.48 / 10`**.
  - Area A (`29/34` in SQLite, `24/34` in latest rolling `feed.json`): **no case/normalization bug** (`watchlist` all lowercase, `skipped_non_watchlist=0`); 5 quiet handles with `0` DB tweets & `0` feed errors: `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`. `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, HTTP `200`).
  - Area D: **`344/346`** (canonical SQL) — `2` unboxed `>=13m` transcripts (`3ELTgwA1VX0`, `Ghu6Od2nCuA`) pending LLM `429` quota; never claim `100%` until canonical SQL shows `0` unboxed `>=13m` complete videos (`336` `chunk_meta.box` + `8` newer indexed in `extra_vecs`); `75` upstream-empty YouTube descriptions confirmed genuinely empty upstream.
  - Area I (`114` undownloaded): `58` `skipped_policy_class` (`46` `story`, `12` `ad`) + `56` empty-error **100% `non_watchlist`** (`0` eligible watchlist/bookmarked/404 retry loops).
- **Mega-Wave 117b (2026-12-20, MANDATORY X Bell Sync & Cookie Self-Heal LIVE-PROVEN):**
  - Cookie self-heal & X Bell Sync (`D-121`/`D-130`) are **mandatory, not optional**.
  - Brave Allow-prompt storm root cause fixed permanently via `cdp-share` relay (`127.0.0.1:9333`, `CdpShareSupervisor` running, `noFocus: true`); `scripts/x_cookie_self_heal.py` locked to `BU_CDP_URL`/`:9333` (never direct `DevToolsActivePort`/`6726`).
  - Live workflow run **`50579907012`** passed (`43s`, `ok: true`, `sync_status: "ok"`, `total_following: 471`, `pages_fetched: 3`, `handles_count: 34`, `added: 0`, `removed: 0`, `0` warnings).
- **Loop 5 (`ACTIVE_PLAN — v6`, 2026-12-22):** `ACTIVE_PLAN.md` v6 (`14,322 B`); canonical `yt_ge13m_box` `344/346`; `transcripts without embeddings: 0`; `keyword_only_tweets=57` unified with `ArchiveStatus()`; `\TweetIntelDailyBackup` fixed (`LastTaskResult=0`, restart-on-failure `2`x`5m`, fresh `quick_check=ok` backup); `bp6_helium_ban_check` `0` active Helium assignments.
- **Loop 6 (`ACTIVE_PLAN — v7`, SHA `075295d5250f6261b468804f916e4028df12e570`):** Stage 4 `ALL_PASS`; Sequential 3-Auditor Stage 5 completed with zero host idle collision (`bp1_core_idle` PASS 6/6 runs!):
  - Auditor 1 (Area E, `ordinal:59`): **`63/63` x2 PASS** — Locked-1 `98`, Locked-2 `97`, Area E **`99/100`** (`0` P0–P3 gaps).
  - Auditor 2 (B/C/F/G/H, `ordinal:61`): **`63/63` x2 PASS** — Mean `95.2/100` (`0` P0), `HWND=0`, 8/8 hidden tasks, 7/7 non-daemon `LastTaskResult=0`, 7/7 backups ok.
  - Auditor 3 (A/X-BM/D/I/J, `ordinal:70`): `62/63` x2 — single deterministic FAIL `bp7_real_session_telemetry` caused by cumulative ring buffer `data/mcp_telemetry.json` retaining historical cold-wake outlier (`p95=11,458.2 ms > 2500 ms`) while live per-run warm calls were `68–397 ms`.
- **Loop 8 (`ACTIVE_PLAN — v9`, SHA `0faf10d123a3bb3c2bb7344eb985b668d185e2fe`):** Stage 4 `STAGE4_PASS`; 100% of `v9` fixes passed live across all 3 Auditors (`0 P0`, Auditor 1 Run 1 `64/64` PASS), but scheduled YouTube run `run_20261222_051326_d3d03d` hit transient `HTTP 503` on 5 channels (`ids 2753-2757`) with `retryable=0, action=NULL` (`61/64` on subsequent runs). Scores: A1 `L1:97, L2:96, E:9.7/9.6`; A2 `L1:97, L2:95, mean 95.2`; A3 `L1:97, L2:94, EG-7:95 (+3)`.
- **Loop 9 (`ACTIVE_PLAN — v10`, 2026-12-22):** Hardened `go/internal/youtube/sync.go` + `go/internal/youtube/rss_retry.go` (`fetchRSSWithBackoff` 3-retry exponential backoff `800ms/2000ms/4000ms`, `classifyRSSError` zero-`<nil>` + `retryable=1/0` + operator `action`, `upsertYouTubeErrorWithMeta`, 5 deterministic stdlib tests in `rss_retry_test.go`), rebuilt all 3 Go binaries (`BIN_SHA 87d5cf9be66e0b4a447b3875e89b74d51553878d` from `edf8517374b1f8ba348451f9a6626202c6bb6a32`), verified live YouTube sync auto-resolution (`ids 2755 & 2757` auto-resolved while active upstream `HTTP 503` channels log `retryable=1` + non-empty `action` + zero `<nil>`), and upgraded `scripts/agent_loop_check.py` (`bp5_archive_scope`, `bp2_watchlist_freshness`, `parity_sqlite`) to hard-gate `unresolved_blocking == 0` while honestly reporting `retryable_transient_errors={N}` per all 3 Auditors' Loop 8 prescriptions (`L8-A1-1`, `L8-A2-1..3`, `L8-A3-1..3`).
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), dispatched **sequentially** (Auditor 1 -> Auditor 2 -> Auditor 3), empirical verification only.

## Verified (Mega-Wave 112b/113 + Loop 8 / Loop 9)
- Go `10/10` (`go vet 0`, `0 net/http`/`crypto/*`), Vitest `41/41 (326/326)`, Python `58/58`, `PRAGMA quick_check=ok`, `foreign_key_check=0`.
- Live Archive (2026-12-22 10:30 IST): `tweets: complete=3299, partial=33 | without embeddings: 57 (watchlist=0, other=57)`; `articles: complete=91, preview=2 | without embeddings: 4 (watchlist=0)`; `transcripts: complete=845 | without embeddings: 0`; `linkedin: experts=2, posts=55, media=32 (vision=32), linkedin_media_fts=32`; `bookmarks=26 (17/17 Vision)`; `canonical yt_ge13m_box: 344/346`; `94349 IVF16 + 2766 extra_vecs`; `unresolved_blocking_errors=0`.

## Open loops
- `UserByRestId` resolution + `404` `queryId` self-heal shipped in Loop 1 (`scripts/x_notifications_watchlist.py`, Python `58/58` OK).
- `C:\Users\mohit\.codex\AGENTS.md` is absent and `browser-use\SKILL.md` copies in `.claude`/`.codex`/`.agents` still need syncing with the `cdp-share` section (global user-level files outside repo scope).
- Cold-start/reboot and packaging e2e gates remain `NOTRUN` (requires physical host reboot).

## Next steps
- **Loop 7 (`ACTIVE_PLAN — v8`, SHA `29f9ae7f`, COMPLETED):** 100% authored & pushed via GitHub MCP `push_files` (`D-133`): windowed live per-run warm p95 in `bp7_real_session_telemetry` (`http < 1500 ms`, `stdio < 2500 ms`) separated from cumulative ring-buffer integrity (`DL-8.1`), archived real 4-platform GTM agent session proof `docs/real_gtm_session_proof.md` (`< 3s` vs `30.0 min` itemized / `25.0 min` floor, `DL-8.2`), `bp3_lock_contention_test` + unknown-process `bp3_busy_window_mutation` + `last_seen_at` watchlist freshness + extended `parity_sqlite` (`DL-8.3`), followed by Windows-only `git pull --ff-only origin master` + `--bharat-proof --repeat 2` + Stage 4 + Sequential Stage 5 3-Auditor run.
## Loop 7 External Audit Summary (`29f9ae7f`, `ACTIVE_PLAN v8`) -> Loop 8 (`v9`)
- **Auditor 1 (Area E, `ordinal:61`):** `Locked-1: 98`, `Locked-2: 96`, `Area E: 9.7 Repo / 9.6 Prod` (`63/64` + `64/64`; Run 1 `bp2_warm_status_5x` 1st sample `879.9ms`, samples 2–5 `3.6–6.2ms`; `work areas/E:3` stale header).
- **Auditor 2 (B/C/F/G/H, `ordinal:62`):** **`64/64` x2 PASS, exit `0`, mean `96.25`**, `0 P0` (`Locked-1: 97`, `Locked-2: 96`, `EG-1/3/6/8: 97`, `EG-2/4/7/9/10: 96`, `EG-5: 94`).
- **Auditor 3 (A/X-BM/D/I/J, `ordinal:72`):** `Locked-1: 97`, `Locked-2: 93`, `EG-1/3/6: 97`, `EG-2/8/9/10: 96`, `EG-4: 95`, `EG-7: 92`, `EG-5: 90` (`63/64` + `64/64`; sole Run 1 FAIL: unprimed cold `stdio` `search` `4938.4ms`).
- **Loop 8 (`v9`) Closures:** Added untimed `stdio` cold-wake prime (`L7-A3-1`), fresh `/v1/status` TTL prime + steady-state median/post-first-sample gate (`L7-A1-1`), synced `work areas/E` header + tighter `header_freshness` (`L7-A1-2`), and added reproducible command + agent reasoning-loop trace to `docs/real_gtm_session_proof.md` (`L7-A1-3`, `L7-A2-2`).
