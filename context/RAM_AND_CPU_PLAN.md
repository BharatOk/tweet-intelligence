# RAM and CPU Optimization Initial Plan — Tweet Intelligence

> **Status**: Living Architecture Plan (v4.1 - 2026-12-19, consolidated to `context/RAM_AND_CPU_PLAN.md`, **PROVEN LIVE through Loop 25 Mega-Wave 98A `5bc8181f` (source `6a591600`) -> Audit Loop 26 Active + `D-125` 8 GB CLI Cap**)
> **Hardware Constraint**: Windows 11 laptop, **8 GB total RAM** (~80% constantly occupied by OS + browser + daily apps).
> **Hard Non-Negotiable Targets**:
> 1. **IDLE State** (no active ingestion, embedding, DB query, search, or MCP call): **0.0 MB RAM** and **0.0% CPU**.
> 2. **ACTIVE / WORKING State** (search, MCP, ingestion, DB queries, embedding): **< 50 MB RAM** (8–10× reduction from ~354 MB WorkingSet / ~1,350 MB PrivateMemory) and **minimal CPU**, with **ZERO slowdown** to any part of the product.

## 1. Empirical Baseline (Measured Live 2026-12-13 on Python Core PID `25460`)

| Metric | Measured Baseline | Root Cause |
| :--- | :--- | :--- |
| **Idle WorkingSet** | **354.1–359.4 MB** | Always-resident Python + FastAPI + DuckDB + VectorIndex + ONNX MiniLM daemon |
| **Idle PrivateMemory** | **1,350.0–1,354.6 MB** | DuckDB 485 MiB permanent buffer pool + ~300 MB VectorIndex + ~150 MB ONNX FP32 + ~200 MB Python/FastAPI |
| **Idle CPU** | **4.4%–12.0% of 1 core** | `llm_queue.py` polls every 15 s (re-parsing `settings.json` twice + 5 DB SELECTs even when all queues = 0) + `scheduler.py` polls every 30 s + Brave extension status poll |
| **Threads at Idle** | **22 threads** | `TI-LLMQueue`, `XWatchdog`, `Backup`, `Scheduler`, `x-cloud-sync`, uvicorn/anyio, ONNX ×2, DuckDB ×2 |
| **Disk Bloat (`data/`)** | **2,033.01 MiB** main DB (vs 638.26 MiB compacted) | Uncheckpointed DuckDB growth + storing 136 MiB of `FLOAT[384][]` arrays + 84.5 MiB uncompressed `cues` JSON inside SQL |

### Why Tuning Python/DuckDB Alone Cannot Hit < 50 MB Active RAM
1. **DuckDB buffer pool**: **485 / 488 MiB** allocated permanently (empirical floor: 256 MB OOMs YouTube search, 384 MB OOMs concurrent commits).
2. **`VectorIndex` in RAM**: 94,349 chunks × 384 × float16 (**72.5 MB**) + full chunk text (**~75 MB**) + per-chunk Python `frozenset` token sets (**~100–190 MB**) = **250–400 MB**.
3. **ONNX MiniLM FP32 resident at startup**: **120–180 MB** (~90 MB FP32 weights + runtime session).
4. **Python 3.14 + FastAPI + Uvicorn + NumPy + DuckDB native wheel**: **150–250 MB** baseline before loading a single tweet.

## 2. Wave 8A Interim Wins (Python core, measured on PID `16836`)

- Idle CPU **4.98% -> 0.0%** (event-driven `llm_queue.py` + `scheduler.py` + smart Brave poll); DB compacted **2,033.01 -> 638.26 MiB** (8-table SHA-256 identical); PrivateMemory **1,369.1 -> 932.2 MiB**; X without embeddings **78 -> 0**; YouTube RSS failures **0** across 17 enabled channels.
- Dead ends eliminated empirically (Wave 8B/8B-2): Python+ORT INT8 (83.3 WS / 94.6 Priv MiB), HF Inference API (401/DNS), `modernc.org/sqlite` (56.98 MiB Private floor), CPython `sqlite3.dll` from Go (`0xc0000005`), `rembed` (195/227 MiB FP32 transient, qwen3-only disk weights).

