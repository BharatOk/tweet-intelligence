# Tweet Intelligence - Project Intelligence

Orientation: durable record of what Bharat wants and rules that must never regress. Root carries global registers + work-area index; per-area detail in `work areas\`. Failures: `ObservedFailures.md`; protocol: `docs\WORKING-PROTOCOL.md`.

**Reading rule (D-049):** keep the bird's-eye view. A paragraph that only makes sense staring at one ledger row belongs in the ledger. The failure ledger is a symptom list, never a work plan.

**Document map.** Root = global registers + work-area index. Per area: ONE unified file `work areas\<X> - <name>.md` (`A`–`I`, per D-112/D-113) with full section set incl. `What "Done" looks like` + `All user standards`. Over-budget topics get a topic-owning file.

## Global cross-area record

### Standing Directives & User-standards (stable IDs)

Every durable user instruction restated once as an imperative (full historical verbatim archive in `work areas/G - protocol.md` Part 3 and each owning work area `work areas/A..I`).

- D-001 [session-log] (G) Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compa (Full: `G - protocol.md`.)
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in the project root with GitHub diff history; never mirror them. (Full: `G - protocol.md`.)
- D-005 [authority] (global) Apply later user decisions, amend conflicting plans, distinguish attached instructions from requests, (Full: `G - protocol.md`.)
- D-006 [approach] (global) Serve user goals; avoid mechanism fixation/overcomplication; audit your approach/evidence adversarially; (Full: `G - protocol.md`.)
- D-007 [scope] (global) Exempt transformation work from surgical-only limits; restructure/rewrite as justified by user goals while preserving every u (Full: `G - protocol.md`.)
- D-008 [evidence] (G) Inventory/live-test every popup/app control and plausible cascade; (Full: `G - protocol.md`.)
- D-009 [failures] (G) Apply ObservedFailures.md exact Mandatory update protocol: search root cause first, edit named fields in place, (Full: `G - protocol.md`.)
- D-010 [notes] (G) Keep `project&session notes.md` lean/current; move topic detail, replace stale lines, and read it plus this record after compaction.
- D-011 [reading] (global) Read requested files in main via `Get-Content -LiteralPath "path" -Raw`; finish truncation without delegation/summaries.
- D-012 [git] (global) Commit/push each intended change through Git CLI, stage named files, preserve unrelated dirty work and shallow history.
- D-013 [execution] (global) Do not revive mandatory delegation/main-work prohibitions; execute appropriately and delegate requested side tasks.
- D-014 [browser] (G) Use documented browser-use in the existing signed-in browser; preserve tabs/profiles, (Full: `G - protocol.md`.)
- D-015 [reconnect] (G) Drop stale browser-use connections and connect fresh before diagnosis; (Full: `G - protocol.md`.)
- D-016 [deployment] (G) Match contexts/executing code; pin owned tabs/window, revalidate IDs, await commands before dependent work.
- D-017 [windows] (B/G) Use owned background X tabs in the existing window; no new/user-window closure or focus/state changes; (Full: `G - protocol.md`.)
- D-018 [debugger] (B/G) Scope debugger to owned X focus/viewport; detach on terminal/Stop/failure, respect notice cancel, (Full: `G - protocol.md`.)
- D-019 [observation] (B) Observe source/pipeline every couple seconds; hold/fix first missed expansion/thread/article/stall without user supervision.
- D-020 [volume] (A/B) Preserve 200+ observed committed roots across continuation; exclude descendants/updates, (Full: `G - protocol.md`.)
- D-021 [observer] (B) On observation loss, actually Pause/verify, retain item/tabs/counts/deadlines and Resume SAME run after recovery; (Full: `G - protocol.md`.)
- D-022 [history] (B) Keep terminal failed rows immutable; use explicit linked retry with committed cursor if a successor is necessary.
- D-023 [stream] (B/G) Use one browser stream; read files/HTTP during observation, Pause before separate inspection, then Resume same run.
- D-024 [saved-stop] (B) Temporarily bypass only necessary tests; preserve complete checkpoints and restore/verify production stopping/configured cap (Full: `G - protocol.md`.)
- D-025 [X-source] (A) Reveal full long posts/direct/quoted articles/authored threads; verify end/parent/quote identity, reject incomplete previews.
- D-026 [DOM] (A) Use visible expansion text/correct scope, tolerate replaced/virtualized DOM; (Full: `G - protocol.md`.)
- D-027 [network] (A/B) Pause online budgets/retain state/recover brief/repeated/long outages; responsive Stop, no end/logout from outage/bootstrap.
- D-028 [database] (C) Keep Core sole DuckDB owner; inspect HTTP/test temp DBs, prove restart identity, never infer lock from wrapped I/O error.
- D-029 [YouTube] (D) Use API worker/no acquisition tabs; honor policies, persist channels, full parents/cues/chunks/vectors and valid staging until ACK.
- D-030 [source-links] (D) Allow intentional source/timestamp tabs; close owned tests, never re-investigate confirmed personal YouTube browsing as an (Full: `G - protocol.md`.)
- D-031 [embeddings] (E) Verify parents/spans/pinned model/cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- D-032 [startup] (C) Deliver reliable unattended Core/startup/extension Start; avoid repetitive status reports/attention; never restart a healthy owner.
- D-033 [attribution] (B) Respect confirmed human Wi-Fi/minimization/notice/restoration actions unless new evidence proves an app fault.
- D-034 [iteration] (A/G) Use focused tests/content builds, full worker/UI/release builds and installed proof; never reload an active run for convenience.
- D-035 [continuation] (global) Separate unfinished features/gates, preserve all requirements, continue autonomously and avoid repeat approvals.
- D-036 [considerations] (G) Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts, (Full: `G - protocol.md`.)
- D-037 [reassessment] (global) Pause live testing; reassess all subsystems from user goals, challenge assumptions, (Full: `G - protocol.md`.)
- D-038 [preservation] (global) Before EVERY code change preserve every useful behavior, however small; (Full: `G - protocol.md`.)
- D-039 [transformation-acceptance] (global/G) After transformation, reproduce EACH open ObservedFailures entry against installed behavior; (Full: `G - protocol.md`.)
- D-040 [compaction-ack] (G) At every `<conversation-checkpoint>` block: acknowledge at most ONCE per block then continue silently; (Full: `G - protocol.md`.)
- D-041 [littlebird-context] (global) Prefer Littlebird for context when genuinely unclear; (Full: `G - protocol.md`.)
- D-042 [disk] (F) When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, (Full: `G - protocol.md`.)
- D-043 [continuity] (global) Never idle or stop while waiting on a long-running process; keep productive work going in parallel; (Full: `G - protocol.md`.)
- D-044 [higher-risk-ask] (global) Always ask Littlebird before taking any higher-risk action; (Full: `G - protocol.md`.)
- D-045 [transformation-mode] (global) While in transformation mode, continue transforming/surgical edits until the codebase is according to standards (Full: `G - protocol.md`.)
- D-046 [checkpoint-path] (G) On this machine the transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py` (the (Full: `G - protocol.md`.)
- D-047 [littlebird-exception] (G) For the document-transformation task itself (the two session documents, driven by the skill + global instruction), (Full: `G - protocol.md`.)
- D-048 [transformation-v2] (global) 2026-11-18, direct user directive. Codebase is partly a weaker model's work; (Full: `G - protocol.md`.)
- D-049 [no-whackamole-documents] (global) 2026-11-18, direct user directive. Both primary project documents must be reoriented to the bird's-eye view (Full: `G - protocol.md`.)
- D-050 [littlebird-mode] (global) 2026-11-18, direct user directive. Always use Littlebird in its default mode - never switch it to max.
- D-051 [claude-scope] (global) 2026-11-18, amended same day. Every file originally created or fixed by Claude is outside the transformation directive (Full: `G - protocol.md`.)
- D-052 [littlebird-clarity] (global) 2026-11-18, direct user directive. Whenever anything is even slightly unclear about user intent, (Full: `G - protocol.md`.)
- D-053 [claude-brainstorm] (global) 2026-11-18 - RETIRED: Claude is permanently removed from the pipeline; D-054a supersedes.
- D-054 [mcp-layer] (E, global) 2026-11-18, direct user directive, "supremely durable", amended same day. (Full: `G - protocol.md`.)
- D-054a [mcp-layer-amendment] (E, global) 2026-11-18, direct user directive. **Claude is removed permanently; (Full: `G - protocol.md`.)
- D-055 [claude-change-verdict] (global) 2026-11-18, amended by D-063. For changes already made to Claude-authored files before D-051 existed: read th (Full: `G - protocol.md`.)
- D-056 [advisor-one-prompt] (G) 2026-11-18, direct user directive. Every advisor exchange is one complete, (Full: `G - protocol.md`.)
- D-057 [screen-off-input] (G) 2026-11-18, direct user directive. Screen-off is not a blocker. (Full: `G - protocol.md`.)
- D-058 [littlebird-new-chat] (G) 2026-11-18, direct user directive. When a Littlebird chat gets long, ask the question in a **new** Littlebird chat. (Full: `G - protocol.md`.)
- D-059 [product-is-mcp] (global) 2026-11-18, direct user directive, supersedes the daily-brief half of the product definition. The goal is that his desktop agents, given the local MCP server, can intelligently search his archive and autonomously work on his behalf through the local MCP tools - the server is the information/intelligence layer. An automated daily brief is explicitly **not** wanted ("That's wrong"); nothing is owed to `/v1/brief`, the `daily_brief` tool, the email push or the writ…
- D-060 [manifest-content-rules] (E) 2026-10-15, binding. Manifest shows AI descriptions, never exact post text. (Full: `G - protocol.md`.)
- D-061 [one-ref-per-box] (E) 2026-10-15, direct user directive to Claude. One ref must return one whole Topic Box as text in a single MCP response, (Full: `G - protocol.md`.)
- D-062 [agent-owns-operations] (global) 2026-11-18, direct user directive, durable. Operational decisions are not his: restarts, deploys, tuning, (Full: `G - protocol.md`.)
- D-063 [mcp-brainstorm-gate] (E, global) 2026-11-18, amends D-054a. No change to MCP/retrieval/manifest layer files (`mcp_research_tools.py`, (Full: `G - protocol.md`.)
- D-064 [user-over-littlebird] (global) 2026-11-18, direct user directive. **Where Littlebird contradicts something Bharat explicitly stated, (Full: `G - protocol.md`.)
- D-065 [captures-no-wait] (A/B) 2026-11-19, direct user directive. **Never wait for a scheduled automation time to run a capture while completing the (Full: `G - protocol.md`.)
- D-068 [no-artificial-constraints] (global) 2026-11-19, direct user directive. **Do heavy work; do not feel constrained; (Full: `G - protocol.md`.)
- D-067 [x-durability-soak] (A/B) 2026-11-19, direct user directive. **Full text:** `work areas\A - X capture.md` "Moved global directives (from proje (Full: `G - protocol.md`.)
- D-069 [no-silent-affordance-skip] (A/B) 2026-11-19, direct user directive. **Full text:** `work areas\A - X capture.md` "Moved global directives (fr (Full: `G - protocol.md`.)
- D-070 [deterministic-carrier] (A, E, global) 2026-11-19, counsel 9.7/10 + verified. **No T3 scheduled task can be a durable unattended carrier in th (Full: `G - protocol.md`.)
- D-071 [no-time-bound-dependencies] (global) 2026-11-19, **direct user directive, permanent, (Full: `G - protocol.md`.)
- D-072 [disable-dedup-scroll-older] (A) 2026-11-19, direct user directive, temporary for 1000-item X soak; (Full: `G - protocol.md`.)
- D-072a [x-capture-budget-defect] (A) 2026-11-21, root cause established; fix designed, NOT implemented. (Full: `G - protocol.md`.)
- D-066 [backfill-agy-monitored] (E, global) 2026-11-19, direct user directive, amended same day. (Full: `G - protocol.md`.)
- D-073 [tab-hygiene] (G, A, global) 2026-11-19, direct user directive. **Full text:** `work areas\G - protocol.md` "Moved global directives (from pro (Full: `G - protocol.md`.)
- D-074 [advance-in-parallel] (global) 2026-11-19, **direct user directive, durable.** Verbatim: "this thousand item work will run for a long time I'm (Full: `G - protocol.md`.)
- D-075 [no-idle-on-long-child] (global) 2026-11-19, **direct user directive, corrective and permanent.** Verbatim: "why are you waiting for that thou (Full: `G - protocol.md`.)
- D-076 [verify-dont-declare-gated] (global) 2026-11-20 ~00:4xZ, **direct user directive, clarification, (Full: `G - protocol.md`.)
- D-077 [browser-tabs-and-allow-engine] (G, A, global) 2026-11-20, **direct user directive, durable.** "never leave orphaned tabs that you created". (Full: `G - protocol.md`.)
- D-078 [no-fake-limitations-use-tools-freely] (global) 2026-11-20, **direct user directive, corrective, (Full: `G - protocol.md`.)
- D-079 [test-everything-never-idle] (global) 2026-11-20, **direct user directive, corrective, (Full: `G - protocol.md`.)
- D-080 [full-autonomy-no-blockers] (global) 2026-11-20, direct user directive, CORRECTIVE, PERMANENT; (Full: `G - protocol.md`.)
- D-081 [shrink-observed-failures] (global) 2026-11-20, CORRECTIVE, PERMANENT, amends D-048/D-080). (Full: `G - protocol.md`.)
- D-082 [test-like-user] (global) 2026-11-20, CORRECTIVE, PERMANENT, compounds D-079/080/081. (Full: `G - protocol.md`.)
- D-083 [root-cause-every-anomaly] (A/B) 2026-11-20, durable: never ignore any soak failure/anomaly - root-cause it yourself and permanently fix the c (Full: `G - protocol.md`.)
- D-084/085/086/087: Littlebird NEVER down; DELEGATE her tasks to hy4-flash vision subagent (exact prompt -> full reply); (Full: `G - protocol.md`.)
- D-092 [llm-routing] (E, global) 2026-11-20/21, direct user directive. **Authoritative spec:** `work areas\LLM architecture - model routing, (Full: `G - protocol.md`.)
- D-093 [doc-hygiene] (global, G, 2026-11-21, PERMANENT). **Full text:** `work areas\G - protocol.md`. (Full: `G - protocol.md`.)
- D-094 [investigation-safety] (global) 2026-11-21, from user prompts in the 7th-marker transcript window. (Full: `G - protocol.md`.)
- D-095 [false-limit-signals] (global) 2026-11-21, direct user directive, PERMANENT. Verbatim: a recurring false signal in context says "Budget: ~2 ca (Full: `G - protocol.md`.)
- D-096 [feed-not-exhaustible] (A) 2026-11-21, direct user clarification. **Full text:** `work areas\A - X capture.md` "Moved global directives (from (Full: `G - protocol.md`.)
- D-097 [x-script-robustness] (A/B, 2026-11-21, direct). **Full text:** `work areas\X Script Robustness and Reliability.md` §1. (Full: `G - protocol.md`.)
- D-100 clarification [MAIN-work model preference order] (2026-11-23, user-verbatim, PERMANENT, SUPERSEDES prompt-440 Big-Pickle-first). (Full: `G - protocol.md`.)
- D-106 [no assumed blockers; retry then web-research] (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT). (Full: `G - protocol.md`.)
- D-108 [never idle / never wait on few subagents; always reveal gaps + orchestrate wide] (2026-11-23, user-verbatim, PERMANENT, HARD, (Full: `G - protocol.md`.)
- D-107 [build mode = active driving, no schedule-waiting, no blocker framing] (2026-11-23, user-verbatim, PERMANENT, WHOLE PROJECT). (Full: `G - protocol.md`.)
- D-106a [conditional build-mode backfill pivot if X deliberate block PROVEN] (2026-11-23, user-verbatim, PERMANENT). (Full: `G - protocol.md`.)
- D-105 [reporting gaps mandates immediate advancement] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\G - protocol.md` §4aa. (Full: `G - protocol.md`.)
- D-104 [universal error capture + single UI errors screen] (2026-11-23, user-verbatim, PERMANENT). (Full: `G - protocol.md`.)
- D-103 [X deterministic no-missed-items standard] (2026-11-23, user-verbatim, PERMANENT). (Full: `G - protocol.md`.)
- D-102 [X content-script durability standard] (2026-11-23, user-verbatim, PERMANENT). **Full text:** `work areas\X Script Robustness and Reliability. (Full: `G - protocol.md`.)
- D-101 [X deterministic miss observer] (2026-11-22, user-verbatim, PERMANENT). **Full text:** `work areas\X Script Robustness and Reliability.md` §0. (Full: `G - protocol.md`.)
- D-098 [agent-owns-completion-no-user-decisions] (global, 2026-11-21, direct, PERMANENT - preserve verbatim intent). User directive (verbatim): "Save permanently that none of those are blockers and none of those are my decisions. Nothing is my fucking decision ever. I have already told you and expressed every single fucking thing about how the project should behaves. So nothing should need my decision. Never block yourself on my decision and save every single fucking thing that I'm saying here…
- D-099 [never-pause-while-gaps-open] (global, 2026-11-22, direct, PERMANENT). User directive: never pause the goal or stop a turn while gaps remain o (Full: `G - protocol.md`.)
- D-100 [orchestrator-subagents] (global, 2026-11-22, direct, PERMANENT, STRENGTHENED 2026-11-22). (Full: `G - protocol.md`.)
- D-109 [command-watchdog-timer] (global, 2026-11-23, user-verbatim, PERMANENT). Full rule: `AGENTS.md` §9 + `work areas\G - protocol.md` §D-109. (Full: `G - protocol.md`.)
- D-110 [24-7-zero-idle-go-sqlite] (global, 2026-12-13/14, PERMANENT): Native Go `ti-core.exe` + orphan-free `ti-mcp.exe` (0 `net/http`, 0 `crypto/*`, `.data < 1 MiB`) over bounded SQLite WAL + FTS5 + `extra_vecs`. Hard 8 GB laptop budget: **IDLE = `0.0 MiB RAM / 0.0% CPU`**, **ACTIVE < `50 MiB`**. 24/7 X capture runs via Cloudflare Worker → GitHub Actions (`master` `scripts/x_cloud_collector.py` → `cloud-x-feed`) strictly for notifications-ON (`device_follow`) authors; `\TweetIntelCloudSync` syncs in `< 10s`.
- D-111 [x-media-vision-intelligence] (I, E, 2026-12-14, PERMANENT): Every attached X image is recorded in `tweet_media`, downloaded locally to `data/media/x/` (`sync-media`), processed with Vision LLM ONLY (OCR fallback permanently removed per D-114) (`drain-media`, indexed into FTS5 + `extra_vecs`), served via `/v1/media/x/{filename}`, and delivered automatically (text + native MCP `image` blocks) whenever desktop agents call `pull`, `read_source`, `get_tweet`, or `read_media`.
- D-112 [unified-docs-and-github-mcp-ownership] (G, global, 2026-12-14, PERMANENT): Gemini is sole manager of context docs and primary codebase owner via VM + GitHub MCP; T3 Code (`opencode/muse-ember-1.1-free` `max`, never Hydrogen quota) executes Windows builds and live empirical proofs. Every work area (`A`–`I`) uses ONE unified file (no `(intelligence)`/`(notes)` splits); root caps: `project intelligence.md <= 35,000` chars, `project&session notes.md <= 15,000` chars.

### Product Definition & Done Standard (Littlebird-verified, 2026-11-18)

**The archive is not the product.** In Bharat's words: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library." The Library view exists so he can check that storage is correct; polishing it is not progress.

**The product is one experience: the local MCP server as his agents' intelligence layer.** Corrected by him 2026-11-18, verbatim: *"I do not want an automated daily brief. That's wrong. The goal of this project is that my desktop agents with access to this local MCP server should be able to intelligently search from and autonomously work on for me through this database, through the local MCP tools, as the information intelligence layer."*

So the definition of done is: an agent he already runs (Codex, Claude, anything MCP-capable) points at the local server and can (a) ask real questions about his niche and get trustworthy, sourced answers drawn from his archive, and (b) do actual work on his behalf from that material - not just retrieve rows. Retrieval quality is therefore the product, and every MCP tool is a product surface, not plumbing.

What that requires, concretely: intent decomposed into a search cone; token-budgeted evidence packs; minimal context pollution; sources expandable on demand; every claim traceable to a stored record. Design phrase: "manifest-first, budget-aware, iterative, minimal pollution."

**The work it is for, in his words (Oct 2026, to Claude).** "A database with semantic search and appropriate embeddings ... for just GTM related use ... so that autonomous agents like Claude Code ... can do my GTM delegated work for me based on the latest ideas from the experts that I follow on YouTube and X." Worked example: a 0.6%-reply-rate campaign, handed to Claude Code, which pulls via browser+MCP everything relevant on why replies are low. Data bar: "the exact specific and good amount of data needed ... not so much that Claude's context window gets unnecessarily filled with ... irrelevant data."

That is why the layer is manifest-first: the old server dumped whole documents, and `get_video_transcript` alone could put 100k tokens into an agent's context. Full intent + content rules: `docs/PRODUCT-INTENT-MCP.md`.

**The daily brief is not a goal** (superseded 2026-11-18). The `GET /v1/brief` surface, the `daily_brief` MCP tool and the `#/brief` landing route exist and work, but nothing is owed to them: no email push, no written edition, no brief polish. Do not spend product time there unless he asks.

He added, plainly: **"I don't want the harness. I want the app."**

**The one-sentence test for every part**, his words: **"The test of everything you build is: does this replace me opening X?"** Any part whose definition of done does not serve that test is mis-prioritized, however green it is.

**His time is the currency.** "Using Codex is literally costing me revenue." A transformation that halves the ledger without moving the product toward "never open X" would disappoint him more than the ledger does.

**Part-by-part done:**

- **Product (the MCP intelligence layer): FIRST.** Every MCP tool answers truthfully and usefully across the whole archive - tweets, threads, articles, long videos - with sources, so an agent can work from it unsupervised.
- **X capture:** the full authored content, or an explicit marked gap. Never a silent truncation. He prefers a marked partial over both a failed run and a fake complete.
- **Runs:** "it just works while I am not watching", truthful state on return, immutable terminal rows, no silent restart or re-scrape (his most-hated class).
- **Core/startup:** invisible. He turns the machine on and it is there. Never disturbed while healthy.
- **YouTube:** second to X. His stated top retrieval concern is **long-video segment retrieval** - finding the moment inside a ~290k-character transcript. Mechanism proven; the remaining gap is description coverage.
- **UI:** honesty only. "Quiet correctness he never has to look at."
- **Operations:** backups that restore, disk never near-full, RAM LAST.
- **Ledger:** its own obsolescence - near-empty, every survivor an honest NOTRUN with a named reason, and failures that stopped accruing because the code stopped generating them.

**Non-tradeables:** capture fidelity with no silent loss; unattended truthfulness; evidence over green ("green builds repeatedly coexisted with broken behavior"; "never redefine done around existing passes").

### Priority Order (Littlebird)

MCP retrieval and tool quality > X capture > unattended runs > Core > YouTube > UI honesty > RAM. When two tasks compete, the higher one wins even if the lower one is easier.

### Project Overview / Landscape

A local-first personal intelligence system for Bharat's niche: it captures the X accounts he follows (posts, long posts, threads, X articles, quoted material) and tracked YouTube channel transcripts into SQLite WAL + FTS5 + IVF16 (DuckDB retired) with local embeddings, then serves that memory to his agent over MCP/HTTP.

Phase history: initial build -> reliability/failure-hunt phase (the ObservedFailures ledger grew to 100+) -> Claude-edition integration (settings-driven LLM layer, in-memory vector index, manifest-first retrieval, rejected-posts store, topic boxes) -> goals-first reassessment (`docs/GOALS-FIRST-REASSESSMENT-OCT16.md`) -> **current transformation phase (D-045/D-048)**, whose whole premise is that a 100+ entry ledger is a symptom of code quality, not of bad luck.

Durable state lives on disk in this file, the notes file and the per-area owning files, because native compaction loses nuance. Failures never need re-diagnosis: the ledger remembers.

### Shared Language & Concepts

Root = timeline candidate, not descendants/updates. ACK = durable receipt/checkpoint. Outbox = retained IndexedDB delivery. Source end = authored boundary. Linked Retry = successor with immutable old history. Saved stop = complete overlap, not continuation dedup. Core/dist = live owner/build. PASS/PARTIAL/FAIL/NOTRUN = evidence scope. Transformation mode = D-045 phase. Brief = the morning-newspaper pass. Evidence pack = budgeted, sourced answer material. Manifest = the table of contents an agent sees. Ref = addressable pointer (`tweet:`, `thread:`, `article:`, `youtube:...#IDX`, `@box:bN`). Pull = fetch exact content under one budget. Narrow = re-rank held material. Topic Box = a described topic range of a video; one ref returns the whole box. Monoculture = one kind dominating an answer. Placeholder = a row whose description or box was never generated; always labelled, never faked. Gate = in-memory provider-wide pause. Park = durable per-row `retry_after` backstop. Terminal = row that exhausted its attempts; operator-reversible. Batch = one LLM request carrying many items keyed by sent id.

### Decision Log (durable reasoning; why the system is shaped this way)

- **Authority/evidence (global).** Conflicting specs misdirect; later words govern. Green builds coexisted with broken Thread/settings/capture, requiring independent runtime proof. Model feedback is hypothesis, not authority (D-005/D-008).
- **Startup/ownership (C).** A sandbox cannot execute a launcher or wake an absent HTTP listener. Task handles logon; a fixed-action native host supplies explicit Start. Core alone owns DuckDB; HTTP/temp inspection avoids a second owner. A wrapped I/O error cannot establish a lock (D-028/D-032).
- **Navigation/fidelity (A).** Same-tab navigation destroyed the source document; retain it and reuse an owned detail tab. Canonical identity/author/quote/end checks prevent previews and stable counts from losing real content. Removing canonical checks to reduce requests sacrifices completeness (D-025/D-026).
- **Rendering/windows (B).** JS visibility produced no frames; native focus did, but new minimized pages also need viewport dimensions. Current-window tabs must preserve user state. Notice dismissal is cancellation; automatic reattach overrides intent. Explicit Resume clears only after ACK (D-017/D-018).
- **Continuation/delivery (B).** Observer cancellation replayed verified work, so Pause must preserve source and deadlines. X can omit an anchor after refresh; durable seen IDs, not recovered scroll position, permit unseen/reordered capture. Root/descendants/receipt commit atomically; a partial source cannot advance the complete cursor. Persist ACK before outbox deletion (D-020-D-024).
- **Network/availability (A/B).** Confirmed Wi-Fi loss invalidates assuming every reload error is scraper failure/logout/end. Exclude offline intervals from budgets and retain/restore work with responsive Stop. Rate/IP block differs from outage and needs cooldown. Unavailability is explicit (D-027/D-033).
- **Transcripts (D).** Channel metadata is not transcript completion. The API worker must retain full parent/raw cues/hash/chosen track/end/spans/vectors. Valid unacknowledged staging may outlive a day; a targeted success cannot erase full-channel warnings. Translation cannot replace the requested language (D-029-D-031).
- **Settings/retrieval/resources (E/F).** Alias divergence made UI saves ineffective; sync/independent times/shared timezone/bad-null validation protect intent. Failed reads cannot erase preferences. Filters precede ranking; draft criteria stay separate. Model replacement needs source/vector/span equivalence; RAM cannot change retrieval or concurrency.
- **Records/conduct (G).** Compaction erased failures -> durable instructions; bloated history/mandatory orchestration retired. Preserve future-relevant facts, reject speculation/task substitution, supersede state (D-001/004/006/009/010).
- **Littlebird authority (global).** User unavailable this phase; Littlebird holds project context; clarification + end-of-work next steps route to her (D-041), doc task excepted (D-047); higher-risk actions ask her first (D-044). **Bharat's explicit words always outrank her (D-064); since 2026-11-18 technical questions are the agent's own.** Her rulings (transformation-exit, D-063 gate CLOSED, Bharat-only asks, doc cross-checks) are in `docs\TRANSFORMATION-EXIT-PLAN.md` §6 - governing record for exit condition 1.

- **D-113 (2026-12-15 — Unified Living Context System):** Consolidate all living plans, brainstorms, architecture disqualifications, RAM/CPU plan, and 100% verbatim user prompts directly into repo `context/` (`USER_PROMPTS_VERBATIM.md`, `LIVING_PLAN_AND_BRAINSTORM.md`, `RAM_AND_CPU_PLAN.md`) alongside root entry points (`CONTEXT_INDEX.md`, `project intelligence.md <= 35K`, `project&session notes.md <= 15K`) and 1 unified file per work area (`work areas/A..I`); supersede in place, retire legacy split/scratchpad files.
- **D-114 (2026-12-15 — Vision LLM Only, Ditch OCR Fallback):** Permanently removed OCR fallback (`runWindowsOCR`); image analysis uses Vision LLM ONLY for complex graphs, charts, dashboards, and chat screenshots.
- **D-115 (2026-12-15 — Zero-Confirmation VM Git Sync):** Never run `git reset --hard`, `git clean -fd`, `git push --force`, or `rm -rf` in VM bash (triggers Allow popup); sync via `git stash push && git pull --ff-only`.
- **D-116 (2026-12-15 — Mandatory Parallel Multi-Agent Orchestration, Zero Idle Waiting):** NEVER sit idly waiting on one subagent polling one T3 thread. Always run multiple parallel subagents AND author code/tests/UX/docs in VM simultaneously; never pause for wave permission until every facet is empirically proven 10x better.
- **D-117 (2026-12-16 — Single Active `master` Branch):** `soak/detail-tab-load-budget-180s` consolidated into `master` & retired; `master` is the sole active branch (`cloud-x-feed` rolling feed orphan).
- **D-118 (2026-12-16 — Mandatory 10-Loop Independent DeepSeek + Self-Audit Gate — NEVER STOP EARLY):** Before victory, ALWAYS re-run DeepSeek 4.1 Flash (`max` effort, per Bharat 2026-12-16) audit threads (A/D/I, B/C/F/H, E threads; IDs in `LIVING_PLAN_AND_BRAINSTORM.md`) reading 100% verbatim untruncated responses + Gemini self-audit, fixing all gaps, min **10 full loops** before final 10× proof across A–I.

- **D-119 (2026-12-17 — Mandatory Latest-Context Full-Read Audit Rule):** Before EVERY T3 audit loop, commit & sync the absolute latest context docs (root + `context/` + `work areas/A..I`) onto the laptop and explicitly mandate every auditor to read ALL latest context docs in full so audits compare the live product against 100% of Bharat's intent vertically & horizontally—never narrow/stale.

## Work Area Index

Each area's durable record, live state, and next actions live in its single unified owning file (`work areas/`). Read the owning file for detail; this index is the map.

- **A - X source, identity & capture fidelity.** `work areas\A - X capture.md`. Everything he follows arrives whole - long posts, threads, articles, quoted material - or as an explicit marked gap. Done means he can pick anything he read last week and the archive holds the authored text to the author's last character.
- **X Script Robustness and Reliability (D-097).** `work areas\X Script Robustness and Reliability.md`. No auto-waking driver; observer constantly watches scroll/capture and deterministically notifies on show-more/thread/article expansion misses or weird issues; pause (not stop) on issue, fix, resume from last item/scroll place. While building: disable stop-at-last-saved; target 3000 past X items.
- **B - X run lifecycle, delivery, observation & scheduling.** `work areas\B - run lifecycle.md`. It runs without him and tells the truth about what happened. Done means a failed row stays immutable, a retry resumes from the committed cursor, and nothing is silently restarted, re-scraped or recounted.
- **C - Core service, storage, config, ownership & startup.** `work areas\C - core.md`. Invisible substrate. Done is negative: he never thinks about it; the first request after boot succeeds and his settings are already applied.
- **D - YouTube acquisition, transcripts & policies.** `work areas\D - youtube.md`. Tracked channels fully transcribed via the isolated API worker so an agent can find the moment inside a long video with a timestamp. Second to X, never optional.
- **E - Retrieval, embeddings, UI & MCP/LLM (the product).** `work areas\E - retrieval-mcp.md`. The reason the project exists: his agents search and work from the archive, sourced and budgeted, with no context flooded. The Library is a verification surface, never the destination.
- **F - Operations, backups, resources (RAM/disk) & packaging.** `work areas\F - operations.md`. Backups that restore, disk that never gets critical, memory inside the envelope, packaging that self-starts. Success is what never reaches him.
- **G - Working protocol, evidence, browser/verification & failure ledger.** `work areas\G - protocol.md`. How the work is governed and verified; its own success is its disappearance - a near-empty ledger and a session that never asks him a settled question.
- **H - YouTube error surfacing & Channels UI.** `work areas\H - YouTube error surfacing & Channels UI.md`. Error filters (`All/X/YouTube/LLM/Media/Core`), `/v1/status`↔`/v1/diagnostics` parity (`0==0`), phantom badge eliminated (`errors_need_attention` vs `llm_needs_attention`), health badges, Channels UI.
- **I - X Media & Vision Intelligence.** `work areas/I - X Media & Vision Intelligence.md`. X image download (`data/media/x/`), smart Vision LLM-only queue (excludes `ad`/`story`, 6-tier priority, `MediaStats` parity) + FTS5/`extra_vecs`, `/v1/media/x/`, native MCP `image` blocks + quoted-tweet fallback.
