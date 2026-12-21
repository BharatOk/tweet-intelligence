# ACTIVE_PLAN — v1

> **Consolidated baseline (2026-12-21, Pre-Flight before new v3.1 Audit Loop):** Merges all still-relevant future requirements, architectural decisions, disqualifications, and proof gates from the retired `context/LIVING_PLAN_AND_BRAINSTORM.md`, `context/X_BOOKMARKS_INITIAL_PLAN.md`, `context/LINKEDIN_INITIAL_PLAN.md`, and `context/RAM_AND_CPU_PLAN.md`. Single plan file in repo; zero duplicates. Current code/bin baseline: `SOURCE_SHA c1427fa`, `BIN_SHA 0751605`, `DOCS_SHA 55a89c6` (protocol updated to `43dbeed`).

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1` — **Agent GTM Intelligence Layer (`D-059`):** Desktop agents use `http://127.0.0.1:3011/mcp` (`D-122`, stdio fallback `bin/ti-mcp.exe`) to run manifest-first, budget-aware, sourced research across X (`device_follow` + Bookmarks), YouTube transcripts/Topic Boxes, X Media Vision, and LinkedIn posts/carousels — replacing manual scrolling on X and LinkedIn.
  - `EG-2` — **Signal-Pure, Untruncated, Zero-Touch 24/7 Capture (`D-025`/`D-121`/`D-128`/`D-129`/`D-130`):** Full authored text (NoteTweets, threads, quotes, Articles, LinkedIn full posts/carousels/PDFs/reposts) + Vision-LLM-only media (`D-114`) captured automatically even when laptop/Brave is closed; mandatory X Bell Sync (`device_follow` only) + cookie self-heal via shared `cdp-share` relay (`127.0.0.1:9333`, zero prompt storms).
  - `EG-3` — **Invisible Footprint on an 8 GB Windows 11 Laptop (`D-110`/`D-123`/`D-125`):** `ti-core.exe` at **`0.0 MiB RAM / 0.0% CPU`** idle (60s auto-exit) and **`< 50 MiB`** active; `ti-bridge.exe` `HWND=0` and **`< 10 MiB`** WS; `ti-mcp.exe` **`< 24 MiB`** Peak WS/Private; zero `net/http` / `crypto/*` Go deps; PE `.data < 1 MiB`; zero visible console windows across all `\TweetIntel*` tasks; CLI concurrency capped at `1`.
  - `EG-4` — **Honest, Durable, Self-Healing Operations & UI (`D-027`/`D-086`/`D-104`/`D-130`):** Standalone localhost React dashboard (`http://127.0.0.1:3011/`, zero `chrome.*` extension requirement), verified SQLite `VACUUM INTO` daily backups (`>= 3x` disk guard, 7 retained), truthful error/auth-expiry surfacing (`BOOKMARKS_AUTH_EXPIRED`, never retry permanent 404s or captions-less YT videos), and immutable terminal run rows.
  - `EG-5` — **Empirical Truth Over Code Tests (`D-137`):** Every deliverable area verified live against `data/ti.sqlite`, `:3010`/`:3011`, `POST /mcp`, stdio `ti-mcp.exe`, live cloud workflows, and installed Windows tasks until Primary Auditor (`SubQ Savant 1.4 'Max' Effort`) scores `>96` on every locked and deliverable area.
  - **50x "Holy F*ck" Bar:** Bharat opens any desktop agent, asks a hard Shark Outreach / GTM question, and immediately gets a deeply grounded, source-cited synthesis spanning bell-ON X experts, bookmarked posts, LinkedIn carousels, visual slides (native MCP image blocks), and exact timestamped YouTube Topic Boxes — while his 8 GB laptop stays silent, zero popups appear, and every pipeline heals/syncs unattended 24/7 with zero manual babysitting.
