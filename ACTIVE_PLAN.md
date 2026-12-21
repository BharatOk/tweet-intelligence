# ACTIVE_PLAN — v2

> **Loop 1 Stage 3 Upgrade (2026-12-21):** Single canonical plan at repo root (zero duplicates). Upgraded from `v1` using live Loop 1 intelligence (`eric_jordan_room.md`, `EJ-1`–`EJ-5`) and targeted research (`research_findings.md`, `R-1`–`R-3`). Code baseline at start of Loop 1: `SOURCE_SHA c1427fa`, `BIN_SHA 0751605`, `PRE_FLIGHT_SHA d7ac962`.

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1` — **Agent GTM Intelligence Layer (`D-059`):** Desktop agents use `http://127.0.0.1:3011/mcp` (`D-122`, stdio fallback `bin/ti-mcp.exe`) to run manifest-first, budget-aware, sourced research across X (`device_follow` + Bookmarks), YouTube transcripts/Topic Boxes, X Media Vision, and LinkedIn posts/carousels — replacing manual scrolling.
  - `EG-2` — **Signal-Pure, Untruncated, Zero-Touch 24/7 Capture (`D-025`/`D-121`/`D-128`/`D-129`/`D-130`):** Full authored text (NoteTweets, threads, quotes, Articles, LinkedIn full posts/carousels/PDFs/reposts) + Vision-LLM-only media (`D-114`) captured automatically; mandatory X Bell Sync (`device_follow` only) + cookie self-heal via shared `cdp-share` relay (`127.0.0.1:9333`, zero prompt storms).
  - `EG-3` — **Invisible Footprint on an 8 GB Windows 11 Laptop (`D-110`/`D-123`/`D-125`):** `ti-core.exe` at **`0.0 MiB RAM / 0.0% CPU`** idle (60s auto-exit) and **`< 50 MiB`** active; `ti-bridge.exe` `HWND=0` and **`< 10 MiB`** WS; `ti-mcp.exe` **`< 24 MiB`** Peak WS/Private; zero `net/http` / `crypto/*` Go deps; PE `.data < 1 MiB`; zero visible console windows across all `\TweetIntel*` tasks; CLI concurrency capped at `1`.
  - `EG-4` — **Honest, Durable, Self-Healing Operations & UI (`D-027`/`D-086`/`D-104`/`D-130`):** Standalone localhost React dashboard (`http://127.0.0.1:3011/`, zero `chrome.*` requirement), verified SQLite `VACUUM INTO` daily backups (`>= 3x` disk guard, 7 retained), truthful error/auth-expiry surfacing (`BOOKMARKS_AUTH_EXPIRED`, never retry permanent 404s or captions-less YT videos), and immutable terminal run rows.
  - `EG-5` — **Empirical Truth Over Code Tests (`D-137`):** Every deliverable area verified live against `data/ti.sqlite`, `:3010`/`:3011`, `POST /mcp`, stdio `ti-mcp.exe`, live cloud workflows, and installed Windows tasks until Primary Auditor (`SubQ Savant 1.4 'Max' Effort`) scores **`>96`** on every locked and deliverable area.
  - **50x "Holy F*ck" Bar:** Bharat opens any desktop agent, asks a hard Shark Outreach / GTM question, and immediately gets a deeply grounded, source-cited synthesis spanning bell-ON X experts, bookmarked posts, scannable LinkedIn previews + carousels, visual slides (native MCP image blocks), and exact timestamped YouTube Topic Boxes with descriptions — while his 8 GB laptop stays silent, zero popups appear, and every pipeline heals/syncs unattended 24/7.
