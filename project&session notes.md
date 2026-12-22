# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **Source SHA:** `b59ec66564aa0f89ff8cc3eca6b488ef5ccdcf9f` (`SOURCE_SHA_LOOP4`)
- **Bin SHA:** `49add5f3e7b37aa4563b333ce7b8fd92d2a30f38` (`BIN_SHA_LOOP4`, rebuilt from `b59ec66`)
- **Historical baseline (2026-12-20, pre-Loop-2 @ `2eb247c`):** 0 P0 / 0 P1, Area E `9.9/9.9` x3, Repo `9.61`, Prod `9.48` (archived in `audit_log.md`).
  - Loop 45 scores: **0 P0 / 0 P1**, Area E **`9.9 / 9.9` (3rd consecutive round)**, Repo mean **`9.61 / 10`**, Prod mean **`9.48 / 10`**.
  - Area A (`29/34` in SQLite, `24/34` in latest rolling `feed.json`): **no case/normalization bug** (`watchlist` all lowercase, `skipped_non_watchlist=0`); 5 quiet handles with `0` DB tweets & `0` feed errors: `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`. `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, HTTP `200`).
  - Area D: **`344/346`** (canonical SQL) — `1` unboxed `>=13m` transcript (`Ghu6Od2nCuA`) pending LLM `429` quota; never claim `100%` until canonical SQL shows `0` unboxed `>=13m` complete videos have `box_valid=1` & `topic_boxes` JSON (`336` `chunk_meta.box` + `8` newer indexed in `extra_vecs`/`558` vecs); `74/842` complete missing `videos.description` (no YT spam performed).
  - Area I (`114` undownloaded): `58` `skipped_policy_class` (`46` `story`, `12` `ad`) + `56` empty-error **100% `non_watchlist`** (`0` eligible watchlist/bookmarked/404 retry loops).
  - Synced all 10 `work areas/*.md` headers (+ `G §6`) to Wave 118 / Loop 45 -> Audit Loop 46 Ready.
- **Mega-Wave 117b (2026-12-20, MANDATORY X Bell Sync & Cookie Self-Heal LIVE-PROVEN):**
  - Cookie self-heal & X Bell Sync (`D-121`/`D-130`) are **mandatory, not optional**.
  - Brave Allow-prompt storm root cause fixed permanently via `cdp-share` relay (`127.0.0.1:9333`, `CdpShareSupervisor` running, `noFocus: true`); `scripts/x_cookie_self_heal.py` locked to `BU_CDP_URL`/`:9333` (never direct `DevToolsActivePort`/`6726`).
  - Run `50578229868` had failed Bell Sync (`account_verification_failed`, `HTTP 404/404`) because `x.com/home` HTML stopped embedding `rest_id`/`user_id` and `x-cloud-collector.yml` omitted `X_TWID`.
  - Synced fresh `X_AUTH_TOKEN` (`len=40`), `X_CT0` (`len=160`), `X_TWID` (`len=23`) via `127.0.0.1:9333` + stdin `gh secret set` (zero prompts, zero secret printing), set `ENABLE_X_BELL_SYNC=true`, added `X_TWID` to `x-cloud-collector.yml`.
  - Live workflow run **`50579907012`** passed (`43s`, `ok: true`, `sync_status: "ok"`, `total_following: 471`, `pages_fetched: 3`, `handles_count: 34`, `added: 0`, `removed: 0`, `0` warnings).
  - `bin\ti-core.exe sync-cloud -data-dir data`: exit `0`, `51.1s`, `fetched=887`, `skipped_existing=862`, `updated=3`, `bookmarks_updated=24`, `linkedin_posts_saved=51`, `media_upserted=369`, `skipped_non_watchlist=0`, `collector_errors=[]`. Python **52/52 OK**.
- **Mega-Wave 116:** Area B live gates PASS (887-record ingest; 316/316 HTTP 200 during active writes, 0 `SQLITE_BUSY`, `quick_check=ok`; 27 mid-fetch route switches, 0 exceptions/console errors); Go `10/10`, Vitest `41/41` (`323/323`).
- **Loop 5 (`ACTIVE_PLAN - v6`, 2026-12-22):** `ACTIVE_PLAN.md` v6 (`14,322 B`, full schema); canonical `yt_ge13m_box` `344/346` (`3ELTgwA1VX0`, `Ghu6Od2nCuA` pending LLM `429` quota); `transcripts without embeddings: 0` after local `backfill-vectors`; `keyword_only_tweets=57` unified with the exact `ArchiveStatus()` SQL; `\TweetIntelDailyBackup` fixed (`LastTaskResult=0`, restart-on-failure `2`x`5m`, fresh `ti_backup_20261222_014035.sqlite` `quick_check=ok`); `bp6_helium_ban_check` `0` active Helium assignments; `--bharat-proof --check-docs` `59/59` on two consecutive runs.
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), empirical verification only.

## Verified (Mega-Wave 112b/113)
- Cloud feed (forced fetch of `cloud-x-feed`): `generated_at 2026-12-19T21:08:02Z`, `provider=apify:hyperbach~x-tweet-scraper`, `collector_status=ok`, `handles_polled=34`, `records_total=893`; stale tracking ref had shown `808`/`degraded_partial`.
- `bin\ti-core.exe sync-cloud -data-dir data`: exit `0`, `76.8 s`, `fetched=893`, `collector_status=ok`, `bookmarks_updated=24`, `linkedin_posts_saved=50`, `articles_skipped=19`.
- `/v1/status` (`:3011`): `sources.x.status=idle`, `x_state=idle`, `x_total=3285` then `3369` after the next cloud sync, `last_run=2026-12-19T21:34:49Z`; DB watchlist `34` (cloud polled `34`, 1:1).
- Port `41937` from the brief is **not listening**; the live Core was queried through the bridge on `:3011`.
- Brave CDP `6726`: TCP reachable, but `GET /json/list` returns an HTTP error (no page targets), so `Network.getAllCookies` could not be exercised; `cookies_found=False` via the `/json/version` fallback.
- Vitest: `npm test` `41/41` (`323/323`) and plain `npx vitest run` `41/41` (`323/323`); Go `9/9`; Python `49/49`.

## Open loops
- `UserByRestId` resolution + `404` `queryId` self-heal shipped in Loop 1 (`scripts/x_notifications_watchlist.py`, Python `58/58` OK).
- `C:\Users\mohit\.codex\AGENTS.md` is absent and `browser-use\SKILL.md` copies in `.claude`/`.codex`/`.agents` still need syncing with the `cdp-share` section (global user-level files outside repo scope).
- Cold-start/reboot and packaging e2e gates remain `NOTRUN`.

## Next steps
- Loop 3 Stage 3 (`ACTIVE_PLAN - v4`) implemented: bounded `/v1/status` (5s TTL + change-token invalidation + 350ms wait, read-only active-run path), per-process `mcp_telemetry` persistence, `--bharat-proof` + 5-doc parity/hygiene gate in `scripts/agent_loop_check.py`, YT InnerTube `simpleText` fallback + live `clientVersion`, Topic-Box restore after an accidental wipe (`368/368`, queue `done=368 pending=1`). Bharat Proof `37/37` PASS (idle `0` procs, warm `/v1/status` `[2.7, 2.0, 2.0, 2.2, 1.9] ms`, GTM scorecard both transports, em-dash + FAIL-continuity gates, 5-doc parity + hygiene); 36-call RAM peak WS `18.79` / Private `21.30 MiB`; `quick_check=ok`, `0` FK violations. Ready for Loop 3 Stage 4 verifier & External Auditor.
