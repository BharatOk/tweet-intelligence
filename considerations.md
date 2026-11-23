Work through concerns during implementation; mark done only with rationale and evidence; never silently skip.

## User-provided thoughts and considerations

Source: `C:\Users\mohit\.codex\attachments\bb54b17f-5337-448a-95b9-8f7d4850e762\Pasted text.txt`.
These are concerns to THINK THROUGH while you work. They are not decisions, not a checklist to mark off, and not optional reading. For each one, work out your own approach while implementing, write what you chose in the project notes with one line of reasoning, and never silently skip one. If you conclude a concern doesn't apply, say why in the notes.

The destination: X itself

- Parsing what a post's canonical text even is when the timeline card shows an ellipsis: the truncated DOM string or the fully expanded one, and how to know which you have.
- Deciding whether the ellipsis on a card is a truncation, a thread indicator, or both, before trusting any capture from it.
- ✅ Reading absolute post times from the time element's datetime attribute instead of the displayed "3h ago", which is worthless in an archive.
- ✅ Capturing the canonical status URL for every post instead of whatever shared-link form (?s=20, query params) it was reached through, so the same post is never two archive entries.
- Deciding how a post captured last week behaves everywhere in the app after it's deleted on X.
- Deciding whether a quoted post inside another post is its own archive record, a reference, or only prose inside the parent, and what search should return for it.
- Deciding whether a repost creates any record at all, and what the counter should count if not.
- Deciding whether images and videos in captured posts are archived, referenced by URL, or dropped, and what the library shows for each choice.
- Working out what t.co links should become in stored text: the wrapper or the real destination.
- Handling posts behind sensitive-content walls, age gates, or login prompts that appear mid-run on an otherwise signed-in profile.
- Deciding what happens to a capture when the signed-in profile's session expires partway through a run.
- Accounting for X's virtualized timeline recycling DOM nodes while you read them, so text read is text actually bound to the post you think it is.
- Anticipating the day X changes its card markup, and what the app should say versus silently mis-capture. **PARTIAL → mechanism landed 2026-11-23:** D-102 semantic/ARIA-first detection + volatile-class demotion and D-101 unbindable-card misses (`x.ts:1711-1731`, classified `X_CAPTURE_WEIRD_ISSUE`) cover markup drift with a loud signal instead of a quiet mis-capture; the broader live layout-change verification remains OPEN (see "Additional user requirement: X DOM durability" below). Retain that section's non-green status.
- Deciding how polls, link cards, and "prompt expands" UI inside a post are represented in stored text, or consciously declared out of scope in the notes.
- Handling emoji, unicode, RTL text, and multi-line posts through the full pipeline - DOM to message to Core to DuckDB to search results - without one layer mangling them.
- Deciding what "capture" means for a post whose author you block or who blocks the account mid-run.

Thread completeness

- Working out the terminal condition of a thread traversal: what proves there is no further post, other than "the page stopped showing more."
- Designing the behavior when a thread's middle post is deleted on X: partial archive, marked gap, or rejection - and what the user is told either way.
- Preserving each post's position inside a thread so the library can always show member sequence, not just a bag of posts.
- Deciding whether a thread captured before a new reply exists should ever be re-extended later, or is permanently frozen at capture time.
- Working out what the app shows for a thread whose capture was rejected as partial: nothing, a stub, or an explicit failed-capture record.
- Deciding whether the eight-numbered-posts settling behavior seen in the probe generalizes, or was luck of that thread's length.
- Handling "Show more replies" and the reply/new-post distinction so a thread traversal never wanders into the reply section and calls it thread.

Runs, progress, and stopping

