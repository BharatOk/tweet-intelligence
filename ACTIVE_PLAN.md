# ACTIVE_PLAN — v26 (Tier: L/XL)

## 0. Boundary Contract, End-Goals, Standards & Delta
- **Active Mandate (Full-Product Resume + Feature):** Resume the full Tweet Intelligence product under `bd5205c` protocol `557ac45e010eade6122c089c3283b706bc4f9aa7`, including the completed `exclude_refs`/`exclude_ledger_path` feature. Bharat 2026-12-25: question methods from the very start, find the most effective yet most efficient methods, and loop until stop condition. Auditor: `T3 deepseekfree@higheffort`.
- **Ring 1 (Requested Artifact + Proof):** Full Product Tweet Intelligence — mapping explicitly to Bharat's "all three of those deliverable": Pillar 1 Local MCP Retrieval Layer (incl. `exclude_refs` + `exclude_ledger_path`, stdio + Streamable HTTP); Pillar 2 Capture & Ingestion Pipelines (X, X Articles, Bookmarks, YouTube+`@box:bN`, LinkedIn, Run Lifecycle); Pillar 3 Core, Bridge, Operations & Zero-Window Reliability (binaries, scheduled tasks, health, backups).
- **Ring 2 (End-Goal Levers Inside Ring 1):** Faster net-new retrieval for agents/auditors (pre-truncation exclusion, adaptive fetch, clone/telemetry efficiency); trustworthy sourced answers replacing opening X/YouTube/LinkedIn; invisible zero-window local operation; living docs that stay byte/parity-true to live state.
- **Ring 3 (Parked, Never Scored):** Separate adjacent deliverables (standalone apps/dashboards, pricing/business redesigns, post-sale kits, synthetic meta-gates) — parked in 5-line Parking Lot only: `Idea | Cited TI-Ref | Why Ring 3 | Optional Next-Project Pitch`.
- **End-Goals EG-1..EG-5 + 50x Bar:** `EG-1` Retrieval accuracy/token efficiency (manifest-first, net-new, sourced); `EG-2` Capture completeness with zero silent loss; `EG-3` Invisible operations (0 idle footprint, HWND=0); `EG-4` Truthful provenance (immutable runs, blob receipts, exact SHAs); `EG-5` Verification integrity (deterministic sensor + adversarial QA, never weaken gates). 50x Bar: every Ring 1/2 step must exceed Bharat's expectation by >=50x in thoroughness/quality or be pruned to Parking Lot.
| Standard | 4-Tier Gate | Meaning / Routing |
| :--- | :--- | :--- |
| Exact counts, formats, tool mandates, binary disqualifiers from Bharat prompts | `[PROMPT-MANDATED]` | Hard gate; route PASS/HOLD_OR_REVIEW/DROP with reason_code |
| Broken syntax/schemas, runtime breaks, fabricated claims, dupes, truncation | `[INTEGRITY-INVARIANT]` | Hard gate; never waived by score |
| Verbatim rule + ref ID/date + scope/version match (ledger/specs) | `[SOURCE-BACKED]` | Keep; expert conflict -> HOLD_OR_REVIEW |
| Agent-invented rules/proxies/skips | `[AGENT-DERIVED-PROXY]` | Type-A keep only if it advances an EG with zero cited harm; Type-B prune to `## 3`/Parking Lot |
- **Delta (Anti-Rubber-Stamping Proof from `557ac45` + `6b77219`):** at `557ac45` the protocol was replaced with `bd5205c1976881bf4f44aee91d2d37b9a24096f6f3e8691d254d4661095256be` (placeholders substituted, auditor switched to `T3 deepseekfree@higheffort`) and Bharat's 2026-12-25 prompt appended to `BHARATS_VERBATIM_PROMPTS.md`; at parent `6b77219bd9ba870b038b9c02e2fa70a1e99371c8` the v25 docs recorded Loop 5 PASS (5/5 > 98.9). This v26 restructure is the first schema migration under `bd5205c`: War Office renamed/archived, Loop 26 research/method-switch rows added, plan schema rebuilt — verified against live files at those SHAs, not rubber-stamped.

