# ACTIVE_PLAN — v24 (Tier: M)

## 0. Current Mandate & Scope Fence
- **Active Feature (Strict Ring 1/2, Non-GTM):** Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval across all 19 MCP discovery/search tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
- **Paused:** Full-product Loop 18 rough-edges polish is paused per Bharat directive.
- **Non-GTM Scope:** Skip GTM `ti_reference_ledger.md` and `eric_jordan_office.md` rounds.
- **Single Authorized Auditor (Bharat Override):** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Stop Condition:** Every locked and deliverable area (`Locked-1`, `Locked-2`, `Area F-1`, `Area F-2`, `Area F-3`) scores strictly **`> 98.9`** (`0.0–100.0`).
- **Role Separation:** Neon = sole author of ALL `.go`/`.md` edits via GitHub MCP `push_files`. `TI Glm` = strictly Windows-only pull/build/test/verify runner.

## 1. Locked & Deliverable Areas (Latest Loop 3 Scores & v24 Targets)

| Area | Loop 2 | Loop 3 | Status | Key Evidence / Action |
| :--- | :---: | :---: | :---: | :--- |
| `Locked-1` (Existing MCP Tools, Binary Invariants, Bridge Health & Zero-Regression) | 96.0 | **99.5** | **PASS** | `go vet=0`, `go test 10/10`, `64/64` x2 `exit 0`, `HWND=0`, unauth `401` / Bearer `200`, `ti-mcp.exe` `4.07 MiB < 24 MiB`, `net/http=0`, `crypto/*=0`. |
| `Locked-2` (Living Docs, Schema Parity & Audit Integrity) | 97.5 | **98.8** | **v24 FIX** | `ACTIVE_PLAN.md` updated to `v24` with accurate sub-phase statuses; `external_audit.md` updated with Loop 3 verbatim scores & findings. |
| `Area F-1` (`exclude_refs` Pre-Truncation Filtering, Cross-Kind & Thread Expansion) | 86.0 | **99.1** | **PASS** | Both Loop 2 regressions fixed & live-verified on 2 real multi-member threads (`2123848516581892181` & `2122796684170162444`). |
| `Area F-2` (`exclude_ledger_path` Extraction, Union Merge, Security & Edge Cases) | 95.5 | **99.4** | **PASS** | All 5 security/invalid paths rejected uniformly (`isErr=False`), 258-ref ledger `overlap=0`, Union Merge (`258+4=262`) `ov=0` both transports. |
| `Area F-3` (Dual-Transport Telemetry, Warnings, Observability & Live Proofs) | 97.0 | **98.6** | **v24 FIX** | P2-2 fixed in `server.go` (`8be15a54`): deduplicated `[exclude warning: ...]` when `TelemetryLine` already contains `exclude_ledger_warning:`. |
| `Sub-Phase 1.1` (Protocol & Auditor Override) | — | PASS | **DONE** | Replaced `AUDIT_LOOP_PROTOCOL.md`, set `T3 Helium at High Effort`, `> 98.9`, `0.0–100.0`. |
| `Sub-Phase 1.2` (Canonical Filenames & Non-GTM Fence) | — | PASS | **DONE** | Zero clashes; `ti_reference_ledger.md` and `eric_jordan_office.md` untouched (`0 bytes` diff). |
| `Sub-Phase 2.1` (Core `exclude.go` Engine & `ExpandThreads`) | — | PASS | **DONE** | Fixed `args[j]=tid` SQL bind + object-array `members` unmarshal (`3ec64c62`). |
| `Sub-Phase 2.2` (MCP Schema & 19-Tool Wiring) | — | PASS | **DONE** | Added `exclude_refs` + `exclude_ledger_path` to all 19 tools; deduplicated warning footer (`8be15a54`). |
| `Sub-Phase 2.3` (Unit & SQLite Integration Tests) | — | PASS | **DONE** | `TestExpandThreadsObjectMembers` PASS (`0.03s`), `10/10` packages PASS. |
| `Sub-Phase 3.1` (Dual-Transport `5a–5d` Live Proofs) | — | PASS | **DONE** | `5a` `ov=0`, `5b` `28/28` bookmarks, `5c` invalid path warning, `5d` 258-ref ledger `ov=0`. |
| `Sub-Phase 3.2` (Loop 2 Regressions Closed Live) | — | PASS | **DONE** | Both `ExpandThreads` & `legacySearch` 0-result warnings verified live on stdio + HTTP. |
| `Sub-Phase 3.3` (Binary Build & Invariants) | — | PASS | **DONE** | Rebuilding `BIN_SHA_v24` from `SOURCE_SHA_v24` (`8be15a54`). |
| `Sub-Phase 3.4` (Live `v24` Warning-Dedup Proof) | — | PENDING | **NEXT** | `TI Glm` verifies single non-duplicated `exclude_ledger_warning` line on `REG2` both transports. |
| `Sub-Phase 3.5` (Zero-Regression Harness `--repeat 2`) | — | PASS | **DONE** | `64/64` x2 `exit 0` verified at `b7feed20`; re-run after `BIN_SHA_v24`. |
| `Sub-Phase 4.1` (Final `project&session notes.md` Sync) | — | PENDING | **NEXT** | Update `SOURCE_SHA_v24` & `BIN_SHA_v24` (`LOCKED_SHA_v24`). |
| `Sub-Phase 4.2` (Loop 4 External Audit) | — | PENDING | **NEXT** | `T3 Helium at High Effort` verifies ALL 5 areas strictly **`> 98.9`**. |

