# Neon Self-Audit Loop 12

- **Audited Commit SHA**: `2d7d0dbc6fe7d7fa79d41c675f7561e7c418a81c` (Wave 71, 3-way synced VM == GitHub `origin/master` == Laptop)
- **Audit Date**: 2026-12-17 / 2026-12-18 IST
- **Auditor**: Neon (Gemini — independent empirical adversarial audit, `D-124` / `D-126`)
- **Overwrite-in-Place Law**: Per Bharat's explicit directive (2026-12-18 IST), this file **always holds ONLY the latest Neon Self-Audit loop**. Every new self-audit loop overwrites this file completely; previous self-audit prose is not retained here (compact numeric loop history lives in `context/AUDIT_LOOP_LOG.md`).
- **Release Gate (`D-127`)**: NOT MET — 0/10 areas at 2x consecutive honest 10/10 across both Neon and DeepSeek 4.1 Flash (`max`). Continuing automatically into Wave 72 -> Loop 13.

## Honest Empirical Scorecard (Loop 12)

| Area | Domain | Neon Loop 12 Score | Status vs 2x 10/10 Gate | Primary Proven Gaps |
|---|---|---:|---|---|
| **A** | X Cloud Capture & Watchlist Sync | **8.5 / 10** | Open | Live `origin/cloud-x-feed:feed.json` (2026-12-17T20:19:28Z) polled `32/32` handles (`779` records) but `collector_status=degraded_partial` with `7` FxEmbed `403` errors; `D-128` remote GitHub Actions X Bookmarks collector not yet built. |
| **B** | SQLite Engine, Migrations & Reconciliation | **9.5 / 10** | Open | `reconcile-db -dry-run` `total_changes: 0`, `unregistered_media_tweets: 0`, Go `8/8` PASS; docked for `16` watchlist `keep` tweets with `posted_ts IS NULL` (`unknown date`), `3+1` `ai_class IS NULL` rejection-rationale summaries, and `30m` vector backfill lag. |
| **C** | LLM / Vision Pipeline & Media Intelligence | **9.2 / 10** | Open | `D-125` CLI concurrency=1 cap live, `@danielfazio` 6/6 photos downloaded; docked for selfie/video-call still passing `isLowSignalVisionSummary` and `ai_class IS NULL` rejection-rationale leakage. |
| **D** | YouTube Channel Monitoring & Transcripts | **9.3 / 10** | Open | Transcript pipeline and `research(["GrUOsnuAFXI"])` footer clean; docked for stale `tharrowofapollo` / `tayloraharen` YT mapping and `related_content` bare `youtube:<vid>` lookup miss. |
| **E** | Retrieval & Local MCP Server | **8.4 / 10** | Open | Matches DeepSeek Loop 12 Area E (`8.4/10`, 0 P0s): 22/22 HTTP 200, `ti-mcp.exe` `18.45–22.02 MiB`. Docked for 3 P1s (broad `search` vision-dominated `8/8 [vision]`; `whats_new(7d)` `ai_class IS NULL` rejection-rationale summaries; `related_content` bare `youtube:<vid>` miss via `SeedSource+"#%"`) + 8 P2s. |
| **F** | Windows Ops, Zero-Window Tasks & Bridge | **9.2 / 10** | Open | 8 zero-window tasks, `ti-bridge.exe` `HWND=0` `3.4 MiB`, isolated `ti-core.exe` auto-exits in `60.15s` to `0.0 MiB`; **empirically proven bug** in `go/cmd/ti-bridge/main.go:265-266` where passive `GET /health` unconditionally calls `ensureUpstreamReady()`, waking sleeping `ti-core.exe`. |
| **G** | Chrome Extension Dashboard UI | **9.3 / 10** | Open | Vitest `65/65` files (`788/788` PASS); docked pending `D-129` `LinkedInTab.tsx` (matching YouTube tab UX) and X Bookmarks visibility. |
| **H** | Living Context & Audit System | **9.5 / 10** | Open | All Wave 72 protocol/plan/touching docs + `NEON_SELF_AUDIT.md` overwrite law staged and verified; docked until committed/3-way synced (`D-119`) and full Loop 12 B/C/F/H + A/D/I scores are recorded. |
| **I** | Binary Purity, Security & Performance | **9.8 / 10** | Open | All 3 Go binaries `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB` (`148,992 B` / `136,192 B` / `76,800 B`), live `/mcp` `OPTIONS` Origin echo PASS. |
| **J** | LinkedIn Cloud Experts (`D-129`) | **0.0 / 10** | New Scope | Fully researched & planned (`context/LINKEDIN_INITIAL_PLAN.md` v1.0, `work areas/J - linkedin.md`); implementation (`harvestapi/linkedin-profile-posts`, `linkedin-cloud-collector.yml`, SQLite/MCP, `LinkedInTab.tsx`, seeded with `nick-abraham` & `outboundphd`) queued for Wave 72. |
| **X-BM** | X Account Bookmarks (`D-128`, Remote GH Worker) | **0.0 / 10** | New Scope | Plan v1.1 locked (`context/X_BOOKMARKS_INITIAL_PLAN.md`, Brave polling explicitly rejected); remote GitHub Actions + `curl_cffi` collector + `sync-cloud` `is_bookmarked=1` queued for Wave 72. |

## Empirically Verified Findings (Wave 72 Fix Queue)

1. **[Area F — P1] `ti-bridge.exe` Passive `/health` Wakes Sleeping `ti-core.exe`**: `go/cmd/ti-bridge/main.go:265-266` calls `b.ensureUpstreamReady()` unconditionally on `GET /health`. Passive health probes should report bridge readiness + core sleep state without waking `ti-core.exe`.
2. **[Area E — P1] Broad `search` Vision Saturation**: Broad GTM `search` queries return `8/8 [vision]` hits, crowding out primary text/tweet/YouTube chunks. Cap vision hits per query (e.g., `<= 3` or `<= 40%`).
3. **[Area E/B/C — P1] `whats_new(7d)` Leaks `ai_class IS NULL` Rejection Rationales**: `3+1` unclassified rows with rejection-rationale summaries surface in `whats_new`. Filter out `ai_class IS NULL` rejection rationales and clean existing rows in `reconcile-db`.
4. **[Area E/D — P1] `related_content` Fails on Bare `youtube:<vid>`**: `go/internal/search/research.go` matches `SeedSource+"#%"`, missing chunk keys shaped `youtube:<vid>:en:true#0`. Fix prefix matching to cover `SeedSource+":%#%"`.
5. **[Area E/B/C/D — P2 Batch]**: Backfill `posted_ts` for 16 watchlist `keep` tweets (`unknown date`), reduce 30m vector backfill lag, stop printing `rel 1.00` on `[vision]` hits, tighten `isLowSignalVisionSummary` for selfies/video calls, dedupe `daily_brief` RT-origin summaries, fix `list_experts` curated names & `tayloraharen`/`tharrowofapollo` YT mapping, trim 6.5s cold start, and tighten legacy overlapping tool descriptions.
6. **[Area A — P2] FxEmbed 403 Partial Degradation**: `7` handles hit FxEmbed `403` in the 2026-12-17T20:19:28Z `cloud-x-feed` run; harden fallback/retry path.
7. **[Area J + D-128 — New Features]**: Implement remote GitHub Actions X Bookmarks collector (`D-128`) and LinkedIn Cloud Experts pipeline + Extension `LinkedInTab.tsx` (`D-129`).
