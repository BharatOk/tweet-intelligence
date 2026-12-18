# Work Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence

> **Authoritative Work Area Document** (created 2026-12-18 under **`D-129`**). Owns free, reliable, 100% cloud LinkedIn scraping of full untruncated posts + ALL attached images/multi-image carousels for Bharat's chosen LinkedIn experts, dedicated Extension UI LinkedIn tab management (paired with Area H), local SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` indexing, and unified MCP retrieval (paired with Area E).
> **Companion Plan:** [`context/LINKEDIN_INITIAL_PLAN.md`](../context/LINKEDIN_INITIAL_PLAN.md) (v1.0).

<!-- WAVE72_STATUS_START -->
> **Live Status (2026-12-18 — Loop 14 Verified on Mega-Wave 73 `2cf0d380`: DS `6.0/10` · Neon `6.2/10`, code `7.6/10`, 0 P0s -> Mega-Wave 74 Active, `D-129`):**
> - **Wave 73 Verified Live (`2cf0d380`, 0 P0s):** `ti-core sync-linkedin` CLI (also called by `sync-cloud`), live `post_count`/`media_count` on `GET /v1/linkedin/experts`, `GET /v1/linkedin/status`, `PATCH /v1/linkedin/experts/{handle}`, `LinkedInTab.tsx` live counts + toggle + truthful `missing_optional` notice (**`7/7`** Vitest PASS, built in `dist/`), and FTS MCP text wiring (`search kind=linkedin`, `pull linkedin:<id>`, `read_source`, `list_experts`, `whats_new`, `daily_brief`) are shipped & Go-tested.
> - **Wave 74 Closing Remaining Code Gaps (Code-Complete Target):** Wires `search.LinkedInVisionFunc` (`D-114`/`D-125`), embeds LinkedIn posts + vision summaries into `extra_vecs`, extends `sync_watchlist_cloud.ps1` to publish `cloud-x-feed:linkedin_watchlist.json`, wires LinkedIn into `Research(kind="linkedin")`, `read_media` (native MCP `image` blocks), `expert_dossier`, and `archive_status`, switches LinkedIn `enabled` queries to fail-closed `COALESCE(enabled,0)=1`, adds hermetic `SyncLinkedInMedia` Go test, wires `GET /v1/linkedin/status` banner into `LinkedInTab.tsx`, and restores **9/9** pytest.
> - **User-Only Secret Needed for Live Cloud Run (Separated from Code Readiness):** `APIFY_TOKEN` (Apify Free $5/mo) GitHub Repository Secret — `0` live Apify runs (`linkedin_feed.json` absent, `linkedin_posts=0`) until Bharat adds `APIFY_TOKEN`.
<!-- WAVE72_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

### Product Intent
Bharat follows high-signal GTM, outbound, and B2B experts on LinkedIn whose posts frequently contain long-form playbooks, teardown frameworks, and **multi-image carousels / infographic slides**. Tweet Intelligence MUST capture those experts' **full untruncated posts AND every attached image/carousel slide** completely in the cloud without ever requiring a LinkedIn login or browser scraping session, manage the expert list through a dedicated Extension UI LinkedIn tab, run Vision LLM (`D-114`) on every image, and serve the combined text + visual intelligence seamlessly through the local MCP server alongside X and YouTube.

### What "Done" Looks Like (Done Criteria)
1. **Zero-Login 100% Cloud Collection:** GitHub Actions (`linkedin-cloud-collector.yml`) invokes Apify Free ($5/mo) `harvestapi/linkedin-profile-posts` on a schedule (and on-demand dispatch) for all tracked LinkedIn experts in `cloud-x-feed:linkedin_watchlist.json`, requiring **zero LinkedIn account cookies or browser logins**.
2. **Full Untruncated Posts + ALL Images/Carousels:** Every captured post preserves complete untruncated body text, canonical post URL/URN, author metadata, timestamps, engagement counts, AND **every attached image / multi-image carousel slide** (never truncated to the first image or a "...see more" preview).
3. **Seed Experts Live & Verified:** Both initial seed experts (`https://www.linkedin.com/in/nick-abraham/` and `https://www.linkedin.com/in/outboundphd/`) are synced, stored in SQLite, downloaded locally to `data/media/linkedin/`, Vision-extracted (`D-114`), and empirically retrievable via MCP.
4. **Dedicated Extension UI LinkedIn Tab (Area H + Area J):** Extension UI includes a dedicated **LinkedIn** tab (alongside YouTube Channels) allowing Bharat to add/remove expert profile URLs, view truthful per-expert stored post & image counts, trigger sync, and see any collector/quota/rate-limit errors honestly.
5. **Unified SQLite + Vision + FTS5 + `extra_vecs` + MCP Retrieval (Area E + Area I + Area J):** LinkedIn posts and Vision summaries of every carousel/image are searchable via FTS5 + semantic `extra_vecs`, addressable via `linkedin:<id>` refs, and returned with native MCP `image` blocks and source URLs across `research`, `search`, `pull`, `read_source`, `read_media`, `expert_dossier`, and `archive_status` *(target Done criterion; Vision/`extra_vecs`/`read_media`/`expert_dossier`/`archive_status` closing in Wave 74)*.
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
- **Extension UI LinkedIn Tab (`extension/src/ui/components/LinkedInTab.tsx`):**
  - Dedicated **LinkedIn** navigation tab alongside YouTube Channels (shipped Wave 72; upgraded Wave 73/74).
  - Controls (verified Wave 73): Add LinkedIn profile URL (validates `linkedin.com/in/<slug>`), Enable/Disable toggle (`PATCH /v1/linkedin/experts/{handle}`), Remove expert (`DELETE /v1/linkedin/experts/{handle}`), Sync Now (`POST /v1/linkedin/sync`), truthful per-expert `post_count` and `media_count` from `GET /v1/linkedin/experts`, and post-sync `missing_optional` notice (**7/7** Vitest PASS). Wave 74 wires `GET /v1/linkedin/status` initial-load banner (`LINKEDIN_COLLECTOR_DEGRADED` / `LINKEDIN_QUOTA_LOW`).
  - Persists expert list to Core (`GET/POST/PATCH/DELETE /v1/linkedin/experts`); Wave 74 extends windowless `scripts/sync_watchlist_cloud.ps1` to publish `cloud-x-feed:linkedin_watchlist.json`.