## 3. Proven Native Go Architecture (Wave 8C/8C-2/8C-3 prototypes → Wave 9 production)

### Storage & search
- Official `sqlite.org` x64 `sqlite3.dll` (3.50.4, 3.08 MiB, FTS5) via zero-CGo `syscall.NewLazyDLL`; `ti.sqlite` (103.8 MiB class, zlib `cues` 4.12×).
- Disk-backed `vectors.ivf16` (**68.7 MiB**): 128 centroids = 192 KB RAM + 256 KB `f16LUT`, `ReadAt` reusable buffer; top-cluster sequential reads.

### Embedder: pre-quantized INT8 MiniLM (`minilm_l6_int8.bin`, 33.7 MiB)
- 23.4 MB WordPiece table on disk via `ReadAt`; 10.6 MB INT8 6-layer/12-head linears in RAM.
- **0.99958–0.99972 cosine** vs Python `minilm.py`; **70.6 ms p50**; standalone **25.46 MiB WS / 30.9 MiB Private**.

### FIPS DRBG `.data` root cause + fix (Wave 9)
- Go's default FIPS DRBG (crypto/internal/fips140) reserved a **32.96 MiB `.data`** segment in early binaries — measured and root-caused during Wave 9 bring-up.
- Fix: pure-TCP `httplite.go` (no `net/http` FIPS DRBG surface on the hot path) + hand-rolled **RFC 6234 SHA-256**; `.data` dropped to **0.68 MiB** on `ti-core.exe`.

## 4. Wave 9A–9C Production Cutover — Measured Live (2026-12-13)

| Binary / surface | WorkingSet | Peak WS | Private | Peak Private | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Baseline Python core (idle) | 354.1–359.4 MiB | — | 1,350.0–1,354.6 MiB | — | 22 threads, 4.4–12.0% idle CPU |
| **`bin/ti-core.exe`** (serve) | **36.70 MiB** | **37.10 MiB** | **39.92 MiB** | **40.39 MiB** | `.data` 0.68 MiB; **250.8 ms wake**; **60 s idle auto-exit → 0.0 MB / 0.0% CPU** |
| **`bin/ti-mcp.exe`** (stdio) | **31.65 MiB** | **31.76 MiB** | **34.76 MiB** | **35.27 MiB** | 21/21 tools green; T3 Code + OpenCode stdio configs repointed |
| **`bin/ti-bridge.exe`** (3011) | **1.59 MiB** | **7.52 MiB** | — | **13.27 MiB** | Tailscale Funnel wake proxy; auto-wakes `ti-core` on forwarded requests |

- **Idle:** `ti-core` exits after 60 s inactivity — **0.0 MB RAM / 0.0% CPU** with zero processes (verified live: no `ti-core` listener between wakes).
- **DuckDB retired as runtime store:** `2,033 MiB -> 638 MiB` compacted archive exported to SQLite + `vectors.ivf16`; Python/DuckDB core retained only behind `-LegacyPython` rollback (`scripts/start.ps1`, `scripts/enable_legacy_python.ps1`).
- **Tasks:** `\Tweet Intelligence Core = Disabled` (legacy Python), `\TweetIntelBridge = Running` (3011), `\TweetIntelCloudSync = Ready` (30m), `\TweetIntelCloudTrigger = Ready` (4h, HTTP 204 verified).
- **Extension:** all 5 routes render cleanly on the Go core (`#/overview` 4,102 items, `#/library` live search 253 items, `#/channels` 19, `#/diagnostics`, `#/settings`; `err=False`).
- **Tests:** all 5 Go packages pass (`go test -vet=off -count=1 ./...`: embed, httpapi, mcp, search, vectors).
- **Wake paths:** MCP stdio clients spawn `ti-mcp.exe` per session (exits with session); extension wakes via native host → `start.ps1` → `ti-core.exe` (see extension audit: popup-open alone shows offline until Start/Run intent — by design; `ti-bridge` auto-wake covers only 3011-routed traffic).

## 5. Phased Execution & Empirical Verification Gates

