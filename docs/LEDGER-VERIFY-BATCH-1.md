# Ledger verification - Batch 1 (OF-001 .. OF-060)

**Scope:** the 47 frozen-denominator rows whose IDs fall in OF-001..OF-060 (`docs/LEDGER-DENOMINATOR-FROZEN.json`).
**Method (no browser / native / reboot / code changes):** current ledger + closed ledger, `docs/LEDGER-VERIFICATION-EVIDENCE.md`, installed source read via grep/read, current git history, evidence files, and **fresh read-only Core HTTP GETs/POSTs on 2026-11-23** (Core `/health` 200 `ready:true`).
**D-081 discipline:** nothing relabelled/hidden/deleted. VERIFIED_GONE only where live or code evidence shows the underlying failure no longer occurs. No green-build-as-fix. No Core restart, no browser, no run/UI/code touch, no commit/push.

## Fresh live probe (2026-11-23, read-only) - context for the HTTP-state rows
`GET /v1/status`: `storage_state:ok`, `youtube_state:idle`, sources X `items_count:2151`, YouTube `861`.
`GET /v1/channels`: 19 channels; first `UCAr7M4Pz-c1WCpIz3YAJQeQ` has `last_checked_at:2026-11-23T11:57:01-05:00`, `last_full_success_at:2026-11-23T12:07:59-05:00`, `status:idle`. `.../videos`: 50 items / total 61. `GET /v1/transcripts/zy6sN8p6R8Y`: `content_state:complete`, `source_cue_count:52`, `cues:52`.
`GET /v1/articles/2121349111941337196`: `content_state:complete`, `raw_text` 35,787 chars, 639 blocks, `full_body_checked_at` present.
`POST /v1/search {query:"cold email reply rate",limit:5}`: 200, `degraded:false`, total 158, 5 items.
These confirm **healthy current state only**; they do not re-execute the fault-injection / browser / calendar conditions that the PARTIAL rows name.

## Table

