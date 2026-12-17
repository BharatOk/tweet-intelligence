# Work Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence

> **Authoritative Work Area Document** (created 2026-12-18 under **`D-129`**). Owns free, reliable, 100% cloud LinkedIn scraping of full untruncated posts + ALL attached images/multi-image carousels for Bharat's chosen LinkedIn experts, dedicated Extension UI LinkedIn tab management (paired with Area H), local SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` indexing, and unified MCP retrieval (paired with Area E).
> **Companion Plan:** [`context/LINKEDIN_INITIAL_PLAN.md`](../context/LINKEDIN_INITIAL_PLAN.md) (v1.0).

<!-- WAVE72_STATUS_START -->
> **Live Status (2026-12-18 — Wave 71 `2d7d0dbc` Baseline · `D-129` ACTIVE / Planned):**
> - **Architecture Locked (`D-129`):** **100% cloud, free, zero LinkedIn login required** — Apify Free Tier (**$5/mo** credit) + `harvestapi/linkedin-profile-posts` orchestrated by GitHub Actions (`.github/workflows/linkedin-cloud-collector.yml`) publishing to orphan branch **`cloud-x-feed:linkedin_feed.json`**, synced locally by `ti-core.exe` into SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` + MCP.
> - **Seed Experts:** `https://www.linkedin.com/in/nick-abraham/` and `https://www.linkedin.com/in/outboundphd/`.
> - **Release Gate (`D-126`, `D-127`):** Must pass full empirical live proof and reach **10/10 TWO CONSECUTIVE ROUNDS** from BOTH Gemini and DeepSeek 4.1 Flash (`max`) before sign-off.
<!-- WAVE72_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat follows high-signal GTM, outbound, and B2B experts on LinkedIn whose posts frequently contain long-form playbooks, teardown frameworks, and **multi-image carousels / infographic slides**. Tweet Intelligence MUST capture those experts' **full untruncated posts AND every attached image/carousel slide** completely in the cloud without ever requiring a LinkedIn login or browser scraping session, manage the expert list through a dedicated Extension UI LinkedIn tab, run Vision LLM (`D-114`) on every image, and serve the combined text + visual intelligence seamlessly through the local MCP server alongside X and YouTube.

### What "Done" Looks Like (Done Criteria)
1. **Zero-Login 100% Cloud Collection:** GitHub Actions (`linkedin-cloud-collector.yml`) invokes Apify Free ($5/mo) `harvestapi/linkedin-profile-posts` on a schedule (and on-demand dispatch) for all tracked LinkedIn experts in `cloud-x-feed:linkedin_watchlist.json`, requiring **zero LinkedIn account cookies or browser logins**.
2. **Full Untruncated Posts + ALL Images/Carousels:** Every captured post preserves complete untruncated body text, canonical post URL/URN, author metadata, timestamps, engagement counts, AND **every attached image / multi-image carousel slide** (never truncated to the first image or a "...see more" preview).
3. **Seed Experts Live & Verified:** Both initial seed experts (`https://www.linkedin.com/in/nick-abraham/` and `https://www.linkedin.com/in/outboundphd/`) are synced, stored in SQLite, downloaded locally to `data/media/linkedin/`, Vision-extracted (`D-114`), and empirically retrievable via MCP.
4. **Dedicated Extension UI LinkedIn Tab (Area H + Area J):** Extension UI includes a dedicated **LinkedIn** tab (alongside YouTube Channels) allowing Bharat to add/remove expert profile URLs, view truthful per-expert stored post & image counts, trigger sync, and see any collector/quota/rate-limit errors honestly.
5. **Unified SQLite + Vision + FTS5 + `extra_vecs` + MCP Retrieval (Area E + Area I + Area J):** LinkedIn posts and Vision summaries of every carousel/image are searchable via FTS5 + semantic `extra_vecs`, addressable via `linkedin:<id>` refs, and returned with native MCP `image` blocks and source URLs across `research`, `search`, `pull`, `read_source`, `read_media`, `expert_dossier`, and `archive_status`.
6. **8 GB Laptop & Zero-Window Invariants (`D-110`, `D-123`, `D-125`):** Local `sync-linkedin` runs windowlessly via `ti-bridge.exe --exec-hidden` (Job Object `KILL_ON_JOB_CLOSE`), keeps `ti-core.exe` at **`0.0 MiB / 0.0%` idle** and **`< 50 MiB` active**, and respects `D-125` CLI concurrency=`1` for Vision drain.

