# ACTIVE_PLAN — v6

## 0. End-Goal Traceability Matrix & Loop Delta Ledger

| ID | End-Goal | Executable live acceptance test |
|---|---|---|
| `EG-1` | **Agent GTM Intelligence Layer:** any agent answers real GTM questions from the archive with cited, budgeted evidence across X, YouTube, LinkedIn, bookmarks and Vision media. The `57` non-watchlist tweets and `4` articles without embeddings are explicitly **keyword-only scope** (lexical/FTS), never claimed as semantic coverage. | `--bharat-proof` state-machine workflows (5) with auditable rubric citations `>= 90/100`; `archive_status`, `--bharat-proof` and docs all report the identical `keyword_only_tweets=57`. |
| `EG-2` | **Signal-Pure Capture:** only notifications-ON `device_follow` watchlist accounts (plus bookmarks, LinkedIn experts, YouTube channels) are stored; ads/stories are rejected; watchlist cloud/local is `1:1`. | `watchlist` equals `config/x_watchlist.json` and the cloud feed; rejected tab only shows rejected items. |
| `EG-3` | **Invisible 8 GB Footprint:** Core sleeps at `0.0 MiB` idle, MCP peaks `< 24 MiB`, and the bridge stays inside the `D-110` budget (`< 10 MiB`) with `HWND=0`; no visible windows are ever created. | `--bharat-proof` `bp1_core_idle` asserts `running_count=0`, `bridge_hwnd=0`, `bridge_ws_mib < 10.0`; the 36-call stdio RAM proof asserts both peaks `< 24 MiB`. |
| `EG-4` | **Honest Ops / Backups / UI:** verified backups, a rehearsable restore, truthful statuses, and a dashboard with zero console errors on every route. | `bp4_backup_rehearsal` (`quick_check=ok`, live counts `>=` backup counts) plus `\TweetIntelDailyBackup` `LastTaskResult=0`; Edge smoke `8/8` routes `0` errors. |
| `EG-5` | **Empirical Truth & Relentless Audit Loop:** every claim carries a command output; gaps stay `FAIL`/`NOTRUN` until proven; two consecutive `>= 99/100` rounds are required. | Every `FAIL` in the previous loop is superseded in this Delta Ledger (`bp3_fail_continuity` + mutation test). |
| `EG-6` | **Full Autonomy ("Bharat Is Asleep") + `D-138` Global Helium Ban:** nothing needs him to watch or click; Helium is never used for execution, reasoning or auditing unless he explicitly says so. | Scheduled tasks run windowless; `bp6_helium_ban_check` finds `0` active Helium assignments. |
| `EG-7` | **10x Every Facet / 30-40x UX Delta:** each workflow replaces a manual session; weekly minutes saved are computed, not asserted. | Rubric judge records per-workflow seconds; `bp7_weekly_minutes_saved >= 45`. |
| `EG-8` | **Zero-Drift Living Context Doc Ownership & Victory Ritual:** every doc mirrors live reality; a loop closes only after parity, hygiene and push. | `--check-docs` parity across 6 docs + schema + header freshness + HTML-comment ledger; `git status --short` empty after push. |

