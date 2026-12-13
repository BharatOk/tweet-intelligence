# Work Area C - Core service, storage, config, ownership & startup (Project Intelligence)

Owning file for Area C's durable record. Root: `project intelligence.md`. Sibling: `work areas/C - core (notes).md`.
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
- **A search whose cost grew with the length of the question** (OF-050): one regex scan per query word over every transcript made a 30-word query take 28.4 s against the same 30 s abort. One alternation is one pass; 8.4-10.3 s. Detail in `work areas\E - retrieval-mcp (intelligence).md`.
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
