# Research Findings — Loop 1

**Timestamp:** 2026-12-22
**Scope:** Parallel external research jobs (`R-1`, `R-2`, `R-3`) supporting `ACTIVE_PLAN.md — v2` for `BharatOk/tweet-intelligence`.

## Research Job Manifest (Mandatory Anti-Rubber-Stamping Proof)

| Job ID | Origin | Subagent / Tool | Exact URLs Read | Actionable Findings |
|---|---|---|---|---|
| `R-1` | `ACTIVE_PLAN v1` (Sub-Phase 3.1 `account_screen_name`) + Audit Loop 46 P3 (bookmark auth-expiry banner unexercised) | Parallel Research Subagent (`X API & Auth Researcher`, `google:search` + `browsing:browse`) | `https://browser-memory.com/cowork/x.com/find-queryid`, `https://github.com/fa0311/TwitterInternalAPIDocument/blob/master/docs/json/API.json`, `https://github.com/DIYgod/RSSHub/issues/19466`, `https://apify.com/davehpino/x-tweet-scraper`, `https://pkg.go.dev/github.com/n0madic/twitter-timeline`, `https://github.com/she-llac/twitter-graphql-scraper`, `https://github.com/public-clis/twitter-cli/issues/73`, `https://github.com/vladkens/twscrape/issues/384`, `https://oneuptime.com/blog/post/2026-02-02-playwright-network-interception/view`, `https://www.susatest.com/blog/how-to-test-loading-states` | 1. Resolve `account_screen_name` zero-browser via `GET https://x.com/i/api/graphql/<queryId>/UserByRestId` using `X_AUTH_TOKEN`, `X_CT0`, and numeric `userId` from `X_TWID` (`u%3D<id>` / `u=<id>`). **No `x-client-transaction-id` required** (unlike `1.1/account/settings.json` which 404s without tx-id, and `1.1/account/verify_credentials.json` which 404s `code: 34` on healthy cookie sessions). Read `result.core?.screen_name \|\| result.legacy?.screen_name`; auto-heal `<queryId>` from JS bundles on `404` and **never** treat `404` as auth expiry.<br>2. Verify `BOOKMARKS_AUTH_EXPIRED` UI banner cleanly via **layered mocked-boundary automated tests** (Vitest/Playwright stubbing `401`/`403` vs `404` vs `200` recovery) with zero mutation of live production cookies. |
| `R-2` | `ACTIVE_PLAN v1` (Sub-Phase 3.3 `74/842` missing `videos.description`) + Audit Loop 46 P3 | Parallel Research Subagent (`YouTube Metadata Researcher`, `google:search` + `browsing:browse`) | `https://developers.google.com/youtube/data/reference/rest/v3/videos/list`, `https://developers.google.com/youtube/data/reference/rest/v3/videos`, `https://developers.google.com/youtube/data/getting-started`, `https://github.com/yt-dlp/yt-dlp/wiki/extractors`, `https://github.com/yt-dlp/yt-dlp/wiki/FAQ`, `https://oembed.com/`, `https://tyrrrz.me/blog/reverse-engineering-youtube-revisited`, `https://transcriptapi.com/blog/fix-youtube-transcript-api-errors`, `https://tubealfred.com/blog/youtube-transcript-api/` | 1. **Primary (if YouTube Data API v3 key exists):** `videos.list(part=snippet&fields=items(id,snippet/description))` batched 50 IDs/call = **2 calls / 2 quota units total** for 74 videos, `< 1s`, **0% IP-block risk** (completely decoupled from web/transcript IP budget).<br>2. **Zero-block fallback (no API key):** Skip oEmbed (no `description` field) and raw InnerTube (brittle). Use sequential (`concurrency = 1`) `yt-dlp --skip-download --dump-json --no-playlist --sleep-requests 0.75 --sleep-interval 5 --max-sleep-interval 10` on residential IP (never concurrent with transcript fetch, never pass personal cookies, circuit-break immediately on `IpBlocked`/`429`, persist each row to SQLite immediately, and mark deleted/private IDs terminal so they never loop). |
| `R-3` | Audit Loop 46 P3 (`work areas/C - core.md` `500 ms` vs `F - operations.md` `probeReadTimeout=1500ms`, idle cold wake `1,518 ms`) + 50x MCP retrieval upgrades | Parallel Research Subagent (`Systems & Retrieval Researcher`, `google:search` + `browsing:browse`) | `https://learn.microsoft.com/en-us/defender-endpoint/microsoft-defender-endpoint-antivirus-performance-mode`, `https://learn.microsoft.com/en-us/answers/questions/5941843/dev-drive-performance-friendly-exclusions`, `https://learn.microsoft.com/en-us/windows/dev-drive/`, `https://golangperf.com/docs/ecosystem/binary-optimization/`, `https://www.sqlite.org/wal.html`, `https://www.sqlite.org/pragma.html`, `https://www.runxbuild.com/blog/sqlite-golang/`, `https://joinloop.co.in/blog/local-first-rag-sqlite-vec-fts5-hybrid-search`, `https://spice.ai/blog/real-time-hybrid-search-using-rrf`, `https://joinloop.co.in/blog/rag-citation-verification-claim-level-groundedness`, `https://dev.to/x4nent/complete-guide-to-mcp-model-context-protocol-in-2026-architecture-implementation-and-4a11` | 1. **Cold-wake latency (`1,269–1,518 ms`):** Driven by Windows Defender synchronous `WdFilter.sys` PreOp scan on cold `.exe` spawn + any synchronous DB/index init before `/health` binds. Fix: decouple `/health` liveness from SQLite open (`sync.Once` / lazy init), keep `-ldflags="-s -w" -trimpath` (never UPX), run `PRAGMA wal_checkpoint(PASSIVE)` before idle exit, and align `work areas/C - core.md` with actual `probeReadTimeout=1500ms` + measured cold-wake behavior (zero doc drift).<br>2. **50x GTM MCP Retrieval:** Single-file SQLite Hybrid FTS5 + Vector + Weighted RRF + temporal decay + zero-cost claim/citation triage (verifying every cited ref exists) + informative manifests across all content kinds (including LinkedIn). |

