# Tweet Intelligence — Context Index

Read this first in any new session. It maps the whole architecture; detail lives in the owning files (one home per fact, D-004/D-049/D-093).

## Start here (root)

| File | Owns |
|---|---|
| `project intelligence.md` | Durable intent: D-001…D-109 directive register, product definition & done standard, priority order, decision log |
| `project&session notes.md` | Live snapshot, goals-driven tasks, work-area index (update in place, ≤25,000 chars) |
| `ObservedFailures.md` | Active failure ledger (edit-in-place protocol in `AGENTS.md`) |
| `ObservedFailures_CLOSED.md` | Archived verified closures (171 stubs + archived detail) |
| `AGENTS.md` | Project rules: DuckDB sole-owner, ledger protocol, notes protocol, D-108/D-109 |
| `INSTRUCTIONS.md` | Technical traps: startup, SSE MCP, extension click/navigation contracts, anti-patterns |
| `considerations.md` | Bharat's concern tracker (the only place concerns grow) |
| `GAPS_ANALYSIS_AND_HANDOFF.md` | Newest live reconciliation at top; gap list G1–G8 below |

## Work areas (`work areas/`, each = `(intelligence)` durable + `(notes)` live state)

| Area | Question it answers | Owning files |
|---|---|---|
| A | X capture fidelity — everything followed arrives whole | `A - X capture (intelligence).md`, `(notes).md`, + reliability/soak/completeness detail |
| B | Run lifecycle — unattended truth, pause/resume, retry | `B - run lifecycle (intelligence).md`, `(notes).md` |
| C | Core service — sole DuckDB owner, startup invisibility | `C - core (intelligence).md`, `(notes).md` |
| D | YouTube — isolated worker, transcripts, topic boxes | `D - youtube (intelligence).md`, `(notes).md`, + gate/status detail |
| E | Retrieval/MCP/LLM — **the product** (agents' intelligence layer) | `E - retrieval-mcp (intelligence).md`, `(notes).md`, + evidence archive, + LLM-queue detail |
| F | Operations — backups, disk/RAM, packaging | `F - operations (intelligence).md`, `(notes).md` |
| G | Protocol/evidence — ledger, browser discipline, counsel | `G - protocol (intelligence).md`, `(notes).md`, + D-104 ledger detail |
| H | YouTube error UI (DONE) | `H - YouTube error surfacing & Channels UI.md` |
| — | X script durability standard (D-097/101/102/103) | `X Script Robustness and Reliability.md` |
| — | LLM routing/fallback/opencode spec (D-092) | `LLM architecture … (SPEC).md` |

## Strategic docs (`docs/`)

| File | Owns |
|---|---|
| `docs/PRODUCT-INTENT-MCP.md` | Why the MCP layer exists; the 0.6%-reply-rate worked example; `search/pull/narrow/research` contract |
| `docs/EXIT-EVIDENCE-STATUS.md` | Live 1–8 exit-condition map (Littlebird asked LAST) |
| `docs/TRANSFORMATION-EXIT-PLAN.md` | Exit standard + §6 D-063 gate-closure ruling (governing record) |
| `docs/LEDGER-VERIFICATION-EVIDENCE.md` | Batch-by-batch live non-repro proof (Batches 1–25) |
| `docs/LEDGER-DENOMINATOR-FROZEN.json` | Immutable 157-row denominator (never edit) |
| `docs/BHARAT-ASKS-PACKET.md` | The seven Bharat-only asks, surfaced once |
| `docs/gtm-agent-playbook.md` | Agent-facing workflow (how agents should use the tools) |
| `docs/WORKING-PROTOCOL.md` | Working/evidence protocol mechanics |

## Live state & code anchors

- Core (Wave 9+ default): native Go `bin/ti-core.exe` on `http://127.0.0.1:3010` (peak 37.10 MiB WS, 60s idle auto-exit → 0.0 MB/0.0%); `bin/ti-mcp.exe` stdio MCP (21 tools); `bin/ti-bridge.exe` on 3011 = wake proxy. Sole store owner is the Go core over `data/ti.sqlite` — never open the live store directly while it runs; legacy Python/DuckDB only via `-LegacyPython` rollback. Plan: `RAM and CPU optimization initial plan.md`.
- Cloud Tier 1: Cloudflare Worker `ti-x-cloud-cron` (`infra/cloudflare-cron/`, cron `4,19,34,49 * * * *`) triggers the `x-cloud-collector` workflow on **`master`** - **proven autonomous 2026-12-14T03:04:12Z, run 49202714638, success** (native GH `schedule` still 0 fires; Worker dispatch is the autonomous carrier) -> `cloud-x-feed` `feed.json` -> Core `POST /v1/x/sync-cloud` (upsert: threads/quotes/articles/media). Collector upgraded Wave 20A (threads, quoted parents, X Articles, media, `handle_stats`) deployed to master `e2a6698`.
- Wave 20A parity (2026-12-14): Go endpoints `/v1/channels/resolve`, `/v1/llm/test`, `/v1/topic-boxes/rebuild`, `/v1/rejected-posts/{id}/restore` implemented (`go/internal/httpapi/wave20_endpoints.go`, soak commit `b2ecc5e`); no 404-dead dashboard buttons remain from the Wave 20 audit list.
- Cloud/local Tier 2: `scripts/x_cloud_collector.py` (zero-cookie FxEmbed), `extension/src/xApiCollector.ts` (zero-DOM `device_follow`), watchlist `config/x_watchlist.json` (112 handles).
- Transformation map & rebuild verdicts: `docs/TRANSFORMATION-MAP.md`. Release gates: `docs/RELEASE-GATES.md` + `ACCEPTANCE_REPORT.md` (historical).

## How to use

1. Read `project&session notes.md` snapshot + `docs/EXIT-EVIDENCE-STATUS.md` for where things stand.
2. Open the owning work-area pair for the area you're touching; failures go to `ObservedFailures.md`, never into area prose (D-049).
3. Verify live against the installed build (Core HTTP / MCP / Brave) — green tests alone never close a row (D-008/D-039).
