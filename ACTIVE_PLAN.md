# ACTIVE_PLAN — v22 (Tier: M)

## 0. Deliverable Boundary Contract, End-Goal Traceability Matrix & Loop Delta Ledger
- **Priority Pivot & Scope Mode (Bharat Directive 2026-12-24):**
  - Full-product rough-edges polish Loop 18 is **PAUSED**. This audit loop is **strictly and exclusively scoped to ONE high-leverage engineering feature** in `BharatOk/tweet-intelligence` (`master`): **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** across the MCP discovery/search surface.
  - **NON-GTM SCOPE NOTICE (MANDATORY FOR MAIN AGENT & EXTERNAL AUDITOR):** This is a **non-GTM engineering deliverable**. Per `context/AUDIT_LOOP_PROTOCOL.md`, `TI Ledger` (`ti_reference_ledger.md`) and `24-Hr War Office` (`eric_war_office.md` / `eric_jordan_room.md`) are `[CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]` and are **intentionally skipped** for this feature loop. Do **NOT** use the Tweet Intelligence MCP layer as a GTM info/research layer here; use the live Tweet Intelligence MCP tools **strictly for empirical testing and verification of the `exclude_refs` / `exclude_ledger_path` feature itself**.
  - **Single External Auditor (Explicit Bharat Override 2026-12-24):** **`T3 Helium at High Effort`** (`antigravity` / `gemini-helium`, `thought_level: high`) ONLY. Stop condition: **`> 98.9`** (on `0.0–100.0` scale) on every locked and deliverable area.
- **3-Ring Deliverable Boundary Contract (Locked from `BHARATS_VERBATIM_PROMPTS.md` 2026-12-24 Directive + Addendum + Pre-Audit `v21` + Loop 1 `v22`):**
  - **Ring 1 (Core Deliverable & Direct Craft — 50x Zone):**
    1. Shared Go exclusion engine (`go/internal/search/exclude.go`) supporting BOTH optional `exclude_refs: string[]` AND optional `exclude_ledger_path: string` (read-only 5 MiB cap, `EvalSymlinks`, Windows reserved device-name block, UNC/device-namespace block, NUL binary sniff, uniform non-oracle warning `"exclude_ledger_path unreadable or invalid"`, union merge with inline `exclude_refs`, O(1) lookup, atomic `hits` counter + `HitCount()` + `Clone()` preserving all metadata, batched `ExpandThreads(db)` in chunks of 200).
    2. Pre-truncation filtering across ALL 19 discovery/search MCP tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
    3. Exact Cross-Format Normalization Matrix: X numeric cross-kind + `ExpandThreads(db)` + non-numeric `article:` IDs; YouTube case-preserved `<vid>` + `@box:bN` (box-only) vs whole-video vs `#<idx>@<ts>` (chunk-only); LinkedIn lowercased IDs + `urn:li:` activity tail.
    4. **Wired Telemetry & Exhaustion (`v22`):** Compact zero-bloat telemetry footer (`[exclude_refs: N unique (excluded M known hits)]`) wired via `appendExcludeWarnings` in `go/internal/mcp/server.go`, plus truthful `BROWSE MANIFEST (0 net-new rows — excluded M known hits of T)` exhaustion notice in `browseManifest`.
    5. Clean Windows Go build (`scripts/build-go.ps1` -> `bin/ti-{core,mcp,bridge}.exe` preserving `0 net/http`, `0 crypto/*`, PE `Subsystem == 2`, `HWND=0`, `ti-mcp.exe < 24 MiB`, `vcs.modified=false`) and live dual-transport parity.
  - **Ring 2 (Embedded End-Goal Levers Inside Ring 1 — 50x Zone):**
    - In-callback filtering at the earliest source-ID site across all 7 interior caps.
    - Windows `exclude_ledger_path` security hardening + uniform non-oracle warning.
    - Zero-regression verification: `go vet ./...`, `go test ./...`, Bearer-auth `GET :3011/health = 200`, `HWND=0`, PE `Subsystem=2`, and `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` **`64/64` x2 exit `0`**.
  - **Ring 3 (Adjacent Deliverables — HARD FENCE / DO NOT BUILD):**
    - Stateful server-side "session memory" or DB tables tracking seen refs; UI dashboard/extension changes; Loop 18 polish; GTM `ti_reference_ledger.md` / `eric_war_office.md` simulation rounds.
