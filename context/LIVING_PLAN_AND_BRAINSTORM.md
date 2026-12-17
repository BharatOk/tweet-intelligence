# Tweet Intelligence — Living Plan, Brainstorm & Architecture Memory

> **Supersede-in-Place Living Document**: Replaces the legacy chronological VM `brain.md`, `x_capture_architecture_options.md`, and `artifacts/planner/task.md`. Lives directly inside the repo (`context/`) so every fresh session, subagent, T3 Code thread, and post-compaction turn inherits 100% of Bharat's intent, active execution state, 30–40× brainstorms, and Do-Not-Revisit disqualifications.
> **Companion Files**: [`USER_PROMPTS_VERBATIM.md`](USER_PROMPTS_VERBATIM.md) (exact user words, Prompts 1–13) · [`RAM_AND_CPU_PLAN.md`](RAM_AND_CPU_PLAN.md) (8 GB RAM/CPU architecture & proofs) · [`../project intelligence.md`](../project%20intelligence.md) · [`../project&session notes.md`](../project%26session%20notes.md).

<!-- WAVE68_STATUS_START -->
> **Live Execution Snapshot (2026-12-17 — Wave 67 `bd0bf9a3` → Wave 68, Loops 1–7 COMPLETE, Loop 8/10 Finishing):**
> - **Wave 66 (`cb022d5d` / `1caed20b`, Loop 6 COMPLETE):** 75× faster `archive_status`, `< 24 MiB` `ti-mcp.exe` RAM, `extra_vecs` YouTube ranking/DateTS/author/`narrow`, Tier-2 watchlist gate, cloud 403 fallback, `reconcile-db` Pass J/L hygiene, legacy disabled Windows task cleanup.
> - **Wave 67 (`7ddf9e6e` / `bd0bf9a3`, Loop 7 COMPLETE → Loop 8 Verifying):** `ti-mcp.exe` `14 MiB` + `FreeOSMemory`, `ArchiveStatus` 0 false missing YT vectors, `reconcile-db` Pass J/L/M (orphan/stale/YT-authors/`extra_vecs` heal), honest `collector_status`, staggered hidden tasks, persistent 15m→120m Vision 429 cooldown + deduped `VISION_RATE_LIMITED`, clean rebuilt binaries (`vcs.modified=false`).
> - **Wave 68 (Active → Loops 9–10):** `D-121` silent account-level X bell-ON/bell-OFF/unfollow sync ([`x-listening-initial-plan.md`](x-listening-initial-plan.md)), 8th scheduled task `\TweetIntelEnrichIncomplete`, and P1-5 root doc CRLF cap + freshness closure across `CONTEXT_INDEX.md`, `project intelligence.md`, `project&session notes.md`, `USER_PROMPTS_VERBATIM.md`, and `work areas/A..I`.
<!-- WAVE68_STATUS_END -->

---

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

## 2. Active Master Execution Plan & Multi-Agent Tracker

### T3 Code Thread Registry & Model Routing (Updated 2026-12-17)
- **Primary Windows Executor (`TI Glm`)**: `7b5aa934-f97c-4a37-b5b0-1246413d0ea8` (`https://app.t3.codes/threads/ad519225-474c-415f-93df-c130cfb9b364/7b5aa934-f97c-4a37-b5b0-1246413d0ea8`) — **`opencode/muse-ember-1.1-free` (`max`)** for fast builds/tests/deploys (fallback: DeepSeek 4.1 Flash `max`).
- **Independent DeepSeek 4.1 Flash (`max` effort — NEVER `high`) Audit Threads (`D-118`, `D-119`)**:
  - **Areas A / D / I**: `mcp:08c3f068-7074-4642-8c62-a46249faed4d`
  - **Areas B / C / F / H**: `mcp:5e9cc145-1da4-4205-b36b-611042907bb0`
  - **Area E (Retrieval & MCP)**: `mcp:c1919447-3f4f-4767-8500-9751ace52bd3`
  - **Mandatory Context Mandate (`D-119`)**: Commit & sync the absolute latest context docs to `master` BEFORE every audit loop, and explicitly instruct every auditor to read ALL latest context docs in full (`project intelligence.md`, `project&session notes.md`, `context/USER_PROMPTS_VERBATIM.md`, `context/LIVING_PLAN_AND_BRAINSTORM.md`, `context/RAM_AND_CPU_PLAN.md`, `CONTEXT_INDEX.md`, and owning `work areas/A..I`) for vertically and horizontally deep audits.
