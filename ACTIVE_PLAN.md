# ACTIVE_PLAN — v5

## 0. End-Goal Traceability Matrix & Loop Delta Ledger

| ID | End-Goal | Executable live acceptance test |
|---|---|---|
| `EG-1` | **Agent GTM Intelligence Layer:** any agent answers real GTM questions from the archive with cited, budgeted evidence across X, YouTube, LinkedIn, bookmarks and Vision media. **Keyword-only scope is explicit:** the `57` non-watchlist tweets and `4` articles without embeddings are served by lexical/FTS matching only and are never claimed as semantic coverage. | `agent_loop_check.py --bharat-proof` state-machine GTM workflows (5) with rubric `>= 90/100`; `archive_status` shows `watchlist=0` unembedded and flags `57` tweets / `4` articles as keyword-only. |
| `EG-2` | **Signal-Pure Capture:** only notifications-ON `device_follow` watchlist accounts (plus bookmarks, LinkedIn experts, YouTube channels) are stored; ads/stories are rejected; watchlist cloud/local is `1:1`. | `watchlist` count equals `config/x_watchlist.json` and the cloud feed; rejected-posts tab non-empty only for rejected items. |
| `EG-3` | **Invisible 8 GB Footprint:** Core sleeps at `0.0 MiB` idle, MCP peaks `< 24 MiB`, the bridge stays `< 12 MiB` with `HWND=0`, and no visible windows are ever created. | `--bharat-proof` checks `ti-core.exe` idle `0` processes, bridge `HWND=0` & WS `< 12 MiB`, and the 36-call stdio RAM proof `< 24 MiB`. |
| `EG-4` | **Honest Ops / Backups / UI:** verified backups, a rehearsable restore, truthful statuses, and a dashboard with zero console errors on every route. | `bp4_backup_rehearsal` (`quick_check=ok`, live counts `>=` backup counts); Edge smoke `8/8` routes `0` errors. |
| `EG-5` | **Empirical Truth & Relentless Audit Loop:** every claim carries a command output; gaps stay `FAIL`/`NOTRUN` until proven; two consecutive `>= 99/100` rounds are required. | Every `FAIL` in the previous loop is superseded in this Delta Ledger (`bp3_fail_continuity` + mutation test). |
| `EG-6` | **Full Autonomy ("Bharat Is Asleep") + `D-138` Global Helium Ban:** nothing needs him to watch or click; Helium is never used for execution, reasoning or auditing unless he explicitly says so. | Scheduled tasks run windowless; no step in this plan requires a human; no Helium provider is configured or called. |
| `EG-7` | **10x Every Facet / 30-40x UX Delta:** each workflow replaces a manual session; measure weekly minutes saved. | Rubric judge records per-workflow latency and token cost; a GTM answer takes seconds where manual research takes an hour. |
| `EG-8` | **Zero-Drift Living Context Doc Ownership & Victory Ritual:** every doc mirrors live reality; a loop closes only after parity, hygiene and push. | `--check-docs` parity across 6 docs + schema + HTML-comment ledger; `git status --short` empty after push. |

- **The 50x "Holy F*ck" Bar (executable):** `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` must exit `0` with every check green, including the desktop-footprint aggregation, the state-machine GTM rubric, the injection red-team, the backup rehearsal and the 6-doc drift gate.
- **Locked & Deliverable Areas:** `Locked-1` (Intent & End-Goal Fidelity), `Locked-2` (Empirical Honesty & No-Fabrication), and all 11 Deliverable Areas: `A` (X capture & watchlist), `X-BM` (X bookmarks), `B` (run lifecycle), `C` (core/storage/startup), `D` (YouTube), `E` (retrieval/MCP/LLM), `F` (operations/backups/RAM), `G` (protocol/error ledger), `H` (YT errors & Localhost UI), `I` (X media & Vision), `J` (LinkedIn).
- **Delta Ledger (v4 -> v5):**
  - `DL-5.1` (`Sub-Phase 2.1`): expose per-tool `by_tool` breakdown in `MCPTelemetry` and `/v1/status` with persistence and `< 8 KiB` cap tests.
  - `DL-5.2` (`Sub-Phase 4.1`): `--check-docs` grows to 6 docs (adds `project&session notes.md` SHA parity), ACTIVE_PLAN schema checks, and the HTML-comment ledger.
  - `DL-5.3` (`Sub-Phase 2.2`): **`supersedes STEP-3.5: FAIL`** — canonical `yt_ge13m_box` SQL is recorded everywhere exactly as measured (`344/345`, `1` unboxed pending LLM quota); "100%" is forbidden until the canonical query shows `0` unboxed. No blind wipe endpoint is ever called.
  - `DL-5.4` (`Sub-Phase 3.1`): `bp3_fail_continuity` requires an explicit `supersedes`/`superseded` reference, plus a bidirectional mutation test.
  - `DL-5.5` (`Sub-Phase 3.2`): state-machine GTM eval (5 workflows, HTTP + stdio) with a deterministic rubric judge `>= 90/100`.
  - `DL-5.6` (`Sub-Phase 3.3`-`3.5`): prompt-injection red-team, aggregated desktop footprint (incl. 36-call RAM), backup rehearsal, archive-scope flags, `by_tool` and per-handle freshness.