- **Locked & Deliverable Areas:** `Locked-1 (Intent & End-Goals Fidelity)`, `Locked-2 (ACTIVE_PLAN Fidelity & 50x Ambition)`, plus `A (X Capture & Mandatory Bell Sync/Bookmarks)`, `B (Run Lifecycle & Concurrency)`, `C (Core Engine & RAM/CPU)`, `D (YouTube Transcripts, Descriptions & Topic Boxes)`, `E (Retrieval & MCP Intelligence Layer)`, `F (Operations, Backups & Scheduled Tasks)`, `G (Protocol & Doc Hygiene)`, `H (Localhost Dashboard UI & Error Surfacing)`, `I (X Media & Vision Intelligence)`, `J (LinkedIn Full Posts & Multi-Image Cloud Intelligence)`.
- **Delta Ledger (`v0` -> `v1` — Consolidation Baseline):**
  - Consolidated 4 legacy plan/brainstorm files into root `ACTIVE_PLAN.md` (`Pre-Flight Step 3`, zero duplicate plans).
  - Updated X Bell Sync & Cookie Self-Heal status to **MANDATORY & LIVE-PROVEN** via `cdp-share` `127.0.0.1:9333` (`SOURCE_SHA c1427fa`, run `50579907012`) — supersedes old `6726` direct-attach wording (`Audit-Gap-Wave117b`).
  - Retired `context/NEON_SELF_AUDIT.md` and moved `context/AUDIT_LOOP_LOG.md` -> `audit_log.md`, `context/USER_PROMPTS_VERBATIM.md` -> `BHARATS_VERBATIM_PROMPTS.md` (`Pre-Flight Steps 1, 4, 5`).

## 1. Load-Bearing Assumptions & Inversion Register
| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| `cdp-share` (`127.0.0.1:9333`, `\CdpShareSupervisor`) stays the single upstream WS to Brave | Direct attaches to `DevToolsActivePort` (`6726`) trigger Brave per-attach Allow-prompt storms across all future agents | `npx cdp-share status` (`running: true`, `upstream.connected: true`, `noFocus: true`) + `:9333/json/version` HTTP `200` + cookie check with `0` prompts | Confirmed; `x_cookie_self_heal.py` fails closed to `BU_CDP_URL`/`:9333` only |
| GitHub Actions `curl_cffi` + encrypted `X_AUTH_TOKEN`/`X_CT0`/`X_TWID` stay valid across Azure IP rotation | `x-bookmarks-collector.yml` or Bell Sync fails with `401`/`403`/`account_verification_failed` | Live `workflow_dispatch` runs (`50579907012` Bell Sync `ok: true`, `471` following, `34` handles); simulated `401` emits `BOOKMARKS_AUTH_EXPIRED` | Keep Phase-2 static-IP VM fallback (Oracle ARM / Fly.io / VPS) ready if Azure IPs trigger challenges |
| Apify Free `$5/mo` covers incremental X watchlist (`hyperbach~x-tweet-scraper` -> `feedminer~x-tweet-scraper`) + LinkedIn (`harvestapi/linkedin-profile-posts` -> `apimaestro/linkedin-profile-posts`) | Monthly bill cap hits `$5` and cloud ingest silently stops | `postedLimitDate` / `210m` throttle checks + `collector_status` & `errors` ledger surfacing | Monitor monthly credit consumption and keep actor fallback cascade intact |
| `x.com/home` HTML no longer embeds `rest_id`/`screen_name` | `account_screen_name` stays `""` in `watchlist.json` (`X_TWID` supplies `user_id`) | Live `watchlist.json` inspection (`updated_at: 2026-12-20T04:17:04Z`) | Only impacts `X_EXPECTED_ACCOUNT` enforcement if later enabled |
| Official `sqlite3.dll` + IVF16 + INT8 MiniLM + pure-TCP `httplite.go` keep RAM `< 50 MiB` active / `0.0 MiB` idle | 8 GB laptop slows down or triggers OOM/GC churn under agent storms | `go list -deps` (`0` `net/http`, `0` `crypto/*`), PE `.data < 1 MiB`, 3×36 `ti-mcp` `< 24 MiB`, `ti-core` idle `0.0 MiB` | Preserve zero-CGo / zero-FIPS invariants on every binary rebuild |

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)

### Phase 1: Discovery, Intelligence & Evidence Gathering
- **Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room (`eric_jordan_room.md`):**
  - `[EG-1, EG-5]` Query live `http://127.0.0.1:3011/mcp` (`search`, `research`, `playbook_synthesis`, `compare_experts`, `expert_dossier`, `hook_bank`, `pull`) for high-confidence gaps, tool ideas, and retrieval failure modes.
- **Sub-Phase 1.2 — Parallel External Research (`research_findings.md`):**
  - `[EG-2, EG-3, EG-4]` Verify any active upstream API changes (X GraphQL `Following`/`Bookmarks`, Apify actor stability/pricing, YouTube metadata/description fetch safety, Windows Task Scheduler reboot behavior).

### Phase 2: Architecture, Strategy & Deep Design
- **Sub-Phase 2.1 — End-Goal-First Structural Blueprint:**
  - `[EG-1, EG-2, EG-3, EG-4]` Keep a single source of truth per subsystem: cloud orphan branch `cloud-x-feed` -> `ti-core.exe sync-cloud` -> `data/ti.sqlite` (WAL + FTS5 + `extra_vecs` + `tweet_media_fts`) -> `ti-bridge.exe` (`:3011` HTTP + `/mcp` + dashboard UI) -> desktop agents.
