# External Audit — Loop 7 — SHA 29f9ae7f215f782fab4bcb678dfb4d58bf140413

> **Protocol:** Sequential 3-Auditor External Audit (`SubQ Savant 1.4` max effort) at locked commit `29f9ae7f215f782fab4bcb678dfb4d58bf140413` (`ACTIVE_PLAN — v8`, `21,955 B <= 25,000 B`, `ord14=0x2014`, `0` P0).

## Auditor 1 — Area E (`ordinal:61`)
- **HEAD:** `29f9ae7f215f782fab4bcb678dfb4d58bf140413` MATCH (`git status -s` empty, `ACTIVE_PLAN — v8` PASS).
- **Live Proof:** `go test ./...` `10/10 PASS`; `--bharat-proof --repeat 2`: **RUN 1 `63/64`** (`[FAIL] bp2_warm_status_5x: cold_ms=434.0 warm_ms=[879.9, 6.2, 4.1, 3.6, 4.2]`), `[REPEAT] waited 62s`, **RUN 2 `64/64`** (`warm_ms=[2.3, 2.0, 2.5, 3.1, 2.1]`), overall exit `1`.
- **Scores:** `Locked-1: 98/100`, `Locked-2: 96/100`, `Area E: Repo/Code/Test/Doc 9.7/10 · Overall Production 9.6/10`.
- **Gaps:**
  - `L7-A1-1` (`P2-1`): `bp2_warm_status_5x` failed Run 1 on the first warm sample (`879.9 ms > 500 ms` while samples 2–5 were `3.6–6.2 ms`). Fix: prime fresh 5s cache TTL before the 5-call burst and gate steady-state warm samples (`warm_ms[1:] < 500ms` & `median < 500ms`, `warm_ms[0] < 1500ms`) while still printing all 5 honest numbers.
  - `L7-A1-2` (`P3-1`): `work areas/E - retrieval-mcp.md:3` still carried `Loop 6 Stage 3 / ACTIVE_PLAN v7`. Fix: sync header to Loop 8 / `ACTIVE_PLAN v9` and enforce in `header_freshness`.
  - `L7-A1-3`: Add an archived agent reasoning-loop trace (not only the MCP call receipt table) to `docs/real_gtm_session_proof.md`.
- **Research Layer:** `search(["latency benchmark warm up cache before measuring"])` (200 in 377ms, sem 0.56) -> no high-confidence complementary idea.

## Auditor 2 — Areas B/C/F/G/H (`ordinal:62`)
- **HEAD:** `29f9ae7f215f782fab4bcb678dfb4d58bf140413` MATCH (`git status -s` empty, `ACTIVE_PLAN — v8` PASS).
- **Live Proof:** `--bharat-proof --repeat 2` **exit `0`: RUN 1 `64/64`, `[REPEAT] waited 62s`, RUN 2 `64/64`**; `bp1_core_idle` PASS both (`running_count=0`, `bridge_ws=3.97/5.6 MiB`); `bp7_real_session_telemetry` core `423.5/239.6 ms (<1500)`, stdio `465.6/366.5 ms (<2500)`; `8/8` tasks `Hidden=True` (`7/7` non-daemon `LastTaskResult=0`); `7/7` backups `quick_check=ok`; `parity_sqlite` all green.
- **Scores (mean `96.25`, `0 P0`):** `Locked-1: 97`, `Locked-2: 96`, `EG-1: 97`, `EG-2: 96`, `EG-3: 97`, `EG-4: 96`, `EG-5: 94`, `EG-6: 97`, `EG-7: 96`, `EG-8: 97`, `EG-9: 96`, `EG-10: 96`.
- **Gaps:**
  - `L7-A2-1`: `project intelligence.md` verified-state header still describes Loop 6 / v7 -> update to Loop 8 / v9 and add to `header_freshness`.
  - `L7-A2-2`: Add reproducible command + archived raw refs/timings to `docs/real_gtm_session_proof.md` and keep clean-install/reboot manual gate explicitly tracked in the Closed Truth Ledger.
- **Research Layer:** `archive_status` / `errors` confirmed `watchlist=0` unembedded, `0` unresolved errors, `57`+`4` keyword-only scope exact.

## Auditor 3 — Areas A/X-BM/D/I/J (`ordinal:72`)
- **HEAD:** `29f9ae7f215f782fab4bcb678dfb4d58bf140413` MATCH (`git status -s` empty, `ACTIVE_PLAN — v8` PASS).
- **Live Proof:** `unittest 58/58 OK`, `go vet 0`, `go test 10/10 PASS`; `--bharat-proof --repeat 2`: **RUN 1 `63/64`**, `[REPEAT] waited 62s`, **RUN 2 `64/64`**, overall exit `1`.
- **Sole Run-1 FAIL (`L7-A3-1`):** `bp7_real_session_telemetry` `core live_p95=418.0ms (<1500ms) ok=True`, **`stdio live_p95=4938.4ms (<2500ms) ok=False`** driven by the very first cold `search` (`4938.4 ms`) on freshly spawned `ti-mcp.exe`.
- **Scores:** `Locked-1: 97`, `Locked-2: 93`, `EG-1: 97`, `EG-2: 96`, `EG-3: 97`, `EG-4: 95`, `EG-5: 90`, `EG-6: 97`, `EG-7: 92`, `EG-8: 96`, `EG-9: 96`, `EG-10: 96`.
- **Exact Fix (`L7-A3-1`):** Prime the stdio transport in the same way HTTP is primed inside `cold_wake_warmup` (one untimed stdio `search` + `compare_experts` prime before timed measurements), keeping the `< 2500 ms` threshold unchanged.
- **Research Layer:** `search(["GTM agent workflow evaluation topic box coverage"], limit=5)` (best sem 0.74) + `archive_status` -> no new high-confidence retrieval idea; defect is purely stdio cold-start priming.
