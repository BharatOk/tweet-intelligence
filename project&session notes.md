# Tweet Intelligence - Project & Session Notes

Forward brief. Read this together with `project intelligence.md` (the durable record of intent, design rules and decisions). This file carries only: where each work area stands, what "done" means there, and the next actions in goal terms. Failure mechanics live in `ObservedFailures.md`; gate evidence in `docs/LIVE-INTERACTION-CHECKS.md`; proposed concerns in `considerations.md`. Reference those, never copy them.

**Rule (D-049):** no whackamole. If a task line here starts naming individual failure IDs and their internals, it is in the wrong file. Keep the bird's-eye view of Bharat's actual goals.

## Snapshot

- **Frame:** full codebase transformation (D-048), not failure-by-failure patching. Success = the code became good enough that at least half the 100+ ledger entries are verifiably gone because the code stopped generating them.
- **The product is not the library, and it is not the brief (D-059).** It is the local MCP server as his agents' intelligence layer: his own desktop agents connect and can intelligently search this archive and autonomously work from it on his behalf. He corrected this on 2026-11-18: "I do not want an automated daily brief. That's wrong." Every task is judged by: *does this make his agent able to do real work from this archive without him?*
- **Priority:** MCP retrieval and tool quality > X capture > unattended runs > Core > YouTube > UI honesty > RAM.
- **He does not make operational decisions (D-062).** Restarts, deploys, tuning constants, which defect is next - mine to decide, mine to verify, mine to report. Never hand one back to him or call it "his call". Only an irreversible data-destroying action, or a business decision that cannot be derived from his goals, still stops to ask.
- **Transformation mode ON** until the D-039/D-048 gate is met and Littlebird confirms turning it off.
- **The brief is parked, not sentenced (D-059 as amended).** `/v1/brief` and the `daily_brief` MCP tool still exist and stay - the tool is inside the D-063 protected set and is still product surface. What is closed is *brief work*: no email push, no written edition, no brief polish. The UI's `#/brief` landing route was removed (`653f140`) because the brief is not the landing surface. Never delete `brief.py`/`brief_routes.py`/`daily_brief`.
- **Claude's files are outside transformation scope but may be surgically edited (D-051).** Two zips verified: `files.zip` (research layer, 10 files) and `files2.zip` (LLM/index layer, 6 files). `manifest.py` is byte-identical; `llm_queue.py` and `vector_index.py` in the zip are **newer than what was ever integrated**, so the zip is the baseline, not commit `1a298ab`. `FEATURES-1-2.md`, `INTEGRATION.md` and `existing-files.patch` restored under `docs/claude-handoff/`. Full inventory: `docs/CLAUDE-AUTHORED-SCOPE.md`.
- **Claude is removed from the pipeline permanently (2026-11-18, direct directive); Littlebird is the permanent brainstorm advisor (D-063 as amended).** No change to the protected MCP/retrieval/manifest set (`mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py`, `llm*.py`) without a brainstorm with Littlebird first. The five pre-rule defect fixes also revert unless Littlebird endorses them (D-055 amended) - no "not in dispute" exemption. The batched Claude prompt at `%TEMP%\opencode\claude_msg.txt` is **cancelled** and must not be sent; its §8 backup-window evidence and §9 OF-177 analysis stay valid as inputs for Littlebird. Claude's files remain outside transformation (D-051).
- **Littlebird's rulings are in** (18:58 UTC, new chat `d2e33f47-19e2-4054-b4bd-a57855203492`): keep OF-176 (endorsed); divergence 1 = `invalidate` + a `json_exists` count backstop; divergence 2 = accept per-term signature **only if a concurrent-writer test passes**; divergence 3 = three separate commits; empty-snapshot = ship option 1 + option 3 together first, option 2 after. Her "done" for the MCP layer: never an empty/silent answer, never a monoculture, the unattended loop inside budget with Bharat judging the refs, `research.py`'s answer path wired as the product, one clean backup-window morning cycle.
- **Littlebird's A.1 ordering (19:43 UTC, same thread):** Pattern 3 (stopped / stopped-unacknowledged / lost) first, then Pattern 2 (typed dispatch outcomes), then **only Pattern 1's prerequisite** - new files, no change to the live capture write path in this window. Typed outcomes come before the journal because the journal wants them as its event vocabulary. Her reasoning for Pattern 3 first: a lost run can wear a stopped costume, which is the comfortable-lie class in capture form, and it changes only what the system *says*, not what it captures. **She also rejected deleting the brief surface** - D-059 parks the brief, it does not sentence it (see the D-059 amendment).
- **The empty-index window is measured, fixed and shipped (`c5ecf50`).** On a copy of production, a cold `snapshot()` returned **0 sources** while a real backup held `HEAVY_WORK`; the same build without the lock finished in **17 s with 2,089 sources**, and the backup still completed and verified. So the index no longer takes the lock (option 1), and a failed rebuild is never reported as an empty archive: the last good snapshot is served flagged `stale`, or `IndexUnavailable` is raised when there is nothing to serve (option 3). `manifest.search`, `manifest.narrow`, `research.research` and `archive_status` all say so explicitly. **Option 2 also shipped (`52fca6c`)** as `_HeavyDb`: `HEAVY_WORK` is taken per statement, never across the 180 s `call_llm` window; Littlebird confirmed (g) that this is what she meant and asked for one live re-measurement under active queue load (`tools/queue_load_backup_window_check.py`).
- **The manifest is mostly placeholders.** Queue audit (read-only, verified backup): 789 failed tweets / 441 null-pending, 25 failed articles, 134 failed threads, 314 box-failed transcripts; only ~11 Topic Boxes and zero summaries ever completed. All failures are parked on Gemini's real `retryDelay` until 03:00 EST. 1,282 items quota-blocked, ~20 requests/day available.
- **Transformation map complete for Areas A-F** at docs/TRANSFORMATION-MAP.md: per-file rebuild/keep/delete with the failure class each verdict removes, ordered A X capture -> B run lifecycle -> esearch.py\ answer path -> brief surface -> D YouTube -> F. Verdicts: A.1 \worker.ts\ rebuild the state machine; B.1 \core.py\ rebuild structure; B.2 \scheduler.py\ rebuild the finalizer; B.3 \db_owner.py\ keep + split \HEAVY_WORK\; B.4 epository.py\ rebuild the embedding path; B.5 \paths.py\/\config.py\ keep; C.1 rebuild the ranking core keeping both output shapes; D.1 rebuild discovery only; E rebuild the queue scheduler half; F rebuild the app shell keeping view internals; brief surface delete.
- **Coverage is 92% (158 of 171 ledger entries)**, up from 84% after a bookkeeping correction: 80 FIXED + 78 PARTIAL/OPEN structurally claimed (83 unique claims, 93 summed, 10 overlaps). Of the 91 not-yet-fixed entries, 78 (86%) have a named rebuild that removes their generator. Only **two** entries are genuinely unassigned: OF-071 and OF-108 (installer/packaging - explicitly outside Areas A-F). The earlier 30-unassigned figure was wrong; 10 of them are merged duplicates in the ledger own Merged column. Two roots are this project's own, and both are now fixed: **OF-177** (`e8b75a3`) and **OF-178** (`22f988a`).
- **OF-177 fixed and live (`e8b75a3`), 2026-11-18.** Littlebird endorsed (a)-(d) with two additions (terminal must be operator-reversible; content-shaped failures are terminal at first failure) and said do **not** re-arm the 1,282 rows. Now: one in-memory provider gate, rows stay pending with `ai_error`/`box_error` and the stored `retry_after` as the durable backstop (a cold restart costs one probe call), a real attempt ceiling that goes `terminal`, `requeue_terminal` + `POST /v1/llm/requeue` as the way back, `PermanentJobError` for content-shaped conditions, and `queue_status` reporting pending / waiting / needs_attention / done with the gate as a banner. Core restarted and now reports `waiting: 314 boxes / 612 short / 230 long / 139 threads / 28 articles`, `provider_gate.paused: false`. Live gate: the 03:00 EST wake.
- **OF-179 fixed and live (`455a625` + `a7ed8d5`), 2026-11-18.** The product was down ~40 minutes: every cold index build OOMed on the transcripts freshness check (`json_exists(chunk_spans,'$[0].method')` needs ~169 MiB of operator memory over 38 MB of spans) and every search answered SEARCH UNAVAILABLE - honestly, never with an empty answer. Ceiling 256 -> 512 MB, then the endorsed permanent shape: a streaming backstop `COALESCE(sum(length(CAST(chunk_spans AS VARCHAR))), 0)`, threshold-gated eviction before a freshness check (75% of the ceiling; unconditional would flush the pool under every 3-second search), and the `duckdb_memory()` tags kept in the warning. Live after a cold restart: build completes, 0 OOM warnings, pool 238.2/488.2 MiB, `agent_loop_check` PASS, `segment_retrieval_check` PASS. Evidence `docs/INDEX-OOM-EVIDENCE.txt`. Her condition still open: step the ceiling down 512 -> 384 -> 256 after one clean backup-plus-build cycle.
- **Long-video segment retrieval is struck as a project (Littlebird, 2026-11-18 21:30 UTC).** She had ordered it last believing it was unbuilt; live proof showed a timestamped moment for ~218 tokens vs ~7,302 for the whole video. The gap is description coverage = the quota backlog. She ordered the remaining work as: drain the backlog, with A.1 Pattern 1's prerequisite filling gaps, B.4 after.
- **The quota one-pager is written for him: `docs/QUOTA-ONE-PAGER.md`.** Audited: 1,324 rows waiting, ~775-800 provider calls, ~20 free requests/day -> ~40 days, single-digit dollars if paid. Recommendation (a) paid Flash key; fallback (c) boxes-only scope cut. The decision is his (spend / model choice, D-062) - not Littlebird's and not mine.
- **Timezone:** the machine clock is **GMT-5 (EST)**; Bharat day is IST. Every schedule must be stated with an explicit offset (03:00 machine-local EST = 13:30 IST). Changing the machine timezone is his decision - it would move every \schtasks\ trigger.
- **LLM model/quota is an open decision, not a bug.** The configured model's free tier is 20 requests/day against ~1,100 queued items.
- **Batch 3 rendering gates are HOLD** - they need Bharat's explicit permission to minimize his app window; Littlebird cannot waive it.
- **Docs reoriented** to goal level under D-049; ledger detail deliberately excluded.
- **OF-176 fixed and live (2026-11-18).** Core was restarted (idle, `active_runs: []`) and now runs the fix. Live MCP `search` over SSE on his three real questions returns 3+ families every time: {5 video, 2 post, 1 article}, {4 video, 1 post, 2 article, 1 thread}, {3 video, 2 topic box, 2 post, 1 article}. Live `/v1/search` returns 4 kinds on all three. Nothing video-only remains.
- **OF-176 mechanism (4) fixed and live (2026-11-18): one X post is one row.** A long post is archived both as `tweet:<id>` and `article:<id>` with identical text (13,954 vs 14,089 chars, only the URL differs). Measured on the live MCP `search` over SSE, 6 queries x 8 rows: **before = 3 of 6 queries carried a cross-kind duplicate, 32,589 tokens wasted; after = 0 and 0**, rows still 48 because freed slots refill with distinct sources. Worst case was 4 of 8 rows on 2 sources; it now reports `4 duplicate rows hidden`. Mechanism (3), the fusion weights, is now **measured and closed**: the keyword branch turned out to be the only length-neutral signal, so it counterbalances the semantic branch's length bias. Live MCP, six questions, one constant per arm: lexical 0.35 → 5.83 distinct authors (video dominance up), 1.0 → 6.33, 1.3 → 6.50 with more self-repetition (noise). Equal weights retained and the baseline reproduced to the digit. On the REST pool `0.85/0.15` does beat `0.7/0.3` (authors 4.33 → 5.00, head similarity 0.614 → 0.632), but that is the Library UI and would add a third constant; filed for the one-core rebuild, not applied.
- **`rel` is per-query normalised, so a nonsense question still reads `rel 1.0`.** Measured: "kubernetes cluster autoscaling" returned 8 rows at absolute similarity 0.22-0.41 with `rel 1.0` on top - the same "confident answer from an unchecked state" class as OF-178/OF-154. `narrow` already prints `best sem`; `search` now prints it too, which is an honesty fix, not a cutoff, so name/keyword queries cannot false-alarm.
- He is awake and messaging; route ambiguity to him directly while he is present, and to Littlebird when he is away (D-041/D-052). Do not stop the project. **His explicit words in this chat outrank Littlebird whenever the two conflict (D-064)** - she owns context only where he has not spoken to the point.
- **Screen-off is not a blocker (D-057).** Windows Harness drives both apps with the screen dark: `delivery="background"` for anything that does not need text, and for Chromium text the working path is `win.see` then foreground `win.paste` with the window held in front, then `win.key("enter")`. Claude is a Store app (`Claude_pzs8sxrjxfjjc!Claude`), not an installed exe; its chat "Project folder file access" is where its review happens.

