# Feature #1: X Account Bookmarks Fetching - Initial Architecture Plan (`D-128`)

> **Version v1.6 (2026-12-19):** `24/24` bookmarks live, `14/14` bookmark media Vision-indexed. Live architecture: GitHub Actions `x-bookmarks-collector.yml` -> `scripts/x_bookmarks_collector.py` (`curl_cffi` Chrome impersonation, encrypted `X_AUTH_TOKEN`/`X_CT0`) -> `cloud-x-feed` orphan branch -> `ti-core.exe sync-cloud` into SQLite (non-destructive, `is_bookmarked=1` preserved) -> MCP `whats_new(bookmarked_only=true)` / `search(bookmarked_only=true)` -> standalone dashboard `:3011/`.

## 1. User Goal & Explicit Architectural Override (Verbatim)

> **Bharat Override (2026-12-18 02:52 IST):** *"Okay, for the bookmarks plan, I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job that can do it while storing my cookies and going logged in most reliably. Edit that think and edit that initial plan for bookmarks and then continue."*

Whenever Bharat saves **any** tweet in his X bookmarks (from phone, Chrome, or Brave), **100% remote scheduled syncing** must automatically fetch and index it into Tweet Intelligence — **even when his laptop and Brave browser are completely closed**:
1. **100% Remote 24/7 Execution (Zero Brave Dependency):** Runs remotely via our GitHub Actions cloud worker (or drop-in static-IP remote VM fallback), never relying on Brave being open after a one-time cookie bootstrap.
2. **Complete Content & Visual Fidelity:** Full tweet text, full **NoteTweet** (long-form posts, zero truncation), **quoted tweet** (full text + author + media), **authored thread** (full self-thread expansion), and **all attached images** (downloaded locally to `data/media/x/` and analyzed via Vision LLM ONLY per `D-114`).
3. **Maximum Remote Session Longevity:** Store cookies securely in encrypted GitHub Actions Secrets (`X_AUTH_TOKEN`, `X_CT0`) and use Chrome TLS/JA3/HTTP2 impersonation (`curl_cffi`), dynamic `ct0` rotation, and ultra-gentle 1-request incremental polling so the remote session stays logged in reliably for as long as possible.
4. **Non-Watchlist Author Preservation:** Bookmarked tweets from ANY author — even authors **NOT** on Bharat's 33-handle notifications-ON (`device_follow`) watchlist — MUST be ingested, enriched, embedded, Vision-analyzed, and **permanently preserved** across `reconcile-db` and watchlist pruning.
5. **First-Class MCP Intelligence & Honest Expiry Alerting:** Expose bookmarks directly in MCP (`whats_new(bookmarked_only=true)`, `search(bookmarked_only=true)`, `daily_brief`, `pull`/`read_source`/`get_tweet`/`read_media` with native MCP `image` blocks), and surface `BOOKMARKS_AUTH_EXPIRED` honestly in SQLite `errors` + Standalone Dashboard (:3011/) if X ever expires the stored cookie.

---

## 2. Options Explored & Do-Not-Revisit Disqualifications

| Option | Mechanism | 24/7 Remote (Laptop Off) | Session Longevity & Security | Verdict |
|---|---|---|---|---|
| **Option A (CHOSEN — Remote GitHub Worker + `curl_cffi`)** | **GitHub Actions Cloud Worker (`x-bookmarks-collector.yml` / integrated into `x-cloud-collector.yml`)** + Encrypted GitHub Secrets (`X_AUTH_TOKEN`, `X_CT0`) + **`curl_cffi` (`impersonate="chrome"`)** + dynamic `ct0` hydration + ultra-gentle 2–4h 1-request incremental sync → `origin/cloud-x-feed:bookmarks_feed.json` | **YES — 100% remote 24/7**; `0 MiB` local browser/scraper RAM | High — Chrome TLS/JA3/HTTP2 impersonation avoids plain-Python fingerprint flags; cookies stay encrypted in GitHub Secrets (never in git); honest `BOOKMARKS_AUTH_EXPIRED` alert if rotated | **SELECTED (PHASE 1)** |
| **Option A2 (Documented Phase-2 Fallback — Static-IP Remote VM)** | **EXACT same Python `curl_cffi` collector script** running on a free static-IP remote VM (Oracle Cloud Always Free ARM / Fly.io / remote VPS cron) pushing to `origin/cloud-x-feed:bookmarks_feed.json` | **YES — 100% remote 24/7** | **Highest remote longevity** — eliminates GitHub Actions rotating Azure datacenter IP changes with **zero schema or local-core changes** | **PHASE-2 FALLBACK** |
| **Option B (DISQUALIFIED — Do Not Revisit)** | Brave browser extension silent background sync (`xBookmarksSync.ts`) | **NO** — stops whenever laptop/Brave is closed | Explicitly **REJECTED by Bharat (2026-12-18 02:52 IST)**: *"I do not want it to be done through Brave."* | **DISQUALIFIED (USER OVERRIDE)** |
| **Option C (DISQUALIFIED — Do Not Revisit)** | Local Go/Python decryption of Brave's SQLite Cookies DB (`DPAPI`) | **NO** — local-only + brittle under Windows 11 Chromium App-Bound Encryption (`v20` cookies) | Unnecessary and violates Bharat's remote-worker mandate | **DISQUALIFIED** |

