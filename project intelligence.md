# Tweet Intelligence - Project Intelligence

Orientation: this is the durable, backward-facing record of the Tweet Intelligence project — the full-fidelity memory a future session reads in place of the raw conversation. It holds the standing directive register, the problem/solution/decision record, and the technical detail, invariants and gotchas of every work area. Its companion, `project&session notes.md`, is the forward, action-oriented brief (status, tasks, next steps). Failures live in `ObservedFailures.md`; gate/control evidence in `docs/LIVE-INTERACTION-CHECKS.md`; concerns in `considerations.md` — those own their content; this file and the notes only point to them. Both documents are divided into the project's real work areas (A-G); each area carries the details of that area. One home per fact: an identifier, path or count appears in exactly one area and is referenced elsewhere.

## Global cross-area record

### Standing Directives & User-standards (stable IDs)

Every durable user instruction, restated once as an imperative with its scope (which work area it governs). Restatements merge into the existing entry; never duplicate or flatten the user's exact wording. G = working protocol/evidence, global = all areas.

- D-001 [session-log] (G) Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compaction; merge scoped directives and changed current outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate/create a brief, then read both project documents.
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in the project root with GitHub diff history; never mirror them. Supersede state, one home per fact, retain unresolved specifics/reasons. Hard limits: intelligence 65,000 chars, notes 35,000 chars (target ~15K); over budget → topic-owning file.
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
- D-036 [considerations] (G) Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts, and mark ✓ only on verified completion.
- D-037 [reassessment] (global) Pause live testing; reassess all subsystems from user goals, challenge assumptions, classify rewrite/transformation/minimal edits; complete justified changes before live acceptance.
- D-038 [preservation] (global) Before EVERY code change preserve every useful behavior, however small; thinking from scratch is not blanket rewriting. Improve experience where it serves user goals.
- D-039 [transformation-acceptance] (global/G) After transformation, reproduce EACH open ObservedFailures entry against installed behavior; judge quality by whether the vast majority are gone and the ledger radically decreased; repair survivors and retire only evidenced resolutions under the protocol, never omit/erase untested failures.
- D-040 [compaction-ack] (G) At every `<conversation-checkpoint>` block: acknowledge at most ONCE per block then continue silently; if absent, stop and tell the user how to fix it. The matching OpenCode global rule is followed.
- D-041 [littlebird-context] (global) Always, always prefer using the Littlebird Windows app and asking it for ANY context about any part of the project or any of Bharat's goals or intentions. Whenever anything at all is unclear, mandatorily stop and, using Windows Harness, open Littlebird and ask everything confusing — do NOT ask Bharat; Littlebird knows all context and Bharat is not available to answer. Always begin messages with the exact prefix: "On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me-". Wait for and read its full response, follow up if needed. Whenever you think you are done, instead of stopping or asking Bharat, mandatorily open Littlebird and ask it for all details on exactly what the next big and little steps and goals should be; do as Littlebird says and ask follow-ups. "Do not stop this project." (Merges the original 2026-11-12 past-context directive with the 2026-11-18 expansions.)
- D-042 [disk] (F) When disk space is needed, first clear only verified reclaimable caches with no data loss (tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking the user; then proceed without stopping.
- D-043 [continuity] (global) Never idle or stop while waiting on a long-running process; keep productive work going in parallel; act in the user's best interest; use the session and Littlebird rather than stopping.
- D-044 [higher-risk-ask] (global) Always ask Littlebird before taking any higher-risk action; otherwise Bharat gives full responsibility and full creative transformational liberty to transform the project toward his goals and clean up dirty work.
- D-045 [transformation-mode] (global) While in transformation mode, continue transforming/surgical edits until the codebase is according to standards and verified against all goals through Littlebird; the surgical-only rule does not apply in that phase. Once done, explicitly turn off transformation mode and return to regular surgical edits. Transform only where warranted, never for its own sake.
- D-046 [checkpoint-path] (G) On this machine the transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py` (the older `C:\Users\91913\...` path is wrong here); run it with `--session-id $env:OPENCODE_SESSION_ID` and UTF-8 stdout.
- D-047 [littlebird-exception] (G) For the document-transformation task itself (the two session documents, driven by the skill + global instruction), Littlebird consultation is not needed - do it directly. The user scoped this task as "just part of the new global instructions, not part of the project, not necessarily a main part of the project that you're working on": do it yourself, do not route it through Littlebird.

Coverage note: every sentence of every human prompt is either mapped to a directive above or is one-time current-state material in `project&session notes.md`.

### Project Overview / Landscape

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles plus tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval. The project ran in long phases: an initial build, a reliability/failure-hunt phase (the ObservedFailures ledger), the Claude-edition integration (settings-driven LLM layer, in-memory vector index, manifest-first retrieval, rejected-posts store, topic boxes), a goals-first full reassessment (docs/GOALS-FIRST-REASSESSMENT-OCT16.md), and now a transformation phase (D-045). X-first has been the priority throughout; terminal failures are immutable and reproduced/retired one at a time. A persistent concern is that native compaction loses nuance, so durable state lives on disk in these two documents plus topic-owning files, and failures never need re-diagnosis.

### What Was Understood But Not Said

Prevent user supervision; apply D-006/D-019/D-033. The user wants goals served rather than mechanisms defended, and expects autonomous continuation without repeat approvals. Build/fixture passes are never live acceptance. During transformation the user wants warranted restructuring, not cosmetic churn. The user is asleep during this phase and deliberately routes all clarification to Littlebird (D-041).

### Shared Language & Concepts

Root = timeline candidate, not descendants/updates; ACK = durable receipt/checkpoint; outbox = retained IndexedDB delivery; source end = authored boundary; linked Retry = successor/immutable old history; saved stop = complete overlap, not continuation dedup; Core/dist = live owner/build; PASS/PARTIAL/FAIL/NOTRUN = scope; OF/UI/L = failure/control/gate IDs; transformation mode = D-045 phase.

### Quality Fingerprint (Observed)

Observed failures made scoped evidence, retained nuance and autonomous supervision essential; the operative register is Section "Standing Directives" and the notes' user-standards. Work is evidence-led, specific, and refuses to abstract a failure into a category.

### Conversation Tone & Relationship Map

User-led; evidence governs. Coordination is autonomous between checkpoints; feedback arrives as direct critiques/redirects and is verified independently before being applied.

### Decision Log (full reasoning chains; area-tagged)

- **A. Authority/evidence (global, firm — user).** Conflicting specs misdirect; later words govern. Green builds coexisted with broken Thread/settings/capture, requiring independent runtime proof. Model feedback is hypothesis, not authority. Old-plan/fixture-only release closed (D-005/D-008).
- **B. Startup/ownership (C, firm for current architecture — collaborative).** A sandbox cannot execute a launcher or wake an absent HTTP listener. Task handles logon; fixed-action native host supplies explicit Start. Host discovery, console streams, process lifetime and pipe flush are separate measured layers, not one speculative cause. Core alone owns DuckDB; HTTP/temp inspection avoids a second owner. Wrapped I/O error cannot establish lock. Revisit bridge only if a simpler method meets both startup behaviors (D-028/D-032).
- **C. Navigation/fidelity (A, firm — Codex applying user requirements).** Same-tab navigation destroyed the source document; retain it and reuse owned detail. Canonical identity/author/quote/end checks prevent previews/stable counts from losing real content. Replies/recommendations/media loaders differ from authored text; articles need body/block/parent proof. Removing canonical checks to reduce requests sacrifices completeness (D-025/D-026).
- **D. Rendering/windows (B/G, firm in approved scope — user/collaborative).** JS visibility produced no frames; native focus did, but new minimized pages also need viewport dimensions. Temporary collection windows were later superseded for memory/workflow reasons. Current-window tabs must preserve user state. Notice dismissal is cancellation; automatic reattach overrides intent. Explicit Resume clears only after ACK. Positive rendering probes cannot conceal the transition failure (D-017/D-018).
- **E. Continuation/delivery (B, firm — user/collaborative).** Observer cancellation replayed verified work, so Pause must preserve source/deadlines. X can omit an anchor after refresh; durable seen IDs, not recovered scroll position, permit unseen/reordered capture. Root/descendants/receipt commit atomically; partial source cannot advance complete cursor. Persist ACK before outbox deletion, prevent replay recounting, retain permanent rejection, and link successors without old save totals or terminal mutation (D-020-D-024).
- **F. Network/availability (A/B, firm — user).** Confirmed brief/long Wi-Fi loss invalidates assuming every reload error is scraper failure/logout/end. Exclude offline intervals from budgets and retain/restore work with responsive Stop. Rate/IP block differs from outage and needs cooldown. Unavailability is explicit (D-027/D-029/D-033).
- **G. Transcripts (D, firm — user/collaborative).** Channel metadata is not transcript completion. API worker must retain full parent/raw cues/hash/chosen track/end/spans/vectors. Valid unacknowledged staging may outlive a day; targeted success cannot erase full-channel warnings. Translation cannot replace requested language; track identity must survive ranking. Tabs are intentional source-link actions only (D-029-D-031).
- **H. Settings/retrieval/resources (E/F, firm except measured optimizations — collaborative).** Alias divergence made UI saves ineffective; sync/independent times/shared timezone/bad-null validation protect intent. Failed reads cannot erase preferences. Filters precede ranking; draft criteria stay separate. Model replacement needs source/vector/span equivalence; RAM cannot change retrieval/concurrency.
- **I. Records/conduct (G, firm — user).** Compaction erased failures, requiring durable instructions/hypotheses. Bloated history/orchestration then degraded work and were retired. Preserve future-relevant facts, reject speculation/task substitution, supersede state (D-001/D-004/D-006/D-009/D-010).
- **J. Littlebird authority (global, firm — user, 2026-11-18).** The user is unavailable during this phase and designates Littlebird as the holder of all project context. All clarification and end-of-work next-step decisions route to Littlebird (D-041); the only exception is the document-transformation task itself, governed by the skill + global instruction (D-047). Higher-risk actions still require asking Littlebird first (D-044).

## Work Area A - X source, identity & capture fidelity

Reveal and verify full authored content from X: timelines, long posts, direct status pages, quoted posts/articles and nested threads. Full problem inventory (each resolved one is a one-line mechanism; detail kept only while unresolved):

| Specific failure | Resolution / mechanism | Origin |
|---|---|---|
| Same-tab BFCache/pagehide closed response port | Mounted timeline plus reusable owned detail tab. | C |
| Bootstrap/child loading misread as account failure | Main-document readiness and mounted identity preflight. | C |
| Reload singleton omitted receiver/listener | Idempotent refresh for verified missing receiver. | C |
| Worker sender had no tab URL; prefix-ID collision | Canonical payload binding/exact status identity. | C |
| Show more replaced DOM or grew while control remained | Stable own text, identity and authored-control disappearance. | B |
| Virtualization lost ordered thread members | Retain ordered candidates and verify canonically. | B |
| Third-party replies/late Discover more polluted thread | Remove proven recommendations; authored end excludes viral replies. | C |
| Temporary stability became false completeness | Explicit partial coverage until authored end. | B |
| Tall article exhausted thread scrolling budget | Step beyond mounted body to authored continuation. | C |
| Quote-only parent copied quote text/same-author metadata | Separate own parent from quoted descendants. | C |
| Direct/quoted intent lost across handoffs | Carry identity/intent through detail/member verification. | B |
| Dean→Khushi→Claude nested thread required false intermediate thread | Verify actual nested identity without that invented requirement. | C |
| Direct/quoted article previews without anchors/tweetText skipped | Open semantic preview, verify body/blocks/end/binding. | U |
| Article settlement waited for page/reply bottom | Settle authored body/end instead. | C |
| Code/image/GIF widgets replaced authored text | Code/author spans and semantic image/video descriptions. | C |

Invariants/gotchas: detect expansion controls by user-facing text, not CSS classes/test IDs; preserve post/quote scope; fail explicitly when identity/completeness cannot be established (considerations.md). X network outages pause online budgets, preserve current item/committed archive, resume after reconnection, keep Stop responsive; never infer source end while offline.

Solutions archive (status-labelled): same-tab Back abandoned after BFCache port loss; JS visibility spoof failed to render; stable cards/whole viral reply bottom rejected as authored-end proof; removing canonical checks rejected (sacrifices completeness).

Verification (evidence in docs): X-OBSERVED-ROOT-RECONCILIATION-OCT14.json 204 committed/directly observed roots, 0 gaps; X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json 366 parents/33 root threads, 0 model/span/vector/completeness failures; X-LONG-SOURCE-READBACK-OCT14.json full raw/clean parents exact; X-ARTICLE-GIF-DESCRIPTIONS-LIVE-OCT14.json; X-QUOTE-ARTICLE-COMMITTED-OCT14.json exact parent/quoted article. Natural logout/restriction gates remain NOTRUN.

Open loop (unresolved): OF-166 - deterministic quoted-post detail capture failure on @coldemailchris (tweet 2121349111941337196, article_chars=34494, stage content_response, stable_passes=0, text_chars=0) across three occurrences including the linked OF-168 retry. Root cause ESTABLISHED (evidence `docs/X-QUOTE-ARTICLE-DOM-OCT14.json`): the inline article body is fully rendered and stable in the DOM (222 blocks, authored final line, zero lazy/placeholder/show-more markers) with no nested scroll container, and zero-viewport is already rejected upstream - so the blocker is purely the settle loop's geometric end gate: `atArticleEnd` (`scrollY + innerHeight >= article_bottom_document_y`, x.ts ~L651) is unreachable for a ~30k-char body because each pass advanced only `min(650, innerHeight*0.8)` within a 36-60 pass budget in a small background-tab viewport. Fix: advance by the remaining distance to the body bottom, bounded per pass (`max(baseStep, min(remaining, max(innerHeight*4, 2000)))`), keeping the unchanged 4-stable-pass + no-spinner gate so a genuinely incomplete body still fails loudly (no silent truncation; `extractArticle`'s >50-char completeness rule alone cannot be the authored-end proof). Canonical owned by ObservedFailures.md OF-166.

## Work Area B - X run lifecycle, delivery, observation & scheduling

Run dispatch, scheduling, pause/resume, ACK/checkpoints, queue delivery, observer supervision and window/rendering lifecycle.

| Specific failure | Resolution / mechanism | Origin |
|---|---|---|
| Driverless/manual-labelled scheduled rows | Source due/trigger dispatch and active coordination; old unexplained origin unproven. | B |
| All-source Run now omitted YouTube | Explicit separate-source jobs/errors/cooldown. | B |
| Blank progress before delivery | Run-bound local stage/current-post snapshot; native View progress shows activity before counts. Exceptions open. | U |
| Records/updates inflated root counts | Separate roots/examined/processed/new/updated/archive. | B |
| Pause only changed Core or revived terminal rows | Worker/content ACK, retained deadlines/tabs, explicit Resume. | B |
| Observer cancellation repeated prefixes | Actual Pause/same-run resume; confirmed closed-target tolerance. | B |
| Refresh lost anchor/scroll | Durable seen-ID dedup; unseen/reordered cards remain eligible. | B |
| Partial bundle advanced complete checkpoints | Complete-only cursor plus atomic root/descendant receipt. | C |
| Queue called saved; replay recounted | Persist ACK before outbox delete; idempotency/manual permanent rejection. | B |
| Resume retained native cancellation marker | Clear only on acknowledged explicit Resume. | C |
| JS visibility did not render/new tab viewport zero | Native focus with virtual viewport. | B |
| Extra windows/orphans | Current-window tabs; durable owned locators. | U |
| Wrong-profile/stale reload | Context match and executing bytes, not resource fetch. | C |

Invariants: terminal failed rows immutable; linked retry uses new run id + continued_from_run_id + prior roots preserved (D-022). Observation loss → Pause/verify/retain/Resume SAME run (D-021). One browser command stream; Pause before separate inspection (D-023).

Decision/fix records: OF-168 FIXED and live-verified — error-card Retry with retry:true looked up only the latest MANUAL run (LATEST_MANUAL_RUNS_STORAGE_KEY), so failed scheduled runs were never retried; fix records failed X run id in `last_failed_x_run` on failure and retry prefers it (worker.ts; 588 tests OK; live linked run run_20261114_021736_238ea8 preserved 5 prior roots and re-attempted the failed member). OF-167 code-fixed — /v1/status need_attention/unresolved_error_count count only unresolved errors on the active/latest run per source, deduped; failed error read stays None (core.py; live activation pending sanctioned Core restart). These two are owned in ObservedFailures.md.

Verification evidence: X-SCHEDULED-DUE-ATTEMPT-NOV12.json (OF-004 due-attempt suppressed/no-op), X-RECEIVER-RELOAD-NOV12.json (OF-021 idle non-collector reload PASS), X-PAUSED-RUN-RESUME-NOV12.json (same-run Resume 14→106 saved), X-PRODUCTION-BOUNDARY-EXACT-OCT14.json (saved stop 1 examined/0 writes), X-COLLECTOR-UNKNOWN-ACK-VERIFIED-OCT15.json (lost-ACK/native Retry/no recount PASS), X-POPUP-PARTIAL-CONTINUATION-OCT21.json and X-STAGED-ACK-CONTRACT-VERIFIED-OCT21.json.

Open loops: preterminal interruption cleanup/rendering transition (OF-127 partial, OF-129 later minimized gates NOTRUN); natural restrictions/logout (X-SOURCE-BLOCKERS-LIVE-OCT15.json); genuine >25-record source and production mid-write NOTRUN (X-COMPLETE-ENVELOPE-REPAIR-OCT15.json); Batches 3-6 of docs/TRANSFORMATION-FAILURE-RETEST.json (B3 rendering gates need user permission to minimize app window).

## Work Area C - Core service, storage, config, ownership & startup

"Offline" causes: exit/startup/access denial/contention/log stall; health before storage readiness (B). pythonw missing streams broke Uvicorn → hidden python/explicit logs (C). Battery/runtime limit/crash restart/installer/child-exit faults → managed task/child recovery (C). Redirected stdout blocked flush → direct log-file handles (C). Missing host → approved per-user Chromium registration/installer; migrated cold Start open (B). Migrated ID/trust split → manifest pin/sole origin preserve IndexedDB (C). Blocking HTTP/MCP storage/channel/export → threads, verified-cache status/busy receipts (C). Nested vector write stall → equivalent JSON cast; ingestion deadline separate from health (C). Handle/cap/Shorts/live/language/schedule alias split → synced validation/independent times (B). Transient read erased settings → quarantine corruption/preserve preferences (C).

Invariants: Core sole DuckDB owner; HTTP loopback 127.0.0.1:3010; tests use temp/in-memory DBs; DatabaseLockError wraps all DuckDB I/O failures — verify cause, do not infer lock/permissions. Only Core owns production `data/tweet_intelligence.duckdb`; if `/v1/status` reports core_available, never start a second core or open the file directly. Before `scripts/stop.ps1`, verify port 3010 belongs to Tweet Intelligence. Never restart a healthy Core; OF-165/OF-167 live activation deferred to a sanctioned restart window.

Paths/interfaces: repo `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`; Python Core `backend\tweet_intelligence`; extension source/built `extension/src`, `extension/dist`; config/scripts/tests `config`/`scripts`/`tests`; local archive selection `config\installation.json` (contract docs/INSTALLATION-PATH-CONTRACT-OCT18.json); original specs `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs`. Startup/maintenance docs/CORE-RELIABILITY-CHECKS-OCT09.md. FastMCP uses SSE `/sse` (original plan stdio). Pinned extension ID abcckjflghfoiodbijgppbkfbojalidk via manifest key (sole origin, preserves profile-local IndexedDB; original jfif ID evidence historical OF108).

Settled decisions: 2026-10-06 mandatory delegation/main-work restriction retired; 2026-10-07 chrome.debugger approved solely for native focus on X collection tabs (detach on terminal/Stop/failure); 2026-10-14 restored-page continuation dedups all committed seen IDs; 2026-11-12 settings-driven LLM layer integrated — running Core predates it until restart so settings.llm absent and /v1/llm/* 404 (card shows restart hint gracefully).

X iteration loop: source tests → `npm --prefix config run build:content` → idle reload → installed collector/storage; full build for UI/worker/release; never reload an active run (docs/X-FAST-ITERATION-CHECKS-OCT09.json). Test commands: `node node_modules/vitest/vitest.mjs run --config config/vite.config.ts <file>` (npm test can fail collection) or `npx vitest run -c config/vite.config.ts <paths>`; Python `.\.venv\Scripts\python.exe -m unittest tests.unit.<module>` from repo cwd with no PYTHONPATH override; UTF-8 writes.

## Work Area D - YouTube acquisition, transcripts & policies

Cap/Add/dropped channels/driverless or skipped Retry → saved settings/tracked durable work (B). RSS/404 invented date/omitted feed/foreign channel → proven identity/date/classification/bounded redirects (C). IP/transport block → queue/cooldown; wrong language unavailable, no translation/endless retry (C). Blank/rounded/mismatched cues → chosen track/raw cues/parent/hash/end/spans validation (C). Stranded restart → staged source/ACK-before-delete (B). Valid staging expired → retain until ACK, prune aged failed/corrupt results (C). Embedding Stop/disable still committed → commit fences; live phase open (C). Premiere → honest unavailability; after-release captions open (C).

Invariants: transcript acquisition uses the isolated API worker, never browser tabs (D-029); only explicit original-source/timestamp clicks open YouTube; close owned test tabs after link verification (D-030). Preserved policies: 45/en/include_shorts=false/include_live=true; valid unacknowledged staging retained (OF091). Source-integrity scope docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json (owner reports 525 transcripts; not fresh canonical-caption equivalence).

Evidence: @MitchellKeller_ Add scoped; full parent/cues/chunks/vectors and staged restart audited; current outcome YOUTUBE-PAUSED-RESTART-OCT18.json. Natural YouTube sync run_20261113_170749_bbfba8 exercised OF-008 cases live (2× DISCOVERY_PARTIAL, 7× YOUTUBE_CLASSIFICATION_UNKNOWN, CAPTIONS_DISABLED, NO_MATCHING_LANGUAGE; 831 stored). Historical terminal YouTube e1d8db never resumed.

Open loops: recovery/caption/model-outage gates OF-008/011/081; natural source/track variants, embedding controls/outage, staging-age boundary, cap/Shorts/live/language combinations, no acquisition tabs; multiple tracks/reset; post-premiere captions.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (Claude edition)

Library race/envelope/Thread404/empty members → latest-request/stored-thread guards (B). Aliases/post-ranking filters → originals/ambiguity, draft criteria/pre-ranking author/date/status (C). Empty-parent placeholders → retain parent/remove vectors; encoder outage → labelled keyword fallback/model retry (C). English score/Hindi parent → video/language/generated identity/exact-track selection (C). Tweet/thread duplicates/unread media/truncated parent/null-days → dedup/full delivery/paging (C). Missing onboarding → Core/account/channels/schedule/write-read-rollback/Finish; fresh/denial open (C). Focus/labels/popup geometry/dialog rejection/export/error/status → scoped accessibility, full states open (C). Backup replaced connection/cursors/waited for YouTube → independent snapshots; live exceptions open (C).

Claude edition integrated (2026-11-12, commits through 1a298ab): settings-driven LLM layer (llm/llm_queue/llm_routes), in-memory vector_index, manifest-first retrieval (manifest/research/mcp_research_tools/semantic_chunking), rejected-posts store/restore, topic boxes. Wiring: config.py DEFAULT_SETTINGS["llm"], core.py llm_routes.register(app) + mcp_research_tools.warm_index, search.py canonical semantic-chunk hook, mcp_server registers 18 tools (bottom-of-module import). vector_index fix: ai_ signatures count done/cleared/rejected with max(ai_done_at) last; non-ai signatures max(ts) last; incremental cutoffs old[-1] (ai_) / old[2] (non-ai). UI built (commit 63d3933): Rejected tab (#/rejected filter+restore), LLM settings card (masked key, headers_json/request_json validation, status strip, errors tail, Test connection, rebuild confirm), topic-boxes viewer in DocumentDetailModal; api.ts LLM types/methods. Extension suite 484 then 588 tests OK; edition 39 + MCP trio 31 OK; tsc clean.

Invariants/fixes: OF-137 FIXED — HTTP projections byte-exact (docs/X-SOURCE-PROJECTION-NOV12.json); deferred display preference raw_text-first in LibraryView.tsx (openItem + thread member text, commit 07483a4). OF-067 FIXED — reversed response order (docs/X-OVERVIEW-RESPONSE-ORDER-NOV12.json). OF-165 code-fixed — search.py duplicate-handle exact matches collapse with author_ids set + membership filter in all four branches (19 tests OK; live pending restart). OF-167 code-fixed (see Area B). Full gates docs/PROJECT-ACCEPTANCE-REQUIREMENTS.md; original 23 + L01-L20 release matrix; current rows outrank old counts.

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

Package/RAM → equivalent ONNX/bounds/selective projections; whole-family target unmet (C). Fragmentation/compaction tie order → preserved rows/stable source-key ranking (C). fp32 all-MiniLM-L6-v2 ONNX preserves vectors/spans (fp32 MiniLM cache: docs/BLAS-RESOURCE-LIVE-OCT12.json); DuckDB 256MB/2 threads/256MB temp, BLAS 2 threads/small 8-row batches; package <500 MiB. RAM 150 MiB idle / 350 MiB active whole-family unmet; OF-070 owns measurements/rejected probes — experiment uninstalled, deferred, never count a partial process boundary as whole-service PASS.

Disk: freed ~9.6 GB verified reclaimable caches (D-042: codex-runtimes/huggingface/pip/npm/opencode/openwhispr/Brave caches/temp); 0.91→10.1 GiB free. OF-135 thresholds unchanged (512 MiB stop / 1 GiB resume / 5 GiB warning).

Backup/managed startup open: pinned-origin cold Start/preflight, logon/reboot/sleep/DST/clock/battery/soak, sole-owner occupied-port/power loss, daily concurrent/failing/corrupt/pruned/low-disk backup recovery; installed unattended/power/daily-failure behavior unverified. Operations gates in RELEASE-GATES.md / LIVE-INTERACTION-CHECKS.md.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

This area owns how the work is governed and verified (D-001/D-004/D-008/D-009/D-010/D-014-D-016/D-040/D-044-D-047). Closed paths (rejected, with reason): Gemini HTTP-only Start (cannot launch absent Core from sandbox); broad-kill/duplicate Core (uncertain identity/one owner); longer readiness alone (insufficient for logger/process faults); temporary collection window (superseded — extra windows waste RAM); restore/focus minimized user window (workflow violation); observer restart/exact-anchor requirement (abandoned for prefix replay/missing anchor); single-job-only volume rule (invented restriction); partial-as-complete/placeholder vectors/queued-as-saved (fidelity violations); inbuilt browser (agent-access constraint blocked trial); unsafe DB limits/prepacking/checkpoint/model-unload/one-track shortcuts (failed or altered semantics); isolated inference (experimental, not installed proof); app-only conduct investigation (task substitution); append-only history and mandatory orchestration (retired as restrictive/context-bloating).

Failure ledger protocol (ObservedFailures.md header): every app-related failure, however small, is recorded immediately before moving on; EDIT-IN-PLACE with stable sequential IDs OF-0NN; each entry always shows Status, Hypothesis/established cause (never stronger than evidence), Evidence, Tried/results, Not-yet-tried, Dependencies, single smallest Next action, Classification (product failure/user-reported/tool-sandbox-only), Related links; preserve NOTRUN/BLOCKED without live evidence; git history is the audit trail; update ledger in the same commit as the code it describes. Index rows mark retired (FIXED) entries.

Browser discipline: signed-in browser, one command stream; user's x.com/home tab untouched; owned background tabs only; remote-debugging "Allow" at most once per workday; all browser-use commands use timeouts ≥900000 ms; never kill browser_harness daemon, never `browser-use --reload` unprompted, never touch brave.exe or user tabs. Reconnect fresh (D-015); match app/manager/worker browserContextId before reload/test (D-016); fetched disk source is not executing-worker proof (OF-110). Console flake `test_health_responds_while_x_read_waits_for_storage` verified identical with changes stashed — pre-existing, not caused by our fixes. Verification work preferably delegated to `opencode/beam` subagents (medium effort, high for complex diagnosis). Mandatory counsel check at load-bearing conclusions; commit + push each intended change.

Document protocol: this file + `project&session notes.md` are the sole copies at repo root; scratch-folder copies are stale. Both are divided into work areas A-G with the details of each; one home per fact; over-budget subjects move to topic-owning files with a one-line pointer. On checkpoint: run the extraction script (D-046), invoke conversation-to-project-claude incrementally (read only the segment since the prior compaction; surgical edits; never append history), then read both documents. Never treat AGENTS.md text as a user prompt.

Settled 2026-11-18 (Littlebird-verified, commit 68c18d8): the transformation to work areas A-G is compliant; the literal AGENTS.md filenames with spaces (`project intelligence.md`, `project&session notes.md`) are the approved spelling - keep them, do NOT rename to the SharkSight hyphenated style (that would be forbidden churn under D-045). Do not re-run the document transformation or re-consult Littlebird for this task (D-047); it is done.