## 1. Assumptions & Locked & Deliverable Areas
Every row below questions a prior method/assumption from the start (method-first reset); nothing carries forward on evidence older than its paired test.
| Area / Assumption | 4-Tier Gate | What Breaks | Empirical Test / Proof | Delta / Status |
| :--- | :--- | :--- | :--- | :--- |
| `Locked-1` Existing MCP Tools, Binary Invariants, Bridge Health & Zero-Regression | `[PROMPT-MANDATED]` | Live schema/health drift silently invalidates every downstream proof | stdio+HTTP tools/list, unauth 401/Bearer 200, `go vet`/`go test`, binary invariants, harness repeat-2 | CHALLENGED — re-verify live under v26 |
| `Locked-2` Living Docs, Schema Parity & Audit Integrity | `[INTEGRITY-INVARIANT]` | Doc/schema drift passes agents false ground truth | `active_plan_schema` + `hygiene_all_md` + parity gates on restructured docs | CHALLENGED — bd5205c schema applied, pending audit |
| `Area-P1` Local MCP Retrieval incl. `exclude_refs`/`exclude_ledger_path` | `[SOURCE-BACKED]` | Duplicate top-K waste, stale intelligence after 2-3 rounds | 5a-5d live proofs both transports (Loop 5 PASS evidence) | CHALLENGED / SWITCH CANDIDATE (see FetchLimit/clone rows) |
| `Area-P2` Capture & Ingestion Pipelines (X/Articles/Bookmarks/YT/LinkedIn/Runs) | `[SOURCE-BACKED]` | Silent capture loss poisons retrieval trust | Per-pipeline live smoke with zero-loss DB counts (to run) | CHALLENGED pending full-product live audit |
| `Area-P3` Core/Bridge/Ops & Zero-Window Reliability | `[PROMPT-MANDATED]` | Visible windows/idle burn break the invisible-product promise | Restart + HWND=0 + WS MiB + hidden-task state + health (to re-run) | CHALLENGED pending full-product live audit |
| `FetchLimit` linear widening is sufficient at 100-500+ refs | `[AGENT-DERIVED-PROXY]` | Latency/pool distortion grows linearly with exclusion size | Paired latency test at 8 vs 258 vs 500 excluded refs, stdio vs HTTP | SWITCH CANDIDATE pending paired test |
| `cloneExcludeWithSeed` manual 7-map copy is enough (no `base.Clone()`, no HitCount back-propagation) | `[INTEGRITY-INVARIANT]` | `related_content` telemetry under-reports hits (P2-1); copy drift risk on new fields | Unit+live test: excluded seed hit increments cloned and base hit counts equally | CHALLENGED / SWITCH CANDIDATE to `base.Clone()` + propagation |
| `isUnsafeLedgerPath` rejects ADS/dirs/reserved/UNC/oversized/binary ledgers uniformly | `[INTEGRITY-INVARIANT]` | Path-oracle leaks or server crash on hostile ledger paths | 5c/P2-2 live retest (invalid path warn-only, dedup telemetry) | CHALLENGED — retest live under v26 binaries |
| War Office migration preserves all substance (Rounds 9-12 archived, 13-14 inline) | `[PROMPT-MANDATED]` | Silent WAR-ID loss breaks traceability (auto-fail class) | WAR-01..08 + PG-01..05 presence check across `eric_war_office.md` + archive | SWITCH applied this commit; CHALLENGED pending auditor |
| `audit_log.md` (74,082 B) preserved intact; feature receipts in `audit_log_exclude_refs.md` | `[INTEGRITY-INVARIANT]` | Inline rewrite truncation loses Loop 1-15 archive | Byte-prefix check + harness comment-ledger/parity gates | KEEP (applied, verified by prefix hash) |
| stdio and HTTP transports behave identically for discovery/exclusion | `[SOURCE-BACKED]` | Transport-specific drift doubles verification cost | Paired same-args calls both transports with identical refs/telemetry diff (to run) | CHALLENGED pending paired test |
| Auditor effort equivalence after switch to `T3 deepseekfree@higheffort` | `[PROMPT-MANDATED]` | Weaker audit lets Ring-3/low-signal work pass | First PLAN-ONLY PRE-AUDIT + Loop 26 audit outcomes vs `> 98.9` bar | CHALLENGED pending first audit |
| Legacy tools dispatch identically via HTTP (not in tools/list) and stdio legacy env | `[SOURCE-BACKED]` | REG1/REG2-class bugs hide on one transport | REG1 + REG2 live calls both transports (v23/v24 PASS evidence) | CHALLENGED — re-run live under v26 |

