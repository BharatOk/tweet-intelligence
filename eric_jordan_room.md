# Eric & Jordan 24-Hour Expert Room — Loop 1

> **Scope:** High-confidence research and architectural ideas from the live Tweet Intelligence MCP layer (`archive_status`, `list_experts`, `search`, `research`, `compare_experts`, `pull`) mapping directly to Bharat's end-goals (`EG-1` through `EG-5`). Zero low-to-medium confidence filler.

## Sources Checked (Mandatory Receipt Table)

| MCP Tool | Query / Args | Exact Ref IDs | High-Confidence? Yes/No + Reason |
|---|---|---|---|
| `archive_status` | `{}` | live store (`complete=3299` tweets, `844` transcripts, `53` LinkedIn posts, `31/31` Vision, `94349` IVF16 + `2639` `extra_vecs`) | **Yes** — surfaced exact `watchlist=1` missing tweet embedding (`2126706557950034213`) and `0` missing transcript embeddings (`DL-2.2`). |
| `list_experts` | `{limit: 50}` | `34` bell-ON X experts + `2` enabled LinkedIn experts | **Yes** — confirmed active cross-platform expert graph and provenance surface. |
| `search` | `queries=["GTM engineering"]`, `kind="linkedin"` | `linkedin:7538632733795778561`, `linkedin:7536467353778417664`, `linkedin:7537181720438001668` | **Yes** — caught blind `[undescribed LinkedIn post, N words]` manifest placeholder blocking triage before `pull` (`DL-2.1`). |
| `search` | `queries=["cold email deliverability", "clay enrichment"]` | `tweet:2112197128705778007`, `tweet:2124907888367792309`, `tweet:2111322832617480571` | **Yes** — verified X keyword+vector ranking and surfaced quote/thread provenance expectations for desktop agents. |
| `research` | `cold outbound signal-based prospecting` | `tweet:2132867047172239480`, `tweet:2127779880938975504`, `tweet:2133200516339367936`, `tweet:2134024287795253710` | **Yes** — confirmed recency-weighted mixed synthesis and need for deterministic golden provenance tests (`DL-2.8`). |
| `compare_experts` | `YouTube transcript & Topic Box grounding` | `youtube:oYQQH4NtpCc:en:True`, `youtube:SHvozqgUpnU:en:False@box:b2` | **Yes** — confirmed Topic Box timestamp references work cleanly and highlighted value of missing `videos.description` metadata (`DL-2.5`). |
| `pull` | `refs=["linkedin:7538632733795778561", "tweet:2112197128705778007", "youtube:SHvozqgUpnU:en:False@box:b2"]` | `linkedin:7538632733795778561`, `tweet:2112197128705778007`, `youtube:SHvozqgUpnU:en:False@box:b2` | **Yes** — confirmed untruncated body retrieval after manifest selection; proved manifest preview must match downstream richness without leaking full posts (`DL-2.1`). |

## High-Confidence Upgrades (`EJ-1`–`EJ-5`)

1. **`EJ-1` — Deterministic LinkedIn Manifest Previews (`EG-1`, `DL-2.1`):** Agents cannot choose between 3–5 LinkedIn posts when every manifest row reads `[undescribed LinkedIn post, N words]`. Emit a zero-LLM-cost single-line preview (~220 runes, normalized whitespace, `…` if truncated) plus `[img:N vision]` when `media_count > 0` while keeping AI summary priority if present.
2. **`EJ-2` — Zero Blind Watchlist Embeddings (`EG-1`, `EG-2`, `DL-2.2`):** Eliminate the last `watchlist=1` unembedded tweet reported by `archive_status` (`2126706557950034213`, currently `partial`) via enrichment/backfill so every eligible watchlist item participates in hybrid semantic retrieval.
3. **`EJ-3` — Zero-Browser Identity Resolution (`EG-2`, `DL-2.3`):** Resolve `account_screen_name` from `X_TWID` via GraphQL `UserByRestId` with `404` `queryId` self-healing (never confusing `404` with auth expiry) so `X_EXPECTED_ACCOUNT` checks work unattended without touching Brave.
4. **`EJ-4` — Complete YouTube Context Metadata (`EG-1`, `EG-4`, `DL-2.5`):** Backfill missing `videos.description` on complete videos at safe residential pacing (`concurrency=1`, circuit-break on `429`/`IpBlocked`, zero cookies) so links, chapters, and lead magnets referenced in transcripts are preserved alongside Topic Boxes.
5. **`EJ-5` — Cross-Platform Provenance & Cold-Wake Reliability (`EG-1`, `EG-3`, `EG-5`, `DL-2.6`–`DL-2.9`):** Lock mixed-source retrieval (`tweet:`, `youtube:`, `linkedin:`, bookmarks, Vision), deterministic `BOOKMARKS_AUTH_EXPIRED` UI tests (`401`/`403` vs `404`/`200`), non-blocking `/health` + `PRAGMA wal_checkpoint(PASSIVE)` on idle exit, and doc-to-source timeout parity.

## 24-Hour Expert-Team Execution Blueprint (Jordan, Eric + 5 Relevant Experts)

