# Work Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence

> **Authoritative Work Area Document** (created 2026-12-18 under **`D-129`**). Owns free, reliable, 100% cloud LinkedIn scraping of full untruncated posts + ALL attached images/multi-image carousels for Bharat's chosen LinkedIn experts, dedicated Extension UI LinkedIn tab management (paired with Area H), local SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` indexing, and unified MCP retrieval (paired with Area E).
> **Companion Plan:** [`context/LINKEDIN_INITIAL_PLAN.md`](../context/LINKEDIN_INITIAL_PLAN.md) (v1.0).

<!-- WAVE72_STATUS_START -->
> **Live Status (2026-12-18 — Loop 16 Completed on Mega-Wave 75 `ebff4c24`, source `9814dc86`: Savant `6.6/10` (`8.9` code) · Neon `6.6/10` (`8.9` code), 0 P0s -> Mega-Wave 76 Active, `D-129`):**
> - **Wave 75 Verified Live (`ebff4c24`, 0 P0s):** `scripts/sync_watchlist_cloud.ps1 -DryRun` PowerShell 5.1 fix **CONFIRMED LIVE** (exit 0, 2 LinkedIn experts detected, 0 Python `SyntaxError`); `SyncLinkedInMedia` refreshes `linkedin_posts_fts` with `[LinkedIn Vision]` + re-embeds into `extra_vecs` (`linkedin.go:658-701`, unit-proven); `ReadSource` handles `case "linkedin"` (`tools.go:184-196`, live empty-state & unit-proven); by-ref `enabled=1` enforced across `ReadSource`/`Pull`/`ReadLinkedInMedia`/`ListLinkedInPosts`; live `GET /v1/linkedin/status` returns **14 keys including `last_error:null`**; `LinkedInTab.tsx` **`10/10`** Vitest PASS (`linkedin-error-banner` + `linkedin-setup-banner`, built in `dist/`); **`12/12`** Python `unittest` & **9/9** Go packages PASS.
> - **Wave 76 Autonomous Closure:** Run `scripts/sync_watchlist_cloud.ps1` (non-dry-run) to publish `origin/cloud-x-feed:linkedin_watchlist.json` live.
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
  - Controls (verified Wave 75): Add LinkedIn profile URL (`linkedin.com/in/<slug>`), Enable/Disable toggle (`PATCH /v1/linkedin/experts/{handle}`), Remove expert (`DELETE`), Sync Now (`POST /v1/linkedin/sync`), live `post_count`/`media_count`, and initial-mount `GET /v1/linkedin/status` truthful `linkedin-error-banner` (`last_error`) + `linkedin-setup-banner` (**`10/10`** Vitest PASS, built in `dist/`).
  - Persists expert list to Core (`GET/POST/PATCH/DELETE /v1/linkedin/experts`); Wave 75 fixed `scripts/sync_watchlist_cloud.ps1` PowerShell 5.1 `-c` quote mangling (`-DryRun` live-proven in Loop 16; Wave 76 runs live publish of `cloud-x-feed:linkedin_watchlist.json`).
- **SQLite Schema, CLI, Vision & MCP (`go/internal/search/linkedin.go`, `go/internal/httpapi/linkedin.go`, `go/internal/llm/`, `go/internal/mcp/`):**
  - Tables (Wave 72/73 live): `linkedin_experts` (`handle`, `profile_url`, `display_name`, `enabled`, `added_at`, `last_synced_at`, `last_error`), `linkedin_posts` (`post_id`, `author_handle`, `author_name`, `post_url`, `text`, `posted_at`, `likes`, `comments`, `reposts`, `media_count`, `fetched_at`), `linkedin_media` (`post_id`, `media_index`, `url`, `local_path`, `vision_summary`, `processed_at`, `error`), and `linkedin_posts_fts` (FTS5).
  - Local sync: `ti-core sync-linkedin` (also invoked by `ti-core sync-cloud`) pulls `cloud-x-feed:linkedin_feed.json`, downloads carousel images (`data/media/linkedin/`, max 10 MB/image), runs `LinkedInVisionFunc` (`D-114`, `D-125` 1-worker cap), refreshes `linkedin_posts_fts` with `[LinkedIn Vision]`, and re-embeds combined text + vision summaries into `extra_vecs` (`kind='linkedin'`, unit-proven in Loop 16).
  - MCP tools: `search(kind=\"linkedin\")`, `research(kind=\"linkedin\")`, `pull(linkedin:<post_id>)`, `read_source(linkedin:<post_id>)`, `read_media(linkedin:<post_id>)`, `expert_dossier`, `list_experts`, `whats_new`, `daily_brief`, and `archive_status` (with by-ref `enabled=1` joins and updated LinkedIn descriptions) verified in Loop 16.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-18 — Loop 16 on Mega-Wave 75 `ebff4c24`, source `9814dc86`: Savant `6.6/10` · Neon `6.6/10`, code `8.9/10`, 0 P0s -> Mega-Wave 76 Active)
- **Live Verified (`ebff4c24`):** `scripts/sync_watchlist_cloud.ps1 -DryRun` PS 5.1 fix proven live (exit 0, 2 experts: `nick-abraham`, `outboundphd`); `SyncLinkedInMedia` vision FTS + `extra_vecs` re-embed, `ReadSource` `case "linkedin"`, and by-ref `enabled=1` joins unit-proven (`9/9` Go PASS); live `GET /v1/linkedin/status` returns **14 keys including `last_error:null`** (HTTP 200); `LinkedInTab.tsx` built in `dist/` and passes **`10/10` Vitest** (`802/802` total); **`12/12` Python `unittest`** PASS.
- **Not Yet Live (Awaiting User Secret `APIFY_TOKEN`):** `.github/workflows/linkedin-cloud-collector.yml` has `0` runs; `origin/cloud-x-feed:linkedin_feed.json` absent; `linkedin_posts = 0`, `linkedin_media = 0`, `linkedin_posts_fts = 0`, `extra_vecs(kind='linkedin') = 0`.

### Open Loops
1. **Wave 76 Autonomous Closure:** Run `scripts/sync_watchlist_cloud.ps1` (non-dry-run) to publish `origin/cloud-x-feed:linkedin_watchlist.json` live.
2. **User-Only Secret & Live Cloud Proof (External Blocker):** Once Bharat sets `APIFY_TOKEN` in GitHub Repository Secrets, dispatch `linkedin-cloud-collector.yml`, verify `cloud-x-feed:linkedin_feed.json` with full untruncated posts + carousel slides for `nick-abraham` and `outboundphd`, run `ti-core sync-linkedin`, and verify live Vision + `extra_vecs` + MCP retrieval in Loop 17+.