| ID | verdict | evidence | what would close it |
|---|---|---|---|
| OF-001 | STILL_OPEN | Live evidence `docs/CORE-RELIABILITY-CHECKS-OCT09.md` crash recovery + sole-owner PASS; older delays unattributed. | Installed logon/reboot durability + 72h soak + killed-supervisor/hung-Core recovery. Native/reboot-bound; cannot run here. |
| OF-002 | STILL_OPEN | 30s watcher + terminal-deadline tests pass (detail §OF-002); stalled-source breadth unverified. | Live deadline expiry, stalled-member Stop, offline vs dead-worker distinction - needs a real held X collector (browser/native). |
| OF-003 | STILL_OPEN | Installed app/popup Pause/Resume + activity FAIL-before/PASS-after (`docs/X-LIVE-ACTIVITY-OCT15.json`, `docs/X-NATIVE-ORDINARY-STOP-OCT15.json`). | Exceptional activity/recovery visibility, toolbar lifecycle, first-member/stalled boundaries, full restart/notice semantics - browser-bound. |
| OF-004 | STILL_OPEN | One real due window observed 2026-11-12: no new run, paused run/outbox untouched (`docs/X-SCHEDULED-DUE-ATTEMPT-NOV12.json`) - consistent with suppression, provenance not proven. | One real due attempt with provenance + coalescing + daily-date consumption observed across a due instant (calendar/unattended). |
| OF-005 | STILL_OPEN | 204 observed roots / 0 gaps, 366 parents / 33 threads audited (`docs/X-OBSERVED-ROOT-RECONCILIATION-OCT14.json`, `docs/X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json`); remaining cases in acceptance matrix. | Remaining exceptional source/metadata/DOM/end cases in `docs/X-CONTENT-ACCEPTANCE.md` - browser-bound. |
| OF-007 | STILL_OPEN | Installed all-source "Run now" cascade PASS (`docs/DIRECT-CAPTURE-EVIDENCE-2026-11-19.json`); success path closed. | Pending/offline/mismatch and paused-run branches of Run now - state-changing, browser-bound. |
| OF-008 | STILL_OPEN (HTTP-state partial only) | Fresh 2026-11-23 GETs above show healthy YouTube pipeline (19 channels with timestamps, 50/61 videos, 52/52 cues complete); historical natural cases in detail §OF-008. | Aggregate queue-progress retest + natural 304/redirect/track/no-caption/translation/live/post-premiere + installed network failure/recovery. HTTP healthy state does not re-execute these. |
| OF-009 | STILL_OPEN | Original-origin offline Start PASS (`docs/CORE-START-UI-SERIAL-RETEST-OCT09.json`). | Migrated-origin cold Start live action - BLOCKED (native/reboot). |
| OF-011 | ALREADY_VERIFIED | LEDGER FIXED; counted in evidence-41 (Batch 1) - Diagnostics independent live reads + native recovery. | None. |
| OF-020 | ALREADY_VERIFIED | LEDGER FIXED (closed file): mounted timeline/reusable owned detail navigation verified; git history. | None (git-history FIXED, not in the 41 fresh-probe count). |
| OF-021 | STILL_OPEN | Classic content build + idempotent injection installed (`docs/X-PRODUCTION-RESTORE-OWNERSHIP-OCT14.json`); later boundaries NOTRUN. | Remaining stale-document/reload/reinjection boundaries - browser-bound. |
| OF-023 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 5): `GET /v1/channels` 19/19 with `last_checked_at` + `last_full_success_at`, zero "Checked Never". | None. |
| OF-025 | ALREADY_VERIFIED | LEDGER FIXED (closed file): canonical authored-end + bounded recovery live-verified; git history. | None (git-history FIXED). |
| OF-026 | ALREADY_VERIFIED | LEDGER FIXED (closed file, 2026-11-18): alternate-policy consumer enforced/tested; inert mismatch policy split to OF-183. | None. |
| OF-028 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 1) stale slower search never overwrites newer result; SEARCH_FAILED surfaced. | None. |
| OF-029 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 16): stored-thread-only candidates, retained member detail, bogus id honest. | None. |
| OF-030 | ALREADY_VERIFIED | LEDGER FIXED (closed file, 2026-11-18): every UI alias mirrors to runtime key incl. `include_archived_live`. | None. |
| OF-031 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 15): distinct per-source due times `07:00` / `09:30` EST under one timezone. | None. |
| OF-032 | STILL_OPEN | Guarded real stop/restart PASS (`docs/CORE-RELIABILITY-CHECKS-OCT09.md`). | Remaining pythonw/managed-wrapper stop shapes + reboot durability - maintenance/native-bound. |
| OF-033 | STILL_OPEN (HTTP-state partial on record) | evidence file Batch 18: 17.28s `/v1/search` while `/health` 150/150 pings 200 (p95 86.58ms) - responsiveness leg non-repro; `core.py:3077` `asyncio.to_thread`. | UI-latency leg: fresh semantic search >30s vs `api.ts` 30s timeout - browser/UI-bound (Trigger B). Not double-counted. |
| OF-034 | ALREADY_VERIFIED | LEDGER FIXED (closed file): pre-acceptance guard preserves exact root cap/last delivery/cleanup; git history. | None (git-history FIXED). |
| OF-035 | ALREADY_VERIFIED | LEDGER FIXED (closed file): latest attempt, canonical saved total, neutral storage-busy reporting match installed owner. | None (git-history FIXED; UI-label leg was browser-bound). |
| OF-036 | STILL_OPEN (HTTP-state partial only) | Fresh 2026-11-23 GET `/v1/articles/2121349111941337196`: complete body 35,787 chars / 639 blocks / `full_body_checked_at`; quote-ownership live proof `docs/X-QUOTE-OWNERSHIP-LIVE-OCT10.json`. | Remaining metadata/date/author/Unicode/RTL/nested-quote corpus - browser-bound; HTTP canonical body does not re-execute them. |
| OF-037 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 7): `coverage_state:complete` with real coverage object + verified reason. | None. |
| OF-038 | ALREADY_VERIFIED | LEDGER FIXED (closed file): model-compatible member scores + measured floor; git history. Retrieval-eval leg not live-proven (evidence Batch 5) but row is FIXED. | None (git-history FIXED). |
| OF-039 | ALREADY_VERIFIED | LEDGER FIXED (closed file, installed 2026-11-19): failed Settings mount shows error+Retry, draft survives offline→connected, header reconnects. In PENDING count-correction (on-disk proof, not in the 41; counsel 9.0/9.2 < 9.4). | None for closure; count inclusion is main/Littlebird's call, not a row gap. |
| OF-040 | STILL_OPEN | Held-replay exclusion FAIL-before/PASS-after, installed native Retry/final-staged/competing-replay PASS (`docs/X-DELIVERY-INSTALLED-OCT21.json`, `docs/X-OUTBOX-WRITE-HOLD-LIVE-OCT15.json`). | Physical quota exhaustion, worker/browser restart during unqueued write hold, production descendant-write interruption - browser/native-bound. |
| OF-041 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 5): `/v1/articles/...` 35,787 chars / 639 blocks / `full_body_checked_at`. Fresh 2026-11-23 GET re-confirms. | None. |
| OF-042 | STILL_OPEN | Minimized new-tab 0x0→1000x800 native metrics fix (`docs/X-MINIMIZED-NEW-TAB-PROBE-OCT09.json`). | Scheduled hidden-state recurrence attribution + worker rendering transition - browser-bound. |
| OF-043 | STILL_OPEN | Natural show-more/full 7-member readback PASS (`docs/X-SHOW-MORE-LIVE-OCT09.json`). | Live DOM replacement/recycling/locale/unusual expansion variants - browser-bound. |
| OF-044 | ALREADY_VERIFIED | LEDGER FIXED (closed file): source-scoped settlement excludes player buffering; git history. | None (git-history FIXED). |
| OF-045 | ALREADY_VERIFIED | LEDGER FIXED (closed file): unchanged-height bottom settlement supports verified 200+ traversal; git history. | None (git-history FIXED). |
| OF-046 | ALREADY_VERIFIED | LEDGER FIXED (closed file): bounded final settlement verifies canonical members/authored end; git history. | None (git-history FIXED). |
| OF-047 | STILL_OPEN | 30s online budget passes entry/regression/guards; restored source suite 166 PASS (`docs/X-QUOTED-ARTICLE-THREAD-LIVE-OCT15.jsonl`, `docs/X-EMPTY-BOOTSTRAP-PROBE-OCT15.json`). | Natural repeated outage during full reload, source-error bootstrap, very long outage/watchdog - browser-bound. |
| OF-048 | ALREADY_VERIFIED | LEDGER FIXED (9d03cf3): one atomic vector tuple; source survives encoder outage and item named in run errors (`tests/unit/test_embedding_path_of048.py`). | None. Live natural outage observation is a remaining proof *method*, not a row gap (row is FIXED). |
| OF-049 | ALREADY_VERIFIED | LEDGER FIXED (9d03cf3): generator removed, empty text cannot keep a vector. | None. Clearing legacy placeholder rows needs the one production backfill (already fired Trigger A no-op, remaining 0) - not a row gap. |
| OF-050 | ALREADY_VERIFIED | Active PARTIAL title but **already counted in evidence-41 (Batch 1)**; adaptive candidate preserves full response, 8.7s/21.4s, one failed allocation only; `test_a_long_query_still_counts_every_word`. | None for the counted condition. Residual startup-warm-fires-after-drain verification is a separate named edge, not reclassification. |
| OF-051 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 17): field-bearing path 50/50 `date`, 25 real + 25 literal `"unknown"`, 0 invented. | None. |
| OF-052 | STILL_OPEN | Installed pending/double-click Retry guard, 6 regressions FAIL-before + 52 tests PASS (`docs/SOURCE-RETRY-OWNERSHIP-OCT19.json` offline leg). | Fresh source-run/YouTube cooldown branches, pending route-return, toolbar geometry - browser-bound; no natural retry-eligible state exists (X paused, all YT errors retryable:false). |
| OF-053 | ALREADY_VERIFIED | LEDGER FIXED (CLOSED 2026-11-20): natural daily boundary PASS, byte-exact receipt size=600322048, 5 backups under max_backups=7, snapshot read-only. | None. |
| OF-054 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 7): IANA validator rejects Mars/Olympus, Not/AZone, GMT+99, "". | None. |
| OF-055 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 4): installed tool list has no doubled/leading `@`. | None. |
| OF-056 | ALREADY_VERIFIED | LEDGER FIXED (closed file): ten label/control associations verified in installed AX. | None (git-history FIXED). |
| OF-057 | ALREADY_VERIFIED | LEDGER FIXED; evidence-41 (Batch 1) malformed pagination returns 400 without storage mutation. | None. |
| OF-058 | ALREADY_VERIFIED | LEDGER FIXED (closed file): actual preflight identity/handle comparison drives verified mismatch UI. | None (git-history FIXED). |
| OF-059 | ALREADY_VERIFIED | LEDGER FIXED (closed file): structured failure retains IDB; installed retry commits once. | None (git-history FIXED). |
| OF-060 | **VERIFIED_GONE** | **Live fault injection in sole production Core:** `docs/MODEL-OUTAGE-LIVE-OCT11.json` - controlled encode exception yields HTTP `fault_search` `ok:true`, `degraded:true`, keyword ranks populated; MCP `fault_mcp` shows `[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]` **with results** (no abort); after model recovery `recovered_search` `degraded:false` with real semantic scores. Current source guard: `search.py:234-249` `embed_query` try/except → `None` + `degraded=True`; `search.py:613` keyword branch still runs; `search.py:1210` exposes `degraded`. Fresh 2026-11-23 `POST /v1/search` `degraded:false`. | Core row closed. Named residuals that are separate, NOT this row's failure: browser degraded-UI display leg (`browser_scope: NOTRUN` in that evidence) + ingestion-time encode fault breadth - browser/fault-injection-bound. |