## Goals Register

**Explicit:** complete the project end to end without routine stops (D-003/D-035); transform the codebase so the ledger collapses because failures stop happening (D-048); preserve all useful behavior (D-038); keep the documents goal-level (D-049); keep working (D-041/D-043).

**Implicit:** autonomous continuation without repeat approvals; evidence over mechanism (green builds repeatedly coexisted with broken behavior); Littlebird as context authority while he is asleep; warranted restructuring only, never cosmetic churn.

**Done standard** (full text in `project intelligence.md` -> Product Definition & Done Standard): the product is the local MCP intelligence layer his own agents work from - sourced answers across tweets, threads, articles and long videos, and enough tool surface that an agent can keep working without him; the test for every part is "does this replace me opening X?"; non-tradeables are capture fidelity with no silent loss, unattended truthfulness, and evidence over green.

## Goals-driven Tasks

Ordered by product value, not by ledger order. Revisit and rewrite this list whenever his goals would be better served by a different order.

1. **Make the MCP layer the product it is meant to be.** The answer must span the whole archive, not one kind. ~~Live failure (OF-176): all three of his real questions come back YouTube-dominated - one is 20 videos out of 20.~~ **Ranker fixed 2026-11-18, and the loop is proven live**: an agent chained `search -> pull -> narrow -> follow-up` on a real GTM problem against the running server, unattended, for ~5,000 tokens in total (`tools/agent_loop_check.py`; evidence in `docs/AGENT-LOOP-LIVE-2026-11-18.txt`). Littlebird has endorsed everything the fix left open and is the only advisor now (Claude removed permanently). Shipped since: empty-index options 1+3 (`c5ecf50`), divergence 1 (`6619862`), option 2 (`52fca6c`), OF-177 (`e8b75a3`), OF-178 (`22f988a`), B.4 (`9d03cf3`), OF-179 (`455a625` + `a7ed8d5`). Her remaining order: A.1 Pattern 1's prerequisite (done, `764e60e`), B.4 (done, `9d03cf3`), and **"drain the backlog" is the only thing left** - she struck long-video segment retrieval as a project after live proof it already works. No further change to the protected set without her.
2. **Close the LLM quota decision, then drain the backlog.** `docs/QUOTA-ONE-PAGER.md` is written and is his to decide (spend / model choice / scope cut - D-062). Audited live: 1,324 rows waiting (314 boxes, 612 short, 230 long, 139 threads, 29 articles), 11 boxes done, ~775-800 provider calls at 10-per-batch for short posts, ~20 free requests/day -> ~40 days, single-digit dollars if paid. Everything else in the project is done except this and the items below.
3. ~~**Long-video segment retrieval.**~~ **Struck as a project 2026-11-18 (Littlebird, on live proof).** The mechanism works: a search returns a timestamped segment and pulling it costs ~218 tokens against ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS). What is missing is the description on each row - the quota backlog, item 2. A first-class "find the moment" surface is noted as small polish for after the gate, not queued.
4. **Prove X capture on the real feed** - the long-form articles and quote-posts he actually reads - and let any remaining capture failure be visible rather than silent.
5. **Prove unattended honesty:** a scheduled morning run that starts, finishes or fails truthfully, and retries cleanly from a failed row.
6. **Keep Core invisible:** restart, first request succeeds, settings intact, no attention required.
7. **RAM last** (D-003), and only after the product work is done.