- **Read-Only Steward (`Steward`)**: `mcp:f5c0669f-4fd0-4a7d-bfc5-c529718d9653` — **`opencode/muse-ember-1.1-free` (`max`)**.

### Per-Item Execution Tracker (Supersede in Place)
| Item / Wave | Status | Verification Provenance | Notes / Stop-Reason |
| :--- | :--- | :--- | :--- |
| **Waves 1–26** (Go cutover, 0.0 MiB idle, 24/7 CF→GH Actions, Area F backups, 653/653 Vitest, Audit #11 `P0 × 0`) | `verified` | Live Windows 11 + Brave + SQLite + CF/GH Actions (`49392356611`, 8/8 green) | Baseline production state (`b3f6fad` soak / `eeba16b` master). |
| **Wave 27 + 28 Code & Windows Build** (Media & Vision + P1 fixes) | `verified` | `go test ./...` 7/7 PASS; `ti-core.exe` `.data` 700.3 KiB, `ti-mcp.exe` 688.3 KiB, 0 `net/http`, 0 `crypto/*` | Pushed (`b6dd9b8` + `619bbac`), patched locally on Windows 11. |
| **Wave 27 DB Cleanup** (`#149` resolved, orphan `art_1` deleted, `extra_vecs` mismatch fixed) | `verified` | Live `data/ti.sqlite` queries (`actionable_unresolved=0`, `art_1=0`, `mismatches=0`) | Completed in `TI Glm` Step 3. |
| **Wave 27/28 Steps 4A–4I** (`sync-cloud` **2.73s**, `sync-media` 40/40, `drain-media` 10/10 WinRT OCR, live `ti-mcp.exe` native `image/jpeg` blocks, `\TweetIntelMediaSync`, `0.0 MiB` idle) | `verified` | Live Windows 11 (`161dbde` pushed to `soak/detail-tab-load-budget-180s`), `go test ./...` 7/7 PASS, `.data` 700.3/688.2 KiB, 0 `net/http`/`crypto/*` | `sync-cloud` slashed >4 min → **2.73s**; 40 real X images downloaded (8.07 MB), 9/10 OCR text indexed, MCP `pull`/`read_media` return 2 native `image/jpeg` blocks at 14.3 MiB Peak WS. |
| **Wave 29A — `origin/master` 30-Handle Ground-Truth `device_follow` Fix** | `verified` | Live `@OverTimeBharat` `friends/list.json` (463 followed → **30** `notifications: true`) + 22 pages `device_follow.json` (22/22 subset); pushed `d183cd8` to `origin/master` | Removed **92 polluted handles** (81 unfollowed incl. `garyvee`, `minheo93698092`, `foxnews` + 11 notifications-OFF) and restored **10 missing true handles**. |
| **Wave 29B — Local DB Purge + `drain-llm` Watchlist Guard + `agy` Vision Fix** | `verified` | Live Windows 11 (`55bd220` soak / `d1e9764` master); `go test ./...` PASS; `xApiCollector.test.ts` 17/17 PASS; Brave extension reloaded (`0` extra tabs) | Removed `xApiCollector.ts` fallback to all `globalObjects.tweets` keys; purged **3,213** polluted stranger tweets (kept 306 A30 quote-parents with `ai_class=NULL`, `0` polluted in `#/rejected`); gated `drain.go` to `watchlist` (`non-A30 classified = 0`); fixed `agy` vision space-in-path bug (**`vision_llm=1` live proof**); resolved 3 ambient errors (`actionable_unresolved = 0`); `0.0 MiB` idle. |
| **Wave 30 — `SyncCloud` Watchlist Gate + `cloud-x-feed` Prune** | `verified` | Live Windows 11 (`6908675` soak / `a191252` `cloud-x-feed`); `go test ./...` 7/7 PASS; `.data` 700.3/688.2 KiB | Pruned `cloud-x-feed/feed.json` **2,000 → 154 records** (`3.77 MB → 324 KB`, 1,846 strangers dropped); gated `SyncCloud` to `watchlist` + referenced quote-parents; live `sync-cloud` **2.87s**, **0 strangers ingested**, DB clean (`2,689` tweets, `0` polluted). |
| **Wave 31 — Dashboard Media Gallery + MCP `weekly_pulse` + `test_tw_123` Cleanup** | `verified` | Live Windows 11 (`b748b53` soak); 10/10 modal Vitest; `ti-mcp.exe` 23 tools (`weekly_pulse` 4,868 chars, 14.0 MiB Peak WS) | Rendered attached X images + Vision/OCR in `DocumentDetailModal.tsx`; added `weekly_pulse` MCP tool; removed `test_tw_123`. |
| **Media Acceleration + Audit #12** | `verified` | `Steward` (`ordinal:42`: `sync-media` 60/60, 14.76 MiB Peak WS) + `Ember Verifier` (`ordinal:44`: Audit #12) | Diagnosed 31 starved long-form A30 tweets; caught P0 watchlist 30→22 shrink + 5 P1 UI/telemetry gaps + feed duplicates. |
| **Wave 32 — Shrink Guard + All 5 Audit #12 P1 Fixes + 4 P2 Wins + `master` Dedup** | `verified` | Live Windows 11 (`47a08a9` soak / `8c4470f` master); `go test ./...` 100%; Vitest **660/660**; pytest **10/10**; `drain-media` **10/10 vision_llm**; `unclassified A30 = 0`; `0.0 MiB` idle | Watchlist shrink guard (>4 / >20%) + 30/30 restored; Overview real timestamps + Media tile; `api.ts` cold-open retry; Errors default actionable (`0`); ≥20 long-form drain reserve; Settings counter fixed; HTML entity decode; `pull` Bad-ref early return; `@handle` normalization. |
| **Unified Context System Transformation** (`context/` + 1-file-per-area `A`–`I` + retire 21 obsolete files) | `verified` | Pushed to `soak/detail-tab-load-budget-180s` (`project intelligence.md <= 35K`, `project&session notes.md <= 15K`, Prompts 1–15 verbatim) | Zero-loss merge of all 7 split work areas + new Area I + consolidated living plan/brainstorm/prompts/RAM plan. |
| **Waves 33–44** (32 MCP tools, D-114 Vision-LLM-only, 6-worker `sync-media`, `tweet_media_fts`, `WhatsNew` 6 YT + 4 Article slots, Audits #13–#24) | `verified` | Live Windows 11 (`62a9e5f` → `7620b99`); Audits #13–#24 closed; IDLE `0.0 MiB / 0.0%` | All Vision OCR removed (D-114); strict A30 purity across all tools/queues; 3-worker `short_tweet` drain. |
| **Wave 45 (`83f3cb4`) + Audit #25 (`P0 × 0 \| P1 × 0 \| P2 × 1`)** | `verified` | Live Windows 11: 4-worker `sync-youtube` **4.65s** (7.5× faster than 34.7s, 17/17 channels, `errors: null`, 14.15 MiB Peak WS); `A30 unregistered=0` (`tweet_media`: 1,019 / 1,003 dl / 90 vision / 913 pending); MCP **14.93 MiB Peak WS**; Idle **`0.0 MiB / 0.0%`** | `WhatsNew` canonical `{"boxes":[...]}` verbatim `[Topic: ...]` descriptions shipped; Audit #25 P2 queued for Wave 49–50. |
| **Mega-Wave 46–48 (`e58c60e`)** | `verified` | Shipped (`e58c60e`): Go + Vitest suites green; `BriefBundle(hours)`, X↔YT unification (`CuratedYTForX`/`CuratedXForYT`), 3-worker YT transcripts, `/v1/stats/daily?days=30` | Critical `xApiCollector.ts` silent X Article drop fix (`${kind}:${article_id || tweet_id}`) + `extended_entities?.media`; `sync_watchlist_cloud.ps1` `data/` source + shrink guard; streaming `io.Copy` Vision drain + 429 hygiene; MV3 `onStartup` + single-flight alarms + IDB retry. |
| **Mega-Wave 49–50 (`0f88d59`)** (Orphan-free MCP, Audit #25 P2, SQLite/Core/MiniLM8/CI/PS1 hardening) | `verified` | Live Windows 11 (`0f88d59`): Audit #27 `P0 × 0 \| P1 × 0 \| P2 × 1`; SQLite WAL `4.16 MiB → 0 B`; `ti-mcp.exe` `0.02s` EOF exit; IDLE `0.0 MiB / 0.0%` | `ti-mcp.exe` 5s parent-PID watchdog + 30m idle self-exit + broken-pipe stdio; `MAX(published_ts, fetched_ts)`; `shell.ts` guards; GH Actions wipeout guard; `x_cloud_collector.py` shared 429 + `fsync`; SQLite WAL bounds; `serve` lockfile; MiniLM8/IVF16 hardening. |
| **Wave 51 (`master`)** (Branch consolidation, `search` empty-query browse, `read_media` path hygiene) | `verified` | Active branch `master` (`soak/detail-tab-load-budget-180s` consolidated into `master` & retired per Bharat's branch simplification directive) | `search` empty-query browse + `read_media` path hygiene + `8c4470f` ranked dedupe preserved. |
| **Waves 52–56 (`de2f901` → `d140d35`)** (GTM topic-box synthesis, Area A–I P0/P1 closures, 100% MCP param descriptions, temporal intent, `/v1/status` 4× speedup) | `verified` | Live Windows 11: Go 8/8 + Vitest 667/667 + Audits #29–#31 (`P0×0 \| P1×0 \| P2×0`); `/v1/status` `573 ms → 129–146 ms` | Closed all remaining Area A/B/C/D/E/F/H/I P0s & P1s; `ReconcileMediaFTS` healed 74/74 drift; `detectTemporalIntent` 15/15 Oct–Dec 2026 hits. |
| **Wave 57 (`97315a8`)** (`/v1/diagnostics` parity, `-H=windowsgui` `ti-bridge.exe`, `drain-llm` 0 unclassified) | `verified` | Live Windows 11 (`97315a8`): `/v1/diagnostics` `need_attention` `0 == 0` (`87–133 ms` vs `77–82 ms`); PE `WINDOWS_GUI`, `MainWindowHandle == 0`; `drain-llm` **0 remaining unclassified** (`Peak WS 7.89 MiB`) | Eliminated console popup without elevated Task Scheduler; battery-safe Scheduled Tasks + partial backup cleanup completed. |
| **Mega-Wave 58** (`reconcile-db`, Vision smart queue, MCP 10× GTM intel, Extension UI & Packaging) | `verified (`dc25805`)` | Authored & deploying (Go + Extension tests/files staged in working tree) | Idempotent DB self-healing, 43.1% Vision quota savings (425 `ad`/`story` excluded), 6-tier priority, `Research`/`Pull`/`ReadSource`/`BriefBundle`/`TrendingTopics` 10× upgrades, phantom Errors badge & facet filter fixes, `dist/extension/` cleanup + `package.ps1` assertions. |

---

## 3. Living 30–40× Experience Brainstorm & Feature Incubator

Ideas proactively generated from deep reads of Bharat's context docs, `PRODUCT-INTENT-MCP.md`, `BHARAT-ASKS-PACKET.md`, and `considerations.md` — tracked in place as they evolve, ship, or get deferred:

| # | Feature / Upgrade | Status | Why It Multiplies Bharat's Experience |
| :--- | :--- | :--- | :--- |
| **1** | **X Media & Vision Intelligence (Work Area I)** | `verified` (Waves 28–58; ~487 backlog draining) | Downloads every attached X image to `data/media/x/`, runs Vision LLM ONLY (zero OCR per D-114) with Wave 58 smart queue (hard-excludes `ad`/`story`, 6-tier priority, `MediaStats` 1:1 parity), indexes into `tweet_media_fts` + `fts` + `extra_vecs`, serves `/v1/media/x/{filename}` (`ETag`/`304`), and delivers Vision summaries + native MCP `type: "image"` blocks + quoted-tweet fallback on `pull`, `read_source`, `get_tweet`, `read_media`, and inline `↳ Visual:` in `research`. |
| **2** | **Self-Healing `device_follow`-Only 24/7 X Capture** | `verified` (Waves 20–25) | Unpolluted `timelineIds`-only watchlist + `scripts/sync_watchlist_cloud.ps1` → `origin/master` + Cloudflare Worker `ti-x-cloud-cron` (`*/15` off-peak) + quoted X Articles + `t.co` URL expansion + Go `enrich-incomplete` pass. Permanently durable without touching DOM scrapers or risking personal cookies in the cloud. |
| **3** | **Native Go Zero-Idle (`0.0 MiB`) / `< 50 MiB` Active Engine** | `verified` (Waves 9–24) | Replaced ~354 MiB WS / 1,350 MiB Private Python/DuckDB daemon with zero-CGo Go + official `sqlite3.dll` + IVF16 + pure-Go INT8 MiniLM + pure-TCP `httplite.go` (eliminating 32.96 MiB FIPS `.data` BSS). `ti-core.exe` auto-exits to `0.0 MiB / 0.0%` after 60s idle. |
| **4** | **Author+Query Hybrid Search & Cross-Platform Author Unification (`OF-185`)** | `verified` (Waves 24–27) | Fixed `extra_vecs.author_id` sync + `search_tweets` combined `author+query` + `youtube:<cid>` alias resolution so querying a creator returns both their X posts and YouTube transcripts seamlessly. |
| **5** | **One-Click & Daily Verified `VACUUM INTO` Backups (Area F)** | `verified` (Wave 24) | Atomic `VACUUM INTO` + `PRAGMA integrity_check=ok` + `last_verified_backup.json` + keep-7 pruning + disk guardrail + `\TweetIntelDailyBackup` (03:30 daily). |
| **6** | **Structured Executive GTM Daily Brief (`/v1/brief` + MCP `daily_brief`)** | `verified` (v1) / `queued` (v2) | v1 shipped real structured `counts` + `sections`. v2 opportunity: group last 24h/72h/7d by GTM signal category (Cold Email / Outbound, Frameworks, AI & Tools, X Articles, New YouTube Videos with Topic Box counts) + media highlights for a 30-second morning briefing. |
| **7** | **MCP `author_activity` / `trending_topics` Weekly Pulse** | `queued` | Let desktop agents ask "what are my curated experts talking about this week?" in one zero-pollution tool call instead of running 5 exploratory searches. |
| **8** | **Dashboard Overview Zero-Placeholder Telemetry & Media Gallery** | `in_progress` (Wave 27–28) | Populated real `last_complete_at`, `last_attempt_at`, `next_due_time`, and `media` stats in `/v1/status`; ordered `/v1/errors` newest actionable first; next UI polish: surface attached image thumbnails directly inside Library tweet cards via `/v1/media/x/{filename}`. |
| **9** | **FTS5 Indexed Deletes & Single-Transaction Bulk Ingest** | `in_progress` (Wave 27) | Eliminates 12.5-min `sync-cloud` CPU spin by replacing full-scan `DELETE FROM fts WHERE kind=? AND ext_id=?` with `rowid IN (SELECT rowid FROM fts WHERE ext_id MATCH ? ...)`. |
| **10** | **Zero-Flash Cold-Wake Skeletons & Real Coverage Telemetry** | `in_progress` (Wave 33) | Replaces transient "Unavailable / Offline / Never / 0 items" flashes during bridge wake with clean "Waking Core…" skeletons; surfaces true `total_stale` DB count on Errors toggle and real `30/30` / `19/19` coverage on Source Health. |
| **11** | **Overview "GTM Pulse" Executive Hero Card** | `in_progress` (Wave 33) | 15-second morning briefing right on Overview (24h/7d toggle): Top Active Watched Experts, Latest X Articles, Visual/Image Highlights with clickable thumbnails, and New YouTube Videos/Topic Boxes. |
| **12** | **Library Inline Media Thumbnails + "Has Media" Filter + 1-Click Copy-for-Agent** | `in_progress` (Wave 33) | Lazy-loaded mini thumbnails + `Vision`/`OCR` pills right on Library cards, 1-click "Has Media" filter for visual frameworks/charts, and 1-click "Copy ref" (`tweet:`/`article:`/`video:`) for instant handoff to Claude/Gemini/T3 Code. |
| **13** | **Global `Ctrl+K` / `/` Keyboard Command Palette** | `in_progress` (Wave 33) | Instant keyboard navigation across routes, archive search, and 30 watched experts without clicking through menus. |
| **14** | **MCP Search `[img:N vision]` & `[quote-parent]` Manifest Badges + Enriched `daily_brief`** | `in_progress` (Wave 33) | Desktop agents instantly see which search hits carry indexed visual data vs. quoted parent context, and `daily_brief` includes Visual/Image Highlights + Watchlist Health. |
| **15** | **Cross-Platform Creator Dossiers & Topic-Evolution Timelines** | `queued` (Wave 34+) | Single-call MCP `expert_dossier` / `topic_timeline` synthesizing an expert's X posts + X Articles + attached image frameworks + YouTube Topic Boxes chronologically so agents can track how an expert's playbook evolved over months. |
| **16** | **Saved Playbook Collections & High-Signal Pinning** | `queued` (Wave 34+) | Star/bookmark gold-standard GTM frameworks (outbound scripts, deliverability tear-downs, case studies) in Dashboard & expose `get_pinned` via MCP so desktop agents always have Bharat's curated "greatest hits" on tap. |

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

---

## 5. Verified Tool & Environment Limits / Workarounds

- **Windows 11 Checkout**: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (single active branch `master` — `soak/detail-tab-load-budget-180s` consolidated into `master` & retired per Bharat's branch simplification directive; rolling feed orphan branch `cloud-x-feed`).
- **T3 Code Relay**: Occasionally returns `HTTP 530` when Bharat's laptop sleeps or loses network. Always check `t3_thread_read` on reconnect before resending instructions so we don't duplicate work.
- **GitHub MCP**: Primary path for direct repo pushes from Gemini VM when connected; note it can momentarily drop across relay blips and requires re-expansion or fallback push via `TI Glm` on Windows 11.
- **Vision LLM Only (D-114)**: `runWindowsOCR` was permanently removed in Wave 34 (`0cbf9fb`); `media_vision.go` uses 2-tier Vision LLM failover + streaming `io.Copy` drain + 429 error-ledger hygiene (`e58c60e`).
- **Brave Profile 5**: `@OverTimeBharat`, unpacked extension `extension/dist/` (`abcckjflghfoiodbijgppbkfbojalidk`), `popup_tabs_after=0`, `x.com/home` untouched.
- **Whole-Desktop RAM Honesty**: `0.0 MiB / 0.0%` idle applies strictly to `ti-core.exe` (60s auto-exit, exclusive `serve` lockfile + 5s drain in Wave 49–50). `ti-bridge.exe` (port 3011 Tailscale wake proxy) holds ~1.6 MiB WS / ~13 MiB Private; `ti-mcp.exe` runs at **14.93 MiB Peak WS** (Wave 45) and Mega-Wave 49–50 adds a **5s parent-PID watchdog + 30m idle self-exit + ctx-cancel/broken-pipe stdio** to eliminate orphan `ti-mcp.exe` accumulation.

### Wave 34 — Gemini-Authored 10× Leap & Audit #14 Complete Closure (2026-12-15)
- **D-066 Vision-LLM-Only Media**: Removed `runWindowsOCR` fallback completely from `media_vision.go`; upgraded Vision LLM prompt for complex graphs, multi-series charts, dashboards, and chat threads; cleaned all UI/MCP/CLI wording away from OCR.
- **P1-5 Screenshot-Text Search Parity**: Added `mediaManifestHits` inside `ManifestSearch` (`research.go`) so visual-only text ranks #1 in `search`; updated stale footer; fixed full-scan `DELETE FROM fts` in `media_vision.go` & `engine_enrich.go` to rowid-indexed deletes.
- **P1-4 X/YouTube Balanced Manifests**: Upgraded `selectBalancedManifest` to cap YouTube at `ceil(k/2)` when X candidates exist so YouTube transcripts never drown out X posts.
- **P1-6 Watchlist-Gated `DailyBrief`**: Added `watchlist` filter to `articles`, `tweets`, and `threads` in `DailyBrief`.
- **P1-7 Snowflake `posted_at` Backfill**: Added `ti-core.exe backfill-dates` (zero-API 64-bit Twitter Snowflake decoder) + ingest fallback in `engine_sync.go`.
- **10× MCP Tools #24–#27**: `expert_dossier` (cross-platform creator dossier), `pinned_playbooks`, `pin_item`, `unpin_item`.
- **10× Dashboard UX**: `/v1/pins` + Library `☆ Pin`/`★ Pinned` toggle & filter chip, Overview 1-click `Export Brief (.md)`, Diagnostics `"SQLite Storage"` label + backup lineage drift warning.

### Waves 52–58 Execution Summary & Active Open Loops (2026-12-16)
- **Waves 52–54 (`de2f901` → `f32d5b8`, Audit #31 `P0×0 | P1×0 | P2×0`):** Boxed YouTube topic-box scoring across GTM synthesis tools, `HookBank` `ai_summary`+`[+visual]`+dedupe, WAI-ARIA `CommandPalette`/`popup`, `DrainMedia` 503 backoff & `FallbackAPIKey` symmetry.
- **Mega-Wave 55 (`25e0963`, verified live):** Closed P0/P1s across Areas A, B, C, D, E, F, H, I (loopback CORS/Host guard, fail-closed atomic `settings.json`, backup row-count floor + hidden task, `ReconcileMediaFTS` healed 74/74 drift, `DrainMedia` poison-pill fix, `agy`→Gemini failover, `youtube:<id>` refs, `daily_brief` overflow telemetry, `extracted_text:` D-114 enforcement, YouTube ≤14d Premiere retry & full-span embed check, D-022 terminal run immutability, `x_cloud_collector.py` HTML unescape + partial stub detection).
- **Mega-Wave 56 (`d140d35`, verified live):** 91/91 (100%) MCP parameter descriptions, `detectTemporalIntent` (15/15 top hits Oct–Dec 2026), `TrendingTopics` multi-author + stopword filter, `ExpertDossier` quality floor & `sanitizeArticleTitle`, `/v1/status` covering indexes (~4× faster: 573 ms → 129–146 ms), unified `BoxMinDurationMs` + YouTube `content_kind` backfill, `scripts/install-bridge-task.ps1`.
- **Wave 57 (`97315a8`, live-verified):** `/v1/diagnostics` `need_attention` 100% parity with `/v1/status` (`0 == 0`; `87–133 ms` vs `77–82 ms`); `bin/ti-bridge.exe` rebuilt with `-H=windowsgui` (PE `WINDOWS_GUI`, `MainWindowHandle == 0`, zero console popup without elevated Task Scheduler); `drain-llm` queue reached **0 remaining unclassified** (`Peak WS 7.89 MiB`).
- **Mega-Wave 58 (authored & deploying):**
  - `ti-core reconcile-db` idempotent DB self-healing (zero-false-positive `complete`→`partial` stub downgrade, legacy HTML entity unescape, safe `^[A-Za-z0-9_]{1,15}$` `@`-handle normalization across `tweets`/`articles`/`authors`/`chunk_meta`/`fts`, orphaned `tweet_media` cleanup) + write-path fixes in `engine_enrich.go`/`engine_sync.go`/`author_display.go`.
  - Vision LLM smart queue (`media_vision.go`, `media_sync.go`, `media.go`): hard-excludes `ai_class IN ('ad','story')` (eliminating 425/985 = 43.1% wasted Vision quota), 6-tier priority (`error=''` → `keep` → `photo` → 30d → engagement → newest), `MediaStats` 1:1 parity with `DrainMedia`, `ReadMedia` tweet header + quoted-tweet media fallback.
  - MCP 10× GTM intelligence (`research.go`, `tools.go`, `dossier.go`, `gtm_intel.go`): `Research` `extra_vecs` + `tweet_media_fts` + inline `↳ Visual:` summaries + `'story'` exclusion; `Pull`/`ReadSource` reply parent + thread header/quotes + article media; clickable YouTube `[MM:SS-MM:SS](url)` deep links in `Pull`/`ListBoxes`/`ExpertDossier`; visual `tweet_id` dedup + orphan-thread rescue in `BriefBundle`; unified `extractTrendingTokens` for current vs prior-30d baseline in `TrendingTopics`.
  - Extension UI & Packaging (`api.ts`, `app.tsx`, `state.ts`, `OverviewTab.tsx`, `DiagnosticsView.tsx`, `ErrorsView.tsx`, `LlmSettingsCard.tsx`, `vite.config.ts`, `package.ps1`): eliminated phantom Errors badge via `errors_need_attention` vs `llm_needs_attention`, fixed `DiagnosticsView` `LLM`/`Media`/`Core` facet filters, surfaced `media.failed` + health badges (`backup.stale`, `disk_space.status==='low'`, `embed_ready===false`), fixed `LlmSettingsCard` `tweets` double-counting & `agy` provider display, cleaned duplicate `dist/extension/` & added `package.ps1` assertions.
- **Active Open Loops (Preserved):**
  1. Remaining `keep`/unclassified Vision media backlog (**~383 `keep` + ~104 unclassified** after skipping 425 `ad`/`story` & pruning 73 orphans).
  2. Retired `data\tweet_intelligence.duckdb` (**638.26 MiB** + 39 KB WAL; 0 live Go/extension runtime refs; `16.06 GiB` free on C: — awaiting Bharat's go-ahead to delete after cleaning stale `install-contract.ps1`/`install.ps1` checks).


## Mandatory 10-Loop Independent DeepSeek + Gemini Dual-Audit Tracker (`D-118`)
- **Rule:** Minimum 10 full independent DeepSeek 4.1 Flash (`high`) + Gemini self-audit + fix + live-verify loops. Always read 100% untruncated DeepSeek output (zero truncation/summary reliance). Never stop or ask permission between loops.
- **Primary DeepSeek Thread (A/D/I):** `mcp:08c3f068-7074-4642-8c62-a46249faed4d`
- **Sibling DeepSeek Threads:** `mcp:5e9cc145-1da4-4205-b36b-611042907bb0` (B/C/F/H), `mcp:c1919447-3f4f-4767-8500-9751ace52bd3` (E)

| Loop | Wave(s) | DeepSeek Thread(s) Read Verbatim | Gaps Closed & Live Proof | Status |
|---|---|---|---|---|
| **Loop 1** | Waves 55–60 | `08c3f068` (A/D/I, 12,187 chars verbatim), `5e9cc145` (B/C/F/H), `c1919447` (E) | Waves 55–59 live (`0ee33fb`); Wave 60 closing YT `retry_attempts=3`, `include_shorts=false`, `video_thumb` blank-frame gate, `partial` stub enrichment, and live vector coverage verification/backfill | `in_progress` |
| **Loop 2** | TBD | Re-audit `08c3f068` + `5e9cc145` + `c1919447` | Pending Loop 1 deploy | `pending` |
| **Loop 3–10** | TBD | Independent DeepSeek + Gemini self-audits | Required minimum 10 loops before final long-paragraph 10× proof across Areas A–I | `pending` |


## Mandatory Three-Way Sync & Audit Lock (`D-119` + `D-120`)
- Full permanent protocol codified in [`docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`](../docs/T3-SYNC-AND-AUDIT-PROTOCOL.md): VM == GitHub `origin/master` == Laptop MUST share the exact same commit SHA with all latest context docs on disk BEFORE launching or steering ANY T3 thread; zero-prompt VM sync (`git add -A && git stash push -m "auto-sync" || true; git fetch origin master && git checkout -B master FETCH_HEAD`).
