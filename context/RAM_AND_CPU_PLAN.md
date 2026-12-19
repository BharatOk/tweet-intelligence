# RAM and CPU Plan - Tweet Intelligence

> **Version v4.3 (2026-12-19, Wave 101B) - active invariants `D-110` + `D-122` + `D-123` + `D-125`; verified at `BIN_SHA 0a89faee` / `SOURCE_SHA 48afb68e`.**

## Active invariants
- `ti-core.exe`: **`0.0 MiB` idle / `0.0%` CPU** (60 s auto-exit); **`< 50 MiB`** active WorkingSet & PrivateMemory.
- `ti-bridge.exe`: `-H=windowsgui`, `HWND=0`, **`~4-6 MiB` WS (`< 10 MiB` hard cap)**.
- `ti-mcp.exe` stdio: **`< 24 MiB`** Peak WS and Peak Private (3x 36-call runs).
- Zero `net/http`, zero `crypto/*`; PE `.data < 1 MiB` (no FIPS DRBG BSS).
- `D-125` 8 GB CLI concurrency cap: `drainShortConcurrency`/`visionMaxWorkers` = 1 for CLI providers (3 for pure HTTP).

## Open engineering question
- **Loop 28 `P2-1`:** DB-backed HTTP endpoints can time out while `backfill-vectors` and `drain-llm` run concurrently (maintenance contention). Candidate fix: maintenance lock or bounded read timeout; needs live proof.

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

### Storage & search
- Official `sqlite.org` x64 `sqlite3.dll` (3.50.4, 3.08 MiB, FTS5) via zero-CGo `syscall.NewLazyDLL`; `ti.sqlite` (103.8 MiB class, zlib `cues` 4.12×).
- Disk-backed `vectors.ivf16` (**68.7 MiB**): 128 centroids = 192 KB RAM + 256 KB `f16LUT`, `ReadAt` reusable buffer; top-cluster sequential reads.

### Embedder: pre-quantized INT8 MiniLM (`minilm_l6_int8.bin`, 33.7 MiB)
- 23.4 MB WordPiece table on disk via `ReadAt`; 10.6 MB INT8 6-layer/12-head linears in RAM.
- **0.99958–0.99972 cosine** vs Python `minilm.py`; **70.6 ms p50**; standalone **25.46 MiB WS / 30.9 MiB Private**.

### FIPS DRBG `.data` root cause + fix (Wave 9)
- Go's default FIPS DRBG (crypto/internal/fips140) reserved a **32.96 MiB `.data`** segment in early binaries — measured and root-caused during Wave 9 bring-up.
- Fix: pure-TCP `httplite.go` (no `net/http` FIPS DRBG surface on the hot path) + hand-rolled **RFC 6234 SHA-256**; `.data` dropped to **0.68 MiB** on `ti-core.exe`.

## 7. Open Engineering Questions & Iterations
- [x] ~~GitHub Actions `schedule` cron~~ — **SOLVED (Wave 20)**: Cloudflare Worker `ti-x-cloud-cron` (`infra/cloudflare-cron/`) triggers `workflow_dispatch` every 15 min (`8/8+` consecutive green autonomous runs with laptop off).
- [x] ~~Extension popup-open auto-wake~~ — **SOLVED (Wave 11)**: One-shot `START_BACKEND` on UI mount (`extension/src/ui/shell.ts`, 15s cooldown; live proof Connected in 2.3s).
- [x] ~~Brave extension background-tab polling (`shell.ts`)~~ — **SOLVED (Mega-Wave 49–50, `0f88d59`)**: `shell.ts` `document.hidden` timer guards + remaining UI view race guards.
- [x] ~~Orphan `ti-mcp.exe` accumulation across agent sessions~~ — **SOLVED (Mega-Wave 49–50, `0f88d59`)**: 5s parent-PID watchdog + 30m idle self-exit + ctx-cancel/broken-pipe stdio.
- [ ] Re-benchmark IVF `nprobe` / centroid counts at production scale inside `ti-core` after Mega-Wave 49–50 `IVF16.Search` bounded pruning lands.
- [ ] Legacy Python rollback (`-LegacyPython`) retirement date: keep until one full unattended week on the Go core, then archive `backend/` DuckDB path.

## Loop 26 / Wave 99A (`0a89faee`, source `48afb68e`) Verified Footprint (`D-110` + `D-122` + `D-123` + `D-125`)

- **3x 36-call `bin/ti-mcp.exe` stdio (PeakWorkingSetSize / PeakPagefileUsage via `PROCESS_MEMORY_COUNTERS_EX`):** Run 1 **`20.93 MiB` / `23.42 MiB`** (21,942,272 / 24,555,520 B) - Run 2 **`20.59 MiB` / `23.28 MiB`** (21,594,112 / 24,412,160 B) - Run 3 **`20.63 MiB` / `23.66 MiB`** (21,630,976 / 24,809,472 B). **ALL 3/3 `< 24.0 MiB` PASS**, `0` errors, `rc=0` each.
- **`bin/ti-bridge.exe` daemon:** `Running`, `HWND=0`, WS **`4.77 MiB`** (`< 10 MiB` PASS). A concurrent `--exec-hidden` LLMDrain wrapper accounts for the rest of any summed total.
- **`ti-core.exe drain-llm -limit 100`:** PeakWS **`17.48 MiB`** / PeakPriv `19.70 MiB` (`< 50 MiB` PASS).
- **`ti-core.exe` idle:** **`0.0 MiB`** (60 s idle auto-exit, `0.0% CPU` in quiet windows).
- **Binaries:** all `vcs.revision=48afb68e`, `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data` `149,504` / `136,192` / `77,312 B` (`< 1 MiB`).

- **`D-125` 8 GB RAM CLI Concurrency Cap (`drain.go` & `media_vision.go`):** `drainShortConcurrency(cfg)` and `visionMaxWorkers(cfg)` cap CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (preserving `3` workers for pure HTTP providers); `SyncLinkedInMedia` also enforces `maxVisionWorkers = 1`.
