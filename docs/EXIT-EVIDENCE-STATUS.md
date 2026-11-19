# Exit evidence status — live map of TRANSFORMATION-EXIT-PLAN §1

Purpose: the condition-by-condition assembly that exit condition 8 requires before Littlebird is asked. `docs/TRANSFORMATION-EXIT-PLAN.md` owns the *standard*; this file owns the *current status* and is updated in place (never append history). Littlebird is asked LAST, once all conditions are met. Never fabricate a PASS. Never re-ask Bharat or Littlebird.

Last updated 2026-11-19 ~12:00Z. Live figures drift (drain/soak); the mechanism and gate status are what this file records.

## Condition status at a glance

| # | Condition | Status | Owning evidence |
|---|-----------|--------|-----------------|
| 1 | D-063 gate closed | **MET** | `TRANSFORMATION-EXIT-PLAN.md` §6 |
| 2 | Ledger fully dispositioned | **MET** | `ObservedFailures.md` status table |
| 3 | ≥half verified gone-because-code | **NOT MET** — 41/157 (bar ~79) | `LEDGER-VERIFICATION-EVIDENCE.md`, `LEDGER-CLASSIFICATION-AUDIT.md` |
| 4 | ~7 unattended daily cycles, zero new transformed-class entries | **IN PROGRESS** | wake + watchdog + monitor (mechanism); cycle count still accruing |
| 5a | No empty answers ever | **MET on mechanism**; one verification rider open (see 5d) | `EMPTY-INDEX-WINDOW-EVIDENCE.md`, D-063 item (d) |
| 5b | No monoculture | **MET** | `RANKER-EVIDENCE-PACKAGE.md`, D-063 item (a) |
| 5c | One real-GTM agent loop, Bharat judges refs | **PARTIAL — human-blocked** | `AGENT-LOOP-LIVE-2026-11-18.txt`, `BHARAT-ASKS-PACKET.md` #1 |
| 5d | One clean backup-window morning cycle, queue inside budget | **MET (light-load caveat)** | `LEDGER-VERIFICATION-EVIDENCE.md:109` (342.1s run) |
| 6 | Soak D-067 DONE | **NOT MET** - 1326/2323 (+3) or honest exhaustion | `X-SOAK-EVIDENCE-PACK.md` (assembled pack), `X-SOAK-JOURNAL.jsonl`, `X-SOAK-CLAIM.json`, `DIRECT-CAPTURE-EVIDENCE-2026-11-19.json` |
| 7 | Docs reconciled | **SUBSTANTIALLY MET** — final PASS at exit | 7 area notes; root docs within budget |
| 8 | Ask Littlebird; she confirms; then next goals | **NOT MET (gated on 1–7)** | D-041 prefix, one batched goal question, default mode, new chat |

## Condition detail

**1 — D-063 gate CLOSED.** Governing record is `TRANSFORMATION-EXIT-PLAN.md` §6 (Littlebird 2026-11-19, sole endorser; Claude permanently removed per D-064). 8 protected-set changes KEEP, 2 conditionals satisfied on fresh evidence (e2 concurrent-writer test `3 passed in 1.57s`; f-retry_after mechanism paragraph). Zero protected-set changes pending. Firm.

