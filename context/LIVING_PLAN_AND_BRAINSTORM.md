# Tweet Intelligence - Living Plan, Brainstorm & Architecture Memory

> **Updated 2026-12-19 (Wave 101B):** `D-134` repo/context purge, `D-135` lean auditor context, `D-136` auditor routing (3 Gemini Tasks threads with `Neon`; T3 `SubQ Savant 1.4 max` fallback).

## 1. Intent Compass — What "30–40× Better / Impressive" Means to Bharat

- **True North (`D-059`)**: The local MCP server (`bin/ti-mcp.exe`) is Bharat's desktop agents' GTM intelligence layer for Shark Outreach and daily work. The ultimate bar is **"Does this replace me opening X?"**
- **How Bharat's Agents Actually Use It**: Manifest-first, budget-aware research (`search` / `research` → `pull` / `narrow` → `read_source` / `related_content` → `read_media`), zero context pollution, 100% traceability to real stored tweets, full threads, full X Articles, attached X images (Vision LLM-only per D-114 + native image blocks), and timestamped YouTube Topic Boxes.
- **Tacit Needs Beneath the Asks**:
  - **Zero Maintenance**: Never require Bharat to remember to open X, click "Run now", clean up errors, or patch fragile DOM scrapers. Capture must happen 24/7 even when his laptop is closed.
  - **Signal Purity (`device_follow` ONLY)**: Bharat follows many accounts on X, but ONLY wants posts from people he explicitly turned **X notifications ON for (`device_follow`)** — untruncated (`note_tweet`, full self-reply threads, full quoted parents, full X Articles, attached images, expanded URLs), with zero noise from non-notification follows and zero drift when he toggles notifications ON/OFF.
  - **Zero Machine Drag (8 GB Laptop, ~80% Constantly Occupied)**: Absolute **`0.0 MiB RAM / 0.0% CPU`** at idle on `ti-core.exe`, **`< 50 MiB`** WorkingSet & PrivateMemory active across every operation, zero Brave tab leaks (`popup_tabs_after=0`, `x.com/home` untouched), zero slowdown.
  - **Empirical Honesty Over Code Tests (`Prompt 9`)**: Unit tests prove nothing to Bharat on their own. Every feature and fix must be proven live against `data/ti.sqlite`, live HTTP `:3010`, live `bin/ti-mcp.exe`, live Brave Profile 5 dashboard, and the live 24/7 Cloudflare → GitHub Actions pipeline.
- **Behavioral & Ownership Directives**:
  - Gemini is **sole manager of all context documents** and **primary manager of the codebase** (edits/commits in VM + GitHub MCP push), using T3 Code (`opencode/muse-ember-1.1-free` `variant: "max"`, NEVER Hydrogen/Antigravity quota) for Windows 11 builds and empirical live verification.
  - Never stop to ask permission; never stop while gaps or today's dashboard errors remain; always run the Mandatory Adversarial Open-Loop Audit before claiming completion.

---

## 3. Living 30–40× Experience Brainstorm & Feature Incubator

Ideas proactively generated from deep reads of Bharat's context docs, `PRODUCT-INTENT-MCP.md`, `BHARAT-ASKS-PACKET.md`, and `considerations.md` — tracked in place as they evolve, ship, or get deferred:

| # | Feature / Upgrade | Status | Why It Multiplies Bharat's Experience |
| :--- | :--- | :--- | :--- |
| **1** | **X Media & Vision Intelligence (Work Area I)** | `verified` (Waves 28–69; 14 `pending_vision`) | Downloads every attached X image to `data/media/x/`, runs Vision LLM ONLY (zero OCR per D-114) with Wave 58 smart queue (hard-excludes `ad`/`story`, 6-tier priority, `MediaStats` 1:1 parity), indexes into `tweet_media_fts` + `fts` + `extra_vecs`, serves `/v1/media/x/{filename}` (`ETag`/`304`), and delivers Vision summaries + native MCP `type: "image"` blocks + quoted-tweet fallback on `pull`, `read_source`, `get_tweet`, `read_media`, and inline `↳ Visual:` in `research`. |
| **2** | **Self-Healing `device_follow`-Only 24/7 X Capture** | `verified` (Waves 20–25) | Unpolluted `timelineIds`-only watchlist + `scripts/sync_watchlist_cloud.ps1` → `origin/master` + Cloudflare Worker `ti-x-cloud-cron` (`*/15` off-peak) + quoted X Articles + `t.co` URL expansion + Go `enrich-incomplete` pass. Permanently durable without touching DOM scrapers or risking personal cookies in the cloud. |
| **3** | **Native Go Zero-Idle (`0.0 MiB`) / `< 50 MiB` Active Engine** | `verified` (Waves 9–24) | Replaced ~354 MiB WS / 1,350 MiB Private Python/DuckDB daemon with zero-CGo Go + official `sqlite3.dll` + IVF16 + pure-Go INT8 MiniLM + pure-TCP `httplite.go` (eliminating 32.96 MiB FIPS `.data` BSS). `ti-core.exe` auto-exits to `0.0 MiB / 0.0%` after 60s idle. |
| **4** | **Author+Query Hybrid Search & Cross-Platform Author Unification (`OF-185`)** | `verified` (Waves 24–27) | Fixed `extra_vecs.author_id` sync + `search_tweets` combined `author+query` + `youtube:<cid>` alias resolution so querying a creator returns both their X posts and YouTube transcripts seamlessly. |
| **5** | **One-Click & Daily Verified `VACUUM INTO` Backups (Area F)** | `verified` (Wave 24) | Atomic `VACUUM INTO` + `PRAGMA integrity_check=ok` + `last_verified_backup.json` + keep-7 pruning + disk guardrail + `\TweetIntelDailyBackup` (03:30 daily). |
| **6** | **Structured Executive GTM Daily Brief (`/v1/brief` + MCP `daily_brief`)** | `verified` (Waves 33–69; parked per `D-059`) | v1 shipped real structured `counts` + `sections`. v2 opportunity: group last 24h/72h/7d by GTM signal category (Cold Email / Outbound, Frameworks, AI & Tools, X Articles, New YouTube Videos with Topic Box counts) + media highlights for a 30-second morning briefing. |
| **7** | **MCP `weekly_pulse` / `trending_topics` Weekly Pulse** | `verified` (Waves 31–69, live in 32-tool `tools/list`) | Let desktop agents ask "what are my curated experts talking about this week?" in one zero-pollution tool call instead of running 5 exploratory searches. |
| **8** | **Dashboard Overview Zero-Placeholder Telemetry & Media Gallery** | `verified` (Waves 28–58) | Populated real `last_complete_at`, `last_attempt_at`, `next_due_time`, and `media` stats in `/v1/status`; ordered `/v1/errors` newest actionable first; next UI polish: surface attached image thumbnails directly inside Library tweet cards via `/v1/media/x/{filename}`. |
| **9** | **FTS5 Indexed Deletes & Single-Transaction Bulk Ingest** | `verified` (Waves 27–34) | Eliminates 12.5-min `sync-cloud` CPU spin by replacing full-scan `DELETE FROM fts WHERE kind=? AND ext_id=?` with `rowid IN (SELECT rowid FROM fts WHERE ext_id MATCH ? ...)`. |
| **10** | **Zero-Flash Cold-Wake Skeletons & Real Coverage Telemetry** | `verified` (Waves 33–58) | Replaces transient "Unavailable / Offline / Never / 0 items" flashes during bridge wake with clean "Waking Core…" skeletons; surfaces true `total_stale` DB count on Errors toggle and real `31` X / `18/18` YouTube coverage on Source Health. |
| **11** | **Overview "GTM Pulse" Executive Hero Card** | `verified` (Waves 33–58) | 15-second morning briefing right on Overview (24h/7d toggle): Top Active Watched Experts, Latest X Articles, Visual/Image Highlights with clickable thumbnails, and New YouTube Videos/Topic Boxes. |
| **12** | **Library Inline Media Thumbnails + "Has Media" Filter + 1-Click Copy-for-Agent** | `verified` (Waves 33–58) | Lazy-loaded mini thumbnails + `Vision` pills (zero OCR per `D-114`) right on Library cards, 1-click "Has Media" filter for visual frameworks/charts, and 1-click "Copy ref" (`tweet:`/`article:`/`video:`) for instant handoff to Claude/Gemini/T3 Code. |
| **13** | **Global `Ctrl+K` / `/` Keyboard Command Palette** | `verified` (Waves 33–54; `CommandPalette.tsx` live) | Instant keyboard navigation across routes, archive search, and 31 watched experts without clicking through menus. |
| **14** | **MCP Search `[img:N vision]` & `[quote-parent]` Manifest Badges + Enriched `daily_brief`** | `verified` (Waves 33–58) | Desktop agents instantly see which search hits carry indexed visual data vs. quoted parent context, and `daily_brief` includes Visual/Image Highlights + Watchlist Health. |
| **15** | **Cross-Platform Creator Dossiers & Topic-Evolution Timelines** | `verified` (Waves 34–69; `expert_dossier` live in 32-tool `tools/list`) | Single-call MCP `expert_dossier` / `topic_timeline` synthesizing an expert's X posts + X Articles + attached image frameworks + YouTube Topic Boxes chronologically so agents can track how an expert's playbook evolved over months. |
| **16** | **Saved Playbook Collections & High-Signal Pinning** | `verified` (Waves 34–69; `pinned_playbooks`/`pin_item`/`unpin_item` live in 32-tool `tools/list`) | Star/bookmark gold-standard GTM frameworks (outbound scripts, deliverability tear-downs, case studies) in Dashboard & expose `get_pinned` via MCP so desktop agents always have Bharat's curated "greatest hits" on tap. |