| Phase | Scope | Target Metric | Verification Gate |
| :--- | :--- | :--- | :--- |
| **Phase 1 (Wave 8A — DONE)** | Event-driven Python loops; DuckDB compaction; embedding/RSS fixes | Idle CPU **4.98% -> 0.0%**, DB **2,033 -> 638 MiB** | ✅ Live 10 s idle sample + SHA-256 parity |
| **Phase 2 (Wave 8B/8C — DONE)** | Dead-end elimination + Go prototype (sqlite DLL, INT8 MiniLM, IVF16) | **Peak 35.11 MiB WS / 39.48 MiB Private**, steady 13.2/17.0, cold 31–87 ms | ✅ `Get-Process` proof + cosine benchmarks |
| **Phase 3 (Wave 9A/B — DONE)** | Production `cmd/ti-core/` + `cmd/ti-mcp/` + `cmd/ti-bridge/` cut over as default; FIPS `.data` fix | **< 50 MB active** (measured 37.10 WS / 40.39 Private peak) | ✅ Live `Get-Process` peaks + 21/21 MCP + 5-route Brave verify + Go tests |
| **Phase 4 (Wave 9C — DONE)** | Auto-exit on idle + native-messaging wake + Task Scheduler sync/trigger jobs | **0.0 MB / 0.0% idle**, 250.8 ms wake | ✅ Idle = no listener/process; wake E2E via extension, MCP stdio, bridge |

## 5. Wave 11 Restorations ? Measured Live (2026-12-13)

Audit #5 (2026-12-13) found the Go cutover had silently stopped two pipelines. Wave 11 restored both on the native core and closed the remaining idle/wake gaps:

| Item | Measured proof |
| :--- | :--- |
| **`sync-youtube`** (Go RSS + InnerTube caption fetch + span embeddings) | Videos **978 -> 1,031** (+53), transcripts **900 -> 921** (+21 in the proving run), peak **39.5 MiB**; task `\TweetIntelYouTubeSync` (2h, Ready) |
| **`drain-llm`** (Go classifier, Windows TLS-revocation fix in curl helper) | **25 tweets classified in 26s** (9 keep / 16 rejected) + 40 via scheduled run; unclassified **896 -> 831**; peak **19.8 MiB**; task `\TweetIntelLLMDrain` (30m, Ready) |
| **`ti-core` idle-exit fix** | Status polls no longer reset the idle timer; isolated proof with 15s probes: clean exit at **62s -> 0 processes / 0.0 MB RAM / 0.0% CPU** at idle |
| **Extension auto-wake** | One-shot `START_BACKEND` on UI mount (`extension/src/ui/shell.ts`, 15s cooldown); Vitest **145/145** (shell 6/6 + worker 139/139); `scripts/package.ps1` clean; isolated Brave proof: UI Connected in **2.3s** with live data, **0 X tabs** |
| **`ti-mcp` 30s idle trimmer** | Private RAM drops **14.9 MiB** after 40s idle (**34.7 -> 19.8 MiB**); next search lazy-reloads in **0.11s** |
| **Binary `.data` sections** | **0.68 / 0.67 / 0.36 MiB** across `ti-core` / `ti-mcp` / `ti-bridge` (post FIPS-DRBG fix) |

**Honest leftovers (non-blockers) - CLOSED in Wave 13 (see Section 6):** bounded failed-video retry now mirrors the ladder (D-086 terminal statuses never retried); Topic Boxes now interleave with classification via a reserved box slice, so they advance continuously instead of waiting for the classify backlog to clear.

## 6. Wave 13 Fixes - Measured Live (2026-12-13)

Wave 13 (commit `60d5be7`) closed the P0/P1 items from Audit #6 and the Wave 11 honest leftovers above. All numbers below are live proofs from the Wave 13 run on this machine.

