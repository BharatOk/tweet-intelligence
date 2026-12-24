# Project & Session Notes - Updated 2026-12-25 (v26)

## Current Loop (Full Product + exclude_refs, Ring 1/2)
- **Resume:** Full-product Tweet Intelligence across all three pillars (Pillar 1 Local MCP Retrieval incl. `exclude_refs`/`exclude_ledger_path`; Pillar 2 Capture & Ingestion Pipelines; Pillar 3 Core/Bridge/Ops), method-first reset under `bd5205c` protocol.
- **Auditor:** `T3 deepseekfree@higheffort` (Bharat 2026-12-25 override; supersedes `T3 Helium at High Effort`).
- **Stop Condition:** Every locked & deliverable area scores strictly `> 98.9` (`0.0-100.0`); loop until met.
- **Next Gate:** `ACTIVE_PLAN.md` v26 is restructured and ready for **PLAN-ONLY PRE-AUDIT** with `T3 deepseekfree@higheffort` before Stage 3 execution.

## bd5205c Restructure (this commit)
- **War Office:** `eric_jordan_office.md` -> `eric_war_office.md` (Layer 1 + 4-Tier table, Layer 1B, latest 2 rounds inline under literal Round headings; Rounds 9-12 archived verbatim in `archive/war_room_rounds/round_9_12.md`, Round 13 in `archive/war_room_rounds/round_13.md`, Round 26 added); zero WAR-ID deletions.
- **Research:** Loop 26 Research Job Manifest (R-26-1..R-26-4) and Method-Switch Log appended to `research_findings.md` (Pillars 1-3 CHALLENGED pending paired/live tests; Protocol Docs SWITCH applied).
- **Sensor:** `scripts/agent_loop_check.py` header_freshness broadened to areas A-J + PI + notes (never weakened); file size 83,907 B, 64 gates.
- **Plan:** `ACTIVE_PLAN.md` v26 follows the exact bd5205c schema and harness gates (see plan section 4 manifest).

## Known Non-Blocking Disclosures
- `go/internal/search/research.go` (`cloneExcludeWithSeed`, `154,452 B`): copies 7 maps manually instead of calling `base.Clone()`, and does not propagate `related_content` hit counts back to `base` (exclusion itself works) — Loop 26 SWITCH CANDIDATE pending paired test.
- `audit_log.md` (`74,082 B` LF): preserved intact as the Loop 1-15 archive; feature receipts live in `audit_log_exclude_refs.md`.

## Verified SHAs & Runtime State
- **Protocol source (latest):** `bd5205c1976881bf4f44aee91d2d37b9a24096f6f3e8691d254d4661095256be` via BharatOk/LATEST-AUDIT-LOOP-PROTOCOL `main`
- **Protocol upgrade commit:** `557ac45e010eade6122c089c3283b706bc4f9aa7` (`context/AUDIT_LOOP_PROTOCOL.md` placeholders substituted; Bharat 2026-12-25 prompt appended to `BHARATS_VERBATIM_PROMPTS.md`)
- **`SOURCE_SHA_v24` (code):** `8be15a5452c35b650d102407bf1fb8091c804575` (binary `vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`)
- **`BIN_SHA_v24`:** `5db8709ae1d5f339b2713034a82248cd6596bb13`
- **`LOCKED_SHA_v24`:** `455c6251944db753e21ba1178fc4ce9522d9f126`; **`LOCKED_SHA_v25`:** `211b0c82b428f20229bbec55ecc0f63d2eaceefe` (both 64/64 x2 harness exit 0 at lock time)
- **Binary invariants (v24 binaries still deployed; docs commits rebuild nothing):** ti-core `6,656,000 B` (Subsystem 3, deps 111); ti-mcp `4,266,496 B` (`4.0688 MiB < 24 MiB`, Subsystem 3, deps 92, `net/http=0`, `crypto/*=0`); ti-bridge `3,002,368 B` (PE `0x20B`, `Subsystem=2`); `vcs.modified=false` x3 at `0201163c92e26117dec2d0454a689d7dcd834575`.
- **Bridge health (v24 binaries):** `\TweetIntelBridge` Running, PID 2436 at last restart, `MainWindowHandle=0`, unauth `GET /health` -> `401`, Bearer `GET /health` -> `200`.
- **Paused:** full-product polish loop (eighteen) remains paused per Bharat directive except as resumed by the 2026-12-25 prompt above; GTM ledger/war-office rounds were skipped during the non-GTM feature loop.

## Prior Loop Final Scores (historical, Helium era)
- LOOP 5 final: `Locked-1` 99.5 PASS | `Locked-2` 99.5 PASS | `Area F-1` 99.1 PASS | `Area F-2` 99.6 PASS | `Area F-3` 99.0 PASS (all strictly > 98.9).
- P2-2 (`server.go:639` warning dedup) CLOSED in v24 and live-verified both transports.
