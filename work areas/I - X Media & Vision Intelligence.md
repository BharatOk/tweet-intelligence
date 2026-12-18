# Work Area I — X Media & Vision Intelligence

> **Authoritative Work Area Document** (created Wave 28, updated in place through Loop 18 Post-Mega-Wave 77 `32d5acd1` & Mega-Wave 78, 2026-12-18). Owns end-to-end X image capture, concurrent local download, **Vision LLM-only** image intelligence (`D-114`, zero OCR fallback), `tweet_media_fts`, and native MCP multimodal `image` block delivery.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 - Loop 19: Savant `9.2/10` (`9.5` code) - Neon `9.2/10` (`9.5` code), 0 P0s - @ `feb142fa`: media `1,256` total / `1,143` downloaded / `1,150` processed / `failed 0` / `pending_vision 1` / `unregistered 0`; LinkedIn media `30` (`20` local, `20` vision) -> Audit Loop 20 Next, `D-114`/`D-125`):**
> - **Loop 18 + Run 455 Verified Live (0 P0s):** Wave 77 Pass R hygiene **CLOSED** (**`0` residual `gemini vision HTTP 503` / `agy vision` rows**; **`skipped_policy_class = 480`**, `skipped_blank_frame = 6`, **`MediaStats.failed = 0`**) and vision negation-rescue live-proven (`2132046709186502701` et al. excluded). **33** watchlist handles; `tweet_media` = **`1,256`** total, **`1,143/1,143`** downloaded on disk (`0` missing, `180.97 MiB`), **`1,128`** processed (`662` vision), **`662/662`** `vision_summary` <-> `tweet_media_fts` strict 1:1 parity (`0` missing, `0` orphans, `0` duplicates), **`pending_vision = 0`**, **`pending_download = 0`**, **`unregistered_media_tweets = 0`**, `0` OCR engine refs / `0` `mock fallback` summaries.
> - **RESOLVED / CLOSED (2026-12-18, TI Glm Run 455):** Bharat ran `scripts/install-all-tasks.ps1` as Administrator; `\TweetIntelMediaSync` now has `--log "...\data\task-logs\media_sync.log"` registered, manual `Start-ScheduledTask TweetIntelMediaSync` succeeded (`LastTaskResult=0`), `data\task-logs\media_sync.log` exists on disk and grew **`481 B -> 962 B`**, and all 8 `\TweetIntel*` tasks remain zero-window (`D-123`; `\TweetIntelBridge` `State=Running`, `HWND=0`, WS `5.16 MiB`). Contrast-safe `stripNegatedClauses` landed in Mega-Wave 78 (`d604d061`).
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat's X archive frequently includes high-signal images (pricing screenshots, GTM architecture diagrams, complex benchmark charts, cold-email copy screenshots, revenue dashboards). Text-only capture misses the data inside those images, and OCR cannot accurately interpret complex graphs, charts, dashboards, or chat threads (**D-114: Vision LLM ONLY — zero OCR fallback anywhere**). Whenever an image is attached to any watched notifications-ON (`device_follow`) X item, Tweet Intelligence MUST download it locally, link it in SQLite, extract its semantic/visual data via Multimodal Vision LLM into `tweet_media_fts` + `fts` + `extra_vecs`, AND deliver both extracted Vision summaries and native MCP image blocks on demand.

### What Done Looks Like & What Exceeds Expectations
- **Done**:
  1. `tweet_media` table in `data/ti.sqlite` persists every attached X image (`tweet_id, media_index, media_type, remote_url, local_path, mime_type, bytes, width, height, alt_text, ocr_text, vision_summary, downloaded_at, processed_at, error`) across both Tier-1 cloud sync (`SyncCloud`) and Tier-2 local batch commits (`commitXBatchBytes`), plus `threads.members` backfill and FxEmbed discovery.
  2. `bin/ti-core.exe sync-media` uses a **6-worker concurrent download/discovery pool** (Wave 39 `4de1acc`, 5.3× faster with 404/DNS recovery) to download pending images locally to `data/media/x/<tweet_id>_<idx>.<ext>` via `curl.exe` (`--max-filesize 10485760`, 0 `net/http`, 0 `crypto/*`, Peak WS `< 20 MiB`).
  3. `bin/ti-core.exe drain-media` uses **`D-125` 1 CLI worker (`agy`/`opencode`; 3-worker pool for pure HTTP)** with **2-tier Vision LLM failover (zero OCR fallback per D-114)** (`runWindowsOCR` permanently removed in Wave 34 `0cbf9fb`; 2-tier failover added in Wave 40 `957883b`), strictly scoped to the A30 watchlist (`DrainMedia` watchlist purity + media-only tweet `'ad'` protection, Wave 39 `4de1acc`), and indexes extracted Vision summaries into **`tweet_media_fts`**, `fts` (`kind='tweet'`), and `extra_vecs`.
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
- **Strict A30 Watchlist Purity**: Both media discovery (`sync-media`) and Vision extraction (`drain-media`) operate strictly on Bharat's **33** notifications-ON (`device_follow`) handles; zero LLM credits wasted on stranger posts (120 pre-purity historical non-watchlist rows remain tracked for P2 cleanup).
- **8 GB Laptop Budget**: `sync-media` 6-worker pool stays `< 20 MiB` Peak WS (live `16.86 MiB`); `drain-media` bounded `< 50 MiB` Peak WS; `ti-core.exe` IDLE = **`0.0 MiB / 0.0%`**; `ti-mcp.exe` **18.39–18.45 MiB Peak WS / 21.89–22.02 MiB Peak Private** (`< 24 MiB`); `ti-core.exe` IDLE = **`0.0 MiB / 0.0%`** in quiet windows without active scheduled runs/native-host wakes.
- **Go Binary Invariants**: Zero `net/http`, zero `crypto/*` deps, `.data < 1 MiB`; `media.go` compiles into both `ti-core.exe` and `ti-mcp.exe`, while `media_sync.go` and `media_vision.go` carry `//go:build !ti_mcp`.
- **Safety Caps**: Max 10 MB per downloaded image; video `.mp4`/`.m3u8` streams are never downloaded (only poster thumbnails `video_thumb`); MCP image attachments capped at 4 images / 3.5 MiB (`read_media` up to 6 images / 4.5 MiB).

