# Tweet Intelligence — Project Agent Guidance

These project-level rules supplement the global `AGENTS.md` and `mandatory-agents-protocol` instructions.

## Cold-Start Reading Order
1. Read [`CONTEXT_INDEX.md`](CONTEXT_INDEX.md) for the full map of the living context system.
2. Read [`project intelligence.md`](project%20intelligence.md) (durable intent, product definition `D-059`, directives) and [`project&session notes.md`](project%26session%20notes.md) (live state, active tasks, open loops).
3. Read [`context/LIVING_PLAN_AND_BRAINSTORM.md`](context/LIVING_PLAN_AND_BRAINSTORM.md) (active multi-agent plan, 30–40× brainstorms, Do-Not-Revisit disqualifications) and [`context/USER_PROMPTS_VERBATIM.md`](context/USER_PROMPTS_VERBATIM.md) (exact user words).
4. Read the relevant unified work area doc in `work areas/` (`A`–`I`, 1 file per area).

## Production SQLite & Go Binary Ownership
- **Primary Store (`data/ti.sqlite`)**: Owned by `bin/ti-core.exe` (SQLite WAL + FTS5 + `extra_vecs` + `tweet_media`). Use `http://127.0.0.1:3010` or `bin/ti-core.exe` CLI subcommands (`sync-cloud`, `sync-youtube`, `sync-media`, `drain-media`, `drain-llm`, `enrich-incomplete`, `backup`). Tests MUST use temporary databases — never point a test at `data/ti.sqlite`.
- **Hard 8 GB RAM & Binary Invariants**:
  - `ti-core.exe`: **0.0 MiB RAM / 0.0% CPU** at idle (60s auto-exit; passive probes exempt); **< 50 MiB** WorkingSet & PrivateMemory active.
  - **Zero `net/http` and zero `crypto/*` deps** across `ti-core.exe`, `ti-mcp.exe`, and `ti-bridge.exe` (`go list -deps`); PE `.data < 1 MiB` (avoids Go 1.24+ 32.96 MiB FIPS DRBG BSS).
  - **FTS5 Deletes**: Never run full-scan `DELETE FROM fts WHERE kind=? AND ext_id=?`; always use indexed `fts MATCH` subquery (`rowid IN (SELECT rowid FROM fts WHERE ext_id MATCH ? ...)`).
- **Legacy Rollback (`data/tweet_intelligence.duckdb`)**: Retired as runtime store; retained only behind `-LegacyPython` rollback. Before stopping port 3010 (`scripts/stop.ps1`), verify the listener belongs to Tweet Intelligence.

## Context Document Maintenance
- **Sole Owner**: Gemini maintains all context docs (`CONTEXT_INDEX.md`, `project intelligence.md`, `project&session notes.md`, `context/*`, `work areas/A..I`).
- **Caps & Discipline**: `project intelligence.md <= 35,000` chars, `project&session notes.md <= 15,000` chars. Supersede in place; one home per fact; never duplicate a work area across multiple files; always preserve verbatim user prompts in `context/USER_PROMPTS_VERBATIM.md`.
- **Git Hygiene (`D-012`)**: Named-file commits only. Never `git add -A`. Never commit `data/`, `bin/`, `dist/`, or `scratch/`.

## Observed App Failures — Mandatory Persistent Ledger (`ObservedFailures.md`)
- **Capture Trigger**: The moment you observe any app-related failure, record it in `ObservedFailures.md` before moving on.
- **Edit-in-Place**: Update existing failure entries directly; never append dated update subsections or create duplicate entries. New failure = next sequential ID (`OF-NNN`) + Index row.
- **Entry Contract**: Every entry carries: (1) Status; (2) Hypothesis / established cause; (3) Evidence; (4) What has been tried, with results; (5) What has not yet been tried; (6) Dependencies; (7) Single smallest Next action.
- **Empirical Honesty**: Preserve `NOTRUN` and `BLOCKED` wherever live evidence is absent. A passing unit test never establishes live behavior. Classify each observation once (product failure, user-reported, or verification blocker). Git history is the audit trail.