---

## 4. Architecture Decisions & Do-Not-Revisit Disqualification Register

Every rejected path is logged here with firmness and empirical proof so no future session wastes time re-investigating it:

1. **PERMANENT DISQUALIFICATION — Cloud X Scraping with `@OverTimeBharat` Session Cookies**:
   - *Why rejected*: X aggressively blocks datacenter ASNs (GitHub Actions, AWS, GCP, Cloudflare, Oracle) and locks/challenges accounts whose `auth_token`/`ct0` cookies jump from residential IP to datacenter IP. Never risk Bharat's personal account.
   - *Chosen architecture*: 3-Tier — (1) Cookie-less 24/7 Cloudflare Worker → GitHub Actions → FxEmbed (`fxtwitter.com` / `api.fxtwitter.com`) → orphan `cloud-x-feed` branch CDN; (2) Local residential-IP zero-DOM `device_follow.json` API collector in Brave extension; (3) Legacy Dual-DOM collector as fallback only.
2. **PERMANENT DISQUALIFICATION — Public Nitter / XCancel / RSS.app**:
   - *Why rejected*: Empirically dead in late 2026 (`nitter.net` 410 Gone, `xcancel.com` 451 legal suspension, `RSS.app` dropped X Nov 2026).
3. **PERMANENT DISQUALIFICATION — Tuning Python/DuckDB Alone for `< 50 MiB` Active RAM**:
   - *Why rejected*: Empirically proven impossible on 8 GB laptop — DuckDB buffer pool OOMs at 256 MB (YouTube search) and 384 MB (concurrent commits), requiring a 512 MB floor; Python + ORT INT8 hits 83.3 WS / 94.6 Priv MiB; `modernc.org/sqlite` has a 56.98 MiB Private floor; CPython `sqlite3.dll` from Go crashes (`0xc0000005`); `rembed` hits 195/227 MiB FP32.
   - *Chosen architecture*: Zero-CGo Go + official `sqlite.org` x64 `sqlite3.dll` + disk-backed `vectors.ivf16` + pure-Go pre-quantized INT8 MiniLM (`0.99958–0.99972` cosine parity).
4. **PERMANENT DISQUALIFICATION — Go `net/http` or `crypto/*` Imports in `ti-core.exe` / `ti-mcp.exe` / `ti-bridge.exe`**:
   - *Why rejected*: Go 1.24+ `crypto/internal/fips140` DRBG reserves a **32.96 MiB `.data` BSS segment**, pushing PrivateMemory over the 50 MiB ceiling.
   - *Chosen architecture*: Pure-TCP `httplite.go` + hand-rolled RFC 6234 SHA-256 / RFC 3174 SHA-1 (`hash.go`) + `curl.exe` for outbound HTTPS. Invariant: `0` `net/http`, `0` `crypto/*`, `.data < 1 MiB`.
5. **PERMANENT DISQUALIFICATION — GitHub Actions Native `schedule:` Cron**:
   - *Why rejected*: Empirically had `0` fires across days even on off-peak `4,19,34,49 * * * *` on `master`.
   - *Chosen architecture*: Cloudflare Worker `ti-x-cloud-cron` (`infra/cloudflare-cron/`) triggering `workflow_dispatch` every 15 minutes (proven 8/8+ consecutive green runs even with laptop off).
