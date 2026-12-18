# Neon Self-Audit Loop 13

- **Audited Commit SHA**: `3f2730677f5a9e2750108bb80871366baf624639` (Wave 72, 3-way synced VM == GitHub `origin/master` == Laptop; Go binaries built cleanly from parent source SHA `a3b692d825a92bf4ba893ac31c46565f61642085` with `vcs.modified=false`)
- **Audit Date**: 2026-12-18
- **Auditor**: Neon (Gemini — independent empirical adversarial audit, `D-124` / `D-126`)
- **Overwrite-in-Place Law**: Per Bharat's explicit directive (2026-12-18), this file **always holds ONLY the latest Neon Self-Audit loop**. Every new self-audit loop overwrites this file completely with zero retained prior-loop prose.
- **Release Gate (`D-127`)**: **NOT MET** — `0 / 11` areas at `2/2` consecutive honest `10.0 / 10` across both Neon and DeepSeek 4.1 Flash (`max`). **0 P0s certified across all 11 areas.** Continuing automatically into **Mega-Wave 73 -> Loop 14**.

## Honest Empirical Scorecard (Loop 13 — Wave 72 `3f273067`)

| Area | Domain | Neon Loop 13 Score | Status vs 2x 10/10 Gate | Primary Proven Findings & Gaps |
|---|---|---:|---|---|
| **A** | X Capture & Watchlist | **7.4 / 10** | `0/2` Open | 0 P0s. Live `:3011` extension auto-wake broken without stored bridge token (`GET /health` returns 401 without Bearer); ~50% scheduled local X non-success (debugger disconnect); `config/x_watchlist.json` 32 vs 33 (`blackhatwizardd`); Vitest 5s timeout flakiness under load. |
| **B** | Run Lifecycle | **8.6 / 10** | `0/2` Open | 0 P0s. Reconcile Pass O/P/Q live and unit-tested, but Pass O only executes during daily 03:30 `reconcile-db` so stale `x/scheduled` runs linger in `active_run`; `posted_ts IS NULL` rose to `19`. |
| **C** | Core & Go Binaries | **9.0 / 10** | `0/2` Open | 0 P0s. Real Win32 Job Object (`exec_job_windows.go`) live in `drain.go` + `media_vision.go`, 9/9 Go test packages PASS, PE `.data < 1 MiB` (`149,504 B`), `0 net/http`, `0 crypto/*`; held back by `go vet ./...` 3 `unsafe.Pointer` warnings & untested Job Object helper. |
| **D** | YouTube | **8.9 / 10** | `0/2` Open | 0 P0s. 18/18 channels, 901/841 videos, 56,790 `chunk_meta`, 796/796 `extra_vecs`, 343/343 `>=13m` boxed; held back by `videos.description` `315/841` complete (`261/367` boxed lack description), `+6h` `LIVE_STREAM_OFFLINE` `retry_after` backoff, and stale doc numbers. |
| **E** | Retrieval, MCP & LLM | **8.0 / 10** | `0/2` Open | 0 P0s. Broad `search` vision cap `<=3` + real vision `rel` PASS, `related_content` bare `youtube:<vid>` PASS, `daily_brief` RT dedupe PASS; held back by LinkedIn/Bookmarks not wired into MCP, `whats_new` `"The post is a..."` rejection-rationale leaks, `backfill-vectors` stall, and 2 vision highlight leaks (balcony selfie / video-conference grid). |
| **F** | Operations, Backups & RAM | **9.0 / 10** | `0/2` Open | 0 P0s. Passive `GET /health` `core:"sleeping"` (`auto_woke:false`, 250 ms) live-proven without waking `ti-core.exe`, 8/8 zero-window tasks, 7/7 backups `quick_check=ok` with 0 sidecars; held back by `\TweetIntelMediaSync` `LastTaskResult=0xFFFFFFFF` with no `--log` and untested `probeHealth` 5s deadline. |
| **G** | Protocol, Docs & Error Ledger | **8.5 / 10** | `0/2` Open | 0 P0s. Root char caps met (`33,206 <= 35,000` / `13,690 <= 15,000`), but Loop 13 caught prior-wave drift across living docs & `AUDIT_LOOP_LOG.md` appended history — both fixed in Wave 73. |
| **H** | YT Error Surfacing & Extension UI | **8.8 / 10** | `0/2` Open | 0 P0s. `0` stale watchlist-sync key occurrences (`ti_watchlist_sync_status` live), `Retry due (next sync)` + 4th test PASS, 67/67 Vitest (`797/797`); held back by `LinkedInTab.tsx` hardcoded `0` posts (API omits counts) and Vitest 5s default timeout flakiness. |
| **I** | X Media & Vision | **8.7 / 10** | `0/2` Open | 0 P0s. `0` stale errors on processed rows, `MediaStats.failed=0`, `unregistered_media_tweets=0`, `646/646` `vision_summary` <-> `tweet_media_fts`, `1,129/1,129` disk files; held back by live `pending_vision=16` (`@blackhatwizardd`) and `\TweetIntelMediaSync` `0xFFFFFFFF`. |
| **J** | LinkedIn Cloud Experts (`D-129`) | **4.5 / 10** | `0/2` Open | 0 P0s. Schema, Apify collector, workflow, `LinkedInTab.tsx`, and CRUD API scaffold live, but 0 live Apify runs without `APIFY_TOKEN`, and missing MCP tools, `sync-linkedin` CLI, media/Vision pipeline, enable/disable toggle, and live post/media counts — code gaps fixed in Wave 73. |
| **X-BM** | Cloud X Bookmarks (`D-128`) | **5.0 / 10** | `0/2` Open | 0 P0s. Collector, workflow, `is_bookmarked` schema, and `sync-cloud` ingestion live, but 0 live workflow runs without `X_AUTH_TOKEN`/`X_CT0` and missing media/LLM/MCP wiring — code gaps fixed in Wave 73. |

