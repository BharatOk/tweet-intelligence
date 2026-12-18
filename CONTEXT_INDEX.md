# Tweet Intelligence — Context Index

Cold-start orientation map for the entire living context system. Read this first (takes ~60 seconds), then jump to the active layer or work area you need.

## 1. Root Entry Points (Always Read First)
- [`project intelligence.md`](project%20intelligence.md) — Durable intent compass, product definition (`D-059`), 8 GB hardware & Go binary invariants, Fixed-ID Imperative Directive Register (`D-001`–`D-129`), tacit context, and work-area Done/Standards map (`<= 35,000` CRLF chars).
- [`project&session notes.md`](project%26session%20notes.md) — Current live empirical snapshot (Mega-Wave 77 `32d5acd1` / source `e4f68326` deployed, Loop 18 completed -> Mega-Wave 78 Active, `D-123`–`D-129`, 2026-12-18 T3 Model Routing & Provider-Before-Model Fallback Rule), Goals Register, Active Wave & Multi-Agent Tracker, and per-work-area live status & open loops (`<= 15,000` CRLF chars).
- [`INSTRUCTIONS.md`](INSTRUCTIONS.md) — Repo operating contract and setup/build/verification commands.
- [`AGENTS.md`](AGENTS.md) — Project-level agent rules (SQLite sole-owner rules, Go binary invariants, `ObservedFailures.md` edit-in-place discipline).
- [`docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`](docs/T3-SYNC-AND-AUDIT-PROTOCOL.md) — **MANDATORY** Three-Way Auto-Sync (`D-120`) & Single-SHA Pre-Flight Lock + Full-Context Audit Rule (`D-119`) for every T3 Code thread.

## 2. Living Plans, Brainstorms & Verbatim User Voice (`context/`)
Unified single home for all strategic plans, brainstorms, architecture disqualifications, and verbatim user prompts (consolidated from legacy VM brain/planner files into the repo so every fresh session, subagent, and T3 thread shares identical context):
- [`context/USER_PROMPTS_VERBATIM.md`](context/USER_PROMPTS_VERBATIM.md) — 100% verbatim archive of every user prompt (through 2026-12-18 / `D-121`–`D-129`) so zero nuance or exact wording is ever lost.
- [`context/LIVING_PLAN_AND_BRAINSTORM.md`](context/LIVING_PLAN_AND_BRAINSTORM.md) — Supersede-in-place Intent Compass, Active Multi-Agent Execution Tracker, 30–40× Feature & Optimization Brainstorm, Architecture Decisions & Do-Not-Revisit Disqualification Register, and Verified Tool/Environment Limits.
- [`context/RAM_AND_CPU_PLAN.md`](context/RAM_AND_CPU_PLAN.md) — Living RAM & CPU optimization architecture plan (`0.0 MiB / 0.0%` idle, `< 50 MiB` active, `< 24 MiB` `ti-mcp.exe` Private, Go binary `.data < 1 MiB` proofs).
- [`context/x-listening-initial-plan.md`](context/x-listening-initial-plan.md) — Account-level silent X notification/follow listening & unfollow sync architecture plan (`D-121`: Brave startup + 6h alarm `friends/list.json` sync → SQLite + `cloud-x-feed:watchlist.json`, zero tabs/UI).
<!-- WAVE72_CONTEXT_DOCS_START -->
- [`context/AUDIT_LOOP_PROTOCOL.md`](context/AUDIT_LOOP_PROTOCOL.md) — **MANDATORY — MUST BE INVOKED BEFORE EVERY AUDIT ROUND WITHOUT MISS (`D-126`, `D-127`)**: Hardcoded 4-rule Audit Loop Protocol (1: latest working product + latest global & work-area docs to every T3 auditor; 2: Gemini independent adversarial empirical audit every round; 3: empirical live proof only, never code-only; 4: 100% full A-to-Z T3 final response reads, zero truncation/workarounds/excuses) + 2× consecutive honest 10/10 release gate across all work areas.
- [`context/AUDIT_LOOP_LOG.md`](context/AUDIT_LOOP_LOG.md) — Overwrite-in-place prior-vs-current empirical audit scorecard & double-10 release gate tracker (Loop 17 vs Loop 18 on SubQ Savant 1.4 `max` -> Wave 78; `D-127`).
| `context/NEON_SELF_AUDIT.md` | Latest Neon (Gemini) independent empirical self-audit (`Neon Self-Audit Loop #`) with honest scores across all areas; **overwritten in full every loop** (never appended). |
- [`context/X_BOOKMARKS_INITIAL_PLAN.md`](context/X_BOOKMARKS_INITIAL_PLAN.md) — Scheduled Cloud X Bookmarks Sync initial plan v1.1 (`D-128`: **Brave extension polling REJECTED**; 100% remote GitHub Actions worker `x-bookmarks-collector.yml` / `x-cloud-collector.yml` with encrypted `X_AUTH_TOKEN` + `X_CT0` GitHub Secrets, `curl_cffi` Chrome TLS/HTTP2 impersonation, 2–4h incremental single-page watermark polling, self-healing `queryId`, `BOOKMARKS_AUTH_EXPIRED` alerting, optional Phase-2 static-IP remote VM fallback → `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1`, preserved past watchlist pruning, full media/Vision/FTS5/vectors).
- [`context/LINKEDIN_INITIAL_PLAN.md`](context/LINKEDIN_INITIAL_PLAN.md) — Free 100% Cloud LinkedIn Experts initial plan v1.0 (`D-129`: Apify Free $5/mo + `harvestapi/linkedin-profile-posts` via GitHub Actions `linkedin-cloud-collector.yml` → `cloud-x-feed:linkedin_feed.json`, no LinkedIn login required, full untruncated posts + all images/multi-image carousels, dedicated Extension UI LinkedIn tab).
<!-- WAVE72_CONTEXT_DOCS_END -->