- **The 50x "Holy F*ck" Bar (executable):** `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` must exit `0` on **2 consecutive green runs**, and the result must hold **3 observable user moments**: (1) an agent gets a cited GTM answer over MCP, (2) the dashboard shows every route clean with no console errors, (3) `weekly_minutes_saved` is computed from live workflow timings (`>= 45`).
- **Locked & Deliverable Areas:** `Locked-1` (Intent & End-Goal Fidelity), `Locked-2` (Empirical Honesty & No-Fabrication), and all 11 Deliverable Areas: `A` (X capture & watchlist), `X-BM` (X bookmarks), `B` (run lifecycle), `C` (core/storage/startup), `D` (YouTube), `E` (retrieval/MCP/LLM), `F` (operations/backups/RAM), `G` (protocol/error ledger), `H` (YT errors & Localhost UI), `I` (X media & Vision), `J` (LinkedIn).
- **Delta Ledger (v5 -> v6):**
  - `DL-6.1` (`L4-A1`, `Sub-Phase 3.1`): `HTTPClient.rpc` timeout `30s -> 60s` plus an idempotent cold-wake warm-up (`initialize`, `60s`, one bounded `2s`-backoff retry) right after `bp1_core_idle`, so the proof never crashes on a slow cold wake.
  - `DL-6.2` (`L4-A2`, `Sub-Phase 3.2`): embed the last partial-span transcript (`transcripts without embeddings = 0`), make `bp5_canonical_yt_box` live-growth-safe (`boxed >= 344`, exact `(total, boxed, unboxed_ids)` printed, any `100%` claim while unboxed fails).
  - `DL-6.3` (`L4-A3`, `Sub-Phase 3.3`): header freshness gate (`work areas/E - retrieval-mcp.md:3`, `J - linkedin.md`, notes must not carry stale Loop 2/Loop 3/v3/v4 header text) and all headers synced to Loop 5 / v6.
  - `DL-6.4` (`L4-A4`, `Sub-Phase 3.4`): `\TweetIntelDailyBackup` gets restart-on-failure (`2` retries, `5` min) + start-when-available, is re-run live (`LastTaskResult=0`), and produces a fresh verified `2026-12-22` backup.
  - `DL-6.5` (`L4-A5`, `Sub-Phase 3.5`): strict `D-110 < 10 MiB` bridge assertion, `bp6_helium_ban_check` over all non-markdown repo files, and the `:9333` `cdp-share` relay remains the only browser-control path.
  - `DL-6.6` (`L4-A6`, `EJ-L5-1`, `Sub-Phase 3.2`/`3.5`): unify the keyword-only tweet predicate with the exact `ArchiveStatus()` SQL, emit per-criterion rubric evidence citations (refs, tokens, chars, ms), and compute `weekly_minutes_saved`.

## 1. Load-Bearing Assumptions & Inversion Register

| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| Bridge auto-wake spawns Core in seconds, even cold | Every MCP client times out; dashboard shows errors | Timed `initialize` after Core idle-exit under a `60s` client budget | If missed: cold start is P1, not a doc nit |
| The `serve` lock is reclaimable after a dead holder | Wake spawns a core that exits and burns the budget | `serve_lock_windows_test.go` (stale PID reclaimed, live holder rejected) | If missed: protocol bug in `serve` |
| SQLite WAL lets readers proceed during writes | Status/search return `SQLITE_BUSY` under load | Read storm (status + MCP search) during active writer runs | If missed: storage layer is P1 |
| A cached status snapshot is never older than the last write | Dashboard shows stale data as fresh | `(total_changes, data_version)` token test + `TestWave94` | If missed: cache design is wrong |
| The `:9333` `cdp-share` relay is the only browser-control path | Consent-prompt storms on every attach | Single shared connection; no direct attaches | If wrong: multi-attach would be safe (it is not) |
| LLM quota is available for box rebuilds | Topic Box count stalls below total | `drain-llm` probe; `429` means blocked | Quota-exhausted is recorded, never claimed PASS |
| Backups are restorable and current | Restore rehearsal fails silently | `quick_check` + per-table counts vs live | If missed: backup is a P1 |
| `\TweetIntelDailyBackup` survives transient DLL-init failures | Silent 2-day backup gap | `LastTaskResult` + restart settings + fresh backup file | If missed: ops is P1 |
| Binaries rebuild reproducibly from a clean tree | `vcs.modified=true` ships unknown code | `go version -m` on each binary | If missed: rebuild before commit |
| Docs mirror the live DB | Users trust stale numbers | `--check-docs` parity on 6 docs + header freshness | If missed: doc drift is a P3 per loop |
| `ti-mcp` stdio stays under 24 MiB | 8 GB laptop duty-cycle regresses | 36-call session peak WS/Private | If missed: memory is P1 |
| Telemetry survives restarts and aggregates per tool | Audit numbers reset each boot | `by_tool` persistence round-trip | If missed: persistence redesign |
| The dashboard API is same-origin | Overview hits asleep `:3010` | Route smoke: all API origins are `:3011` | If missed: reconnect to `:3010` |
| The cloud feed is watchlist truth | Cloud/local drift | `34/34` handles both sides | If missed: reconcile before capture |
| The embedding pipeline drains to zero | Transcripts stay keyword-only forever | `archive_status` `transcripts without embeddings = 0` | If missed: backfill is P2 |

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)

### Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room `[EG-1]`
- **STEP-5.1.1:** Consult `eric_jordan_room.md` (16-year cold-outreach anchor) and record `EJ-L5-1` (`@joshwhitfieldai`, auditable rubric citations) so the GTM rubric cites evidence instead of asserting quality.
  - verify: `EJ-L5-1` present exactly once in `eric_jordan_room.md`.
  - *Blocker alternate:* if the room entry already exists, keep it and reference it instead of duplicating.

### Sub-Phase 1.2 — Parallel External Research `[EG-1/EG-5]`
- **STEP-5.1.2:** Research the cold-start timeout, the backup `0xC0000142`, and the keyword-only mismatch in parallel, then record findings in `research_findings.md`.
  - verify: every finding names a command or file:line it rests on.
  - *Blocker alternate:* if a hypothesis cannot be tested, mark it `NOTRUN` instead of asserting it.

### Sub-Phase 2.1 — End-Goal-First Structural Blueprint `[EG-1..EG-8]`
- **STEP-5.2.1:** Map each of `EG-1..EG-8` to at least one live acceptance test (section 0) before writing any code.
  - verify: every `EG-#` row has a non-empty executable test.
  - *Blocker alternate:* if a goal has no test yet, create the test as the deliverable.

### Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening `[EG-5/EG-8]`
- **STEP-5.2.2:** Invert each assumption in section 1 and check the failure mode is either covered by a test or honestly recorded.
  - verify: no assumption row lacks an empirical check.
  - *Blocker alternate:* if an edge case is unfixable now, log it as an open loop with its proof.

### Sub-Phase 3.1 — Cold-Start Reliability `[EG-3/EG-5]`
- **STEP-5.3.1:** Raise the HTTP RPC timeout to `60s` and add the idempotent cold-wake warm-up with one bounded retry.
  - verify: `--bharat-proof` completes after Core idle-exit without a timeout crash.
  - *Blocker alternate:* if the wake still exceeds `60s`, record the exact latency and fail honestly instead of retrying forever.

### Sub-Phase 3.2 — Embedding & Canonical Box Truth `[EG-5]`
- **STEP-5.3.2:** Drain the local embedding backlog so `transcripts without embeddings = 0`; attempt pending Topic Boxes via the normal drain only; record the canonical box SQL `(total, boxed, unboxed_ids)`.
  - verify: `archive_status` reports `without embeddings: 0`; canonical counts in every doc.
  - *Blocker alternate:* quota `429` -> record `boxed/total` exactly; never claim `100%`.

### Sub-Phase 3.3 — Header Freshness `[EG-8]`
- **STEP-5.3.3:** Add the header-freshness gate and sync every work-area header to Loop 5 / `ACTIVE_PLAN` v6.
  - verify: `header_freshness` PASS with `stale_headers=[]`.
  - *Blocker alternate:* if a doc keeps history in its header, move history to the body before replacing the header.

