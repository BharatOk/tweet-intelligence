# Tweet Intelligence - Feature Audit Log (`exclude_refs` + `exclude_ledger_path`, Loops 1-5)

> Preserves the Loop 1-15 full-product archive in `audit_log.md` (`73,627 B` LF, last commit `0a0718d`) completely intact without inline-rewrite truncation risk. Records all Stage 4/5 receipts for the non-GTM Ring 1/2 `exclude_refs` + `exclude_ledger_path` feature loop (`T3 Helium at High Effort`, `> 98.9` stop condition).

## Score Trajectory (`0.0-100.0`, Stop Condition Strictly `> 98.9`)

| Area | Loop 1 (`55b189de`) | Loop 2 (`38fc1b86`) | Loop 3 (`b7feed20`) | Loop 4 (`455c6251`) | Loop 5 (`211b0c82`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Locked-1`** - Existing MCP Tools, Binary Invariants, Bridge Health & Zero-Regression | 96.0 | 96.0 | **99.5** | **99.5** | **99.5** |
| **`Locked-2`** - Living Docs, Schema Parity & Audit Integrity | 93.5 | 97.5 | 98.8 | 98.6 | **99.5** |
| **`Area F-1`** - `exclude_refs` Pre-Truncation Filtering, Cross-Kind & Thread Expansion | 96.5 | 86.0 | **99.1** | **99.1** | **99.1** |
| **`Area F-2`** - `exclude_ledger_path` Extraction, Union Merge, Security & Edge Cases | 94.5 | 95.5 | **99.4** | **99.6** | **99.6** |
| **`Area F-3`** - Dual-Transport Telemetry, Warnings, Observability & Live Proofs | 93.0 | 97.0 | 98.6 | **99.0** | **99.0** |
| **Verdict** | NO-PASS | NO-PASS | NO-PASS | NO-PASS | **PASS (5/5)** |

## Contemporaneous Stage 4 & Stage 5 Receipts

### Loop 1 (`55b189de`) - Initial Feature Audit
- **Auditor:** `T3 Helium at High Effort` (`mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Outcome:** NO-PASS (`96.0 / 93.5 / 96.5 / 94.5 / 93.0`).
- **Key Actions Taken (`v21` -> `v22`):** Added `exclude_refs` & `exclude_ledger_path` across all 19 MCP tools, addressed Loop 1 `ExpandThreads` findings in `v22`, updated `work areas/E - retrieval-mcp.md` to `28/28 bookmarks`, and ran live `5a-5d` proofs.

### Loop 2 (`LOCKED_SHA_v22 = 38fc1b868a021467b90cdcdd39dc4a95be9aec57`, `BIN_SHA_v22 = b39f4eec443e83ee2fde326b7e39d3b768bee717`)
- **Auditor:** `T3 Helium at High Effort` (`ordinal:4`).
- **Outcome:** NO-PASS (`96.0 / 97.5 / 86.0 / 95.5 / 97.0`).
- **Regressions Caught & Fixed in `v23`:**
  1. `go/internal/search/exclude.go:412` - `args = append(args, tid)` after `make([]any, len(chunk))` bound SQL `NULL` in `ExpandThreads`, leaking member `2123850306153062427`. Fixed in `3ec64c62` (`args[j] = tid` + object-array `members` unmarshal + temp-SQLite `TestExpandThreadsObjectMembers`).
  2. `go/internal/mcp/server.go:1053-1054` (post-`v24` line numbers) - `legacySearch` 0-result branch omitted `appendExcludeWarnings`. Fixed in `bf8d980a`.

### Loop 3 (`LOCKED_SHA_v23 = b7feed20a5335f6bd16fd4cd1660c9477a36eb40`, `SOURCE_SHA_v23 = bf8d980a18f1f48ac118f041750825bca3de8757`, `BIN_SHA_v23 = 36a47c495ab5e07837b85930fc402d4c157bae4b`)
- **Auditor:** `T3 Helium at High Effort` (`ordinal:6`).
- **Outcome:** NO-PASS (`99.5 / 98.8 / 99.1 / 99.4 / 98.6`) - **3/5 PASS `> 98.9`**.
- **Verified Live (both stdio & HTTP):** `go vet=0`, `go test 10/10`, `64/64` x2 `exit 0`; **Regression #1 closed** on 2 real multi-member threads (`2123848516581892181` & `2122796684170162444`); **Regression #2 closed**; `5a-5d` + Union Merge (`258+4=262`) all PASS; 5 security/invalid paths rejected uniformly (`isErr=False`).
- **P2s Logged:** P2-1 (`cloneExcludeWithSeed` manual 7-map copy + `related_content` HitCount `0`), P2-2 (duplicate `[exclude warning: ...]` on `REG2`), P2-3 (missing Loop 1-3 audit receipts & stale `ACTIVE_PLAN.md`).

### Loop 4 (`LOCKED_SHA_v24 = 455c6251944db753e21ba1178fc4ce9522d9f126`, `SOURCE_SHA_v24 = 8be15a5452c35b650d102407bf1fb8091c804575`, `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13`)
- **Auditor:** `T3 Helium at High Effort` (`ordinal:8`).
- **Outcome:** NO-PASS (`99.5 / 98.6 / 99.1 / 99.6 / 99.0`) - **4/5 PASS `> 98.9`**.
- **Verified Live (`TI Glm` `ordinal:670` + `T3 Helium` `ordinal:8`, both stdio & HTTP):**
  - `go vet=0`, `go test -count=1 ./...` (`10/10` packages PASS).
  - Binaries (`vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`, `vcs.modified=false` x3): `ti-core.exe` `6,656,000 B`, `ti-mcp.exe` `4,266,496 B` (`4.07 MiB < 24 MiB`, `net/http=0`, `crypto=0`), `ti-bridge.exe` `3,002,368 B` (`PE_SUBSYSTEM=2`).
  - Bridge: `\TweetIntelBridge` PID `2436`, `MainWindowHandle=0`, unauth `/health=401`, Bearer `/health=200` (`core:awake`).
  - `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2`: **`64/64` x2, `AGENT_LOOP_CHECK_EXIT=0`**.
  - **P2-2 (`server.go:639`) CLOSED:** `P2_2_REG2` returned `isErr=False`, `excl_warn_cnt=0`, `tel_warn_cnt=1`, exact single combined line `[exclude_refs: 1 unique (excluded 1 known hits) | exclude_ledger_warning: exclude_ledger_path unreadable or invalid]`. `5c` (invalid ledger only) preserved exact `[exclude warning: exclude_ledger_path unreadable or invalid]`.
  - `REG1`, `5a` (`overlap=0`), `5b` (`0 net-new rows - excluded 28 known hits of 28`) all **PASS** on both transports.

### Loop 5 (`LOCKED_SHA_v25 = 211b0c82b428f20229bbec55ecc0f63d2eaceefe`, docs-only delta from `455c6251`)
- **Auditor:** `T3 Helium at High Effort` (`ordinal:10`).
- **Outcome:** **PASS (`99.5 / 99.5 / 99.1 / 99.6 / 99.0`) - 5/5 Areas Strictly `> 98.9`!**
- **Verified Live (`T3 Helium` `ordinal:10`):**
  - `git diff --stat 455c6251..211b0c82`: docs-only (4 files, `+108/-63`); `RESTRICTED_DIFF_BYTES=0` (`go/`, `bin/`, `audit_log.md`, `ti_reference_ledger.md`, `eric_jordan_room.md`, `eric_jordan_office.md`, `BHARATS_VERBATIM_PROMPTS.md`).
  - All 11 cited commit SHAs verified verbatim (`55b189de`, `38fc1b86`, `3ec64c62`, `bf8d980a`, `b7feed20`, `8be15a54`, `0201163c`, `5db8709a`, `455c6251`, `946aed8f`, `211b0c82`).
  - `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof`: **`64/64` `AGENT_LOOP_CHECK_EXIT=0`**.
  - **Disclosed Non-Blocking Items:** `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`) copies 7 maps manually and does not propagate `related_content` hit counts back to `base` (`still_present=False`); `isUnsafeLedgerPath` delegates Windows ADS rejection to `os.Stat`; stdio 258-ref ledger latency (`3424.6ms` vs warm HTTP `478.2ms`); `audit_log.md` (`73,627 B` LF) preserved untouched at `0a0718d`.

## Correction Note (2026-12-25)
- Current `audit_log.md` = 74,082 B; current `go/internal/search/research.go` = 154,452 B (verified by file size 2026-12-25; earlier receipts citing 73,627 B / 148,999 B are superseded on size only, all other receipt content unchanged).