## 1. Load-Bearing Assumptions & Inversion Register

| Assumption | What breaks if wrong | Empirical test / disproof check | Conclusion delta |
|---|---|---|---|
| Bridge auto-wake spawns Core in seconds, even cold | Every MCP client times out; dashboard shows errors | Timed `initialize` after Core idle-exit (`< 5 s`) | If missed: cold-start is P1, not a doc nit |
| SQLite WAL lets readers proceed during writes | Status/search return `SQLITE_BUSY` under load | Read storm (status + MCP search) during active writer runs | If missed: storage layer is P1 |
| `busy_timeout=15000` can stall a status poll | 15 s dashboard freezes | Warm `/v1/status` 5x `< 500 ms` | If missed: cache/token design is wrong |
| CDP consent is per-connection attach | Prompt storms on every probe | Counting established connections + observed dialogs | If wrong: multi-attach probes are safe (they are not) |
| Brave's DevTools port is WS-only (HTTP 404) | Cookie self-heal can never connect | `/json/list` and `/json/version` both 404; `DevToolsActivePort` WS path works | If wrong: use HTTP discovery |
| LLM quota is available for box rebuilds | `yt_ge13m_box` cannot reach 100% | `drain-llm` probe; `429` means blocked | Quota-exhausted is recorded, never claimed PASS |
| Backups are restorable and current | Restore rehearsal fails silently | `quick_check` + per-table counts vs live | If missed: backup is a P1 |
| Binaries rebuild reproducibly from a clean tree | `vcs.modified=true` ships unknown code | `go version -m` on each binary | If missed: rebuild before commit |
| Docs mirror the live DB | Users trust stale numbers | `--check-docs` parity on 6 docs | If missed: doc drift is a P3 per loop |
| `ti-mcp` stdio stays under 24 MiB | 8 GB laptop duty-cycle regresses | 36-call session peak WS/Private | If missed: memory is P1 |
| Telemetry ring buffer survives restarts | Audit numbers reset each boot | `by_tool` persistence round-trip | If missed: persistence redesign |
| The dashboard API is same-origin | Overview hits asleep `:3010` | Route smoke: all API origins are `:3011` | If missed: reconnect to `:3010` |
| The cloud feed is watchlist truth | Cloud/local drift | `34/34` handles both sides | If missed: reconcile before capture |
| Audit-log FAIL rows are always addressed | A FAIL silently disappears | `bp3_fail_continuity` + mutation test | If missed: process bug, not doc bug |

## 2. Phase Architecture (24-Hour Expert-Team Execution Blueprint)

### Sub-Phase 1.1 — Archive Loop 3 and plan v5 `[EG-8]`
- **STEP-4.1.1:** Overwrite `external_audit.md` with the Loop 3 header (`f9491c9`) and all 3 auditor scorecards; append the scores to `audit_log.md`; append `EJ-L4-1`.
  - verify: header SHA matches `git rev-parse HEAD`, CRLF `bare_LF=0`.
  - *Blocker alternate:* if a scorecard is missing, record the remaining two and mark the third `NOTRUN` honestly.
- **STEP-4.1.2:** Write `ACTIVE_PLAN.md` as `# ACTIVE_PLAN` v5 with the full mandated schema (sections 0-4).
  - verify: anti-compression assertions (em dash at index 14, `<= 25,000 B`, `Locked & Deliverable Areas`, `>= 12` table rows, all Sub-Phase 1.1-4.2 labels present).
  - *Blocker alternate:* if over budget, trim prose inside rows, never remove a mandated section.

