# Work Area I — X Media & Vision Intelligence

> **Authoritative Work Area Document** (created Wave 28, updated in place through Loop 11 Post-Mega-Wave 70 `abe600d6` & Wave 71, 2026-12-17). Owns end-to-end X image capture, concurrent local download, **Vision LLM-only** extraction (**zero OCR fallback per D-114**), `tweet_media_fts` FTS5 fast-path indexing, HTTP serving (`ETag`/`304`), Dashboard lightbox previews, and multimodal delivery to desktop agents via MCP.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-17 — Loop 11 Post-Mega-Wave 70 `abe600d6` `8.2/10` (-0.3, 0 P0s) → Wave 71, `D-114`/`D-119`/`D-120`/`D-123`/`D-125`):**
> - **Loop 11 Verified Live (`abe600d6`, `8.2/10`, 0 P0s):** `tweet_media` = **1,195** total, **1,094/1,094** downloaded on disk (`0` missing), **1,048** processed, **628/628** `vision_summary` ↔ `tweet_media_fts` strict 1:1 parity, **`pending_vision = 0`** (drained from 14→0), **0** OCR engine refs, **0** `mock fallback`; `\TweetIntelMediaSync` bounded via `D-123` `ti-bridge.exe --exec-hidden` (Win32 Job Object `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` + hard timeout).
> - **Wave 71 (Active — Area I P1 + `D-125`):** (1) Scopes `go/internal/search/media_sync.go` Pass-2 `pendingBefore` count to watchlist-eligible pending downloads, eliminating permanent Pass-2 starvation caused by non-watchlist rows so `@danielfazio` tweet `2122026304975286398` registers all 6 photos and drives `unregistered_media_tweets -> 0`; (2) `visionMaxWorkers(cfg)` in `go/internal/llm/media_vision.go` caps CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (`D-125`, preserving `3` workers for pure HTTP providers), tested by `TestWave71VisionItemFailedAndSingleWorkerForAgy`.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat's X archive frequently includes high-signal images (pricing screenshots, GTM architecture diagrams, complex benchmark charts, cold-email copy screenshots, revenue dashboards). Text-only capture misses the data inside those images, and OCR cannot accurately interpret complex graphs, charts, dashboards, or chat threads (**D-114: Vision LLM ONLY — zero OCR fallback anywhere**). Whenever an image is attached to any watched notifications-ON (`device_follow`) X item, Tweet Intelligence MUST download it locally, link it in SQLite, extract its semantic/visual data via Multimodal Vision LLM into `tweet_media_fts` + `fts` + `extra_vecs`, AND deliver both extracted Vision summaries and native MCP image blocks on demand.

### What Done Looks Like & What Exceeds Expectations
- **Done**:
  1. `tweet_media` table in `data/ti.sqlite` persists every attached X image (`tweet_id, media_index, media_type, remote_url, local_path, mime_type, bytes, width, height, alt_text, ocr_text, vision_summary, downloaded_at, processed_at, error`) across both Tier-1 cloud sync (`SyncCloud`) and Tier-2 local batch commits (`commitXBatchBytes`), plus `threads.members` backfill and FxEmbed discovery.
  2. `bin/ti-core.exe sync-media` uses a **6-worker concurrent download/discovery pool** (Wave 39 `4de1acc`, 5.3× faster with 404/DNS recovery) to download pending images locally to `data/media/x/<tweet_id>_<idx>.<ext>` via `curl.exe` (`--max-filesize 10485760`, 0 `net/http`, 0 `crypto/*`, Peak WS `< 20 MiB`).
  3. `bin/ti-core.exe drain-media` uses a **3-worker Vision LLM pool** with **2-tier Vision LLM failover (zero OCR fallback per D-114)** (`runWindowsOCR` permanently removed in Wave 34 `0cbf9fb`; 2-tier failover added in Wave 40 `957883b`), strictly scoped to the A30 watchlist (`DrainMedia` watchlist purity + media-only tweet `'ad'` protection, Wave 39 `4de1acc`), and indexes extracted Vision summaries into **`tweet_media_fts`**, `fts` (`kind='tweet'`), and `extra_vecs`.
  4. Search & MCP integration (**32 MCP tools** on `bin/ti-mcp.exe`):
     - `mediaManifestHits` queries **`tweet_media_fts` FTS5 fast path** (Waves 38 & 40), suppresses false `WEAK COVERAGE` warnings on `[vision]` hits, preserves `story` visual recall, and inlines quoted + thread media.
     - `pull` defaults to `include_images=false` (protecting agent context budgets) with opt-in `include_images=true`; `read_media`, `read_source`, and `get_tweet` deliver formatted `### Attached Images (N)` Vision summaries plus native MCP `{"type": "image", "data": "<base64>", "mimeType": "image/..."}` content blocks (bounded at 4 images / 3.5 MiB on `pull`/`read_source`, up to 6 images / 4.5 MiB on `read_media`).
  5. HTTP API exposes `GET /v1/media/x/{filename}` with **`ETag` + `304 Not Modified`** caching (Wave 40 `957883b`), attaches `media` array to `GET /v1/tweets/{id}`, and reports `media` counts in `GET /v1/status`.
  6. Dashboard Library (`DocumentDetailModal.tsx`, Waves 31/33/36) renders inline thumbnail previews, Vision Lightbox, Vision badges, and `Has Media` filter while suppressing legacy unread-media warnings when Vision summaries exist.
  7. Hourly hidden Windows Scheduled Task `\TweetIntelMediaSync` keeps local image downloads and Vision LLM extraction caught up automatically with **`0.0 MiB / 0.0%`** idle footprint.
