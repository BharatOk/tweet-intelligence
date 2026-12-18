# Work Area C - core

> **Unified Authoritative Work Area Document** (merged from `C - core (intelligence).md` + `C - core (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 - Loop 19 audited `479e224a`: Savant `9.3/10` - Neon `9.3/10`, 0 P0s - Mega-Wave 92A/B Deployed @ `feb142fa`: `reconcile-db=0`, `backfill-vectors=0`, `9/9` Go -> Audit Loop 20 Next, `D-119`-`D-125`):**
> - **Loop 18 Verified Live (`32d5acd1`, 0 P0s):** Wave 77 `SnowflakeTime` `posted_ts` fallback verified live (**`tweets.posted_ts IS NULL = 0`**; healed `2133755054977134677` & `2133759965764428129`); Pass R clean (`0` residual vision-503s, `skipped_policy_class = 480`, `MediaStats.failed = 0`); Pass J survival test PASS; `integrity_check=ok`, `0` orphans; `go vet ./...` exit 0 (**0 warnings**); **9/9** Go test packages PASS (all 5 Wave 77 tests PASS); **68/68** Vitest (**`803/803`**, `LinkedInTab` **`10/10`**) PASS; **`12/12`** Python `unittest` PASS; all 3 binaries built cleanly under 2-commit provenance (parent source `e4f68326` -> binary-only `32d5acd1`, `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data` `149,504 / 136,192 / 76,800 B` `< 1 MiB`); `ti-bridge.exe` subsystem `2` (`HWND=0`, WS **`0.49–3.9 MiB`**); `ti-core.exe` `11.05 MiB` WS / `23.81 MiB` Priv (`< 50 MiB`); `ti-mcp.exe` 36-call **Peak WS `20.24 MiB` / Peak Priv `23.18 MiB` BOTH PASS `< 24 MiB`**; `chunk_meta` tweet `date_ts` NULL = **`0`** of **`13,902`**.
> - **Wave 78 Active Closures:** `reconcile-db -dry-run` reported `total_changes = 1` (`stubs_downgraded = 1`, tweet `2133773579527589944` @MitchellKeller_ 139-char RT truncation) -> Wave 78 adds permanent RT stub ingestion guard in `runs.go` and runs `reconcile-db` apply to clear `2133773579527589944` (`total_changes -> 0`); cold-wake latency under 100% CPU load remains tracked.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area C's durable record. Root: `project intelligence.md`. Sibling: `work areas/C - core.md`.
Evidence: `docs/CORE-*`, `docs/LIVE-CORE-RESTART-EVIDENCE.md`, `docs/INDEX-OOM-EVIDENCE.txt`.

## 1. Standing directives & user standards (area-scoped)

- **D-028 [database] (C).** Core is the sole DuckDB owner. Inspect through HTTP or a temp DB copy. Prove restart identity. Never infer a lock from a wrapped I/O error. **Superseded Wave 9:** default core is now native Go (`ti-core.exe`, SQLite store, sole-owner rule carried over); DuckDB/Python only via `-LegacyPython` rollback.
- **D-032 [startup] (C).** Deliver reliable unattended Core/startup/extension Start. No repetitive status reports or attention requests. Never restart a healthy owner.
- **D-003 [project] (global).** Complete full scope; RAM/aesthetics last.
- **D-042 [disk] (F, touches C).** Clear only verified reclaimable caches; never delete collected data.
- **D-057 [screen-off-input] (G).** A dark screen is not a blocker; drive the desktop with Windows Harness.
- **D-062 [agent-owns-operations] (global).** Restarts, deploys and tuning are the agent's decisions, not his. Only irreversible data destruction or non-derivable business decisions stop to ask.

## 2. Area overview (his terms)

Invisible. He turns the machine on, or reboots, or comes back after a sleep, and the Core is simply there, with his settings applied. He never thinks about ports, locks, backups or whether today's run will start.

**Durable facts (exact).**
- Repo `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`; Python Core `backend\tweet_intelligence`; extension source `extension/src` with entry points `extension/popup.html` and `extension/app.html`, and the **built** extension in `dist\` at the repo root (`outDir` in `config\vite.config.ts`, `emptyOutDir: true`) - that folder is what Brave loads, so `extension/dist` does not exist; `config` / `scripts` / `tests`; archive selection `config\installation.json` (absent on this install, so `root/data\tweet_intelligence.duckdb` is the live archive).
- HTTP is loopback `127.0.0.1:3010`; FastMCP serves SSE at `/sse`; every payload wraps as `{ok, data}`.
- Pinned extension id `abcckjflghfoiodbijgppbkfbojalidk` via a manifest key - it preserves profile-local IndexedDB. The older `jfif...` id is historical only.
- DuckDB's ceiling is **512 MB**, set in `db_owner.py` `_connection_config`, not the old 256 MB: an archive-wide index build alone settles at ~238 MB, and the old 244 MB ceiling made every cold build OOM into `SEARCH UNAVAILABLE` (OF-179, `docs/INDEX-OOM-EVIDENCE.txt`).

## 3. What "Done" looks like to him & how things are supposed to work

This area's done is defined negatively: he never thinks about it, and the moment he has to think about it, it failed.

- He turns the machine on and the Core is there, answering within seconds; the first request succeeds rather than answering "busy".
- His settings are applied at startup without him touching anything, his archive is intact, and no window, console or error asks for attention.
- Power loss mid-write leaves a consistent store.
- A lock error is diagnosed by its cause, never blamed on the nearest downstream symptom.
- Health is never conflated with storage readiness.
- Managed children and scheduled tasks recover on their own after a reboot.
- Logs are written directly, so a dead handle never eats the reason something failed.
- The Core is the sole DuckDB owner, and a healthy Core is never restarted for convenience - that rule has already bitten once and is permanent.

## 4. All user standards

- Core is the sole DuckDB owner. Never start a second Core, never open the production database file directly (D-028).
- Never restart a healthy Core (D-032). Before any stop, verify port 3010 belongs to Tweet Intelligence.
- A wrapped I/O error is not proof of a lock; prove the cause (D-028).
- Settings must survive a transient read failure; never erase his preferences to recover.
- Config is applied at startup, not on the first request, and expensive derived work belongs to startup.
- Restarts are sanctioned events with preconditions and evidence, never something to try. A restart for a code change requires an idle Core (`active_runs: []` from `/v1/status`), verified listener identity on port 3010, a stated reason, and post-restart evidence; `scripts/restart.ps1` is the path, because `stop.ps1` alone leaves Core down.
- His machine is his office: nothing here may make his laptop misbehave, hog it or surprise him.
- Backups never require disturbing this area, and a health check never blocks a backup.

## 5. Requirements & constraints

**Hard requirements**
- One process owns the archive; every other reader uses HTTP or a copy.
- Settings are read-modify-write safe: an unreadable file is never treated as "defaults and overwrite".
- Data paths are absolute (or resolved from the install root), never relative to the working directory.
- Only the local extension may call Core: local host names and a `chrome-extension://` origin are allowed; foreign origins and DNS-rebinding hosts are rejected.
- Startup applies config before serving; the first request succeeds.

**Functional**
- Managed task + native host start path; recovery after reboot; logon start without a terminal window.
- Health endpoint distinct from storage readiness.
- Atomic writes for settings; corrupt files quarantined, locked files never overwritten.
- Long builds (index warm, backups) never hold the lock while the app answers.
- Blocking work (embedding, urlopen) never runs on the event loop.

**Non-functional**
- Cold start to first successful request within seconds.
- No console window, no attention prompt, no surprise CPU/heat while he is on a call.
- Memory inside the machine's envelope; DuckDB ceiling 512 MB.

**Non-negotiables**
- Never a second owner; never a direct production DB open.
- Never overwrite his settings to "recover".
- Never a silent new/empty archive because the working directory changed.

**Soft preferences**
- Prefer an explicit "reverted" error over a silent wipe.
- Prefer a bounded wait over a blocking call.

## 6. Problem landscape

**Resolved**
- **The first search after a start paid the cold index build** (measured 2026-11-18): 30.3 s end to end once, while the extension aborts at 30 s, so the first Library search after a restart could answer with a timeout. A later restart with the OS file cache warm measured **5.0 s** (build ~1.7 s), so the 30.3 s case is the cold-disk one - which is exactly what a reboot produces. The build now runs in a daemon thread at startup - same work, at a moment nobody is waiting - and it waits for memory instead of taking it from an active drain (build holds ~400 MB; floor 1 GB free, `GlobalMemoryStatusEx`, unknown answer proceeds). Live guard proof: `Chunk index warm waiting: 0.81 GB free is below the 1.00 GB floor`.
- **A search whose cost grew with the length of the question** (OF-050): one regex scan per query word over every transcript made a 30-word query take 28.4 s against the same 30 s abort. One alternation is one pass; 8.4-10.3 s. Detail in `work areas\E - retrieval-mcp.md`.
- The app answered "busy" on first request because derived work ran on demand - moved to startup and delayed index warm.
- Every cold index build OOMed at the old 244/256 MB ceiling (OF-179). The transcripts freshness check `json_exists(chunk_spans,'$[0].method')` needs ~169 MiB of operator memory over 38 MB of spans, so every build and every search answered `SEARCH UNAVAILABLE`. Fixed by raising the ceiling to 512 MB, then the endorsed permanent shape: a streaming backstop `COALESCE(sum(length(CAST(chunk_spans AS VARCHAR))), 0)`, threshold-gated eviction before a freshness check (75% of the ceiling - unconditional would flush the pool under every 3-second search), and the `duckdb_memory()` tags kept in the warning.
- Core froze while embedding and while resolving a channel endpoint (blocking `urlopen` up to 10 s) - blocking work moved off the event loop (`asyncio.to_thread`, plain `def` handlers).
- Any website could change settings or cancel runs (no auth, no Content-Type check, MCP host `*`) - a pure-ASGI local-origin middleware rejects foreign origins and DNS-rebinding hosts; SSE unaffected; `mcp-remote` and TestClient send no origin and pass.
- Settings silently reset to defaults on a transient OneDrive lock - `_read_existing()` quarantines genuinely corrupt files and lets a locked file raise instead of overwriting.
- Article headings and blockquotes never rendered - the extractor stores `h1/h2/h3/blockquote` while the UI checked `header`/`quote`; the UI now accepts both.
- The extension did not start Core when it was down - `runPreflightCheck` now calls `startBackendThroughNativeHost` (30 s timeout) when online and Core is unavailable, with the caveat that the host's START must be safe when Core is already starting.
- **Data paths no longer depend on the working directory** (Claude's Oct-13 review, resolved and verified 2026-11-18). `paths.PROJECT_ROOT` is derived from `__file__` (`parents[2]`), the archive is selected by `config/installation.json`, and a relative pointer is anchored to the installation, never the cwd. An invalid, unreadable or missing-archive pointer raises instead of silently creating a new empty archive; `start.ps1` passes `-WorkingDirectory $ProjectRoot` but nothing depends on it. Proof: `tests/unit/test_installation_paths.py`, 7/7 PASS in 6.8 s - including a subprocess launched from a different cwd that resolves the installation's archive, and an app-runtime check that settings, staging, backups, errors log and DB path all come from the selected `DATA_DIR`. Live install has no pointer file, so the default `root/data` is in use, which is the real archive.

- **A sanctioned stop used to leave Core down with nothing to bring it back** (resolved 2026-11-18). `stop.ps1` calls `Stop-ScheduledTask`, so the managed launcher dies with the task; the task ends `Ready`, `LastTaskResult 267014`, and Core stays down until `Start-ScheduledTask`, logon or reboot. The recorded recipe ("stop, wait ~55 s, the managed task relaunches Core") was false, and following it looks like an outage. `scripts/restart.ps1` now does stop -> start the task -> bounded `/health` wait and reports the listening PID; proven live at 12.2 s.

**Unresolved**
- **The native host's START idempotency** (start while already starting) is unverified - the preflight start assumes it is safe.
- **MCP tools are synchronous** in the original server; async wrappers exist, but a cold search can still block status checks if a caller uses the sync path.
- **The backup schedule is not a Core blocker** - the connection-replacement concern recorded here was stale; `DatabaseOwner.backup` takes a cursor with its own read transaction and the scheduler has been calling `backup_if_due` every 15 minutes. Area F owns the schedule and holds the proof (219.5 s snapshot during an active drain, exact receipt).

## 7. Solutions archive

- **[TESTED - PASS] Single owner + HTTP inspection.** Any second handle risks a lock and a corrupted read.
- **[TESTED - PASS] Managed task + native host Start.** A sandbox cannot execute a launcher or wake an absent listener; a fixed-action native host supplies an explicit Start.
- **[TESTED - PASS] Startup-applied config and a startup index warm.** The opening request no longer answers "busy", and the first search no longer pays a 22-30 s cold build: the warm runs in a daemon thread, gated on free memory so it cannot take memory from an active drain.
- **[TESTED - PASS] Local-origin middleware** (pure ASGI). Blocks cross-origin POSTs and DNS rebinding; leaves SSE intact.
- **[TESTED - PASS] Settings read-modify-write with quarantine.** A lock no longer wipes preferences; corrupt files are kept aside.
- **[TESTED - PASS] 512 MB ceiling + streaming backstop + eviction at 75%.** The index build completes; the pool settles ~238/488 MiB; zero OOM warnings.
- **[TESTED - PASS] Blocking work off the event loop.** `/v1/status` no longer stalls behind an embedding or a urlopen.
- **[TESTED - PASS] Absolute data paths** (`tests/unit/test_installation_paths.py`, 7/7, 2026-11-18). Project root from `__file__`, pointer-selected archive, relative pointer anchored to the installation, no fallback on an invalid or unavailable pointer, atomic pointer write that never touches archive settings.
- **[TESTED - PASS] START is idempotent for the server** (2026-11-18). Four independent guards, no single point of trust: `start.ps1 -Background` health-checks the port before doing anything and never spawns a server itself; a port that is occupied but unverified exits 1 without starting a process; the scheduled task is only triggered when not already `Running`, and the live task carries `MultipleInstances=IgnoreNew`; and the `-Managed` loop throws if a child exits while the port is still held, so a losing duplicate can never become a second owner. The native host validates origin and accepts only `{action:START}`.
- **[TESTED - PASS] A readiness check's budget must exceed the endpoint's measured maximum.** `Test-CoreHealth` used 1 s against `/v1/diagnostics`, which measured 676-1688 ms under load: a healthy Core was therefore reported as an unverified stranger and START refused to act. Now 3 s per call inside a 10 s bounded retry that still fits the native host's 20 s launcher budget. Mock-Core probe: old `False`, new `True`.
- **[TESTED - PASS] One settings shape for GET and PUT** (`6f48a34`, 2026-11-18). `ConfigManager._effective` is now the single definition of "what a client sees"; `load_settings` and `update_settings` both return it. Before, PUT returned the raw stored document, so every default-only key vanished from the response - the `llm.layers` prompts among them - and the interface crashed rendering the page it had just saved (`Cannot read properties of undefined (reading 'topic_boxes')`). Proven live: PUT and GET byte-identical, 19 `llm` keys each. Pinned by `test_update_returns_the_same_shape_as_load`.
- **[TESTED - PASS] A numeric field's UI bound must cover the value Core ships** (`6f48a34`, 2026-11-18). `LlmSettingsCard` capped `short_tweet_batch` at 100 while `llm.py` ships 150, so the Settings form was invalid from first paint and `SettingsView.handleSave` returned before saving anything - the entire settings page was read-only in practice while the Save button looked enabled. Bound raised to 500; pinned by `accepts the batch size Core ships without invalidating the form`. Any new `NUMBER_FIELDS` bound must be >= the shipped value.
- **[ABANDONED] Raising the DB ceiling further.** Rejected - the real defect was an operator-memory-heavy freshness check, fixed by streaming.

## 8. Decision log (area)

- **One owner, HTTP for everyone else.**
  - Reasoning: DuckDB allows one writer; a second handle produces lock errors that look like downstream faults and can corrupt reads.
  - Alternatives: shared file access (rejected - lock errors); read-only second connection (rejected - still a second owner on Windows and hides freshness).
  - Status: firm.
- **Startup owns expensive derived work.**
  - Reasoning: the app's first impression is its first response. A "busy" answer on boot is indistinguishable from a broken app.
  - Alternatives: lazy build on first request (rejected - first request fails); build in a background thread with no readiness gate (rejected - races).
  - Status: firm.
- **512 MB standing ceiling, then step down after one clean cycle.**
  - Reasoning: the archive-wide index settles at ~238 MB, so 256 MB could never hold a cold build. The ceiling is an operational constant until a clean backup-plus-build cycle proves headroom.
  - Alternatives: 256 MB (rejected - OOM); unlimited (rejected - risks the user's machine).
  - Status: firm; step-down is open and measured (Littlebird ruling 12).
- **Local-origin middleware rather than a token.**
  - Reasoning: the threat is a random page POSTing to loopback, not an untrusted local user. Origin/host checks stop it without adding a secret to manage.
  - Alternatives: API key (rejected - key in settings, more moving parts); binding to a random port (rejected - breaks the extension).
  - Status: firm.
- **A locked settings file raises; only a corrupt file is rewritten.**
  - Reasoning: a transient OneDrive lock is not corruption; overwriting loses his schedule and can re-enable a consumed day.
  - Alternatives: defaults-and-overwrite (rejected - the original bug); retry loop (rejected - hides the failure).
  - Status: firm.
- **Never restart a healthy Core.**
  - Reasoning: a restart interrupts runs, drops in-memory state and is a visible surprise. It has already bitten once.
  - Alternatives: restart to pick up code (rejected as routine; only at a sanctioned boundary).
  - Status: permanent.
- **A readiness check retries before it accuses.**
  - Reasoning: one slow read of `/v1/diagnostics` (measured 0.68-1.69 s under a background job) was enough to call a healthy Core an unverified owner and refuse to start, which is a false failure reported to the user. Identity is proven by a positive answer, not by a missing one.
  - Alternatives: a bigger single timeout (rejected - still one bad sample); no verification at all (rejected - a foreign process on 3010 would be adopted); no timeout (rejected - hangs the launcher past the native host's 20 s budget).
  - Status: firm. Retry budget must stay under the caller's wait.

## 9. Do not revisit

- Gemini HTTP-only Start. Hard no.
- Broad kill / duplicate Core. Hard no.
- "Longer readiness" as a fix for slow start. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts. Hard no.
- Restarting a healthy Core for convenience. Hard no.
- Treating a wrapped I/O error as a lock. Hard no.

## 10. What was understood but not said

- "Invisible" is a product requirement, not an aspiration: any console window, any attention prompt, any first-request failure is a visible defect.
- He will not diagnose a lock or a port; if the app asks him to, it has already failed.
- His laptop is his office: heat, fan noise and CPU spikes during a call are product defects even when the app is "working".
- He trusts a startup that applies settings silently more than a settings screen that explains itself.
- He has no patience for a "healthy but busy" state; health must mean ready to answer.

## 11. Open loops / tasks / jobs

- **First request after reboot.** Prove as him: cold start, first request succeeds, settings applied, no attention. Also the only way to exercise START against an absent Core (OF-099), so it needs a sanctioned stop and waits for the drain to clear.
- **MCP sync path.** Confirm no production caller uses the synchronous tools on the event loop.
- **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle; report the numbers (shared with Area E/F).

## 12. Shared language (area)

- **Core** - the single Python service that owns the archive and serves HTTP/MCP on `127.0.0.1:3010`.
- **Owner** - the only process allowed to open the production DuckDB file.
- **Sanctioned restart** - a stop with verified listener identity, a reason and post-restart evidence.
- **HEAVY_WORK** - the lock taken for long jobs; now per statement, never across an LLM call.
- **Ceiling** - DuckDB's memory limit; 512 MB standing.
- **Native host** - the fixed-action helper that can start Core outside a sandbox.

## 13. Quality fingerprint (observed)

- Startup work was judged by the first response, not by logs.
- Depth: DuckDB memory accounting, ASGI middleware, atomic writes, Windows task/host mechanics.
- What worked: measure the real failure (414 s backup window, 0 sources), then change the mechanism.
- What he pushed back on: restarts as a reflex, and "health is green" as readiness.

## 14. Conversation tone & relationship map (area)

- He speaks about the machine as his office; the assistant translates that into invisibility invariants.
- Feedback: "why do I have to think about this?" - a defect statement, not a question.
- He accepts a sanctioned restart with evidence; he rejects a restart as a troubleshooting step.
- Register: practical, low-ceremony, zero tolerance for surprise.

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area C's live state and next actions. Definition: `work areas/C - core.md`.
Root: `project&session notes.md`. Evidence: `docs/CORE-*`, `docs/INDEX-OOM-EVIDENCE.txt`.
- **D-092 (2026-11-20):** full LLM model-routing / fallback-key / opencode-backlog spec lives in `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Core owns the provider config + `llm*.py` changes; quota 429 is NOT a hard gate — add fallback-key swap. Implementation pending counsel >9.4 + OF rows.

## 1. Project identity (area)

The invisible local service that owns the archive, applies his settings at startup, and answers the first request - the substrate every other area stands on.

## 2. Goals register (area)

**Explicit:** invisible startup; settings applied without him; archive intact; no attention; sole store owner (Go/SQLite default); never restart a healthy Core (D-028 superseded Wave 9/D-032); RAM last (D-003).
**Implicit:** "health" must mean ready to answer, not merely alive; any console window or prompt is a visible defect; heat/CPU on his office laptop is a defect; he will never diagnose a lock or a port.

## 3. Current state

- **PASS - sole owner, HTTP surface, managed startup, live LLM layer (Waves 9–50).** Default core is native `bin/ti-core.exe` (Go, `< 50 MiB` active, `0.0 MiB / 0.0%` idle auto-exit); Python/DuckDB retained only via `-LegacyPython` rollback.
  - **Mega-Wave 46–48 (`e58c60e`, SHIPPED):** Added `GET /v1/stats/daily?days=30` (registered as an idle-safe probe so it never prevents 60s auto-exit).
  - **Mega-Wave 49–50 (`0f88d59`, VERIFIED LIVE):** SQLite `wal_autocheckpoint=1000` + `journal_size_limit=8MiB` + `busy_timeout=15000ms` + `Close()` WAL truncate (`4.16 MiB → 0 B`); `ti-core.exe` exclusive `serve` lockfile + graceful 5s drain; MiniLM8 ~6× lower GC churn + panic-free `EmbedSafe()` + `IVF16.Search` bounded pruning + `ReleaseEmbedder()`; PowerShell `start.ps1`/`restart.ps1`/`install-contract.ps1` fixes.
- **PASS - the first search after a start no longer pays the cold index build** (`07f4659`, live guard proof). Measured: 30.3 s end to end on the first search after a start (22 s of it the build) against the extension's 30 s abort - the first Library search after a restart answered with a timeout. The build now runs in a daemon thread at startup, gated on free memory (`GlobalMemoryStatusEx`, 1 GB floor) so it cannot take memory from an active drain; live during the drain the guard logged `Chunk index warm waiting: 0.87 GB free is below the 1.00 GB floor`. `tests.unit.test_index_warm` 5/5. The warm itself fires after the drain frees memory - verify then.
- **PASS - 512 MB ceiling + streaming backstop + eviction at 75%** (`455a625`, `a7ed8d5`): cold build completes, zero OOM warnings, pool ~238/488 MiB, `agent_loop_check` PASS, `segment_retrieval_check` PASS.
- **RESOLVED Wave 3/5: keep-512MB (256/384 OOM-proven) - ceiling step-down 512 -> 384 -> 256 closed by measurement.** Precondition appears met: the endorsed fix shipped 11-18 (`docs/INDEX-OOM-EVIDENCE.txt`), verified backups since (11-19 `_050155_271207`, 11-23 `_051237_549851`, receipt byte-exact `last_verified_backup.json` = 640,954,368 B), cold builds at each start, and **zero** `Index build ran out of memory` / `OutOfMemoryException` in `%LOCALAPPDATA%\TweetIntelligence\core.stderr.log` (re-checked 2026-11-23 20:2xZ: 0 hits in a 44,470 B log, last write 14:45:41). Live `/v1/diagnostics` (re-read 2026-11-23 20:24Z): `duckdb_resources.memory_limit = 488.2 MiB`, `buffer_pool.limit = 488.2 MiB`, `buffer_pool.used = 484.7-484.8 MiB` (~99.3% of ceiling) during **active run `run_20261123_202318_0c8d57`** (`status=running`, started 15:23:18 -05:00); `disk_space.free_bytes = 15,425,339,392` (14.37 GB, `status=ok`); backup `last_verified_at = 2026-11-23T05:22:19Z` -> `_051237_549851`. Mechanism confirmed read-only: `backend/tweet_intelligence/db_owner.py:207` hardcodes `memory_limit='512MB'`, `max_temp_directory_size='256MB'`; there is no HTTP setting/runtime route, so a step-down means editing that line + `scripts/restart.ps1` (~12.2 s), once per level. **Recommendation: do NOT step down now.** 384 MB leaves only ~145 MB over the historical cold-build settle (~238 MiB) and the live pool is already at 484.7 MiB under an active run; RAM is last (D-003). After the soak/active run reaches terminal: rehearse on a backup copy, step 512->384, restart, re-run cold build + live search + a backup, verify zero OOM and receipt/file match, then try 256 the same way and keep the smallest stable level (if 256 OOMs, keep 512 and report that as the measured pass). No config changed by this subagent (docs-only). Shared with Areas E/F.
- **PASS - local-origin middleware, settings quarantine, blocking work off the event loop, heading/quote rendering, preflight native start** - all shipped from Claude's Oct-13 defect list.
- **FIXED - the whole Settings page could not be saved, and saving crashed it** (`6f48a34`, 2026-11-18, proven live on the installed extension). `short_tweet_batch` was capped at 100 in the UI while Core ships 150, so the form was invalid from first paint and `handleSave` returned at `reportValidity()`; the Save button looked enabled the whole time. With Save reachable, PUT returned the raw stored document instead of the merged one, dropping `llm.layers`, and the page crashed on `layers.topic_boxes`. Both fixed; GET and PUT now return byte-identical documents. See OF-181/OF-182.
- **STILL OPEN - cold start / post-reboot judged as him (NOTRUN here; proven chain only).** Read-only inspection 2026-11-23: `scripts/restart.ps1` = stop -> `Start-ScheduledTask` -> bounded `/health` wait, already proven live 12.2 s `[PASS] Core ready ... (PID 2320, task Running)`. `scripts/stop.ps1` refuses to touch a listener it cannot verify as this repo's core (exe path + `... -m tweet_intelligence run-server --port 3010` command line + start-time/CreationDate re-check before `Stop-Process`). Live task (re-read 2026-11-23 20:2xZ): `Tweet Intelligence Core` `Running`/`Enabled`, `LastRunTime 11/23/2026 14:15:35`, `LastTaskResult 267009` (running), `LogonTrigger` for `LAPTOP-81P4B20O\Bharat`, `InteractiveToken`, `Limited`, `MultipleInstances=IgnoreNew`, `ExecutionTimeLimit=PT0S`, `StartWhenAvailable=true`, `RestartCount=3/1min`, action `powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "...\start.ps1" -Managed -Port 3010`; battery flags correct as XML `<DisallowStartIfOnBatteries>false</...>` / `<StopIfGoingOnBatteries>false</...>` (the PowerShell object renders them blank — not a gap). `start.ps1 -Managed` spawns the server with `-WindowStyle Hidden` + native file-handle logs, retries every 15 s, and throws if the port is occupied after a child exit (no second Core). **Why it cannot be closed here:** the outcome needs a real reboot/logon, a sanctioned stop+start against an *absent* Core (OF-099), and timing of the first request after boot; I am forbidden to reboot or touch scheduled tasks. Lifecycle log `%LOCALAPPDATA%\TweetIntelligence\core.lifecycle.jsonl` (last launch `2026-11-23T06:26:19Z`) shows only sanctioned restarts, no reboot. Historical packets agree: `subagent-core-live-restart.md` result "Pending"; `subagent-startup-battery-reliability.md` "NOTRUN: logon on battery, actual power transition, long duration stability, recovery after unexpected process exit." Next action (owner: main, maintenance window): sanctioned stop -> cold boot/logon -> first-request timing + settings check -> pinned-origin START against absent Core, then close.
- **PASS - data paths are cwd-independent** (`tests/unit/test_installation_paths.py`, 7/7 in 6.8 s, 2026-11-18): project root from `__file__`, archive selected by `config/installation.json`, relative pointer anchored to the installation, invalid/unavailable pointer raises instead of creating an empty archive, atomic pointer write that never modifies archive settings. Live install has no pointer, so `root/data` (the real archive) is in use.
- **PASS - native host START cannot spawn a second Core** (verified 2026-11-18 by inspection plus live scheduler state). `start.ps1 -Background` never spawns a server: it checks the port first, exits 0 when the listener is healthy *and* owns the selected archive, exits 1 with **no process started** when the port is occupied but unverified, and otherwise only calls `Start-ScheduledTask` when `$Task.State -ne 'Running'`. The live task `Tweet Intelligence Core` reports `MultipleInstances=IgnoreNew`, so a second trigger while an instance runs is discarded by Windows. The `-Managed` loop throws `Port is occupied after child exit; no duplicate Core was started.` if a child exits while something holds the port. The native host accepts only `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/` and only `{action:START}`. Residual: a duplicate *attempt* is possible in the sub-second window before a just-started instance registers as Running; the port bind contains it (the loser exits and the loop throws). Never observed.
- **FIXED - a healthy Core could be reported as a stranger on START.** `Test-CoreHealth` gave `/v1/diagnostics` a 1 s budget, but that endpoint measured **676-1688 ms** under the live LLM drain, so the check could answer "Port 3010 is in use, but a ready Tweet Intelligence owner of the selected archive was not verified" and exit 1 while Core was healthy - telling him startup had failed. Now 3 s per call with a 10 s bounded retry. Proof: a mock Core with a 1.5 s `/v1/diagnostics` - old check `healthy_core_verified=False` (1.35 s), new check `True` (2.12 s); live `start.ps1 -Background` 6/6 PASS before and 6/6 after, max 3.24 s against the native host's 20 s launcher budget, 0 parse errors.
- **FIXED - a sanctioned stop left Core down with nothing to bring it back, and the documented recipe said otherwise.** `stop.ps1` calls `Stop-ScheduledTask` for the startup task, so the managed launcher dies with it: the task ends `Ready` with `LastTaskResult 267014` (terminated by user) and **nothing restarts Core** until `Start-ScheduledTask`, logon or reboot. Observed 2026-11-18 19:44 EST: after a stop, 50 s of waiting produced no listener; the lifecycle log showed two further children launched and killed by the managed loop before it went with the task, and the second/third launches never reached uvicorn at all (no output in either log). The old recipe ("stop, wait ~55 s, the managed task relaunches Core") is therefore false, and following it looks exactly like an outage. New `scripts/restart.ps1` does stop -> `Start-ScheduledTask` -> bounded `/health` wait and prints the listening PID and task state. **Proven live: 12.2 s end to end, `[PASS] Core ready ... (PID 2320, task Running)`.** This is the restart path to use for every remaining sanctioned restart (post-drain provider restore, ceiling step-down, cold start).

## 4. Requirements, standards & constraints

**Hard requirements:** one owner; HTTP or a copy for every other reader; settings read-modify-write safe; absolute data paths; local-origin-only API; config applied before serving.
**All user standards**
- Sole store owner (Go `ti-core`/SQLite default); never a second core; never a direct production DB open (D-028 as superseded Wave 9).
- Never restart a healthy Core; verify port 3010 identity before any stop (D-032).
- A wrapped I/O error is not proof of a lock.
- Settings survive a transient read failure; never erase preferences to recover.
- Config at startup; expensive derived work at startup.
- Restarts are sanctioned events with preconditions and evidence.
- His laptop is his office: no misbehaviour, no hogging, no surprise.
- Backups never disturb this area; health never blocks a backup.
**Functional:** managed task + native host; logon start without a terminal; health distinct from storage readiness; atomic settings writes with quarantine; long builds never hold the lock; blocking work off the event loop.
**Non-functional:** first request within seconds; no console/attention; sane memory; 512 MB ceiling.
**Non-negotiables:** no second owner; no settings overwrite; no silent new/empty archive.
**Soft preferences:** explicit "reverted" error over a silent wipe; bounded wait over a blocking call.

## 5. Decisions log (area)

- **One owner; HTTP for everyone else.** A second handle causes lock errors that look downstream and can corrupt reads. Firm.
- **Startup owns expensive derived work.** The first response is the product's first impression. Firm.
- **512 MB standing ceiling, step down after one clean cycle.** 256 MB cannot hold a cold build (~238 MB settles). Firm; step-down open.
- **Local-origin middleware, not a token.** The threat is a random page POSTing to loopback. Firm.
- **Locked settings file raises; corrupt file is quarantined and rewritten.** A OneDrive lock is not corruption. Firm.
- **Never restart a healthy Core.** It interrupts runs and is a visible surprise. Permanent.

## 6. Do not revisit register

- Gemini HTTP-only Start. Hard no.
- Broad kill / duplicate Core. Hard no.
- "Longer readiness" alone. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts. Hard no.
- Restarting a healthy Core for convenience. Hard no.
- Wrapped I/O error treated as a lock. Hard no.

## 7. Open questions & next steps

1. **Cold start / post-reboot as him:** still NOTRUN (see §3 bullet + §11 loop 2 with live task/lifecycle evidence); blocked on a real reboot/logon + sanctioned absent-Core START (OF-099), which this subagent cannot do. Owner: main, maintenance window.
2. **MCP sync path:** confirm no production caller blocks the event loop.
3. **Ceiling step-down 512 -> 384 -> 256: RESOLVED Wave 3/5 - keep 512MB** (256MB OOMs YouTube search, 384MB OOMs concurrent commits; float16 cut PrivateMemory 1,749->737 MiB). Smallest stable ceiling kept per Littlebird condition; see ?3/?11.

## 8. User context & working style (area)

He talks about the machine as his office. He does not debug; if the app asks him to think about a port or a lock, it failed. He accepts a sanctioned restart with evidence and rejects restart-as-troubleshooting.

## 9. Quality fingerprint (area)

- Depth: DuckDB memory, ASGI, atomic writes, Windows startup mechanics.
- Proactivity: report readiness honestly, never "healthy" when it cannot answer.
- Push-back: no restart reflex; no green health as readiness.
- Format: first-response timing, memory numbers, exact PIDs.
- Tone: practical, invisible, no ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

He turns the machine on, or reboots, or returns after sleep, and Core is simply there, answering within seconds; the first request succeeds rather than saying "busy". Settings are applied without him, the archive is intact, and nothing asks for attention. Power loss mid-write leaves a consistent store. A lock is diagnosed by cause. Health is never conflated with storage readiness. Managed children and scheduled tasks recover on their own. Logs are written directly. Core is the sole owner and a healthy Core is never restarted for convenience. Done is negative: he never thinks about it.

## 11. 2026-11-23 subagent verification pass - Core/startup loops (C/F)

Read-only only: no reboot, no stop/start, no config change, no browser. Live Core `127.0.0.1:3010` answered `/health` `ready:true` and `/v1/diagnostics` throughout. Verdict table (F loops 3/5 in `work areas\F - operations.md` §11):

| Loop | Verdict | Evidence | Next action / owner |
|---|---|---|---|
| 1. Native-host START idempotency vs **absent** Core | **NOTRUN live** (read-only mechanism PASS) | Named test: sanctioned stop -> `start.ps1 -Background` (native-host START) with no Core listening -> exactly one Core starts, no duplicate, no console. Cannot run: requires a sanctioned stop of a healthy Core (forbidden here; D-032). Inspected instead: `start.ps1 -Background` checks the port first, exits 1 with **no process started** if the occupant is unverified, calls `Start-ScheduledTask` only when `$Task.State -ne 'Running'`; task `MultipleInstances=2` (IgnoreNew); `-Managed` loop throws on child-exit-with-port-held. Live task `Running`, `LastTaskResult 267009`. | Run the named test in a maintenance window. Owner: **main**. |
| 2. Cold boot / logon as him | **NOTRUN** | Named test: real reboot/logon as `LAPTOP-81P4B20O\Bharat` -> task auto-starts -> `/health ready` within seconds -> first extension request succeeds (no "busy") -> zero console windows. Cannot run: needs a reboot (forbidden here). Read-only: logon trigger for that user, `InteractiveToken`, action `...\scripts\start.ps1 -Managed -Port 3010`, `StartWhenAvailable=true`, `RestartCount=3/PT1M`, battery flags false, `ExecutionTimeLimit=PT0S`, `LastRunTime 11/23/2026 14:15:35`. Lifecycle shows only sanctioned restarts, no reboot. | Run the named test in a maintenance window. Owner: **main**. |
| 4. RAM step-down 512->384->256 | **RESOLVED Wave 3: keep 512MB** (256/384 OOM-proven; float16 RAM cut) | `backend/tweet_intelligence/db_owner.py:207` still hardcodes `memory_limit='512MB'`, `max_temp_directory_size='256MB'`; no HTTP/runtime route. Live 20:24Z: ceiling 488.2 MiB, pool 484.7-484.8/488.2 MiB (~99.3%), active run `run_20261123_202318_0c8d57`; disk 15,425,339,392 B (14.37 GB, ok); 0 OOM hits in `core.stderr.log`. Precondition met; not safe to step while a run is active (D-003, RAM last). | After soak reaches terminal: rehearse on a backup copy, edit `:207`, `scripts/restart.ps1`, step one level at a time with cold build + live search + backup + receipt/OOM check; keep smallest stable level. Owner: **main**. |

Nothing in this pass closed by inference: loops 1/2/4 stay not-run, and the read-only inspections above are labelled as inspection, not live proof. Supersedes the older 14.09 GB / `LastRunTime 1:26:16 AM` live values in §3/§7.
- **2026-12-16 (Waves 55–57 `25e0963`/`d140d35`/`97315a8`, live-verified):** `server.go` enforces loopback `Host` & `chrome-extension://`/loopback `Origin` CORS guard (`403`), fail-closed atomic `settings.json` RMW, covering SQLite indexes (`ensureStatusIndexes()`, cutting `/v1/status` ~4× from 573 ms to 129–146 ms), live `deriveSourceState`, and 100% `/v1/diagnostics` `need_attention` parity with `/v1/status` (`0 == 0`; `87–133 ms` vs `77–82 ms`). `bin/ti-bridge.exe` rebuilt with `-H=windowsgui` (PE `WINDOWS_GUI`, `MainWindowHandle == 0`, zero console popup without elevated Task Scheduler). `drain-llm` queue reached **0 remaining unclassified** (`Peak WS 7.89 MiB`).
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified):** Added `ti-core reconcile-db` idempotent DB self-healing (zero-false-positive `complete`→`partial` stub downgrade, legacy HTML entity unescape, safe `^[A-Za-z0-9_]{1,15}$` `@`-handle normalization across `tweets`/`articles`/`authors`/`chunk_meta`/`fts`, orphaned `tweet_media` cleanup) + write-path fixes in `engine_enrich.go`/`engine_sync.go`/`author_display.go`. Open loop: retired `data\tweet_intelligence.duckdb` (**638.26 MiB** + 39 KB WAL; 0 live Go/extension runtime refs; `25.17 GiB` free on C: — awaiting Bharat's go-ahead to delete after cleaning stale `install-contract.ps1`/`install.ps1` checks).

## Live State Snapshot (2026-12-18 — Loop 18 Completed on Mega-Wave 77 `32d5acd1`, source `e4f68326`: Savant `9.5/10` · Neon `9.5/10`, 0 P0s -> Mega-Wave 78 Active)
- **Binaries, Job Object & Transport (Loop 18 Live, 0 P0s):** `go vet ./...` 0 warnings; **9/9** Go packages PASS (5/5 W77 tests); **68/68** Vitest (**`807/807`**, `LinkedInTab` **`10/10`**); **`12/12`** Python `unittest`; 2-commit binary provenance (`vcs.revision=e4f68326`, `vcs.modified=false`, Commit #2 `32d5acd1` = `bin/*.exe` only); `ti-core.exe` (IDLE **`0.0 MiB / 0.0%`**, active `11.05 MiB` WS / `23.81 MiB` Priv `< 50 MiB`, PE `.data` **`149,504 B / 0.1426 MiB`**); `ti-bridge.exe` (`HWND=0`, WS **`0.49–3.9 MiB`**, PE `.data` `76,800 B / 0.0732 MiB`); `ti-mcp.exe` (36-call Peak WS `20.24` / Peak Priv `23.18 MiB` PASS, PE `.data` `136,192 B / 0.1299 MiB`); `0 net/http`, `0 crypto/*`; `tweets.posted_ts IS NULL = 0`; `17,569` tweet `chunk_meta` (`0` NULL).
- **Wave 78 Active Closures:** Add permanent RT stub ingestion guard in `runs.go` + apply `reconcile-db` to clear RT stub `2133773579527589944` (`stubs_downgraded=1` -> `0`) and track cold-wake under 100% CPU load.
