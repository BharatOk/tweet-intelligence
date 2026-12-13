# RAM and CPU Optimization Initial Plan — Tweet Intelligence

> **Status**: Living Architecture Plan (v1.2 — 2026-12-13, incorporating Wave 8A, 8B, 8B-2, 8C, 8C-2, and 8C-3 empirical measurements)
> **Hardware Constraint**: Windows 11 laptop, **8 GB total RAM** (~80% constantly occupied by OS + browser + daily apps).
> **Hard Non-Negotiable Targets**:
> 1. **IDLE State** (no active ingestion, embedding, DB query, search, or MCP call): **0.0 MB RAM** and **0.0% CPU**.
> 2. **ACTIVE / WORKING State** (search, MCP, ingestion, DB queries, embedding): **< 50 MB RAM** (8–10× reduction from ~354 MB WorkingSet / ~1,350 MB PrivateMemory) and **minimal CPU**, with **ZERO slowdown** to any part of the product.

## 1. Empirical Baseline (Measured Live 2026-12-13 on Core PID `25460`)

| Metric | Measured Baseline | Root Cause |
| :--- | :--- | :--- |
| **Idle WorkingSet** | **354.1–359.4 MB** | Always-resident Python + FastAPI + DuckDB + VectorIndex + ONNX MiniLM daemon |
| **Idle PrivateMemory** | **1,350.0–1,354.6 MB** | DuckDB 485 MiB permanent buffer pool + ~300 MB VectorIndex + ~150 MB ONNX FP32 + ~200 MB Python/FastAPI |
| **Idle CPU** | **4.4%–12.0% of 1 core** | `llm_queue.py` polls every 15 s (re-parsing `settings.json` twice + 5 DB SELECTs even when all queues = 0) + `scheduler.py` polls every 30 s + Brave extension `ti_status_poll` every 1 min |
| **Threads at Idle** | **22 threads** | `TI-LLMQueue`, `XWatchdog`, `Backup`, `Scheduler`, `x-cloud-sync`, uvicorn/anyio, ONNX ×2, DuckDB ×2 |
| **Disk Bloat (`data/`)** | **2,031 MiB** main DB (vs 639 MiB clean backup) | Uncheckpointed DuckDB growth + storing 136 MiB of `FLOAT[384][]` arrays + 84.5 MiB uncompressed `cues` JSON inside SQL |

### Why Tuning Python/DuckDB Alone Cannot Hit < 50 MB Active RAM
The live memory breakdown proves the bottleneck is **structural**, not a config knob:
1. **DuckDB buffer pool**: **485 / 488 MiB** allocated permanently (empirical floor: 256 MB OOMs YouTube search, 384 MB OOMs concurrent commits).
2. **`VectorIndex` in RAM**: 94,349 chunks × 384 × float16 (**72.5 MB**) + full chunk text (**~75 MB**) + per-chunk Python `frozenset` token sets (**~100–190 MB**) = **250–400 MB**.
3. **ONNX MiniLM FP32 resident at startup**: **120–180 MB** (~90 MB FP32 weights + runtime session).
4. **Python 3.14 + FastAPI + Uvicorn + NumPy + DuckDB native wheel**: **150–250 MB** baseline before loading a single tweet.

Reaching **0 MB idle / < 50 MB active** with **faster** performance requires a clean native systems architecture using the **Go 1.26.3** toolchain already installed on this machine — now empirically proven (see §2–3).

## 2. Wave 8A Live Wins (Core PID `16836`, measured 2026-12-13)

| Metric | Before | After Wave 8A |
| :--- | :--- | :--- |
| **Idle CPU (10 s sample)** | 4.98% | **0.0%** (`0s` CPU over `10.03s`) |
| **Disk (`tweet_intelligence.duckdb`)** | 2,033.01 MiB | **638.26 MiB** (1,394.75 MiB reclaimed; 8-table SHA-256 100% identical pre/post compaction) |
| **Core PrivateMemory** | 1,369.1 MiB | **932.2 MiB** |
| **X items without embeddings** | 78 | **0** |
| **YouTube RSS failures** | DNS flap (19 actionable) | **0** across all 17 enabled channels |

Wave 8A changes (code commit with this plan): event-driven `llm_queue.py` + `scheduler.py` (no idle polling), smart Brave `ti_status_poll`, DuckDB compaction, 78 unembedded tweets fixed, stale YT DNS error rows resolved, X corpus quality audit.

## 3. Dead Ends Empirically Eliminated (Wave 8B / 8B-2, measured)

| Approach | Measured result | Verdict |
| :--- | :--- | :--- |
| Python + ONNX Runtime INT8 | 83.3 MiB WS / 94.6 MiB Private | ✗ Still 2× over the 50 MB active ceiling |
| HF Inference API (remote) | HTTP 401 / DNS failures | ✗ Unavailable/unreliable from this machine |
| `modernc.org/sqlite` (pure Go) | 56.98 MiB Private floor (modernc/libc runtime) | ✗ Floor alone exceeds budget |
| CPython `sqlite3.dll` called from Go | `0xc0000005` access violation | ✗ Crashes; wrong ABI pairing |
| `rembed` | 195 MiB WS / 227 MiB Private (FP32 load transient); `WithDiskWeights` is qwen3-only | ✗ Wrong model family + transient blowup |

## 4. Proven Sub-40 MiB Native Go Architecture (Wave 8C / 8C-2 / 8C-3, measured)

