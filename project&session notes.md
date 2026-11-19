# Tweet Intelligence - Project & Session Notes

Forward brief. Read this together with `project intelligence.md` (the durable record of intent, design rules and decisions). This root file carries the snapshot, the goals register, the task list, the work-area index, the do-not-revisit register and his working style. Per-area state and next actions live in `work areas\` - one `(notes)` file per area, paired with an `(intelligence)` file. Failure mechanics live in `ObservedFailures.md`; protocol mechanics in `docs\WORKING-PROTOCOL.md`; proposed concerns in `considerations.md`.

**Rule (D-049):** no whackamole. If a task line here starts naming individual failure IDs and their internals, it is in the wrong file. Keep the bird's-eye view of Bharat's actual goals.

## Snapshot

- **Frame:** full codebase transformation (D-048), not failure-by-failure patching. Success = the code became good enough that at least half the 100+ ledger entries are verifiably gone because the code stopped generating them.
- **The product is not the library, and it is not the brief (D-059).** It is the local MCP server as his agents' intelligence layer: his own desktop agents connect, search the archive intelligently and work from it autonomously. Judged by: *does this make his agent able to do real work from this archive without him?*
- **Priority:** MCP retrieval and tool quality > X capture > unattended runs > Core > YouTube > UI honesty > RAM.
- **He does not make operational decisions (D-062).** Restarts, deploys, tuning, defect order, whether a measurement is good enough - the agent decides, verifies and reports. Only irreversible data destruction or a non-derivable business decision (spend, model choice, product direction) stops to ask.
- **Transformation mode is ON** until the D-039/D-048 gate is met and Littlebird confirms turning it off.
- **Documents restructured 2026-11-18:** both root files are now global registers plus an index; each of the seven areas has an `(intelligence)` and a `(notes)` owning file carrying the full section set, including `What "Done" looks like to him & how things are supposed to work` and `All user standards`. Both roots are inside their 65,000 / 35,000 char budgets.
- **Live: the LLM backlog drain is running** through the `agy` provider swap (production stays untouched; Core holds the only DB handle). At 19:31 EST: **all text is done** (short 627, long 235, threads 139/140, articles 12 done + 16 waiting), boxes are the floor at 15 done / 310 pending, `needs_attention` 0 everywhere, gate open, worker alive, rejected posts {ad 82, story 286}, no new error since 18:44:30. Measured rate is **~3.7 min per box** (not 35 s), so ~19 h remains and it finishes unattended across the night. Detail in `work areas\E - retrieval-mcp (notes).md`.
- **The video half and the text half are both verified on the new provider.** A real 301-chunk transcript became 14 Topic Boxes with timestamp ranges (`7mEK5wZHpto`), and an independent Gemini 3.8 audit of 179 backfilled rows passed every content check - keep, do not regenerate. Detail in `work areas\E - retrieval-mcp (notes).md`.
- **Landed 2026-11-18:** OF-176 closed at all four mechanisms; agent loop proven live (~5,000 tokens, `tools/agent_loop_check.py`); batched LLM requests (150 short / 60 long per request, keyed by id); hardening (`e923ea6`); text-first job order (`e1bc93c`); A.1 Pattern 1 wired (`a812d26`); real-feed capture PASS (`d637494`, 23 saved / 0 failed / 4 updated); `agy` provider (`66fc6d1`) + batched, gate-clearing unpark (`b3163e9`); transcript un-park (0 remaining); short-post backlog drained (612 -> 627 done); START no longer calls a busy-but-healthy Core a stranger (`b35f386`).
- **Claude is removed from the pipeline permanently; Littlebird is the permanent brainstorm advisor and the only endorser for the protected MCP/retrieval/manifest set (D-063).** The batched prompt at `%TEMP%\opencode\claude_msg.txt` is cancelled and is never sent. Claude's files remain outside transformation scope (D-051).
- **Timezone:** the machine clock is **GMT-5 (EST)**; Bharat's day is IST. Every schedule is stated with an explicit offset (03:00 EST = 13:30 IST). Changing the machine timezone is his decision - it would move every `schtasks` trigger.
- **Disk:** 5.24 GB free - above the 1 GiB resume floor, near the 5 GiB warn line; verified caches only, never collected data (D-042).
- **He is awake and messaging.** His explicit words outrank Littlebird whenever the two conflict (D-064); technical questions are the agent's own decisions (his 2026-11-18 directive).

## Goals Register

**Explicit:** complete the project end to end without routine stops (D-003/D-035); transform the codebase so the ledger collapses because failures stop happening (D-048); preserve all useful behavior (D-038); keep the documents goal-level and per-area (D-004/D-049); keep working (D-041/D-043); the product is the local MCP intelligence layer (D-059).

**Implicit:** autonomous continuation without repeat approvals; evidence over mechanism (green builds repeatedly coexisted with broken behavior); Littlebird as context authority only where he has not spoken; warranted restructuring only, never cosmetic churn; his time is the currency.

**Done standard** (full text in `project intelligence.md` -> Product Definition & Done Standard): the product is the local MCP intelligence layer his own agents work from - sourced answers across tweets, threads, articles and long videos, and enough tool surface that an agent keeps working without him; the test for every part is "does this replace me opening X?"; non-tradeables are capture fidelity with no silent loss, unattended truthfulness, and evidence over green.

## Goals-driven Tasks

Ordered by product value, not by ledger order. Revisit and rewrite whenever his goals would be better served by a different order.

1. **Finish the backlog drain so the manifest stops being placeholders.** Running live now on the `agy` provider; boxes are the floor (314 one-request videos, a transcript is up to 700k chars), text is ahead of them by design. Measured ~3.7 min per box, so ~19 h from 19:31 EST. Verify `needs_attention` stays 0 and no second per-row park cycle appears (that would reopen OF-177).
2. **Restore production provider settings when the backlog clears:** `provider=http`, `model=gemini-4-hydrogen`, endpoint `.../v1alpha/models/{model}:generateContent`. Whether `agy` stays for daily runs is a business decision (model choice) - ask, do not assume.
3. **One production `backfill-embeddings`** to clear legacy placeholder vectors; then the ceiling step-down 512 -> 384 -> 256 after one clean backup-plus-build cycle, reporting the numbers (Littlebird's condition).
4. **Prove X capture on the real feed** - done once (`d637494`, 23 saved / 0 failed / 4 updated, 22/22 committed ids resolve). Remaining: a long real run proving detail-tab navigation and quoted-thread assembly under load, without disturbing his window.
5. **Prove unattended honesty:** a scheduled morning run that starts, finishes or fails truthfully and retries cleanly from a failed row (NOTRUN).
6. **Keep Core invisible:** cold start and post-reboot as him (first request succeeds, settings applied, no attention), absolute data paths, START idempotency (verified by inspection - four guards, no second Core can spawn) and the false "stranger" report fixed (`b35f386`). The only remaining half is START against an absent Core, which needs a sanctioned stop.
7. **Littlebird's last condition:** one clean backup-window morning cycle with the queue inside budget, and his judgment of the refs.
8. **RAM last** (D-003), and only after the product work is done.
9. **Transformation-mode exit:** when the ledger has collapsed for the right reason, ask Littlebird to confirm turning it off (D-045) and for next goals (D-041). Do not stop.

## Work Area Index

- **A - X source, identity & capture fidelity.** Real-feed sweep PASS today (23 saved, 0 failed, 22/22 ids resolve); journal live as capture truth. Open: long-run proof of detail-tab navigation and quoted-thread assembly; home-feed scope is his call; minimized-window gates NOTRUN. → `work areas\A - X capture (notes).md`
- **B - X run lifecycle, delivery, observation & scheduling.** A.1 three of three shipped (Patterns 3, 2, 1) and pinned by tests; partial-not-failed live. Open: resume still reads the checkpoint object, 35-minute dead-collector watchdog, permanently rejected outbox batches replay. → `work areas\B - run lifecycle (notes).md`
- **C - Core service, storage, config, ownership & startup.** Sole owner, HTTP surface, managed startup, 512 MB ceiling + streaming backstop + eviction, origin middleware, settings quarantine; data paths now proven cwd-independent (7/7 test + changed-cwd live probe). Open: native-host START idempotency, cold-start/post-reboot proof. → `work areas\C - core (notes).md`
- **D - YouTube acquisition, transcripts & policies.** Acquisition, archive and recovery implemented and audited; segment retrieval proven (~218 vs ~7,302 tokens). Open: description coverage (the Area E drain), policy/track variants NOTRUN, blocking decision is his. → `work areas\D - youtube (notes).md`
- **E - Retrieval, embeddings, UI & MCP/LLM (the product).** Loop proven live; no monoculture; one post one source; breaker, index and batching fixes shipped; drain in progress. Open: placeholder vectors, chunk-ref drift, author weighting/topic clustering, research UI. → `work areas\E - retrieval-mcp (notes).md`
- **F - Operations, backups, resources (RAM/disk) & packaging.** Backup proven and verified by row counts, and the automatic daily snapshot is now proven too (219.5 s during an active drain, receipt exact); retention is size-bounded and reserves the archive's 1 GiB floor (`d2df986`, live after next restart). Disk 5.13 GB free. Open: unattended scheduled-backup proof after restart, packaging NOTRUN, RAM deferred. → `work areas\F - operations (notes).md`
- **G - Working protocol, evidence, browser/verification & failure ledger.** Protocol and both documents in force and restructured today; ledger 174 entries (90 FIXED, 70 PARTIAL, 10 Merged, 2 DEFERRED, 2 OPEN). Open: the ledger has not collapsed for the right reason yet. → `work areas\G - protocol (notes).md`

## Do Not Revisit Register

Closed paths (firm): Gemini HTTP-only Start; broad-kill/duplicate Core; longer readiness alone; same-tab Back; temporary collection window; restore/focus a minimized user window; observer restart/exact-anchor requirement; single-job-only volume rule; partial-as-complete / placeholder vectors / queued-as-saved; inbuilt browser trial; unsafe DB limits, prepacking, checkpoint or model-unload shortcuts; one-track shortcuts; isolated inference as installed proof; app-only conduct investigation; append-only history and mandatory orchestration; whole-document dumps into an agent's context; exact post text in a manifest; one description per thread member; a ref per chunk when a box exists; description-only embeddings; hiding unclassified posts; brief features / email push / written edition; polishing the Library as progress; re-arming parked rows; changing the protected MCP set without Littlebird; working the ledger row by row. Reasons in `project intelligence.md` and each area's `(intelligence)` file.

## User Context & Working Style

Depth: high technical depth; assume he knows the project. Proactivity: surface scoped evidence, risks and next steps without being asked; keep working while long processes run. Push-back: challenge assumptions, audit approaches adversarially, never reopen settled paths. Format: concise, easy to understand, evidence-led, specific paths and identifiers. Tone: decisive, autonomous, evidence-governed. Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly. He responds to autonomy, specificity and verified outcomes; he pushes back on mechanism fixation, repetition, and stopping for routine decisions. He judges the product by handing an agent a real problem and watching it work - a passing test suite is invisible to him.
