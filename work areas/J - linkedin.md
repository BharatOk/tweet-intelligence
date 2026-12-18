# Work Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence

> **Authoritative Work Area Document** (created 2026-12-18 under **`D-129`**). Owns free, reliable, 100% cloud LinkedIn scraping of full untruncated posts + ALL attached images/multi-image carousels for Bharat's chosen LinkedIn experts, dedicated Extension UI LinkedIn tab management (paired with Area H), local SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` indexing, and unified MCP retrieval (paired with Area E).
> **Companion Plan:** [`context/LINKEDIN_INITIAL_PLAN.md`](../context/LINKEDIN_INITIAL_PLAN.md) (v1.1).

<!-- WAVE72_STATUS_START -->
> **Live Status (2026-12-18 - Mega-Wave 92A/B Deployed @ `feb142fa` - LinkedIn `50` posts / `30` media (`pending_media 10`, `pending_vision 0`) - Loop 19 audited `479e224a` (`8.3/10`, code `9.0`) -> Audit Loop 20 Next, `D-129`):**
> - **CLOSED & LIVE-PROVEN (2026-12-18):** Apify Free account verified live (**`bharat.yadav.10feb`**, `$5/mo` free usage, HTTP 200), token **`t3-tweet-intelligence-ci`** created (`apify_api_po...`, 46 chars) and saved as **`APIFY_TOKEN`** on `BharatOk/tweet-intelligence` (`2026-12-18T14:42:14Z`). Live `workflow_dispatch` of `.github/workflows/linkedin-cloud-collector.yml` — **Run `50318656647`** (`completed` / **`success`**), publishing **`linkedin_feed.json`** and **`linkedin_watchlist.json`** to `origin/cloud-x-feed`.
> - **Code & Local Surface Verified (`feb142fa`):** `GET /v1/linkedin/status` returns HTTP 200 (14 keys incl. `last_error:null`); `GET /v1/linkedin/experts` returns 2 enabled experts (`nick-abraham`, `outboundphd`); `LinkedInTab.tsx` **`10/10`** Vitest PASS (**`70/70` files / `803/803` tests**, Brave `dist\` reloaded **`ENABLED`**); **`12/12`** Python `unittest` & **9/9** Go packages PASS.
> - **W80 Local Ingestion LIVE-PROVEN (`4efc83ba`):** `linkedin_posts` = **50 rows, `0` blank `author_handle`** (`nick-abraham`: 25, `outboundphd`: 25), `30` LinkedIn media rows; `GET /v1/linkedin/status` → 200 (`post_count:50, media_count:30`). Sibling Cloud Run `50318656647` remains the collector provenance.
> - **Next (Loop 19):** verify Vision LLM (`D-114`/`D-125`) summaries on carousels and live `extra_vecs` + MCP retrieval for the 50 ingested posts.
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
- **Empirical Proof Only (`D-126`, `D-127`):** Must pass live Windows 11 + GitHub Actions + Extension UI + MCP empirical verification and honestly score **`>= 9.9 / 10` two consecutive rounds** from ALL auditors (both Neon independent adversarial self-audit AND SubQ Savant 1.4 `max`).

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
  - Persists expert list to Core (`GET/POST/PATCH/DELETE /v1/linkedin/experts`); Wave 75 fixed `scripts/sync_watchlist_cloud.ps1` PowerShell 5.1 `-c` quote mangling (live publish of `origin/cloud-x-feed:linkedin_watchlist.json` verified at `efa9ab1c` in Loop 17).
- **SQLite Schema, CLI, Vision & MCP (`go/internal/search/linkedin.go`, `go/internal/httpapi/linkedin.go`, `go/internal/llm/`, `go/internal/mcp/`):**
  - Tables (Wave 72/73 live): `linkedin_experts` (`handle`, `profile_url`, `display_name`, `enabled`, `added_at`, `last_synced_at`, `last_error`), `linkedin_posts` (`post_id`, `author_handle`, `author_name`, `post_url`, `text`, `posted_at`, `likes`, `comments`, `reposts`, `media_count`, `fetched_at`), `linkedin_media` (`post_id`, `media_index`, `url`, `local_path`, `vision_summary`, `processed_at`, `error`), and `linkedin_posts_fts` (FTS5).
  - Local sync: `ti-core sync-linkedin` (also invoked by `ti-core sync-cloud`) pulls `cloud-x-feed:linkedin_feed.json`, downloads carousel images (`data/media/linkedin/`, max 10 MB/image), runs `LinkedInVisionFunc` (`D-114`, `D-125` 1-worker cap), refreshes `linkedin_posts_fts` with `[LinkedIn Vision]`, and re-embeds combined text + vision summaries into `extra_vecs` (`kind='linkedin'`, unit-proven in Loop 16).
  - MCP tools: `search(kind=\"linkedin\")`, `research(kind=\"linkedin\")`, `pull(linkedin:<post_id>)`, `read_source(linkedin:<post_id>)`, `read_media(linkedin:<post_id>)`, `expert_dossier`, `list_experts`, `whats_new`, `daily_brief`, and `archive_status` (with by-ref `enabled=1` joins and updated LinkedIn descriptions) verified in Loop 16.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-18 20:25 IST — Mega-Wave 79 Deployed @ `d2f8ae4d`, source `4685f587` · Cloud Collection LIVE-PROVEN -> Wave 80 / Loop 19 Next)
- **Cloud Collector & Secret CLOSED & LIVE-PROVEN (2026-12-18):** Apify Free account verified live (`bharat.yadav.10feb`, `$5/mo` free usage, HTTP 200); token `t3-tweet-intelligence-ci` (`apify_api_po...`, 46 chars) saved as **`APIFY_TOKEN`** on `BharatOk/tweet-intelligence` (`2026-12-18T14:42:14Z`); live `workflow_dispatch` `.github/workflows/linkedin-cloud-collector.yml` **Run `50318656647`** (`completed` / **`success`**), publishing **`linkedin_feed.json`** and **`linkedin_watchlist.json`** to `origin/cloud-x-feed`.
- **Local Stack Verified (`d2f8ae4d`):** `SyncLinkedInMedia` vision FTS + `extra_vecs` re-embed, `ReadSource` `case "linkedin"`, and by-ref `enabled=1` joins unit-proven (`9/9` Go PASS); live `GET /v1/linkedin/status` returns **14 keys including `last_error:null`** (HTTP 200); `LinkedInTab.tsx` passes **`10/10` Vitest** (**`68/68` / `807/807`**) and Brave unpacked `dist\` is reloaded **`ENABLED`**; **`12/12` Python `unittest`** PASS.

### Open Loops
1. **Cloud Watchlist & Apify Live Run (DONE — 2026-12-18):** `APIFY_TOKEN` configured (`14:42:14Z`) and `.github/workflows/linkedin-cloud-collector.yml` **Run `50318656647`** succeeded, publishing `linkedin_feed.json` and `linkedin_watchlist.json` to `origin/cloud-x-feed`.
2. **Loop 19 Local Ingest & E2E Proof (ACTIVE):** Run `ti-core sync-linkedin` on Bharat's laptop to ingest `linkedin_feed.json`, download multi-image carousels to `data/media/linkedin/`, run Vision LLM (`D-114`/`D-125`), and empirically verify `linkedin_posts_fts`, `extra_vecs`, `LinkedInTab`, and MCP retrieval.