- **Delta Ledger (`v21` -> `v22` — Loop 1 External Audit Gaps Closed):**
  - `DL-22.1` (`exclude.go` + `exclude_test.go`, `2293cedb`): Added atomic `hits int64`, `HitCount()`, `recordHit(bool)`, `Clone()` preserving all maps/metadata/aliases; removed dead `HasYouTubeBox()`; added `TestExcludeSetCloneHitsAndTelemetry`.
  - `DL-22.2` (`go/internal/mcp/server.go`, `46327707`): Wired `excl.TelemetryLine(excl.HitCount())` into `appendExcludeWarnings` (retaining `[exclude warning: ...]`) and added `BROWSE MANIFEST (0 net-new rows — excluded %d known hits of %d)` to `browseManifest`.
  - `DL-22.3` (`go/internal/mcp/exclude_mcp_test.go`, `a9555fcf`): Updated `TestParseExcludeAndWarnings` to assert the live telemetry footer with zero warning.
  - `DL-22.4` (Doc & Harness Parity): Restored `Locked & Deliverable Areas`, `Sub-Phase 1.1..4.2`, 12 rows in Section 1, and `Closed Truth Ledger` in `ACTIVE_PLAN.md`; replaced `external_audit.md` with Loop 1 findings; updated `project&session notes.md` with `a9555fcf` and `b39f4eec`.

## 1. Locked & Deliverable Areas
| Area / Invariant | Target Bar (`> 98.9`) | Loop 1 Score | Status |
| :--- | :--- | :---: | :--- |
| **`Locked-1`** — Intent, Scope Fence & End-Goals Fidelity | Non-GTM Ring 1/2 only; telemetry + exhaustion + zero-reg | **96.0** | `v22` live-verified |
| **`Locked-2`** — `ACTIVE_PLAN.md` Ambition & Traceability | Schema-valid `v22`, `Closed Truth Ledger`, `audit_log.md` receipt | **93.5** | `v22` closing |
| **`Area F-1`** — Core Exclusion Engine (`exclude.go`) | Atomic `HitCount()`, `Clone()`, no dead `HasYouTubeBox()`, hardened ledger | **96.5** | `v22` green (`2293cedb`) |
| **`Area F-2`** — Pre-Truncation Backfill & 19 Tools | All 19 tools `overlap=0`, telemetry wired, browse exhaustion truthful | **94.5** | `v22` live-verified (`b39f4eec`) |
| **`Area F-3`** — Dual-Transport Runtime & Zero-Reg Suite | Stdio + `:3011/mcp`, `go test 10/10`, `agent_loop_check.py 64/64 x2` | **93.0** | `v22` closing docs |
| Invariant: `ti-mcp.exe` Size | `< 24 MiB` (`4.07 MiB` verified at `b39f4eec`) | PASS | Verified `v22` |
| Invariant: `ti-mcp.exe` Zero HTTP/Crypto | `0 net/http`, `0 crypto/*` | PASS | Verified `v22` |
| Invariant: `ti-bridge.exe` Windowless | PE `Subsystem=2`, `MainWindowHandle=0` | PASS | Verified `v22` |
| Invariant: Bridge Health Auth | Unauth `401`, Bearer `/health = 200` (`bridge:ready`, `core:awake`) | PASS | Verified `v22` |
| Invariant: `vcs.modified` | `false` on all 3 binaries (`ti-{core,mcp,bridge}.exe`) | PASS | Verified `v22` |
| Invariant: Non-GTM Repo Integrity | `0 bytes` diff on ledger/room/office/prompts | PASS | Locked |
| Invariant: Single Auditor Override | `T3 Helium at High Effort` (`mcp:b09f4a7c-...`) | PASS | Locked |