- Designing what Run now shows within the first second of clicking, so it can never again look inert while it thinks.
- Making every run a first-class thing with an identity: ID, start time, source, counters, errors, terminal state - visible later, not just during.
- Deciding where run history lives in the app, since the user should be able to answer "what did last night's run actually do" without touching files.
- Designing a stall definition: how long with zero progress before the run itself declares something wrong, and what it says. **SUPERSEDED 2026-11-23:** a save-based "no commit for N minutes" watchdog detector was ADVERSARIALLY REJECTED — fresh `network_wait.last_seen` is the legitimate skip-scroll heartbeat, and pausing on it re-breaks the collector (Area A notes §144, "A1"). The 0-save clean `success` was a source-end declaration bug, fixed in `x.ts:1906-1933`/`:1969-1977`; a genuinely frozen collector still goes stale and is caught by the existing watchdog. Do NOT re-implement the save-based detector.
- Ensuring Stop is an acknowledged handshake, not a button that changes color while the collector keeps breathing.
- Deciding what a run interrupted by a reboot shows the next day: running forever, failed, interrupted - and whether it's resumable.
- ✅ Designing the failure path so one poisoned item cannot wedge the whole run, and the run reports the poison instead of swallowing it. **RESOLVED 2026-11-23 (mechanism + 225 focused tests):** every miss class routes through `reportXCaptureMiss`/`reportFailure` with 3× Core retry + durable storage queues drained after MV3 restarts (`content/x.ts:497-521`, `:1414-1432`; `worker.ts:470-507`, `:1863-1923`); bounded zero-commit traversal ends as a classified failure, never clean success (`x.ts:1969-1977`). Residual MEDIUM: no natural/unprompted miss observed live (owner: capture/observer live verification).
- Working out what the counters mean before displaying them: posts found, posts new, posts updated, failures - since 22 acknowledgments meaning 2 new posts must be explainable in the UI, not discovered in a ledger.
- ✅ Deciding whether a failed capture is retried automatically within the same run, retried next run, or never retried without the user asking. **RESOLVED 2026-11-23:** explicit Retry continues the failed run's committed cursor via `retry_item_ids` (`worker.ts:1622-1665`), and transient Core delivery failures are retried 3× then queued for replay (`worker.ts:1874-1885`, `:1899-1909`, drains `:470-507`). No item-zero restart, no silent drop.
- ✅ Designing what the user sees when a run completes but some items failed, so "done" can never masquerade as "all succeeded." **RESOLVED 2026-11-23:** worker `xFinalizationOutcome` maps `queued>0` or `failed>0` to `partial`/`failed` (`worker.ts:535-545`); content refuses clean success on zero new commits with a classified message (`x.ts:1969-1977`). Live proof: Run A `run_20261123_082733_ce7a3b` ended `failed` with `X_CAPTURE_WEIRD_ISSUE`, not clean success (Area A notes §164).

Scheduling and the account

- Deciding what happens when the machine was off at the scheduled time: skip, catch-up at logon, or run-late - and what the app says about it.
- Preventing a scheduled run from stacking onto an active manual run, and deciding what the user sees about the suppressed one.
- Designing due-gate behavior against clock changes, timezone settings, and long sleep/wake cycles.
- Making the actually-configured account the one the collector walks, so the saved handle and the crawling account can never disagree silently.
- Deciding what happens when a saved handle no longer exists, renamed, or suspended on X.
- Considering what the user experiences the first morning a scheduled run fires: does he learn it happened from the app, or only by noticing new rows?
- Considering a visible "last successful collection" timestamp per source somewhere permanent, so trust can be checked at a glance.
- Considering whether a completed or failed overnight run should announce itself at all, or whether silence is acceptable if the library is current.

YouTube lifecycle

