# Work Area C - Core service, storage, config, ownership & startup (Project & Session Notes)

Owning file for Area C's live state and next actions. Definition: `work areas/C - core (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/CORE-*`, `docs/INDEX-OOM-EVIDENCE.txt`.

## 1. Project identity (area)

The invisible local service that owns the archive, applies his settings at startup, and answers the first request - the substrate every other area stands on.

## 2. Goals register (area)

**Explicit:** invisible startup; settings applied without him; archive intact; no attention; sole DuckDB owner; never restart a healthy Core (D-028/D-032); RAM last (D-003).
**Implicit:** "health" must mean ready to answer, not merely alive; any console window or prompt is a visible defect; heat/CPU on his office laptop is a defect; he will never diagnose a lock or a port.

## 3. Current state

- **PASS - sole owner, HTTP surface, managed startup, live LLM layer.** Derived work moved to startup; the index warm is delayed; the opening request no longer answers "busy".
- **PASS - 512 MB ceiling + streaming backstop + eviction at 75%** (`455a625`, `a7ed8d5`): cold build completes, zero OOM warnings, pool ~238/488 MiB, `agent_loop_check` PASS, `segment_retrieval_check` PASS.
- **PASS - local-origin middleware, settings quarantine, blocking work off the event loop, heading/quote rendering, preflight native start** - all shipped from Claude's Oct-13 defect list.
- **NOTRUN - cold start and post-reboot behaviour judged as him** (first request succeeds, settings intact, nothing asks for attention); pinned-origin cold start; installed unattended/power behaviour.
- **PASS - data paths are cwd-independent** (`tests/unit/test_installation_paths.py`, 7/7 in 6.8 s, 2026-11-18): project root from `__file__`, archive selected by `config/installation.json`, relative pointer anchored to the installation, invalid/unavailable pointer raises instead of creating an empty archive, atomic pointer write that never modifies archive settings. Live install has no pointer, so `root/data` (the real archive) is in use.
- **OPEN - native host START idempotency** (start while already starting) unverified.

## 4. Requirements, standards & constraints

**Hard requirements:** one owner; HTTP or a copy for every other reader; settings read-modify-write safe; absolute data paths; local-origin-only API; config applied before serving.
**All user standards**
- Sole DuckDB owner; never a second Core; never a direct production DB open (D-028).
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

1. **Native host START idempotency:** prove no second process can spawn when START arrives while Core is already starting.
2. **Cold start / post-reboot as him:** first request succeeds, settings applied, no attention; then pinned-origin cold start and installed unattended/power behaviour.
3. **MCP sync path:** confirm no production caller blocks the event loop.
4. **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle; report numbers (with Areas E/F).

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