**2 — Ledger fully dispositioned.** `ObservedFailures.md` status table: every row carries a final status — FIXED 101, PARTIAL 53, Merged 10, DEFERRED 2, OPEN 1 (167 table rows; 178 distinct IDs including merge aliases). No blank statuses. The sole OPEN-summary row **OF-094** has a final FIXED disposition in its detail section (`ObservedFailures.md:733-742`: installed-build rendered readback, 1430px, 0 controls below 36px) with one responsive-media branch an honest NOTRUN deferred to the soak/browser window — final status present, no status mutated (full note at `LEDGER-VERIFICATION-EVIDENCE.md:119-121`). Firm. Note: no status may be mutated by the verification sweep (condition 3's no-gaming rule).

**3 — ≥half verified gone-because-code. NOT MET.** 41/157 frozen generation-class rows have all three evidence components (mechanism pointer + fresh installed-build live non-repro + no reclassification gaming); bar is ~79. Remaining ~38 are partitioned: Trigger A (one production backfill — ~8 embedding rows), Trigger B (soak DONE/exhaustion unlocks the browser harvest — ~15–25 UI rows), Trigger C (~7 calendar cycles — ~11 deploy rows). The read-only HTTP/MCP vein is exhausted by a per-row audit artifact; all 64 browser-bound rows were individually re-checked. Counsel has repeatedly ruled "half unreachable under current plan, not physics" and rejected pausing the soak for an early UI harvest (8.5 NO). The post-drain mutation recipe (provider `http`/`gemini-4-hydrogen`, ONE backfill POST) is verified live and recorded in Area E §7.

**4 — Recurrence window. IN PROGRESS.** ~7 consecutive unattended daily cycles (scheduled run, wake, backup; no brief per D-059) with zero new transformed-class ledger entries. Carried by three independent healthy mechanisms: unbound one-shot GOAL-CONTINUE wake (`936317b7…`, 13:16Z, self-re-arming), X-SOAK-WATCHDOG (`09eb9b9f…`, own dedicated thread, ≥30-min cycle gating), D-066 Task Scheduler `Tweet Intelligence Backfill Monitor` (5-min, explicit STALL/NEEDS_ATTENTION/CORE_UNREACHABLE/DRAIN_COMPLETE verdicts, immune to thread-binding). Cycle count still accruing; cannot be forced.

**5 — Four priority-1 live conditions.**
- **(a) No empty answers ever — MET on mechanism.** D-063 item (d) CLOSED (empty-snapshot option 1+3 then 2). Original defect measured in `EMPTY-INDEX-WINDOW-EVIDENCE.md`; fix mechanism live-verified. One verification rider (backup-window re-measurement) remains — see 5d.
- **(b) No monoculture — MET.** D-063 item (a) CLOSED: OF-176 per-kind + per-family floors; `RANKER-EVIDENCE-PACKAGE.md` delivered/acknowledged by the sole endorser.
- **(c) Real GTM loop / refs judgment — PARTIAL, human-blocked.** Agent half done unattended (`AGENT-LOOP-LIVE-2026-11-18.txt`, exit 0; 0.6% reply-rate problem; 8 refs in one call). Ask surfaced ONCE (`BHARAT-ASKS-PACKET.md` #1; session DB seq 66338, ~08:07Z). His one-line judgment is not yet on record. Never re-ask; Littlebird calls this the only condition Bharat alone can satisfy.
- **(d) Clean backup-window cycle with queue inside budget — MET (light-load caveat). Artifact conflict RESOLVED 2026-11-19 ~12:00Z.** Area G decision 10's "342.1 s vs 414.2 s (−17.4%, no stretch, 8 tables / 1315 tweets, exit 0)" is backed by `docs/LEDGER-VERIFICATION-EVIDENCE.md:109`: instrument `tools/queue_load_backup_window_check.py --source data\backups\backup_20261119_050155_271207.duckdb`, scratch copy + stub provider (never production), `loaded_window_seconds 342.1`, `stretch_seconds -72.1`, `stretch_pct -17.4`, `calls_during_window 1`, backup `seconds 342.0`, `tables 8`, `tweets 1315`, `error null`; raw instrument output also preserved at `%TEMP%\opencode\queue-load-window-rerun-20261119.txt`. The older `docs/QUEUE-LOAD-WINDOW-EVIDENCE.txt` (`loaded 494.5`, `stretch_pct 19.4`, `tweets 1230`) is a **different, earlier run on the 2026-11-18 backup** (`backup_20261118_152136_394847.duckdb`) — not a contradiction with the passing run; both used 1 call. Honest caveat preserved from the source: load was light (`calls_during_window:1`), so this is not a heavy-load proof. Closed Littlebird's recorded 414.2 s verification; holds no gate.

**6 - Soak D-067 DONE. NOT MET.** Live evidence pack is `docs/X-SOAK-EVIDENCE-PACK.md` (run IDs, count deltas, cursor chain, anomaly inventory — journal-authoritative, updated in place; NOT a DONE claim). 1326 items (+3/1000 needed for 2323) on a quiet followed feed; D-069 detector live/0 candidates, cursor preserved, zero item-zero restarts, journal fresh (BOM — read `utf-8-sig`; journal authoritative over stale `X-SOAK-STATE.json`). Alternative: honest exhaustion with numbers. Child-driven; main must not declare exhaustion or touch `x.com/home` / scrape outside the followed feed. Littlebird's 4-way conjunction (volume OR exhaustion + resume discipline + D-069 clean + evidence pack) is recorded in Area A and root notes.

**7 — Docs reconciled. SUBSTANTIALLY MET.** All 7 per-area notes carry PASS/FAIL/NOTRUN markers with zero FAIL and named NOTRUN reasons (A 6/0/1, B 3/0/2, C 10/0/1, D 6/0/2, E 21/0/0, F 5/0/2, G 16/0/7). Root docs within budget (project intelligence 43,087 < 55K; notes 24,703 < 25K). Final PASS to be re-confirmed at exit; add new NOTRUN reasons if triggers reveal gaps.

**8 — Ask Littlebird LAST. NOT MET.** Gated on 1–7. When all met: exact D-041 prefix, ONE batched goal-level question (never technical), default mode, new chat, via Windows Harness (`%USERPROFILE%\.windows-harness\scripts\`). D-064: Bharat's explicit words win over hers where they conflict (three conflicts recorded in exit-plan §5, resolved in his favour, not re-opened).

## Open items blocking assembly

- ~~5d artifact conflict~~ **CLOSED 2026-11-19** — passing 342.1s artifact located (`LEDGER-VERIFICATION-EVIDENCE.md:109`); older 494.5s stretch was a different backup run. 5(d) MET with light-load caveat.
- Triggers A (~14:20Z drain→0 → provider restore + ONE backfill + ceiling experiment + Trigger A re-probe), B (soak DONE/exhaustion → browser harvest), C (~7 cycles).
- Bharat's refs judgment (5c) — delivered once, awaits his one-line answer; never re-ask.

## Do not

- Do not ask Littlebird before conditions 1–7 are met (she confirms LAST).
- Do not re-ask Bharat (all seven asks surfaced once; ask-once holds).
- Do not fabricate a live PASS, mutate ledger status, or open production DuckDB directly.
- Do not let "parked" become silent deprioritization of a real product outcome (D-059 boundary respected: MCP `daily_brief` + `/v1/brief` stay; no brief features/email/`#/brief` UI).