- **Exceeds Expectations**:
  - 2-tier Vision LLM failover guarantees semantic interpretation of complex charts, graphs, and dashboards without ever degrading to brittle OCR (**D-114**).
  - Searching via `search` / `search_tweets` / `search_all` surfaces tweets instantly via `tweet_media_fts` based purely on data inside an attached screenshot.

### All User Standards & Invariants
- **D-114 (Vision LLM Only — Hard No on OCR)**: Zero OCR fallback anywhere in Go or Python (`runWindowsOCR` permanently removed). Every image is analyzed by Vision LLM with 2-tier Vision LLM failover.
- **Strict A30 Watchlist Purity**: Both media discovery (`sync-media`) and Vision extraction (`drain-media`) operate strictly on Bharat's 31 notifications-ON (`device_follow`) handles; zero LLM credits wasted on stranger posts.
- **8 GB Laptop Budget**: `sync-media` 6-worker pool stays `< 20 MiB` Peak WS (live `16.86 MiB`); `drain-media` bounded `< 50 MiB` Peak WS; `ti-core.exe` IDLE = **`0.0 MiB / 0.0%`**; `ti-mcp.exe` **14.62–16.88 MiB Peak WS**.
- **Go Binary Invariants**: Zero `net/http`, zero `crypto/*` deps, `.data < 1 MiB`; `media.go` compiles into both `ti-core.exe` and `ti-mcp.exe`, while `media_sync.go` and `media_vision.go` carry `//go:build !ti_mcp`.
- **Safety Caps**: Max 10 MB per downloaded image; video `.mp4`/`.m3u8` streams are never downloaded (only poster thumbnails `video_thumb`); MCP image attachments capped at 4 images / 3.5 MiB (`read_media` up to 6 images / 4.5 MiB).

### Code Anchors
- `go/internal/search/media.go` — `tweet_media` + `tweet_media_fts` schema, `ExtractMediaFromJSON`, `UpsertTweetMedia`, `GetTweetMedia`, `FormatTweetMediaSection`, `CollectMediaBlocks`, `ReadMedia`, `MediaStats`, `mediaManifestHits` FTS5 fast path.
- `go/internal/search/media_sync.go` — `SyncMedia` (6-worker concurrent pool, `threads.members` backfill, watchlist-scoped FxEmbed discovery, 404/DNS recovery, `curl.exe` download to `data/media/x/`).
- `go/internal/llm/media_vision.go` — `DrainMedia` (3-worker Vision LLM pool, 2-tier Vision LLM failover, zero OCR per D-114, watchlist purity, media-only `'ad'` protection, `tweet_media_fts` + `fts` + `extra_vecs` re-indexing).
- `go/internal/mcp/server.go` — 32 MCP tools including `read_media` + `include_images` (`false` default on `pull`, opt-in `true`) + native MCP `image` blocks.
- `go/internal/httpapi/server.go` — `GET /v1/media/x/{filename}` (`ETag` + `304 Not Modified`) + `/v1/status` `media` stats.
- `extension/src/components/DocumentDetailModal.tsx` — inline media thumbnails + Vision Lightbox.
- `backend/tweet_intelligence/opencode_cli_adapter.py` — `--image <path>` flag + `media_vision` layer routing.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (Loop 11 Post-Mega-Wave 70 `abe600d6` `8.2/10` (0 P0s) → Wave 71, 2026-12-17)
- **Media Inventory & Vision Smart Queue (Loop 11 Live):** `tweet_media` = **1,195** total, **1,094/1,094** downloaded on disk (`0` missing), **1,048** processed, **628/628** `vision_summary` ↔ `tweet_media_fts` strict 1:1 parity, **`pending_vision = 0`** (drained from 14→0). Smart Vision queue hard-excludes `ai_class IN ('ad','story')`, uses 6-tier priority, and records `media_vision` runs in `runs`.
- **Vision LLM-Only Purity (`D-114`):** Automated codebase scan confirms **0 OCR engine refs** (`runWindowsOCR` permanently removed; legacy `ocr_text` remains only as DB/JSON column storing Vision-LLM verbatim text) and **0 `mock fallback`** summaries.
- **MCP & Runtime Footprint (`D-122`, `D-123`, `D-125`):** **32 MCP tools** via primary Streamable HTTP `POST /mcp` + stdio fallback `bin/ti-mcp.exe` (Peak WS **`18.39 MiB`** / Peak Private **`21.89 MiB`**, `< 24 MiB`); `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**, `0 net/http`, `0 crypto/*`, `.data < 1 MiB`. Per **`D-125`** (Wave 71), `visionMaxWorkers(cfg)` caps CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (preserving `3` for pure HTTP).
- **Scheduled Task (`D-123`):** `\TweetIntelMediaSync` runs hourly via `bin\ti-bridge.exe --exec-hidden` (`-H=windowsgui` + `CREATE_NO_WINDOW` + Win32 Job Object `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` + hard timeout — zero visible windows, zero orphan `ti-core.exe`, `0.0 MiB / 0.0%` idle).

### Open Loops
- **Wave 71 Pass-2 Starvation Fix (`media_sync.go`):** Scoping Pass-2 `pendingBefore` to watchlist-eligible pending downloads eliminates starvation by non-watchlist rows so `@danielfazio` tweet `2122026304975286398` registers all 6 photos and drives `unregistered_media_tweets -> 0` (previously remained unregistered after Wave 70).
