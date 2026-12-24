# Project & Session Notes — Server-Side `exclude_refs` + `exclude_ledger_path` (`v23`)

> **Scope Mode:** Strict Ring 1/2, **Non-GTM Engineering Feature** (`BharatOk/tweet-intelligence`, `master`). Full-product Loop 18 polish is paused; GTM `ti_reference_ledger.md` and `eric_war_office.md` rounds are intentionally skipped.
> **Single External Auditor Override:** **`T3 Helium at High Effort`** (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`). Stop condition: **`> 98.9`** on every locked & deliverable area.

## Current State (`v23` Patch)
- **`v22` Baseline (`LOCKED_SHA 38fc1b868a021467b90cdcdd39dc4a95be9aec57`):** `64/64` x2 `exit 0` verified by BOTH `TI Glm` `ordinal:666` and `T3 Helium` `ordinal:4`. Live proofs `5a–5d` (telemetry footer, `0 net-new rows — excluded 28 known hits of 28`, invalid ledger warning, 258-ref ledger) all PASS on both transports.
- **Loop 2 External Audit (`T3 Helium`, `ordinal:4` @ `38fc1b86`):** `Locked-1: 96.0`, `Locked-2: 97.5`, `Area F-1: 86.0`, `Area F-2: 95.5`, `Area F-3: 97.0` — caught Regression #1 (`exclude.go:412` `args = append`) and Regression #2 (`server.go:1052` dropped `appendExcludeWarnings`).
- **`v23` Fixes Applied:**
  1. `go/internal/search/exclude.go` + `exclude_test.go`: fixed `args[j] = tid`, added object-array `members` unmarshal, added temp-SQLite `TestExpandThreadsObjectMembers`.
  2. `go/internal/mcp/server.go`: restored `appendExcludeWarnings(..., excl)` on 0-result `legacySearch`.
  3. `work areas/E - retrieval-mcp.md` is already updated to `28/28 bookmarks` (`38fc1b86`).
- **Next:** Rebuild `BIN_SHA_v23` on `TI Glm`, verify `thread:2123848516581892181` non-root member excluded + 0-result `legacySearch` warning/telemetry + `5a–5d` + `64/64` x2 `exit 0`, then run Loop 3 External Audit on `T3 Helium at High Effort`.