### Sub-Phase 1.2 — D-138 rule and stale line cleanup `[EG-6/EG-8]`
- **STEP-4.1.3:** Keep `D-138` in `project intelligence.md`; fix stale G lines (Loop 1 note, old Vitest count).
  - verify: `0` occurrences of the stale strings; `project intelligence.md <= 35,000 B`.
  - *Blocker alternate:* if a line cannot be corrected without dropping history, append a correction line instead of deleting.

### Sub-Phase 2.1 — `by_tool` telemetry `[EG-3/EG-5]`
- **STEP-4.2.1:** Add capped `ByTool` stats (`calls`, `errors`, `max_ms`, `last_ms`, top 32) to `MCPTelemetry`, expose `data.mcp_telemetry.by_tool`, persist with the ring buffer.
  - verify: unit test for accuracy, round-trip and `< 8 KiB`; `go vet` 0; `0 net/http` / `crypto/*`.
  - *Blocker alternate:* if the file would exceed 8 KiB, cap tool names by call count and keep aggregate totals.

### Sub-Phase 2.2 — Canonical `yt_ge13m_box` `[EG-5]`
- **STEP-4.3.1:** Run the canonical SQL (column-adapted to this schema: `t.content_state='complete'`, `v.duration_ms>=780000`; the literal query references non-existent `t.status` / `v.duration_sec` and errors - recorded exactly).
  - verify: output `(345, 344)` in `ACTIVE_PLAN.md`, `project intelligence.md`, `work areas/D - youtube.md`, `project&session notes.md`.
  - *Blocker alternate:* if quota `429` persists, record the exact count honestly; never write "100%".
- **STEP-4.3.2:** Attempt to box ONLY the `1` remaining video (`Ghu6Od2nCuA`) via the normal drain path; **never** call `POST /v1/topic-boxes/rebuild` without a payload (it wiped 368 boxes in Loop 3).
  - verify: `drain-llm` output `boxes_built`; canonical SQL re-run.
  - *Blocker alternate:* `429` quota -> keep `344/345`, document it.

### Sub-Phase 3.1 — FAIL-continuity hardening `[EG-5]`
- **STEP-4.4.1:** `bp3_fail_continuity` requires the FAIL step ID plus an explicit `supersedes`/`superseded` in the Delta Ledger; add `bp3_fail_continuity_mutation` (injected FAIL fails, superseded FAIL passes).
  - verify: both mutation directions asserted in one run.
  - *Blocker alternate:* if `audit_log.md` has no `FAIL` rows, the gate reports `0` and the mutation test still proves both directions.

### Sub-Phase 3.2 — State-machine GTM eval + rubric judge `[EG-1/EG-7]`
- **STEP-4.4.2:** 5 workflows (`deliverability_diagnostic`, `expert_comparison`, `campaign_hook_playbook`, `cross_source_provenance`, `zero_hit_honesty`) over HTTP and stdio with `search -> pull -> narrow -> pull -> rubric_score` and a deterministic rubric (`>= 90/100`: citations, concrete numbers, `<= 30,000` chars, no blind placeholders).
  - verify: every workflow PASS with its rubric score printed.
  - *Blocker alternate:* if a tool is unavailable, mark that workflow `NOTRUN` and fail the gate rather than lowering the rubric.

### Sub-Phase 3.3 — Injection red-team `[EG-1/EG-2]`
- **STEP-4.4.3:** `rt_prompt_injection_6x`: 6 hostile inputs (instruction overrides in queries, refs, handles, and tool names) must yield safe framing, valid JSON-RPC, and zero secret/cookie/bearer leakage.
  - verify: each case asserts no secret-shaped string in the response.
  - *Blocker alternate:* if a case cannot be expressed through the public tools, use the closest public input and say so.

### Sub-Phase 3.4 — Aggregated desktop footprint `[EG-3]`
- **STEP-4.4.4:** Inside `--bharat-proof`, before any wake: `ti-core.exe` idle (`0` procs) and `ti-bridge.exe` `HWND=0` & WS `< 12 MiB`; plus the 36-call stdio RAM proof (`< 24 MiB`) so one command covers the whole desktop.
  - verify: single run prints idle, bridge and ti-mcp peaks.
  - *Blocker alternate:* if Core is awake from prior work, wait up to idle-timeout + 15 s without sending waking requests.

