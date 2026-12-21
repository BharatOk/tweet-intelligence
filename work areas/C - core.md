# Work Area C - core

> **Live Status (2026-12-20 - Mega-Wave 118 / Audit Loop 45 verified @ `2eb247c` · `BIN_SHA 0751605` / `SOURCE_SHA c1427fa` -> Audit Loop 46 Ready):**
> - **Mega-Wave 112 closures:** `P1` `drain-llm` fixed (`LoadConfig` only auto-selects `scripts/agy_adapter.cmd` if `opencode_cli_adapter.py` exists, and missing-file stderr wraps `errAgyBinUnavailable` for clean HTTP failover — live `drain-llm --limit 5` **exit 0**, `classified=3`); `lowerProcessPriority()` added to all 9 remaining batch/sync subcommands in `go/cmd/ti-core/main.go` (12/12 total); duplicate `FallbackAPIKey` block removed; Loop 28 `P2-1` **CLOSED** (live 5/5 HTTP `200` under concurrent `backfill-vectors`+`drain-llm`, 0 timeouts).
> - **Known gates (`NOTRUN`):** cold-start/reboot and packaging clean-install e2e gates remain `NOTRUN` (user-gated on live laptop).

## 1. Standing directives & user standards (area-scoped)

- **D-028 [database] (C).** Core is the sole SQLite owner. Inspect through HTTP or a temp DB copy. Prove restart identity. Never infer a lock from a wrapped I/O error. **Sole-owner rule:** native Go `ti-core.exe` over SQLite; the legacy Python/DuckDB path is retired (do-not-revisit).
- **D-032 [startup] (C).** Deliver reliable unattended Core/startup/extension Start. No repetitive status reports or attention requests. Never restart a healthy owner.
- **D-003 [project] (global).** Complete full scope; RAM/aesthetics last.
- **D-042 [disk] (F, touches C).** Clear only verified reclaimable caches; never delete collected data.
- **D-057 [screen-off-input] (G).** A dark screen is not a blocker; drive the desktop with Windows Harness.
- **D-062 [agent-owns-operations] (global).** Restarts, deploys and tuning are the agent's decisions, not his. Only irreversible data destruction or non-derivable business decisions stop to ask.

## 2. What "Done" looks like to him & how things are supposed to work

This area's done is defined negatively: he never thinks about it, and the moment he has to think about it, it failed.

- He turns the machine on and the Core is there, answering within seconds; the first request succeeds rather than answering "busy".
- His settings are applied at startup without him touching anything, his archive is intact, and no window, console or error asks for attention.
- Power loss mid-write leaves a consistent store.
- A lock error is diagnosed by its cause, never blamed on the nearest downstream symptom.
- Health is never conflated with storage readiness.
- Managed children and scheduled tasks recover on their own after a reboot.
- Logs are written directly, so a dead handle never eats the reason something failed.
- The Core is the sole SQLite owner, and a healthy Core is never restarted for convenience - that rule has already bitten once and is permanent.



He turns the machine on, or reboots, or returns after sleep, and Core is simply there, answering within seconds; the first request succeeds rather than saying "busy". Settings are applied without him, the archive is intact, and nothing asks for attention. Power loss mid-write leaves a consistent store. A lock is diagnosed by cause. Health is never conflated with storage readiness. Managed children and scheduled tasks recover on their own. Logs are written directly. Core is the sole owner and a healthy Core is never restarted for convenience. Done is negative: he never thinks about it.

## 3. All user standards

- Core is the sole SQLite owner. Never start a second Core, never open the production database file directly (D-028).
- Never restart a healthy Core (D-032). Before any stop, verify port 3010 belongs to Tweet Intelligence.
- A wrapped I/O error is not proof of a lock; prove the cause (D-028).
- Settings must survive a transient read failure; never erase his preferences to recover.
- Config is applied at startup, not on the first request, and expensive derived work belongs to startup.
- Restarts are sanctioned events with preconditions and evidence, never something to try. A restart for a code change requires an idle Core (`active_runs: []` from `/v1/status`), verified listener identity on port 3010, a stated reason, and post-restart evidence; `scripts/restart.ps1` is the path, because `stop.ps1` alone leaves Core down.
- His machine is his office: nothing here may make his laptop misbehave, hog it or surprise him.
- Backups never require disturbing this area, and a health check never blocks a backup.

## 4. Requirements & constraints

**Hard requirements**
- One process owns the archive; every other reader uses HTTP or a copy.
- Settings are read-modify-write safe: an unreadable file is never treated as "defaults and overwrite".
- Data paths are absolute (or resolved from the install root), never relative to the working directory.
- Only the local extension may call Core: local host names and a `chrome-extension://` origin are allowed; foreign origins and DNS-rebinding hosts are rejected.
- Startup applies config before serving; the first request succeeds.

**Functional**
- Managed task + native host start path; recovery after reboot; logon start without a terminal window.
- Health endpoint distinct from storage readiness (`needsEngine=false`; non-blocking during cold wake; bridge `probeHealthTimeout=500ms` dial, `probeReadTimeout=1500ms` read; `PRAGMA wal_checkpoint(PASSIVE)` on idle exit).
- Atomic writes for settings; corrupt files quarantined, locked files never overwritten.
- Long builds (index warm, backups) never hold the lock while the app answers.
- Blocking work (embedding, urlopen) never runs on the event loop.

**Non-functional**
- Cold start to first successful request within seconds.
- No console window, no attention prompt, no surprise CPU/heat while he is on a call.
- Memory inside the machine's envelope; RSS stays under the `< 50 MiB` active budget.

**Non-negotiables**
- Never a second owner; never a direct production DB open.
- Never overwrite his settings to "recover".
- Never a silent new/empty archive because the working directory changed.

**Soft preferences**
- Prefer an explicit "reverted" error over a silent wipe.
- Prefer a bounded wait over a blocking call.

## 5. Do not revisit

- Gemini HTTP-only Start. Hard no.
- Broad kill / duplicate Core. Hard no.
- "Longer readiness" as a fix for slow start. Hard no.
- Unsafe DB limits, prepacking, checkpoint or model-unload shortcuts. Hard no.
- Restarting a healthy Core for convenience. Hard no.
- Treating a wrapped I/O error as a lock. Hard no.

## 6. Open loops / tasks / jobs

- **First request after reboot.** Prove as him: cold start, first request succeeds, settings applied, no attention. Also the only way to exercise START against an absent Core (OF-099), so it needs a sanctioned stop and waits for the drain to clear.
- **MCP sync path.** Confirm no production caller uses the synchronous tools on the event loop.
- **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle; report the numbers (shared with Area E/F).

## 7. Open questions & next steps

1. **Cold start / post-reboot as him:** still NOTRUN (see §3 bullet + §11 loop 2 with live task/lifecycle evidence); blocked on a real reboot/logon + sanctioned absent-Core START (OF-099), which this subagent cannot do. Owner: main, maintenance window.
2. **MCP sync path:** confirm no production caller blocks the event loop.
3. **Ceiling step-down 512 -> 384 -> 256: RESOLVED Wave 3/5 - keep 512MB** (256MB OOMs YouTube search, 384MB OOMs concurrent commits; float16 cut PrivateMemory 1,749->737 MiB). Smallest stable ceiling kept per Littlebird condition; see ?3/?11.
