# ACTIVE_PLAN — v4

> **Loop 3 Upgrade (2026-12-21):** Single canonical plan at repo root. Upgraded from `v3` (`9a9b22b7` / Stage 4 `6e3c956b`) using Loop 2 External Audit (`external_audit.md`: `Locked-1: 95, Locked-2: 92, Area E: 97`; `0 P0/P1/P2`, `2 P3`: header em-dash nit + `/v1/status` `15,114 ms`), `eric_jordan_room.md` (`EJ-L3-1`), and `research_findings.md` (`R-5`).

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (`EG-1`–`EG-5` from `BHARATS_VERBATIM_PROMPTS.md`):**
  - `EG-1` — **Agent GTM Intelligence Layer (`D-059`):** Desktop agents use `http://127.0.0.1:3011/mcp` (`D-122`, stdio fallback `bin/ti-mcp.exe`) for manifest-first, budget-aware, sourced research across X, YouTube transcripts/Topic Boxes, X Media Vision, and LinkedIn posts/carousels.
    - *Live Proof:* `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` exits `0` (22 base checks + 3 multi-session GTM evals across both transports with `total_chars <= 30000` & `citation_count >= 1`).
  - `EG-2` — **Signal-Pure, Untruncated, Zero-Touch 24/7 Capture (`D-025`/`D-121`/`D-128`/`D-129`/`D-130`):** Full authored text + Vision-LLM-only media (`D-114`), mandatory X Bell Sync & `cdp-share` `:9333` cookie self-heal.
    - *Live Proof:* `archive_status` `watchlist=0` unembedded, `errors(unresolved_only=true)=0`, `python -m unittest discover -s tests` `100%` OK.
  - `EG-3` — **Invisible Footprint on an 8 GB Windows 11 Laptop (`D-110`/`D-123`/`D-125`):** `ti-core.exe` `0.0 MiB RAM / 0.0% CPU` idle (60s auto-exit) and `< 50 MiB` active; `ti-bridge.exe` `HWND=0` / `< 10 MiB` WS; `ti-mcp.exe` `< 24 MiB` Peak WS/Private; `0` `net/http`/`crypto/*` Go deps; PE `.data < 1 MiB`.
    - *Live Proof:* `--bharat-proof` Step 1 proves `ti-core.exe` idle `0.0 MiB` (`running_count==0`, bridge `/health 200 OK`) FIRST before waking; warm `5/5` `GET :3011/v1/status < 500 ms`; `data/mcp_telemetry.json < 8 KiB` persisted across flush; 36-call `ti-mcp.exe < 24 MiB`.
  - `EG-4` — **Honest, Durable, Self-Healing Operations & UI (`D-027`/`D-086`/`D-104`/`D-130`):** Standalone dashboard (`:3011/`), verified SQLite backups, `100%` `>=13m` YouTube Topic Box coverage, current InnerTube client metadata, truthful `BOOKMARKS_AUTH_EXPIRED`, and 5-doc live DB parity.
    - *Live Proof:* `npx vitest run` (`100%` PASS), `yt_ge13m_box` `100%`, `PRAGMA quick_check=ok`, `foreign_key_check=0`, `--check-docs` 5-doc parity PASS.
  - `EG-5` — **Empirical Truth Over Code Tests (`D-137` + `D-127`):** Protocol stop condition **`>96`** every area; Bharat `D-127` release gate **`>= 99/100`** on two consecutive rounds. **No version is final until one further audit round returns >= 99 on every area.**
    - *Live Proof:* `git status --short` empty (committed `vcs.modified=false` binaries), `ord(open('ACTIVE_PLAN.md', encoding='utf-8').readline()[14]) == 0x2014`, CRLF `bare_LF=0`, zero unaddressed `v{N-1}` `FAIL` rows.
  - **50x "Bharat Proof" Bar:** Single executable command `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` exits `0`, proving idle `0.0 MiB` before wake, warm `5/5` `/v1/status < 500 ms`, persisted `mcp_telemetry.json < 8 KiB`, 3 multi-session GTM workflows + token scorecard across HTTP & stdio (`@MitchellKeller_`, `@ENowoslawski`, `@andrehaykaljr`), mechanical `v{N-1}` `FAIL` & `U+2014` em-dash gates, and live 5-doc DB parity.

