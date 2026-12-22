# External Audit — Loop 8 — SHA 0faf10d123a3bb3c2bb7344eb985b668d185e2fe

> **Dispatched Sequentially (`D-137`, `SubQ Savant 1.4` `max`):** Auditor 1 (`ordinal:63`) -> Auditor 2 (`ordinal:64`) -> Auditor 3 (`ordinal:74`). Verified HEAD `0faf10d123a3bb3c2bb7344eb985b668d185e2fe`, `ACTIVE_PLAN.md` Line 1 `# ACTIVE_PLAN — v9` (`ord14=0x2014`), `0 P0`.

## Auditor 1 — Area E Deep (`ordinal:63`, `mcp:c1919447-3f4f-4767-8500-9751ace52bd3`)
- **Scores:** `Locked-1: 97/100` (was 98), `Locked-2: 96/100`, `Area E: 9.7/10 Repo / 9.6/10 Overall Production` (`0 P0`).
- **Empirical proof:** Run 1 **`64/64` PASS**; Run 2 **`61/64` (exit 1)** — all 3 failures (`bp5_archive_scope`, `bp2_watchlist_freshness`, `parity_sqlite`) from one shared live cause: `unresolved_errors=5` (5 YouTube channel feed sync `HTTP 503` rows from `run_20261222_051326_d3d03d`, ids `2753`–`2757`, appeared between Run 1 and Run 2).
- **v9 fixes proven green x2:** `bp2_warm_status_5x` (`[2.3, 2.1, 2.1, 2.0, 2.2]` / `[65.0, 3.2, 3.5, 2.0, 1.9]`), stdio cold prime (`310.3ms / 275.0ms`), `bp7_real_session_telemetry` (`core live_p95=341.2/395.6ms`, `stdio live_p95=346.5/367.1ms`), `bp4_mcp_ram_36` (`18.71/21.19` & `18.30/21.37 MiB`), `bp3_lock_contention_test`, `header_freshness`, `hygiene_all_md`, `Go 10/10`.
- **Exact next steps (`L8-A1-1`):** Retry transient upstream 503s and auto-resolve on successful re-run (or explicitly classify external transient errors cleanly in the ledger/gate while displaying them honestly), then re-run `--repeat 2` to green x2.

## Auditor 2 — Areas B/C/F/G/H (`ordinal:64`, `mcp:5e9cc145-1da4-4205-b36b-611042907bb0`)
- **Scores:** `Locked-1: 97`, `Locked-2: 95`, `EG-1: 97`, `EG-2: 94`, `EG-3: 96`, `EG-4: 93`, `EG-5: 92`, `EG-6: 97`, `EG-7: 95`, `EG-8: 95`, `EG-9: 95`, `EG-10: 96` (Overall mean **`95.2`**, `0 P0`).
- **Empirical proof:** `--repeat 2` **exit 1**: Run 1 `61/64`, Run 2 `61/64` — same 3 failures from `unresolved_errors=5` (`RSS_SYNC_FAILED … (HTTP 503)` on 5 YouTube channels, `first_seen_at=2026-12-22T05:13:38Z`, `occurrences=1`, `retryable=0`). Every v9-targeted fix PASSED x2 (`bp2_warm_status_5x` `[2.9,2.2,2.2,2.1,1.9]` / `[2.3,1.9,4.2,1.9,1.9]`; stdio primes `274/250ms` + `338/366ms`; `bp7 live_p95` core `309.3/306.2ms`, stdio `355.4/372.7ms`; Go `10/10`, Vitest `326/326`, Python `58/58`, 8/8 hidden tasks, 7/7 backups, UI bundle 200).
- **Exact next steps (`L8-A2-1..3`):** Mark 5xx/429/timeout `RSS_SYNC_FAILED` rows `retryable=1` with backoff retry and auto-resolve on next successful channel sync; ensure every unresolved error has a non-null `action` or retryable lifecycle; re-run YouTube sync and assert `unresolved_nonterminal == 0`; track per-area external `>96` scores in `audit_log.md`.

## Auditor 3 — Areas A/X-BM/D/I/J (`ordinal:74`, `mcp:08c3f068-7074-4642-8c62-a46249faed4d`)
- **Scores:** `Locked-1: 97` (Δ0), `Locked-2: 94` (+1), `EG-1: 97`, `EG-2: 93` (-3), `EG-3: 97`, `EG-4: 94` (-1), `EG-5: 91` (+1), `EG-6: 97`, `EG-7: 95` (+3), `EG-8: 95` (-1), `EG-9: 96`, `EG-10: 96` (`0 P0`). Production: `A: 9.3`, `X-BM: 9.4`, `D: 8.5`, `I: 9.4`, `J: 9.4`.
- **Empirical proof:** `--repeat 2` **exit 1** (`61/64` x2) — `bp7_real_session_telemetry` PASS both runs (Loop 7 stdio finding fixed via `DL-9.1`). All 3 failures are `unresolved_errors=5` (`RSS_SYNC_FAILED`, `retryable=0`, `action=NULL`, ids `2753`–`2757`, `HTTP 503`).
- **Exact next steps (`L8-A3-1..3`):** Classify upstream 5xx (`HTTP 503`) as `retryable=1` with clean non-`<nil>` error message + backoff retry + auto-resolve on later channel sync success; for terminal errors require non-null `action`; add gate check failing any unresolved row with `retryable=0 AND action IS NULL`; encode self-healing error lifecycle into `ACTIVE_PLAN v10` EG-2 and prove `64/64` x2 at one locked SHA.