## 2. Sub-Phase Execution Plan
- **Sub-Phase 1.1 (`DONE`):** Protocol upgrade (`context/AUDIT_LOOP_PROTOCOL.md` `80e22113`), duplicate cleanup (`1759e9c2`), verbatim prompts (`739e3ebd`).
- **Sub-Phase 1.2 (`DONE`):** `PLAN-ONLY PRE-AUDIT` (`T3 Helium`, `ordinal:1`, `Locked-1: 96.5`, `Locked-2: 89.0`) folded into `v21`.
- **Sub-Phase 2.1 (`DONE`):** Core `exclude.go`, `exclude_test.go`, `engine.go`, `research.go`, `research_bookmarked.go`, `dossier.go`, `tools.go`, `gtm_intel.go`, `mcp/server.go` (`f42f0ecf`, `BIN_SHA 4ee695f2`).
- **Sub-Phase 2.2 (`DONE`):** Stage 4 dual-transport Proofs 1–7 (`TI Glm` `ordinal:661`, `FAILURES=[]`) + Loop 1 External Audit (`T3 Helium`, `ordinal:2` @ `55b189de`).
- **Sub-Phase 3.1 (`DONE`):** Push `exclude.go` + `exclude_test.go` (`2293cedb`), `mcp/server.go` (`46327707`), `mcp/exclude_mcp_test.go` (`a9555fcf`).
- **Sub-Phase 3.2 (`DONE`):** Update `ACTIVE_PLAN.md` (`v22`) and `external_audit.md` (Loop 1 full findings).
- **Sub-Phase 3.3 (`DONE`):** `TI Glm` `ordinal:665` pull `a9555fcf`, `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` packages PASS).
- **Sub-Phase 3.4 (`DONE`):** Rebuild `bin/ti-{core,mcp,bridge}.exe` (`BIN_SHA_v22 = b39f4eec443e83ee2fde326b7e39d3b768bee717`), restart `\TweetIntelBridge` (`PID 5764`, `HWND=0`, Bearer `/health = 200`).
- **Sub-Phase 3.5 (`DONE`):** Live dual-transport verification of 5a (`[exclude_refs: 8 unique (excluded 30 known hits)]`), 5b (`BROWSE MANIFEST (0 net-new rows — excluded 28 known hits of 28)`), 5c (`[exclude warning: exclude_ledger_path unreadable or invalid]`), 5d (`[exclude_refs: 258 unique from ledger (excluded 32 known hits)]`).
- **Sub-Phase 4.1 (`IN PROGRESS`):** Sync `work areas/E - retrieval-mcp.md` (`28/28 bookmarks`) + `audit_log.md` + `project&session notes.md` -> `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` **`64/64` x2 `exit 0`**.
- **Sub-Phase 4.2 (`PENDING`):** Final `LOCKED_SHA` push + Loop 2 External Audit (`T3 Helium at High Effort`) until ALL 5 areas score strictly **`> 98.9`**.

## 3. Closed Truth Ledger
| Fact / Check | Verified Live Value | Source / SHA |
| :--- | :--- | :--- |
| Live X Bookmarks | `28/28 bookmarks` | `T3 Helium` `ordinal:2` (`55b189de`) & `TI Glm` `ordinal:665` |
| Discovery Tools With `exclude_refs` + `exclude_ledger_path` | `19/19` (default `tools/list=23`, `TI_SHOW_LEGACY_TOOLS=1` `=32`) | Live stdio + `:3011/mcp` |
| Binary Invariants (`vcs.modified=false`) | `ti-mcp.exe = 4.07 MiB < 24 MiB`, `0 net/http`, `0 crypto/*`, `ti-bridge.exe` PE `Subsystem=2`, `HWND=0` | `b39f4eec443e83ee2fde326b7e39d3b768bee717` |
| Source / Binary SHAs (`v22`) | `SOURCE_SHA_v22 = a9555fcf54556219bd15f2230f8b914d6347ab42`, `BIN_SHA_v22 = b39f4eec443e83ee2fde326b7e39d3b768bee717` | `TI Glm` `ordinal:665` |
| Loop 1 Scores (`T3 Helium`, `ordinal:2`) | `Locked-1: 96.0`, `Locked-2: 93.5`, `F-1: 96.5`, `F-2: 94.5`, `F-3: 93.0` | `55b189de0119e0103628ecb8f692bc6c521efeae` |
| Non-GTM Scope | `ti_reference_ledger.md`, `eric_jordan_room.md`, `eric_jordan_office.md`, `BHARATS_VERBATIM_PROMPTS.md`: `0 bytes` diff | `git diff 739e3ebd..55b189de` |