- Resolving channels by handle, ID, and URL, then deciding which one is stored so a channel rename never orphans the record.
- Designing transcript unavailability so "no captions", "unsupported language", "auto-captions only", and "fetch failed" are distinct, recorded reasons, not one grey shrug.
- Deciding whether auto-generated captions are acceptable captures, degraded captures, or non-captures - and labeling them accordingly in the archive.
- Designing what Add does when the channel has fewer videos than the configured cap, and what it says about it.
- Designing behavior when a stored channel is deleted, made private, or becomes member-only on YouTube.
- Deciding whether Shorts exclusion happens at discovery or at fetch time, and what the counts show either way.
- Handling live streams and premieres: capture-worthy, skip-worthy, or wait-until-VOD - and where that's configured.
- Designing the channel row after a reboot proves nothing: the row itself should show its own health (video count, last fetch, last success) so persistence is visible without a test.
- Working out what happens when two runs (or a run and a manual action) fetch the same video concurrently.
- Deciding what a re-added channel does to its existing transcripts: dedupe, update, or duplicate - before the first re-add ever happens.

Transcripts, chunks, and embeddings

- Choosing chunk boundaries so a sentence cut in half is still findable by the words that were split across the seam.
- Deciding what happens to all stored vectors when the embedding model or its dimensions ever change, before that change is first made.
- Designing a semantic test that cannot pass on shared words: paraphrase queries, negative controls, and wrong-source controls.
- Deciding how posts, threads, and transcripts are mixed in one ranked result list, and whether the user can tell which kind he's looking at without reading.
- Working out whether cue-level timing is worth storing, and what would ever use it, before silently dropping it.
- Designing search results for long transcripts: which chunk is shown, whether matches are highlighted, how the user reaches the moment in the video.

Library and the app's everyday moments

- Designing the day-one empty library: what a new user with zero captures sees, and what it invites him to do.
- Designing the loading, empty, and error states for every filter and search path, since a blank panel is a lie about the archive.
- Working out search-as-you-type against a round-trip to Core: debounce, cancellation, and what happens to a stale response.
- Designing thread rows versus single-post rows so they're distinguishable at a glance, in every theme.
- Deciding what the detail view of an unavailable transcript shows instead of nothing.
- Designing every article and video detail action's real behavior, including what fails when the content is gone from the source.
- Working out the interaction of search, filters, and pagination so a filter change can never show rows from the previous query.
- Deciding what the app does when Core is offline while he's browsing the library, and how that's different from an empty result.
- Considering sort orders, date grouping, and sticky headers against how he'll actually hunt for an old tweet during outreach work.

Settings that actually do things

- Wiring every settings field to a runtime consumer, since a field that saves but changes nothing is a lie with a checkbox.
- Deciding whether each settings change applies to the next run immediately or needs a Core reload, and making the UI say which.
- Designing field-level validation feedback at the moment of typing, not just a save that fails.
- Working out the alias chain end to end - saved handle through collector behavior - with one source of truth and a live-verified readback.
- Designing the destructive-merge protection so one null schedule can never erase another setting again.
- Deciding what the policy selector's stored value means when the options list changes between versions.

Core, startup, and the machine

- Designing the extension's first call after logon to survive Core still waking up: retry with visible state, never an instant error he has to interpret.
- Designing a health state model that distinguishes not-started, starting, degraded, and ready, so Diagnostics never shows one word for four situations.
- Working out what OneDrive sync does to a live DuckDB file mid-write, and whether the archive should live outside a synced folder at all.
- Deciding the system's behavior when Brave auto-updates and relaunches mid-run.
- Working out what happens when two Core instances race at logon, and designing against it before it ever happens.
- Designing the Start backend button's failure feedback when the native host is missing, so the button never clicks into silence.
- Keeping collection work off his lap while he's using the machine: priority, pacing, and what a run costs his battery on an i3.
- Deciding whether scheduled runs should defer while he's actively working, or run regardless and stay quiet.
- Working out backups and recovery for the archive before any schema change ever touches it, so a migration can never be a one-way door.

Data integrity across months

- Designing recapture semantics from day one: same post seen again is an update, not a duplicate, and the counts say which happened.
- Deciding what the archive does when two sources report the same content with different text (edited posts, deleted-then-restored).
- Designing a reconciliation habit: after every run, the archive delta is checked against the run's claims, and any mismatch is loud.
- Working out how the app behaves at 10x and 100x the current archive: library speed, search speed, popup responsiveness on his machine.