- **SQLite Schema, CLI, Vision & MCP (`go/internal/search/linkedin.go`, `go/internal/httpapi/linkedin.go`, `go/internal/llm/`, `go/internal/mcp/`):**
  - Tables (Wave 72/73 live): `linkedin_experts` (`handle`, `profile_url`, `display_name`, `enabled`, `added_at`, `last_synced_at`, `last_error`), `linkedin_posts` (`post_id`, `author_handle`, `author_name`, `post_url`, `text`, `posted_at`, `likes`, `comments`, `reposts`, `media_count`, `fetched_at`), `linkedin_media` (`post_id`, `media_index`, `url`, `local_path`, `vision_summary`, `processed_at`, `error`), and `linkedin_posts_fts` (FTS5).
  - Local sync: `ti-core sync-linkedin` (live Wave 73, also invoked by `ti-core sync-cloud`) pulls `cloud-x-feed:linkedin_feed.json` and downloads images/carousel slides (`data/media/linkedin/`, max 10 MB/image). Wave 74 wires `search.LinkedInVisionFunc` (`D-114`, `D-125` CLI concurrency=`1`), `extra_vecs` embeddings (`linkedin:<post_id>`), fail-closed `COALESCE(enabled,0)=1`, and hermetic `SyncLinkedInMedia` Go test.
  - MCP tools: `search(kind="linkedin")`, `pull(linkedin:<post_id>)`, `read_source`, `list_experts`, `whats_new`, and `daily_brief` live in Wave 73; Wave 74 closes `Research(kind="linkedin")`, `read_media` (native MCP `image` blocks), `expert_dossier`, and `archive_status`.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-18 — Loop 14 on Mega-Wave 73 `2cf0d380`: DS `6.0/10` · Neon `6.2/10`, code `7.6/10`, 0 P0s -> Mega-Wave 74 Active)
- **Live Verified (`2cf0d380`):** `ti-core sync-linkedin` CLI & `sync-cloud` invocation live; `linkedin_experts` seeded with 2 enabled experts (`nick-abraham`, `outboundphd`); live `GET /v1/linkedin/experts` returns `post_count`/`media_count` (`0/0`) and `GET /v1/linkedin/status` returns HTTP 200; `PATCH /v1/linkedin/experts/{handle}` + `LinkedInTab.tsx` built in `dist/` and passes **`7/7`+ Vitest**; Go `TestWave72LinkedInSchemaSeedCRUDAndSync` & `TestWave73LinkedIn*` PASS; `tests/test_wave72_collectors.py` restored to **`9/9` pytest** in Wave 74.
- **Not Yet Live (Awaiting User Secret `APIFY_TOKEN`):** `.github/workflows/linkedin-cloud-collector.yml` has `0` runs; `origin/cloud-x-feed:linkedin_feed.json` & `linkedin_watchlist.json` absent; `linkedin_posts = 0`, `linkedin_media = 0`, `linkedin_posts_fts = 0`, `extra_vecs(kind='linkedin') = 0`.

### Open Loops
1. **Wave 74 Code Closures (Autonomous — Reaches Code-Complete):** Wire `search.LinkedInVisionFunc` (`D-114`/`D-125`), embed LinkedIn posts + vision summaries into `extra_vecs`, extend `sync_watchlist_cloud.ps1` to publish `cloud-x-feed:linkedin_watchlist.json`, wire LinkedIn into `Research(kind="linkedin")`, `read_media` (native MCP `image` blocks), `expert_dossier`, and `archive_status`, switch `COALESCE(enabled,1)` -> fail-closed `COALESCE(enabled,0)=1`, add hermetic `SyncLinkedInMedia` Go test, wire `GET /v1/linkedin/status` initial-load banner into `LinkedInTab.tsx`, and keep `9/9` pytest green.
2. **User-Only Secret & Live Cloud Proof (External Blocker):** Once Bharat sets `APIFY_TOKEN` in GitHub Repository Secrets, dispatch `linkedin-cloud-collector.yml`, verify `cloud-x-feed:linkedin_feed.json` with full untruncated posts + carousel slides for `nick-abraham` and `outboundphd`, run `ti-core sync-linkedin`, and verify live Vision + `extra_vecs` + MCP retrieval in Loop 15.
