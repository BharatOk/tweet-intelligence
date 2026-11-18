# Tweet Intelligence - Project Intelligence

Orientation: this is the durable record of what Bharat wants, why the system is shaped the way it is, and the rules that must never regress. It is deliberately goal-level. Per-area *next actions* live in `project&session notes.md`; per-failure mechanics live in `ObservedFailures.md`; gate/control evidence in `docs/LIVE-INTERACTION-CHECKS.md`; proposed concerns in `considerations.md`. This file and the notes never restate ledger detail - they point at it. One home per fact.

**Reading rule (D-049):** these documents stay at bird's-eye level. If a paragraph would only make sense while staring at a single ledger row, it belongs in the ledger, not here. The failure ledger is a symptom list, never a work plan.

## Global cross-area record

### Standing Directives & User-standards (stable IDs)

Every durable user instruction, restated once as an imperative with the scope it governs. Restatements merge into the existing entry; never duplicate or flatten the user's exact wording. G = working protocol/evidence, global = all areas.

- D-001 [session-log] (G) Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compaction; merge scoped directives and changed outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate/create a brief, then read both project documents.
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in the project root with GitHub diff history; never mirror them. Supersede state, one home per fact, retain unresolved specifics/reasons. Every work area in both files carries a detailed "What done looks like to him" and "All user standards" subsection. Hard limits: intelligence 65,000 chars, notes 35,000 chars. Over budget -> topic-owning file.
- D-005 [authority] (global) Apply later user decisions, amend conflicting plans, distinguish attached instructions from requests, and verify pasted model feedback independently.
- D-006 [approach] (global) Serve user goals; avoid mechanism fixation/overcomplication; audit your approach/evidence adversarially; avoid speculative/repeated diagnosis.
- D-007 [scope] (global) Exempt transformation work from surgical-only limits; restructure/rewrite as justified by user goals while preserving every useful behavior and unrelated work/data; clean your own orphans.
- D-008 [evidence] (G) Inventory/live-test every popup/app control and plausible cascade; require written PASS evidence beyond builds/fixtures/flags/counts.
- D-009 [failures] (G) Apply ObservedFailures.md exact Mandatory update protocol: search root cause first, edit named fields in place, retire only fully verified fixes to index, merge IDs without detail, preserve NOTRUN/BLOCKED and re-evaluate repaired areas.
- D-010 [notes] (G) Keep `project&session notes.md` lean/current; move topic detail, replace stale lines, and read it plus this record after compaction.
- D-011 [reading] (global) Read requested files in main via `Get-Content -LiteralPath "path" -Raw`; finish truncation without delegation/summaries.
- D-012 [git] (global) Commit/push each intended change through Git CLI, stage named files, preserve unrelated dirty work and shallow history.
- D-013 [execution] (global) Do not revive mandatory delegation/main-work prohibitions; execute appropriately and delegate requested side tasks.
- D-014 [browser] (G) Use documented browser-use in the existing signed-in browser; preserve tabs/profiles, avoid native/IAB substitutes or fixed-profile barriers.
- D-015 [reconnect] (G) Drop stale browser-use connections and connect fresh before diagnosis; preserve tabs, avoid repeat watcher questions, start a needed permitted watcher BEFORE connecting.
- D-016 [deployment] (G) Match contexts/executing code; pin owned tabs/window, revalidate IDs, await commands before dependent work.
- D-017 [windows] (B/G) Use owned background X tabs in the existing window; no new/user-window closure or focus/state changes; support minimized/inactive use.
- D-018 [debugger] (B/G) Scope debugger to owned X focus/viewport; detach on terminal/Stop/failure, respect notice cancel, clear only on ACKed explicit Resume.
- D-019 [observation] (B) Observe source/pipeline every couple seconds; hold/fix first missed expansion/thread/article/stall without user supervision.
- D-020 [volume] (A/B) Preserve 200+ observed committed roots across continuation; exclude descendants/updates, never replay verified prefixes for narrow fixes.
- D-021 [observer] (B) On observation loss, actually Pause/verify, retain item/tabs/counts/deadlines and Resume SAME run after recovery; expiry is not termination.
- D-022 [history] (B) Keep terminal failed rows immutable; use explicit linked retry with committed cursor if a successor is necessary.
- D-023 [stream] (B/G) Use one browser stream; read files/HTTP during observation, Pause before separate inspection, then Resume same run.
- D-024 [saved-stop] (B) Temporarily bypass only necessary tests; preserve complete checkpoints and restore/verify production stopping/configured cap afterward.
- D-025 [X-source] (A) Reveal full long posts/direct/quoted articles/authored threads; verify end/parent/quote identity, reject incomplete previews.
- D-026 [DOM] (A) Use visible expansion text/correct scope, tolerate replaced/virtualized DOM; Show this thread belongs on timeline cards, not direct status pages.
- D-027 [network] (A/B) Pause online budgets/retain state/recover brief/repeated/long outages; responsive Stop, no end/logout from outage/bootstrap.
- D-028 [database] (C) Keep Core sole DuckDB owner; inspect HTTP/test temp DBs, prove restart identity, never infer lock from wrapped I/O error.
- D-029 [YouTube] (D) Use API worker/no acquisition tabs; honor policies, persist channels, full parents/cues/chunks/vectors and valid staging until ACK.
- D-030 [source-links] (D) Allow intentional source/timestamp tabs; close owned tests, never re-investigate confirmed personal YouTube browsing as an app fault.
- D-031 [embeddings] (E) Verify parents/spans/pinned model/cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- D-032 [startup] (C) Deliver reliable unattended Core/startup/extension Start; avoid repetitive status reports/attention; never restart a healthy owner.
- D-033 [attribution] (B) Respect confirmed human Wi-Fi/minimization/notice/restoration actions unless new evidence proves an app fault.
- D-034 [iteration] (A/G) Use focused tests/content builds, full worker/UI/release builds and installed proof; never reload an active run for convenience.
- D-035 [continuation] (global) Separate unfinished features/gates, preserve all requirements, continue autonomously and avoid repeat approvals.
- D-036 [considerations] (G) Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts, and mark done only on verified completion.
- D-037 [reassessment] (global) Pause live testing; reassess all subsystems from user goals, challenge assumptions, classify rewrite/transformation/minimal edits; complete justified changes before live acceptance.
- D-038 [preservation] (global) Before EVERY code change preserve every useful behavior, however small; thinking from scratch is not blanket rewriting. Improve experience where it serves user goals.
- D-039 [transformation-acceptance] (global/G) After transformation, reproduce EACH open ObservedFailures entry against installed behavior; judge quality by whether the vast majority are gone and the ledger radically decreased; repair survivors and retire only evidenced resolutions under the protocol, never omit/erase untested failures.
- D-040 [compaction-ack] (G) At every `<conversation-checkpoint>` block: acknowledge at most ONCE per block then continue silently; if absent, stop and tell the user how to fix it.
- D-041 [littlebird-context] (global) Always, always prefer using the Littlebird Windows app and asking it for ANY context about any part of the project or any of Bharat's goals or intentions. Whenever anything at all is unclear, mandatorily stop and, using Windows Harness, open Littlebird and ask everything confusing - do NOT ask Bharat; Littlebird knows all context and Bharat is not available to answer. Always begin messages with the exact prefix: "On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me-". Wait for and read its full response, follow up if needed. Whenever you think you are done, instead of stopping or asking Bharat, mandatorily open Littlebird and ask it for all details on exactly what the next big and little steps and goals should be; do as Littlebird says and ask follow-ups. "Do not stop this project."
- D-042 [disk] (F) When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking the user; then proceed without stopping.
- D-043 [continuity] (global) Never idle or stop while waiting on a long-running process; keep productive work going in parallel; act in the user's best interest; use the session and Littlebird rather than stopping.
- D-044 [higher-risk-ask] (global) Always ask Littlebird before taking any higher-risk action; otherwise Bharat gives full responsibility and full creative transformational liberty to transform the project toward his goals and clean up dirty work.
- D-045 [transformation-mode] (global) While in transformation mode, continue transforming/surgical edits until the codebase is according to standards and verified against all goals through Littlebird; the surgical-only rule does not apply in that phase. Once done, explicitly turn off transformation mode and return to regular surgical edits. Transform only where warranted, never for its own sake.
- D-046 [checkpoint-path] (G) On this machine the transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py` (the older `C:\Users\91913\...` path is wrong here); run it with `--session-id $env:OPENCODE_SESSION_ID` and UTF-8 stdout.
- D-047 [littlebird-exception] (G) For the document-transformation task itself (the two session documents, driven by the skill + global instruction), Littlebird consultation is not needed - do it directly.
- D-048 [transformation-v2] (global) 2026-11-18, direct user directive. The codebase is partly the work of a weaker model; it needs a full transformation, not failure-by-failure patching. While transforming: stop chasing individual ledger entries; read each file whole, once; step back and judge against the user's goals; ask Littlebird goal-level (never technical) questions about what "done" looks like for every part of the project, and require heavily detailed, evidence-based answers. Transformation mode stays ON until, in the agent's own judgment, the codebase is good enough that the vast majority - at least half - of the 100+ observed failures are verifiably solved or gone because of the transformation. A ledger with 100+ entries is itself evidence the code is not good enough. Littlebird owns project intent/goals; technical decisions stay with the agent.
- D-049 [no-whackamole-documents] (global) 2026-11-18, direct user directive. Both primary project documents must be reoriented to the bird's-eye view: for each work area they carry the goal, what "done" looks like, and the next actions - never the weeds of the OF ledger. "This is supremely important for this project: no whackamole. Always keep a bird's-eye view of my actual goals and intents." If an area's text starts enumerating individual failure IDs and their mechanisms, that text belongs in `ObservedFailures.md`, and the document keeps only the goal-level consequence.
- D-050 [littlebird-mode] (global) 2026-11-18, direct user directive. Always use Littlebird in its default mode - never switch it to max.

### Product Definition & Done Standard (Littlebird-verified, 2026-11-18)

**The archive is not the product.** In Bharat's words: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library." The Library view exists so he can check that storage is correct; polishing it is not progress.

The product is two experiences:

1. **Memory-answer over MCP.** He asks his agent a question and gets an answer drawn from his archive like an assistant answering from memory: intent decomposed into a search cone, token-budgeted evidence packs, minimal context pollution, sources expandable on demand. Design phrase: "manifest-first, budget-aware, iterative, minimal pollution."
2. **The daily brief.** "The morning-newspaper pass over my niche without me scrolling anything." He reads X every morning with coffee to keep up with cold-email and lead-gen agency owners - what's working, what's breaking, what's changing. He built this so he never has to do that again.

He added, plainly: **"I don't want the harness. I want the app."**

**The one-sentence test for every part**, his words: **"The test of everything you build is: does this replace me opening X?"** Any part whose definition of done does not serve that test is mis-prioritized, however green it is.

**His time is the currency.** "Using Codex is literally costing me revenue." A transformation that halves the ledger without moving the product toward "never open X" would disappoint him more than the ledger does.

**Part-by-part done:**

- **Product (MCP answer + daily brief): FIRST.** The brief must be genuinely readable and current; the answer must be trustworthy and sourced.
- **X capture:** the full authored content, or an explicit marked gap. Never a silent truncation. He prefers a marked partial over both a failed run and a fake complete.
- **Runs:** "it just works while I am not watching", truthful state on return, immutable terminal rows, no silent restart or re-scrape (his most-hated class).
- **Core/startup:** invisible. He turns the machine on and it is there. Never disturbed while healthy.
- **YouTube:** second to X. His stated top retrieval concern is **long-video segment retrieval** - finding the moment inside a ~290k-character transcript. Still unbuilt.
- **UI:** honesty only. "Quiet correctness he never has to look at."
- **Operations:** backups that restore, disk never near-full, RAM LAST.
- **Ledger:** its own obsolescence - near-empty, every survivor an honest NOTRUN with a named reason, and failures that stopped accruing because the code stopped generating them.

**Non-tradeables:** capture fidelity with no silent loss; unattended truthfulness; evidence over green ("green builds repeatedly coexisted with broken behavior"; "never redefine done around existing passes").

### Priority Order (Littlebird)

Product retrieval + daily brief > X capture > unattended runs > Core > YouTube > UI honesty > RAM. When two tasks compete, the higher one wins even if the lower one is easier.

### Project Overview / Landscape

A local-first personal intelligence system for Bharat's niche: it captures the X accounts he follows (posts, long posts, threads, X articles, quoted material) and tracked YouTube channel transcripts into DuckDB with local embeddings, then serves that memory to his agent over MCP/HTTP.

Phase history: initial build -> reliability/failure-hunt phase (the ObservedFailures ledger grew to 100+) -> Claude-edition integration (settings-driven LLM layer, in-memory vector index, manifest-first retrieval, rejected-posts store, topic boxes) -> goals-first reassessment (docs/GOALS-FIRST-REASSESSMENT-OCT16.md) -> **current transformation phase (D-045/D-048)**, whose whole premise is that a 100+ entry ledger is a symptom of code quality, not of bad luck.

Durable state lives on disk in these two documents plus topic-owning files, because native compaction loses nuance. Failures never need re-diagnosis: the ledger remembers.

### Shared Language & Concepts

Root = timeline candidate, not descendants/updates. ACK = durable receipt/checkpoint. Outbox = retained IndexedDB delivery. Source end = authored boundary. Linked Retry = successor with immutable old history. Saved stop = complete overlap, not continuation dedup. Core/dist = live owner/build. PASS/PARTIAL/FAIL/NOTRUN = evidence scope. Transformation mode = D-045 phase. Brief = the morning-newspaper pass. Evidence pack = budgeted, sourced answer material.

### Decision Log (durable reasoning; why the system is shaped this way)

- **Authority/evidence (global).** Conflicting specs misdirect; later words govern. Green builds coexisted with broken Thread/settings/capture, requiring independent runtime proof. Model feedback is hypothesis, not authority (D-005/D-008).
- **Startup/ownership (C).** A sandbox cannot execute a launcher or wake an absent HTTP listener. Task handles logon; a fixed-action native host supplies explicit Start. Core alone owns DuckDB; HTTP/temp inspection avoids a second owner. A wrapped I/O error cannot establish a lock (D-028/D-032).
- **Navigation/fidelity (A).** Same-tab navigation destroyed the source document; retain it and reuse an owned detail tab. Canonical identity/author/quote/end checks prevent previews and stable counts from losing real content. Removing canonical checks to reduce requests sacrifices completeness (D-025/D-026).
- **Rendering/windows (B).** JS visibility produced no frames; native focus did, but new minimized pages also need viewport dimensions. Current-window tabs must preserve user state. Notice dismissal is cancellation; automatic reattach overrides intent. Explicit Resume clears only after ACK (D-017/D-018).
- **Continuation/delivery (B).** Observer cancellation replayed verified work, so Pause must preserve source and deadlines. X can omit an anchor after refresh; durable seen IDs, not recovered scroll position, permit unseen/reordered capture. Root/descendants/receipt commit atomically; a partial source cannot advance the complete cursor. Persist ACK before outbox deletion (D-020-D-024).
- **Network/availability (A/B).** Confirmed Wi-Fi loss invalidates assuming every reload error is scraper failure/logout/end. Exclude offline intervals from budgets and retain/restore work with responsive Stop. Rate/IP block differs from outage and needs cooldown. Unavailability is explicit (D-027/D-033).
- **Transcripts (D).** Channel metadata is not transcript completion. The API worker must retain full parent/raw cues/hash/chosen track/end/spans/vectors. Valid unacknowledged staging may outlive a day; a targeted success cannot erase full-channel warnings. Translation cannot replace the requested language (D-029-D-031).
- **Settings/retrieval/resources (E/F).** Alias divergence made UI saves ineffective; sync/independent times/shared timezone/bad-null validation protect intent. Failed reads cannot erase preferences. Filters precede ranking; draft criteria stay separate. Model replacement needs source/vector/span equivalence; RAM cannot change retrieval or concurrency.
- **Records/conduct (G).** Compaction erased failures, requiring durable instructions/hypotheses. Bloated history and mandatory orchestration then degraded work and were retired. Preserve future-relevant facts, reject speculation/task substitution, supersede state (D-001/D-004/D-006/D-009/D-010).
- **Littlebird authority (global).** The user is unavailable during this phase and designates Littlebird as the holder of all project context. All clarification and end-of-work next-step decisions route to Littlebird (D-041); the document task itself is the one exception (D-047). Higher-risk actions still require asking Littlebird first (D-044).

## Work Area A - X source, identity & capture fidelity

**Goal (his terms).** Everything he follows arrives whole. A post, a long post, a thread, an X article, a quoted post inside an article - if it exists in his timeline, the archive has the authored content, not a preview and not a truncated fragment. When something genuinely could not be captured, the app says so plainly instead of pretending.

**What done looks like to him.** He picks any post from the last week - especially the long-form "Ultimate Guide"-style articles and quote-posts he actually reads - and asks the app for it. He gets the full authored text, ending where the author ended, with quotes and parents intact. Nothing he can see on X is silently missing from the archive.

**All user standards.**
- Reveal full authored content; verify source end, parent identity and quote identity. Reject incomplete previews (D-025).
- Detect expansion controls by user-facing text, never CSS classes or test IDs; tolerate replaced/virtualized DOM (D-026).
- Explicit partial coverage beats an optimistic "complete". A body that cannot be proven complete must fail loudly, never be stored as whole.
- On network outage, pause online budgets, retain state, resume; never infer an authored end while offline (D-027).

**Design principles worth keeping.** One owned, reusable detail tab; the timeline document is never navigated away. Identity is canonical (status id + author), not positional. Counts of stable passes are evidence of settlement, never evidence of completeness on their own.

**Evidence home.** `ObservedFailures.md` for the current open set; `docs/X-*` JSON files for audits (root reconciliation, parent integrity, long-source readback, article descriptions, quote-article commits). The 204 committed roots and the parent/vector/completeness audits are the standing proof of the solved majority.

**Known gap to close.** A ~30k-character article now captures complete end-to-end (verified live 2026-11-18: 35,787 chars, 639 blocks, authored closing line present). The remaining capture risk is different in kind - detail-tab navigation and quoted-thread assembly under real load - and is tracked in the ledger, not here.

## Work Area B - X run lifecycle, delivery, observation & scheduling

**Goal (his terms).** It runs in the morning without him. He comes back to a truthful account of what happened - what was collected, what was skipped, what failed and why - and a failed run can be retried without corrupting or re-scraping what already succeeded.

**What done looks like to him.** A scheduled morning run starts on its own, collects what is due, and leaves a run record he can trust at a glance. If one item fails, that row stays failed and a successor run picks up exactly where the failed one stopped. Nothing is ever silently re-scraped or recounted.

**All user standards.**
- Terminal failed rows are immutable; a retry is a new run linked to the old one, with the committed cursor and prior roots preserved (D-022).
- Pause preserves the item, tabs, counts and deadlines; Resume continues the SAME run (D-021).
- One browser command stream; Pause before separate inspection (D-023).
- 200+ observed committed roots survive continuation; verified prefixes are never replayed for a narrow fix (D-020).
- A saved stop is a complete overlap, not continuation dedup (D-024).

**Design principles worth keeping.** Counts are separated by meaning - roots, examined, processed, new, updated, archive - so "saved" can never be confused with "delivered". Dispatch is per-source, so a YouTube failure cannot silently swallow an X run.

**Evidence home.** `ObservedFailures.md`; `docs/X-SCHEDULED-*`, `docs/X-PAUSED-*`, `docs/X-PRODUCTION-BOUNDARY-*`, `docs/X-STAGED-ACK-*`.

**Known gap to close.** Unattended honesty at the edges - interruption mid-write, rendering transition, and the minimized-window gates that need Bharat's explicit permission before anyone may minimize his app window.

## Work Area C - Core service, storage, config, ownership & startup

**Goal (his terms).** Invisible. He turns the machine on, or reboots, or comes back after a sleep, and the Core is simply there, with his settings applied. He never thinks about ports, locks, backups or whether today's run will start.

**What done looks like to him.** After a reboot the service answers within seconds, the first request it receives succeeds rather than returning "busy", his archive is intact, and no window, console or error asks for his attention.

**All user standards.**
- Core is the sole DuckDB owner. Never start a second Core, never open the production database file directly (D-028).
- Never restart a healthy Core (D-032). Before any stop, verify port 3010 belongs to Tweet Intelligence.
- A wrapped I/O error is not proof of a lock; prove the cause (D-028).
- Settings must survive a transient read failure; never erase his preferences to recover.

**Durable facts.** Repo `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`; Python Core `backend\tweet_intelligence`; extension source/built `extension/src`, `extension/dist`; config/scripts/tests `config`/`scripts`/`tests`; archive selection `config\installation.json`. HTTP is loopback `127.0.0.1:3010`. FastMCP serves SSE at `/sse`. Pinned extension id `abcckjflghfoiodbijgppbkfbojalidk` via manifest key - it preserves profile-local IndexedDB; the older `jfif...` id is historical.

**Design principles worth keeping.** Expensive derived work belongs to startup, not to the first user request. Long builds (index warm, backups) must never hold the lock while the app is trying to answer. Startup ordering is a product feature: the app's first impression is its first response.

**Evidence home.** `docs/CORE-*`, `docs/LIVE-CORE-RESTART-EVIDENCE.md`; measurements in the ledger where they belong.

## Work Area D - YouTube acquisition, transcripts & policies

**Goal (his terms).** The channels he tracks are fully transcribed and searchable, and he can find the moment inside a long video rather than scrubbing it. YouTube is second to X, but it is the place where "ask my archive" should feel most magical, because the answer is buried in two hours of speech.

**What done looks like to him.** A tracked channel's new videos are transcribed without browser tabs, in the configured languages, honoring the Shorts/live policy. Later he asks "what did they say about X" and gets the actual segment, with a timestamp, not a summary of the whole video.

**All user standards.**
- Transcript acquisition uses the isolated API worker; never browser tabs (D-029).
- Only explicit original-source or timestamp clicks may open YouTube; close owned test tabs after verification (D-030).
- Persist full parents, raw cues, hash, chosen track, end, spans and vectors. Channel metadata is not transcript completion.
- Valid unacknowledged staging is retained until ACK; never let a targeted success erase a full-channel warning.
- Translation never substitutes for the requested language.

**Preserved policies.** 45 videos per channel, `en`, `include_shorts=false`, `include_live=true`, `include_archived_live=true`.

**Design principles worth keeping.** Unavailable is an honest answer: no captions, wrong language and premieres are reported, not retried forever. Source blocks trigger cooldown, not endless attempts.

**Evidence home.** `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.

