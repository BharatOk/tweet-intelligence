# External Audit — Loop 2 — SHA 38fc1b868a021467b90cdcdd39dc4a95be9aec57

> **Auditor:** Single external auditor override (`T3 Helium at High Effort`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`, `ordinal:4`).
> **Verdict:** **NO-PASS (2 live regressions introduced in `v22` — fixed in `v23` patch)**
> **Verified Green at `38fc1b86`:** `git status --short` empty, `AF_C_BYTES=0`, `go vet 0`, `go test 10/10`, binaries `vcs.revision=a9555fcf` (`vcs.modified=false`, `ti-mcp.exe=4.07 MiB`, `0 net/http`, `0 crypto/*`, `ti-bridge.exe` PE `Subsystem=2`, `HWND=0`), unauth `/health=401`, Bearer `/health=200`, **`agent_loop_check.py --repeat 2` `64/64` x2 `exit 0`**, and live dual-transport proofs **5a, 5b, 5c, 5d ALL PASS**.

## Scores (`0.0–100.0`, Stop Condition Strictly `> 98.9`)

| Area | Loop 1 | Loop 2 | Delta | Status |
| :--- | :---: | :---: | :---: | :--- |
| **`Locked-1`** — Intent, Scope Fence & End-Goals Fidelity | 96.0 | **96.0** | `0.0` | Below `> 98.9` |
| **`Locked-2`** — `ACTIVE_PLAN.md` Ambition, Scope Discipline & Traceability | 93.5 | **97.5** | `+4.0` | Below `> 98.9` |
| **`Area F-1`** — Core Exclusion Engine (`exclude.go`) | 96.5 | **86.0** | `-10.5` | **FAIL (Regression #1)** |
| **`Area F-2`** — Pre-Truncation Backfill & 19 Tools | 94.5 | **95.5** | `+1.0` | Below `> 98.9` |
| **`Area F-3`** — Dual-Transport Runtime, Scale & Zero-Regression Suite | 93.0 | **97.0** | `+4.0` | Below `> 98.9` |

## 2 Regressions Caught in Loop 2 (Fixed in `v23`)

1. **Regression #1 (`go/internal/search/exclude.go:412`):** `args = append(args, tid)` after `make([]any, len(chunk))` bound SQL `NULL` to every `?`, leaking non-root thread member `2123850306153062427`. **Fixed in `v23`:** restored `args[j] = tid`, added object-array `members` unmarshal, and added real temp-SQLite `TestExpandThreadsObjectMembers`.
2. **Regression #2 (`go/internal/mcp/server.go:1052`):** `legacySearch` 0-result branch dropped `appendExcludeWarnings(..., excl)`. **Fixed in `v23`:** restored `appendExcludeWarnings(..., excl)`.

## Disclosed Remaining Observations
- `cloneExcludeWithSeed` (`research.go:4932-4962`, 149 KB) and `audit_log.md` (74 KB) were not rewritten verbatim via GitHub MCP `push_files` to avoid inline truncation risk.
