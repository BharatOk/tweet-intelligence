# Work Area J — LinkedIn Full Posts & Multi-Image Cloud Intelligence

> **Authoritative Work Area Document** (created 2026-12-18 under **`D-129`**). Owns free, reliable, 100% cloud LinkedIn scraping of full untruncated posts + ALL attached images/multi-image carousels for Bharat's chosen LinkedIn experts, dedicated Extension UI LinkedIn tab management (paired with Area H), local SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs` indexing, and unified MCP retrieval (paired with Area E).
> **Companion Plan:** [`context/LINKEDIN_INITIAL_PLAN.md`](../context/LINKEDIN_INITIAL_PLAN.md) (v1.0).

<!-- WAVE72_STATUS_START -->
> **Live Status (2026-12-18 — Loop 15 Completed on Mega-Wave 74 `bd64cba5`, source `40634727`: DS `6.4/10` (`8.4` code) · Neon `6.5/10` (`8.5` code), 0 P0s -> Mega-Wave 75 Active, `D-129`):**
> - **Wave 74 Verified Live (`bd64cba5`, 0 P0s):** `LinkedInVisionFunc` wired with `D-125` 1-worker cap (`go/cmd/ti-core/main.go`, `linkedin.go`); `EmbedLinkedInPost` embeds `post.Text` into `extra_vecs`; `Research(kind="linkedin")`, `read_media(linkedin:<id>)`, `expert_dossier`, `archive_status`, `list_experts`, `whats_new`, `daily_brief`, `search(kind="linkedin")`, and `pull(linkedin:<id>)` PASS; `0` fail-open `COALESCE(enabled,1)`; live `GET /v1/linkedin/status` (13 keys) & `GET /v1/linkedin/experts` (2 seeded experts: `nick-abraham`, `outboundphd`) HTTP 200; `LinkedInTab.tsx` **`9/9`** Vitest PASS (initial-mount `getLinkedInStatus()` + truthful `linkedin-setup-banner`, built in `dist/`); **`9/9`** Python `unittest` & **`6/6`** `TestWave74*` PASS.
> - **Wave 75 Closing 3 Concrete Code Defects Found in Loop 15:** (1) `scripts/sync_watchlist_cloud.ps1 -DryRun` fails live on LinkedIn export (PowerShell 5.1 `& python -c $pyScript` strips quotes -> Python `SyntaxError`, swallowed by `2>$null`) -> write temp `.py`/stdin and surface stderr; (2) `linkedin_media.vision_summary` is NOT yet re-embedded into `extra_vecs` or indexed in `linkedin_posts_fts` (`EmbedLinkedInPost` only embeds `post.Text`) -> compose post text + vision summaries into `extra_vecs` & FTS; (3) `read_source(ref="linkedin:<id>")` lacks `case "linkedin"` in `tools.go` (falls into YouTube default) -> add `case "linkedin"` + by-ref `le.enabled=1` joins + LinkedIn MCP tool descriptions.
> - **User-Only Secret Needed for Live Cloud Run (Separated from Code Readiness):** `APIFY_TOKEN` (Apify Free $5/mo) GitHub Repository Secret — `0` live Apify runs (`linkedin_feed.json` & `linkedin_watchlist.json` absent, `linkedin_posts=0`) until Bharat adds `APIFY_TOKEN`.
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
  - Controls (verified Wave 74): Add LinkedIn profile URL (`linkedin.com/in/<slug>`), Enable/Disable toggle (`PATCH /v1/linkedin/experts/{handle}`), Remove expert (`DELETE`), Sync Now (`POST /v1/linkedin/sync`), live `post_count`/`media_count`, and initial-mount `GET /v1/linkedin/status` truthful `linkedin-setup-banner` (**`9/9`** Vitest PASS, built in `dist/`).
  - Persists expert list to Core (`GET/POST/PATCH/DELETE /v1/linkedin/experts`); Wave 75 fixes `scripts/sync_watchlist_cloud.ps1` PowerShell 5.1 `-c` quote bug so `cloud-x-feed:linkedin_watchlist.json` publishes cleanly.
