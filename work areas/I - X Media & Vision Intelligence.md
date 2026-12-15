# Work Area I — X Media & Vision Intelligence

> **Authoritative Work Area Document** (created 2026-12-14, Wave 28). Owns end-to-end X image capture, local storage, Vision/OCR extraction, search indexing, HTTP serving, and automatic multimodal delivery to desktop agents via MCP.

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat's X archive frequently includes high-signal images (pricing screenshots, GTM architecture diagrams, benchmark charts, cold-email copy screenshots, revenue dashboards). Text-only capture misses the data inside those images. Whenever an image is attached to any X item, Tweet Intelligence MUST download it locally, link it in SQLite, extract its visual/OCR data into searchable text + vectors, AND deliver both extracted text and native image blocks automatically whenever any desktop agent pulls that item via MCP.

### What Done Looks Like & What Exceeds Expectations
- **Done**:
  1. `tweet_media` table in `data/ti.sqlite` persists every attached X image (`tweet_id, media_index, media_type, remote_url, local_path, mime_type, bytes, width, height, alt_text, ocr_text, vision_summary, downloaded_at, processed_at, error`) across both Tier-1 cloud sync (`SyncCloud`) and Tier-2 local batch commits (`commitXBatchBytes`), plus backfill from `threads.members` and FxEmbed.
  2. `bin/ti-core.exe sync-media` downloads pending images locally to `data/media/x/<tweet_id>_<idx>.<ext>` via `curl.exe` (`--max-filesize 10485760`, 0 `net/http`, 0 `crypto/*`, Peak WS `< 20 MiB`).
  3. `bin/ti-core.exe drain-media` extracts `vision_summary` + `ocr_text` via Multimodal Vision LLM (Gemini HTTP `inlineData` or `opencode_cli_adapter.py --image`) with a zero-cost built-in Windows 11 WinRT OCR fallback (`Windows.Media.Ocr.OcrEngine`), and re-indexes extracted image text into `fts` (`kind='tweet'`) and `extra_vecs` so searching for text inside a screenshot finds the tweet.
  4. MCP `pull`, `read_source`, `get_tweet`, and dedicated `read_media` automatically return:
     - Formatted `### Attached Images (N)` text (`local_path`, `alt_text`, `vision_summary`, `ocr_text`), AND
     - Native MCP `{"type": "image", "data": "<base64>", "mimeType": "image/..."}` content blocks (default `include_images: true`, bounded at 4 images / 3.5 MiB per call) so multimodal desktop agents see and process the image directly.
  5. HTTP API exposes `GET /v1/media/x/{filename}` (safe static image serve), attaches `media` array to `GET /v1/tweets/{id}`, and reports `media` counts in `GET /v1/status`.
  6. Hourly hidden Windows Scheduled Task `\TweetIntelMediaSync` keeps local image downloads and Vision/OCR extraction caught up automatically with `0.0 MiB / 0.0%` idle footprint.
- **Exceeds Expectations**:
  - Zero-cost offline OCR guarantees text extraction even when free Vision LLM quotas rate-limit.
  - Searching via `search` / `search_tweets` / `search_all` surfaces tweets based purely on numbers/text printed inside an attached screenshot.

### All User Standards & Invariants
- **8 GB Laptop Budget**: `sync-media` uses direct SQLite (no IVF/embedder load) `< 20 MiB` Peak WS; `drain-media` bounded `< 50 MiB` Peak WS; idle = `0.0 MiB / 0.0%`.
- **Go Binary Invariants**: Zero `net/http`, zero `crypto/*` deps; `media.go` (read-only + MCP blocks) compiles into both `ti-core.exe` and `ti-mcp.exe`, while `media_sync.go` and `media_vision.go` carry `//go:build !ti_mcp` to keep `ti-mcp.exe` minimal.
- **Safety Caps**: Max 10 MB per downloaded image; video `.mp4`/`.m3u8` streams are never downloaded (only poster thumbnails `video_thumb`); MCP image attachments capped at 4 images / 3.5 MiB (`read_media` up to 6 images / 4.5 MiB).

