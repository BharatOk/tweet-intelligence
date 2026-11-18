# Tweet Intelligence - Project & Session Notes

Forward brief. Read this together with `project intelligence.md` (the durable record of intent, design rules and decisions). This file carries only: where each work area stands, what "done" means there, and the next actions in goal terms. Failure mechanics live in `ObservedFailures.md`; gate evidence in `docs/LIVE-INTERACTION-CHECKS.md`; proposed concerns in `considerations.md`. Reference those, never copy them.

**Rule (D-049):** no whackamole. If a task line here starts naming individual failure IDs and their internals, it is in the wrong file. Keep the bird's-eye view of Bharat's actual goals.

## Snapshot

- **Frame:** full codebase transformation (D-048), not failure-by-failure patching. Success = the code became good enough that at least half the 100+ ledger entries are verifiably gone because the code stopped generating them.
- **The product is not the library.** It is (1) memory-answers over MCP and (2) the daily brief - the morning-newspaper pass over his niche so he never opens X. Every task is judged by: *does this replace him opening X?*
- **Priority:** product (answer + brief) > X capture > unattended runs > Core > YouTube > UI honesty > RAM.
- **Transformation mode ON** until the D-039/D-048 gate is met and Littlebird confirms turning it off.
- **The daily brief exists as code, not yet as a surface he can open.** Backend gather/compose, `GET /v1/brief` and the `daily_brief` MCP tool are built and tested; the extension has no view for it and live proof waits on a sanctioned Core restart.
- **LLM model/quota is an open decision, not a bug.** The configured model's free tier is 20 requests/day against ~1,100 queued items.
- **Batch 3 rendering gates are HOLD** - they need Bharat's explicit permission to minimize his app window; Littlebird cannot waive it.
- **Docs reoriented** to goal level under D-049; ledger detail deliberately excluded.
- User is asleep; route clarification and end-of-work decisions to Littlebird (D-041). Do not stop the project.

## Goals Register

**Explicit:** complete the project end to end without routine stops (D-003/D-035); transform the codebase so the ledger collapses because failures stop happening (D-048); preserve all useful behavior (D-038); keep the documents goal-level (D-049); keep working (D-041/D-043).

**Implicit:** autonomous continuation without repeat approvals; evidence over mechanism (green builds repeatedly coexisted with broken behavior); Littlebird as context authority while he is asleep; warranted restructuring only, never cosmetic churn.

**Done standard** (full text in `project intelligence.md` -> Product Definition & Done Standard): the product is the MCP memory-answer plus the daily niche brief; the test for every part is "does this replace me opening X?"; non-tradeables are capture fidelity with no silent loss, unattended truthfulness, and evidence over green.

## Goals-driven Tasks

Ordered by product value, not by ledger order. Revisit and rewrite this list whenever his goals would be better served by a different order.

1. **Build the daily brief.** The one thing the product promises that did not exist. Built 2026-11-18: `backend/tweet_intelligence/brief.py` gathers what actually arrived in the window (long-form posts, articles, threads, videos, plus an honest gap list), `brief_routes.py` serves `GET /v1/brief`, and the `daily_brief` MCP tool renders the same pass for the agent. The deterministic edition cannot fail; the written edition is citation-checked, so a model cannot invent a source and a provider outage downgrades the brief instead of breaking it. Long posts are the body and shorter ones a capped column, so the brief stands in for the whole feed; a thread is told once, with its opening post quoted. Remaining: an app surface (he said "I don't want the harness. I want the app." - a brief reachable only by curl is not that), live proof on the next sanctioned Core restart, then read it as him - would this replace his coffee-and-X scroll?
2. **Make the memory-answer trustworthy end to end.** Prove the MCP path on his real questions, not fixtures: intent -> search cone -> budgeted evidence pack -> cited answer -> expandable source.
3. **Close the LLM quota decision** with Littlebird/Bharat, then drain the backlog so summaries and boxes are real rather than pending.
4. **Long-video segment retrieval.** His stated top YouTube concern: find the moment inside a ~290k-character transcript. Unbuilt.
5. **Prove X capture on the real feed** - the long-form articles and quote-posts he actually reads - and let any remaining capture failure be visible rather than silent.
6. **Prove unattended honesty:** a scheduled morning run that starts, finishes or fails truthfully, and retries cleanly from a failed row.
7. **Keep Core invisible:** restart, first request succeeds, settings intact, no attention required.
8. **RAM last** (D-003), and only after the product work is done.

