# ACTIVE_PLAN - v25 (Tier: M) - COMPLETE (Loop 5 PASS 5/5 > 98.9)

## 0. Current Mandate & Scope Fence
- **Active Feature (Strict Ring 1/2, Non-GTM):** Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval across all 19 MCP discovery/search tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
- **Paused:** Full-product Loop 18 rough-edges polish is paused per Bharat directive.
- **Non-GTM Scope:** Skip GTM `ti_reference_ledger.md` and `eric_jordan_office.md` rounds (`0 bytes` diff).
- **Single Authorized Auditor (Bharat Override):** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Stop Condition:** Every locked and deliverable area (`Locked-1`, `Locked-2`, `Area F-1`, `Area F-2`, `Area F-3`) scores strictly **`> 98.9`** (`0.0-100.0`) - **ACHIEVED in Loop 5 (`99.5 / 99.5 / 99.1 / 99.6 / 99.0`)**.
- **Role Separation:** Neon = sole author of ALL `.go`/`.md` edits via GitHub MCP `push_files`. `TI Glm` = strictly Windows-only pull/build/test/verify runner.

## 1. Locked & Deliverable Areas (Final Loop 5 PASS Scores)

| Area | Loop 4 | Loop 5 | Status | Key Evidence / Action |
| :--- | :---: | :---: | :---: | :--- |
| `Locked-1` (Existing MCP Tools, Binary Invariants, Bridge Health & Zero-Regression) | 99.5 | **99.5** | **PASS** | `go vet=0`, `go test 10/10`, `64/64` `exit 0`, `HWND=0`, unauth `401` / Bearer `200`, `ti-mcp.exe` `4.07 MiB < 24 MiB`, `net/http=0`, `crypto/*=0`. |
| `Locked-2` (Living Docs, Schema Parity & Audit Integrity) | 98.6 | **99.5** | **PASS** | Recorded Loop 1-5 audit receipts in `audit_log_exclude_refs.md` (preserving `audit_log.md` `73,627 B` LF intact); synced `external_audit.md`, `ACTIVE_PLAN.md`, and `project&session notes.md`. |
| `Area F-1` (`exclude_refs` Pre-Truncation Filtering, Cross-Kind & Thread Expansion) | 99.1 | **99.1** | **PASS** | Both Loop 2 regressions fixed & live-verified on 2 real multi-member threads (`2123848516581892181` & `2122796684170162444`). |
| `Area F-2` (`exclude_ledger_path` Extraction, Union Merge, Security & Edge Cases) | 99.6 | **99.6** | **PASS** | P2-2 verified closed both transports; 5 security paths rejected uniformly; 258-ref ledger `overlap=0`; Union Merge (`258+4=262`) `ov=0`. |
| `Area F-3` (Dual-Transport Telemetry, Warnings, Observability & Live Proofs) | 99.0 | **99.0** | **PASS** | P2-2 verified closed live (`excl_warn_cnt=0`, `tel_warn_cnt=1`, `5c` invalid-ledger-only warning preserved) on both stdio and HTTP. |
| `Sub-Phase 1.1` (Protocol & Auditor Override) | PASS | PASS | **DONE** | Replaced `AUDIT_LOOP_PROTOCOL.md`, set `T3 Helium at High Effort`, `> 98.9`, `0.0-100.0`. |
| `Sub-Phase 1.2` (Canonical Filenames & Non-GTM Fence) | PASS | PASS | **DONE** | Zero clashes; `ti_reference_ledger.md` and `eric_jordan_office.md` untouched (`0 bytes` diff). |
| `Sub-Phase 2.1` (Core `exclude.go` Engine & `ExpandThreads`) | PASS | PASS | **DONE** | Fixed `args[j]=tid` SQL bind + object-array `members` unmarshal (`3ec64c62`). |
| `Sub-Phase 2.2` (MCP Schema & 19-Tool Wiring) | PASS | PASS | **DONE** | Added `exclude_refs` + `exclude_ledger_path` to all 19 tools; deduplicated warning footer (`8be15a54`). |
| `Sub-Phase 2.3` (Unit & SQLite Integration Tests) | PASS | PASS | **DONE** | `TestExpandThreadsObjectMembers` PASS (`0.03s`), `10/10` packages PASS. |
| `Sub-Phase 3.1` (Dual-Transport `5a-5d` Live Proofs) | PASS | PASS | **DONE** | `5a` `ov=0`, `5b` `28/28` bookmarks, `5c` invalid path warning, `5d` 258-ref ledger `ov=0`. |
| `Sub-Phase 3.2` (Loop 2 Regressions Closed Live) | PASS | PASS | **DONE** | Both `ExpandThreads` & `legacySearch` 0-result warnings verified live on stdio + HTTP. |
| `Sub-Phase 3.3` (Binary Build & Invariants) | PASS | PASS | **DONE** | `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13` (`vcs.revision=0201163c`, `vcs.modified=false` x3). |
| `Sub-Phase 3.4` (Live `v24` Warning-Dedup Proof) | PASS | PASS | **DONE** | Verified live both transports by `TI Glm` (`ordinal:670`) & `T3 Helium` (`ordinal:8`): `excl_warn_cnt=0`, `tel_warn_cnt=1`. |
| `Sub-Phase 3.5` (Zero-Regression Harness `--repeat 2`) | PASS | PASS | **DONE** | `64/64` x2 `exit 0` (`FAIL_COUNT=0`) verified at `LOCKED_SHA_v24 = 455c6251`; `64/64` `exit 0` at `LOCKED_SHA_v25`. |
| `Sub-Phase 4.1` (Final `project&session notes.md` Sync) | PASS | PASS | **DONE** | Synced `SOURCE_SHA_v24`, `BIN_SHA_v24`, `LOCKED_SHA_v25`, and Loop 5 PASS scores. |
| `Sub-Phase 4.2` (Loop 5 Final External Audit) | - | **PASS** | **DONE** | `T3 Helium at High Effort` (`ordinal:10`) scored **`99.5 / 99.5 / 99.1 / 99.6 / 99.0`** (**5/5 PASS `> 98.9`**). |