## 2. Open-Ended Phases & Sub-Phases
- **Sub-Phase 1.1 (`P1.1` TI Ledger & War Office, GTM-conditional):** `[EG-4][Ring 1/2]` Keep `ti_reference_ledger.md` append-only (Part A/B) and `eric_war_office.md` Layer 1/1B + latest 2 rounds inline under literal `## Round {N}` headings; archive older rounds to `archive/war_room_rounds/`. Skip GTM rounds only when loop is explicitly non-GTM.
- **Sub-Phase 1.2 (`P1.2` Research):** `[EG-1][Ring 1/2]` Maintain `research_findings.md` append-only with per-loop Research Job Manifest (`Job ID | Origin | Subagent/Tool | Exact URLs Read | Actionable Findings`) and Method-Switch Log (`Area | Old Method | Evidence | Min Decisive Sample + Paired Boundary Test | KEEP/SWITCH`) questioning all 3 pillars from the start (Loop 26 rows added this commit).
- **Sub-Phase 2.1 / Sub-Phase 2.2 (`P2` Blueprint & Pre-Exec Audit):** `[EG-5][Ring 1/2]` Freeze the v26 blueprint, then run **PLAN-ONLY PRE-AUDIT** with `T3 deepseekfree@higheffort` before any Stage 3 execution (skip deliverable scoring/auto-fail in pre-audit); apply `+patch` fixes first. Method choices (FetchLimit/clone/transport parity) must survive paired-test design here, not after build.
- **Sub-Phase 3.1 / Sub-Phase 3.2 / Sub-Phase 3.3 / Sub-Phase 3.4 / Sub-Phase 3.5 (`P3` Build & Method-Switch Execution):** `[EG-1][EG-2][EG-3][Ring 1/2]` 3.1 dual-transport live proofs; 3.2 paired method tests (latency/clone/transport) with KEEP/SWITCH decisions logged; 3.3 binary build + invariants; 3.4 service restart + health; 3.5 zero-regression harness. Execute only auditor-confirmed methods; log blocker alternate paths instead of skipping.
- **Sub-Phase 4.1 / Sub-Phase 4.2 (`P4` Deterministic Sensor & Adversarial QA):** `[EG-5][Ring 1/2]` 4.1 run `scripts/agent_loop_check.py` (`active_plan_schema`, parity, hygiene, bharat-proof) never weakening failing checks; 4.2 adversarial falsification subagent writes empirical step table to `audit_log.md`.
- **`P5` Push, Blob Receipt & External Audit:** `[EG-4][Ring 1/2]` Push to `master`, verify `#9` Committed-Blob Receipt (pushed blobs non-empty and match), then run External Audit on `T3 deepseekfree@higheffort` at the pushed SHA; loop from Stage 1 while any area scores `<= 98.9`.