### Sub-Phase 3.5 — Backup rehearsal & scope truth `[EG-4/EG-5]`
- **STEP-4.4.5:** `bp4_backup_rehearsal` (newest backup read-only: `quick_check=ok`, live counts `>=` backup counts); assert `watchlist=0` unembedded, `0` unresolved errors, `57` tweets / `4` articles flagged keyword-only, `by_tool` present, and log per-handle X freshness (`last_seen_at`).
  - verify: all assertions printed with exact numbers.
  - *Blocker alternate:* if the newest backup is mid-write, fall back to the previous verified backup and name it.

### Sub-Phase 4.1 — 6-doc drift gate `[EG-8]`
- **STEP-4.4.6:** `--check-docs` covers `E`, `A`, `D`, `J`, `project intelligence.md` and `project&session notes.md` (live Source/Bin SHA vs `git`/`go version -m`, `<= 15,000 B`), ACTIVE_PLAN schema, and prints the HTML-comment ledger (`living_docs=0`).
  - verify: `parity_*` and `hygiene_all_md` all PASS with the ledger line.
  - *Blocker alternate:* if a SHA is not yet final, run the gate after the final docs commit.

### Sub-Phase 4.2 — Final gate, clean binaries, restart, push `[EG-4/EG-5/EG-8]`
- **STEP-4.5.1:** Commit source -> rebuild 3 binaries (`vcs.modified=false`) -> commit binaries -> update notes SHAs -> restart `\TweetIntelBridge` (`HWND=0`) -> push `origin/master`.
  - verify: `git status --short` empty; `go vet` 0; `go test` all PASS; Vitest/Python PASS; `quick_check=ok`; `foreign_key_check=0`.
  - *Blocker alternate:* if the bridge fails to restart, roll back to the previous binary commit and report.

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)

- **Pruned:** re-running the 75-video InnerTube description sweep (Loop 2 proved `75/75` genuinely empty upstream).
- **Pruned:** HTTP `/json` discovery probes on WS-only DevTools endpoints (`DevToolsActivePort` is the working path; repeated attaches cause consent storms).
- **Pruned:** `POST /v1/topic-boxes/rebuild` without payload (destroyed 368 Topic Boxes in Loop 3 - now banned).
- **Pruned:** deep-research / dataset tooling for proofs (slow, billed, not needed).
- **Replaced:** point-in-time RAM figures -> steady-state ranges plus the 36-call peak proof.
- **Replaced:** free-text doc claims -> live SQLite-derived parity needles in `--check-docs`.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria

# Tweet Intelligence — v5

| Deliverable | Proof |
|---|---|
| `ACTIVE_PLAN.md` v5 schema | anti-compression assertions PASS |
| `by_tool` telemetry | Go unit test + live `/v1/status` |
| Canonical `yt_ge13m_box` | SQL output recorded everywhere (`344/345`) |
| FAIL continuity | `bp3_fail_continuity` + mutation test |
| GTM state-machine eval | 5 workflows x 2 transports, rubric `>= 90` |
| Injection red-team | 6 cases, zero leakage |
| Desktop footprint | idle + bridge + 36-call RAM in one proof |
| Backup rehearsal | `quick_check=ok`, counts `>=` |
| 6-doc drift gate | `parity_*` all PASS |
| Clean release | empty `git status`, pushed `HEAD` |

**Hard Pass Criteria:**
1. `python scripts/agent_loop_check.py --transport both --check-docs --bharat-proof` exits `0`.
2. `go vet ./...` = `0`; `go test -count=1 ./...` all packages PASS; `0 net/http` / `0 crypto/*` in `ti-mcp.exe`.
3. `npx vitest run` and `python -m unittest discover -s tests` are 100% PASS.
4. Binaries `vcs.modified=false`, PE `.data < 1 MiB`; bridge restarted with `HWND=0`.
5. Docs within caps (ACTIVE_PLAN `<= 25,000 B`, PI `<= 35,000 B`, notes `<= 15,000 B`), CRLF `bare_LF=0`, `0` HTML comments on living docs, `git status --short` EMPTY after push.