- **Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening:**
  - `[EG-2, EG-4]` Preserve strict content-completeness gates (`content_state`, never store preview as complete `D-025`), `shrink_guarded` watchlist updates, `BOOKMARKS_AUTH_EXPIRED` non-destructive alerting, `D-114` Vision-only (zero OCR), `D-125` CLI concurrency=`1`, and fail-closed `cdp-share` relay access.

### Phase 3: Build, Execution & Production Craft
- **Sub-Phase 3.1 — X Capture, Mandatory Bell Sync & Bookmarks (Area A):**
  - `[EG-2]` Maintain `x-cloud-collector.yml` (`ENABLE_X_BELL_SYNC=true`, `X_AUTH_TOKEN`/`X_CT0`/`X_TWID`) and `x-bookmarks-collector.yml` (1-page watermark polling, `queryId` self-heal, non-watchlist bookmark preservation).
  - `[EG-2]` Pending live proof from `X_BOOKMARKS_INITIAL_PLAN`: verify a freshly bookmarked **non-watchlist** tweet (NoteTweet + quote + thread + image) survives `reconcile-db`/watchlist sync and gets Vision-analyzed (`D-114`, concurrency=`1`).
  - `[EG-2]` Phase-2 blocker alternate path: if GitHub Actions Azure IPs trigger X challenges, deploy the exact same `scripts/x_bookmarks_collector.py` / `x_notifications_watchlist.py` onto a free static-IP VM (Oracle ARM / Fly.io / VPS) pushing to `cloud-x-feed`.
  - `[EG-2]` Optional hardening: resolve `account_screen_name` if `X_EXPECTED_ACCOUNT` is ever turned on; monitor the 5 currently quiet watchlist handles (`capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays`).
- **Sub-Phase 3.2 — LinkedIn Cloud Experts (Area J):**
  - `[EG-2]` Keep `linkedin-cloud-collector.yml` (`harvestapi/linkedin-profile-posts` -> `apimaestro` fallback, no cookies, incremental `postedLimitDate`, full text + all carousel/document images + repost attribution) wired to the Dashboard LinkedIn tab (`origin/cloud-x-feed:linkedin_watchlist.json`).
- **Sub-Phase 3.3 — YouTube Descriptions, Topic Boxes & Transcripts (Area D):**
  - `[EG-1, EG-4]` All `344/344` complete `>=13m` videos have `box_valid=1` (`336` `chunk_meta.box` + `8` newer indexed in `extra_vecs`/`558` vecs). Evaluate safe low-rate backfill for the `74/842` complete videos missing `videos.description` (mostly `@BlueprintGTM` `40`, `@ReplyappIopage` `12`, `@lexfridman` `8`) without spamming YouTube; never retry terminal captions-less statuses (`D-086`).
- **Sub-Phase 3.4 — Retrieval/MCP, Vision Media & Dashboard Polish (Areas E, I, H):**
  - `[EG-1, EG-2]` Pending live proof from `X_BOOKMARKS_INITIAL_PLAN`: verify `whats_new(bookmarked_only=true)`, `search(bookmarked_only=true)`, `daily_brief`, and `read_media` return bookmarked tweets with accurate provenance and native MCP `image` blocks over `POST http://127.0.0.1:3011/mcp`.
  - `[EG-1, EG-3]` Re-benchmark IVF `nprobe` / centroid counts at production scale after `IVF16.Search` pruning.
  - `[EG-2]` Keep `114` historical undownloaded `tweet_media` accurately classified (`58` `skipped_policy_class` + `56` empty-error `non_watchlist`, `0` eligible watchlist/bookmarked/404 retry loops).
- **Sub-Phase 3.5 — Core, Operations, Backups & Manual Laptop Gates (Areas B, C, F):**
  - `[EG-3, EG-4]` Preserve `0.0 MiB` idle / `< 50 MiB` active `ti-core.exe`, `< 10 MiB` `ti-bridge.exe` (`HWND=0`), `< 24 MiB` `ti-mcp.exe`, 8/8 hidden `\TweetIntel*` tasks, `\CdpShareSupervisor` (`9333`), daily verified `VACUUM INTO` backups (19 tables, 7 retained, `>= 3x` disk guard).
  - `[EG-3, EG-4]` Close remaining manual/environment gates when Bharat runs them: cold-start/reboot recovery proof and clean-install packaging e2e proof; retain `-LegacyPython` rollback until one full unattended week on Go core before archiving.