- **SQLite Schema, CLI, Vision & MCP (`go/internal/search/linkedin.go`, `go/internal/httpapi/linkedin.go`, `go/internal/llm/`, `go/internal/mcp/`):**
  - Tables (Wave 72/73 live): `linkedin_experts` (`handle`, `profile_url`, `display_name`, `enabled`, `added_at`, `last_synced_at`, `last_error`), `linkedin_posts` (`post_id`, `author_handle`, `author_name`, `post_url`, `text`, `posted_at`, `likes`, `comments`, `reposts`, `media_count`, `fetched_at`), `linkedin_media` (`post_id`, `media_index`, `url`, `local_path`, `vision_summary`, `processed_at`, `error`), and `linkedin_posts_fts` (FTS5).
  - Local sync: `ti-core sync-linkedin` (also invoked by `ti-core sync-cloud`) pulls `cloud-x-feed:linkedin_feed.json`, downloads carousel images (`data/media/linkedin/`, max 10 MB/image), runs `LinkedInVisionFunc` (`D-114`, `D-125` 1-worker cap), and embeds `post.Text` into `extra_vecs` (Wave 75 adds post-Vision re-embedding + FTS indexing of `vision_summary`).
  - MCP tools: `search(kind="linkedin")`, `research(kind="linkedin")`, `pull(linkedin:<post_id>)`, `read_media(linkedin:<post_id>)`, `expert_dossier`, `list_experts`, `whats_new`, `daily_brief`, and `archive_status` verified in Loop 15; Wave 75 adds `read_source(linkedin:<post_id>)`, by-ref `le.enabled=1` joins, and LinkedIn tool descriptions.

## Part 2 — Live State, Empirical Proof & Open Loops

### Current Live State (2026-12-18 — Loop 15 on Mega-Wave 74 `bd64cba5`, source `40634727`: DS `6.4/10` · Neon `6.5/10`, code `8.5/10`, 0 P0s -> Mega-Wave 75 Active)
- **Live Verified (`bd64cba5`):** `ti-core sync-linkedin` CLI, `LinkedInVisionFunc` (`D-125` 1-worker cap), post-text `extra_vecs`, `Research(kind="linkedin")`, `read_media(linkedin:)`, `expert_dossier`, `archive_status`, `list_experts`, `whats_new`, `daily_brief` PASS; `linkedin_experts` seeded with 2 enabled experts (`nick-abraham`, `outboundphd`); live `GET /v1/linkedin/experts` (`0/0`) and `GET /v1/linkedin/status` (13 keys, HTTP 200) PASS; `LinkedInTab.tsx` built in `dist/` and passes **`9/9` Vitest**; `6/6` `TestWave74*` & **`9/9` Python `unittest`** PASS.
- **Not Yet Live (Awaiting User Secret `APIFY_TOKEN`):** `.github/workflows/linkedin-cloud-collector.yml` has `0` runs; `origin/cloud-x-feed:linkedin_feed.json` & `linkedin_watchlist.json` absent; `linkedin_posts = 0`, `linkedin_media = 0`, `linkedin_posts_fts = 0`, `extra_vecs(kind='linkedin') = 0`.

### Open Loops
1. **Wave 75 Code Closures (Autonomous — Reaches True Code-Complete):** (a) Fix `scripts/sync_watchlist_cloud.ps1` PowerShell 5.1 `-c` quote mangling (temp `.py`/stdin, stop swallowing stderr) so `linkedin_watchlist.json` publishes cleanly; (b) re-embed & FTS-index `linkedin_media.vision_summary` into `extra_vecs` + `linkedin_posts_fts`; (c) add `case "linkedin"` to `ReadSource` (`go/internal/search/tools.go`); (d) enforce `le.enabled=1` on by-ref `pull`/`read_media`/`read_source`; (e) update 4 MCP tool descriptions (`read_media`, `research`, `expert_dossier`, `list_experts`) to advertise LinkedIn.
2. **User-Only Secret & Live Cloud Proof (External Blocker):** Once Bharat sets `APIFY_TOKEN` in GitHub Repository Secrets, dispatch `linkedin-cloud-collector.yml`, verify `cloud-x-feed:linkedin_feed.json` with full untruncated posts + carousel slides for `nick-abraham` and `outboundphd`, run `ti-core sync-linkedin`, and verify live Vision + `extra_vecs` + MCP retrieval in Loop 16+.