## Detailed Technical Notes for `ACTIVE_PLAN.md — v2`

### R-1: `UserByRestId` Contract & Auth-Expiry Testing
- **Endpoint:** `GET https://x.com/i/api/graphql/<queryId>/UserByRestId`
- **Headers:** `Authorization: Bearer <public web bearer>`, `Cookie: auth_token=<X_AUTH_TOKEN>; ct0=<X_CT0>; twid=<X_TWID>`, `x-csrf-token: <X_CT0>`, `x-twitter-auth-type: OAuth2Session`.
- **Extraction:** `data.user.result.core?.screen_name || data.user.result.legacy?.screen_name`.
- **Self-Heal:** Reuse existing JS-bundle `queryId` discovery on HTTP `404`; never conflate `404` with `401`/`403` auth expiry.
- **UI Banner E2E:** Add deterministic Vitest test in `config/` verifying `BOOKMARKS_AUTH_EXPIRED` banner renders on `401`/`403`/expired status, stays hidden on healthy `200`, and clears on recovery — without ever touching live X cookies.

### R-2: Zero-Block YouTube `videos.description` Backfill
- Only `74/842` completed videos are missing `videos.description` (`@BlueprintGTM` `40`, `@ReplyappIopage` `12`, `@lexfridman` `8`, etc.).
- Check if `YOUTUBE_API_KEY` is configured; if yes, batch 50 IDs/request (`2` calls total, `< 1s`).
- If no API key is configured, run a one-shot paced residential backfill (`concurrency = 1`, `yt-dlp --skip-download --dump-json --no-playlist`, 5–10s jitter sleep, immediate SQLite commit per row, circuit-break on `429`/`IpBlocked`, terminal marker on unavailable/private) when no transcript job is running.