## Work Area A - X source, identity & capture fidelity

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area A definition in `project intelligence.md`:
- PASS - full authored capture to the authored end on the hardest class: the ~36k-character article captured live 2026-11-18 (639 blocks, closing line present); 204 committed roots; parent/vector/completeness audits green.
- NOTRUN - the real-feed sweep judged as him: "is anything I can see on X missing from here?"
- FAIL - nothing established as standing; the residual risk class is detail-tab navigation and quoted-thread assembly under load.

**All user standards.** Enforced per the Area A list in `project intelligence.md`; no deviation recorded this session. Live watch item: a capture failure still fails loudly rather than degrading into a shorter row, and the extension trusts only its own pinned origin.

**Next actions:** run the real-feed capture pass and judge it as him - "is anything I can see on X missing from here?" Record any genuine gap in the ledger and move on; do not descend into per-item repair.

## Work Area B - X run lifecycle, delivery, observation & scheduling

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area B definition in `project intelligence.md`:
- PASS - dispatch, scheduling, pause/resume, ACK/checkpointing and delivery implemented and largely evidenced; per-source dispatch keeps a YouTube failure from swallowing an X run.
- PASS - **a productive run that loses items now finishes `partial`, not `failed`** (`d40ba7a`). The live case: a run saved 71 items, one unverifiable thread member failed, and the whole run terminalised as `failed` - the failure erased the success. His standing preference is a marked partial over a failed run; the failed item stays in the run's errors and the committed cursor keeps the linked retry able to re-attempt it. A run that saved nothing still fails.
- NOTRUN - interruption mid-write, the rendering transition, the genuine >25-record gate and a production mid-write.
- FAIL - nothing established; the truthful-state-on-return bar is the one he judges hardest, so these gates are not optional.