### Code Anchors
- `go/internal/search/media.go` — `tweet_media` + `tweet_media_fts` schema, `ExtractMediaFromJSON`, `UpsertTweetMedia`, `GetTweetMedia`, `FormatTweetMediaSection`, `CollectMediaBlocks`, `ReadMedia`, `MediaStats`, `mediaManifestHits` FTS5 fast path.
- `go/internal/search/media_sync.go` — `SyncMedia` (6-worker concurrent pool, `threads.members` backfill, watchlist-scoped FxEmbed discovery, 404/DNS recovery, `curl.exe` download to `data/media/x/`).
- `go/internal/llm/media_vision.go` — `DrainMedia` (`D-125` **1 CLI worker** for `agy`/`opencode`, 3 workers for pure HTTP; 2-tier Vision LLM failover, zero OCR per D-114, watchlist purity, media-only `'ad'` protection, `tweet_media_fts` + `fts` + `extra_vecs` re-indexing).
- `go/internal/mcp/server.go` — 32 MCP tools including `read_media` + `include_images` (`false` default on `pull`, opt-in `true`) + native MCP `image` blocks.
- `go/internal/httpapi/server.go` — `GET /v1/media/x/{filename}` (`ETag` + `304 Not Modified`) + `/v1/status` `media` stats.
- `extension/src/components/DocumentDetailModal.tsx` — inline media thumbnails + Vision Lightbox.
- `backend/tweet_intelligence/opencode_cli_adapter.py` — `--image <path>` flag + `media_vision` layer routing.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (Loop 18 Post-Mega-Wave 77 `32d5acd1`, source `e4f68326`: Savant `9.3/10` · Neon `9.3/10`, code `9.5/10`, 0 P0s -> Mega-Wave 78 Active, 2026-12-18)
- **Media Inventory & Vision Smart Queue (Loop 18 Live):** **33** watchlist handles; `tweet_media` = **`1,228`** total, **`1,129/1,129`** downloaded on disk (`0` missing, `180.97 MiB`), **`1,128`** processed (`662` vision + `480` total `skipped_policy_class` across processed/unprocessed + `6` `skipped_blank_frame`), **`0` residual vision-503 rows**, **`662/662`** `vision_summary` <-> `tweet_media_fts` strict 1:1 parity, **`pending_vision = 0`**, **`pending_download = 0`**, **`unregistered_media_tweets = 0`**, **`MediaStats.failed = 0`**.
- **Vision LLM-Only Purity (`D-114`):** Automated codebase scan confirms **0 OCR engine refs** (`runWindowsOCR` permanently removed; legacy `ocr_text` remains only as DB/JSON column storing Vision-LLM verbatim text) and **0 `mock fallback`** summaries.
- **MCP & Runtime Footprint (`D-122`, `D-123`, `D-125`):** Primary Streamable HTTP `POST /mcp` + stdio fallback `bin/ti-mcp.exe` (**Peak WS `20.24 MiB` / Peak Priv `23.18 MiB` BOTH PASS `< 24 MiB`**); `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**, `0 net/http`, `0 crypto/*`, `.data` **`149,504 B` (`0.1426 MiB`)**. Per **`D-125`**, `visionMaxWorkers(cfg)` caps CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (preserving `3` for pure HTTP) under Win32 Job Objects (`exec_job_windows.go`).
- **Scheduled Task (`D-123` — `--log` Live-Proven 2026-12-18, TI Glm Run 455):** `\TweetIntelMediaSync` runs hourly via `bin\ti-bridge.exe --exec-hidden` with `--log "...\data\task-logs\media_sync.log"` registered after Bharat ran `scripts/install-all-tasks.ps1` as Administrator; manual `Start-ScheduledTask TweetIntelMediaSync` succeeded (`LastTaskResult=0`), `data\task-logs\media_sync.log` exists on disk and grew **`481 B -> 962 B`**, and all 8 `\TweetIntel*` tasks remain zero-window (`\TweetIntelBridge` `State=Running`, `HWND=0`, WS `5.16 MiB`).

### Open Loops
- **CLOSED (Wave 77 / Loop 18 Verified):** Vision negation-rescue (`TestWave77VisionFilterNegationRescue` PASS, `2132046709186502701` et al. excluded), Pass R `ad`/`story` vision-503 hygiene (**`0` residual 503 rows**, `skipped_policy_class = 480`, `MediaStats.failed = 0`), `1,128` processed / `662/662` strict 1:1 FTS parity / `pending_vision = 0` / `\TweetIntelMediaSync` `0x00000000`.
- **CLOSED (2026-12-18, Wave 78 `d604d061` + TI Glm Run 455):** (1) Contrast-safe `stripNegatedClauses` landed in `tools.go`; (2) UAC `scripts/install-all-tasks.ps1` completed by Bharat and `\TweetIntelMediaSync --log` live-proven (`LastTaskResult=0`, `data\task-logs\media_sync.log` grew **`481 B -> 962 B`**).
