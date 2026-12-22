# External Audit — Loop 6 — SHA 075295d5250f6261b468804f916e4028df12e570

## 1. Auditor 1 (Area E — `mcp:c1919447-3f4f-4767-8500-9751ace52bd3`, `ordinal:59`)
- **Verified HEAD:** `075295d5250f6261b468804f916e4028df12e570` (character-for-character match, clean tree, `ACTIVE_PLAN — v7` `ord14=0x2014`).
- **Live Proof:** `--bharat-proof --repeat 2` -> **RUN 1 `63/63` PASS**, `[REPEAT] waited 62s`, **RUN 2 `63/63` PASS** (`bridge_ws=4.44 MiB`, `peak_ws=18.25–18.88 MiB`, `attributed_busy=0`, `unattributed_leak=0`, `0` active Helium, `0` living/audit_log HTML comments).
- **Scores:** Locked-1 **`98/100`** (was 97), Locked-2 **`97/100`** (was 93), Area E **`99/100`** (`Repo/Code/Test/Doc 9.9/10`, `Overall Production 9.9/10`, was 94) — **0 P0–P3 gaps**.
- **Steps to 100 / 50x (`L6-A1-1`):** Archive a real end-to-end GTM agent session transcript solving a real Bharat GTM problem as proof; extend `parity_sqlite` needles as needed.

## 2. Auditor 2 (Areas B/C/F/G/H — `mcp:5e9cc145-1da4-4205-b36b-611042907bb0`, `ordinal:61`)
- **Verified HEAD:** `075295d5250f6261b468804f916e4028df12e570` (match, clean tree, `v7` PASS).
- **Live Proof:** `--bharat-proof --repeat 2` -> **exit `0`: RUN 1 `63/63`, `[REPEAT] waited 104s`, RUN 2 `63/63`** (`bridge_ws=6.56/5.23 MiB`, `HWND=0`, `8/8` hidden tasks, `7/7` non-daemon `LastTaskResult=0`, `7/7` backups ok).
- **Scores:** Overall mean **`95.2/100`** (up from `94.6`, **`0 P0`**): Locked-1 `96`, Locked-2 `94`, EG-1 `96`, EG-2 `95`, EG-3 `96`, EG-4 `95`, EG-5 `93`, EG-6 `96`, EG-7 `95`, EG-8 `96`.
- **Concrete Gaps & Required v8 Steps:**
  - `L6-A2-1` (`Locked-2`, `EG-1`): `stdio p95 = 2,405.6 ms` (96% of 2,500 ms budget, ~10x slower than HTTP `232–276 ms`); add per-tool latency breakdown & warm budget across both transports.
  - `L6-A2-2` (`Locked-1`, `EG-7`): Manual baseline (`25 min × 2 runs/wk`) is an asserted constant rather than a measured/cited human baseline + real archived GTM agent session.
  - `L6-A2-3` (`EG-2`, `EG-4`, `EG-5`): Add cloud/local watchlist diff test (`34/34`), explicit truth ledger of open/terminal items, and keep growth-tolerant restore rehearsal in gate.
  - `L6-A2-4` (`Locked-2`): Normalize repo-sync command (explicit refspec `git pull --ff-only origin master`) and track external rounds toward `> 96` / `D-127 >= 99`.

## 3. Auditor 3 (Areas A/X-BM/D/I/J — `mcp:08c3f068-7074-4642-8c62-a46249faed4d`, `ordinal:70`)
- **Verified HEAD:** `075295d5250f6261b468804f916e4028df12e570` (match, clean tree, `v7` PASS).
- **Live Proof:** `--bharat-proof --repeat 2` -> `[REPEAT] waited 62s`, `bp1_core_idle` **PASS both runs** (idle race fixed!), Go `10/10`, Python `58/58`, Vitest `41/41 (326/326)`, `parity_sqlite` PASS — **SINGLE DETERMINISTIC FAIL both runs (`62/63`)**: `bp7_real_session_telemetry` failed because persistent cumulative ring buffer `data/mcp_telemetry.json` retained historical slow call `p95=11,458.2 ms > 2,500 ms` (`stdio p95=2,405.6 ms ok=True`).
- **Scores:** Locked-1 `96`, Locked-2 `91`, EG-1 `96`, EG-2 `95`, EG-3 `97`, EG-4 `94`, EG-5 `87`, EG-6 `97`, EG-7 `90`, EG-8 `95`, EG-9 `96`, EG-10 `95`.
- **Concrete Gaps & Required v8 Steps:**
  - `L6-A3-1` (`Locked-2`, `EG-5`, `EG-7`): Fix `bp7_real_session_telemetry` p95 window semantics (separate live per-run warm p95 budget from historical all-time ring buffer so a single historical cold outlier never permanently poisons the gate) and re-prove `63/63` x2 green!
  - `L6-A3-2` (`EG-2`, `EG-6`, `EG-8`): Persist per-handle `last_seen_at` summary in `bp2_watchlist_freshness` detail; scan live `.env` key names + `config.json` + `AGENTS.md` in `bp6_helium_ban_check`; extend `parity_sqlite` to cover `bookmarks` (`26`) and `unresolved_errors` (`0`).
  - `L6-A3-3` (`EG-9`, `EG-10`): Add `bp3_lock_contention_test` (second concurrent acquirer detects/waits on `ProofLock` cleanly) and an unknown-process mutation case in `bp3_busy_window_mutation`.