- **Locked & Deliverable Areas:** `Locked-1 (Intent & End-Goals Fidelity)`, `Locked-2 (ACTIVE_PLAN Fidelity & 50x Ambition)`, plus `A (X Capture & Mandatory Bell Sync/Bookmarks)`, `B (Run Lifecycle & Concurrency)`, `C (Core Engine & RAM/CPU)`, `D (YouTube Transcripts, Descriptions & Topic Boxes)`, `E (Retrieval & MCP Intelligence Layer)`, `F (Operations, Backups & Scheduled Tasks)`, `G (Protocol & Doc Hygiene)`, `H (Localhost Dashboard UI & Error Surfacing)`, `I (X Media & Vision Intelligence)`, `J (LinkedIn Full Posts & Multi-Image Cloud Intelligence)`.
- **Delta Ledger (`v1` -> `v2` — Anti-Rubber-Stamping Proof):**
  - `DL-2.1` (`EJ-1`, `R-3` -> `STEP-3.1.1`): Replace blind `[undescribed LinkedIn post, N words]` in `go/internal/search/research.go:2433` with normalized single-line ~220-rune preview excerpt + `[img:N vision]` badge + Go unit tests.
  - `DL-2.2` (`EJ-2`, `R-3` -> `STEP-3.1.2`): Close the `1` remaining watchlist tweet without embedding (`2126706557950034213`, `@cbwritescopy`, `partial`) so live `archive_status` reports `watchlist=0` missing embeddings.
  - `DL-2.3` (`EJ-3`, `R-1` -> `STEP-3.2.1`): Add zero-browser `account_screen_name` resolution via GraphQL `UserByRestId` (with `404` `queryId` self-heal, `404 != auth expiry`) to `scripts/x_notifications_watchlist.py` + Python `unittest` cases.
  - `DL-2.4` (`R-1` -> `STEP-3.2.2`): Add deterministic mocked-boundary Vitest UI E2E cases in `OverviewTab.bookmarks.test.tsx` proving `BOOKMARKS_AUTH_EXPIRED` triggers on `401`/`403`/expired and stays silent on `404`/`200`.
  - `DL-2.5` (`EJ-4`, `R-2` -> `STEP-3.3.1`): Safe zero-IP-block backfill for missing `videos.description` on complete YouTube videos (`concurrency=1`, `sleep-requests 0.75`, `5–10s` interval, no cookies, immediate circuit-break on `429`/`IpBlocked`).
  - `DL-2.6` (`EJ-5`, `R-3` -> `STEP-3.4.1`): Audit cold-wake `/health`, add clean `PRAGMA wal_checkpoint(PASSIVE)` on idle exit, and reconcile `probeHealthTimeout=500ms` / `probeReadTimeout=1500ms` across `work areas/C - core.md`, `E - retrieval-mcp.md`, and `F - operations.md`.
  - `DL-2.7` (`EJ-5`, `R-3` -> `STEP-3.4.2`, `STEP-3.4.3`, `STEP-3.4.4`): Rebuild all 3 Go binaries (`-ldflags="-s -w" -trimpath`, `vcs.modified=false`, `0` `net/http`/`crypto/*`, `.data < 1 MiB`), restart `ti-bridge.exe`, run full live `POST /mcp` proofs + Go/Vitest/Python suites + `ti-mcp` RAM proof, normalize CRLF, commit & push.
  - `DL-2.8` (`EJ-5` -> `STEP-3.1.3`): Add Go mixed-source golden retrieval & provenance unit test (`X` + `YouTube` + `LinkedIn` + `Bookmarks` + `Vision`, `prefer_recent` default, `0` `[undescribed LinkedIn post`).
  - `DL-2.9` (`R-1` -> `STEP-3.2.2`): Explicitly verify `BOOKMARKS_AUTH_EXPIRED` banner clears on `200` recovery without mutating live cookies.

## 1. Load-Bearing Assumptions & Inversion Register
| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| `cdp-share` (`127.0.0.1:9333`, `\CdpShareSupervisor`) stays the single upstream WS to Brave | Direct attaches to `DevToolsActivePort` (`6726`) trigger Brave Allow-prompt storms | `npx cdp-share status` (`running: true`, `noFocus: true`) + `:9333/json/version` HTTP `200` | Confirmed; `x_cookie_self_heal.py` fails closed to `BU_CDP_URL`/`:9333` only |
| `UserByRestId` GraphQL accepts public web Bearer + `X_AUTH_TOKEN` + `X_CT0` without `x-client-transaction-id` | `account_screen_name` stays `""` when `X_EXPECTED_ACCOUNT` is configured | Python unit tests covering `core.screen_name`, `legacy.screen_name`, `404` `queryId` refresh, `404 != auth expiry`, invalid `twid` | Fails gracefully (`""`) on non-auth `404`/error instead of breaking Bell Sync (`DL-2.3`) |
| `yt_dlp` paced single-threaded fetch retrieves YouTube descriptions without IP blocking | Missing descriptions stall or hit `429`/`IpBlocked` | Controlled batch with `concurrency=1`, `sleep-requests=0.75`, `5-10s` sleep, zero cookies, immediate `429` circuit-break | Live before/after count recorded; `0` new transcript errors (`DL-2.5`) |
| `watchlist=1` unembedded tweet (`2126706557950034213`) is `partial` rather than skipped `complete` | `backfill-vectors` skips it forever while `archive_status` still reports `watchlist=1` | Run `enrich-incomplete` and inspect exact row + `archive_status` | Verified & resolved to `watchlist=0` (`DL-2.2`) |
| Official `sqlite3.dll` + IVF16 + INT8 MiniLM + pure-TCP `httplite.go` keep RAM `< 50 MiB` active / `0.0 MiB` idle | 8 GB laptop slows down or triggers OOM/GC churn | `go list -deps` (`0` `net/http`, `0` `crypto/*`), PE `.data < 1 MiB`, 36-call `ti-mcp` `< 24 MiB`, `ti-core` idle `0.0 MiB` | Preserved across every binary rebuild (`DL-2.7`) |

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)