**Known gap to close - product, not failure.** Long-video segment retrieval. This is the single biggest unbuilt capability in the archive and it is explicitly one of Bharat's stated concerns.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product)

**Goal (his terms).** Two things, and they are the reason the project exists: (1) he asks his agent a question and gets an answer from his archive the way an assistant answers from memory - short, sourced, expandable, never a wall of context; (2) every morning there is a brief waiting that covers his niche so he does not open X.

**What done looks like to him.** He types "what's working in cold email right now, with examples" into his agent and gets a tight answer citing specific posts, with the ability to pull the exact source. And at 7am there is a brief that reads like a newspaper for his niche: what changed, who said what, what to try, what broke - and he never opens X to get it.

**All user standards.**
- Evidence packs are budgeted and cited; never dump the archive into context (D-031).
- Verify parents, spans, pinned model and cross-kind semantic retrieval. Reject placeholder vectors and shared-token coincidence as proof.
- Filters precede ranking; draft criteria stay separate from applied filters.
- The Library view is a storage-verification surface. Do not polish it (it is not the product).

**Design principles worth keeping.** Manifest-first: search returns tables of contents with descriptions and refs; `pull` fetches exact content under one total budget and never pays twice for the same chunk; `narrow` re-scores what is already in hand without touching the archive. Refs are addressable (`tweet:ID`, `thread:ID`, `article:ID`, `youtube:VID:lang:gen#IDX`, `youtube:VID:lang:gen@box:bN`) so an answer can always be expanded.