### All User Standards & Invariants
- **No LinkedIn Login / Zero Account Ban Risk:** Never scrape LinkedIn with Bharat's personal LinkedIn cookies or browser tabs; 100% cloud collection via Apify Free ($5/mo) + `harvestapi/linkedin-profile-posts`.
- **Free-Tier Budget Discipline:** Stay strictly within Apify's free $5/mo credit via incremental/deduped polling, per-expert post limits, and honest quota-degraded error surfacing (never silently failing when credit is low).
- **Vision LLM Only (`D-114`):** Zero OCR fallback anywhere; every LinkedIn post image and multi-image carousel slide is analyzed by Vision LLM so charts, slide decks, and copy teardowns are fully searchable.
- **Zero Silent Truncation (`D-025` equivalent):** Full post text and full carousel image arrays must be preserved; any partial/failed image download or collector error is surfaced in SQLite `errors` and the Extension UI.
- **Go Binary Invariants (`D-110`):** Zero `net/http`, zero `crypto/*`, PE `.data < 1 MiB`, `vcs.modified=false`.
- **Empirical Proof Only (`D-126`, `D-127`):** Must pass live Windows 11 + GitHub Actions + Extension UI + MCP empirical verification and score 10/10 two consecutive rounds from Gemini and DeepSeek 4.1 Flash (`max`).

### Architecture Specification
- **Cloud Collector Pipeline:**
  - **Provider:** Apify Free Tier ($5/mo) running actor `harvestapi/linkedin-profile-posts` (no LinkedIn login required; returns full untruncated text + all image/carousel URLs).
  - **Orchestrator:** GitHub Actions workflow `.github/workflows/linkedin-cloud-collector.yml` (scheduled + `workflow_dispatch`) running `scripts/linkedin_cloud_collector.py`.
  - **Watchlist & Feed Branch:** Reads `cloud-x-feed:linkedin_watchlist.json` and commits atomic, deduplicated, history-guarded output to **`cloud-x-feed:linkedin_feed.json`** (never dirtying `master`).
- **Seed Experts:**
  1. `https://www.linkedin.com/in/nick-abraham/` (`nick-abraham`)
  2. `https://www.linkedin.com/in/outboundphd/` (`outboundphd`)
- **Extension UI LinkedIn Tab (`extension/src/ui/`):**
  - Dedicated **LinkedIn** navigation tab alongside YouTube Channels.
  - Controls: Add LinkedIn profile URL (validates `linkedin.com/in/<slug>`), Remove/Disable expert, Sync Now, truthful per-expert counts (stored posts, images downloaded, Vision processed, last sync timestamp), and honest error banner (`LINKEDIN_COLLECTOR_DEGRADED` / `LINKEDIN_QUOTA_LOW`).
  - Persists expert list to Core (`GET/POST/DELETE /v1/linkedin/experts`) and triggers windowless `cloud-x-feed:linkedin_watchlist.json` publish.
- **SQLite Schema, Vision & MCP (`go/internal/search/`, `go/internal/llm/`, `go/internal/mcp/`):**
  - Tables: `linkedin_experts`, `linkedin_posts` (full text, URN/ID, author slug/name, canonical URL, timestamps, engagement, `content_state`, `ai_status`, `ai_summary`), `linkedin_media` (all images & carousel slides ordered by `slide_index`, local path under `data/media/linkedin/`, `vision_summary`, `extracted_text`), plus FTS5 + `extra_vecs` integration (`linkedin:<id>`).
  - Local sync: `ti-core sync-linkedin` pulls `cloud-x-feed:linkedin_feed.json`, downloads all images/carousel slides (`max 10 MB/image`), enqueues Vision LLM (`D-114`, `D-125` concurrency=`1` for CLI providers), and indexes into FTS5 + `extra_vecs`.
  - MCP tools: Seamless inclusion in `research`, `search`, `pull`, `read_source`, `read_media` (with native MCP `image` blocks), `expert_dossier`, `campaign_diagnose`, and `archive_status`.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-18)
- **Status:** Architecture & Work Area J specification locked under `D-129` (`context/LINKEDIN_INITIAL_PLAN.md` v1.0). Implementation queued immediately alongside Loop 12 audit work.

### Open Loops
1. **Cloud Collector & GitHub Actions:** Implement `scripts/linkedin_cloud_collector.py` + `.github/workflows/linkedin-cloud-collector.yml` (Apify Free $5/mo + `harvestapi/linkedin-profile-posts` → `cloud-x-feed:linkedin_feed.json`) with seed experts `nick-abraham` and `outboundphd`.
2. **Go Core Storage, Sync & Vision:** Add `linkedin_experts`, `linkedin_posts`, `linkedin_media` tables, `sync-linkedin` command, `/v1/linkedin/*` HTTP endpoints, Vision LLM (`D-114`) integration for all carousel slides, and FTS5 + `extra_vecs` indexing.
3. **Extension UI LinkedIn Tab:** Build and test the dedicated LinkedIn Experts tab alongside YouTube Channels UI (`Area H`), with Vitest coverage and live Brave verification.
4. **Unified MCP Retrieval:** Wire `linkedin:<id>` refs and carousel `image` blocks into `research`, `search`, `pull`, `read_source`, `read_media`, `expert_dossier`, and `archive_status`, then verify live on Windows 11.