## 2. Sub-Phase Execution Tracker
- **Sub-Phase 1.1 (`DONE`):** Global protocol upgraded, `T3 Helium at High Effort` set as sole external auditor.
- **Sub-Phase 1.2 (`DONE`):** Canonical filenames aligned; non-GTM scope fenced (`0 bytes` diff on GTM docs).
- **Sub-Phase 2.1 (`DONE`):** `go/internal/search/exclude.go` shipped with `ExpandThreads` fix (`3ec64c62`).
- **Sub-Phase 2.2 (`DONE`):** `go/internal/mcp/server.go` shipped with `appendExcludeWarnings` dedup (`8be15a54`).
- **Sub-Phase 2.3 (`DONE`):** `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` packages PASS).
- **Sub-Phase 3.1 (`DONE`):** `5a-5d` + Union Merge (`258+4=262`) verified live on stdio + HTTP.
- **Sub-Phase 3.2 (`DONE`):** Both Loop 2 regressions verified closed live on 2 real threads + 0-result `legacySearch`.
- **Sub-Phase 3.3 (`DONE`):** `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13` built from `0201163c` (`vcs.modified=false` x3).
- **Sub-Phase 3.4 (`DONE`):** Single non-duplicated warning on `REG2` verified live on both stdio and HTTP (`excl_warn_cnt=0`).
- **Sub-Phase 3.5 (`DONE`):** `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` (`64/64` x2 `exit 0`).
- **Sub-Phase 4.1 (`DONE`):** `project&session notes.md` synced with `SOURCE_SHA_v24`, `BIN_SHA_v24`, `LOCKED_SHA_v25`, and Loop 5 PASS scores.
- **Sub-Phase 4.2 (`DONE`):** Loop 5 Final External Audit on `T3 Helium at High Effort` (`ordinal:10`) -> **PASS (`99.5 / 99.5 / 99.1 / 99.6 / 99.0`)**.

## 3. Closed Truth Ledger
- **Verified SHAs:** `SOURCE_SHA_v24 = 8be15a5452c35b650d102407bf1fb8091c804575` (`vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`), `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13`, `LOCKED_SHA_v24 = 455c6251944db753e21ba1178fc4ce9522d9f126`, `LOCKED_SHA_v25 = 211b0c82b428f20229bbec55ecc0f63d2eaceefe`.
- **Bookmark Parity:** `28/28 bookmarks` (`5b` live proof: `0 net-new rows - excluded 28 known hits of 28`).
- **Zero-Window & Security:** `ti-bridge.exe` PE `0x20B` `Subsystem=2`, `MainWindowHandle=0`, unauth `/health=401`, Bearer `/health=200`.
- **Size & Dependency Caps:** `ti-mcp.exe` `< 24 MiB`, `net/http=0`, `crypto/*=0`, `vcs.modified=false` x3.
- **Disclosed Non-Blocking Item:** `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`) copies 7 maps manually instead of `base.Clone()` and does not propagate `related_content` hit count back to `base` (exclusion itself works: `still_present=False`).
