# RAM and CPU Optimization Initial Plan — Tweet Intelligence

> **Status**: Living Architecture Plan (v1.0 — 2026-12-13)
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

Reaching **0 MB idle / < 50 MB active** with **faster** performance requires a clean native systems architecture using the **Go 1.26.3** toolchain already installed on this machine.

## 2. Target Architecture: Zero-Idle / Sub-50 MB Native Engine

### A. Storage Split: SQLite + FTS5 + Compressed Cues + Disk-Backed IVF-Int8 Vectors
Actual archive data is small once separated from OLAP bloat:
- All text (`tweets`, `articles`, `threads`, `transcripts.text`, `topic_boxes`): **~38 MB** total.
- `transcripts.cues` JSON (**84.5 MB** raw) -> **zstd-compressed** per video (~10–14 MB on disk, decompressed on demand only when rendering timestamps for 1–3 pulled videos).
- **SQLite (WAL mode + FTS5 BM25)** via pure-Go `modernc.org/sqlite` (zero CGo, zero gcc needed):
  - `PRAGMA cache_size = -4000` (strict **4 MB** cache ceiling)
  - `PRAGMA mmap_size = 0` (prevents OS mmap from inflating process WorkingSet)
  - Lexical search via **FTS5 BM25** runs in **< 5 ms** (eliminates the 100–190 MB Python token `frozenset`s completely).
- **Disk-Backed IVF-Int8 Vector Store (`data/vectors.ivf8`)**:
  - 94,349 × 384 × `int8` (with per-vector float32 scale) = **36.6 MB total on disk**, partitioned into **128 k-means clusters**.
  - **In RAM**: Only 128 centroids (`192 KB`) + cluster offset header (`2 KB`).
  - **On Search**: Dot-product query against 128 centroids (`< 0.1 ms`) -> sequential `pread` of top 16 clusters (~4.5 MB into a single reusable buffer) -> tight Go int8 dot-product loop (`~4–8 ms`) -> **≥ 98–99% recall@10** at **~5–8 MB RAM**.

### B. Native Go Core & MCP Server (`ti-core.exe`)
- Single static Go 1.26.3 binary (`< 15 MB` on disk, **< 50 ms cold start** vs 12 s Python).
- Serves the full HTTP API and native MCP (both **stdio** and **/sse**).
- **Target Active RAM**: **20–35 MB WorkingSet & PrivateMemory** (well under the 50 MB ceiling).

### C. True 0.0 MB RAM & 0.0% CPU at Idle (On-Demand Lifecycle)
Because `ti-core.exe` cold-starts in **< 50 ms**, it does not stay running when idle:
1. **Auto-Exit on Idle**: Cleanly exits after 60 s of inactivity -> **0 processes, 0.0 MB RAM, 0.0% CPU**.
2. **MCP Clients (T3 Code, Claude, Cursor)**: Spawn `ti-core.exe mcp` via **stdio** on demand -> exits when session ends (**0.0 MB idle**).
3. **Brave Extension**: Stops polling `GET /v1/status` every 1 min when idle; wakes `ti-core.exe` via `TweetIntelligenceNativeHost.exe` only when the UI opens or a scheduled run triggers.
4. **Background Sync**: Windows Task Scheduler triggers short-lived `ti-core.exe sync-cloud` / `sync-youtube` jobs (1–3 s at < 30 MB RAM, then exits -> **0.0 MB idle**).

### D. Sub-50 MB Embedding Strategy (`all-MiniLM-L6-v2`, 384-dim)
- **Layer 0 (0 MB, < 1 ms)**: Persistent SQLite query-embedding LRU cache.
- **Layer 1 (0 MB local RAM, ~50–120 ms)**: Free remote `all-MiniLM-L6-v2` inference endpoint (zero local RAM for queries & batch ingestion).
- **Layer 2 (100% Offline Local Fallback, < 45 MB peak, ephemeral)**: INT8 quantized `all-MiniLM-L6-v2` (~22 MB weights) executed only in an ephemeral worker that exits immediately after embedding.

## 3. Phased Execution & Empirical Verification Gates

| Phase | Scope | Target Metric | Verification Gate |
| :--- | :--- | :--- | :--- |
| **Phase 1 (Wave 8A — Immediate)** | Event-driven `llm_queue.py` + `scheduler.py` + smart Brave `ti_status_poll`; compact 2,031 MiB DuckDB; fix 78 unembedded tweets + 819 stale YT DNS errors + X corpus quality audit | Idle CPU **12% -> ~0.0%**, DB disk **2,031 -> ~640 MiB**, 0 missing embeddings | Live 10 s idle CPU sample + pytest + live Brave verify |
| **Phase 2 (Wave 8B — Prototype & Proof)** | Build `export_to_sqlite_ivf.py` + Go prototype against backup copy in `scratch/` | **≥ 98% recall@10**, **< 15 ms** search, **< 30 MB** Go WorkingSet/Private | 20-query recall benchmark vs DuckDB exact float32 + `Get-Process` RAM proof |
| **Phase 3 (Wave 9A/B — Native Go Engine)** | Production `cmd/ti-core/` (HTTP + MCP stdio/SSE + SQLite FTS5 + IVF-Int8 + zstd cues + hybrid remote/ephemeral INT8 embedder) | **< 50 MB active RAM** under live search, MCP, and X/YT ingestion; **faster** than Python | Live `Get-Process` peak WorkingSet & PrivateMemory + 21/21 MCP tools + full latency benchmark |
| **Phase 4 (Wave 9C — Zero-Idle Lifecycle)** | Auto-exit on idle + Native Messaging wake + Task Scheduler sync jobs + zero-poll Brave worker | **0.0 MB RAM & 0.0% CPU at idle**; **< 100 ms** cold-wake latency | Live idle `Get-Process` = 0 processes + cold-wake end-to-end Brave & MCP proof |

## 4. Open Engineering Questions & Iterations
- [ ] Measure exact INT8 ONNX `all-MiniLM-L6-v2` peak RAM on this Windows 11 laptop vs free remote `all-MiniLM-L6-v2` API latency.
- [ ] Benchmark 64 vs 128 vs 256 IVF centroids and `nprobe` = 8 / 16 / 24 on the 94,349-vector archive.
- [ ] Verify Tailscale Bridge (`127.0.0.1:3011` -> `3010`) compatibility with auto-sleep / on-demand wake.
- [ ] Verify DuckDB archival export vs full SQLite + `vectors.ivf8` parity.