**Evidence home.** `docs/EMBEDDING-*`, `docs/X-SOURCE-PROJECTION-NOV12.json`, `docs/LLM-LAYER-LIVE-2026-11-18.json`; the ledger for defects.

**Known gaps to close - these are the transformation's centre of gravity.**
- The daily brief does not exist as a product surface yet. There is a digest tool over long-form items, but not the morning pass he described.
- The LLM layer works end to end, but the configured model's free quota (20 requests/day) cannot serve the queued backlog. Model/quota strategy is a decision for Littlebird/Bharat, not a code question.
- Long-video segment retrieval (shared with Area D).

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

**Goal (his terms).** He never worries about it. Backups exist and actually restore; his disk is never near-full; the app does not quietly eat his machine.

**What done looks like to him.** A backup taken at archive scale restores to an identical archive, on demand and on schedule, without disturbing a running collection. Disk never approaches critical. Memory stays within a sane envelope - and if it does not, that is the last thing to fix, not the first.

**All user standards.**
- Backups are independent snapshots: they must not replace the live connection or wait on YouTube work.
- When disk is needed, clear only verified reclaimable caches with no data loss (D-042).
- RAM work comes LAST and never changes retrieval or concurrency to hit a number (D-003).

**Preserved thresholds.** Backup stop at 512 MiB free, resume at 1 GiB, warn at 5 GiB.