## Work Area A - X source, identity & capture fidelity

**What done looks like to him:** he picks any post, long post, thread or X article from his real feed and the archive has the whole authored thing, ending where the author ended, with quotes and parents intact - or an explicit marked gap.

**All user standards:** full authored content and verified end/parent/quote identity (D-025); expansion detected by user-facing text (D-026); explicit partial coverage over optimistic complete; outage pauses budgets (D-027). When something genuinely could not be captured the app says so plainly instead of pretending - he prefers a marked partial over both a failed run and a fake complete. One owned reusable detail tab; the timeline document is never navigated away. Identity is canonical (status id + author), never positional. Stable counts prove settlement, never completeness on their own.

**Status:** the solved majority is real and audited (204 committed roots, parent/vector/completeness audits). Very tall articles now capture to their authored end - verified live 2026-11-18 on the previously failing ~36k-character article (639 blocks, closing line present). The remaining risk class is different: detail-tab navigation and quoted-thread assembly under load. Ledger owns the specifics.

**Next actions:** run the real-feed capture pass and judge it as him - "is anything I can see on X missing from here?" Record any genuine gap in the ledger and move on; do not descend into per-item repair.

## Work Area B - X run lifecycle, delivery, observation & scheduling

**What done looks like to him:** it runs in the morning without him; the record he returns to is truthful; a failed row stays failed and a linked retry continues from the committed cursor.

**All user standards:** immutable terminal rows + linked retry (D-022); pause preserves and resumes the same run (D-021); one browser stream (D-023); 200+ roots preserved (D-020); saved stop is a complete overlap (D-024). Truthful state on return - what was collected, skipped, failed and why - and no silent restart or re-scrape, his most-hated class. Counts stay separated by meaning (roots/examined/processed/new/updated/archive) so "saved" can never be confused with "delivered". Dispatch is per source, so a YouTube failure cannot swallow an X run.

**Status:** dispatch, scheduling, pause/resume, ACK/checkpointing and delivery are implemented and largely evidenced. Interruption mid-write and the rendering transition are the open edges.

**Next actions:** (1) resume the reproduction batches that do not need his window; (2) verify interruption and rendering-transition honesty; (3) genuine >25-record and production mid-write gates. Use `opencode/beam` for verification and keep parallel offline work going (D-043).

**Hold:** the minimized-window rendering gates. They require Bharat's explicit permission; Littlebird denied waiving it. Do not fabricate permission and do not ask Littlebird to waive.

## Work Area C - Core service, storage, config, ownership & startup

**What done looks like to him:** reboot, and it is simply there - answering in seconds, settings applied, archive intact, nothing asking for attention.

**All user standards:** Core is the sole DuckDB owner (D-028); never restart a healthy Core (D-032); verify port 3010 identity before any stop; a wrapped I/O error is not a lock; settings survive transient read failures. Invisible means: he turns the machine on and it is there, the first request succeeds rather than answering "busy", his settings are applied, the archive is intact, and nothing asks for attention. Expensive derived work belongs to startup, never to the first user request.

**Status:** reliable owner and HTTP surface; managed startup exists; the LLM layer is live and serving. Startup ordering was a real product defect - heavy derived work used to land on the first request and make the app's opening call answer "busy" - and is now fixed by moving derived columns to startup and delaying the index warm.

**Next actions:** verify cold start and post-reboot behavior as him (first request succeeds, no attention needed); keep the sanctioned-restart preconditions intact; leave pinned-origin cold start and installed unattended/power behavior for the operations pass.