### Phase 1: Discovery, Intelligence & Evidence Gathering
- **Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room (`eric_jordan_room.md`):** `[EG-1, EG-5]` Completed with mandatory `Sources Checked` receipt table and `EJ-1`–`EJ-5`.
- **Sub-Phase 1.2 — Parallel External Research (`research_findings.md`):** `[EG-2, EG-3, EG-4]` Completed with `Research Job Manifest` (`R-1`–`R-3`).

### Phase 2: Architecture, Strategy & Deep Design
- **Sub-Phase 2.1 — End-Goal-First Structural Blueprint:** `[EG-1..EG-4]` Cloud orphan branch `cloud-x-feed` -> `ti-core.exe sync-cloud` -> `data/ti.sqlite` (WAL + FTS5 + `extra_vecs` + `tweet_media_fts`) -> `ti-bridge.exe` (`:3011` HTTP + `/mcp` + React dashboard UI) -> desktop agents.
- **Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening:** `[EG-2, EG-4]` Separate `probeHealthTimeout=500ms` (dial) vs `probeReadTimeout=1500ms` (read); `PRAGMA wal_checkpoint(PASSIVE)` on idle exit; `404 != auth expiry`; `D-114` Vision-only; `D-125` CLI concurrency=`1`; zero raw secrets.

### Phase 3: Build, Execution & Production Craft
- **Sub-Phase 3.1 — Retrieval, LinkedIn Previews & Embeddings (Areas E, J):**
  - **`STEP-3.1.1` (`DL-2.1`, `[EG-1]`):** Replace `[undescribed LinkedIn post, N words]` in `go/internal/search/research.go:2433` with ~220-rune normalized preview + `[img:N vision]` badge when `media_count > 0` + Go unit tests.
  - **`STEP-3.1.2` (`DL-2.2`, `[EG-1, EG-2]`):** Enrich/embed `2126706557950034213` (`@cbwritescopy`, `partial`) so live `archive_status` reports `watchlist=0` missing embeddings.
  - **`STEP-3.1.3` (`DL-2.8`, `[EG-1, EG-5]`):** Add Go mixed-source golden retrieval & provenance unit test (`X` + `YouTube` + `LinkedIn` + `Bookmarks` + `Vision`, `prefer_recent`, exact ref prefixes, `0` `[undescribed LinkedIn post`).
- **Sub-Phase 3.2 — X Identity Resolution & Auth-Expiry UI E2E (Areas A, H):**
  - **`STEP-3.2.1` (`DL-2.3`, `[EG-2]`):** Add `UserByRestId` `account_screen_name` resolution + `404` `queryId` self-heal (`404 != auth expiry`) in `scripts/x_notifications_watchlist.py` + Python `unittest` suite.
  - **`STEP-3.2.2` (`DL-2.4`, `DL-2.9`, `[EG-4]`):** Add deterministic mocked-boundary Vitest UI E2E tests in `extension/src/ui/components/OverviewTab.bookmarks.test.tsx` (`401`/`403`/expired banner, silent on `404`/`200`, clears on `200` recovery).
- **Sub-Phase 3.3 — YouTube Metadata Enrichment (Area D):**
  - **`STEP-3.3.1` (`DL-2.5`, `[EG-1, EG-4]`):** Run safe paced zero-cookie `yt_dlp` backfill (`concurrency=1`, `sleep-requests 0.75`, `5–10s` sleep, per-row commit, circuit-break on `429`/`IpBlocked`) for missing `videos.description` on complete videos (or API batch if key present).