Testing without waste

- Rehearsing reboot persistence in a way that proves channel and settings survival without ever opening the production database outside Core.
- Designing each live run to yield evidence for many gates at once, by observing every few seconds and tracing each item through every layer.
- Deciding what evidence distinguishes "feature works" from "today's thread happened to be easy."
- Planning the negative cases as deliberately as the positive ones: search with an empty archive, transcript for a captionless video, schedule saved with an invalid time, Stop pressed before any item is collected.
- Deciding what a PASS requires for interactions that need a real thread, a real Shorts-heavy channel, or a real unavailable transcript to exist that day, and what PARTIAL honestly looks like instead.
- ✅ Keeping a testing bypass like the last-saved stop on a visible list of things that must be restored, instead of in memory.

The user's actual goal

- Designing every status label so green always means something he could bet outreach work on. **PARTIAL → capture layer green hardened 2026-11-23:** Core `sources.x.errors`, run finalization and the 0-commit guard no longer emit clean success for a stalled/empty run (`worker.ts:535-545`, `x.ts:1969-1977`); live 17:33Z showed `sources.x.errors=[]` with 2129 items and an actively saving run. Other status surfaces (LLM/YouTube) still carry real unresolved errors, so no whole-app green claim.
- Deciding what the app tells him the moment it knows something failed, versus what it logs quietly, so silence is never ambiguity. **STATUS 2026-11-23 ~20:2xZ (superseded the 17:33 snapshot):** the single error channel is implemented AND live-verified — zero-write derived `stale` on all 4 surfaces (REST 709 stale / MCP `[stale]` / UI 195 amber + 5 red / actionable=0); umbrella ledger row is now OF-202 (legacy OF-195 refs collide with an unrelated FIXED narrow() row). The 17:17 `detailed_batch` parse error is historical; current LLM state is 32 jobs gate-held by a real Antigravity 429 (~5h retryAfter) — external, not waited on (D-107). Exit conditions 3 (41/157 verified gone, bar ~79) and 8 (gated on 1-7) remain NOT MET; X 2146/3000. Live defect count is 0. Owner: ledger verification batches (main-orchestrated) + X capture. Do not present a green build as closure.
- Working out the first ten minutes after he opens the app cold: does it answer "is everything working and current?" faster than he can ask it.


## Recorded approaches and rationale (verbatim)

- **2026-11-23 Area-A reconciliation (this pass):** superseded the open status of four concerns above — poisoned-item failure path (✅ mechanism + 225 tests); "done" vs partial run completion (✅ finalization + live Run A); failed-capture retry (✅ `retry_item_ids` + durable queues); X-markup drift (PARTIAL — mechanism landed, live layout-change proof still open per the durability section). Superseded the earlier stall-detector open path (A1 rejected, do not reimplement). Kept the last-saved-stop bypass OPEN: D-097 build mode now disables it while driving to 3000 past items, so the visible restoration list must survive to release. Silence-vs-ambiguity is now SERVED: zero-write stale live on 4 surfaces, actionable=0; D-081 strict 41/157 (+4 deterministic mechanism tests), ledger 133,817 B / 77 rows, condition 3 NOT MET (bar ~79); condition 8 gated on 1-7. Residuals remain in `work areas\X Script Robustness and Reliability.md` §0a — no natural live miss observed (MEDIUM) and per-skip visibility being aggregate/UI-local (LOW). Evidence: read-only Core GETs at 17:33:37Z plus code/test evidence cited inline; no file outside this doc's scope, run, or browser touched by this pass.

- Run-stall concern approach: retain the existing 30-minute collector budget and independently fail overdue X runs after 35 minutes in Core, even while YouTube is busy. Reason: an extension-worker timer cannot recover its own lost worker, whereas Core can enforce the already-existing budget without a speculative heartbeat protocol. Two focused temporary-database tests pass; live verification and earlier no-progress detection remain open, so the concern has no green tick yet.