**All user standards.** Enforced per the Area B list in `project intelligence.md`; no deviation recorded this session. Live watch item: no silent restart, no re-scrape, no recount, and counts never let "saved" pass for "delivered".

**Next actions:** (1) resume the reproduction batches that do not need his window; (2) verify interruption and rendering-transition honesty; (3) genuine >25-record and production mid-write gates. A.1 is partly shipped: Pattern 3 (`3a3f2bf`), Pattern 2 (`e3c3de8`), and Pattern 1's prerequisite (`764e60e`, `extension/src/runJournal.ts`, **not wired** - `worker.ts` is untouched by design). Use `opencode/beam` for verification and keep parallel offline work going (D-043).

**Hold:** the minimized-window rendering gates. They require Bharat's explicit permission; Littlebird denied waiving it. Do not fabricate permission and do not ask Littlebird to waive.

## Work Area C - Core service, storage, config, ownership & startup

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area C definition in `project intelligence.md`:
- PASS - sole owner, HTTP surface, managed startup, live LLM layer; derived work moved to startup and the index warm delayed, so the app's opening request no longer answers "busy".
- NOTRUN - cold start and post-reboot behaviour judged as him (first request succeeds, nothing asks for attention); pinned-origin cold start; installed unattended/power behaviour.
- FAIL - none established.