6. **PERMANENT DISQUALIFICATION — Full-Scan FTS5 Deletes (`DELETE FROM fts WHERE kind=? AND ext_id=?`)**:
   - *Why rejected*: FTS5 virtual tables do not have B-tree indexes on `WHERE` equality filters; every `DELETE` linearly scans the entire FTS index (~4,000+ docs), turning a 1,991-row `sync-cloud` into a multi-minute CPU spin.
   - *Chosen architecture*: Indexed FTS5 phrase match `DELETE FROM fts WHERE rowid IN (SELECT rowid FROM fts WHERE ext_id MATCH ? AND kind=? AND ext_id=?)`.
7. **PERMANENT DISQUALIFICATION — Fallback Scraping for Captions-Less YouTube Videos (`D-086`)**:
   - *Why rejected*: Explicit durable user directive — terminal statuses (`no_captions`, `captions_disabled`, `no_matching_language`, `unavailable`, `blocked`) are never retried or audio-transcribed.
<!-- WAVE72_DNR_BOOKMARKS_START -->
8. **PERMANENT DISQUALIFICATION — Brave Extension Polling for X Bookmarks (`D-128`, Bharat 2026-12-18 Override)**:
   - *Why rejected*: Bharat explicitly rejected fetching X Bookmarks through Brave (*"I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job that can do it while storing my cookies and going logged in most reliably."*).
   - *Chosen architecture (`D-128` v1.1)*: 100% remote GitHub Actions worker (`x-bookmarks-collector.yml` / `x-cloud-collector.yml`) with encrypted `X_AUTH_TOKEN` + `X_CT0` GitHub Secrets, `curl_cffi` Chrome TLS/HTTP2 impersonation, gentle 2–4h incremental single-page watermark polling, self-healing `queryId` discovery, honest `BOOKMARKS_AUTH_EXPIRED` alerting, and optional Phase-2 static-IP remote VM fallback if GitHub Azure IPs ever trigger X challenges → writes `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` (`is_bookmarked=1`, non-destructively preserved past watchlist pruning) + full media/Vision/FTS5/vectors.
<!-- WAVE72_DNR_BOOKMARKS_END -->

---

## 5. Verified Tool & Environment Limits / Workarounds

- **Windows 11 Checkout**: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (single active branch `master` — `soak/detail-tab-load-budget-180s` consolidated into `master` & retired per Bharat's branch simplification directive; rolling feed orphan branch `cloud-x-feed`).
- **T3 Code Relay**: Occasionally returns `HTTP 530` when Bharat's laptop sleeps or loses network. Always check `t3_thread_read` on reconnect before resending instructions so we don't duplicate work.
- **GitHub MCP**: Primary path for direct repo pushes from Gemini VM when connected; note it can momentarily drop across relay blips and requires re-expansion or fallback push via `TI Glm` on Windows 11.
- **Vision LLM Only (D-114)**: `runWindowsOCR` was permanently removed in Wave 34 (`0cbf9fb`); `media_vision.go` uses 2-tier Vision LLM failover + streaming `io.Copy` drain + 429 error-ledger hygiene (`e58c60e`).
- **Brave Profile 5**: `@OverTimeBharat`, unpacked extension root `dist/` (`abcckjflghfoiodbijgppbkfbojalidk`; Vite `outDir: dist`), `popup_tabs_after=0`, `x.com/home` untouched.
- **Whole-Desktop RAM Honesty**: `0.0 MiB / 0.0%` idle applies strictly to `ti-core.exe` (60s auto-exit; active `< 50 MiB`). `ti-bridge.exe` (`-H=windowsgui`, `HWND=0`, port 3011 wake proxy + `--exec-hidden` Job Object runner per `D-123`, PE `.data` `76,800 B` / `0.0732 MiB`) holds **`0.89–4.45 MiB` IDLE WS** (`< 10 MiB`); `D-122` stateless Streamable HTTP `POST /mcp` is primary so clients need zero persistent `ti-mcp.exe` processes; stdio fallback `ti-mcp.exe` runs at **Peak WS `18.39 MiB` / Peak Private `21.89 MiB`** (`< 24 MiB`, `debug.SetMemoryLimit(11 << 20)` + `FreeOSMemory`, 5s parent-PID watchdog). Per **`D-125`** (Wave 71), CLI subprocess concurrency (`agy`/`opencode`) is capped to **`1`** (from `3`) in `drain.go` and `media_vision.go` to eliminate 3× parallel `opencode.exe` transient RAM/CPU spikes on 8 GB laptops.