- **Cross-Version `FAIL` Continuity Rule (Mandatory):**
  - *Every `FAIL` row in `v{N-1}`'s `audit_log.md` must be explicitly superseded or re-planned in `v{N}`'s Delta Ledger; any unaddressed `v{N-1}` `FAIL` mechanically invalidates `v{N}` (enforced by `scripts/agent_loop_check.py --bharat-proof`, exit `1`).*
  - **Retroactive Verification:** Loop 1 `STEP-3.3.1: FAIL` (`23/75` YT descriptions probed via `yt_dlp`) was **superseded by Loop 2 `STEP-3.3: PASS`** (`75/75` probed via InnerTube, `remaining_unprobed=0`, `0` errors). Loop 2 had **`0` `FAIL` rows** (`7/7` PASS).

- **Delta Ledger (`v3` -> `v4`):**
  - `DL-4.1` (`Audit-L2-P3-1` -> `§0` & `STEP-3.1`/`STEP-3.4`): Add Cross-Version `FAIL` Continuity Rule + retroactive Loop 1 `STEP-3.3.1: FAIL` -> Loop 2 `STEP-3.3: PASS` closure + mechanical `ord(line1[14]) == 0x2014` UTF-8 em-dash gate.
  - `DL-4.2` (`Audit-L2-P3-2`, `R-5` -> `STEP-3.2`): Bound warm `GET :3011/v1/status` `< 500 ms` via `GetActiveRunReadOnly()` (move `reapStaleScheduledXRuns()` off hot path to startup + lazy `>= 60s` interval, move `ensureStatusIndexes()` to `SetEngine`), `5s` TTL cache + single-flight background refresh + `350 ms` `select` timeout + `server_ms` + `status_stale`.
  - `DL-4.3` (`Audit-L2-E`, `R-5` -> `STEP-3.3`): Zero-dep `MCPTelemetry` persistence (`Load`/`Flush`, atomic write, `< 8 KiB`, corrupt-JSON safe, per-process isolated `data/mcp_telemetry.json` & `data/mcp_telemetry_stdio.json`).
  - `DL-4.4` (`EJ-L3-1`, `R-5` -> `STEP-3.4`): Upgrade `scripts/agent_loop_check.py` with `--bharat-proof` (idle `0.0 MiB` FIRST, 3 multi-session GTM evals + token scorecard, warm `5/5` `/v1/status < 500 ms`, `v{N-1}` FAIL & em-dash gates, 5-doc parity).
  - `DL-4.5` (`Loop 2 Noticed` -> `STEP-3.5`): Box remaining unboxed `>=13m` YouTube video (`Ghu6Od2nCuA`) to `100%`; update `go/internal/youtube/sync.go:1372` `clientVersion` to `"2.20261221.00.00"` + `microformat.description.simpleText` fallback (`sync.go:1357`) + unit test.
  - `DL-4.6` (`EG-5` -> `STEP-3.6`): Sync living docs to live DB counts, commit `SOURCE_SHA`, rebuild clean `vcs.modified=false` binaries, commit `BIN_SHA`, restart `\TweetIntelBridge` (`HWND=0`), pass all gates + `--bharat-proof`, push clean empty `git status --short`.

