# Feature #2: LinkedIn Full Untruncated Posts + Multi-Image Scraping — Initial Architecture Plan (`D-129`, Work Area `J`)

**Version:** `v1.3` *(Updated 2026-12-19 - Loop 26 J `9.3/10` (code `9.4/10`); Wave 99A `D-122` clients, restore rehearsal, task-log hygiene)*  
**Date:** `2026-12-18`  
**Status:** **LIVE-PROVEN (Former External Blocker CLOSED 2026-12-18)** — Apify Free account verified live (`bharat.yadav.10feb`, `$5/mo` free usage, HTTP 200), token `t3-tweet-intelligence-ci` (`apify_api_po...`, 46 chars) saved as **`APIFY_TOKEN`** on `BharatOk/tweet-intelligence` (`2026-12-18T14:42:14Z`); live `workflow_dispatch` `.github/workflows/linkedin-cloud-collector.yml` **Run `50318656647`** (`completed` / **`success`**), publishing `linkedin_feed.json` and `linkedin_watchlist.json` to `cloud-x-feed`  
**Owner:** Tweet Intelligence (`Work Area J — LinkedIn Cloud Capture, UI & Unified Intelligence`)

---

## 1. User Goal & Non-Negotiable Requirements

Scrape **EVERY full, untruncated post AND ALL images (including multi-image / carousel posts)** from LinkedIn for experts that Bharat adds through a dedicated **LinkedIn tab in the Localhost Dashboard UI (`D-130`)** (matching the YouTube `ChannelsTab.tsx` UX — paste profile URL, add expert, monitor sync health, post counts, and errors):
1. **100% Untruncated Content + All Visuals:** Full post body text (never "...see more" clipped), ALL attached images (every slide of multi-image / carousel posts), PDF document slides, video metadata/thumbnails, reposts/reshares with attribution, exact timestamps, and engagement counts (`likes`, `comments`, `reposts`).
2. **No LinkedIn Login Required:** Must NOT require Bharat's LinkedIn cookies, password, or signed-in browser session (zero risk of LinkedIn account restriction or ban).
3. **Free, Reliable, and 100% in the Cloud:** Zero monthly cost (permanently inside free tier), zero local browser/Playwright/scraper RAM on Bharat's 8 GB Windows 11 laptop (`0.0 MiB` idle, `D-110`), runs 24/7 even when the laptop is closed.
4. **Dedicated Localhost Dashboard UI (`D-130`) Tab:** First-class **LinkedIn** tab alongside YouTube's `ChannelsTab.tsx` for adding/removing/toggling experts via profile URL and viewing live status & errors (`D-104`).
5. **Unified MCP Intelligence:** LinkedIn posts and Vision-analyzed LinkedIn images are searchable and synthesized seamlessly alongside X and YouTube across MCP tools (`search`, `daily_brief`, `expert_dossier`, `weekly_pulse`, `campaign_diagnose`, `read_media`).

### Seed Experts (Provided by Bharat)
1. `https://www.linkedin.com/in/nick-abraham/` (slug: `nick-abraham`)
2. `https://www.linkedin.com/in/outboundphd/` (slug: `outboundphd`)

---

## 2. Options Explored & Architectural Decision

| Option | Mechanism | Cost & Limits | Fidelity & Account Risk | Local RAM | Verdict |
|---|---|---|---|---|---|
| **Option A (CHOSEN — Simplest, Free, 100% Cloud)** | **Apify Free Plan (`$5.00/mo` permanent recurring credit, no credit card, hard `$5` cap with zero overage) + `harvestapi/linkedin-profile-posts` (No Cookies, `$0.002/post` = 2,500 posts/mo FREE)** orchestrated by GitHub Actions (`.github/workflows/linkedin-cloud-collector.yml`, every 6h + `workflow_dispatch`) | **`$0.00/mo` forever** — incremental `postedLimitDate` keeps 10–30 experts (~150–450 posts/mo) at **`<$0.90/mo`** (well under `$5.00/mo` free credit; hard cap prevents any overage) | **100% full untruncated text + ALL images/carousels/documents/videos/reposts**; **zero cookies, zero LinkedIn login, zero ban risk** | **`0 MiB`** local scraper RAM | **SELECTED** |
| **Option B (Pluggable Fallback)** | `apimaestro/linkedin-profile-posts` (No Cookies, `$5/1k` = 1,000 posts/mo free) via same Apify API | `$0.00/mo` inside `$5` credit (1,000 posts/mo) | High fidelity, no cookies; slightly higher per-post cost than `harvestapi` | `0 MiB` | **FALLBACK ADAPTER** |
| **Option C (Rejected)** | Direct HTTP / Playwright scraping from GitHub Actions | Free | **BROKEN** — LinkedIn returns **HTTP 999** to datacenter IPs and truncates guest activity feeds without paid residential proxies | `0 MiB` | **DISQUALIFIED** |
| **Option D (Rejected)** | Local Brave/Playwright scraping on Bharat's laptop | Free | Risks Bharat's personal LinkedIn account + violates 100% cloud & 8 GB RAM (`D-110`) invariants | High RAM + UI/browser footprint | **DISQUALIFIED** |