| Item | Fix | Measured proof |
| :--- | :--- | :--- |
| **`sync-youtube` published-date guard (P0-1)** | `parsePublished` normalizes RSS dates (RFC3339 kept verbatim, RFC822-style converted) and backfills legacy NULL `published_at` from the InnerTube microformat `publishDate`/`uploadDate`; upserts use `COALESCE(NULLIF(...,'')...)` so an empty date never overwrites a stored one. The 53 Wave 11 videos were verified to carry valid `published_at` - `2026-12-11T20:57:50+00:00` is genuinely the newest upload across the 17 enabled channels' RSS feeds. | `\TweetIntelYouTubeSync` triggered live: **`LastTaskResult = 0`**, 148.1s, peak RAM **33.19 MiB** (< 50 MiB); transcripts **921 -> 941** (+20, complete 912 -> 932), pending **51 -> 29**, failed 4 -> 6 |
| **`sync-youtube` bounded failed retry (P1-5)** | After pending videos, transient `failed` videos retry bounded per run (`retryEligible`: status `failed` and attempts < 3). Terminal statuses (`no_captions`, `captions_disabled`, `no_matching_language`, `unavailable`, `blocked`) are never re-fetched (D-086). | Same live run as above |
| **`ti-core` true desktop idle-exit (P1-2)** | `isProbeRequest` exempts the passive paths that were resetting the idle timer every 60s - the extension worker's `capture-errors` replay, paired `GET /v1/runs` + `GET /v1/runs/{id}` reads, `POST /v1/runs`, and `GET /v1/llm/status` (health/status/OPTIONS were already exempt). Opt-in request logging (`TI_HTTP_LOG=1`) named the exact ambient caller. Active UI/ingestion still touches: any in-flight handler blocks idle exit, and ingestion chunk POSTs are not probes. | Live desktop proof with normal Brave running (21-23 processes): `ti-core.exe` started, hit `/v1/status` once (200), **exited cleanly between 55-60s** (`FIRST_EMPTY_AT_S=60`), stayed at **0 processes (0.0 MB RAM / 0.0% CPU)** through t+95s |
| **`drain-llm` Topic Box interleaving (P1-4)** | `boxReserveFor` reserves 2 of every run with `limit >= 5` for box building, so boxes advance continuously instead of starving behind the tweet backlog; `parseTopics` failures are now surfaced in run stats (`error`). Local `data/settings.json` `box_min_minutes` lowered 13 -> 12 (all 400 videos >=13min were already boxed; gate 12 unlocked 25 candidates) - `data/` is local config, not committed. | `--limit 25` classified 23 tweets (peak **16.93 MiB**, unclassified 793 -> 770); `--limit 5` classified 3 tweets and built **2 Topic Boxes** (peak **17.82 MiB**, `box_valid=1` transcripts 400 -> 402, individual valid boxes 5,992 -> 6,008 (+16), unclassified 770 -> 767) |
| **Binary `.data` raw sizes** | Historical Wave 13 measurement (Loop 13 `3f273067` live: `ti-core.exe` **149,504 B / 0.1426 MiB**, `ti-mcp.exe` **136,192 B / 0.1299 MiB**, `ti-bridge.exe` **76,800 B / 0.0732 MiB**). | Historical Wave 13: `0.139 / 0.130 / 0.073 MiB` — all `< 1 MiB` |

- **Tests:** new `TestIsProbeRequest`, `TestBoxReserveFor`, `TestParsePublished`, `TestRetryEligible`; `go test -vet=off -count=1` green for `httpapi`, `llm`, `youtube` (verified at commit time).

### Wave 18-19 closeout - Measured Live (2026-12-14)

