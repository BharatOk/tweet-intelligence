# Tweet Intelligence - Project Intelligence

Orientation: this is the durable record of what Bharat wants, why the system is shaped the way it is, and the rules that must never regress. It is deliberately goal-level. Per-area *next actions* live in `project&session notes.md`; per-failure mechanics live in `ObservedFailures.md`; gate/control evidence in `docs/LIVE-INTERACTION-CHECKS.md`; proposed concerns in `considerations.md`. This file and the notes never restate ledger detail - they point at it. One home per fact.

**Reading rule (D-049):** these documents stay at bird's-eye level. If a paragraph would only make sense while staring at a single ledger row, it belongs in the ledger, not here. The failure ledger is a symptom list, never a work plan.

## Global cross-area record

### Standing Directives & User-standards (stable IDs)

Every durable user instruction, restated once as an imperative with the scope it governs. Restatements merge into the existing entry; never duplicate or flatten the user's exact wording. G = working protocol/evidence, global = all areas.

- D-001 [session-log] (G) Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compaction; merge scoped directives and changed outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate/create a brief, then read both project documents.
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in the project root with GitHub diff history; never mirror them. Supersede state, one home per fact, retain unresolved specifics/reasons. Every work area in both files carries a detailed 'What "Done" looks like to him & how things are supposed to work' and 'All user standards' subsection. Hard limits: intelligence 65,000 chars, notes 35,000 chars. Over budget -> topic-owning file.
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
- D-051 [claude-scope] (global) 2026-11-18, amended same day. Every file originally created or fixed by Claude is outside the transformation directive: never rewrite, simplify, restyle or "improve" it, even in transformation mode. It may however be **surgically edited** - a targeted fix to a named defect, nothing else - and only where the agent is extremely confident the edit is genuinely better for Bharat's goals. The Claude zips are the authority; verify each Claude file against them; add Claude's files if missing. Claude is the stronger model and its work is the most sophisticated part of this project. Inventory and re-verification procedure: `docs/CLAUDE-AUTHORED-SCOPE.md`.
- D-052 [littlebird-clarity] (global) 2026-11-18, direct user directive. Whenever anything is even slightly unclear about user intent, user goals or user context, Littlebird is mandatory before proceeding - never resolve that kind of ambiguity by assumption.
- D-053 [claude-brainstorm] (global) 2026-11-18, superseded by D-054a. New technology ideas and changes to a Claude-authored file are brainstormed with Claude in the Claude app, in the session that produced those files. This is suspended while Claude usage is exhausted.
- D-054 [mcp-layer] (E, global) 2026-11-18, direct user directive, "supremely durable", amended same day. The files governing the intelligent MCP tools, MCP retrieval and the manifest layer are the most sophisticated part of this project: `mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py`, and the `llm*.py` layer that feeds them. They are never transformed. Edits there are surgical only, and only where the agent is extremely confident the edit is genuinely better for Bharat's goals.
- D-054a [mcp-layer-amendment] (E, global) 2026-11-18, direct user directive. **Superseded 2026-11-18: Claude is removed from the pipeline permanently; Littlebird is the permanent brainstorm advisor.** For the protected MCP/retrieval/manifest files the agent brainstorms with Littlebird first, then makes the edit only when genuinely better for the user's goals. No Claude review is awaited.
- D-055 [claude-change-verdict] (global) 2026-11-18, amended by D-063. For changes already made to Claude-authored files before D-051 existed: read the whole diff, judge it against Bharat's goals, and **do not revert** anything the agent is extremely confident is genuinely better. **Amendment:** the five defect fixes in `llm.py` / `llm_routes.py` / `llm_queue.py` / `vector_index.py` and their tests also revert unless **Littlebird** endorses them (Claude removed from the pipeline 2026-11-18) - there is no "not in dispute" exemption. Endorsement is a precondition, not a courtesy.
- D-056 [advisor-one-prompt] (G) 2026-11-18, direct user directive. Every advisor exchange is one complete, batched prompt covering everything needed. Never send a series of partial prompts: each send spends quota.
- D-057 [screen-off-input] (G) 2026-11-18, direct user directive. Screen-off is not a blocker. Drive the desktop with Windows Harness: `delivery="background"` (synthetic pen, PostMessage, UIA) never fronts a window or moves the cursor. Chromium apps (Littlebird, Claude) refuse background text input, so their text path is: `win.see` first, then a foreground click and `win.paste` with the window **held in front** (`hold=True`), then `win.key("enter")`, then `win.release()`. Never report GUI work as blocked for lack of a pointer or a lit screen.
- D-058 [littlebird-new-chat] (G) 2026-11-18, direct user directive. When a Littlebird chat gets long, ask the question in a **new** Littlebird chat. Long chats waste input tokens and her quota.
- D-059 [product-is-mcp] (global) 2026-11-18, direct user directive, supersedes the daily-brief half of the product definition. The goal is that his desktop agents, given the local MCP server, can intelligently search his archive and autonomously work on his behalf through the local MCP tools - the server is the information/intelligence layer. An automated daily brief is explicitly **not** wanted ("That's wrong"); nothing is owed to `/v1/brief`, the `daily_brief` tool, the email push or the written edition. **Amendment 2026-11-18 (Littlebird's ruling, recorded per D-064 because it sharpens rather than contradicts him): this parks the brief, it does not sentence it.** Do not delete `brief.py`, `brief_routes.py`, `/v1/brief` or the `daily_brief` MCP tool - the MCP tool is inside the D-063 protected set and remains product surface. What is closed is *building brief features*: no email push, no written edition, no brief polish, no landing-route work. The UI's `#/brief` route was removed (`653f140`) because the brief is not the landing surface; that is a routing decision, not a deletion of the capability.
- D-060 [manifest-content-rules] (E) 2026-10-15, direct user directive to Claude, still binding. A manifest never shows exact post text; it shows an AI description. Posts of 380 characters or fewer are classified in batches as keep / ad / story; a "pure advertisement with no actionable info at all" or a "personal, or even general business story or a joke with no business related specific actionable info at all" is rejected, never appears in any manifest, and stays visible only in the dedicated rejected-posts tab. Kept short posts get a description of the specific tactics, numbers, tools and problems they contain. Posts over 380 characters, threads of two or more tweets, and X Articles all get one detailed description covering topics, problems, solutions, tools and numbers - never one description per thread member. Embeddings come from content chunks plus short description-line vectors, because MiniLM cannot represent a long post from its opening alone. **Amended 2026-11-18 by direct user directive (D-064): the batch size is not ten any more.** "Just give lots and lots of items to Gemini in one time ... minimum number of requests are made" - one request now carries up to 150 short posts or 60 long items, every result is keyed by the id that was sent so each row still traces to its own entry, and the classification/description rules above are unchanged.
- D-061 [one-ref-per-box] (E) 2026-10-15, direct user directive to Claude. One ref must return one whole Topic Box as text in a single MCP response, not a ref per chunk. Chunk refs are only a fallback for videos whose boxes do not exist yet.
- D-062 [agent-owns-operations] (global) 2026-11-18, direct user directive, durable. Operational decisions are not his to make. Restarts, deploys, tuning constants, which defect to fix next, whether a measurement is good enough - I own all of it, and I carry sole responsibility for completing this project. Do not hand a decision back to him, and never label one "his call". Decide, act, verify, then report what was done and why. Two things still stop and ask: an action that is irreversible and would destroy stored data, and a business decision that genuinely cannot be derived from his stated goals (spend, model choice, product direction). "Should I restart Core" is not one of those - it is mine.
- D-064 [user-over-littlebird] (global) 2026-11-18, direct user directive. **Where Littlebird's direction contradicts something Bharat has explicitly stated in this chat, his explicit statement supersedes hers.** Littlebird owns context, intent and next steps only where he has not spoken to the point. When the two conflict, follow him, and record the conflict rather than silently reconciling it. This is an authority rule, not a preference: never let an advisor's answer override an explicit instruction of his.
- D-063 [mcp-brainstorm-gate] (E, global) 2026-11-18, direct user directive, amends D-054a. No change to a file governing the intelligent MCP tools, MCP retrieval or the manifest layer (`mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py`, the `llm*.py` layer) may be made until it has been **brainstormed with Littlebird first**. **Amended 2026-11-18 by direct user directive: Claude is removed from the pipeline permanently. Littlebird is the permanent brainstorm advisor and the only endorser for this set.** Nothing waits on Claude and no Claude prompt is sent; the batched prompt at `%TEMP%\opencode\claude_msg.txt` is cancelled, though its §8 evidence and §9 OF-177 analysis remain valid inputs for Littlebird. D-051 is unchanged - Claude's files stay outside transformation and surgical defect fixes remain allowed, but only through this gate. **Known breach:** the OF-176 fix (`31eb81b`, 13:36 EST) landed 31 minutes after this rule was stated to Littlebird and before it reached this session. Disclosed to Littlebird with the evidence package rather than reverted unilaterally.

### Product Definition & Done Standard (Littlebird-verified, 2026-11-18)

**The archive is not the product.** In Bharat's words: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library." The Library view exists so he can check that storage is correct; polishing it is not progress.

**The product is one experience: the local MCP server as his agents' intelligence layer.** Corrected by him 2026-11-18, verbatim: *"I do not want an automated daily brief. That's wrong. The goal of this project is that my desktop agents with access to this local MCP server should be able to intelligently search from and autonomously work on for me through this database, through the local MCP tools, as the information intelligence layer."*

So the definition of done is: an agent he already runs (Codex, Claude, anything MCP-capable) points at the local server and can (a) ask real questions about his niche and get trustworthy, sourced answers drawn from his archive, and (b) do actual work on his behalf from that material - not just retrieve rows. Retrieval quality is therefore the product, and every MCP tool is a product surface, not plumbing.

What that requires, concretely: intent decomposed into a search cone; token-budgeted evidence packs; minimal context pollution; sources expandable on demand; every claim traceable to a stored record. Design phrase: "manifest-first, budget-aware, iterative, minimal pollution."

**The work it is for, in his words (Oct 2026, to Claude).** "A database with semantic search and appropriate embeddings ... for just GTM related use for many kinds so that autonomous agents like Claude Code ... can do my GTM delegated work for me based on the latest ideas from the experts that I follow on YouTube and X." His worked example: a campaign at a 0.6% reply rate, handed to Claude Code, which uses the browser plus the MCP tool to pull everything relevant on why reply rates are low and what to change. The bar he set for the data: "the exact specific and good amount of data needed for any specific problem ... not so much data that Claude's context window gets unnecessarily filled with hundreds of thousands of tokens accidentally of irrelevant data."

That constraint is why the layer is manifest-first and why it exists at all: the old server searched and then dumped whole documents, and `get_video_transcript` alone could put 100k tokens into an agent's context. Full intent, the content rules he set, and the gaps: `docs/PRODUCT-INTENT-MCP.md`.

**The daily brief is not a goal** (superseded 2026-11-18). The `GET /v1/brief` surface, the `daily_brief` MCP tool and the `#/brief` landing route exist and work, but nothing is owed to them: no email push, no written edition, no brief polish. Do not spend product time there unless he asks.

He added, plainly: **"I don't want the harness. I want the app."**

**The one-sentence test for every part**, his words: **"The test of everything you build is: does this replace me opening X?"** Any part whose definition of done does not serve that test is mis-prioritized, however green it is.

**His time is the currency.** "Using Codex is literally costing me revenue." A transformation that halves the ledger without moving the product toward "never open X" would disappoint him more than the ledger does.

**Part-by-part done:**

- **Product (the MCP intelligence layer): FIRST.** Every MCP tool answers truthfully and usefully across the whole archive - tweets, threads, articles, long videos - with sources, so an agent can work from it unsupervised.
- **X capture:** the full authored content, or an explicit marked gap. Never a silent truncation. He prefers a marked partial over both a failed run and a fake complete.
- **Runs:** "it just works while I am not watching", truthful state on return, immutable terminal rows, no silent restart or re-scrape (his most-hated class).
- **Core/startup:** invisible. He turns the machine on and it is there. Never disturbed while healthy.
- **YouTube:** second to X. His stated top retrieval concern is **long-video segment retrieval** - finding the moment inside a ~290k-character transcript. Still unbuilt.
- **UI:** honesty only. "Quiet correctness he never has to look at."
- **Operations:** backups that restore, disk never near-full, RAM LAST.
- **Ledger:** its own obsolescence - near-empty, every survivor an honest NOTRUN with a named reason, and failures that stopped accruing because the code stopped generating them.

**Non-tradeables:** capture fidelity with no silent loss; unattended truthfulness; evidence over green ("green builds repeatedly coexisted with broken behavior"; "never redefine done around existing passes").

### Priority Order (Littlebird)

MCP retrieval and tool quality > X capture > unattended runs > Core > YouTube > UI honesty > RAM. When two tasks compete, the higher one wins even if the lower one is easier.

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

**What "Done" looks like to him & how things are supposed to work.** Capture is the foundation under his own one-sentence test, "does this replace me opening X?", and if the archive does not hold what he read, nothing built on top of it is worth anything.

- He picks any post he personally read on X in the last week - a 12,000-character long post, a quote-post wrapping a 34,000-character article, a 40-post thread - and the archive holds the full authored text, ending where the author ended, with the quoted post, the parent and the author intact and identity verified.
- Nothing he could see on X is silently missing from the archive. Silence is the failure; a recorded gap is not.
- A quoted article is either captured whole or marked partial as an explicit, visible state, while the post that quoted it is still captured. He never gets a preview dressed as the full thing.
- "Show this thread" resolves to the actual thread. An article's identity is proven to the article's end, not to the end of a preview block.
- Deleted posts, tombstones, logout walls and account restrictions are recorded honestly as what they are - never converted into a fake capture and never retried forever.
- What he would check: he would not run tests. He would spot-check the three things he read that morning, and he would hunt for the row that looks complete and is not.
- Tolerable: a marked, recorded gap with a reason. Unforgivable: a comfortable lie - a row that says complete while the text stops mid-sentence.

**All user standards.**
- Reveal full authored content; verify source end, parent identity and quote identity; reject incomplete previews (D-025).
- Detect expansion controls by their user-facing text, never CSS classes or test IDs, and tolerate replaced or virtualized DOM (D-026).
- Explicit partial coverage beats an optimistic "complete". A body that cannot be proven complete fails loudly and is never stored as whole.
- On a network outage, pause online budgets, retain state and resume; never infer an authored end while offline (D-027).
- The extension is pinned to its own identity and trusts only its own origin (`abcckjflghfoiodbijgppbkfbojalidk` via the manifest key, one origin, no unverified sender). Capture trust starts here.
- The accounts he follows are, in his words, "THE authoritative sources for agency work"; they come through completely, every time, or the run says why.
- A capture failure fails loudly and truthfully. It never degrades quietly into a shorter row.
- Partial coverage is explicit, machine-readable and visible in the record he returns to.
- Identity rules - canonical id, author, RSS/404 handling - are never shortcut for speed.
- Any change to a capture path re-proves the floor before it ships, because a regression here costs him the whole product.

**Design principles worth keeping.** One owned, reusable detail tab; the timeline document is never navigated away. Identity is canonical (status id + author), not positional. Counts of stable passes are evidence of settlement, never evidence of completeness on their own.

**Evidence home.** `ObservedFailures.md` for the current open set; `docs/X-*` JSON files for audits (root reconciliation, parent integrity, long-source readback, article descriptions, quote-article commits). The 204 committed roots and the parent/vector/completeness audits are the standing proof of the solved majority.

**Known gap to close.** A ~30k-character article now captures complete end-to-end (verified live 2026-11-18: 35,787 chars, 639 blocks, authored closing line present). The remaining capture risk is different in kind - detail-tab navigation and quoted-thread assembly under real load - and is tracked in the ledger, not here.

## Work Area B - X run lifecycle, delivery, observation & scheduling

**Goal (his terms).** It runs in the morning without him. He comes back to a truthful account of what happened - what was collected, what was skipped, what failed and why - and a failed run can be retried without corrupting or re-scraping what already succeeded.

**What "Done" looks like to him & how things are supposed to work.** The 07:00 run starts with nobody involved, and when he bothers to look he gets one truthful line: what ran, what arrived, what failed and why.

- A failed row stays failed and immutable; a linked successor resumes exactly where it stopped, with the committed cursor and the roots already collected preserved.
- Pause and resume continue the same run; an expired deadline is not a termination.
- Nothing is ever silently restarted, re-scraped or recounted. His words for the class: a run that "stops and restarts from the top, silently re-scraping the same tweets", and his conclusion from seeing one - "this one visible bug implies many more similar uncaught mistakes". That is why this area's bar is behavioural, not a pass/fail ticket.
- Delivery of what was already collected survives restarts, sleep and his own tampering; the outbox is a receipt, not a hope.
- A saved stop is a complete overlap, not a dedup opportunity, and the configured cap is restored after any test bypass.
- Interruption mid-render, a source over 25 records, and a production mid-write are proven safe rather than assumed.
- He comes back after days away and the record of what happened while he was gone is complete, without him asking.
- What he would call a failure: anything that needs him to watch, nudge or manually re-run; any recount; any run record that turns out to have lied.

**All user standards.**
- Terminal failed rows are immutable; a retry is a new run linked to the old one, with the committed cursor and prior roots preserved (D-022).
- Pause preserves the item, tabs, counts and deadlines; Resume continues the same run, and expiry is not termination (D-021).
- One browser command stream; pause before separate inspection (D-023).
- 200+ observed committed roots survive continuation; verified prefixes are never replayed for a narrow fix (D-020).
- A saved stop is a complete overlap, not continuation dedup (D-024).
- Counts stay separated by meaning - roots, examined, processed, new, updated, archive - so "saved" can never be confused with "delivered".
- Dispatch is per source, so a YouTube failure can never swallow an X run.
- Unattended reliability is where he judges engineering quality: his own standard is that "substrate difficulty explains 2-3x, the rest is the model", so shortcuts here are visible to him instantly.
- No state is recounted or re-acknowledged silently, and every recovery path preserves collection-window truth.
- Scheduled runs survive reboot, sleep and a locked machine.

**Design principles worth keeping.** Counts are separated by meaning - roots, examined, processed, new, updated, archive - so "saved" can never be confused with "delivered". Dispatch is per-source, so a YouTube failure cannot silently swallow an X run.

**Evidence home.** `ObservedFailures.md`; `docs/X-SCHEDULED-*`, `docs/X-PAUSED-*`, `docs/X-PRODUCTION-BOUNDARY-*`, `docs/X-STAGED-ACK-*`.

**Known gap to close.** Unattended honesty at the edges - interruption mid-write, rendering transition, and the minimized-window gates that need Bharat's explicit permission before anyone may minimize his app window. **A.1 progress 2026-11-18:** Pattern 3 (`3a3f2bf`) - `xStopReport()` returns `stop_acknowledged` / `stop_unacknowledged` / `no_local_collector`, and `reconcileLostXRuns()` marks a worker-dead run `lost` instead of leaving it `running`; Pattern 2 (`e3c3de8`) - a detail dispatch failure carries `cause_code` + `retryable` with query strings stripped; Pattern 1's prerequisite (`764e60e`) - `extension/src/runJournal.ts`, one append-only journal per run in its own IndexedDB database, whose `replayJournal` is the single derived truth (saved = committed, unacknowledged stop never reads `stopped`, stale run reads `lost`, a terminal summary that disagrees with the events is reported as `divergence`). **Not wired yet** - `worker.ts` is untouched, which is what Littlebird's ordering required for this window.

## Work Area C - Core service, storage, config, ownership & startup

**Goal (his terms).** Invisible. He turns the machine on, or reboots, or comes back after a sleep, and the Core is simply there, with his settings applied. He never thinks about ports, locks, backups or whether today's run will start.

**What "Done" looks like to him & how things are supposed to work.** This area's done is defined negatively: he never thinks about it, and the moment he has to think about it, it failed.

- He turns the machine on and the Core is there, answering within seconds; the first request succeeds rather than answering "busy".
- His settings are applied at startup without him touching anything, his archive is intact, and no window, console or error asks for attention.
- Power loss mid-write leaves a consistent store.
- A lock error is diagnosed by its cause, never blamed on the nearest downstream symptom.
- Health is never conflated with storage readiness.
- Managed children and scheduled tasks recover on their own after a reboot.
- Logs are written directly, so a dead handle never eats the reason something failed.
- The Core is the sole DuckDB owner, and a healthy Core is never restarted for convenience - that rule has already bitten once and is permanent.

**All user standards.**
- Core is the sole DuckDB owner. Never start a second Core, never open the production database file directly (D-028).
- Never restart a healthy Core (D-032). Before any stop, verify port 3010 belongs to Tweet Intelligence.
- A wrapped I/O error is not proof of a lock; prove the cause (D-028).
- Settings must survive a transient read failure; never erase his preferences to recover.
- Config is applied at startup, not on the first request, and expensive derived work belongs to startup.
- Restarts are sanctioned events with preconditions and evidence, never something to try.
- His machine is his office: nothing here may make his laptop misbehave, hog it or surprise him.
- Backups never require disturbing this area, and a health check never blocks a backup.

**Durable facts.** Repo `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`; Python Core `backend\tweet_intelligence`; extension source/built `extension/src`, `extension/dist`; config/scripts/tests `config`/`scripts`/`tests`; archive selection `config\installation.json`. HTTP is loopback `127.0.0.1:3010`. FastMCP serves SSE at `/sse`. Pinned extension id `abcckjflghfoiodbijgppbkfbojalidk` via manifest key - it preserves profile-local IndexedDB; the older `jfif...` id is historical. DuckDB's ceiling is **512MB** (`db_owner.py` `_connection_config`), not 256MB: the archive-wide index build alone settles at ~238MB, and the old 244MB ceiling made every cold build OOM into `SEARCH UNAVAILABLE` (OF-179, `docs/INDEX-OOM-EVIDENCE.txt`).

**Design principles worth keeping.** Expensive derived work belongs to startup, not to the first user request. Long builds (index warm, backups) must never hold the lock while the app is trying to answer. Startup ordering is a product feature: the app's first impression is its first response.

**Evidence home.** `docs/CORE-*`, `docs/LIVE-CORE-RESTART-EVIDENCE.md`; measurements in the ledger where they belong.

## Work Area D - YouTube acquisition, transcripts & policies

**Goal (his terms).** The channels he tracks are fully transcribed and searchable, and he can find the moment inside a long video rather than scrubbing it. YouTube is second to X, but it is the place where "ask my archive" should feel most magical, because the answer is buried in two hours of speech.

**What "Done" looks like to him & how things are supposed to work.** Tracked channels are fully transcribed without him opening a single tab, and the moment inside a long video is findable.

- New videos arrive through the isolated API worker, transcribed with parents, raw cues, chunks and vectors audited complete, in the configured languages, honouring the Shorts and live policy.
- Staging is retained until ACK, and a targeted success never erases a full-channel warning.
- Premieres, missing captions and wrong-language videos are reported honestly as pending or unavailable, never fabricated as ready and never retried forever.
- The payoff he personally asked for: he asks "what did they say about X" and gets the actual segment, with a timestamp, from a 290,000-character transcript - not a summary of the whole video. That segment-level capability is the bar for this area, and it is still unbuilt.
- What he would call a failure: a channel that silently stops being tracked, a transcript that claims complete with missing cues, or a video that retries forever instead of saying why it cannot.

**All user standards.**
- Transcript acquisition uses the isolated API worker; never browser tabs (D-029).
- Only an explicit original-source or timestamp click may open YouTube; owned test tabs are closed after verification (D-030).
- Persist full parents, raw cues, hash, chosen track, end, spans and vectors. Channel metadata is not transcript completion.
- Valid unacknowledged staging is retained until ACK; a targeted success never erases a full-channel warning.
- Translation never substitutes for the requested language.
- Policies hold exactly as configured: 45 videos per channel, `en`, Shorts excluded, live included.
- YouTube is second to X and must never starve X work, but second does not mean optional.
- Unavailable is an honest answer: no captions, wrong language and premieres are reported, and source blocks trigger cooldown rather than endless attempts.
- Transcript completeness is audited, never assumed, and identity rules prevent wrong-channel capture.

**Preserved policies.** 45 videos per channel, `en`, `include_shorts=false`, `include_live=true`, `include_archived_live=true`.

**Design principles worth keeping.** Unavailable is an honest answer: no captions, wrong language and premieres are reported, not retried forever. Source blocks trigger cooldown, not endless attempts.

**Evidence home.** `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.

**Known gap to close - product, not failure.** Long-video segment retrieval. This is the single biggest unbuilt capability in the archive and it is explicitly one of Bharat's stated concerns.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product)

**Goal (his terms).** One thing, and it is the reason the project exists: his own desktop agents connect to the local MCP server and can intelligently search this archive and autonomously work from it on his behalf - an answer drawn from his archive the way an assistant answers from memory, short, sourced, expandable, never a wall of context. He corrected the earlier framing on 2026-11-18: an automated daily brief is not wanted (D-059).

**What "Done" looks like to him & how things are supposed to work.** This is what everything else exists to feed, and he has said what it is twice: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library," and "I don't want the harness. I want the app." Done has three faces.

- **The agent, unattended.** He points an agent he already uses at the local MCP server with a real GTM problem - his own example is a campaign at a 0.6% reply rate - and the agent can work it end to end: frame angles, `search` for tables of contents, `pull` the best refs under one budget, `narrow` as the question sharpens, `read_source` only where it matters. Full coverage across tweets, threads, X Articles and long videos, and no context flooded with irrelevant tokens. Intent and content rules: `docs/PRODUCT-INTENT-MCP.md`.
- **The answer.** He types "what's working in cold email right now, with examples" into his agent and gets a tight, sourced answer drawn from his own archive - the way an assistant answers from memory: intent decomposed into a search cone, budgeted evidence, minimal context pollution, sources expandable on demand. It spans the whole archive: tweets, threads, X articles and long videos. A question about what people are saying does not come back as twenty videos and zero tweets when 174 tweets match.
- **The trust bar.** An answer is trustworthy only if every citation resolves to a real stored item. The model can never invent a source, and an answer or brief that cannot be verified says so instead of guessing. Retrieval is manifest-first and budget-aware, and placeholder vectors or shared-token coincidence are never proof.
- What embarrasses him: a "SEARCH ERROR" greeting him, a 470-item "need attention" pile, an answer citing something that is not in the archive, a brief that reads like a status report.
- What genuinely good looks like: he stops being able to tell the difference between asking his archive and asking a well-read friend.
- The Library exists so he can verify storage. It is never the destination, and polishing it is not progress.

**All user standards.**
- The one-sentence test governs every choice here: does this replace him opening X? (D-003/D-048)
- No invented sources, no unverifiable answers, no summary standing in for a citable segment.
- Every claim carries an addressable ref - `tweet:`, `thread:`, `article:`, `youtube:` - so it can be expanded on demand.
- Evidence packs are budgeted and cited; never dump the archive into context (D-031).
- Verify parents, spans, pinned model and cross-kind semantic retrieval. Reject placeholder vectors and shared-token coincidence as proof (D-031).
- Filters precede ranking; draft criteria stay separate from applied filters.
- The app never lies: truthful statuses, explicit degraded states, real attention counts (D-019/D-032).
- No feature may demand his supervision to operate.
- The model and tier behind the LLM layer are his decision, not mine. No brief work is owed (D-059).
- The Library view is a storage-verification surface. Do not polish it (it is not the product).

**Design principles worth keeping.** Manifest-first: search returns tables of contents with descriptions and refs; `pull` fetches exact content under one total budget and never pays twice for the same chunk; `narrow` re-scores what is already in hand without touching the archive. Refs are addressable (`tweet:ID`, `thread:ID`, `article:ID`, `youtube:VID:lang:gen#IDX`, `youtube:VID:lang:gen@box:bN`) so an answer can always be expanded.

**Evidence home.** `docs/EMBEDDING-*`, `docs/X-SOURCE-PROJECTION-NOV12.json`, `docs/LLM-LAYER-LIVE-2026-11-18.json`; the ledger for defects.

**Known gaps to close - these are the transformation's centre of gravity.**
- ~~The MCP memory-answer is the product and it fails on his real questions (OF-176).~~ **Fixed 2026-11-18.** The archive was fine; the ranker was a monoculture because it cut each branch by score alone, and a video-heavy archive made every other kind unreachable before ranking started. Both surfaces now guarantee each kind/family a small floor of slots: `_branch_ranks` in `search.py` (per kind) and `_chunk_order` + `_select_balanced` in `manifest.py` (per family, with `WEAK_FAMILY_REL` so a far-below-top row is not padded in). His three questions now return 4 kinds each instead of 20 videos. Fusion weights and content-hash dedupe were left alone deliberately - separate defects, and changing them now would confound the measurement. Ledger: OF-176.
- ~~The empty-index window is a silent-answer defect.~~ **Shipped 2026-11-18 (`c5ecf50`), options 1 and 3 together as Littlebird ruled.** `snapshot()` no longer takes `HEAVY_WORK` at all. The window was **~7 minutes wide** (a real backup held the lock for 414.2 s) and re-opened after every restart; measured on a copy of production (`tools/empty_index_window_check.py`, `docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`), a cold `snapshot()` with a 5 s wait returned **0 sources** while the backup held the lock, and the same build **without** the lock finished in **17.0 s** with **2,089 sources** while the backup still completed and verified. Option 3 is the half that matters beyond this one defect: a failed rebuild can never again be reported as an empty archive. With a previous build the last good snapshot is served flagged `Snapshot.stale`, and `manifest.search`, `manifest.narrow`, `research.research` (plus `degraded`/`index_stale`) and `archive_status` each say so in their own answer; with nothing to serve, `IndexUnavailable` is raised and surfaces as an explicit "do not conclude the archive is empty" line. **Option 2 shipped (`52fca6c`)** as `_HeavyDb`: `HEAVY_WORK` is taken per statement, never across the 180 s `call_llm` window, and two tests pin both halves.
- **A NULL timestamp cutoff silently hid rows written after an empty index build (OF-178, found and fixed 2026-11-18).** The incremental refresh filters `>= max(ts)`. On an empty table that cutoff is `NULL`, `>= NULL` selects nothing, and the new signature is stored as seen anyway - so every row present at that moment stayed invisible until the 30-minute full rebuild. It was found by the concurrent-writer test Littlebird set as the gate on divergence 2, not by inspection, and reproduced in 19 of 25 trials. `old[-1] is None` now forces a full load. This is the same failure class as the empty snapshot and OF-176: the retrieval layer answering confidently from a state it has not actually checked.
- **The manifest is largely placeholders, and that is the real retrieval gap today.** Audited read-only against the verified backup: 789 failed tweets / 441 null-pending, 25 failed articles, 134 failed threads, 314 box-failed transcripts, and only ~11 Topic Boxes and zero short/long/thread summaries have ever completed. So video rows render `(segment; Topic Boxes not built for this video)` and tweets render `(AI description pending)`. OF-177 fixed the *generator* of those parks (`e8b75a3`); the 1,282 already-parked rows still wake at 03:00 EST, and `/v1/llm/status` now reads `waiting: 314 boxes / 612 short / 230 long / 139 threads / 29 articles`. D-060's content rules cannot be met by a placeholder, so draining this backlog is part of the product, not housekeeping. **The queue now buys its window instead of one item at a time (2026-11-18, direct directive):** one request carries a budget-sized batch (150 short posts, 60 long items) and every result is keyed by the id that was sent, so 612 short posts cost 5 requests instead of 58 and 398 long items cost 7 instead of 398. The binding limit is the *response*, not the input - Gemini counts thinking tokens against `maxOutputTokens` too - so `call_llm` raises the ceiling to 65,535 on every call and the batch is sized to fit inside it. Boxes stay one request per video because a transcript is up to 700k characters.
- **The embedding path is one atomic tuple with one visible outcome (B.4, `9d03cf3`).** OF-048/049/065/081 were one silence: a complete source stored with no vectors, or vectors and spans that disagreed, and nothing anywhere saying which. `_auto_embed` now returns `provided` / `computed` / `empty` / `unavailable`; a source with no text can never keep a vector (that `or` generated the placeholder vector on every partial stub); vectors without spans are dropped and recomputed, never stored half-consistent; and an encoder exception on the X batch path no longer rejects the batch - the source is written and the existing `EMBEDDING_FAILED` channel names the item. Legacy placeholder rows still need one production `backfill-embeddings` run.
- **Littlebird's five conditions for calling the MCP layer done** (18:58 UTC, thread `d2e33f47-19e2-4054-b4bd-a57855203492`): (1) no empty or silent answers, ever; (2) no monoculture in any answer; (3) the unattended loop runs inside budget and Bharat judges the refs good; (4) `research.py`'s answer path is wired as the product, not a side tool; (5) one clean backup-window morning cycle.
- The brief surfaces (`/v1/brief`, `daily_brief`, `#/brief`) exist and work. Nothing is owed to them, and no email push will be built (D-059).
- Answer trustworthiness is the standing bar: every citation must resolve to a real stored item, and nothing unverifiable may be presented as an answer.
- The LLM layer works end to end, but the configured model's free quota (20 requests/day) cannot serve the queued backlog on its own. Model/quota strategy is Bharat's decision, not a code question; batching already cut the request count to ~324 so the tier's request cap is no longer the dominant cost - the 314 un-batchable box requests are.
- **The transformation map is complete for Areas A-F and covers 92% of the ledger** (\docs/TRANSFORMATION-MAP.md\): 80 FIXED + 78 PARTIAL/OPEN structurally claimed = 158 of 171 entries. Of the 91 not-yet-fixed entries, 78 (86%) have a named rebuild that removes their generator. Genuinely unassigned: OF-071 and OF-108 (installer/packaging, explicitly outside Areas A-F). Two roots are this project's own, and both are now fixed: OF-177 (`e8b75a3`) and OF-178 (`22f988a`). Coverage is measured as coverage + preservation risk, not roots claimed, because 80 roots are already fixed by point patches and a rebuild can silently re-create them.
- **OF-177 is the largest product failure and had no ledger entry until 2026-11-18. FIXED (`e8b75a3`) after Littlebird endorsed (a)-(d) with two additions.** A provider-wide 429 became 1,282 per-row parks: `_fail` copied the provider `retryDelay` onto each row, so one global limit was materialised as N independent parks with no circuit breaker; `*_attempts` was incremented and never read; a permanent condition (transcript over `max_input_chars`) was expressed as a 30-day retry. Now: a provider-shaped failure trips **one in-memory gate** (`_PROVIDER_GATE`) and the row stays pending with its reason (`ai_error`/`box_error`), the stored per-row `retry_after` is the durable backstop so a cold restart costs **one probe call**, and `step()` refuses to reach the provider while the gate is open. The attempt ceiling reads the columns already written and goes `terminal`; terminal is operator-reversible (`requeue_terminal`, `POST /v1/llm/requeue`, one button in the settings card). Content-shaped conditions are terminal at first failure (`PermanentJobError`). `queue_status` reports **pending / waiting / needs_attention / done**; the gate is a **banner** from `/v1/llm/status`, never a bucket. Not re-armed (Littlebird e): the 1,282 rows wake on their own 03:00 EST schedule. **Claude is removed from the pipeline permanently (2026-11-18, direct directive): Littlebird is the permanent brainstorm advisor and the only endorser, and the batched Claude prompt is cancelled and must never be sent.**
- **The machine clock is GMT-5 (EST); his day is IST.** Every schedule must be stated with an explicit offset (03:00 machine-local EST = 13:30 IST), never bare. Changing the machine timezone would move every \schtasks\ trigger and is his decision.
- Long-video segment retrieval (shared with Area D).

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

**Goal (his terms).** He never worries about it. Backups exist and actually restore; his disk is never near-full; the app does not quietly eat his machine.

**What "Done" looks like to him & how things are supposed to work.** He never worries about it. That is the whole standard, and it is measured by what never reaches him.

- A backup taken at archive scale restores to an identical archive - row counts, vectors and all - and he can prove that because verification records the counts rather than asserting success.
- Backups run on demand and on schedule without disturbing a running collection, without replacing the live connection and without waiting on YouTube work.
- His disk never approaches critical. When space is needed, only verified reclaimable caches are cleared, and nothing he collected is lost to make room.
- Memory stays in a sane envelope while the app is doing real work on a machine he also uses for his business.
- If memory is the last thing that is still wrong, that is acceptable for a while. Trading retrieval quality, capture fidelity or concurrency to hit a RAM number is not.
- His machine is his office. Nothing here may hog it, heat it up or surprise him while he is on a call.
- What he would call a failure: a backup that exists but has never been restored, a disk that got to critical without warning, an app that eats his laptop to look efficient.

**All user standards.**
- Backups are independent snapshots: they must not replace the live connection or wait on YouTube work.
- A backup is not real until it has been restored and verified; verification writes `last_verified_backup.json` with row counts.
- Preserved thresholds: stop at 512 MiB free, resume at 1 GiB, warn at 5 GiB.
- When disk is needed, clear only verified reclaimable caches with no data loss (D-042).
- RAM work comes LAST and never changes retrieval or concurrency to hit a number (D-003).
- His laptop is production. Nothing may be scheduled, packed or checkpointed in a way that degrades it for him.
- Packaging keeps the app installable and self-starting after a reboot without a terminal, a console window or a manual step.

**Preserved thresholds.** Backup stop at 512 MiB free, resume at 1 GiB, warn at 5 GiB.

**Design principles worth keeping.** A backup that has never been restored is a rumour: verification writes `last_verified_backup.json` with row counts.

**Evidence home.** `docs/BLAS-RESOURCE-LIVE-OCT12.json`, `RELEASE-GATES.md`, `docs/LIVE-INTERACTION-CHECKS.md`.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

This area owns how the work is governed and verified (D-001/D-004/D-008-D-010/D-014-D-016/D-040/D-044-D-049).

**What "Done" looks like to him & how things are supposed to work.** He never watches this work. He only ever sees its absence of noise.

- The ledger is near-empty, and what remains is an honest NOTRUN with a named reason rather than a comfortable pass.
- Failures stop accruing because the code stopped generating them, not because the rows were closed.
- Nothing in the app ever tells him a comfortable lie, and nothing asks him to re-approve something already settled.
- No session stops to ask him a question Littlebird can answer, and no session spends his time re-deriving what the documents already hold.
- When he does look, the record of what was tried, what was proven and what is still open is short enough to read and specific enough to trust.
- What he would call a failure: a green build presented as a fix, a test suite presented as live proof, a ledger worked row by row for months while the underlying code stays the same.

**All user standards.**
- The ledger is read for patterns, never worked row by row (D-049). A ledger with a hundred open rows is evidence the code is not good enough, not a queue to grind.
- A fix is real only when installed behaviour changes and the failure stops accruing; a green build, a passing test or a changed flag is not a fix (D-008/D-039).
- Never claim live PASS from builds, fixtures, flags or counts; preserve NOTRUN/BLOCKED honestly.
- Read a requested file whole in the main session, never a summary of it (D-011).
- Stage named files only, commit and push each intended change; never mass-stage CRLF noise (D-012).
- Browser: one command stream, the user's x.com/home tab untouched, owned background tabs only, "Allow remote debugging?" at most once per workday (auto-clicked by the `BraveDebugWatcher` task, never clicked manually), timeouts >= 900000 ms.
- Ask Littlebird before any higher-risk action and route all context and next-step questions to it, not to him (D-041/D-044); Littlebird is always used in default mode, never max (D-050). **Claude is never consulted - removed from the pipeline permanently 2026-11-18 - and the cancelled prompt at `%TEMP%\opencode\claude_msg.txt` is never sent; its §8/§9 content stays valid only as input for Littlebird.**
- Run a counsel check at load-bearing conclusions before implementing, and prefer `opencode/beam` for verification.
- Both documents stay divided by work area with the two required subsections detailed; one home per fact; over-budget subjects move to a topic-owning file with a pointer.


**Mechanics moved.** The ledger's mechanics, what counts as a real fix, browser discipline, verification, the higher-risk forbiddens, the closed-paths register, the document protocol and the test commands live in `docs/WORKING-PROTOCOL.md` - one home per fact, and this file stays inside its budget.