## 3. Work Areas (`work areas/`, 1 Unified Authoritative File per Area)
Every work area has **one unified authoritative document** (merged from the legacy `(intelligence)` + `(notes)` splits; zero duplication):
- **Area A — X Capture**: [`work areas/A - X capture.md`](work%20areas/A%20-%20X%20capture.md)
  - Deep-dive appendices: `A - X capture - completeness audit.md`, `A - X capture - reliability & errors detail.md`, `A - X capture - soak & live proof detail.md`, `X Script Robustness and Reliability.md`
- **Area B — Run Lifecycle**: [`work areas/B - run lifecycle.md`](work%20areas/B%20-%20run%20lifecycle.md)
- **Area C — Core (Go Binary, HTTP API, SQLite)**: [`work areas/C - core.md`](work%20areas/C%20-%20core.md)
- **Area D — YouTube**: [`work areas/D - youtube.md`](work%20areas/D%20-%20youtube.md)
  - Deep-dive appendix: `D - youtube - gate & status detail.md`
- **Area E — Retrieval, MCP & LLM (The Product)**: [`work areas/E - retrieval-mcp.md`](work%20areas/E%20-%20retrieval-mcp.md)
  - Deep-dive appendices: `E - retrieval - LLM queue & model routing detail.md`, `E - retrieval - evidence archive.md`, `LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`
- **Area F — Operations (Backups, Scheduling, Health)**: [`work areas/F - operations.md`](work%20areas/F%20-%20operations.md)
- **Area G — Protocol & Error Ledger**: [`work areas/G - protocol.md`](work%20areas/G%20-%20protocol.md) (includes full verbatim D-001–D-109 archive)
  - Deep-dive appendices: `G - protocol - D-104 error ledger detail.md`, `D-081 ObservedFailures shrink.md`, `D-104 counsel substitute (adversarial self-review).md`
- **Area H — YouTube Error Surfacing & Channels UI**: [`work areas/H - YouTube error surfacing & Channels UI.md`](work%20areas/H%20-%20YouTube%20error%20surfacing%20%26%20Channels%20UI.md)
- **Area I — X Media & Vision Intelligence**: [`work areas/I - X Media & Vision Intelligence.md`](work%20areas/I%20-%20X%20Media%20%26%20Vision%20Intelligence.md)
<!-- WAVE72_AREA_J_INDEX_START -->
- **Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence**: [`work areas/J - linkedin.md`](work%20areas/J%20-%20linkedin.md) (`D-129`, `context/LINKEDIN_INITIAL_PLAN.md` v1.0)
<!-- WAVE72_AREA_J_INDEX_END -->

## 4. Failure Ledgers & Reference Specs
- [`ObservedFailures.md`](ObservedFailures.md) & [`ObservedFailures_CLOSED.md`](ObservedFailures_CLOSED.md) — Active failure ledger & closed archive.
- [`considerations.md`](considerations.md) — Durable design considerations & resolutions.
- `docs/PRODUCT-INTENT-MCP.md`, `docs/BHARAT-ASKS-PACKET.md`, `docs/WORKING-PROTOCOL.md`, `docs/EXIT-EVIDENCE-STATUS.md` — Core product specs and exit evidence.

