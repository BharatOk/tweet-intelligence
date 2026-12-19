# Work Area I — X Media & Vision Intelligence

> **Authoritative Work Area Document** (created Wave 28, updated in place through Loop 18 Post-Mega-Wave 77 `32d5acd1` & Mega-Wave 78, 2026-12-18). Owns end-to-end X image capture, concurrent local download, **Vision LLM-only** image intelligence (`D-114`, zero OCR fallback), `tweet_media_fts`, and native MCP multimodal `image` block delivery.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-19 — Wave 99 Deployed @ `0a89faee` (source `48afb68e`) · Loop 26: Savant `8.8/10` · Neon `8.8/10`, 0 P0s -> Audit Loop 27 Ready):**
> - **Wave 99A (`0a89faee`) closures:** `689=689` FTS; `14/14` bookmark media; `cloud_trigger.log` & `daily_backup.log` clean UTF-8.
> - **Wave 98A Verified (`5bc8181f`):** `failed=0`, `D-114` Vision-only (0 OCR), `reconcile-db` Pass S un-skipped `6` bookmark images -> **14/14 bookmark media downloaded & Vision-analyzed (`failed=0`)**, **30/30 LinkedIn media downloaded & Vision-analyzed (`pending_media=0`, `pending_vision=0`)**, `media_sync.log` `8,237 B`, `689=689` FTS.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat's X archive frequently includes high-signal images (pricing screenshots, GTM architecture diagrams, complex benchmark charts, cold-email copy screenshots, revenue dashboards). Text-only capture misses the data inside those images, and OCR cannot accurately interpret complex graphs, charts, dashboards, or chat threads (**D-114: Vision LLM ONLY — zero OCR fallback anywhere**). Whenever an image is attached to any watched notifications-ON (`device_follow`) X item, Tweet Intelligence MUST download it locally, link it in SQLite, extract its semantic/visual data via Multimodal Vision LLM into `tweet_media_fts` + `fts` + `extra_vecs`, AND deliver both extracted Vision summaries and native MCP image blocks on demand.

### What Done Looks Like & What Exceeds Expectations
- **Done**:
  1. `tweet_media` table in `data/ti.sqlite` persists every attached X image (`tweet_id, media_index, media_type, remote_url, local_path, mime_type, bytes, width, height, alt_text, ocr_text, vision_summary, downloaded_at, processed_at, error`) across both Tier-1 cloud sync (`SyncCloud`) and Tier-2 local batch commits (`commitXBatchBytes`), plus `threads.members` backfill and FxEmbed discovery.
  2. `bin/ti-core.exe sync-media` uses a **6-worker concurrent download/discovery pool** (Wave 39 `4de1acc`, 5.3× faster with 404/DNS recovery) to download pending images locally to `data/media/x/<tweet_id>_<idx>.<ext>` via `curl.exe` (`--max-filesize 10485760`, 0 `net/http`, 0 `crypto/*`, Peak WS `< 20 MiB`).
  3. `bin/ti-core.exe drain-media` uses **`D-125` 1 CLI worker (`agy`/`opencode`; 3-worker pool for pure HTTP)** with **2-tier Vision LLM failover (zero OCR fallback per D-114)** (`runWindowsOCR` permanently removed in Wave 34 `0cbf9fb`; 2-tier failover added in Wave 40 `957883b`), strictly scoped to the A30 watchlist (`DrainMedia` watchlist purity + media-only tweet `'ad'` protection, Wave 39 `4de1acc`), and indexes extracted Vision summaries into **`tweet_media_fts`**, `fts` (`kind='tweet'`), and `extra_vecs`.
  4. Search & MCP integration (**23 MCP tools** on `bin/ti-mcp.exe`):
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
- `go/internal/mcp/server.go` — 23 MCP tools including `read_media` + `include_images` (`false` default on `pull`, opt-in `true`) + native MCP `image` blocks.
- `go/internal/httpapi/server.go` — `GET /v1/media/x/{filename}` (`ETag` + `304 Not Modified`) + `/v1/status` `media` stats.
- `extension/src/components/DocumentDetailModal.tsx` — inline media thumbnails + Vision Lightbox.
- `backend/tweet_intelligence/opencode_cli_adapter.py` — `--image <path>` flag + `media_vision` layer routing.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-19 — Wave 99 Deployed @ `0a89faee`, source `48afb68e` · Loop 26: `8.8/10`, 0 P0s -> Loop 27 Ready)
- **Media Inventory & Vision Smart Queue (`D-114`):** `failed=0`; **14/14** bookmark images downloaded & Vision-analyzed (`6` un-skipped via Pass S, `reconcile-db -dry-run = 0`); **30/30** LinkedIn images downloaded & Vision-analyzed (`pending_media=0`, `pending_vision=0`); `689=689` FTS; `\TweetIntelMediaSync --log` live (`media_sync.log` `8,237 B`).

### Open Loops
- `72` undownloaded + `13` unanalyzed pre-purity historical non-watchlist `tweet_media` rows (honest historical backlog; watchlist media is 100% clean).
- `37` guarded `chrome.*` fallback references remain in the standalone bundle (dead-but-harmless extension paths).
<!-- Wave 99B Sync: 0a89faeef841ac6be082a3bbdf8954de5c3d3255 (source 48afb68e20d6ef2aea0ee42015acddda16298fa5) | Loop 26: 8.8/10 | Audit Loop 27 Ready | 2026-12-19 -->