**All user standards.** Enforced per the Area C list in `project intelligence.md`; no deviation recorded this session. Live watch item: a healthy Core is never restarted for convenience, and a wrapped I/O error is never accepted as proof of a lock.

**Next actions:** verify cold start and post-reboot behavior as him (first request succeeds, no attention needed); keep the sanctioned-restart preconditions intact; leave pinned-origin cold start and installed unattended/power behavior for the operations pass.

## Work Area D - YouTube acquisition, transcripts & policies

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area D definition in `project intelligence.md`:
- PASS - acquisition, archive and recovery implemented; full parents/cues/chunks/vectors audited.
- FAIL - the product capability he actually asked for: "what did they say about X" returning the segment with a timestamp. Unbuilt.
- NOTRUN - unverified policy/track variants and the honest-unavailability paths.

**All user standards.** Enforced per the Area D list in `project intelligence.md`; no deviation recorded this session. Live watch item: unavailable is reported as unavailable, never fabricated as ready and never retried forever.

**Next actions:** (1) build long-video segment retrieval, since it is his stated concern and a genuine "ask my archive" win; (2) exercise the unverified policy/track variants and honest-unavailability paths without needing him present.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product)

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area E definition in `project intelligence.md`. The end-to-end test is his own: a GTM problem like a 0.6%-reply-rate campaign handed to an agent, which frames angles, runs `search -> pull -> narrow`, reads only what matters, and works the problem without flooding its context. Intent and content rules: `docs/PRODUCT-INTENT-MCP.md`.
- PASS - LLM layer, in-memory vector index, manifest-first retrieval, rejected store, topic boxes and the settings card integrated and green; semantic transcript search live-verified. The brief surfaces (`/v1/brief`, `daily_brief`, `#/brief`) exist and are live-proven, but nothing is owed to them (D-059).
- PASS - **retrieval coverage (OF-176, fixed 2026-11-18).** The memory-answer used to return YouTube for every real question - one was 20 videos out of 20 with zero tweets, while the same query matched 174 tweets, 119 threads and 28 articles. Cause was the ranker, not the archive: each branch was cut by score alone, and a video-heavy archive made every other kind unreachable before ranking started. `search.py` `_branch_ranks` now floors every kind present; `manifest.py` `_chunk_order` + `_select_balanced` floor every family, with `WEAK_FAMILY_REL = 0.35` so a far-below-top row is not padded in. Verified on a copy of production: his three questions return 4 kinds each, zero video-only results. Fusion weights and content-hash dedupe were left alone on purpose - separate defects, and touching them now would confound the measurement.
- FAIL - the configured model's free quota (20 requests/day) cannot serve ~1,148 queued items; the strategy is his decision, not a code question.