## 3. Pruned & Closed Truth Ledger
- **Pruned (Type-B / stale):** `eric_jordan_office.md` retired -> `eric_war_office.md` (Rounds 9-12 archived verbatim, this commit); stale Loop 18 rough-edges notes pruned from the active mandate (paused, preserved in `BHARATS_VERBATIM_PROMPTS.md`/`project intelligence.md`); synthetic meta-gates and doc-header regex chase loops remain pruned per `PG-04` (never re-add gates to machinery instead of Ring 1).
- **Closed Truth Ledger:**
  - Protocol source (latest): `bd5205c1976881bf4f44aee91d2d37b9a24096f6f3e8691d254d4661095256be`; protocol upgrade commit: `557ac45e010eade6122c089c3283b706bc4f9aa7`; parent docs: `6b77219bd9ba870b038b9c02e2fa70a1e99371c8`.
  - v24 verified SHAs: `SOURCE_SHA_v24 = 8be15a5452c35b650d102407bf1fb8091c804575` (`vcs.revision=0201163c92e26117dec2d0454a689d7dcd834575`), `BIN_SHA_v24 = 5db8709ae1d5f339b2713034a82248cd6596bb13`, `LOCKED_SHA_v24 = 455c6251944db753e21ba1178fc4ce9522d9f126`, `LOCKED_SHA_v25 = 211b0c82b428f20229bbec55ecc0f63d2eaceefe`.
  - Bookmark parity: `28/28 bookmarks` (5b live proof: `0 net-new rows - excluded 28 known hits of 28`).
  - Zero-window & security: `ti-bridge.exe` PE `0x20B` `Subsystem=2`, `MainWindowHandle=0`, unauth `/health=401`, Bearer `/health=200`.
  - Size & dependency caps: `ti-mcp.exe` `< 24 MiB`, `net/http=0`, `crypto/*=0`, `vcs.modified=false` x3.
  - Disclosed non-blocking item: `go/internal/search/research.go` (`cloneExcludeWithSeed`, `154,452 B`) copies 7 maps manually instead of `base.Clone()` and does not propagate `related_content` hit count back to `base` (exclusion itself works: `still_present=False`) — challenged in Loop 26, not hidden.

## 4. Manifest & Proofs
| Artifact | Exact SHA / Size | Proof Status |
| :--- | :--- | :--- |
| Protocol source (external) | `bd5205c1976881bf4f44aee91d2d37b9a24096f6f3e8691d254d4661095256be` | Pulled in full; placeholders substituted in `557ac45` |
| Protocol upgrade commit | `557ac45e010eade6122c089c3283b706bc4f9aa7` | Pushed; auditor switched to `T3 deepseekfree@higheffort` |
| v24 source / binaries | `0201163c92e26117dec2d0454a689d7dcd834575` / `5db8709ae1d5f339b2713034a82248cd6596bb13` | `vcs.modified=false` x3; ti-mcp `4,266,496 B` (<24 MiB, net/http=0, crypto=0) |
| `context/AUDIT_LOOP_PROTOCOL.md` (LF blob) | 36883 B | Zero placeholders remain; pure LF in repo |
| `eric_war_office.md` (CRLF working copy) | 34248 B | Layer 1 + 1B + Rounds 13-14 inline; WAR-01..08 preserved |
| `archive/war_room_rounds/round_9_12.md` | 34089 B | Rounds 9-12 verbatim segment |
| `research_findings.md` (CRLF working copy) | 17905 B | Loop 26 manifest + method-switch rows appended |
| `ACTIVE_PLAN.md` (this file, CRLF working copy) | 12,750 B | v26 schema; harness predicates verified pre-commit |
| `scripts/agent_loop_check.py` (CRLF working copy) | 83,907 B | header_freshness broadened Loop 26 (A-J + PI + notes); 64 gates |
| Live verification | v24: REG1/P2-2/5a/5b/5c PASS both transports; harness `64/64` x2 exit 0 at `455c6251` | v26: pending PLAN-ONLY PRE-AUDIT on `T3 deepseekfree@higheffort` |