## 1. Load-Bearing Assumptions & Inversion Register
1. **Read-only GET handlers never write SQLite:** `handleStatus` uses `GetActiveRunReadOnly()` + `5s` TTL cache + `350 ms` timeout so `busy_timeout=15000ms` can never stall status polling.
2. **Per-process telemetry isolation on Windows:** `ti-core` writes `data/mcp_telemetry.json`; `ti-mcp` writes `data/mcp_telemetry_stdio.json`; zero cross-process NTFS lock contention.
3. **Zero-`net/http` / zero-`crypto/*` Go stack:** `telemetry.go` adds only `encoding/json`, `os`, `path/filepath` (verified via `go list -deps`).
4. **Idle proof MUST run before waking `ti-core`:** `--bharat-proof` calls passive `GET :3011/health` first and verifies `ti-core.exe` `running_count==0` (`0.0 MiB`).
5. **Clean committed binaries:** rebuild all 3 binaries strictly after committing `SOURCE_SHA` so `vcs.modified=false`, then commit `BIN_SHA` for empty `git status --short`.

## 2. Phase Architecture
- **Phase 1 (`STEP-3.1`):** Archive Loop 2 External Audit (`external_audit.md`, `audit_log.md`), append `EJ-L3-1` (`eric_jordan_room.md`) & `R-5` (`research_findings.md`), upgrade `ACTIVE_PLAN.md` to `# ACTIVE_PLAN — v4`.
- **Phase 2 (`STEP-3.2`–`STEP-3.3`):** Bound warm `/v1/status < 500 ms` with unit tests; persist per-process `MCPTelemetry` ring buffers with round-trip, `< 8 KiB`, and corrupt-JSON tests.
- **Phase 3 (`STEP-3.4`–`STEP-3.6`):** Upgrade `scripts/agent_loop_check.py` with `--bharat-proof` & 5-doc `--check-docs`; close YouTube boxing (`100%`) & InnerTube residuals; sync docs, commit `SOURCE_SHA`, rebuild & commit `BIN_SHA`, restart bridge, run full empirical proof & push.
- **Phase 4 (`Sub-Phase 4.1`–`4.2`):**
  - `Sub-Phase 4.1`: Independent verifier audits every step in `v4` against live runtime (`audit_log.md`).
  - `Sub-Phase 4.2`: Primary External Auditor (`SubQ Savant 1.4 'Max' Effort`) verifies pushed `HEAD` SHA toward **`>= 99/100` x2** (`D-127`).

## 3. Pruned / Replaced Low-Reward Steps
1. Synchronous `reapStaleScheduledXRuns()` & `ensureStatusIndexes()` inside `handleStatus` (`15.1s` stall) — replaced by `GetActiveRunReadOnly()`, startup/lazy `>= 60s` reaping, and `5s` TTL cache.
2. Ephemeral in-memory-only `MCPTelemetry` — replaced by per-process atomic JSON persistence (`< 8 KiB`).
3. Shared telemetry file across `ti-core` and `ti-mcp` — rejected due to Windows NTFS lock collisions.
4. Stale `WEB 2.20250101.00.00` InnerTube `clientVersion` — updated to `2.20261221.00.00` + `simpleText` fallback.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- **Deliverable Header:** `# Tweet Intelligence — v4`
- **Canonical Docs (CRLF `bare_LF=0`, `0` HTML comments on living docs):** `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v4`, `ord(line1[14]) == 0x2014`, `<= 25,000 B`), `external_audit.md`, `audit_log.md`, `eric_jordan_room.md`, `research_findings.md`, `BHARATS_VERBATIM_PROMPTS.md`, `context/AUDIT_LOOP_PROTOCOL.md`, `project intelligence.md` (`<= 35,000 B`), `project&session notes.md` (`<= 15,000 B`), `work areas/A..J`.
- **Hard Pass Criteria:** Any unaddressed `v{N-1}` `FAIL` mechanically invalidates `v{N}`. All of the following must exit `0`: `go vet ./...`, `go test -count=1 ./...`, `go list -deps` (`0` `net/http` / `0` `crypto/*`), `npx vitest run`, `python -m unittest discover -s tests`, `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof`, 36-call `ti-mcp.exe < 24 MiB`, `ti-bridge.exe` `HWND=0` / `< 10 MiB`, `ti-core.exe` `0.0 MiB` idle, `PRAGMA quick_check=ok`, `foreign_key_check=0`, `git status --short` empty.