**Deferred one-time task - production Gemini configuration (Bharat, 2026-11-18).** The production build must ship with Gemini configured (his words: "Gemini hydrogen"). This happens only *after the project is complete*, and only once there is a huge backlog of saved entries. It is then done manually by me using Antigravity Gemini 3.8 subagents as a one-time backfill - not an automated pipeline, not a recurring job. Save it for later: do not start it now, and do not treat the current free-quota model as the final production choice.

**All user standards.** Enforced per the Area E list in `project intelligence.md`; no deviation recorded this session. Live watch item: no invented citation, no unverifiable answer presented as an answer, and no feature that needs him to supervise it. **D-051/D-054a: this whole area is Claude's protected set** - `mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py` and the `llm*.py` layer are never transformed; an edit is surgical, targets a named defect, and happens only when it is genuinely better for his goals. **Claude is removed from the pipeline permanently (2026-11-18); Littlebird is the permanent brainstorm advisor and the only endorser (D-063 as amended).**

**Next actions:** (1) **long-video segment retrieval last** (Littlebird f: his area ranking outranks his ranking within YouTube); (2) resolve the model/quota strategy with Littlebird so summaries and boxes become real; (3) run one production `backfill-embeddings` to clear the legacy placeholder vectors OF-049's old generator stored; (4) leave conditional UI cascades and degraded states for the honesty pass. Shipped and no longer on this list: B.4 (`9d03cf3`), OF-177 (`e8b75a3`), option 2 (`52fca6c`), divergence 1 (`6619862`), options 1+3 (`c5ecf50`).

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area F definition in `project intelligence.md`:
- PASS - archive-scale backups proven live and verified by row counts (latest `backup_20261118_152136_394847.duckdb`); disk healthy at 9.71 GB free after verified cache cleanup.
- NOTRUN - packaging, and the whole-family RAM target (deferred by design, last in the D-003 order).
- FAIL - none established.