- Added consideration: Windows venv redirectors can resolve to a different executable image than their command line; process ownership checks must handle that without broadening to arbitrary Python processes.

- Temporary Max Posts cap was restored **8→220 through visible Settings Save**, confirmed by DOM and Core readback. The visible restoration list is the chosen approach for testing bypasses because session memory cannot preserve cleanup obligations. The green tick on that consideration means the list is maintained, not that last-saved release behavior is restored: **last-saved stop bypass remains OPEN for restoration before release**.

- Thread source approach: accumulate canonical items before DOM recycling; bounded650px/0.8viewport steps; require three unchanged bottom checks without loading/unresolved continuation before source end. Keep authored prefix separate from all later context (including author's responses to outsiders); parent IDs stay null rather than invented. Store members/tweet_ids and individual canonical-verified tweets for vectors. Worker checks each member's direct page before complete; failure retains explicit partial thread, run reports failure. Source tests24 PASS, build pending; live end-rule generalization still OPEN.

- Source-date choice: parent's canonical time datetime emitted as posted_at; unknown remainsnull. Nested-quote/Unicode fixture plus live persisted root instant2026-10-06T14:02:02Z verify it. Canonical-URL choice: normalize parent status path, excludingmedia/analytics/querysuffixes; fixture andlive3URLs verify it. These two original concerns now have green ticks; t.co resolution remainsopen.

## Additional user requirement: X DOM durability

- Automation must be as reliable and durable as possible against future x.com DOM changes. Detect “Show more” and thread expansion controls by the text displayed to the user, rather than CSS classes or implementation-specific identifiers. Scope text matches to the correct parent/quoted post; verify canonical identity, full expansion and durable storage. Implementation: visible-text Show more detection with parent/quote/prose/hidden safeguards and normalized thread labels; changed class/test-ID and whitespace regressions PASS,17focused tests/build PASS. Status: PARTIAL; natural live expansion verified in the scoped case below; broader layout-change failure behavior remains unverified, so no whole-requirement green tick.

- ✅ Natural Show more case verified through the installed minimized collector: member2108513571944665189, actual control click, fuller canonical text/control removal, committed281normalized characters and complete seven-member thread. docs/X-SHOW-MORE-LIVE-OCT09.json. This closes that scoped case only.
- Additional durability strategy: combine normalized visible labels and semantic roles with canonical post/article URLs; keep parent/quote boundaries and verify post-click identity, content settlement and durable storage. Unknown markup must produce an explicit incomplete/error state rather than silently selecting an unrelated control. Broader layout-change verification remains OPEN.

- ✅ Keep conversation membership separate from recommendations using normalized user-facing semantic headings (Discover more / Sourced from across X), rather than author equality alone. Scoped live proof: minimized run_20261009_171306_1a23bf and docs/X-YASSIN-BOUNDARY-READBACK-OCT09.json; unrelated same-author recommendation excluded, both actual authored members verified. This closes the observed boundary defect, not the broader future-DOM or200-item gates.

- ✅ Faster content-script iteration: focused tests run TypeScript directly; `npm --prefix config run build:content` reproduced all13 existing dist hashes exactly, wall time6.84s (bundling276ms). Reload and installed-collector/storage checks remain necessary; full build/type check remains a phase/release gate. Evidence: docs/X-FAST-ITERATION-CHECKS-OCT09.json. Optional watch command is NOTRUN, so automatic/watch iteration has no green tick.

## X network durability

- Brief or longer network loss must pause collection without losing the current item, committed data, or source completeness; automatically resume after connectivity returns. Keep Stop responsive; distinguish offline waiting from an online stall. Exclude offline time from extraction/run deadlines and source-end settlement. Evidence required for a brief outage, an outage longer than40s, repeat outages and offline Stop; no green tick until live verified.
