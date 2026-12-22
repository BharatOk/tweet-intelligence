# ACTIVE_PLAN — v7

## 0. End-Goal Traceability Matrix & Loop Delta Ledger

| ID | End-Goal | Executable live acceptance test |
|---|---|---|
| `EG-1` | **Agent GTM Intelligence Layer:** agents answer real GTM questions from the archive with cited, budgeted evidence across X, YouTube, LinkedIn, bookmarks and Vision media. Non-watchlist items without embeddings (`57` tweets, `4` articles) are explicit **keyword-only scope**, never claimed as semantic coverage. | `--bharat-proof` 5-workflow state machines with rubric `>= 90`; `archive_status`, the proof and every doc report the identical `keyword_only_tweets=57`. |
| `EG-2` | **Signal-Pure Capture:** only notifications-ON watchlist accounts (plus bookmarks, LinkedIn experts, YouTube channels) are stored; ads/stories rejected; cloud/local watchlist `1:1`. | `watchlist` equals `config/x_watchlist.json` and the cloud feed; `34/34` handles fresh or confirmed-quiet. |
| `EG-3` | **Invisible 8 GB Footprint:** Core `0.0 MiB` idle, MCP `< 24 MiB` peak, bridge inside the `D-110` budget (`< 10 MiB`) with `HWND=0`, no visible windows. | `bp1_core_idle` (`running_count=0`, `bridge_hwnd=0`, `bridge_ws_mib < 10.0`) + 36-call stdio RAM proof. |
| `EG-4` | **Honest Ops / Backups / UI:** verified backups, rehearsable restore, truthful statuses, dashboard free of console errors. | `bp4_backup_rehearsal` + `\TweetIntelDailyBackup LastTaskResult=0` + Edge smoke `8/8`. |
| `EG-5` | **Empirical Truth & Relentless Audit Loop:** every claim carries a command output; gaps stay `FAIL`/`NOTRUN` until proven; two consecutive `>= 99/100` rounds. | Every previous-loop `FAIL` is superseded in this Delta Ledger (`bp3_fail_continuity` + mutation tests). |
| `EG-6` | **Full Autonomy ("Bharat Is Asleep") + `D-138` Helium Ban:** nothing needs him to watch or click; Helium never used for execution, reasoning or auditing unless he explicitly says so. | Every sub-phase has an *Asleep acceptance* line; `bp6_helium_ban_check` (`0` active assignments, repo + live config). |
| `EG-7` | **10x Every Facet / 30-40x UX Delta:** each workflow replaces a manual session; minutes saved are derived from live timings. | `bp7_weekly_minutes_saved` with the live 5-workflow benchmark derivation (`>= 45`). |
| `EG-8` | **Zero-Drift Living Context Doc Ownership & Victory Ritual:** docs mirror live reality; a loop closes only after parity, hygiene and push. | `--check-docs` (6 docs + schema + header freshness + comment ledger) and an empty `git status` after push. |
| `EG-9` | **Parallel Orchestration:** several agents/auditors may work at once without colliding on Core, the DB, or the proof harness. | Cross-process proof lock: concurrent `--bharat-proof` runs serialize (second waits, never corrupts); sequential auditor dispatch. |
| `EG-10` | **No-Fake-Blockers:** nothing is declared blocked while a real path exists; "legacy", "external" or "quota" is only a blocker with its exact error recorded. | Each blocked item lists its exact error and the attempted path; any unblocked item is retried, not re-labelled. |

**P0–P3 Severity-to-Score Rubric**

| Severity | Meaning | Typical score impact |
|---|---|---|
| `P0` | Data loss, secrets leaked, or the product cannot run. | Hard fail (release blocked). |
| `P1` | A core goal is broken or a lie ships (false PASS, fabricated data). | One or more areas below `9.0`. |
| `P2` | A real capability or proof is unreliable (flaky gate, timeout, wrong count). | Caps an area at `~9.4`. |
| `P3` | Doc drift, stale header, cosmetic mismatch with no behavior change. | Caps an area at `~9.7`. |

**5 Observable "Holy F*ck" Moments**
1. An agent asks a GTM question over MCP and gets a cited, budgeted answer in under a second.
2. The dashboard opens on `:3011`, every route renders, and not one console error appears - even with Core asleep.
3. Two consecutive full proofs are green on a machine that is busy doing real work (scheduled syncs keep running).
4. A cold wake after Core slept costs about half a second, and the bridge footprint stays inside its budget.
5. `weekly_minutes_saved` is computed from live timings, not asserted.

