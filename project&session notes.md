# Project & Session Notes — Updated 2026-12-24 (v24)

## Current Feature Loop (Ring 1/2, Non-GTM)
- **Feature:** Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval across all 19 MCP discovery/search tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
- **Single External Auditor (Bharat Override):** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Stop Condition:** Every locked & deliverable area (`Locked-1`, `Locked-2`, `Area F-1`, `Area F-2`, `Area F-3`) scores strictly `> 98.9` (`0.0–100.0`).
- **Non-GTM Scope:** Loop 18 full-product polish is paused. GTM `ti_reference_ledger.md` and `eric_jordan_office.md` are skipped (`0 bytes` diff).

## Verified v24 Release SHAs & Runtime State
- **`SOURCE_SHA_v24` (code):** `8be15a5452c35b650d102407bf1fb8091c804575` (binary `vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`)
- **`BIN_SHA_v24`:** `5db8709ae1d5f339b2713034a82248cd6596bb13`
- **Build & Tests (`TI Glm` `ordinal:670`):** `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` tested packages PASS: `internal/mcp 0.869s`, `internal/search 5.072s`).
- **Binary Invariants (`vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`, `vcs.modified=false` x3):**
  - `ti-core.exe`: `6,656,000 B` (`6.3477 MiB`, Subsys `3/111`)
  - `ti-mcp.exe`: `4,266,496 B` (`4.0688 MiB < 24 MiB`, Subsys `3/92`, `net/http=0`, `crypto/*=0`)
  - `ti-bridge.exe`: `3,002,368 B` (`2.8633 MiB`, PE `0x20B` `Subsystem=2`)
- **Bridge Health:** `\TweetIntelBridge` `Running`, `PID 2436`, `MainWindowHandle=0`, `WorkingSetMiB=7.54`, unauth `GET /health` -> `401`, Bearer `GET /health` -> `200`.

## v24 Fixes Closed & Live-Verified (Dual Transport)
- **P2-2 (`go/internal/mcp/server.go`, `8be15a54`):** Deduplicated invalid-ledger warning in `appendExcludeWarnings` — standalone `[exclude warning: ...]` is suppressed when `TelemetryLine` already contains `exclude_ledger_warning:`. Verified live on both stdio and HTTP: `search_tweets("zzqqxxwwnonexistentterm999", ...)` returns exact single-warning output `[exclude_refs: 1 unique (excluded 1 known hits) | exclude_ledger_warning: exclude_ledger_path unreadable or invalid]` with `[exclude warning:` count = `0`, while `5c` (invalid ledger only, no inline refs) still emits `[exclude warning: exclude_ledger_path unreadable or invalid]`.
- **P2-3 (`ACTIVE_PLAN.md` + `external_audit.md`, `0201163c`):** Recorded Loop 3 verbatim scores (`Locked-1: 99.5`, `Locked-2: 98.8`, `Area F-1: 99.1`, `Area F-2: 99.4`, `Area F-3: 98.6`) and updated `ACTIVE_PLAN.md` to `v24` with accurate sub-phase statuses.
- **REG1 / 5a / 5b Spot-Check (both transports):** All PASS (`REG1` both root `2123848516581892181` & member `2123850306153062427` absent; `5a` `R1=8 R2=8 overlap=0`; `5b` `0 net-new rows — excluded 28 known hits of 28`).

## Known Non-Blocking Disclosures
- `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`): copies 7 maps manually instead of calling `base.Clone()`, and does not propagate `related_content` hit counts back to `base` (tracked for next refactor; exclusion itself works correctly: `target_still_present=False`).
- `audit_log.md` (`74,082 B`): retains Loop 15 archive history (`0a0718d`); Loop 1–3 audit summaries are recorded in `external_audit.md` and `ACTIVE_PLAN.md`.