### Why Option A Wins Decisively
- **Permanent `$0` Cost with Math to Spare:** At `$0.002/post`, `$5.00/mo` buys **2,500 posts/month free**. With incremental watermark syncing (`postedLimitDate` = each expert's latest stored post timestamp), 2 seed experts (~30–60 posts/mo) cost **`~$0.10/mo`**, and scaling to 10–30 active B2B/GTM experts (~150–450 posts/mo) costs **`<$0.90/mo`** — leaving >80% free headroom every month.
- **Hard Spend Cap:** Apify's free tier requires **no credit card** and enforces a hard `$5.00` monthly ceiling (never surprise-bills).
- **Mirrors Proven `cloud-x-feed` Pipeline:** Reuses our exact battle-tested `origin/cloud-x-feed` orphan branch + local `ti-core.exe sync-cloud` architecture — zero new local daemons, zero new Windows tasks required!

---

## 3. Detailed Architecture

### 3.1. Cloud Collector — `.github/workflows/linkedin-cloud-collector.yml` + `scripts/linkedin_cloud_collector.py`

#### Schedule & Inputs
- **Schedule:** Every **6 hours** (`cron: '17 */6 * * *'`) + manual `workflow_dispatch` (and optional on-demand trigger when a new expert is added).
- **Watchlist Source of Truth:** Reads `linkedin_watchlist.json` from `origin/cloud-x-feed` (falling back to `config/linkedin_watchlist.json` on `master`, pre-seeded with `nick-abraham` and `outboundphd`).
- **Watermark State:** Reads prior `linkedin_feed.json` from `origin/cloud-x-feed` to compute each expert's `last_post_ts` watermark so only **new** posts (plus a small 24h overlap window for edits/late indexing, deduplicated by URN/post ID) are requested via `postedLimitDate`.
- **Initial Backfill Cap:** On an expert's very first run (no prior watermark), cap initial pull (e.g., last 30–50 posts or 90 days) so adding 10 experts at once never burns the monthly free credit in a single run.

#### Apify Actor Execution & Pluggable Fallback
- Calls Apify REST API using repository secret **`APIFY_TOKEN`**:
  - **Primary Actor:** `harvestapi/linkedin-profile-posts` (No Cookies, `$0.002/post`).
  - **Fallback Actor:** `apimaestro/linkedin-profile-posts` (No Cookies, `$5/1k`) if primary actor returns an API/schema error or empty payload on a known-active profile.
- **Normalized Output (`linkedin_feed.json` on `origin/cloud-x-feed`):**
  - Top-level telemetry: `generated_at`, `collector_status` (`ok` / `degraded_partial` / `error`), `actor_used`, `experts_polled`, `posts_fetched`, `estimated_monthly_cost_usd`, `errors: [...]` (honest per-expert errors, never silently swallowed).
  - Per-post normalized record: `post_id` (canonical LinkedIn URN), `expert_slug`, `author_name`, `post_url`, `text` (full untruncated body), `posted_at`, `posted_ts`, `is_repost`, `repost_author`, `likes`, `comments`, `reposts`, and `media: [{ media_index, media_type, remote_url, alt_text }]` covering **every image/slide** in multi-image & carousel posts.
- Commits `linkedin_feed.json` (preserving `feed.json` and `watchlist.json`) to orphan branch **`origin/cloud-x-feed`** — never dirtying `master`.

---

### 3.2. Local Core Ingest, Media Download & Vision LLM (`go/internal/sqlite/`, `go/internal/httpapi/`, `go/internal/llm/`)

#### SQLite Schema (Idempotent Migrations)
```sql
CREATE TABLE IF NOT EXISTS linkedin_experts (
  slug           TEXT PRIMARY KEY,
  profile_url    TEXT NOT NULL,
  display_name   TEXT NOT NULL DEFAULT '',
  headline       TEXT NOT NULL DEFAULT '',
  enabled        INTEGER NOT NULL DEFAULT 1,
  last_synced_at TEXT,
  last_post_ts   INTEGER NOT NULL DEFAULT 0,
  last_error     TEXT NOT NULL DEFAULT '',
  post_count     INTEGER NOT NULL DEFAULT 0,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS linkedin_posts (
  id             TEXT PRIMARY KEY,          -- canonical LinkedIn URN / activity ID
  expert_slug    TEXT NOT NULL,
  author_name    TEXT NOT NULL DEFAULT '',
  text           TEXT NOT NULL,             -- full untruncated post body
  post_url       TEXT NOT NULL,
  posted_at      TEXT NOT NULL,
  posted_ts      INTEGER NOT NULL DEFAULT 0,
  is_repost      INTEGER NOT NULL DEFAULT 0,
  repost_author  TEXT NOT NULL DEFAULT '',
  likes          INTEGER NOT NULL DEFAULT 0,
  comments       INTEGER NOT NULL DEFAULT 0,
  reposts        INTEGER NOT NULL DEFAULT 0,
  ai_summary     TEXT NOT NULL DEFAULT '',
  ai_class       TEXT NOT NULL DEFAULT '',
  content_hash   TEXT NOT NULL DEFAULT '',
  ingested_at    TEXT NOT NULL,
  FOREIGN KEY (expert_slug) REFERENCES linkedin_experts(slug)
);

CREATE TABLE IF NOT EXISTS linkedin_media (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id        TEXT NOT NULL,
  media_index    INTEGER NOT NULL,          -- 0..N-1 preserving exact carousel/multi-image order
  media_type     TEXT NOT NULL DEFAULT 'image', -- image | carousel_slide | document | video_thumb
  remote_url     TEXT NOT NULL,
  local_path     TEXT NOT NULL DEFAULT '',  -- data/media/linkedin/<post_id>_<idx>.<ext>
  sha256         TEXT NOT NULL DEFAULT '',
  vision_summary TEXT NOT NULL DEFAULT '',
  vision_status  TEXT NOT NULL DEFAULT 'pending', -- pending | done | failed | skipped
  attempts       INTEGER NOT NULL DEFAULT 0,
  retry_after    TEXT,
  created_at     TEXT NOT NULL,
  UNIQUE(post_id, media_index),
  FOREIGN KEY (post_id) REFERENCES linkedin_posts(id)
);
```
- **FTS5 + Vector Indexing:**
  - `linkedin_posts_fts` (BM25 full-text search on `text`, `ai_summary`, `author_name`, `expert_slug`).
  - `linkedin_media_fts` (BM25 full-text search on `vision_summary`).
  - `chunk_meta` + `extra_vecs` embeddings for every LinkedIn post and Vision summary so semantic recall matches X and YouTube quality.

#### Zero-Extra-RAM Local Sync Pipeline
- **`ti-core.exe sync-cloud`** (already executed every 30m via zero-window `\TweetIntelCloudSync`):
  1. Fetches `linkedin_feed.json` from `origin/cloud-x-feed` alongside X `feed.json`.
  2. Upserts `linkedin_posts` (deduped by `id` / `content_hash`) and registers **every** image/slide in `linkedin_media` (`media_index = 0..N-1`).
  3. Updates `linkedin_experts` (`last_synced_at`, `last_post_ts`, `post_count`, `last_error`) and logs any cloud collector failures to SQLite `errors` (`LINKEDIN_CLOUD_SYNC_FAILED`, `D-104`).
- **`ti-core.exe sync-media` + `drain-media`:**
  - Downloads pending `linkedin_media` images locally into `data/media/linkedin/` (served over loopback via `GET /v1/media/linkedin/{filename}`).
  - Runs **Vision LLM ONLY** (`D-114`, zero OCR, CLI concurrency=`1` per `D-125`, persistent 429 cooldown) to extract charts, carousels, frameworks, and screenshots into `vision_summary` + `linkedin_media_fts` + `extra_vecs`.
- **`ti-core.exe drain-llm` + `backfill-vectors`:**
  - Generates `ai_summary` / `ai_class` and vector embeddings for new LinkedIn posts automatically.

---

### 3.3. Localhost Dashboard UI (`D-130`) — Dedicated LinkedIn Tab (`extension/src/ui/components/LinkedInTab.tsx`)

Matches YouTube's `ChannelsTab.tsx` UX for zero learning curve and "quiet correctness":
1. **Navigation:** New **LinkedIn** tab in `extension/src/ui/app.tsx` alongside Overview / Channels (YouTube) / Library / Errors / Diagnostics / Settings.
2. **Add Expert Input:**
   - Paste any LinkedIn profile URL (e.g., `https://www.linkedin.com/in/nick-abraham/` or `linkedin.com/in/outboundphd?utm_source=...`).
   - Strict client + server normalization: strips query params/fragments, lowercases slug, canonicalizes to `https://www.linkedin.com/in/<slug>/`, validates `/in/<slug>` format, rejects invalid URLs with clear inline message.
3. **Tracked Experts Table / Cards:**
   - Displays each expert's name/slug, clickable LinkedIn profile link, enabled/disabled toggle, **Sync Status** badge (`OK` / `Syncing` / `Error`), **Post Count**, **Media Count**, **Last Synced** relative timestamp, and inline per-expert error reason if degraded.
   - Actions: **Enable/Disable**, **Delete** (preserving historical archived posts by default, mirroring X/YouTube non-destructive policy), and **"Sync Watchlist to Cloud"** status indicator.
4. **Automatic Cloud Watchlist Propagation:**
   - Local HTTP API: `GET /v1/linkedin/experts`, `POST /v1/linkedin/experts`, `PATCH /v1/linkedin/experts/{slug}`, `DELETE /v1/linkedin/experts/{slug}`, `GET /v1/linkedin/status`.
   - Whenever Bharat adds, toggles, or removes an expert, `ti-core.exe` updates SQLite `linkedin_experts` + `data/linkedin_watchlist.json` and spawns windowless `scripts/sync_watchlist_cloud.ps1` (parameterized for `linkedin_watchlist.json`, explicit refspec fetch + `origin/$Branch` diffing) to publish `origin/cloud-x-feed:linkedin_watchlist.json` — **zero prompts, zero commits on `master`**.

---

### 3.4. Unified MCP Integration (`go/internal/mcp/`)

LinkedIn becomes a first-class citizen across Bharat's intelligence layer (`D-059`) so agents synthesize **X + YouTube + LinkedIn** together:
- **Addressable Ref Format:** `linkedin:<post_id>` (plus `linkedin_media:<post_id>#<media_index>`).
- **`search`:** Accepts `source="linkedin"` or includes LinkedIn in cross-platform search by default, blending BM25 (`linkedin_posts_fts` + `linkedin_media_fts`) + `extra_vecs` semantic scores with cross-platform diversity caps.
- **`daily_brief` & `weekly_pulse`:** Includes high-signal LinkedIn posts and cross-platform convergence (when an expert discusses the same GTM topic on both X/YouTube and LinkedIn).
- **`expert_dossier`:** Unifies an expert's X handle, YouTube channel, and LinkedIn profile (via `AuthorAliasesEditor.tsx` alias mapping) into one cross-platform dossier!
- **`campaign_diagnose`:** Pulls LinkedIn outbound/GTM playbooks and multi-image carousel teardowns alongside X and YouTube evidence under the same strict token budget.
- **`pull` / `read_source` / `read_media`:** Returns full untruncated LinkedIn post text, engagement stats, carousel Vision summaries, and **native MCP `image` blocks** for every image/slide in multi-image posts.

---

## 4. One-Time Setup Status — COMPLETED & LIVE-PROVEN (2026-12-18)

All setup steps are **CLOSED**:
1. **Apify Free Account Verified Live:** `bharat.yadav.10feb` (`$5.00/mo` free usage, HTTP 200).
2. **API Token Created & Configured:** Token `t3-tweet-intelligence-ci` (`apify_api_po...`, 46 chars) saved as repository secret **`APIFY_TOKEN`** on `BharatOk/tweet-intelligence` (`2026-12-18T14:42:14Z`).
3. **Live Cloud Run Verified Green:** `workflow_dispatch` of `.github/workflows/linkedin-cloud-collector.yml` — **Run `50318656647`** (`completed` / **`success`**), publishing `linkedin_feed.json` and `linkedin_watchlist.json` to `origin/cloud-x-feed`.

---

## 5. Edge Cases & Mitigations

| Edge Case | Mitigation |
|---|---|
| **Multi-image / PDF carousel post (5–15 slides)** | Store one `linkedin_media` row per slide (`media_index = 0..N-1`); download all slides; run Vision LLM sequentially (`D-125` concurrency=`1`) and merge slide insights cleanly in `read_media` / `pull`. |
| **Apify free `$5/mo` credit approaches ceiling** | Collector tracks `estimated_monthly_cost_usd` in `linkedin_feed.json`, enforces per-run `maxPostsPerExpert` safety cap, and emits `LINKEDIN_BUDGET_WARNING` at 80% (`$4.00`) without ever incurring charges. |
| **`harvestapi/linkedin-profile-posts` schema change or downtime** | Automatic fallback to `apimaestro/linkedin-profile-posts` adapter + honest `collector_status=degraded_partial` + SQLite `errors` surfacing (`D-104`). |
| **Expert changes LinkedIn slug or profile is private** | Per-expert `last_error` captured and surfaced in `LinkedInTab.tsx` + `ErrorsView.tsx` without blocking healthy experts in the same batch. |
| **Duplicate posts across 24h overlap window** | Idempotent upsert on canonical LinkedIn URN `id` + `content_hash`; updates engagement counts (`likes`/`comments`/`reposts`) without duplicating rows or re-running Vision LLM on already-analyzed media. |
| **Zero local RAM bloat (`D-110`)** | 100% of scraping happens in GitHub Actions + Apify cloud; local `ti-core.exe sync-cloud` runs in seconds and exits back to `0.0 MiB` after 60s idle. |

---

## 6. Phased Implementation Plan

1. **Phase 1 — Cloud Collector & Seed Watchlist:** Add `config/linkedin_watchlist.json` (seeded with `nick-abraham` and `outboundphd`), `scripts/linkedin_cloud_collector.py` (`harvestapi` primary + `apimaestro` fallback + `postedLimitDate` watermark), and `.github/workflows/linkedin-cloud-collector.yml` (6h + `workflow_dispatch` → `origin/cloud-x-feed:linkedin_feed.json`).
2. **Phase 2 — Core SQLite Schema, Cloud Sync & Media Vision (Go):** Add `linkedin_experts`, `linkedin_posts`, `linkedin_media`, FTS5 + `extra_vecs` migrations; extend `sync-cloud`, `sync-media`, `drain-media` (Vision LLM-only, `D-114`/`D-125`), `drain-llm`, and `/v1/linkedin/*` + `/v1/media/linkedin/{filename}` endpoints + Go unit tests.
3. **Phase 3 — Localhost Dashboard UI (`D-130`) (`LinkedInTab.tsx`):** Build dedicated LinkedIn tab matching `ChannelsTab.tsx`, wire URL normalization + CRUD + cloud watchlist sync (`sync_watchlist_cloud.ps1`), add `ErrorsView.tsx` `LinkedIn` filter, and add Vitest tests.
4. **Phase 4 — Unified MCP Intelligence:** Integrate `linkedin:<id>` into `search`, `daily_brief`, `expert_dossier`, `weekly_pulse`, `campaign_diagnose`, `pull`, `read_source`, and `read_media` (native MCP `image` blocks) + MCP unit tests.
5. **Phase 5 — Live Empirical Proof (`D-126`/`D-127`, Work Area `J`):** Live-run `.github/workflows/linkedin-cloud-collector.yml` on `nick-abraham` and `outboundphd`, sync locally, verify multi-image Vision LLM + MCP synthesis + UI tab live on Bharat's Windows 11 machine.

---

## 7. Empirical Verification Plan & >= 9.9/10 Done Criteria (Work Area `J`, `D-127`)

An honest **`>= 9.9 / 10`** (across ALL auditors — both Neon independent adversarial self-audit AND Gemini 4 Helium (`xhigh`) `max` — for 2 consecutive rounds per updated `D-127`) requires live proof of ALL of the following:
- [x] `.github/workflows/linkedin-cloud-collector.yml` completes green in GitHub Actions with **zero LinkedIn cookies/login**, publishing valid `linkedin_feed.json` and `linkedin_watchlist.json` on `origin/cloud-x-feed` within the `$5/mo` free tier — **LIVE-PROVEN 2026-12-18: Apify Free `bharat.yadav.10feb` + `APIFY_TOKEN` (`t3-tweet-intelligence-ci`, `14:42:14Z`); `workflow_dispatch` Run `50318656647` (`completed` / `success`)**.
- [x] Every captured post contains **100% full untruncated text** (verified against live LinkedIn posts — zero `...see more` clipping) and **ALL images** of multi-image/carousel posts are downloaded to `data/media/linkedin/` with exact `media_index` ordering.
- [x] `drain-media` processes LinkedIn images via **Vision LLM ONLY** (`D-114`, `0` OCR, `D-125` concurrency=`1`) and populates `linkedin_media_fts` + `extra_vecs`.
- [x] Adding a new LinkedIn profile URL in the Localhost Dashboard UI (`D-130`) **LinkedIn tab** persists to SQLite, displays live status/counts, and propagates to `origin/cloud-x-feed:linkedin_watchlist.json` windowlessly without dirtying `master`.
- [x] MCP `search`, `expert_dossier`, `campaign_diagnose`, `weekly_pulse`, `daily_brief`, `pull`, and `read_media` return LinkedIn posts and native MCP `image` blocks seamlessly alongside X and YouTube over `POST http://127.0.0.1:3011/mcp`.
- [x] `ti-core.exe` returns to **`0.0 MiB RAM / 0.0% CPU`** after 60s idle, `ti-bridge.exe` stays `< 10 MiB`, and all Go + Vitest + pytest suites pass 100%.

---

## 8. Version History

| Version | Date | Summary |
|---|---|---|
| `v1.0` | `2026-12-18` | Initial comprehensive architecture plan for Feature #2: LinkedIn Full Untruncated Posts + Multi-Image Scraping (`D-129`, Work Area `J`). |
| `v1.1` | `2026-12-18` | **Live-Proven Closure (20:25 IST):** Apify Free account verified live (`bharat.yadav.10feb`, `$5/mo`, HTTP 200), token `t3-tweet-intelligence-ci` (`apify_api_po...`, 46 chars) saved as `APIFY_TOKEN` (`14:42:14Z`); live `workflow_dispatch` **Run `50318656647`** (`completed` / **`success`**), publishing `linkedin_feed.json` & `linkedin_watchlist.json` to `cloud-x-feed`; updated `D-127` criteria to `>= 9.9/10` × 2 consecutive rounds. |
| `v1.2` | `2026-12-19` | **Loop 25 (`9.0/10`) + Wave 98A closures (`5bc8181f`):** `linkedin_media_fts` FTS5 index live (**30 rows**, backfilled), `linkedin_media.error` column live, `list_experts` bidirectional `also on LinkedIn` annotations (`@NickAbraham12` -> `nick-abraham`, `@ENowoslawski` -> `outboundphd`); `pull(linkedin, include_images=true)` = `imgs=2` and `narrow(linkedin)` hydrated (no `(indexed in extra_vecs)`). |
| `v1.3` | `2026-12-19` | **Loop 26 (`9.3/10`, code `9.4/10`) + Wave 99A (`0a89faee`):** `opencode.ps1 mcp list` -> `✓ tweet-intelligence connected` from repo root and `%USERPROFILE%`; `.claude.json` & `.gemini/settings.json` registered; restore rehearsal 7/7 exact (`linkedin_posts 50`, `linkedin_media 30`, `linkedin_media_fts 30`); Bridge WS `4.77 MiB`. |
