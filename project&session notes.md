# Project & Session Notes - Updated 2026-12-24 (v25 - LOOP 5 PASS 5/5)

## Current Feature Loop (Ring 1/2, Non-GTM) - COMPLETE
- **Feature:** Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval across all 19 MCP discovery/search tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
- **Single External Auditor (Bharat Override):** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Stop Condition:** Every locked & deliverable area (`Locked-1`, `Locked-2`, `Area F-1`, `Area F-2`, `Area F-3`) scores strictly `> 98.9` (`0.0-100.0`) - **MET IN LOOP 5 (`99.5 / 99.5 / 99.1 / 99.6 / 99.0`)**.
- **Non-GTM Scope:** Loop 18 full-product polish is paused. GTM `ti_reference_ledger.md` and `eric_jordan_office.md` are skipped (`0 bytes` diff).

## Verified v24/v25 Release SHAs & Runtime State
- **`SOURCE_SHA_v24` (code):** `8be15a5452c35b650d102407bf1fb8091c804575` (binary `vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`)
- **`BIN_SHA_v24`:** `5db8709ae1d5f339b2713034a82248cd6596bb13`
- **`LOCKED_SHA_v24`:** `455c6251944db753e21ba1178fc4ce9522d9f126` (`64/64` x2 `AGENT_LOOP_CHECK_EXIT=0`, `FAIL_COUNT=0`)
- **`LOCKED_SHA_v25` (audited PASS):** `211b0c82b428f20229bbec55ecc0f63d2eaceefe` (docs-only delta from `455c6251`: `946aed8f` + `211b0c82`, `RESTRICTED_DIFF_BYTES=0`, `64/64` `AGENT_LOOP_CHECK_EXIT=0`)
- **Binary Invariants (`vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`, `vcs.modified=false` x3):**
  - `ti-core.exe`: `6,656,000 B` (`6.3477 MiB`, Subsys `3/111`)
  - `ti-mcp.exe`: `4,266,496 B` (`4.0688 MiB < 24 MiB`, Subsys `3/92`, `net/http=0`, `crypto/*=0`)
  - `ti-bridge.exe`: `3,002,368 B` (`2.8633 MiB`, PE `0x20B` `Subsystem=2`)
- **Bridge Health:** `\TweetIntelBridge` `Running`, `PID 2436`, `MainWindowHandle=0`, `WorkingSetMiB=7.54`, unauth `GET /health` -> `401`, Bearer `GET /health` -> `200` (`core:awake`).

## Loop 5 Final Verified Scores (`T3 Helium at High Effort`, `ordinal:10`)
- **`Locked-1`:** **`99.5`** (**PASS**) | **`Locked-2`:** **`99.5`** (**PASS**) | **`Area F-1`:** **`99.1`** (**PASS**) | **`Area F-2`:** **`99.6`** (**PASS**) | **`Area F-3`:** **`99.0`** (**PASS**).
- **All P2 blockers closed:** P2-2 (`server.go:639` warning dedup) CLOSED in `v24`; P2-3 (`Locked-2` audit receipts & doc sync) CLOSED in `v25`.

## Known Non-Blocking Disclosures
- `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`): copies 7 maps manually instead of calling `base.Clone()`, and does not propagate `related_content` hit counts back to `base` (exclusion itself works: `still_present=False`).
- `audit_log.md` (`73,627 B` LF): preserved intact as the Loop 1-15 archive (`0a0718d`); all Loop 1-5 `exclude_refs` receipts live in `audit_log_exclude_refs.md` with zero truncation risk.