## 5. Live System Anchors (Mega-Wave 77 DEPLOYED @ `32d5acd1` · Loop 18 Completed -> Mega-Wave 78 Active)
- **Active Git Branch & Binary Provenance**: `master` (`32d5acd1202ecbd6577350f38db1f3623aba7c4f`, binary-only Commit #2 rebuilt cleanly with `vcs.modified=false` from parent source Commit #1 `e4f683262d11fa9a836422e47c9130434d010041`; `git diff --name-only e4f6832 32d5acd` = `bin/*.exe` only; `origin/cloud-x-feed` @ `efa9ab1c3c04414bf7f5a8251e7fd99eca25acf8` carries `feed.json`, `watchlist.json`, and live `linkedin_watchlist.json`).
- **Local Go Binaries**: `bin/ti-core.exe` (HTTP API + `D-122` stateless Streamable HTTP `POST /mcp`, `sync-cloud`, `sync-linkedin`, `enrich-incomplete`, `sync-media`, `drain-media`, `drain-llm`, `reconcile-db`, `backup`; IDLE **`0.0 MiB / 0.0%`**, active `< 50 MiB`, PE `.data` **`149,504 B` / `0.1426 MiB`**), `bin/ti-mcp.exe` (stdio fallback MCP server, **32 tools**, **95/95** param descriptions; Loop 18 36-call **Peak WS `20.24 MiB` / Peak Priv `23.18 MiB` BOTH PASS `< 24 MiB`**; PE `.data` **`136,192 B` / `0.1299 MiB`**), `bin/ti-bridge.exe` (`-H=windowsgui` wake proxy on `:3011` with Bearer-protected passive `GET /health` + loopback `POST /v1/wake` rejecting RFC 7239 `Forwarded` with `403` + `--exec-hidden` zero-window Job Object runner per `D-123`, **`0.49–3.9 MiB`** WS `< 10 MiB`, `HWND=0`, PE `.data` **`76,800 B` / `0.0732 MiB`**). All 3 built with `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`, `vcs.modified=false`.
- **8 GB CLI Concurrency Cap (`D-125`)**: Caps CLI subprocess workers (`agy`/`opencode`) to **`1`** in `drainShortConcurrency(cfg)` (`drain.go`), `visionMaxWorkers(cfg)` (`media_vision.go`), and `SyncLinkedInMedia` (`linkedin.go`) under real Win32 Job Objects (`exec_job_windows.go`), eliminating 3× parallel `opencode.exe` transient RAM/CPU spikes while preserving `3` workers for pure HTTP providers.
- **Primary Store & Tests**: `data/ti.sqlite` (SQLite WAL + FTS5 + `extra_vecs` + `tweet_media` + `tweet_media_fts` + `linkedin_*`), `data/vectors.ivf16`, `data/models/minilm_l6_int8.bin`, and `data/media/x/` local image cache (**`1,228`** total, **`1,129/1,129`** files / `180.97 MiB`, **`1,128`** processed, `pending_vision=0`, **`662/662`** strict 1:1 FTS parity, `0` residual vision-503s / `skipped_policy_class = 480`, `17,569` tweet `chunk_meta` (`0` NULL `date_ts`), `0` NULL `posted_ts`; **`40.25 GiB`** free on C:). Live suites: `go vet` clean, **9/9** Go PASS (5/5 Wave 77 tests), **68/68** Vitest (**`807/807`**, `LinkedInTab` **`10/10`**, `worker.wave76` **`5/5`**), Python `unittest` **`12/12`** PASS.
- **24/7 Cloud Pipeline**: Cloudflare Worker `ti-x-cloud-cron` -> GitHub Actions (`master` `scripts/x_cloud_collector.py`, reading `cloud-x-feed:watchlist.json` = **33 handles** matching `config/x_watchlist.json`, `data/x_watchlist.json`, and SQLite) -> `cloud-x-feed:feed.json` (Loop 18 live `2026-12-18T03:19:31Z`: `handles_polled=33, collector_status=degraded_partial, records=813, 17×403 / 16 OK` at `efa9ab1c`). `D-128` (`x-bookmarks-collector.yml`) & `D-129` (`linkedin-cloud-collector.yml`) await user GitHub Secrets (`X_AUTH_TOKEN`, `X_CT0`, `APIFY_TOKEN`).
- **Windows Scheduled Tasks (8 staggered, zero-window native `D-123`, battery-safe, zero idle footprint)**:
  1. `\TweetIntelBridge` (At logon, native `-H=windowsgui` `bin\ti-bridge.exe` direct with `RestartOnFailure=999` — **NO `powershell.exe`**, **NO `PT1M` repeating trigger**, `:3011`, Task Scheduler `State=Running`)
  2. `\TweetIntelCloudSync` (30m, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, `sync-cloud` + `backfill-vectors -limit 60`)
  3. `\TweetIntelCloudTrigger` (1h, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, `scripts/cloud_dispatch_trigger.ps1`)
  4. `\TweetIntelLLMDrain` (30m, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, `drain-llm -limit 40`)
  5. `\TweetIntelYouTubeSync` (2h, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, `sync-youtube -limit 25`)
  6. `\TweetIntelMediaSync` (1h, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE` + hard timeout, `sync-media -limit 40` + `drain-media -limit 20`; `LastTaskResult=0x00000000`; `--log` in `scripts/install-all-tasks.ps1` pending elevated UAC re-run)
  7. `\TweetIntelDailyBackup` (03:30 daily, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, `reconcile-db` + `backup -no-register-task`)
  8. `\TweetIntelEnrichIncomplete` (6h, via `bin\ti-bridge.exe --exec-hidden` + Job Object `KILL_ON_JOB_CLOSE`, periodic `enrich-incomplete` with `runs` telemetry & log capture)