### Code Anchors
- `go/internal/search/media.go` — `tweet_media` schema, `ExtractMediaFromJSON`, `UpsertTweetMedia`, `GetTweetMedia`, `FormatTweetMediaSection`, `CollectMediaBlocks`, `ReadMedia`, `MediaStats`.
- `go/internal/search/media_sync.go` — `SyncMedia` (`threads.members` backfill, bounded FxEmbed discovery, `curl.exe` download to `data/media/x/`).
- `go/internal/llm/media_vision.go` — `DrainMedia` (Gemini Vision / AGY `--image` / WinRT OCR fallback + FTS5/vector re-indexing).
- `go/internal/mcp/server.go` — `read_media` tool + automatic native MCP `image` blocks on `pull`, `read_source`, `get_tweet`.
- `go/internal/httpapi/server.go` — `GET /v1/media/x/{filename}` + `/v1/status` `media` stats.
- `backend/tweet_intelligence/opencode_cli_adapter.py` — `--image <path>` flag + `media_vision` layer routing.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current State (Wave 28 — 2026-12-14)
- Implemented in Go + OpenCode adapter and queued for Windows 11 build, live backfill, and empirical verification (pending Wave 27/28 Windows proof results).

### Open Loops
- Backfill remaining historical `unread_media > 0` tweets (2,642 historical rows) gradually via hourly `\TweetIntelMediaSync` (bounded FxEmbed discovery + `curl.exe` download + Vision/OCR drain).
- Optional Dashboard UI enhancement: render inline thumbnail previews from `GET /v1/media/x/{filename}` inside the Library tweet detail drawer.

## Live Empirical Verification Proofs (Waves 28–30, 2026-12-15)
- **Binary Invariants (`161dbde`, `55bd220`, `6908675`)**: `bin/ti-core.exe` `.data` `717,088 B` (`700.3 KiB`), `bin/ti-mcp.exe` `.data` `704,768 B` (`688.2 KiB`), `0` `net/http`, `0` `crypto/*`, `go test ./...` 7/7 PASS.
- **Image Download (`sync-media -limit 40`)**: 40/40 downloaded (`8,072,257 B`, `0` failed, Peak WS **14.8 MiB** / Private **17.7 MiB**).
- **Zero-Cost WinRT OCR Fallback (`drain-media -limit 10`)**: 10/10 processed (`9` with extracted OCR text, `7` tweets reindexed into FTS5 + `extra_vecs`, `0` failed, Peak WS **33.3 MiB**).
- **Multimodal Vision LLM (`agy` fix in Wave 29 `55bd220`)**: Fixed Go `.cmd` space-in-path mangling (`Tweet Intelligence`) via space-free temp copy + 180s timeout; live proof `drain-media -limit 3` → **`vision_llm=1, ocr_fallback=0`** with rich semantic summary stored.
- **HTTP Serving (`serve` on `:3010`)**: `GET /v1/media/x/2132609609647169808_0.jpg` → `200 OK`, `image/jpeg`, `104,121 B` exact disk match; `GET /v1/tweets/2132609609647169808` → `200 OK` with `media[]`.
- **Native MCP Multimodal (`bin/ti-mcp.exe`)**: `tools/list` exposes `read_media` + `include_images` on `pull`/`read_source`/`read_media`; live JSON-RPC `pull` and `read_media` on `2132609609647169808` return **2 native `type: "image"` (`image/jpeg`) blocks** + `### Attached Images` at **14.3 MiB Peak WS** (`19.0 MiB` Private).
- **Scheduled Task**: `\TweetIntelMediaSync` registered (hourly, hidden, `StartWhenAvailable=True`, runs `sync-media -limit 40` + `drain-media -limit 20`, `0.0 MiB / 0.0%` idle).
- **Dashboard Gallery (Wave 31)**: Wiring attached images + Vision/OCR summaries directly into `DocumentDetailModal.tsx` (suppressing legacy unread-media warning when Vision/OCR text exists).