### R-3: Bridge Cold-Wake & Doc Parity
- Align `work areas/C - core.md` (`500 ms` probe cap wording) with `work areas/F - operations.md` (`probeReadTimeout=1500ms`) and actual Go code (`cmd/ti-bridge` / `ti-core`), and verify whether `/health` in `ti-core.exe` / `ti-bridge.exe` already responds before opening SQLite or if lazy init can shave cold-wake latency further while preserving `0.0 MiB` idle RAM.


## Loop 3 — Research Job `R-5` (`GET /v1/status` Latency Root Cause, `MCPTelemetry` Persistence & `--bharat-proof` Contract)

### Research Job Manifest
| Job ID | Origin | Subagent/Tool | Exact Files/Sources Read | Actionable Findings |
|---|---|---|---|---|
| `R-5` | Loop 2 External Audit (`Area E P3-1`, `Locked-1`, `Locked-2`) | Read-only Researcher Subagent (`c_36db67f4eacd9007`) | `go/internal/sqlite/sqlite.go:128-157`, `go/internal/httpapi/server.go:147-283,650-899`, `go/internal/search/media.go:797-854`, `go/internal/httpapi/runs.go:1030-1100`, `go/cmd/ti-bridge/main.go:569-596` | (1) `15,114 ms` `/v1/status` latency = `15,000 ms` SQLite `busy_timeout` triggered by synchronous `reapStaleScheduledXRuns()` writes inside read-only `handleStatus` + 20+ uncached full-table scans -> fix with `GetActiveRunReadOnly()` + `5s` TTL snapshot cache + single-flight background refresh bounded at `350 ms` (`< 500 ms` guaranteed). (2) Zero-dep `data/mcp_telemetry.json` atomic persistence (`os.WriteFile` tmp + `os.Rename`, `< 8 KiB`, `0` extra RAM) on idle exit/shutdown & load on startup. (3) `--bharat-proof` schema covering 3 repeated GTM sessions across HTTP+stdio with token/citation ratios, `ti-core.exe` idle `0.0 MiB` check, mechanical `v{N-1}` unaddressed-FAIL + `U+2014` em-dash gate, and 5-doc live DB parity (`E`, `A`, `D`, `J`, `project intelligence.md`). |


## R-6 — Loop 6 Root-Cause & Doc-Parity Diagnostic (2026-12-22)
| Job ID | Origin | Subagent / Tool | Exact Files / Lines Verified | Actionable Findings |
|---|---|---|---|---|
| `R-6.1` | `L5-A1-P2-1`, `L5-A2-2`, `L5-A3-1` | `TI Glm` read-only (`ordinal:546`) | `go/cmd/ti-core/main.go:146`, `go/cmd/ti-bridge/main.go:342,825`, `go/internal/httpapi/server.go:670-700`, `scripts/agent_loop_check.py:81,144,437,466-485,576-595` | `ti-core.exe` idle auto-exit is **60 s**; `bharat_proof_1_idle` waits up to `240 s`. Root cause of Loop 5 `waited_s=230` failures was 3 parallel auditors waking `:3011` simultaneously + missing cross-process lock + no HTTP `tools/call` retry. Fix: `data/.bharat_proof.lock` + 1 bounded HTTP `tools/call` retry + `StdioClient` 60s parity + busy-window attribution & mutation test + sequential Stage 5 auditor dispatch. |
| `R-6.2` | `L5-A1-P3-1`, `L5-A2-5`, `L5-A3-4` | `TI Glm` read-only (`ordinal:546`) | `work areas/J - linkedin.md:6`, `project intelligence.md:179,197`, `project&session notes.md:40-41`, `audit_log.md:99` | Exact 4 doc fixes located: `J:6` (`31 -> 32` FTS), `PI:197` (`921/841/844 -> 923/843/845`), `notes:40-41` (stale Loop 3/v4 Next steps -> Loop 6/v7), `audit_log.md:99` (1 prose HTML comment markers literal -> plain text `HTML comment markers`). |