**Closed Truth Ledger**
- **Locked & Deliverable Areas:** `Locked-1` (Intent & End-Goal Fidelity), `Locked-2` (Empirical Honesty & No-Fabrication), and all 11 Deliverable Areas: `A`, `X-BM`, `B`, `C`, `D`, `E`, `F`, `G`, `H`, `I`, `J`.
- `75` YouTube videos are upstream-empty (description genuinely absent on YouTube) - probed, closed.
- `57` non-watchlist tweets and `4` non-watchlist articles are keyword-only (no embeddings) - explicit, closed scope.
- `2` `>=13m` Topic Boxes are pending LLM `429` quota (`3ELTgwA1VX0`, `Ghu6Od2nCuA`) - recorded `344/346`, never `100%`.
- `5` watchlist handles are quiet with `0` feed errors - confirmed-quiet, not failures.
- `watchlist_unembedded=0`, `transcripts without embeddings=0`.

**Delta Ledger (v6 -> v7):**
- `DL-7.1` (`L5-A1`/`L5-A3`, `R-6`, `Sub-Phase 3.1`): serialize proofs with a cross-process lock, add `--repeat N` with idle orchestration, attribute busy cores (`attributed_busy` vs `unattributed_leak`) + `bp3_busy_window_mutation`.
- `DL-7.2` (`L5-A1`, `Sub-Phase 3.1`): one bounded `TimeoutError` retry (`2 s` backoff) in `HTTPClient.rpc`; `StdioClient.rpc` default `60 s`.
- `DL-7.3` (`L5-A2`/`L5-A3`, `Sub-Phase 3.2`): live UX benchmark (`bp7_real_session_telemetry`, observed session data) and a mechanical SQLite-vs-doc parity gate.
- `DL-7.4` (`L5-A3`, `Sub-Phase 3.3`): live-config Helium scan (`AGENTS.md`, `config.json`, `.env` **key names only**).
- `DL-7.5` (`EJ-L6-1`, `Sub-Phase 3.4`): fix the 4 doc drift lines (`J:6` FTS `32`, `PI:197` `923/843/845`, notes Next steps, `audit_log` comment literal).

## 1. Load-Bearing Assumptions & Inversion Register

| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| Consecutive proofs collide on Core | Flaky `bp1_core_idle` (auditor 3 saw `58/59`) | Two back-to-back runs under the lock | If missed: concurrency bug, P2 |
| Core idle-exits after `60 s` | Proofs wait forever | Process-count poll after warm-up | If missed: idle config wrong |
| Scheduled tasks keep Core busy in bursts | Idle gate flakes | `attributed_busy` vs `unattributed_leak` | If missed: gate lies, P2 |
| A `60 s` client timeout covers a cold wake under load | Run 1 crash (auditor 1) | Timed `initialize` after idle-exit | If missed: raise budget, P2 |
| Retrying an idempotent timeout is safe | Duplicate writes | Retry only `tools/call` reads with logged attempt | If missed: never retry, P1 |
| The telemetry files hold real sessions | Minutes-saved is synthetic | Parse `mcp_telemetry*.json`, `p95 < 2500` | If missed: derive from live run |
| Every watchlist handle is fresh or quiet | Silent capture gaps | Per-handle newest `posted_ts` + feed errors | If missed: capture is P1 |
| Helium is absent from repo and live config | D-138 violated | Scan non-md files + `AGENTS.md`/`config.json`/`.env` key names | If missed: routing is P1 |
| SQLite is the single doc source of truth | Docs drift (4 lines found) | Mechanical parity: `linkedin_media_fts`, LI posts/media, bookmarks, yt videos, canonical box | If missed: doc gate is P3 |
| The canonical box query is exact | `100%` lie | `(total, boxed, unboxed_ids)` vs docs | If missed: never claim `100%` |
| Backups are restorable | Restore rehearsal fails | `quick_check` + per-table counts | If missed: backup is P1 |
| Binaries rebuild reproducibly | Unknown code ships | `vcs.modified=false` per binary | If missed: rebuild first |
| `ti-mcp` stays under `24 MiB` | Laptop duty cycle regresses | 36-call peak WS/Private | If missed: memory is P1 |
| The bridge stays inside its budget | 8 GB plan regresses | Live WS + `HWND` assertion | If missed: bridge is P1 |
| The dashboard API is same-origin | Overview hits asleep Core | Route smoke: all API origins `:3011` | If missed: base URL bug |
| The cloud feed equals local watchlist | Capture drift | `34/34` both sides | If missed: reconcile first |

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)