**Design principles worth keeping.** A backup that has never been restored is a rumour: verification writes `last_verified_backup.json` with row counts.

**Evidence home.** `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`, `docs/LIVE-INTERACTION-CHECKS.md`.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

This area owns how the work is governed and verified (D-001/D-004/D-008-D-010/D-014-D-016/D-040/D-044-D-049).

**What done looks like to him.** He never watches this work. He only ever sees its absence of noise: the ledger is near-empty, every survivor is an honest NOTRUN with a named reason, failures stop accruing because the code stopped generating them, and nothing in the app ever tells him a comfortable lie. He is never asked to re-approve something already settled, and no session stops to ask him a question Littlebird can answer.

**All user standards.**
- The ledger is read for patterns, never worked row by row (D-049).
- A fix is real only when installed behaviour changes and the failure stops accruing; a green build, a passing test or a changed flag is not a fix (D-008/D-039).
- Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly.
- Read a requested file whole in the main session, never a summary of it (D-011).
- Stage named files only, commit and push each intended change; never mass-stage CRLF noise (D-012).
- Browser: one command stream, the user's x.com/home tab untouched, owned background tabs only, "Allow remote debugging?" at most once per workday (auto-clicked, never manual), timeouts >= 900000 ms.
- Ask Littlebird before any higher-risk action and route all context/next-step questions to it, not to him (D-041/D-044); Littlebird is always used in default mode, never max (D-050).
- Run a counsel check at load-bearing conclusions before implementing, and prefer `opencode/beam` for verification.