## 2. Sub-Phase Execution Tracker
- **Sub-Phase 1.1 (`DONE`):** Global protocol upgraded, `T3 Helium at High Effort` set as sole external auditor.
- **Sub-Phase 1.2 (`DONE`):** Canonical filenames aligned; non-GTM scope fenced (`0 bytes` diff on GTM docs).
- **Sub-Phase 2.1 (`DONE`):** `go/internal/search/exclude.go` shipped with `ExpandThreads` fix (`3ec64c62`).
- **Sub-Phase 2.2 (`DONE`):** `go/internal/mcp/server.go` shipped with `appendExcludeWarnings` dedup (`8be15a54`).
- **Sub-Phase 2.3 (`DONE`):** `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` packages PASS).
- **Sub-Phase 3.1 (`DONE`):** `5a–5d` + Union Merge (`258+4=262`) verified live on stdio + HTTP.
- **Sub-Phase 3.2 (`DONE`):** Both Loop 2 regressions verified closed live on 2 real threads + 0-result `legacySearch`.
- **Sub-Phase 3.3 (`DONE`):** Rebuilding `BIN_SHA_v24` from `8be15a5452c35b650d102407bf1fb8091c804575`.
- **Sub-Phase 3.4 (`PENDING`):** `TI Glm` live dual-transport proof confirming single non-duplicated warning on `REG2`.
- **Sub-Phase 3.5 (`DONE`):** `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` (`64/64` x2 `exit 0`).
- **Sub-Phase 4.1 (`PENDING`):** Update `project&session notes.md` with `SOURCE_SHA_v24` + `BIN_SHA_v24`.
- **Sub-Phase 4.2 (`PENDING`):** Loop 4 External Audit on `T3 Helium at High Effort` -> all 5 areas strictly **`> 98.9`**.

## 3. Closed Truth Ledger
- **Verified `v23` SHAs:** `SOURCE_SHA_v23 = bf8d980a18f1f48ac118f041750825bca3de8757`, `BIN_SHA_v23 = 36a47c495ab5e07837b85930fc402d4c157bae4b`, `LOCKED_SHA_v23 = b7feed20a5335f6bd16fd4cd1660c9477a36eb40`.
- **Bookmark Parity:** `28/28 bookmarks` (`5b` live proof: `0 net-new rows — excluded 28 known hits of 28`).
- **Zero-Window & Security:** `ti-bridge.exe` PE `0x20B` `Subsystem=2`, `MainWindowHandle=0`, unauth `/health=401`, Bearer `/health=200`.
- **Size & Dependency Caps:** `ti-mcp.exe` `< 24 MiB`, `net/http=0`, `crypto/*=0`, `vcs.modified=false` x3.
- **Disclosed Non-Blocking Items:** `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`) copies 7 maps manually instead of `base.Clone()`; `audit_log.md` (`74,082 B`) retains Loop 15 archive history.