## Mega-Wave 73 Closure Plan (Code, Ops & Docs)

1. **Bridge Wake, Tasks & Core Hygiene (Areas A, B, C, F):** Add explicit `POST /v1/wake` + fix extension `:3011` cold-wake path, pin `probeHealth` 5s deadline + `exec_job_windows.go` unit tests, resolve `go vet` 3 `unsafe.Pointer` warnings, add periodic stale `x/scheduled` reaping + `posted_ts` Snowflake backfill, add `--log` telemetry to `\TweetIntelMediaSync` and drain `pending_vision=16`, sync `config/x_watchlist.json` to 33 handles, and enforce `config/vite.config.ts` `testTimeout: 30000` in default `npm test`.
2. **MCP Retrieval, LinkedIn & Bookmarks Wiring (Areas E, H, I, J, X-BM):** Wire `linkedin` and `is_bookmarked` into MCP (`search`, `research`, `pull`, `read_source`, `read_media`, `expert_dossier`, `archive_status`, `bookmarks`), add `sync-linkedin` CLI + LinkedIn media/Vision drain + `PATCH /v1/linkedin/experts/{handle}` + `GET /v1/linkedin/status` + real `post_count`/`media_count` in `GET /v1/linkedin/experts` & `LinkedInTab.tsx`, include `OR is_bookmarked=1` in media/LLM pipelines, tighten `whats_new` rejection-rationale filtering (`"The post is a..."` / `"This is a..."`) + `isLowSignalVisionSummary` (balcony/video-conference stills), bound `backfill-vectors` RAM/runtime, and backfill `videos.description` coverage.
3. **Living Docs Parity (Area G):** Overwrite `NEON_SELF_AUDIT.md` & `AUDIT_LOOP_LOG.md` in place and eliminate all Loop 13 doc drift across `project intelligence.md`, `project&session notes.md`, `context/*.md`, and `work areas/*.md`.

## Exact User-Only Secrets Required for Live Cloud Runs

Code, tests, and local plumbing are closed autonomously in Wave 73; live cloud collection for `D-128` and `D-129` requires only these three GitHub Repository Secrets configured by Bharat:
- **`X_AUTH_TOKEN`** — X session `auth_token` cookie for `.github/workflows/x-bookmarks-collector.yml` (`D-128`).
- **`X_CT0`** — X session `ct0` CSRF cookie for `.github/workflows/x-bookmarks-collector.yml` (`D-128`).
- **`APIFY_TOKEN`** — Apify Free Tier ($5/mo) API token for `.github/workflows/linkedin-cloud-collector.yml` (`D-129`).