| Item | Fix / state | Measured proof |
| :--- | :--- | :--- |
| **Live pipeline counts** | Backfill-published + continuous scheduled sync/drain (Waves 15-18). | Tweets **3,377**, unclassified **0**; videos **1,031** with **0** NULL `published_at`; transcripts **953**; valid Topic Box transcripts **425** / valid boxes **6,133**. |
| **Desktop idle (Audit #8)** | `ti-core` 60s idle auto-exit + probe exemptions (Wave 13); unauthenticated bridge requests return 401 before any wake. | **0.0 MiB / 0.0% CPU** idle (controlled retest: unauth `:3011` -> 401, core stayed 0; externally woken core self-exits in ~60s). |
| **`provider=agy` autonomous drain (Audit #8 P1-2, CLOSED)** | Wave 19 commit `a32dfa5`: removed the `provider=="agy"`/empty early-returns in `Drain()` and `CallLLM`, so any configured provider takes the normal curl.exe HTTP path. `data/settings.json` untouched at `provider=agy` (hash `B2978CCA86C38E95`). | Prod drain `unclassified_tweets=0` with no error field (peak **19.58 WS / 24.20 Priv MiB**); isolated 1-row agy proof `classified=1, kept=1` (peak **15.25 / 19.48 MiB**, 0 key leaks); scheduled `\TweetIntelLLMDrain` `LastTaskResult=0` (peak **19.2 WS / 24.06 Priv MiB**). Historical Wave 19 `ti-core.exe`: 0 `net/http`, 0 `crypto/*`, `.data` raw **0.1392 MiB** (Loop 13 `3f273067`: **149,504 B / 0.1426 MiB**). |

- **Tests:** `TestCallLLMProvidersEnterHTTPPath` added; `go test -vet=off -count=1 ./internal/llm/` green (verified at commit time).

### Wave 20A parity + cloud fidelity (2026-12-14)

- **UI parity endpoints (Wave 20 Audit P0/P1 closed):** `POST /v1/channels/resolve`, `POST /v1/llm/test`, `POST /v1/topic-boxes/rebuild`, `POST /v1/rejected-posts/{id}/restore` implemented in `go/internal/httpapi/wave20_endpoints.go` (soak commit `b2ecc5e`) - no 404-dead dashboard buttons remain from the Wave 20 audit list.
- **Cloud fidelity:** upgraded FxEmbed collector (threads via `reply_to_tweet_id`, quoted-parent enrichment, X Articles via `map_article`, media persistence, `handle_stats`) deployed to `master` (`e2a6698`); Go `sync-cloud` upserts (no longer insert-only). Autonomous Tier-1 triggering is carried by Cloudflare Worker `ti-x-cloud-cron` (`4,19,34,49 * * * *`, `infra/cloudflare-cron/`), proven 2026-12-14T03:04:12Z run `49202714638` success; native GitHub `schedule` remains 0 fires.
- **Peaks honesty footnote:** Wave 20A code ships inside the same thin Go binaries (no new processes; httpapi/search/youtube suites green at commit). Established live envelopes stand: drain peak **19.58 WS / 24.20 Priv MiB**, scheduled LLMDrain **19.2 / 24.06 MiB**, sync-youtube **33.19 MiB** - all < 50 MiB, `.data` raw 0.1392 MiB. The **0.0 MiB idle** figure applies to `ti-core.exe` only: the always-on bridge holds ~13 MiB Private, and each agent session holding an MCP connection adds its own `ti-mcp.exe` instance (~17-36 MiB Private each; 4-8 concurrent instances observed = 69-138 MiB aggregate). Whole-desktop TI resident therefore depends on how many agent sessions are open, not on the core.

### Wave 22-24 closeout + Wave 25 stewardship (2026-12-15)

| Item | Verified fact |
| :--- | :--- |
| **Quote backfill** | **142/143** quotes backfilled |
| **Vector hygiene** | `extra_vecs` **217 -> 0** |
| **Article integrity** | Article orphans **11 -> 0**; truncated **58 -> 6** |
| **Tests** | Vitest **653/653**; Go suites **100%**; live HTTP **20/20**; live MCP **3/3** |
| **Backups (Area F)** | **`VACUUM INTO`** verified backups (`POST /v1/backup` / `ti-core backup`, integrity-checked, keep newest 7) carried by scheduled `\TweetIntelDailyBackup` |
| **RAM envelope (`ti-core`)** | Peak **38.5 WS / 41.1 Priv MiB** (active, < 50 MiB target met); idle **0.0 MiB / 0.0% CPU** (60 s self-exit) |
| **Stewardship commits (Wave 25)** | Soak Wave 23+24 code/tests `4500524` (21 named files, D-012); `master` Tier-1 collector deploy `eeba16b` via temp worktree (quoted X Article capture + `t.co` expansion; `config/x_watchlist.json` 112=112 clean vs `origin/master`, `sync_watchlist_cloud.ps1` dry-run PASS — no publish needed) |

### Waves 45–50 RAM, Concurrency & Durability Hardening (2026-12-16)
- **Wave 45 (`83f3cb4`, Audit #25 `P0 × 0 | P1 × 0 | P2 × 1`) — PROVEN LIVE:** 4-worker `sync-youtube` **4.65s** (7.5× faster than 34.7s, 17/17 channels, `errors: null`, **14.15 MiB Peak WS**); `ti-mcp.exe` **14.93 MiB Peak WS**; `ti-core.exe` IDLE **`0.0 MiB / 0.0%`**; 0 `net/http`, 0 `crypto/*`, `.data < 1 MiB`.
- **Mega-Wave 46–48 (`e58c60e`) — SHIPPED:** Single-pass `BriefBundle(hours)`, 3-worker YouTube transcripts, idle-safe `GET /v1/stats/daily?days=30` probe (never resets 60s idle timer), and streaming `io.Copy` Vision LLM drain (bounded memory, zero OCR per D-114).
- **Mega-Wave 49–50 (`0f88d59`, PROVEN LIVE):**
  - **Orphan-free `ti-mcp.exe`:** 5s parent-PID watchdog + 30m idle self-exit + ctx-cancel/broken-pipe stdio (eliminates multi-session orphan `ti-mcp.exe` RAM accumulation).
  - **Bounded SQLite WAL & `ti-core.exe` ownership:** `wal_autocheckpoint=1000` + `journal_size_limit=8MiB` + `busy_timeout=15000ms` + `Close()` WAL truncate + C API order fix; exclusive `serve` lockfile + graceful 5s drain.
  - **MiniLM8 & IVF16:** ~6× lower GC churn + panic-free `EmbedSafe()` + `IVF16.Search` bounded pruning + `ReleaseEmbedder()`.
  - **Hidden-tab timer guard:** `shell.ts` `document.hidden` timer guards prevent background Brave tabs from polling unnecessarily.

## 7. Open Engineering Questions & Iterations
- [x] ~~GitHub Actions `schedule` cron~~ — **SOLVED (Wave 20)**: Cloudflare Worker `ti-x-cloud-cron` (`infra/cloudflare-cron/`) triggers `workflow_dispatch` every 15 min (`8/8+` consecutive green autonomous runs with laptop off).
- [x] ~~Extension popup-open auto-wake~~ — **SOLVED (Wave 11)**: One-shot `START_BACKEND` on UI mount (`extension/src/ui/shell.ts`, 15s cooldown; live proof Connected in 2.3s).
- [x] ~~Brave extension background-tab polling (`shell.ts`)~~ — **SOLVED (Mega-Wave 49–50, `0f88d59`)**: `shell.ts` `document.hidden` timer guards + remaining UI view race guards.
- [x] ~~Orphan `ti-mcp.exe` accumulation across agent sessions~~ — **SOLVED (Mega-Wave 49–50, `0f88d59`)**: 5s parent-PID watchdog + 30m idle self-exit + ctx-cancel/broken-pipe stdio.
- [ ] Re-benchmark IVF `nprobe` / centroid counts at production scale inside `ti-core` after Mega-Wave 49–50 `IVF16.Search` bounded pruning lands.
- [ ] Legacy Python rollback (`-LegacyPython`) retirement date: keep until one full unattended week on the Go core, then archive `backend/` DuckDB path.


## Loop 25 / Wave 98A (`5bc8181f`, source `6a591600`) Verified Footprint (`D-110` + `D-122` + `D-123` + `D-125`)

- **3x 36-call `bin/ti-mcp.exe` stdio (PeakWorkingSetSize / PeakPagefileUsage via `PROCESS_MEMORY_COUNTERS_EX`):** Run 1 **`20.85 MiB` / `23.32 MiB`** (21,860,352 / 24,457,216 B) - Run 2 **`20.96 MiB` / `23.51 MiB`** (21,979,136 / 24,649,728 B) - Run 3 **`20.84 MiB` / `23.50 MiB`** (21,852,160 / 24,645,632 B). **ALL 3/3 `< 24.0 MiB` PASS**, `0` errors, `rc=0` each.
- **`bin/ti-bridge.exe` daemon:** `Running`, `HWND=0`, WS **`8.28 MiB`** (`< 10 MiB` PASS). A concurrent `--exec-hidden` LLMDrain wrapper accounts for the rest of any summed total.
- **`ti-core.exe drain-llm -limit 100`:** PeakWS **`17.48 MiB`** / PeakPriv `19.70 MiB` (`< 50 MiB` PASS).
- **`ti-core.exe` idle:** **`0.0 MiB`** (60 s idle auto-exit, `0.0% CPU` in quiet windows).
- **Binaries:** all `vcs.revision=6a591600`, `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data` `149,504` / `136,192` / `77,312 B` (`< 1 MiB`).

## Loop 18 (`32d5acd1`, source `e4f68326`, 0 P0s) & Wave 77–78 Verified Footprint (`D-110` + `D-122` + `D-123` + `D-125`)

- **`D-122` Stateless Streamable HTTP (`POST http://127.0.0.1:3011/mcp`, Primary Transport):** Serves MCP (`MCP-Protocol-Version: 2025-03-26`, `GET /mcp -> 405`, `DELETE /mcp -> 200`, `OPTIONS /mcp -> 204`, **32 tools**, **93/93** param descriptions, `0` schema issues) statelessly through `ti-bridge.exe` -> `ti-core.exe`. Eliminates idle SSE streams and multi-session stdio `ti-mcp.exe` RAM accumulation so `ti-core.exe` always sleeps back to `0.0 MiB` idle.
- **Passive `GET /health` & Loopback `POST /v1/wake` (`ti-bridge.exe`):** `GET /health` (requires Bearer) reports `core:"awake"` / `core:"sleeping"` without waking idle core (`4.2–17.7 ms` via `:3011`). Under 100% ambient CPU load, cold-wake from sleeping core hit one `502 upstream failed to wake within 12s` before recovering immediately (`OPTIONS` `204` in `30.3 ms` after 65s idle) — tracked as cold-wake latency under load.
- **`bin/ti-core.exe`:** IDLE **`0.0 MiB RAM / 0.0% CPU`** in quiet windows (60s auto-exit); active `< 50 MiB` budget PASS (Loop 18 live: `11.05 MiB` WS, `23.81 MiB` Private); `0 net/http`, `0 crypto/*`, PE `.data` **`149,504 B` (`0.1426 MiB`, `< 1 MiB`)**, `vcs.modified=false` (parent source `e4f68326`).
- **`bin/ti-mcp.exe` (stdio fallback):** Loop 18 (`32d5acd1`, Wave 77) ran `36/36` calls cleanly (`11,027.9 ms`, `0` errors, EOF `6.6 ms`, rc=0, `0` stderr) and **PASSES `< 24 MiB` ON BOTH METRICS: Peak WS `20.24 MiB` / Peak Private `23.18 MiB`** (standalone `campaign_diagnose` `17.91 / 20.84 MiB`). `0 net/http`, `0 crypto/*`, PE `.data` **`136,192 B` (`0.1299 MiB`, `< 1 MiB`)**.
- **`bin/ti-bridge.exe` (`:3011` wake proxy + `D-123` `--exec-hidden` Job Object runner):** `-H=windowsgui` (PE subsystem `2`, `HWND=0`), live WS **`0.49–3.9 MiB`** (peak `8.07 MiB`, `< 10 MiB` hard cap; Priv `14.07 MiB`), PE `.data` **`76,800 B` (`0.0732 MiB`, `< 1 MiB`)**. Per **`D-123`**, `\TweetIntelBridge` invokes native `bin\ti-bridge.exe` directly at logon under Task Scheduler (`State=Running`, `RestartOnFailure=999`, NO `powershell.exe`, NO `PT1M` repeating trigger), and all other 7 `\TweetIntel*` tasks run via `bin\ti-bridge.exe --exec-hidden` (`CREATE_NO_WINDOW` + Win32 Job Object `KILL_ON_JOB_CLOSE` + hard timeout). LLM/Vision subprocesses in `drain.go` and `media_vision.go` run under real Win32 Job Objects via **`go/internal/llm/exec_job_windows.go`**.
- **`D-125` 8 GB RAM CLI Concurrency Cap (`drain.go` & `media_vision.go`):** `drainShortConcurrency(cfg)` and `visionMaxWorkers(cfg)` cap CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (preserving `3` workers for pure HTTP providers); `SyncLinkedInMedia` also enforces `maxVisionWorkers = 1`.
