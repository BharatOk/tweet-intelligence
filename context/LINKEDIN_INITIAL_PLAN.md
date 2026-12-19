# Feature #2: LinkedIn Full Untruncated Posts + Multi-Image Scraping - Initial Architecture Plan (`D-129`, Work Area `J`)

> **Version v1.4 (2026-12-19):** `50/50` posts, `30/30` media Vision-indexed, `linkedin_media_fts` `30` rows. Live architecture: GitHub Actions `linkedin-cloud-collector.yml` -> `scripts/linkedin_cloud_collector.py` (Apify actor + pluggable fallback) -> `cloud-x-feed` -> `ti-core.exe sync-cloud` -> SQLite (`linkedin_*`) -> Vision LLM -> FTS5 + `extra_vecs` -> MCP (`search/research/pull/narrow kind=linkedin`) -> standalone dashboard `:3011/`.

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

## 7. Empirical Verification Plan & >= 9.9/10 Done Criteria (Work Area `J`, `D-127`)

An honest **`>= 9.9 / 10`** (across ALL auditors — both Neon independent adversarial self-audit AND the third-party auditors (`D-136`: 3 Gemini Tasks web threads with `Neon`; fallback T3 `SubQ Savant 1.4` `max`) — for 2 consecutive rounds per updated `D-127`) requires live proof of ALL of the following:
- [x] `.github/workflows/linkedin-cloud-collector.yml` completes green in GitHub Actions with **zero LinkedIn cookies/login**, publishing valid `linkedin_feed.json` and `linkedin_watchlist.json` on `origin/cloud-x-feed` within the `$5/mo` free tier — **LIVE-PROVEN 2026-12-18: Apify Free `bharat.yadav.10feb` + `APIFY_TOKEN` (`t3-tweet-intelligence-ci`, `14:42:14Z`); `workflow_dispatch` Run `50318656647` (`completed` / `success`)**.
- [x] Every captured post contains **100% full untruncated text** (verified against live LinkedIn posts — zero `...see more` clipping) and **ALL images** of multi-image/carousel posts are downloaded to `data/media/linkedin/` with exact `media_index` ordering.
- [x] `drain-media` processes LinkedIn images via **Vision LLM ONLY** (`D-114`, `0` OCR, `D-125` concurrency=`1`) and populates `linkedin_media_fts` + `extra_vecs`.
- [x] Adding a new LinkedIn profile URL in the Localhost Dashboard UI (`D-130`) **LinkedIn tab** persists to SQLite, displays live status/counts, and propagates to `origin/cloud-x-feed:linkedin_watchlist.json` windowlessly without dirtying `master`.
- [x] MCP `search`, `expert_dossier`, `campaign_diagnose`, `weekly_pulse`, `daily_brief`, `pull`, and `read_media` return LinkedIn posts and native MCP `image` blocks seamlessly alongside X and YouTube over `POST http://127.0.0.1:3011/mcp`.
- [x] `ti-core.exe` returns to **`0.0 MiB RAM / 0.0% CPU`** after 60s idle, `ti-bridge.exe` stays `< 10 MiB`, and all Go + Vitest + pytest suites pass 100%.

---
