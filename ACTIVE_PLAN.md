# ACTIVE_PLAN — v23 (Tier: M)

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **Priority Pivot & Scope Mode (Bharat Directive 2026-12-24):**
  - Full-product rough-edges polish Loop 18 is **PAUSED**. This audit loop is **strictly and exclusively scoped to ONE high-leverage engineering feature** in `BharatOk/tweet-intelligence` (`master`): **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** across the MCP discovery/search surface.
  - **NON-GTM SCOPE NOTICE:** `TI Ledger` (`ti_reference_ledger.md`) and `24-Hr War Office` (`eric_war_office.md` / `eric_jordan_room.md`) are intentionally skipped (non-GTM engineering deliverable). Live TI MCP tools are used strictly to empirically test `exclude_refs` / `exclude_ledger_path`.
  - **Single External Auditor (Explicit Bharat Override 2026-12-24):** **`T3 Helium at High Effort`** (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`). Stop condition: **`> 98.9`** on every locked and deliverable area.
- **Delta Ledger (`v22` -> `v23` — Loop 2 Regression Fixes Closed):**
  - `DL-23.1` (`go/internal/search/exclude.go`): Fixed `args[j] = tid` SQL bind regression in `ExpandThreads` (replacing `args = append(args, tid)` after `make([]any, len(chunk))`), added object-array `members` unmarshal (`[{"tweet_id":"..."}]`) alongside `[]string`, and added real temp-SQLite `TestExpandThreadsObjectMembers` in `exclude_test.go`.
  - `DL-23.2` (`go/internal/mcp/server.go`): Restored `appendExcludeWarnings(..., excl)` on the 0-result branch of `legacySearch` so legacy discovery tools never drop telemetry or invalid-ledger warnings.
  - `DL-23.3` (Docs): Incremented `ACTIVE_PLAN.md` to `v23`, updated `external_audit.md` with Loop 2 findings, cleaned stale `work areas/E` open item in `project&session notes.md`.

## 1. Locked & Deliverable Areas
| Area / Invariant | Target Bar (`> 98.9`) | Loop 2 Score | Status |
| :--- | :--- | :---: | :--- |
| **`Locked-1`** — Intent, Scope Fence & End-Goals Fidelity | Non-GTM Ring 1/2 only; telemetry + exhaustion + zero-reg | **96.0** | `v23` closing |
| **`Locked-2`** — `ACTIVE_PLAN.md` Ambition & Traceability | Schema-valid `v23`, `Closed Truth Ledger`, clean notes | **97.5** | `v23` closing |
| **`Area F-1`** — Core Exclusion Engine (`exclude.go`) | Fix `ExpandThreads` `args[j]=tid` + object `members` + SQLite test | **86.0** | `v23` fixed |
| **`Area F-2`** — Pre-Truncation Backfill & 19 Tools | Fix 0-result `legacySearch` warning/telemetry + 19 tools `overlap=0` | **95.5** | `v23` fixed |
| **`Area F-3`** — Dual-Transport Runtime & Zero-Reg Suite | Stdio + `:3011/mcp`, `go test 10/10`, `agent_loop_check.py 64/64 x2` | **97.0** | `v23` verifying |
| Invariant: `ti-mcp.exe` Size | `< 24 MiB` (`4.07 MiB` verified) | PASS | Re-verify `v23` |
| Invariant: `ti-mcp.exe` Zero HTTP/Crypto | `0 net/http`, `0 crypto/*` | PASS | Re-verify `v23` |
| Invariant: `ti-bridge.exe` Windowless | PE `Subsystem=2`, `MainWindowHandle=0` | PASS | Re-verify `v23` |
| Invariant: Bridge Health Auth | Unauth `401`, Bearer `/health = 200` (`bridge:ready`, `core:awake`) | PASS | Re-verify `v23` |
| Invariant: `vcs.modified` | `false` on all 3 binaries (`ti-{core,mcp,bridge}.exe`) | PASS | Re-verify `v23` |
| Invariant: Non-GTM Repo Integrity | `0 bytes` diff on ledger/room/office/prompts | PASS | Locked |
| Invariant: Single Auditor Override | `T3 Helium at High Effort` (`mcp:b09f4a7c-...`) | PASS | Locked |

## 2. Sub-Phase Execution Plan
- **Sub-Phase 1.1 (`DONE`):** Protocol upgrade (`80e22113`), duplicate cleanup (`1759e9c2`), verbatim prompts (`739e3ebd`).
- **Sub-Phase 1.2 (`DONE`):** `PLAN-ONLY PRE-AUDIT` (`T3 Helium`, `ordinal:1`, `Locked-1: 96.5`, `Locked-2: 89.0`).
- **Sub-Phase 2.1 (`DONE`):** Initial feature build (`f42f0ecf`, `BIN_SHA 4ee695f2`) + Stage 4 Proofs 1–7 (`TI Glm` `ordinal:661`).
- **Sub-Phase 2.2 (`DONE`):** Loop 1 External Audit (`T3 Helium`, `ordinal:2` @ `55b189de`).
- **Sub-Phase 3.1 (`DONE`):** `v22` telemetry/exhaustion + `64/64` x2 (`a9555fcf`, `BIN_SHA_v22 b39f4eec`, `LOCKED_SHA 38fc1b86`).
- **Sub-Phase 3.2 (`DONE`):** Loop 2 External Audit (`T3 Helium`, `ordinal:4` @ `38fc1b86` — caught 2 regressions).
- **Sub-Phase 3.3 (`DONE`):** Push `v23` fixes (`exclude.go`, `exclude_test.go`, `server.go`, docs).
- **Sub-Phase 3.4 (`IN PROGRESS`):** `TI Glm` rebuild `BIN_SHA_v23`, restart `\TweetIntelBridge`, run live `thread:2123848516581892181` + 0-result `legacySearch` + `5a–5d` proofs.
- **Sub-Phase 3.5 (`PENDING`):** Run `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` -> `64/64` x2 `exit 0`.
- **Sub-Phase 4.1 (`PENDING`):** Final `project&session notes.md` sync with `BIN_SHA_v23`.
- **Sub-Phase 4.2 (`PENDING`):** Loop 3 External Audit (`T3 Helium at High Effort`) -> ALL 5 areas strictly **`> 98.9`**.

## 3. Closed Truth Ledger
| Fact / Check | Verified Live Value | Source / SHA |
| :--- | :--- | :--- |
| Live X Bookmarks | `28/28 bookmarks` | `T3 Helium` `ordinal:4` & `TI Glm` `ordinal:666` |
| Discovery Tools With `exclude_refs` + `exclude_ledger_path` | `19/19` (default `tools/list=23`, `TI_SHOW_LEGACY_TOOLS=1` `=32`) | Live stdio + `:3011/mcp` |
| Zero-Regression Harness (`v22`) | **`64/64` x2 `exit 0`** | `TI Glm` `ordinal:666` & `T3 Helium` `ordinal:4` |
| Loop 2 Scores (`T3 Helium`, `ordinal:4`) | `Locked-1: 96.0`, `Locked-2: 97.5`, `F-1: 86.0`, `F-2: 95.5`, `F-3: 97.0` | `38fc1b868a021467b90cdcdd39dc4a95be9aec57` |
| Non-GTM Scope | `ti_reference_ledger.md`, `eric_jordan_room.md`, `eric_jordan_office.md`, `BHARATS_VERBATIM_PROMPTS.md`: `0 bytes` diff | `git diff 739e3ebd..38fc1b86` |