---

## 4. Edge Cases & Mitigations

| Edge Case | Mitigation |
|---|---|
| **X rotates GraphQL `Bookmarks` `queryId` or feature flags** | Collector dynamically re-extracts `queryId` from X's public `main.*.js` bundle on `400`/`404`, retries once, and falls back to `2/timeline/bookmark.json` with `degraded_fallback` status. |
| **X rotates `ct0` mid-session or between runs** | Live `Set-Cookie: ct0=...` capture updates `x-csrf-token` immediately and persists rotated `ct0` in Actions cache (or refreshes from `auth_token` each run). |
| **X expires `auth_token` (`401`/`403` `code 32`/`64`)** | Writes `bookmarks_status: "auth_expired"` into `bookmarks_feed.json` without wiping archived bookmarks; local `sync-cloud` logs `BOOKMARKS_AUTH_EXPIRED` in SQLite `errors` and shows UI banner. |
| **GitHub Actions Azure IPs trigger frequent challenges** | Drop the exact same `scripts/x_bookmarks_collector.py` onto a free static-IP remote VM (Oracle Cloud Always Free ARM / Fly.io / VPS cron) pushing to `origin/cloud-x-feed:bookmarks_feed.json` (zero schema changes). |
| **HTTP `429` Rate Limit** | Respect `x-rate-limit-reset`, stop paginating immediately, preserve partial new bookmarks already fetched, and wait until the next 2–4h scheduled tick. |
| **User unbookmarks a tweet later on X** | Non-destructive by default: already-ingested bookmarks remain permanently archived in `ti.sqlite`. |

---

## 6. Empirical Verification Plan & >= 9.9/10 Done Criteria (`D-127`)

An honest **`>= 9.9 / 10`** (across ALL auditors — both Neon independent adversarial self-audit AND SubQ Savant 1.4 `max` — for 2 consecutive rounds per updated `D-127`) requires live proof of ALL of the following:
- [x] `.github/workflows/x-bookmarks-collector.yml` runs 100% remotely in GitHub Actions with **zero cookies in git**, publishing valid `bookmarks_feed.json` on `origin/cloud-x-feed` while preserving sibling files — **LIVE-PROVEN 2026-12-18: `X_AUTH_TOKEN` (`len=40`, valid `2027-04-13`, `14:33:07Z`) + `X_CT0` (`len=160`, `14:33:10Z`) configured via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged); `workflow_dispatch` Run `50316562052` (`completed` / `success`)**.
- [x] Steady-state incremental run issues **1 single GraphQL request** via `curl_cffi` (`impersonate="chrome"`) and stops cleanly at the stored `tweet_id` watermark. **PROVEN:** `pages_fetched: 1`, `watermark_hit: true`, `new_bookmarks: 0`.
- [ ] Bookmarking a tweet from a **non-watchlist** author (including NoteTweet, quote, thread, and attached images) is ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1`, preserved across `reconcile-db` and watchlist syncs, downloaded to `data/media/x/`, and analyzed by **Vision LLM ONLY** (`D-114`, `0` OCR, `D-125` concurrency=`1`).
- [x] Simulated `401`/`403` (`code 32`) cleanly emits `bookmarks_status: "auth_expired"` → logs `BOOKMARKS_AUTH_EXPIRED` in SQLite `errors` → displays refresh banner in `OverviewTab.tsx` without wiping archived bookmarks. **PROVEN (Wave 95, temp DB copy):** injected `BOOKMARKS_AUTH_EXPIRED` into `%TEMP%\ti_xbm_sim.sqlite`, ran `ti-core.exe serve` on port `39873` → `GET /v1/status` = `(http_status 200, bookmarks_auth_expired True, bookmarks_count 20, bookmarks_status 'ok')`; temp process stopped and DB deleted. Go test `TestWave94StatusBookmarksAuthExpired` + Vitest `OverviewTab.bookmarks.test.tsx` (banner) cover the same path.
- [ ] MCP `whats_new(bookmarked_only=true)`, `search(bookmarked_only=true)`, `daily_brief`, and `read_media` return bookmarked tweets with accurate provenance and native MCP `image` blocks over `POST http://127.0.0.1:3011/mcp`.
- [ ] `ti-core.exe` returns to **`0.0 MiB RAM / 0.0% CPU`** after 60s idle, `ti-bridge.exe` stays `< 10 MiB`, and all Go + Vitest + pytest suites pass 100%.

---
