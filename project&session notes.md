# Project & Session Notes — Server-Side `exclude_refs` + `exclude_ledger_path` (`v22`)

> **Scope Mode:** Strict Ring 1/2, **Non-GTM Engineering Feature** (`BharatOk/tweet-intelligence`, `master`). Full-product Loop 18 polish is paused; GTM `ti_reference_ledger.md` and `eric_war_office.md` rounds are intentionally skipped.
> **Single External Auditor Override:** **`T3 Helium at High Effort`** (`antigravity/gemini-helium`, `thought_level: high`, `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09`). Stop condition: **`> 98.9`** on every locked & deliverable area.

## Current Verified State (`v22`)
- **Verified `SOURCE_SHA_v22`:** `a9555fcf54556219bd15f2230f8b914d6347ab42`
  - `go/internal/search/exclude.go` + `exclude_test.go` (`2293cedbb2c03578dc144be4cb3a01612a617edf`): atomic `hits int64`, `HitCount()`, `recordHit(bool)`, `Clone()` preserving all maps/metadata/aliases, dead `HasYouTubeBox()` removed, `TestExcludeSetCloneHitsAndTelemetry` added.
  - `go/internal/mcp/server.go` (`46327707ce0a61cd61b065a2441f1f1200f18f3c`): wired `excl.TelemetryLine(excl.HitCount())` into `appendExcludeWarnings` and added `BROWSE MANIFEST (0 net-new rows — excluded %d known hits of %d)` to `browseManifest`.
  - `go/internal/mcp/exclude_mcp_test.go` (`a9555fcf54556219bd15f2230f8b914d6347ab42`): updated `TestParseExcludeAndWarnings` for live telemetry footer.
- **Verified `BIN_SHA_v22`:** `b39f4eec443e83ee2fde326b7e39d3b768bee717`
  - `ti-core.exe`: `6,654,976 B` (`6.35 MiB`), Subsystem `3`, deps `111`, `vcs.revision=a9555fcf54556219bd15f2230f8b914d6347ab42`, `vcs.modified=false`.
  - `ti-mcp.exe`: `4,265,984 B` (`4.07 MiB < 24 MiB`), Subsystem `3`, deps `92`, `net/http=0`, `crypto/*=0`, `vcs.modified=false`.
  - `ti-bridge.exe`: `3,002,368 B` (`2.86 MiB`), PE `0x20B` `Subsystem=2`, PID `5764`, `MainWindowHandle=0`, `WS=7.54 MiB`, `vcs.modified=false`, unauth `/health=401`, Bearer `/health=200` (`bridge:ready`, `core:awake`, `upstream_reachable:true`).
- **Go Tests (`TI Glm` `ordinal:665`):** `go vet ./...` EXIT `0`; `go test -count=1 ./...` **10/10 tested packages PASS** (`internal/mcp` `0.716s`, `internal/search` `4.579s`).
- **Live Dual-Transport `v22` Proofs (stdio + `:3011/mcp`, exit `0`):**
  - **5a (`search("cold email", limit=8)` R1 -> R2):** `R1=8, R2=8, overlap=0, HAS_TELEMETRY=True`, exact line: `[exclude_refs: 8 unique (excluded 30 known hits)]`.
  - **5b (All 28 bookmarks excluded):** `page1=25, page2=3, total_unique=28`, exact line: `BROWSE MANIFEST (0 net-new rows — excluded 28 known hits of 28) | no remaining items matched filters (kind="", author="", days=0).`.
  - **5c (Invalid ledger path):** `isErr=False`, exact line: `[exclude warning: exclude_ledger_path unreadable or invalid]`.
  - **5d (258-ref temp ledger):** `R=8, overlap=0`, exact line: `[exclude_refs: 258 unique from ledger (excluded 32 known hits)]` (`stdio 1543.8ms`, `http 405.4ms`).
- **Loop 1 External Audit (`T3 Helium at High Effort`, `ordinal:2` @ `55b189de0119e0103628ecb8f692bc6c521efeae`):**
  - `Locked-1 = 96.0`, `Locked-2 = 93.5`, `Area F-1 = 96.5`, `Area F-2 = 94.5`, `Area F-3 = 93.0`.
  - Auto-fail checks: (a) PASS, (b) SKIP (non-GTM), (c) PASS (`0 bytes` diff).
- **Remaining Open Item Before Loop 2 Audit:**
  - `work areas/E - retrieval-mcp.md` needs `26/26 bookmarks` -> `28/28 bookmarks` to clear `parity_E` and `parity_sqlite` -> `agent_loop_check.py --repeat 2` **`64/64` x2 `exit 0`**.
  - Note: `cloneExcludeWithSeed` in `go/internal/search/research.go` (`148,999 B`) still copies 7 maps manually instead of calling `base.Clone()` (to be noted honestly to Loop 2 auditor if not pushed separately).