### Sub-Phase 1.1 — Tweet Intelligence & 24-Hour Expert Room `[EG-1]`
- **STEP-6.1.1:** Consult `eric_jordan_room.md` and record `EJ-L6-1` with a `Sources Checked` table (`thread:2120268768215511283`, `linkedin:7538709565908066306`, `archive_status`).
  - verify: `EJ-L6-1` present exactly once.
  - *Asleep acceptance:* no human input needed; the room is read from disk.
  - *Blocker alternate:* if an entry exists, reference it instead of duplicating.

### Sub-Phase 1.2 — Parallel External Research `[EG-5/EG-9]`
- **STEP-6.1.2:** Investigate the idle-vs-proof race and the 4 doc drift lines; record `R-6` in `research_findings.md`.
  - verify: every finding cites a file:line or a command output.
  - *Asleep acceptance:* research runs unobserved.
  - *Blocker alternate:* untestable hypotheses are marked `NOTRUN`.

### Sub-Phase 2.1 — End-Goal-First Structural Blueprint `[EG-1..EG-10]`
- **STEP-6.2.1:** Map each `EG-#` to a live acceptance test before code changes.
  - verify: every row in section 0 has a non-empty test.
  - *Asleep acceptance:* the map is self-contained in the plan.
  - *Blocker alternate:* a goal without a test becomes the test deliverable.

### Sub-Phase 2.2 — Anti-Surface-Level & Edge-Case Hardening `[EG-5/EG-10]`
- **STEP-6.2.2:** Invert each assumption in section 1; ensure each failure mode is tested or honestly recorded as a real blocker with its exact error.
  - verify: no assumption row lacks an empirical check.
  - *Asleep acceptance:* inversion needs no operator.
  - *Blocker alternate:* unfixable edge cases are logged with proof, never re-labelled.

### Sub-Phase 3.1 — Proof Concurrency & Cold-Start `[EG-3/EG-5/EG-9]`
- **STEP-6.3.1:** Cross-process file lock around `--bharat-proof` (PID + stale cleanup); `--repeat N` waits for idle exit between runs; busy attribution in `bp1_core_idle`; `bp3_busy_window_mutation`; 1 bounded HTTP retry; stdio timeout `60 s`.
  - verify: two sequential runs both exit `0`; mutation flags an injected busy core.
  - *Asleep acceptance:* runs unattended under the lock.
  - *Blocker alternate:* if the lock cannot be created, wait and retry once, then fail loudly.

### Sub-Phase 3.2 — Observed Telemetry & Live Benchmark `[EG-7]`
- **STEP-6.3.2:** `bp7_real_session_telemetry` parses the per-process telemetry files (`calls`, `by_tool`, `p95 < 2500`) and `bp7_weekly_minutes_saved` publishes the live 5-workflow manual-vs-MCP derivation.
  - verify: both checks PASS with the derived table.
  - *Asleep acceptance:* reads files only.
  - *Blocker alternate:* if a file is absent, compute p95 from this run's recorded latencies.

### Sub-Phase 3.3 — Watchlist Freshness & Live Helium Gate `[EG-2/EG-6]`
- **STEP-6.3.3:** `bp2_watchlist_freshness` (34 handles, per-handle evidence, `29` active + `5` quiet, closed terminal scope) and the live-config Helium scan (key names only, never values).
  - verify: freshness detail lists every handle class; Helium `0` active.
  - *Asleep acceptance:* no prompts; secrets are never read.
  - *Blocker alternate:* a handle with no data and a feed error is a P1, not "quiet".

### Sub-Phase 3.4 — Doc Nits & Mechanical Parity `[EG-8]`
- **STEP-6.3.4:** Fix `J:6` (`32` FTS), `PI:197` (`923/843/845`), notes Next steps; extend `--check-docs` with SQLite parity (`linkedin_media_fts`, LI posts/media, bookmarks, yt videos, canonical box), the PI `921`-vs-`923` contradiction check, and `audit_log_comments == 0`.
  - verify: `parity_sqlite` and `audit_log_comments` PASS.
  - *Asleep acceptance:* mechanical.
  - *Blocker alternate:* if a doc hides history, move it to the body instead of deleting.

