# Loop 4 External Audit — `ACTIVE_PLAN — v24` (Plus Loop 1–4 Trajectory)

- **Single Authorized Auditor:** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `executedModel: gemini-helium-high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`, `ordinal:8`)
- **Verdict:** **NO-PASS (`4/5` Areas Strictly `> 98.9`! `Locked-2` at `98.6` — docs-only items fixed in `v25`)**
- **Locked Commit SHA (`LOCKED_SHA_v24`):** `455c6251944db753e21ba1178fc4ce9522d9f126`
- **Source / Binary SHAs:** `SOURCE_SHA_v24 = 8be15a5452c35b650d102407bf1fb8091c804575` (binary `vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`), `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13`
- **Auto-Fail Checks:** (a) `ACTIVE_PLAN.md` incremented `v23 → v24` **PASS**; (b) `## Round 1` **SKIP (non-GTM)**; (c) `AF_C_BYTES=0` (`ti_reference_ledger.md`, `eric_jordan_room.md`, `eric_jordan_office.md`, `BHARATS_VERBATIM_PROMPTS.md`) **PASS**.

## 1. Loop 1–4 Score Trajectory (`0.0–100.0`, Stop Condition Strictly `> 98.9`)

| Area | Loop 1 (`55b189de`) | Loop 2 (`38fc1b86`) | Loop 3 (`b7feed20`) | Loop 4 (`455c6251`) | Loop 4 Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Locked-1`** — Existing MCP Tools, Binary Invariants, Bridge Health & Zero-Regression | 96.0 | 96.0 | 99.5 | **99.5** | **PASS** |
| **`Locked-2`** — Living Docs, Schema Parity & Audit Integrity | 93.5 | 97.5 | 98.8 | **98.6** | **NO-PASS** *(docs-only, fixed in `v25`)* |
| **`Area F-1`** — `exclude_refs` Pre-Truncation Filtering, Cross-Kind & Thread Expansion | 96.5 | 86.0 | 99.1 | **99.1** | **PASS** |
| **`Area F-2`** — `exclude_ledger_path` Extraction, Union Merge, Security & Edge Cases | 94.5 | 95.5 | 99.4 | **99.6** | **PASS** |
| **`Area F-3`** — Dual-Transport Telemetry, Warnings, Observability & Live Proofs | 93.0 | 97.0 | 98.6 | **99.0** | **PASS** |

## 2. Historical Loop Summaries
- **Loop 1 (`55b189de`, initial feature audit):** NO-PASS (`96.0 / 93.5 / 96.5 / 94.5 / 93.0`). Flagged `ExpandThreads`, `legacySearch` 0-result warnings, doc parity (`28/28 bookmarks`, `ACTIVE_PLAN.md` schema), and live `5a–5d` proof coverage gaps.
- **Loop 2 (`38fc1b86`, `v22`):** NO-PASS (`96.0 / 97.5 / 86.0 / 95.5 / 97.0`). Caught 2 `v22` regressions: (1) `ExpandThreads` `args = append(args, tid)` after `make([]any, len(chunk))` bound SQL `NULL` (leaking member `2123850306153062427`), (2) `legacySearch` 0-result branch omitted `appendExcludeWarnings`. Both fixed in `v23` (`3ec64c62`, `bf8d980a`).
- **Loop 3 (`b7feed20`, `v23`):** NO-PASS (`99.5 / 98.8 / 99.1 / 99.4 / 98.6`). Verified BOTH Loop 2 regressions closed live across 2 real multi-member threads (`2123848516581892181` & `2122796684170162444`) and 0-result `legacySearch`. Flagged 3 P2s: P2-1 (`cloneExcludeWithSeed` manual 7-map copy + `related_content` HitCount `0`), P2-2 (duplicate `[exclude warning: ...]` on `REG2`), P2-3 (`audit_log.md` missing Loop 1–3 receipts & stale `ACTIVE_PLAN.md` statuses).
- **Loop 4 (`455c6251`, `v24`):** NO-PASS (`99.5 / 98.6 / 99.1 / 99.6 / 99.0`). Verified **P2-2 CLOSED** live on both stdio and HTTP (`excl_warn_cnt=0`, `tel_warn_cnt=1`, `5c` invalid-ledger-only warning preserved), `go vet=0`, `go test 10/10`, `64/64` x2 `exit 0`. Only **P2-3** (docs-only) remained blocking `Locked-2`.

## 3. Loop 4 Verified Evidence & Findings
- **Go tests & binary invariants:** `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` packages PASS), `vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`, `vcs.modified=false` x3, `ti-mcp.exe` `4,266,496 B` (`4.07 MiB < 24 MiB`, `net/http=0`, `crypto=0`), `ti-bridge.exe` `PE_SUBSYSTEM=2`, `ti-core.exe` `6,656,000 B`.
- **Bridge health & harness:** PID `2436`, `MainWindowHandle=0`, unauth `/health=401`, Bearer `/health=200` (`core:awake`), `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2` → **`64/64` x2, `AGENT_LOOP_CHECK_EXIT=0`**.
- **Dual-transport live proofs:** `P2_2_REG2` (`excl_warn_cnt=0`, `tel_warn_cnt=1`), `5c_SEARCH_ONLY_BAD_LEDGER` (`excl_warn_cnt=1`), `REG1` (both root & member absent), `5a` (`overlap=0`), `5b` (`0 net-new rows — excluded 28 known hits of 28`) all **PASS** on both stdio and HTTP.
- **P0:** None. **P1:** None.
- **P2-1 (`research.go:4932-4963`) — Open (disclosed non-blocking):** `cloneExcludeWithSeed` copies 7 maps manually and does not propagate `related_content` hit count back to `base` (exclusion itself works: `still_present=False`).
- **P2-2 (`server.go:639`) — CLOSED in `v24`.**
- **P2-3 (`Locked-2`) — Addressed in `v25`:** Appended Loop 1–4 audit receipts to `audit_log.md`, recorded accurate Loop 1–4 trajectory here in `external_audit.md`, and synced `ACTIVE_PLAN.md` (`v25`) `Sub-Phase 3.3`, `3.4`, `3.5`, and `4.1` to `DONE`.
