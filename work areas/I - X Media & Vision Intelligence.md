# Work Area I — X Media & Vision Intelligence

> **Authoritative Work Area Document** (created Wave 28, updated in place for Waves 39–58, 2026-12-16). Owns end-to-end X image capture, concurrent local download, **Vision LLM-only** extraction (**zero OCR fallback per D-114**), `tweet_media_fts` FTS5 fast-path indexing, HTTP serving (`ETag`/`304`), Dashboard lightbox previews, and multimodal delivery to desktop agents via MCP.

<!-- WAVE68_STATUS_START -->
> **Live Status (2026-12-17 — Wave 67 `bd0bf9a3` → Wave 68, `D-114`/`D-119`/`D-120`):**
> - **Waves 65–66 (`e8361913` → `cb022d5d`):** Added persistent `runs` `retry_after` cooldown (`source='media_vision'`) and `media_vision.go` rate-limit resilience so scheduled `drain-media` stops hammering 429/503 windows; Vision LLM-only strictly enforced (zero OCR per `D-114`).
> - **Wave 67 (`7ddf9e6e` / `bd0bf9a3`):** Persistent multi-run 15m→120m exponential backoff cooldown + deduped `VISION_RATE_LIMITED` error lifecycle in `go/internal/llm/media_vision.go`, plus `reconcile-db` Pass J/L/M orphan/stale media & `extra_vecs` healing.
> - **Wave 68:** Vision backlog continues draining autonomously via staggered hourly `\TweetIntelMediaSync` (`sync-media -limit 40` + `drain-media -limit 20`) under `0.0 MiB / 0.0%` idle footprint.
<!-- WAVE68_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat's X archive frequently includes high-signal images (pricing screenshots, GTM architecture diagrams, complex benchmark charts, cold-email copy screenshots, revenue dashboards). Text-only capture misses the data inside those images, and OCR cannot accurately interpret complex graphs, charts, dashboards, or chat threads (**D-114: Vision LLM ONLY — zero OCR fallback anywhere**). Whenever an image is attached to any A30 notifications-ON X item, Tweet Intelligence MUST download it locally, link it in SQLite, extract its semantic/visual data via Multimodal Vision LLM into `tweet_media_fts` + `fts` + `extra_vecs`, AND deliver both extracted Vision summaries and native MCP image blocks on demand.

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
- **Strict A30 Watchlist Purity**: Both media discovery (`sync-media`) and Vision extraction (`drain-media`) operate strictly on Bharat's 30 notifications-ON (`device_follow`) handles; zero LLM credits wasted on stranger posts.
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

### Current Live State (Waves 39–58, 2026-12-16)
- **Media Inventory & Vision Smart Queue (Mega-Wave 58, authored & deploying):** **`A30 unregistered_media_tweets = 0`**. Smart Vision queue (`media_vision.go`, `media_sync.go`, `media.go`) hard-excludes `ai_class IN ('ad','story')` (eliminating **425/985 = 43.1%** wasted Vision quota), adds 6-tier priority (`error=''` → `keep` → `photo` → 30d → engagement → newest), enforces `MediaStats` 1:1 parity with `DrainMedia`, and adds `ReadMedia` tweet header + quoted-tweet media fallback; `ti-core reconcile-db` prunes **73** orphaned `tweet_media` rows.
- **Vision LLM Pipeline (D-114, Waves 46–55):** 3-worker Vision LLM pool + 2-tier failover (zero OCR fallback) with streaming `io.Copy` drain, 429 error-ledger hygiene, 503 backoff, `FallbackAPIKey` symmetry, poison-pill elimination, `ReconcileMediaFTS` (healed **74/74** drifted rows live; `Peak WS 30.71 MiB`), `SyncCloud` `TweetMediaFTSText` preservation, and `ExtractMediaFromJSON` Tier-2 `[]string` URL support; `GET /v1/media/x/{filename}` serves `ETag` + `304 Not Modified`.
- **MCP & Runtime Footprint**: **32 MCP tools** on `bin/ti-mcp.exe` (**14.93 MiB Peak WS**), `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**, `0` `net/http`, `0` `crypto/*`, `.data < 1 MiB`.
- **Scheduled Task**: `\TweetIntelMediaSync` registered (hourly, hidden, battery-safe, `StartWhenAvailable=True`, `0.0 MiB / 0.0%` idle).

### Open Loops
- Drain the remaining **`keep`/unclassified Vision media backlog (~383 `keep` + ~104 unclassified** after skipping 425 `ad`/`story` & pruning 73 orphans) autonomously via hourly `\TweetIntelMediaSync` (smart 6-tier priority + 2-tier Vision LLM failover, zero OCR per D-114). (`A30 unregistered_media_tweets = 0` — CLOSED in Wave 45.)

## Live State Snapshot (2026-12-17 — Wave 64 @ `e53dd5b3` & Wave 65)
- **Vision Queue (Vision LLM Only, D-114):** Burned down from 338 -> ~170 pending `keep`/unclassified images.
- **Wave 65 Resilience:** Adds persistent `runs` table `retry_after` cooldown (`source='media_vision'`, `status='rate_limited'`, 120–900s bounded delay) so scheduled `drain-media` stops hammering Gemini 429/503 during rate-limit windows.