### Sub-Phase 3.4 — Backup Reliability `[EG-4]`
- **STEP-5.3.4:** Add restart-on-failure to `\TweetIntelDailyBackup`, re-run it, and verify the fresh backup.
  - verify: `LastTaskResult=0` and a new `2026-12-22` `.sqlite` with `quick_check=ok`.
  - *Blocker alternate:* if the failure reproduces, capture stderr from `daily_backup.log` and fix the wrapper invocation.

### Sub-Phase 3.5 — Unified Archive Truth & Helium Ban `[EG-1/EG-6]`
- **STEP-5.3.5:** Copy the exact `ArchiveStatus()` predicates into `--bharat-proof` (tweets `57`, transcripts `0`), assert the bridge budget strictly (`< 10 MiB`), and add `bp6_helium_ban_check`.
  - verify: `keyword_only_tweets=57` in the proof detail matches `archive_status`; `active_helium_assignments=0`.
  - *Blocker alternate:* if the numbers differ, the Go predicate wins and the script is corrected.

### Sub-Phase 4.1 — Independent Verification `[EG-5]`
- **STEP-5.4.1:** Run all suites and the proof twice consecutively.
  - verify: `go vet 0`, `go test` all PASS, Vitest and Python PASS, 2 consecutive `--bharat-proof` exits `0`.
  - *Blocker alternate:* a flaky proof is a real defect - fix the root cause, never the assertion.

### Sub-Phase 4.2 — 3-Auditor Gate `[EG-5/EG-8]`
- **STEP-5.4.2:** Hand the final state to the 3 external auditors (Area E; B/C/F/G/H; A/X-BM/D/I/J) and archive their scorecards in `external_audit.md` + `audit_log.md`.
  - verify: every auditor scorecard recorded with its findings.
  - *Blocker alternate:* a missing auditor is recorded `NOTRUN`, never invented.

## 3. Pruned / Replaced Low-Reward Steps

- **Pruned:** calling the blind Topic-Box wipe endpoint without payload (destroyed 368 boxes in Loop 3 - banned).
- **Pruned:** direct multi-attach probes to the Brave debugging endpoint (consent storms); the `:9333` `cdp-share` relay is used instead.
- **Pruned:** re-running the 75-video InnerTube description sweep (Loop 2 proved all empty upstream).
- **Pruned:** deep-research / dataset tooling for proofs (slow, billed, unnecessary).
- **Replaced:** ad-hoc RAM sampling -> the 36-call peak proof inside `--bharat-proof`.
- **Replaced:** unverified `100%` box claims -> the canonical SQL `(total, boxed, unboxed_ids)`.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria

# Tweet Intelligence — v6

| Deliverable | Proof |
|---|---|
| `ACTIVE_PLAN.md` v6 schema | `active_plan_schema` PASS |
| Cold-start reliability | proof completes after idle-exit |
| Transcript embeddings complete | `transcripts_without_embeddings=0` |
| Canonical box truth | `(total, boxed, unboxed_ids)` in every doc |
| Header freshness | `header_freshness` PASS |
| Backup reliability | `LastTaskResult=0` |
| Helium ban | `active_helium_assignments=0` |
| Unified keyword-only count | `57` in proof, `archive_status`, docs |
| Weekly minutes saved | `>= 45` computed |
| Clean release | empty `git status`, pushed `HEAD` |

**Hard Pass Criteria:**
1. `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` exits `0` twice in a row.
2. `go vet ./...` = `0`; `go test -count=1 ./...` all packages PASS; `0 net/http` / `0 crypto/*` in `ti-mcp.exe`.
3. `\TweetIntelDailyBackup LastTaskResult=0` **and** a fresh verified `2026-12-22` backup `.sqlite` with `PRAGMA quick_check=ok`.
4. `npx vitest run` and `python -m unittest discover -s tests` are 100% PASS.
5. Docs within caps (`ACTIVE_PLAN` `<= 25,000 B`, PI `<= 35,000 B`, notes `<= 15,000 B`), CRLF `bare_LF=0`, `0` HTML comments on living docs, `git status --short` EMPTY after push.