- **Sub-Phase 3.4 — Health/WAL Parity, Build, Live Proofs & Hygiene (Areas B, C, F, G):**
  - **`STEP-3.4.1` (`DL-2.6`, `[EG-3, EG-4]`):** Verify non-blocking `/health`, add/wire `PRAGMA wal_checkpoint(PASSIVE)` on idle exit, and reconcile `work areas/C`, `E`, and `F` timeout wording with Go source (`probeHealthTimeout=500ms`, `probeReadTimeout=1500ms`).
  - **`STEP-3.4.2` (`DL-2.7`, `[EG-3, EG-5]`):** Rebuild `bin/ti-core.exe`, `bin/ti-mcp.exe`, `bin/ti-bridge.exe` (`-ldflags="-s -w" -trimpath`, `0` `net/http`/`crypto/*`, `.data < 1 MiB`, `vcs.modified=false`) and restart `ti-bridge.exe` (`HWND=0`, WS `< 10 MiB`).
  - **`STEP-3.4.3` (`DL-2.7`, `[EG-5]`):** Run live `POST http://127.0.0.1:3011/mcp` proofs (`search` LinkedIn, `search`/`whats_new` bookmarks, `daily_brief`, `read_media` native image block, `archive_status` `watchlist=0`), full Go/Vitest/Python suites, 36-call `ti-mcp.exe` RAM `< 24 MiB`, `ti-core` idle `0.0 MiB`, `PRAGMA quick_check = ok`, `0` FK violations.
  - **`STEP-3.4.4` (`DL-2.7`, `[EG-5]`):** Normalize CRLF (`bare_LF=0`), verify `0` HTML comments on living docs and byte caps (`project intelligence.md <= 35,000 B`, `project&session notes.md <= 15,000 B`), commit, push to `origin/master`, and report exact SHA + empirical table.

### Phase 4: Independent Subagent Empirical Verification
- **Sub-Phase 4.1 — Deliverable vs. `ACTIVE_PLAN` Subagent Audit:** `[EG-5]` Independent verifier audits every step in `v2` against live runtime and writes PASS/FAIL proof table into `audit_log.md` during Stage 4.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)
1. **Cloud X scraping with raw personal cookies on datacenter IPs without TLS impersonation** — replaced by Apify + `curl_cffi` impersonation.
2. **Brave extension polling for X Bookmarks (`D-128` override)** — permanently disqualified.
3. **Offline DPAPI decryption of Brave v20 app-bound `Cookies` SQLite DB** — blocked by Chromium v20 ABE.
4. **Public Nitter / XCancel / RSS.app** — empirically dead.
5. **Tuning Python/DuckDB alone for `< 50 MiB` active RAM** — replaced by zero-CGo Go + official `sqlite3.dll` + IVF16 + INT8 MiniLM.
6. **Go `net/http` / `crypto/*` imports in `ti-core`/`ti-mcp`/`ti-bridge`** — avoid 32.96 MiB FIPS DRBG `.data` BSS.
7. **GitHub Actions native `schedule:` cron alone** — Cloudflare Worker `ti-x-cloud-cron` drives `workflow_dispatch`.
8. **Full-scan FTS5 deletes** — replaced by indexed `fts MATCH` subquery.
9. **Audio-transcription fallback for captions-less YouTube videos (`D-086`)** — terminal statuses never retried.
10. **Windows OCR (`D-114`)** — Vision LLM only.
11. **Direct connects/probes to Brave `DevToolsActivePort` (`6726`/`9222`) or MV3 cookie bridges** — prohibited; use `cdp-share` `127.0.0.1:9333`.
12. **Retired `context/NEON_SELF_AUDIT.md` & duplicate plan files** — removed in Pre-Flight (`v3.1` uses External Auditor `SubQ Savant 1.4 'Max' Effort`).
13. **Blind `[undescribed LinkedIn post, N words]` manifest placeholder (`DL-2.1`)** — replaced by deterministic ~220-rune preview + `[img:N vision]` badge.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- **Deliverable Header:** `# Tweet Intelligence — v2`
- **Canonical Docs:** `BHARATS_VERBATIM_PROMPTS.md`, `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v2`), `audit_log.md`, `eric_jordan_room.md`, `research_findings.md`, `context/AUDIT_LOOP_PROTOCOL.md`, `project intelligence.md` (`<= 35,000 B`), `project&session notes.md` (`<= 15,000 B`), `work areas/A..J` (CRLF, `bare_LF=0`, `0` HTML comments).
- **Hard Pass Criteria:** `go vet ./...` (`0`), `go test ./...` (`100%` PASS), `npx vitest run` (`100%` PASS), `python -m unittest discover -s tests` (`100%` OK), `0` `net/http`/`crypto/*` Go deps, PE `.data < 1 MiB`, `vcs.modified=false`, `ti-bridge` `HWND=0` / `< 10 MiB`, `ti-mcp` `< 24 MiB`, `ti-core` idle `0.0 MiB`, live `archive_status` `watchlist=0` missing embeddings, live LinkedIn manifest `0` `[undescribed LinkedIn post`, `PRAGMA quick_check = ok`, `0` FK violations, Primary Auditor `>96` on all areas.