### Phase 4: Independent Subagent Empirical Verification
- **Sub-Phase 4.1 — Deliverable vs. `ACTIVE_PLAN` Subagent Audit:**
  - `[EG-5]` Independent read-only verifier checks every changed step in `v{N}` against live files, SQLite `mode=ro`, `:3010`/`:3011`, `POST /mcp`, stdio `ti-mcp.exe`, and cloud runs; writes empirical PASS/FAIL proof table into `audit_log.md` before commit.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)
Permanent disqualifications consolidated from all 4 legacy plan/brainstorm files (DO NOT revisit):
1. **Cloud X scraping with raw personal cookies on datacenter IPs without TLS impersonation** — replaced by Apify (`hyperbach`/`feedminer`) for watchlist + `curl_cffi` Chrome impersonation for `D-128` bookmarks & `D-130` bell sync (plus optional static-IP VM fallback).
2. **Brave extension polling for X Bookmarks (`D-128` Bharat override, 2026-12-18)** — permanently disqualified; must stay 100% remote cloud.
3. **Offline DPAPI decryption of Brave v20 app-bound `Cookies` SQLite DB** — permanently disqualified (blocked by Chromium v20 ABE).
4. **Public Nitter / XCancel / RSS.app** — empirically dead (410/451/dropped X).
5. **Tuning Python/DuckDB alone for `< 50 MiB` active RAM** — empirically impossible (DuckDB 512 MB floor; replaced by zero-CGo Go + official `sqlite3.dll` + IVF16 + INT8 MiniLM).
6. **Go `net/http` or `crypto/*` imports in `ti-core.exe` / `ti-mcp.exe` / `ti-bridge.exe`** — Go 1.24+ FIPS DRBG reserves 32.96 MiB `.data` BSS; use `httplite.go` + `hash.go` + `curl.exe`.
7. **GitHub Actions native `schedule:` cron alone** — unreliable (0 fires observed); Cloudflare Worker `ti-x-cloud-cron` drives `workflow_dispatch`.
8. **Full-scan FTS5 deletes (`DELETE FROM fts WHERE kind=? AND ext_id=?`)** — replaced by indexed `fts MATCH` subquery.
9. **Fallback scraping/audio-transcription for captions-less YouTube videos (`D-086`)** — terminal statuses are never retried.
10. **Windows OCR (`runWindowsOCR`, `D-114`)** — removed; Vision LLM only.
11. **Direct connections/probes to Brave `DevToolsActivePort` (`6726`/`9222`) or MV3 cookie-bridge workarounds** — permanently prohibited; use shared `cdp-share` relay (`BU_CDP_URL=http://127.0.0.1:9333`).
12. **Retired `context/NEON_SELF_AUDIT.md` self-audits & duplicate plan files** — removed in Pre-Flight (`v3.1` protocol uses External Auditor `SubQ Savant 1.4 'Max' Effort`).

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- **Canonical Context Files:** `BHARATS_VERBATIM_PROMPTS.md` (root), `ACTIVE_PLAN.md` (root), `audit_log.md` (root), `context/AUDIT_LOOP_PROTOCOL.md`, `project intelligence.md` (`<= 35,000 B`), `project&session notes.md` (`<= 15,000 B`), `work areas/A..J` (CRLF, `bare_LF=0`, 0 HTML comments).
- **Hard Runtime Pass Criteria:**
  - `go vet ./...` (`0`), `go test ./...` (`10/10` PASS), `cd config && npm test` & `npx vitest run` (`41/41`, `323/323`), `python -m unittest discover -s tests` (`52/52` OK).
  - `go list -deps ./cmd/ti-core ./cmd/ti-mcp ./cmd/ti-bridge` shows `0` `net/http`, `0` `crypto/*`; PE `.data < 1 MiB`; all binaries `vcs.modified=false` matching committed SHA.
  - `ti-core.exe` idle `0.0 MiB / 0.0%`, active `< 50 MiB`; `ti-bridge.exe` `HWND=0` / `< 10 MiB`; `ti-mcp.exe` Peak WS/Private `< 24 MiB`.
  - Live `x-cloud-collector.yml` Bell Sync (`ok: true`, `sync_status: "ok"`), `x-bookmarks-collector.yml` watermark run, `linkedin-cloud-collector.yml` run, and `ti-core.exe sync-cloud` exit `0` with `PRAGMA quick_check = ok` and `0` FK violations.
  - Primary Auditor (`SubQ Savant 1.4 'Max' Effort`) scores **`>96`** on every locked and deliverable area.
