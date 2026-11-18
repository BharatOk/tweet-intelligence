# Tweet Intelligence - Project & Session Notes

Forward brief. Read this together with `project intelligence.md` (the durable record of intent, design rules and decisions). This file carries only: where each work area stands, what "done" means there, and the next actions in goal terms. Failure mechanics live in `ObservedFailures.md`; gate evidence in `docs/LIVE-INTERACTION-CHECKS.md`; proposed concerns in `considerations.md`. Reference those, never copy them.

**Rule (D-049):** no whackamole. If a task line here starts naming individual failure IDs and their internals, it is in the wrong file. Keep the bird's-eye view of Bharat's actual goals.

## Snapshot

- **Frame:** full codebase transformation (D-048), not failure-by-failure patching. Success = the code became good enough that at least half the 100+ ledger entries are verifiably gone because the code stopped generating them.
- **The product is not the library.** It is (1) memory-answers over MCP and (2) the daily brief - the morning-newspaper pass over his niche so he never opens X. Every task is judged by: *does this replace him opening X?*
- **Priority:** product (answer + brief) > X capture > unattended runs > Core > YouTube > UI honesty > RAM.
- **Transformation mode ON** until the D-039/D-048 gate is met and Littlebird confirms turning it off.
- **The daily brief is live.** `GET /v1/brief` answers 200 on his real archive, ranked, deduped, one screen; the app opens on it (`#/brief`). Every live edition so far is the plain one (model quota), and the morning email push does not exist yet.
- **Claude's files are outside transformation scope but may be surgically edited (D-051).** Two zips verified: `files.zip` (research layer, 10 files) and `files2.zip` (LLM/index layer, 6 files). `manifest.py` is byte-identical; `llm_queue.py` and `vector_index.py` in the zip are **newer than what was ever integrated**, so the zip is the baseline, not commit `1a298ab`. `FEATURES-1-2.md`, `INTEGRATION.md` and `existing-files.patch` restored under `docs/claude-handoff/`. Full inventory: `docs/CLAUDE-AUTHORED-SCOPE.md`.
- **Claude is out of the pipeline (D-054a).** Its usage is exhausted, so the protected MCP/retrieval/manifest set is now reasoned out here and edited surgically only where the edit is genuinely better for his goals; Littlebird is the fallback reviewer. The five pre-rule fixes stay - all were judged genuine defect fixes and none needed reverting (D-055).
- **LLM model/quota is an open decision, not a bug.** The configured model's free tier is 20 requests/day against ~1,100 queued items.
- **Batch 3 rendering gates are HOLD** - they need Bharat's explicit permission to minimize his app window; Littlebird cannot waive it.
- **Docs reoriented** to goal level under D-049; ledger detail deliberately excluded.
- User is asleep; route clarification and end-of-work decisions to Littlebird (D-041). Do not stop the project.
- **Screen-off is not a blocker (D-057).** Windows Harness drives both apps with the screen dark: `delivery="background"` for anything that does not need text, and for Chromium text the working path is `win.see` then foreground `win.paste` with the window held in front, then `win.key("enter")`. Claude is a Store app (`Claude_pzs8sxrjxfjjc!Claude`), not an installed exe; its chat "Project folder file access" is where its review happens.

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

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area A definition in `project intelligence.md`:
- PASS - full authored capture to the authored end on the hardest class: the ~36k-character article captured live 2026-11-18 (639 blocks, closing line present); 204 committed roots; parent/vector/completeness audits green.
- NOTRUN - the real-feed sweep judged as him: "is anything I can see on X missing from here?"
- FAIL - nothing established as standing; the residual risk class is detail-tab navigation and quoted-thread assembly under load.

**All user standards.** Enforced per the Area A list in `project intelligence.md`; no deviation recorded this session. Live watch item: a capture failure still fails loudly rather than degrading into a shorter row, and the extension trusts only its own pinned origin.

**Next actions:** run the real-feed capture pass and judge it as him - "is anything I can see on X missing from here?" Record any genuine gap in the ledger and move on; do not descend into per-item repair.

## Work Area B - X run lifecycle, delivery, observation & scheduling

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area B definition in `project intelligence.md`:
- PASS - dispatch, scheduling, pause/resume, ACK/checkpointing and delivery implemented and largely evidenced; per-source dispatch keeps a YouTube failure from swallowing an X run.
- NOTRUN - interruption mid-write, the rendering transition, the genuine >25-record gate and a production mid-write.
- FAIL - nothing established; the truthful-state-on-return bar is the one he judges hardest, so these gates are not optional.

**All user standards.** Enforced per the Area B list in `project intelligence.md`; no deviation recorded this session. Live watch item: no silent restart, no re-scrape, no recount, and counts never let "saved" pass for "delivered".

**Next actions:** (1) resume the reproduction batches that do not need his window; (2) verify interruption and rendering-transition honesty; (3) genuine >25-record and production mid-write gates. Use `opencode/beam` for verification and keep parallel offline work going (D-043).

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

**What "Done" looks like to him & how things are supposed to work.** Live check against the Area E definition in `project intelligence.md`:
- PASS - LLM layer, in-memory vector index, manifest-first retrieval, rejected store, topic boxes and the settings card integrated and green; semantic transcript search live-verified; the brief exists as `GET /v1/brief`, a `daily_brief` MCP tool and an app surface (`#/brief`, the landing route) and is live-proven on real data (2026-11-18: 200, 2 articles / 8 long posts / 8 in brief / 6 threads / 1 video, ranked and deduped, one screen).
- NOTRUN - the written edition on real data (quota exhausted, so every live brief so far is the plain edition); the morning email push.
- FAIL - the memory-answer was run on his real questions on 2026-11-18 and it fails: every question comes back from YouTube only, one of them 20 videos out of 20 with zero tweets against 1,293 stored tweets and 31 articles. The cause is the ranker in `search.py`; that file is Claude's, so the fix goes to Claude (D-051). Ledger: OF-176.
- FAIL - the configured model's free quota (20 requests/day) cannot serve ~1,148 queued items; the strategy is his decision, not a code question.

**All user standards.** Enforced per the Area E list in `project intelligence.md`; no deviation recorded this session. Live watch item: no invented citation, no unverifiable answer presented as an answer, and no feature that needs him to supervise it. **D-054: this whole area is the protected set** - no change to `mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py` or the `llm*.py` layer until both Littlebird and Claude have been heard, in one batched prompt each.

**Next actions:** (1) both verdicts are in flight on the five pre-rule changes to Claude's files and on OF-176 - re-apply only what Claude endorses, on Claude's zip text as the baseline; (2) read the written edition on real data once quota allows, and judge it against the plain one; (3) build the morning email push (device-independent, since his laptop screen is broken) - needs a send path, which is a decision for him; (4) resolve the model/quota strategy with Littlebird so summaries and boxes become real; (5) leave conditional UI cascades and degraded states for the honesty pass.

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

**All user standards.** Enforced per the Area G list in `project intelligence.md`; no deviation recorded this session. Live watch item: never claim live PASS from builds, fixtures, flags or counts, and never work the ledger row by row.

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