## Counts (truthful)

- **VERIFIED_GONE: 1** - OF-060 (live fault-injection non-repro + current-source guard; residuals named).
- **STILL_OPEN: 17** - OF-001, 002, 003, 004, 005, 007, 008, 009, 021, 032, 033, 036, 040, 042, 043, 047, 052. Each has an exact named test in the "what would close it" column; all are browser / native / reboot / calendar / fault-injection-bound and cannot run under this task's constraints. OF-008/OF-033/OF-036 carry only HTTP-state partials, explicitly not full passes.
- **ALREADY_VERIFIED: 29** - the 28 FIXED/closed rows (011, 020, 023, 025, 026, 028, 029, 030, 031, 034, 035, 037, 038, 039, 041, 044, 045, 046, 048, 049, 051, 053, 054, 055, 056, 057, 058, 059) plus OF-050 (already in the 41). No work needed; no status mutated.

Total = 47 rows, matching the frozen denominator within OF-001..OF-060.

## Honest notes for main integration

1. **No new full count except OF-060.** I did not manufacture passes. The 29 ALREADY_VERIFIED rows are mostly git-history FIXED and are *not* the same as the 41 fresh 11-19 installed-build non-repro count; do not add them to 41. Rows already inside the 41 from this batch: OF-011, 023, 028, 029, 031, 037, 041, 050, 051, 054, 055, 057. OF-039 is on disk with proof but sits in the PENDING count-correction (counsel < 9.4) - not mine to resolve.
2. **OF-033 / OF-039 / OF-086-style handling:** surface-scoped evidence (HTTP-state only) is recorded honestly as partial and not double-counted, consistent with the evidence file's OF-061/OF-154/OF-033 convention.
3. **Could not run:** X/browser race rows (OF-002/003/005/007/021/042/043/047), native/reboot rows (OF-001/009/032), calendar rows (OF-004), and quota/write-hold rows (OF-040) all need the single owned browser stream, a reboot, or a calendar window - explicitly out of scope here. No synthetic DOM was used as evidence.
4. **D-081 respected:** no `ObservedFailures.md` or `LEDGER-VERIFICATION-EVIDENCE.md` edit; no status relabel; no commit/push; no Core restart; no browser/run/UI/code change. Only read-only Core HTTP and local file reads were used.
