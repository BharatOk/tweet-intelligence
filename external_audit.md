# External Audit — Loop 1 — SHA 55b189de0119e0103628ecb8f692bc6c521efeae

> **Audit Scope & Protocol:** Single external auditor override (`T3 Helium at High Effort`, `antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`, `ordinal:2`) under `context/AUDIT_LOOP_PROTOCOL.md` (stop condition `> 98.9` on `0.0–100.0`). Non-GTM engineering feature: **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** in `BharatOk/tweet-intelligence` (`master`).
> **Verdict:** **NO-PASS (Below `> 98.9` Stop Condition — 1 tight surgical `v22` loop required)**
> **Auto-Fail Checks:** (a) `ACTIVE_PLAN.md` L1 incremented (`v20 -> v21`) **PASS**; (b) `## Round 1` in `eric_jordan_room.md` **SKIP (non-GTM)**; (c) No silent deletions in ledger/room/prompts (`0 bytes` diff) **PASS**.
> **Two-Step GTM TI Audit & War Office:** Intentionally **skipped** (non-GTM engineering deliverable). Live TI MCP tools used **strictly** for empirical testing of `exclude_refs` / `exclude_ledger_path`.

## Scores (`0.0–100.0`, Stop Condition `> 98.9`)

| Area | Score | Status |
| :--- | :---: | :--- |
| **`Locked-1`** — Intent, Scope Fence & End-Goals Fidelity | **96.0** | Below `> 98.9` |
| **`Locked-2`** — `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability | **93.5** | Below `> 98.9` |
| **`Area F-1`** — Core Exclusion Engine, Normalization, Thread Expansion & Hardened Ledger | **96.5** | Below `> 98.9` |
| **`Area F-2`** — Pre-Truncation Backfill & Multi-Tool Integration | **94.5** | Below `> 98.9` |
| **`Area F-3`** — Dual-Transport Live Runtime, Scale Hardening & Zero-Regression Proof | **93.0** | Below `> 98.9` |

## Empirical Evidence Verified Live (Locked SHA `55b189de0119e0103628ecb8f692bc6c521efeae`)

- **Build & Binaries:** `go vet ./...` PASS (`0`), `go test -count=1 ./...` PASS (`10/10` packages), binaries built at `vcs.revision=f42f0ecf11de2971f87a3ce201c58a7ac09f0817` (`vcs.modified=false`), `ti-bridge.exe` PE `Subsystem=2`, PID `12980`, `MainWindowHandle=0`, `WS=3.40 MiB`; `ti-mcp.exe` `0 net/http`, `0 crypto/*`, `WS=18.09 MiB`, `Private=20.53 MiB` (`<24 MiB`); unauth `/health` `401`, Bearer `/health` `200`.
- **Schemas & Backfill:** Default `tools/list=23`, `TI_SHOW_LEGACY_TOOLS=1` `=32`, all 19 discovery tools expose `exclude_refs` + `exclude_ledger_path`. `search("cold email", limit=8)` R1->R2 `overlap=0` on both stdio (`243ms -> 269.8ms`) and HTTP (`165.6ms -> 174.4ms`). Filters `article/youtube/linkedin/tweet/bookmarked_only` `overlap=0`.
- **Adversarial & Ledger:** `ADV-A` real thread expansion (`thread:2123848516581892181` -> excludes non-root `tweet:2123850306153062427`) PASS; `ADV-B` YT case-preservation + `@box:b1` (keeps `b7`) PASS; `ADV-C` non-numeric articles unit+SQL PASS (preview-only live); `ADV-D` 50/93 collision (`article:2014747791164145909`) PASS; `ADV-E` 10 Windows/binary/device/UNC paths uniform non-oracle warning PASS; 300+ ref ledger + union merge `overlap=0` PASS.
- **Scale Latency:** Warm HTTP `0: 166.8ms -> 50: 227.5ms -> 200: 397.1ms -> 500: 578.2ms`; Stdio `200: 947.6ms -> 500: 1305.6ms`.

## 4 Exact Gaps to Clear `> 98.9` in Loop 2 (`v22`)

1. **Dead `TelemetryLine()` & `HasYouTubeBox()`** (`exclude.go`): 0 callers outside `exclude.go`; live R2 & ledger calls returned `HAS_TELEMETRY=False`. **Fix in `v22`:** Add atomic `hits int64` + `HitCount()` + `recordHit(bool)` in `exclude.go`, remove dead `HasYouTubeBox()`, wire `excl.TelemetryLine(excl.HitCount())` into `appendExcludeWarnings` (`server.go`).
2. **Unfiltered `browseManifest` Total & Missing Exhaustion Notice** (`server.go`): Excluding all 28 bookmarks returned `BROWSE MANIFEST (0 of 28) | no items matched filters`. **Fix in `v22`:** Return `BROWSE MANIFEST (0 net-new rows — excluded %d known hits of %d)` when `excl.Active()` and `len(res.Items)==0`.
3. **`cloneExcludeWithSeed` Drops 7 Metadata Fields** (`research.go:4932-4962`): Drops `ThreadIDs`, `UniqueCount`, `InlineCount`, `LedgerCount`, `LedgerWarning`, `LedgerPath`, `threadsDone`. **Fix in `v22`:** Add `(*ExcludeSet).Clone()` preserving all maps/metadata and call `base.Clone()` in `cloneExcludeWithSeed`.
4. **Zero-Regression Harness & Receipt** (`agent_loop_check.py`): Exited `1` (`61/64` x2: `parity_E` missing `28/28 bookmarks`, `active_plan_schema` missing `Locked & Deliverable Areas` / `Sub-Phase 1.1..4.2`, `parity_sqlite` missing `Closed Truth Ledger`) + `audit_log.md` missing Step 4.2 verification receipt. **Fix in `v22`:** Update `work areas/E - retrieval-mcp.md`, `ACTIVE_PLAN.md` (`v22`), `audit_log.md`, and `project&session notes.md`; re-run `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` to `64/64` x2 `exit 0`.

## Noticed, Not Fixed (Out-of-Scope Pre-Existing Observations)

1. `paginateBalanced` short-page bug (`research.go:2279-2314`): returns `rpq - offset` rows.
2. Presentation clustering post-pagination (`research.go:2134`): `0.82` dedup can emit 7 rows when `limit=8`.
3. Windows ADS: `isUnsafeLedgerPath` relies on `os.Stat` blocking `ads.md:stream`.
4. Tracked binaries in git (`bin/ti-{bridge,core,mcp}.exe`).
5. `author=NickSaraev` handle mismatch vs watchlist.
