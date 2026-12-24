# Tweet Intelligence - Project Agent Guidance

These project-level rules supplement the global `AGENTS.md` and `mandatory-agents-protocol` instructions.

## Cold-Start Reading Order
1. Read [`project intelligence.md`](project%20intelligence.md) (durable intent, product definition `D-059`, directives) and [`project&session notes.md`](project%26session%20notes.md) (live state, active tasks, open loops).
2. Read [`ACTIVE_PLAN.md`](ACTIVE_PLAN.md) (active phased plan, assumptions, Do-Not-Revisit disqualifications) and [`BHARATS_VERBATIM_PROMPTS.md`](BHARATS_VERBATIM_PROMPTS.md) (exact user words).
3. Read the relevant owning work-area doc in `work areas/` (`A`-`J`, 1 file per area).

## Production SQLite & Go Binary Ownership
- **Primary Store (`data/ti.sqlite`)**: Owned by `bin/ti-core.exe` (SQLite WAL + FTS5 + `extra_vecs` + `tweet_media`). Use `http://127.0.0.1:3010` or `bin/ti-core.exe` CLI subcommands (`sync-cloud`, `sync-youtube`, `sync-media`, `drain-media`, `drain-llm`, `enrich-incomplete`, `backup`). Tests MUST use temporary databases - never point a test at `data/ti.sqlite`.
- **Hard 8 GB RAM & Binary Invariants**:
  - `ti-core.exe`: **0.0 MiB RAM / 0.0% CPU** at idle (60s auto-exit; passive probes exempt); **< 50 MiB** WorkingSet & PrivateMemory active.
  - **Zero `net/http` and zero `crypto/*` deps** across `ti-core.exe`, `ti-mcp.exe`, and `ti-bridge.exe` (`go list -deps`); PE `.data < 1 MiB` (avoids Go 1.24+ 32.96 MiB FIPS DRBG BSS).
  - **FTS5 Deletes**: Never run full-scan `DELETE FROM fts WHERE kind=? AND ext_id=?`; always use indexed `fts MATCH` subquery (`rowid IN (SELECT rowid FROM fts WHERE ext_id MATCH ? ...)`).
- Before stopping port 3010 (`scripts/stop.ps1`), verify the listener belongs to Tweet Intelligence.

## Context Document Maintenance
- **Sole Owner**: Gemini maintains all context docs (`project intelligence.md`, `project&session notes.md`, `context/*`, `work areas/A..J`).
- **Caps & Discipline**: `project intelligence.md <= 35,000` bytes, `project&session notes.md <= 15,000` bytes, CRLF. Supersede in place; one home per fact; never duplicate a work area across multiple files; always preserve verbatim user prompts in `BHARATS_VERBATIM_PROMPTS.md`.
- **`D-135` Lean Auditor Context (amended 2026-12-25 by `bd5205c`):** Mandatory `bd5205c` audit docs (`BHARATS_VERBATIM_PROMPTS.md`, `context/AUDIT_LOOP_PROTOCOL.md`, `ACTIVE_PLAN.md`, `external_audit.md`, GTM-conditional `ti_reference_ledger.md`/`eric_war_office.md`, `project intelligence.md` + assigned `work areas/*.md`) are IN-SCOPE — feed them to auditors. The lean ban applies only to out-of-scope docs: NEVER feed `audit_log.md` bulk archive or unassigned area files.
- **Git Hygiene (`D-012`)**: Named-file commits only. Never `git add -A`. Never commit `data/`, `bin/`, or `dist/`.

## Error Ledger
- Failures are recorded in `runs.errors` in SQLite and surfaced via `GET /v1/errors` and the dashboard Errors view. Preserve `NOTRUN`/`BLOCKED` wherever live evidence is absent; a passing unit test never establishes live behavior. Git history is the audit trail.
