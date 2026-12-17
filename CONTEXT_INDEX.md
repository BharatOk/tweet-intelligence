# Tweet Intelligence — Context Index

Cold-start orientation map for the entire living context system. Read this first (takes ~60 seconds), then jump to the active layer or work area you need.

## 1. Root Entry Points (Always Read First)
- [`project intelligence.md`](project%20intelligence.md) — Durable intent compass, product definition (`D-059`), 8 GB hardware & Go binary invariants, Fixed-ID Imperative Directive Register (`D-001`–`D-122`), tacit context, and work-area Done/Standards map (`<= 35,000` CRLF chars).
- [`project&session notes.md`](project%26session%20notes.md) — Current live empirical snapshot (Wave 68.1 `644b438` → Mega-Wave 69, Loops 1–9 Complete → Loop 10/10 Gate), Goals Register, Active Wave & Multi-Agent Tracker, and per-work-area live status & open loops (`<= 15,000` CRLF chars).
- [`INSTRUCTIONS.md`](INSTRUCTIONS.md) — Repo operating contract and setup/build/verification commands.
- [`AGENTS.md`](AGENTS.md) — Project-level agent rules (SQLite sole-owner rules, Go binary invariants, `ObservedFailures.md` edit-in-place discipline).
- [`docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`](docs/T3-SYNC-AND-AUDIT-PROTOCOL.md) — **MANDATORY** Three-Way Auto-Sync (`D-120`) & Single-SHA Pre-Flight Lock + Full-Context Audit Rule (`D-119`) for every T3 Code thread.

## 2. Living Plans, Brainstorms & Verbatim User Voice (`context/`)
Unified single home for all strategic plans, brainstorms, architecture disqualifications, and verbatim user prompts (consolidated from legacy VM brain/planner files into the repo so every fresh session, subagent, and T3 thread shares identical context):
- [`context/USER_PROMPTS_VERBATIM.md`](context/USER_PROMPTS_VERBATIM.md) — 100% verbatim archive of every user prompt (through 2026-12-17 / `D-121` & `D-122`) so zero nuance or exact wording is ever lost.
- [`context/LIVING_PLAN_AND_BRAINSTORM.md`](context/LIVING_PLAN_AND_BRAINSTORM.md) — Supersede-in-place Intent Compass, Active Multi-Agent Execution Tracker, 30–40× Feature & Optimization Brainstorm, Architecture Decisions & Do-Not-Revisit Disqualification Register, and Verified Tool/Environment Limits.
- [`context/RAM_AND_CPU_PLAN.md`](context/RAM_AND_CPU_PLAN.md) — Living RAM & CPU optimization architecture plan (`0.0 MiB / 0.0%` idle, `< 50 MiB` active, `< 24 MiB` `ti-mcp.exe` Private, Go binary `.data < 1 MiB` proofs).
- [`context/x-listening-initial-plan.md`](context/x-listening-initial-plan.md) — Account-level silent X notification/follow listening & unfollow sync architecture plan (`D-121`: Brave startup + 6h alarm `friends/list.json` sync → SQLite + `cloud-x-feed:watchlist.json`, zero tabs/UI).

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

## 4. Failure Ledgers & Reference Specs
- [`ObservedFailures.md`](ObservedFailures.md) & [`ObservedFailures_CLOSED.md`](ObservedFailures_CLOSED.md) — Active failure ledger & closed archive.
- [`considerations.md`](considerations.md) — Durable design considerations & resolutions.
- `docs/PRODUCT-INTENT-MCP.md`, `docs/BHARAT-ASKS-PACKET.md`, `docs/WORKING-PROTOCOL.md`, `docs/EXIT-EVIDENCE-STATUS.md` — Core product specs and exit evidence.

## 5. Live System Anchors (Wave 68.1 `644b438` → Mega-Wave 69)
- **Active Git Branch**: `master` (`soak/detail-tab-load-budget-180s` consolidated into `master` & retired per `D-117`; `cloud-x-feed` remains rolling feed + `watchlist.json` orphan branch).
- **Local Go Binaries**: `bin/ti-core.exe` (HTTP API + `D-122` stateless Streamable HTTP `POST /mcp`, sync, enrich, media, drain, reconcile-db, backup; IDLE **`0.0 MiB / 0.0%`**, active Peak WS `30.61 MiB` / Private `33.84 MiB`), `bin/ti-mcp.exe` (stdio fallback MCP server, **32 tools**, `11 MiB` soft limit + `FreeOSMemory`, Peak WS **`18.32 MiB`** / Peak Private **`21.76 MiB`**, `0.007s` EOF exit), `bin/ti-bridge.exe` (`-H=windowsgui` Tailscale wake proxy on `:3011`, **`3.95–6.07 MiB`** WS idle). All 3 built with `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB` (`0.1421 / 0.1299 / 0.0728 MiB`), `vcs.modified=false`.
- **Primary Store**: `data/ti.sqlite` (SQLite WAL + FTS5 + `extra_vecs` + `tweet_media` + `tweet_media_fts`), `data/vectors.ivf16`, `data/models/minilm_l6_int8.bin`, and `data/media/x/` local image cache.
- **24/7 Cloud Pipeline**: Cloudflare Worker `ti-x-cloud-cron` → GitHub Actions (`master` `scripts/x_cloud_collector.py`, reading `cloud-x-feed:watchlist.json` with `config/x_watchlist.json` fallback per `D-121`) → `cloud-x-feed` orphan branch `feed.json`.
- **Windows Scheduled Tasks (8 staggered, hidden, battery-safe, zero idle footprint)**:
  1. `\TweetIntelBridge` (At logon + 1m watchdog, `ti-bridge.exe` on `:3011`)
  2. `\TweetIntelCloudSync` (30m, `sync-cloud` + `backfill-vectors -limit 60`)
  3. `\TweetIntelCloudTrigger` (1h, `scripts/cloud_dispatch_trigger.ps1`)
  4. `\TweetIntelLLMDrain` (30m, `drain-llm -limit 40`)
  5. `\TweetIntelYouTubeSync` (2h, `sync-youtube -limit 25`)
  6. `\TweetIntelMediaSync` (1h, `sync-media -limit 40` + `drain-media -limit 20`)
  7. `\TweetIntelDailyBackup` (03:30 daily, `reconcile-db` + `backup -no-register-task`)
  8. `\TweetIntelEnrichIncomplete` (Wave 68 + Mega-Wave 69 stagger/logging hardening, periodic `enrich-incomplete` to heal truncated/partial X posts & articles)
