# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows (`HWND=0`, `ti-bridge.exe` MUST be built with `-H=windowsgui` PE `Subsystem=2`); never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).
- **GitSync Authoring Rule (`D-133`, Bharat `2026-12-22 08:04 IST`):** Neon is the SOLE author of all code and living `.md` doc edits, pushing directly to `BharatOk/tweet-intelligence` `master` via GitHub MCP `push_files`. T3 Code (`TI Glm`) is strictly a Windows-only pull/build/verify runner — ZERO code or `.md` doc authoring on T3.
- **PRIORITY PIVOT DIRECTIVE (Bharat `2026-12-24`):**
  - Full-product Loop 18 rough-edges polish is **PAUSED**. Do NOT run Loop 18 for the full product.
  - Active autonomous loop is **strictly and exclusively scoped to ONE Ring 1 engineering feature**: **Server-Side `exclude_refs` + `exclude_ledger_path` Net-New Retrieval** across all 19 Tweet Intelligence MCP discovery/search tools (stdio + Streamable HTTP `:3011/mcp`).
  - **Non-GTM Scope:** Skip GTM `ti_reference_ledger.md` and `eric_war_office.md` rounds (`[CONDITIONAL: GTM ONLY — SKIP ON NON-GTM]`). Use Tweet Intelligence MCP tools strictly for live empirical verification of the feature itself, never as a GTM research layer.
  - **Protocol & Single Primary Auditor Override (Bharat `2026-12-24`):** `context/AUDIT_LOOP_PROTOCOL.md` upgraded verbatim from `BharatOk/LATEST-AUDIT-LOOP-PROTOCOL` (`main` `41c09274...`, pushed at `80e22113`) with `<PRIMARY_AUDITOR_AND_EFFORT>` = **`T3 Helium at High Effort`** (`antigravity/gemini-helium`, `thought_level: high`), `<STOP_CONDITION_SCORE>` = `98.9`, `<MINIMUM_SCORE>` = `0.0`, `<MAXIMUM_SCORE>` = `100.0`. Single auditor ONLY.

## Current state (`exclude_refs` + `exclude_ledger_path` Feature Loop — Stage 5 Ready)
- **Source SHA:** `f42f0ecf11de2971f87a3ce201c58a7ac09f0817` (`go vet ./...` PASS, `go test ./...` ALL PASS)
- **Binary SHA (`BIN_SHA`):** `4ee695f2a825389050f04f1f4d232b43c2c9efd4`
  - `bin/ti-core.exe`: `6,653,440` B (`6.35 MiB`), `vcs.modified=false`, `vcs.revision=f42f0ecf11de2971f87a3ce201c58a7ac09f0817`
  - `bin/ti-mcp.exe`: `4,264,448` B (`4.07 MiB`, `< 24 MiB`), `net_http_exact=0`, `crypto_count=0`, `vcs.modified=false`
  - `bin/ti-bridge.exe`: `3,002,368` B (`2.86 MiB`), PE `Subsystem=2` (`0x20B`), `HWND=0`, Bearer `/health = 200` (`bridge:ready`, `core:awake`)
- **Stage 4 Empirical Proofs (`TI Glm` `ordinal:661` @ `4ee695f2`):** **Proofs 1–7 PASS (`exit 0`, `FAILURES=[]`)** across both stdio (default + `TI_SHOW_LEGACY_TOOLS=1`) and Streamable HTTP (`:3011/mcp`):
  - `19/19` discovery tools expose both `exclude_refs` and `exclude_ledger_path`.
  - `search()` R1=7 -> R2=8 (`overlap=0`, full backfill) on both transports; all other 18 tools `overlap=0`, `err=False`.
  - `exclude_ledger_path` 257-ref ledger (`8,111 B`): R=8, `overlap=0`, `net-new=8` (stdio `1784.2 ms`, http `549.9 ms`).
  - Union merge (`3 ledger + 4 inline`): R=8, `overlap=0`, `net-new=8`.
  - 7 adversarial invalid paths: uniform `"exclude_ledger_path unreadable or invalid"`, zero crashes; 0-byte file clean.
  - Cross-kind X ID (`2121722955713421553`), thread expansion (`thread:2104572840175714434` -> excludes non-root `tweet:2104655799230546346`, Found `64->62`), non-numeric `article:art_1789782865367_06zmx` PASS.
  - YouTube case-sensitivity & granularity (`@box:b10` keeps `b16` & whole video; `#4@62700` removes `#4` only & backfills `#5@72940`) PASS.
  - `agent_loop_check.py --transport both --check-docs --bharat-proof --repeat 2`: `60/64` x2 (0 runtime/transport/binary failures; only 4 docs-parity items: `parity_notes`, `parity_E` `28/28 bookmarks`, `active_plan_schema`, `parity_sqlite` `truth_ledger`).
- **Active T3 Threads:**
  - Single External Auditor (`T3 Helium at High Effort`, `antigravity/gemini-helium`, `thought_level: high`): `mcp:b09f4a7c-14c0-4cfd-9330-0deaab51bb09` — ready for Stage 5 Loop 1 audit.
  - Windows Runner `TI Glm` (`opencode/muse-ember-1.1-free`, `variant: max`): `7b5aa934-f97c-4a37-b5b0-1246413d0ea8` — idle at clean `4ee695f2`.

## Open loops
- Run Stage 5 External Audit (Loop 1) on `T3 Helium at High Effort` and iterate autonomously until every locked & deliverable area scores strictly `> 98.9`.
- Full-product Loop 18 rough-edges polish (PAUSED per Bharat directive; resume only if Bharat asks later).