- **Phase 1 (Hours 0–4) — Signal Audit & Bottleneck Isolation:** Pull live `archive_status`, inspect exact manifest blind spots (`EJ-1`), pinpoint unembedded watchlist rows (`EJ-2`), and separate permanent upstream skips from fixable gaps.
- **Phase 2 (Hours 4–8) — Zero-Friction Capture & Auth Hardening:** Close `account_screen_name` resolution (`EJ-3`), verify `BOOKMARKS_AUTH_EXPIRED` alert determinism (`DL-2.4`/`DL-2.9`), and confirm `cdp-share` `:9333` remains the sole browser path with zero prompt storms.
- **Phase 3 (Hours 8–18) — Retrieval Craft & Metadata Enrichment:** Ship Go LinkedIn manifest previews (`EJ-1`), close `watchlist=0` missing embeddings (`EJ-2`), lock mixed-source golden provenance tests (`EJ-5`), run safe paced YouTube description backfill (`EJ-4`), and reconcile `/health` + idle WAL checkpoint behavior.
- **Phase 4 (Hours 18–24) — Empirical Live Proof & Release Lock:** Rebuild all 3 Go binaries (`-ldflags="-s -w" -trimpath`, `vcs.modified=false`, `0` `net/http`/`crypto/*`, `.data < 1 MiB`), restart `ti-bridge.exe` (`HWND=0`, `< 10 MiB`), execute live MCP/HTTP/SQLite proofs + full Go/Vitest/Python suites, verify CRLF/caps/hygiene, commit, and push.

## Loop 2 Addendum — `EJ-L2-1` (Cold Email Benchmark Anchor & Closed-Loop E2E Proof)

| Source / Expert | Finding | Action in `ACTIVE_PLAN — v3` |
|---|---|---|
| `@andrehaykaljr` (Cold Email Benchmark) | `1.85%` median reply rate vs top-10% `~20 sends/reply` (~5% reply rate) — contrasts starkly with baseline `0.6%` cold-email campaign diagnosing. | Anchor the multi-turn GTM scenario in `scripts/agent_loop_check.py` (`Phase 2.3`, `DL-3.4`) to diagnosing `0.6%` cold email reply rate against `@andrehaykaljr`'s `1.85%` median / top-10% `~20 sends/reply` benchmark. |
| `@MitchellKeller_` (Closed-Loop Agent Workflow) | Agents must execute closed-loop `search` -> `pull` -> `narrow` (or follow-up `search`) -> `pull` with verifiable citations and bounded token usage rather than single-shot dumps. | Hard pass criterion on BOTH `:3011/mcp` AND stdio `bin/ti-mcp.exe`: exact citation-exists verification + explicit per-answer `estimated_tokens <= budget` ceiling (`DL-3.4`, `STEP-3.2`). |

## Loop 3 Addendum — `EJ-L3-1` (Verified Multi-Session Signal & Cold-Email Playbook Refs)

### Sources Checked (Loop 3)

| Tool | Target / Query | Refs Verified | Decision / Upgrade |
|---|---|---|---|
| `search` / `pull` | `@MitchellKeller_` outbound workflow & multi-turn citation discipline | `tweet:2119819408461734319`, `tweet:2109422880635093132`, `youtube:cV_r1VZ5ivY:en:False@box:b3` | Ground `deliverability_diagnostic` and `expert_comparison` multi-session evals in `--bharat-proof` with strict `total_chars <= 30000` & `citation_count >= 1` scorecard (`DL-4.4`). |
| `search` / `pull` | `@ENowoslawski` signal-based campaign hooks | `tweet:2130118342988230771` | Anchor `campaign_hook_playbook` (`hook_bank`/`playbook_synthesis` -> `pull`) inside `--bharat-proof` alongside token-efficiency metrics (`bytes_per_citation`, `latency_p50_ms`, `latency_p95_ms`). |

## EJ-L4-1 — @MitchellKeller_ state-machine aligned agent interface

- **Ref:** `tweet:2108243839601475692` (@MitchellKeller_)
- **Why it matters:** agent-facing products should expose an explicit state machine, so a caller knows which state it is in and what transition is legal next.
- **Decision / upgrade:** the Loop 4 GTM eval judges explicit state transitions (`search -> pull -> narrow -> pull -> rubric_score`) per workflow instead of only the final text blob.

## EJ-L5-1 — @joshwhitfieldai auditable rubric citations

- **Ref:** `tweet:2119817928480616923` (@joshwhitfieldai)
- **Why it matters:** a quality score is only credible when each criterion points at the evidence behind it.
- **Decision / upgrade:** the GTM rubric judge now emits per-criterion evidence (ref IDs, token counts, chars, latency ms) alongside every score.

## EJ-L6-1 — @joshwhitfieldai / expert-room synthesis: prove the workflow, not the vibe

- **Decision / upgrade:** a GTM system is judged by a timed, state-machine workflow with a rubric, and every metric it publishes must be derived from live sessions (no synthetic minutes-saved).

| Sources Checked | Ref | Why |
|---|---|---|
| X thread | `thread:2120268768215511283` | GTM engineer roadmap and tooling stack (@coldemailchris) |
| LinkedIn | `linkedin:7538709565908066306` | Agent-driven cold email agency workflow (@outboundphd) |
| Archive | `archive_status` | Live coverage counts: `transcripts without embeddings: 0`, `57+4` keyword-only, LinkedIn `55/32` |