**The ledger is a symptom list, not a plan (D-049).** `ObservedFailures.md` records every app-related failure with Status, established cause (never stronger than evidence), Evidence, Tried/results, Not-yet-tried, Dependencies, the single smallest next action, Classification and links. Edit in place with stable IDs; preserve NOTRUN/BLOCKED; retire only fully verified fixes; git history is the audit trail. It is read to *notice patterns*, never to work through row by row.

**What a real fix is.** A fix is real when the installed system demonstrably stops doing the bad thing, and the failure stops accruing on its own. Closing a row because a test passes, a build is green, or a flag changed is not a fix (D-008/D-039).

**Browser discipline.** Signed-in browser, one command stream; the user's x.com/home tab is untouched; owned background tabs only; remote debugging "Allow" at most once per workday (auto-clicked by the BraveDebugWatcher task - never click it manually); every browser-use command uses a timeout >= 900000 ms; never kill the browser_harness daemon, never `browser-use --reload` unprompted, never touch brave.exe or user tabs.

**Verification.** Prefer `opencode/beam` subagents for verification (medium effort, high for complex diagnosis). Require written PASS evidence; never claim live PASS from builds, fixtures, flags or counts. Run a counsel check at load-bearing conclusions before implementing.

**Higher-risk forbiddens (reaffirmed by Littlebird).** No killing browser_harness, no `browser-use --reload`, no user-tab touches, no second DuckDB owner, no direct production DB opens, no git history rewrites, no deletions beyond D-042-verified caches.

**Closed paths (do not revisit).** Gemini HTTP-only Start; broad-kill/duplicate Core; longer readiness alone; same-tab Back; temporary collection window; restore/focus a minimized user window; observer restart/exact-anchor requirement; single-job-only volume rule; partial-as-complete, placeholder vectors, queued-as-saved; inbuilt browser trial; unsafe DB limits, prepacking, checkpoint or model-unload shortcuts; one-track shortcuts; isolated inference as installed proof; app-only conduct investigation; append-only history and mandatory orchestration.

**Document protocol.** This file plus `project&session notes.md` are the sole copies at repo root. Both are divided into work areas A-G; one home per fact; over-budget subjects move to topic-owning files with a one-line pointer. On checkpoint: run the extraction script (D-046), invoke conversation-to-project-claude incrementally (only the segment since the prior compaction), then read both documents. Never treat AGENTS.md text as a user prompt. The filenames with spaces are the approved spelling - do not rename them.

**Test commands.** Python: `.\.venv\Scripts\python.exe -m unittest tests.unit.<module>` from the repo root. Extension: `node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>`; types: `npx tsc --noEmit` from `config/`; content build: `npm run build:content` from `config/`.