## Work Area D - YouTube acquisition, transcripts & policies

**What done looks like to him:** tracked channels are fully transcribed without browser tabs, honoring policy, and he can find the moment inside a long video with a timestamp.

**All user standards:** isolated API worker only (D-029); no acquisition tabs (D-030); full parents/raw cues/hash/track/end/spans/vectors; staging retained until ACK; translation never substitutes for the requested language. Policies: 45/channel, `en`, Shorts excluded, live included. He must be able to ask "what did they say about X" and get the actual segment with a timestamp, not a summary of the whole video. Unavailable is an honest answer - no captions, wrong language and premieres are reported, never retried forever; source blocks trigger cooldown, not endless attempts.

**Status:** acquisition, archive and recovery are implemented; full parents/cues/chunks/vectors audited. The product capability - segment retrieval - is unbuilt.

**Next actions:** (1) build long-video segment retrieval, since it is his stated concern and a genuine "ask my archive" win; (2) exercise the unverified policy/track variants and honest-unavailability paths without needing him present.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product)

**What done looks like to him:** he asks his agent a question and gets a tight, sourced, expandable answer from his archive; and every morning a brief is waiting that means he never opens X.

**All user standards:** budgeted, cited evidence packs (D-031); verified parents/spans/model/cross-kind retrieval, no placeholder vectors; filters precede ranking; the Library is a storage-verification view and is not to be polished. The answer reads like an assistant answering from memory - short, sourced, expandable, never a wall of context - and the morning brief reads like a newspaper for his niche. Every claim carries an addressable ref so it can be expanded on demand. The test for every part is his own: does this replace me opening X?

**Status:** the LLM layer, in-memory vector index, manifest-first retrieval, rejected-posts store, topic boxes and the LLM settings card are integrated and green. Semantic transcript search is live-verified. The daily brief now exists as code: deterministic gather + citation-checked written edition + `GET /v1/brief` + `daily_brief` MCP tool, covered by eight tests including the two honesty properties (invented citations dropped, provider failure downgrades to the plain edition). It has no app view yet and is not live-proven because a healthy Core is never restarted for convenience.

**Next actions:** (1) live-prove `GET /v1/brief` on the next sanctioned Core restart and read the output as him; (2) prove the memory-answer on his real questions; (3) resolve the model/quota strategy with Littlebird so summaries and boxes become real; (4) leave conditional UI cascades and degraded states for the honesty pass.

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

**What done looks like to him:** he never thinks about it - backups restore, disk never nears critical, the machine is not quietly consumed.

**All user standards:** independent backup snapshots; verified-reclaimable caches only when disk is needed (D-042); RAM last and never at the cost of retrieval or concurrency (D-003). Thresholds: stop 512 MiB, resume 1 GiB, warn 5 GiB. A backup that has never been restored is a rumour, so verification writes its row counts. Disk never approaches critical, and the app never quietly eats his machine.

**Status:** archive-scale backups are proven live and verified by row counts; disk is healthy after cache cleanup; packaging and the whole-family RAM target remain open and deferred by design.

**Next actions:** keep the backup restore proof current; leave RAM and packaging until the product work is done.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

**What done looks like to him:** he never watches this work; he only sees its absence of noise - a near-empty ledger, honest NOTRUNs with named reasons, failures that stopped accruing, and nothing in the app telling him a comfortable lie.

**Status:** ledger protocol and browser discipline are mature; this transformation is governed here.

**All user standards:** D-001/D-004/D-008-D-010/D-014-D-016/D-040/D-044-D-050 - the ledger is read for patterns and never worked row by row; a fix counts only when installed behaviour changes and the failure stops accruing; never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly; read a requested file whole in the main session; stage named files only and push each intended change; one browser stream with the user's x.com/home tab untouched; "Allow remote debugging?" at most once per workday, auto-clicked, never manual; browser-use timeouts >= 900000 ms; ask Littlebird before any higher-risk action and for all context and next-step questions, always in default mode, never max; counsel check at load-bearing conclusions.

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