### Sub-Phase 3.5 — Release Hygiene `[EG-4/EG-8]`
- **STEP-6.3.5:** Verify caps/CRLF on living docs, run the suites, commit, rebuild only if Go changed, restart the bridge, push.
  - verify: caps, `bare_LF=0`, `w/mixed=0`, empty `git status`.
  - *Asleep acceptance:* windowless tasks only.
  - *Blocker alternate:* if the bridge fails to restart, roll back the binary commit and report.

### Sub-Phase 4.1 — Independent Verification `[EG-5]`
- **STEP-6.4.1:** Run all suites plus the proof twice consecutively.
  - verify: `go vet 0`, Go all PASS, Vitest `41/41`, Python `58+/58+`, 2x proof exit `0`.
  - *Asleep acceptance:* the lock makes the runs safe unattended.
  - *Blocker alternate:* a flaky proof is a real defect - fix the cause, never the assertion.

### Sub-Phase 4.2 — 3-Auditor Gate `[EG-5/EG-9]`
- **STEP-6.4.2:** Dispatch the 3 external auditors (Area E; B/C/F/G/H; A/X-BM/D/I/J) and archive their scorecards.
  - verify: each scorecard recorded with its findings.
  - *Asleep acceptance:* auditors run asynchronously; no operator needed.
  - *Blocker alternate:* a missing auditor is `NOTRUN`, never invented.

**Sequential 3-Auditor Stage 5 Dispatch:** auditors are dispatched one at a time (never concurrently) so two `--bharat-proof` runs can never collide on `ti-core.exe`; each gets its own T3 Code thread (`D-137`) and its scorecard is appended before the next starts.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)

- **Pruned:** concurrent auditor dispatch (collides on Core; sequential is mandated).
- **Pruned:** synthetic minutes-saved (replaced by the live timed derivation).
- **Pruned:** direct multi-attach probes to the Brave debugging endpoint (consent storms); the `:9333` `cdp-share` relay is the browser-control path.
- **Pruned:** the blind Topic-Box wipe endpoint (destroyed 368 boxes in Loop 3 - banned).
- **Replaced:** point-in-time RAM claims -> steady-state ranges + the 36-call peak proof.
- **Replaced:** free-text doc claims -> mechanical SQLite parity needles.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria

# Tweet Intelligence — v7

**Live 5-workflow timed benchmark** (snapshot from the last green proof; the gate recomputes every run):

| Workflow | HTTP ms | stdio ms | est tokens | rubric |
|---|---:|---:|---:|---:|
| `deliverability_diagnostic` | 238 | 476 | 4,016 | 100 |
| `expert_comparison` | 327 | 311 | 2,416 | 100 |
| `campaign_hook_playbook` | 60 | 64 | 1,559 | 100 |
| `cross_source_provenance` | 143 | 235 | 2,660 | 100 |
| `zero_hit_honesty` | 136 | 214 | 1,022 | 100 |

`weekly_minutes_saved = 250.0` (manual baseline `25` min per question x `2` runs/week x 5 workflows; derived from live workflow seconds).

| Deliverable | Proof |
|---|---|
| `ACTIVE_PLAN.md` v7 schema | schema gate PASS |
| Cross-process proof lock + `--repeat` | 2 consecutive green runs |
| Busy attribution + mutation | `attributed_busy` / `unattributed_leak` |
| Observed session telemetry | `bp7_real_session_telemetry` |
| Watchlist freshness | `bp2_watchlist_freshness` |
| Live Helium gate | `0` active assignments |
| SQLite doc parity | `parity_sqlite`, `audit_log_comments == 0` |
| Clean release | empty `git status`, pushed `HEAD` |

**Hard Pass Criteria:**
1. `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` exits `0` twice in a row.
2. `go vet ./...` = `0`; `go test -count=1 ./...` all PASS; `0 net/http` / `0 crypto/*` in `ti-mcp.exe`.
3. `npx vitest run` (`41/41`, `326/326`) and `python -m unittest discover -s tests` are 100% PASS.
4. Binaries `vcs.modified=false` (or unchanged when no Go source changed); bridge `HWND=0`.
5. Docs within caps (`ACTIVE_PLAN` `<= 25,000 B`, PI `<= 35,000 B`, notes `<= 15,000 B`), CRLF `bare_LF=0`, `git status --short` EMPTY after push.