**All user standards.** Enforced per the Area F list in `project intelligence.md`; no deviation recorded this session. Live watch item: a backup that has not been restored is a rumour, and nothing but verified reclaimable caches is ever cleared.

**Next actions:** keep the backup restore proof current; leave RAM and packaging until the product work is done.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area G definition in `project intelligence.md`:
- PASS - ledger protocol, browser discipline and the two-document structure; this transformation is governed here, and both files now carry the detailed per-area subsections.
- NOTRUN - the absence-of-noise test itself: the ledger has not yet collapsed for the right reason.
- FAIL - none established; the standing risk is a green build being read as a fix.

**All user standards.** Enforced per the Area G list in `project intelligence.md`; no deviation recorded this session. Live watch item: never claim live PASS from builds, fixtures, flags or counts, and never work the ledger row by row. **Advisor protocol: Littlebird only, default mode, one batched prompt per exchange (D-050/D-056); Claude is never consulted and its cancelled prompt is never sent.**

**Next actions:**
1. Keep `ObservedFailures.md` honest but peripheral: record what is real, retire only what is proven, and read it for patterns - never work it row by row (D-049).
2. Commit and push each intended change, staging named files only; the working tree carries extensive pre-existing dirty work plus pure CRLF noise from `core.autocrlf=true` - never mass-stage.
3. On checkpoint: extraction script (D-046), incremental skill update, then read both documents.
4. Keep the higher-risk forbiddens: no killing browser_harness, no `browser-use --reload`, no user-tab touches, no second DuckDB owner, no direct production DB opens, no history rewrites.
5. Run the counsel check at load-bearing conclusions before implementing.
6. When the reachable work is done and the ledger has collapsed for the right reason, ask Littlebird to confirm turning transformation mode off (D-045) and for the next goals (D-041). Do not stop.

## Do Not Revisit Register

Closed paths (firm): Gemini HTTP-only Start; broad-kill/duplicate Core; longer readiness alone; same-tab Back; temporary collection window; restore/focus a minimized user window; observer restart/exact-anchor requirement; single-job-only volume rule; partial-as-complete / placeholder vectors / queued-as-saved; inbuilt browser trial; unsafe DB limits, prepacking, checkpoint or model-unload shortcuts; one-track shortcuts; isolated inference as installed proof; app-only conduct investigation; append-only history and mandatory orchestration. Reasons in `project intelligence.md` Work Area G.

## User Context & Working Style

Depth: high technical depth; assume he knows the project. Proactivity: surface scoped evidence, risks and next steps without being asked; keep working while long processes run. Push-back: challenge assumptions, audit approaches adversarially, never reopen settled paths. Format: concise, easy to understand, evidence-led, specific paths and identifiers. Tone: decisive, autonomous, evidence-governed. Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly. He responds to autonomy, specificity and verified outcomes; he pushes back on mechanism fixation, repetition, and stopping for routine decisions.