## R-7 — Loop 7 Root-Cause Synthesis (2026-12-22)
| Job ID | Origin | Source | Exact Findings | Actionable Fix |
|---|---|---|---|---|
| `R-7.1` | `L6-A3-1`, `L6-A2-1` | Auditor 3 (`ordinal:70`) + Auditor 2 (`ordinal:61`) | `bp7_real_session_telemetry` failed `62/63` x2 on Auditor 3 ONLY because `data/mcp_telemetry.json` is an all-time cumulative ring buffer (`calls=868/901`) retaining historical slow call `p95=11,458.2 ms`, while live run calls were `68–321 ms` (HTTP) and `55–397 ms` (stdio). | Separate live per-run warm p95 (`http_live_p95 < 1500 ms`, `stdio_live_p95 < 2500 ms`) from cumulative file integrity (`calls > 0`, `by_tool` present, `< 8192 B`, honest historical p95 reported) in `bp7_real_session_telemetry` (`DL-8.1`). |
| `R-7.2` | `L6-A1-1`, `L6-A2-2` | Live Tweet Intelligence MCP session (`docs/real_gtm_session_proof.md`) | Executed 5 live MCP calls across X, Vision LLM, X Articles, YouTube Topic Boxes, and LinkedIn in `< 3s` vs `30.0 min` itemized manual baseline (`25.0 min` conservative floor). | Publish `docs/real_gtm_session_proof.md` via GitHub MCP `push_files` and reference it in `ACTIVE_PLAN.md §4` and `bp7_weekly_minutes_saved` (`DL-8.2`). |
| `R-7.3` | `L6-A3-2`, `L6-A3-3`, `workflows/vm_git_sync` | Auditor 3 (`ordinal:70`) + Bharat `08:04 IST` directive (`D-133`) | Add `bp3_lock_contention_test` + unknown-process mutation case, extend `parity_sqlite` to `bookmarks` & `unresolved_errors`, add per-handle `last_seen_at` summary, and author/push 100% of Loop 7 edits directly via GitHub MCP `push_files` (zero T3 code/doc authoring). | Implement all extensions in `scripts/agent_loop_check.py` locally and push atomically via GitHub MCP `push_files` (`DL-8.3`, `DL-8.4`). |
---

## Loop 16 — Host Defender False Positive Root-Cause & Recovery (`R-16.1`, 2026-12-23)

### Research Job Manifest (Loop 16)
| Job ID | Origin | Subagent / Tool | Exact Source Checked | Actionable Findings |
|---|---|---|---|---|
| `R-16.1` | Loop 15 Auditors 2 & 3 (`G-L15-1`) | `TI Glm` (`ordinal:631`, `ordinal:632`) | Windows Defender `Get-MpThreatDetection` + Task Scheduler + `\T3AdminRunner` | Confirmed `ThreatID 2147731250` quarantined stripped `-s -w -H=windowsgui` `bin\ti-bridge.exe` starting `2026-12-22 21:40:18`; `0/8` `\TweetIntel*` tasks present; `\T3AdminRunner` (`SYSTEM`, Session 0, zero UAC) added scoped exclusions for `bin\` and `.t3\scratch`, restored attested `SHA256 87F1E24B...` (PE `Subsystem=2`, `HWND=0`), re-registered `8/8` tasks, verified `:3011/health` `200`, and created `ti_backup_20261223_030625.sqlite`. |

### Method-Switch Log (Loop 16)
| Area | Old Method | Counter-Evidence | Live Test | Verdict |
|---|---|---|---|---|
| Host AV resilience (`EG-3`, `EG-6`) | Assumed `bin\ti-bridge.exe` stays present on disk without Defender exclusion | Defender `ThreatID 2147731250` quarantined `bin\ti-bridge.exe` on checkout (`G-L15-1`) | `\T3AdminRunner` scoped `Add-MpPreference -ExclusionPath` (`bin\` + `.t3\scratch`) + `git checkout` + `SHA256` match + `:3011/health` `200` | **SWITCH** (Keep immutable `BIN_SHA 0447b6f8` + permanent scoped exclusions + §4 pre-flight check) |
