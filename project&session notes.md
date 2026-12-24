# Project & Session Notes — Updated 2026-12-24 (v23)

## Current Feature Loop (Ring 1/2, Non-GTM)
- **Feature:** Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval across all 19 MCP discovery/search tools (13 primary + 6 legacy) on BOTH stdio (`bin/ti-mcp.exe`) and Streamable HTTP (`POST http://127.0.0.1:3011/mcp`).
- **Single External Auditor (Bharat Override):** `T3 Helium at High Effort` (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`).
- **Stop Condition:** Every locked & deliverable area (`Locked-1`, `Locked-2`, `Area F-1`, `Area F-2`, `Area F-3`) scores strictly `> 98.9` (`0.0–100.0`).
- **Non-GTM Scope:** Loop 18 full-product polish is paused. GTM `ti_reference_ledger.md` and `eric_war_office.md` are skipped.

## Verified v23 Release SHAs & Runtime State
- **`SOURCE_SHA_v23`:** `bf8d980a18f1f48ac118f041750825bca3de8757`
- **`BIN_SHA_v23`:** `36a47c495ab5e07837b85930fc402d4c157bae4b`
- **Build & Tests (`TI Glm` `ordinal:667`):** `go vet ./...` (`0`), `go test -count=1 ./...` (`10/10` tested packages PASS; `TestExpandThreadsObjectMembers` PASS in `0.03s`).
- **Binary Invariants (`vcs.revision=bf8d980a18f1f48ac118f041750825bca3de8757`, `vcs.modified=false` x3):**
  - `ti-core.exe`: `6,655,488 B` (`6.3472 MiB`, Subsys `3/111`)
  - `ti-mcp.exe`: `4,266,496 B` (`4.0688 MiB < 24 MiB`, Subsys `3/92`, `net/http=0`, `crypto/*=0`)
  - `ti-bridge.exe`: `3,002,368 B` (`2.8633 MiB`, PE `0x20B` `Subsystem=2`)
- **Bridge Health:** `\TweetIntelBridge` `Running`, `PID 8148`, `MainWindowHandle=0`, `WorkingSetMiB=7.53`, unauth `GET /health` -> `401`, Bearer `GET /health` -> `200`.

## v23 Fixes Closed & Live-Verified (Dual Transport)
- **Regression #1 (`go/internal/search/exclude.go`):** Fixed `args[j] = tid` SQL bind bug + added object-array `members` unmarshal (`[{"tweet_id":"..."}]`) alongside `[]string`. Verified live on both stdio and HTTP: `get_tweets_by_author("@_mohansolo", limit=50, exclude_refs=["thread:2123848516581892181"])` baseline `root=True member=True` -> excluded `R=50 root_present=False member_present=False` (`2123850306153062427`), telemetry `[exclude_refs: 1 unique (excluded 2 known hits)]`.
- **Regression #2 (`go/internal/mcp/server.go`):** Wrapped `legacySearch` 0-result branch in `appendExcludeWarnings(..., excl)`. Verified live on both stdio and HTTP: `search_tweets(query="zzqqxxwwnonexistentterm999", ...)` returns `isErr=False`, `No results found...`, `[exclude_refs: 1 unique (excluded 1 known hits) | exclude_ledger_warning: exclude_ledger_path unreadable or invalid]`, and `[exclude warning: exclude_ledger_path unreadable or invalid]`.
- **5a–5d Dual-Transport Spot-Check:** All PASS (5a `overlap=0`, 5b `28/28` bookmarks excluded with `0 net-new rows`, 5c invalid ledger warning `isErr=False`, 5d 258-ref ledger `R=8, overlap=0`, stdio `1599.2 ms` / HTTP `380.5 ms`).

## Known Non-Blocking Disclosures
- `go/internal/search/research.go` (`cloneExcludeWithSeed`, `148,999 B`): copies 7 maps manually instead of calling `base.Clone()`.
- `audit_log.md` (`73,627 B` on GitHub): last committed at Loop 15 (`0a0718d`).