### A. Storage: Official SQLite + FTS5 + Compressed Cues
- Official `sqlite.org` x64 **`sqlite3.dll` 3.50.4 (3.08 MiB, FTS5)** via zero-CGo `syscall.NewLazyDLL` — replaces the eliminated `modernc.org/sqlite` and CPython-ABI attempts.
- `ti.sqlite` (**103.8 MiB**): text + FTS5; `cues` zlib-compressed at **4.12×** (84.5 MB raw → ~20 MB class on disk, decompressed on demand).

### B. Pure-Go Pre-Quantized INT8 Embedder (`minilm_l6_int8.bin`, **33.7 MiB**)
- 23.4 MB WordPiece table **on disk**, read via `ReadAt` (not resident); 10.6 MB INT8 weights for the 6-layer, 12-head linears held in RAM.
- Fidelity: **0.99958–0.99972 cosine** vs Python `minilm.py`; **70.6 ms p50** embed latency.
- Standalone footprint: **25.46 MiB WorkingSet / 30.9 MiB PrivateMemory**.

### C. Disk-Backed IVF-Int8 Vector Store (`vectors.ivf16`)
- **68.7 MiB on disk**; in RAM only 128 centroids (**192 KB**) + a 256 KB `f16LUT`; search uses `ReadAt` into a single reusable buffer (no per-query allocation of the archive).

### D. Combined Single Go Process — End-to-End Proof
| Metric | Measured |
| :--- | :--- |
| **Peak WorkingSet** | **35.11 MiB** ✅ (10× lower than Python baseline) |
| **Peak PrivateMemory** | **39.48 MiB** ✅ (34× lower) |
| **Steady-state** | **13.2 MiB WS / 17.0 MiB Private** |
| **Cold start** | **31–87 ms** |

This satisfies the active-state target (< 50 MB) with headroom in a single native process, before production hardening.

## 5. Wave 9 Production Plan

- **`cmd/ti-core/`** → `bin/ti-core.exe`: full HTTP API + native MCP (stdio + SSE) + SQLite FTS5 + IVF-Int8 disk vectors + zlib cues + INT8 embedder (Layer 0 query cache → local INT8; remote endpoint only if a free reliable one materializes), **auto-exit on idle → 0.0 MB / 0.0% CPU**, < 100 ms cold wake via native messaging.
- **`cmd/ti-bridge/`** → `bin/ti-bridge.exe`: **< 8 MiB** Go Tailscale proxy with auto-wake, replacing the ~50 MiB Python `mcp_auth_proxy.py`.
- Background sync stays short-lived Task Scheduler jobs (`sync-cloud` / `sync-youtube`, seconds at < 30 MB, then exit); Brave extension stops idle polling and wakes Core only on UI open / scheduled run.

## 6. Phased Execution & Empirical Verification Gates

| Phase | Scope | Target Metric | Verification Gate |
| :--- | :--- | :--- | :--- |
| **Phase 1 (Wave 8A — DONE)** | Event-driven `llm_queue.py` + `scheduler.py` + smart Brave `ti_status_poll`; DuckDB compaction; 78 unembedded tweets fixed; YT DNS stale errors resolved | Idle CPU **4.98% -> 0.0%**, DB disk **2,033 -> 638 MiB**, 0 missing embeddings | ✅ Live 10 s idle CPU sample + 8-table SHA-256 parity + Brave verify |
| **Phase 2 (Wave 8B/8C — DONE)** | Dead-end elimination (8B/8B-2) + Go prototype: official `sqlite3.dll` via `NewLazyDLL`, pre-quantized INT8 MiniLM, disk-backed `vectors.ivf16` | **Peak 35.11 MiB WS / 39.48 MiB Private**, steady **13.2/17.0 MiB**, cold start **31–87 ms**, cosine ≥0.9995 | ✅ Live `Get-Process` RAM proof + cosine/latency benchmarks |
| **Phase 3 (Wave 9A/B — Production Go Engine)** | `cmd/ti-core/` (HTTP + MCP stdio/SSE + SQLite FTS5 + IVF-Int8 + compressed cues + INT8 embedder) | **< 50 MB active RAM** under live search, MCP, and X/YT ingestion; **faster** than Python | Live `Get-Process` peak WorkingSet & PrivateMemory + 21/21 MCP tools + full latency benchmark |
| **Phase 4 (Wave 9C — Zero-Idle Lifecycle)** | Auto-exit on idle + Native Messaging wake + Task Scheduler sync jobs + `cmd/ti-bridge/` (< 8 MiB Tailscale proxy) + zero-poll Brave worker | **0.0 MB RAM & 0.0% CPU at idle**; **< 100 ms** cold-wake latency | Live idle `Get-Process` = 0 processes + cold-wake end-to-end Brave & MCP proof |

## 7. Open Engineering Questions & Iterations
- [ ] Productionize INT8 embedder recall/latency at full 94,349+ chunk scale inside `ti-core` (prototype proven standalone; re-benchmark in-process).
- [ ] Benchmark 64 vs 128 vs 256 IVF centroids and `nprobe` = 8 / 16 / 24 on the live archive size inside the production binary.
- [ ] Verify Tailscale Bridge (`127.0.0.1:3011` -> `3010`) compatibility with auto-sleep / on-demand wake when replaced by `cmd/ti-bridge/`.
- [ ] Verify DuckDB archival export vs full SQLite + `vectors.ivf*` parity at production cutover (Wave 8A compaction parity already proven for DuckDB->DuckDB).
- [ ] GitHub Actions `schedule` cron fired **zero times** through 19:22Z on 2026-12-13 (dispatch-proven only) — add an external free trigger (`repository_dispatch`) so Tier 1 cloud sync is genuinely 24/7.
