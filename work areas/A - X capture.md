# Work Area A - X capture

> **Unified Authoritative Work Area Document** (merged from `A - X capture (intelligence).md` + `A - X capture (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 - Mega-Wave 92A/B Deployed @ `feb142fa` (source `cebb6dab`) - X cloud `33/33 ok` (Run `50358274495`) - Bookmarks `20/20` - Loop 19 audited `479e224a` -> Audit Loop 20 Next, `D-119`/`D-120`/`D-121`/`D-124`/`D-128`):**
> - **CLOSED & LIVE-PROVEN (2026-12-18):** (1) **Brave Unpacked Extension Reloaded:** Unpacked extension loaded from `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\dist` reloaded via CDP and verified **`ENABLED` with zero manifest or runtime errors**; (2) **`D-128` Cloud X Bookmarks Live:** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) extracted via Brave CDP (`127.0.0.1:6726` from `DevToolsActivePort`, zero raw secrets logged) on `BharatOk/tweet-intelligence`; live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**).
> - **W81–90 Bookmarks Live-Proven (`50a00515`, source `203fe8f5`):** 2026 x-web `BookmarkTimeline` (`rghRTHwjOcm9lSMWjHmpBg`) + 14 Relay `providedVariables`, Snowflake `posted_at` fallback, page-1 watermark refresh, Go `SyncBookmarksFeed` repair-on-update + FTS5 refresh; **Run `50350079280`** `bookmarks_feed.json` **20/20** complete (`blank_text=0, blank_posted_at=0, with_media=11, with_quote=4, likes>0=20`); SQLite `tweets WHERE is_bookmarked=1` = **20/20** complete (`0` blank text/posted_at, `20` likes>0, `9` `tweet_media`, `4` quote, **20/20 FTS5**). **`20/20`** Python, **9/9** Go, `vcs.modified=false`, `.data` `149,504/136,192/76,800 B`.
> - **W87 Extension Local-X Retired (`54cc061a`):** all 5 local-X-run triggers removed (legacy alarms cleared, `runScheduledXCheck` no-op, boot/poll auto-resume blocked for `x`, `RUN_NOW` `source:'all'` skips local X); **69 files / 801 Vitest PASS**; `dist/` rebuilt for 1-click Reload.
> - **Baseline (`feb142fa`):** `tweets.posted_ts IS NULL = 0`, `13,902` tweet `chunk_meta` (`0` NULL `date_ts`), **33/33** watchlist parity, **68/68** Vitest (**`803/803`**), **9/9** Go, **`12/12`** Python at W79; W78 RT stub ingestion guard (`runs.go`) + reconcile apply shipped.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area A's durable record. Root: `project intelligence.md` (global registers, index).
Sibling: `work areas/A - X capture.md` (state and next actions).
Failure mechanics: `ObservedFailures.md`; capture evidence: `docs/X-*`.

## 1. Standing directives & user standards (area-scoped)

- **D-020 [volume] (A/B).** Preserve 200+ observed committed roots across continuation. Descendants and updates are not roots. Never replay a verified prefix to fix something narrow.
- **D-025 [X-source] (A).** Reveal full long posts, direct and quoted articles, and authored threads. Verify end, parent and quote identity; reject incomplete previews. A preview dressed as the whole thing is the failure this area exists to prevent.
- **D-026 [DOM] (A).** Detect expansion controls by their visible user-facing text, never by CSS class or test id, and tolerate replaced or virtualized DOM. "Show this thread" belongs on timeline cards, not direct status pages.
- **D-027 [network] (A/B).** On an outage: pause online budgets, retain state, recover, and never infer an authored end while offline. Repeated or long outages get a responsive Stop, never an end or logout.
- **D-033 [attribution] (B).** A confirmed human action - Wi-Fi change, minimization, notice dismissal, restoration - is not an app fault unless new evidence proves otherwise.
- **D-034 [iteration] (A/G).** Focused content builds during iteration; full worker/UI/release build and installed proof before shipping. Never reload an active run for convenience.
- **D-038 [preservation] (global, applies here).** Before every change preserve every useful behavior, however small.
- **D-051 [claude-scope] (global).** Files originally created or fixed by Claude are outside transformation; surgical defect fixes only, and only when extremely confident. Capture-path files are not in Claude's set, so this area is transformable under D-048 - but every behavior listed below survives.
- **D-060 [manifest-content-rules] (E, touches A).** A post's authored content is what gets stored; descriptions are an LLM layer on top, never a replacement for the stored text.

## 2. Area overview (his terms)

Everything he follows arrives whole. A post, a long post, a thread, an X article, a quoted post inside an article - if it exists in his timeline, the archive holds the authored content, not a preview and not a truncated fragment. When something genuinely could not be captured, the app says so plainly instead of pretending.

Capture is the foundation under his own one-sentence test, "does this replace me opening X?". If the archive does not hold what he read, nothing built on top of it is worth anything.

## 3. What "Done" looks like to him & how things are supposed to work

- He picks any post he personally read on X in the last week - a 12,000-character long post, a quote-post wrapping a 34,000-character article, a 40-post thread - and the archive holds the full authored text, ending where the author ended, with the quoted post, the parent and the author intact and identity verified.
- Nothing he could see on X is silently missing from the archive. Silence is the failure; a recorded gap is not.
- A quoted article is either captured whole or marked partial as an explicit, visible state, while the post that quoted it is still captured. He never gets a preview dressed as the full thing.
- "Show this thread" resolves to the actual thread. An article's identity is proven to the article's end, not to the end of a preview block.
- Deleted posts, tombstones, logout walls and account restrictions are recorded honestly as what they are - never converted into a fake capture and never retried forever.
- What he would check: he would not run tests. He would spot-check the three things he read that morning, and he would hunt for the row that looks complete and is not.
- Tolerable: a marked, recorded gap with a reason. Unforgivable: a comfortable lie - a row that says complete while the text stops mid-sentence.

## 4. All user standards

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

## 5. Requirements & constraints

**Hard requirements**
- Full authored text for long posts, threads, articles, quote-posts, with the authored end proven.
- Canonical identity: status id + author, never positional. A quoted post's parent identity is proven, not inferred.
- One X post is one source however many rows captured it; keep the strongest score and tie-break on the richer capture (article > thread > post).
- Every stored source resolves by id over HTTP (`GET /v1/tweets/{id}`).

**Functional**
- One owned, reusable detail tab; the timeline document is never navigated away.
- Expansion driven by visible text and scoped to the correct card.
- Article blocks assembled in order, with block count and closing line present.
- Quoted-thread assembly that keeps parent/child order and marks a missing member.
- 204 observed committed roots (the standing floor) preserved across any continuation.

**Non-functional**
- Capture must work with the window minimized or inactive; no focus theft from his tabs.
- Tolerate bfcache restores, SPA navigation, virtualization and DOM replacement.
- No infinite retries on deleted/tombstoned/blocked sources; record and move on.

**Non-negotiables**
- No silent truncation, no partial stored as complete, no placeholder text passed off as content.
- The user's own `x.com/home` tab is never navigated or closed by the app.

**Soft preferences**
- Prefer a marked partial over a failed run when the run saved real material.
- Keep the content build fast during iteration, but always ship an installed proof.

## 6. Problem landscape

**Resolved (one line each)**
- Long article truncated at the preview boundary - resolved: a ~30k-character article captures end to end (verified live 2026-11-18: 35,787 chars, 639 blocks, authored closing line present).
- Quote-post wrapping an article losing the quoted body - resolved by block-scoped quote capture plus parent identity checks.
- "Show this thread" opening the wrong scope - resolved by timeline-card scoping.
- bfcache restore leaving a blank detail page - diagnosed and repaired (see `docs/X-BFCACHE-*`); the blank was a navigation-state defect, not a capture defect.
- Stable counts mistaken for completeness - resolved as a rule: counts of stable passes are evidence of settlement, never completeness on their own.
- A long post stored twice as `tweet:` and `article:` with identical text - deduped at the retrieval layer (Area E, OF-176 mechanism 4), not by dropping either capture.

**Unresolved**
- **Detail-tab navigation and quoted-thread assembly under real load.** The remaining capture risk is different in kind from truncation: it is about keeping the owned tab's state correct while the timeline keeps moving. Status: open in the ledger; not proven under a long real run.
- **Scope of "what he can see".** The collector reads `x.com/notifications`; a real-feed sweep found 4 posts visible on `x.com/home` that were 0 of 4 in the archive. "What he can see" is wider than "what the product captures". This is a scope question for him, not a defect - do not widen silently.
- **Minimized-window rendering gates** (OF-042/OF-129). Rendering transitions during a minimized run are not yet proven. This is a test-coverage gap, not a known capture bug; it must not be described as a blocker to other work.

## 7. Solutions archive

- **[TESTED - PASS] One owned reusable detail tab.** The timeline document stays loaded; the detail tab is navigated and reused. Tested live across long runs; the alternative (same-tab navigation) destroyed the source document.
- **[TESTED - PASS] Canonical identity checks.** Status id + author, plus quote/parent checks, prevented previews and stable counts from losing real content. Removing them to reduce request count was rejected because it trades completeness for speed.
- **[TESTED - PASS] Visible-text expansion detection.** Survives class-name churn and virtualized DOM.
- **[TESTED - PASS] Real-feed sweep as the acceptance instrument** (2026-11-18, `run_20261118_231359_8b7843`): 23 saved / 0 failed / 4 updated; 14 batch receipts all `accepted == saved`; journal 72 events, zero `batch_failed`, `seq` 1..72; all 22 unique committed root ids resolve. Evidence: `docs/X-REAL-FEED-PASS-2026-11-18.md`. This is the closest thing to his own spot-check that can be automated.
- **[ACCEPTED] Marked partial over fake complete.** A run that saved real material finishes `partial`; a failed member stays in the run's errors and the committed cursor keeps the linked retry able to re-attempt it.
- **[ACTIVE] Run journal as the capture record** (A.1 Pattern 1, `a812d26`). `extension/src/runJournal.ts` owns the sequence and appends every batch transition; saved counts now come from the journal, not a copy. It is capture-side truth, not a new capture mechanism.
- **[ABANDONED] Recovering a lost scroll anchor by re-scrolling.** X can omit an anchor after refresh; durable seen IDs, not recovered scroll position, are what allow unseen/reordered capture.

## 8. Decision log (area)

- **Keep the timeline document alive; navigate an owned detail tab.**
  - Reasoning: same-tab navigation destroyed the source document mid-run, which cost whole batches. A separate owned tab costs one tab and preserves the list.
  - Alternatives: same-tab navigation (rejected - destroys source); re-opening the timeline per item (rejected - slow, loses scroll state, triggers reloads).
  - Drove: Assistant, validated live. Status: firm.
- **Identity is canonical, not positional.**
  - Reasoning: positional identity breaks when X reorders, virtualizes or replaces DOM nodes. Canonical id + author survives all three.
  - Alternatives: index-based identity (rejected - silent mis-attribution); URL-only identity (rejected - same post reachable by several URLs).
  - Status: firm.
- **Detect expansion by visible text.**
  - Reasoning: CSS classes and test ids change without notice; the user-facing string is the stable contract.
  - Alternatives: selector-based detection (rejected - broke repeatedly); fixed coordinate clicks (rejected - layout dependent).
  - Status: firm.
- **A marked gap is acceptable; a fake complete is not.**
  - Reasoning: he consumes the archive through agents that will trust it. A wrong row poisons every downstream answer; a marked gap is visible and honest.
  - Alternatives: best-effort fill (rejected - invents content); drop the row entirely (rejected - hides that the source exists).
  - Status: firm.
- **Keep 204 committed roots as the floor.**
  - Reasoning: he judges capture by whether his own feed arrives; the floor is the standing proof that volume was not traded away for a narrow fix.
  - Status: firm.

## 9. Do not revisit
<!-- WAVE72_AREA_A_DNR_START -->
- **Brave extension polling for X Bookmarks (`D-128` override, 2026-12-18).** Hard no — explicitly REJECTED by Bharat (*"I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job"*). Use 100% remote GitHub Actions cloud worker (`X_AUTH_TOKEN` + `X_CT0` Secrets, `curl_cffi` Chrome TLS/HTTP2) + optional Phase-2 static-IP remote VM fallback (`context/X_BOOKMARKS_INITIAL_PLAN.md` v1.1).
<!-- WAVE72_AREA_A_DNR_END -->

- **Same-tab navigation of the timeline.** Hard no - it destroyed the source document.
- **Partial stored as complete / preview accepted as article.** Hard no.
- **Selector- or class-based expansion detection.** Hard no.
- **Widening capture scope to the home feed without his word.** Not now - a scope decision, not a defect.
- **Replaying verified prefixes to fix a narrow issue.** Hard no (D-020).
- **Removing canonical identity checks to reduce requests.** Hard no - it trades completeness for speed.

## 10. What was understood but not said

- He does not want a capture tool he has to audit. The real-feed sweep exists because "does this replace me opening X?" is answered by his own morning reading, not by a test suite.
- "Completely" means to the author's last character, not to a plausible-looking boundary. His example content is long-form: 12k-character posts, 34k-character articles, 40-post threads.
- A gap he can see is tolerable; a gap he cannot see is the thing that makes him distrust the whole archive. This is why every capture answer must carry its own coverage state.
- He cares about the quoted material inside a post as much as the post itself - that is where the actionable content usually lives.
- His tolerance for "notifications only" is unstated and probably low, but widening scope is a product decision he has not made, so it stays open rather than assumed.

## 11. Open loops / tasks / jobs
<!-- WAVE72_AREA_A_BOOKMARKS_START -->
- **100% Cloud X Bookmarks Sync (`D-128`, LIVE-PROVEN 2026-12-18 — `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.2; Brave Extension Polling REJECTED):** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) configured on `BharatOk/tweet-intelligence` via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged); live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**) → writes `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1` (non-destructively preserved past watchlist pruning) + full media/Vision (`D-114`)/FTS5/vectors.
<!-- WAVE72_AREA_A_BOOKMARKS_END -->

- **Detail-tab navigation and quoted-thread assembly under load.** Known: the mechanisms exist and pass focused tests. Unknown: whether they hold across a long real run with virtualization and bfcache. Next action: one long real-feed run with per-item completeness assertions; failures go to the ledger, not into a rewrite.
- **Home-feed scope.** Known: 4 of 4 visible home-feed posts were absent; the collector reads notifications. Unknown: whether he wants home-feed coverage. Next action: ask only when he raises it or when the product gate is otherwise clear; do not widen capture unasked.
- **Minimized-window rendering gates.** Known: not yet exercised. Unknown: whether rendering settles while minimized. Next action: exercise when a run is already minimized; never minimize his window for a test without his word.
- **Journal as the single capture truth.** Wired for stop truth and saved counts; resume/continuation still reads the checkpoint object (shared with Area B, OF-106/OF-121).

## 12. Shared language (area)

- **Root** - a timeline candidate, not a descendant or an update.
- **Authored end** - the author's actual last content, proven, not the end of a preview block.
- **Marked partial** - an explicit, machine-readable incomplete state with a reason.
- **Owned tab** - a tab the app opened and may navigate or close; never his tab.
- **Committed root** - a root that has a durable receipt and resolves by id.
- **Preview boundary** - the truncation point X shows before expansion; the historical enemy of this area.

## 13. Quality fingerprint (observed)

- Capture work was held to live, installed evidence: a passing unit test never counted as capture proof.
- Depth assumed: DOM mechanics, bfcache, SPA navigation, IndexedDB and receipts are all fair game to discuss without explanation.
- The register that worked: name the exact failure class, prove it on the real feed, record the residual risk instead of declaring victory.
- What he pushed back on: comfortable completions, stable-count arguments, and any claim that a build proved behavior.

## 14. Conversation tone & relationship map (area)

- He leads on scope ("this is what I read"), the assistant leads on mechanism.
- Feedback arrives as a spot-check question ("would this hold for the post I read this morning?") rather than a specification.
- He is comfortable with a named residual risk; he is not comfortable with an unnamed one.
- Register: technical, concrete, evidence-first; no celebration language.

## Moved global directives (from project intelligence.md)

- D-067 [x-durability-soak] (A/B) 2026-11-19, direct user directive. **Run a long X-capture soak via a monitorable T3 code sub-agent (`delegate_task`) to prove the X content script is permanently durable for months/years:** the sub-agent starts the X capture and does not stop until **1000 new unique X capture items** are captured; it must **proactively monitor the content script in real time (not idle reporting)**, detect when it gets stuck and any weird exceptions/bugs, and report issues back to the main agent; the main agent fixes the content script; the sub-agent then **continues the same 1000-item run, resuming from the exact item/cursor/scroll point where the problem occurred - never restarting from item zero**, because re-capturing seen text reveals no new failures; a long continuous soak alone exposes rare exceptions. Resume uses the durable seen-ID + committed-cursor checkpoint (literal scroll offset unreliable). Browser-use stays single-stream (the soak sub-agent owns browser control); the user's `x.com/home` tab is untouched; no daemon/Brave killing. **Littlebird goal-clarification 2026-11-19 (D-052, prompted by a quiet feed where 4 runs correctly saved 0): DONE is a 4-way conjunction, all required — (1) Volume: `sources.x.items_count` reaches 2323 via genuinely new followed-feed rows OR an honest exhaustion report with numbers; (2) Resume integrity: every interruption resumes from committed `after_tweet_id`, zero item-zero restarts — 'the actual durability claim'; (3) No silent loss: D-069 detector live/clean, every skip accounted for, gaps marked; (4) Evidence pack: run IDs, count deltas, cursors, anomalies, journal — 'green flags alone count for nothing'. 1000 is a proxy for 'durable months/years'; the count STANDS, horizon extends (weeks) - NOT 1000-in-a-day/lower number; never scrape outside his feed to force it.**

- D-069 [no-silent-affordance-skip] (A/B) 2026-11-19, direct user directive. **During any X run, deterministically and high-confidence proactively detect when the content script scrolls past a "Show more" link, a "Show this thread" link, or an article without opening/capturing it — he does not want ANY silent failures.** Verbatim: "the subagent must find some kind of a deterministic high-confidence way to proactively detect that during the X run, if whenever any 'show more' link or 'show this thread' link or any article was scroll past by the content script or not opened or captured by the content script because I do not want any silent failures. and I don't know what is the way to do that but it's your job and sub agent's job to figure all that out." The mechanism is the agent's/sub-agent's job; it must be deterministic and proven (not a guess/flag/count). Added ON TOP of the D-067 1000-item soak — the soak child builds and runs the detector in parallel and must NOT stop the 1000-item run to build it. Related: "do not stop the thousand run sub agent — talk to it instead" (steer the running child, do not cancel it). **Littlebird goal-clarification 2026-11-19: (a) fault-injection + cursor-resume evidence COMPLEMENTS the 1000-item target, never replaces it — inject only REAL failure classes (watchdog kill mid-batch, exception after partial bundle, browser/extension restart, paused overnight), never synthetic DOM mutation; log it as gathered IN ADDITION TO volume. (b) The 8 older `x.com/notifications` posts (all 404 in the archive) are NOT a D-069 silent skip - silent skip requires reachable content in an ACTIVE run's `/i/timeline` traversal. One targeted permalink check, then an explicit marked gap. Detail in `work areas\A - X capture.md`.**

- D-072 [disable-dedup-scroll-older] (A) 2026-11-19, **direct user directive, temporary for the 1000-item X soak. PARTIALLY SUPERSEDED 2026-11-21 by D-072a - the mechanism recorded here removes the overlap STOP but does not fix the run's budget allocation.** Verbatim: "you would have to temporarily disable this built-in DDU mechanism, of course, and no more waiting for new posts just let the content script run normally and let it keep scrolling to older posts. If everything's clear, please go ahead." **Rule: for the 1000-item soak, disable the built-in dedup/overlap stop so the content script keeps scrolling into OLDER followed-feed posts; no cooldown and no waiting for new posts at the top.** This SUPERSEDES the earlier deep-backfill rejection in D-071/A§8d, which stood only because it looked like it needed a forbidden protected-file patch (— the user has now explicitly authorized disabling dedup, so find a runtime/reversible method first; protected `x.ts`/`worker.ts` still must not be patched unless genuinely unavoidable and counsel-cleared >9.4). Invariants unchanged: 1000 STANDS, genuinely-new uncaptured ids only (DB upsert keyed on tweet_id means re-scanning an existing id cannot inflate count), no fabricated/reclassified rows, no second writer, SAME child/browser, `x.com/home` untouched, D-069 observer stays live. Counsel mandatory before choosing the method. **Method proved 2026-11-19 (ord 37):** the soak child's CDP `Fetch.enable` interception fulfils `/v1/x/checkpoints` with empty `checkpoints` - 167 examined / 35 new, items 1376→1405; no protected patch, restart or second writer. **Superseded in effect by D-072a: this removes the stop, not the budget defect.**

- D-072a [x-capture-budget-defect] (A) 2026-11-21, **root cause established; fix designed, NOT implemented.** D-072's empty-checkpoint method removes the overlap stop, but the run still spends its whole `maxPostsPerRun` budget on already-captured cards: `extension/src/content/x.ts` adds every card to `seenTweetIds` and increments `totalCollected` (~L1246-1248), then breaks at the cap (~L1307) long before reaching uncaptured backlog. Evidence: `run_20261121_054351_ae0771` was a flat run (no saves; archive count unchanged) - it re-walked already-stored posts and the committed cursor never advanced. Compounding: `/v1/x/checkpoints` defaults to 100 rows and filters `content_state='complete'`, so captured-but-incomplete rows are invisible to the overlap check and re-processed each run. **Durable fix direction (needs the user's go-ahead before a soak restart, because it is a capture-file change):** already-captured = cheap skip that does NOT count toward the cap; count only genuinely-new ids; seed the full captured id set rather than the 100-row checkpoint default; re-base the exhaustion detector on `sourceEndObserved` + `saved=0` instead of `hitOverlap`. Progress evidence is `items_saved > 0` only. Full detail: `work areas\A - X capture.md`.

- D-096 [feed-not-exhaustible] (A) 2026-11-21, direct user clarification. Feed exhaustion is effectively impossible: as the content script scrolls, older tweets from followed accounts keep reappearing (tens of thousands over ~3 months). Do not let 'exhaustion' block capture; resume deep-scroll toward ~3,000 items. Stop-at-last-captured must be disabled during build (D-072). D-072a exhaustion detector must be `sourceEndObserved + saved==0`, never naive feed-end. Detail: `work areas\A - X capture.md`.

- D-097 [progress-stall-liveness] (A/C) 2026-11-23, diagnosed+fixed+live-verified. A live X collector that is ALIVE skip-scrolling the already-captured backlog (D-072a cheap skips, ~2104 IDs) produces no batch commits, so Core watchdog `records_processed` stayed 0 and paused the run at 180s (`X_COLLECTOR_PROGRESS_STALLED`) then finalized it failed on restart. Stale/hung-tab hypothesis disproven (fresh tab also stalled); await-locus and empty-timeline fixes were necessary but insufficient. Fix = 3 coordinated parts: content sends `X_CHECKPOINT_UPDATE` liveness on skip-scroll iterations; worker `persistXNetwork(force)` makes fresh `last_seen` mean real content liveness (no more unconditional 15s spam); scheduler.py treats fresh last_seen (<=90s) as liveness. Live proof: run `run_20261123_063149_11a5a7` stayed running ~10 min past 180s with fresh heartbeat and 0 errors — freeze/watchdog class fixed. Caveat: no new captures committed in the window (collector still traversing captured backlog; not a capture-binding bug — 11/11 visible tweets were captured), so end-to-end capture proof still needs a longer unattended run. Changed files: x.ts, x.test.ts, worker.ts, scheduler.py, test_x_progress_stall.py. Detail: `work areas\A - X capture.md` §11.

## Part 2 — Live State, Empirical Proof & Open Loops

**Compaction D-093 (2026-11-23):** main file reduced from 81,419 to <=25,000 chars by SUPERSEDE-ing redundancy, never deleting specifics. Long evidence tables/history moved VERBATIM to two detail files (pointers in §9 + Evidence index). Every user directive, open loop, owner, ID, count and file:line reference survives in one of the three files. Section numbers below are the ORIGINAL numbers, preserved in the detail files. Root docs were at cap when this was written (intel 54,905/55K; notes 24,584/25K).

## 1. User directives / standards for this area (durable, verbatim-sourced)

1. **D-067 [soak] (2026-11-19, direct).** Run a long X-capture durability soak driven by a monitorable child thread: capture must reach **1000 genuinely-new unique X items** (baseline ~1,323 → target **2,323**); the observing agent must **proactively monitor the content script in real time** (not idle reporting), detect stuck states / weird exceptions / bugs, and report them to main; main fixes; the run continues **from the committed cursor — never item zero**. Goal: prove the X content script is durable for months/years. Browser-use stays single-stream, owned by the soak.
2. **SOAK OPERATING MODEL (user, 2026-11-21 — CORRECTED, this supersedes "cycle" language everywhere).** Verbatim intent: *"there's no such thing as a soak cycle. The agent constantly observes the script. The script keeps scrolling down and keeps saving until 1,000 new X items are saved, while the observing agent proactively and accurately detects accidental capture misses — full-tweet misses, thread-expansion misses, post/article-expansion misses — and reports them back so they can be fixed. That is the whole point."*
   - The **script** runs and keeps scrolling + saving. It does not "wait for new posts".
   - The **observer** only observes and reports. **No cycles, no RUN_NOW, no bounded observation windows, no per-cycle "cycle complete" reports.**
   - The mechanism that stops storage at the last captured tweet is **OFF** for the soak (no-stop / keep-scrolling-older), because he will run ~3 months (~3,000+ items) after the first soak.
3. **Extent expectation (2026-11-21).** The 1000-target contract stands, and he expects the collector to keep running toward **~3 months of X (~3,000+ posts)**.
4. **D-069 [no silent affordance skip] (2026-11-19).** Deterministically, high-confidence detect when the script scrolls past a "Show more", "Show this thread", or an article **without opening/capturing it**. No silent failures, ever. He said the mechanism is our job to figure out.
5. **D-067 hard rules.** Never cancel/restart the soak unasked; never kill Brave / harness daemons / Core; no synthetic DOM mutation; zero data loss; no fabricated or reclassified rows; `x.com/home` untouched.
6. **Capture fidelity (D-025/D-038/D-020).** Full authored text — long posts, threads, articles, quoted material — or an explicit marked gap. Never silent truncation. Failures loud.
7. **Trust rule (2026-11-21, after the flat-archive incident).** Trust only `items_saved > 0` and live Core evidence (`/v1/status` → `sources.x.items_count`, `/v1/x/checkpoints` advancing above the committed cursor). A child's "advancing / N new posts detected" claim is **not** progress evidence.


## 2. Historical Soak Baseline (2026-11-23 — Superseded by Live State Snapshot Below)

- Historical `/v1/status` soak baseline (2026-11-23 / Wave 7): `items_count=3147` (prior to Wave 29 ground-truth `device_follow` purity purge; see current live snapshot at bottom of this file for post-purge counts). Wave 3 (`aea8789`): zero-DOM collector + cloud Tier 1 live; tests 727 backend + 748 extension PASS. x_items history: **2104 -> 2107** (final source-selection proof run) -> **2133 -> 2143** (19:18Z dispatch run) -> **2144**. The earlier 06:40Z snapshot (`items_count=2104`) is historical - detail index.
- Core healthy on 127.0.0.1:3010 (PID 18452 after a 2026-11-23 restart that reloaded scheduler.py).
- **All fix chains deployed:** liveness `076662d`, source-end `deb3aed`, durable error queue/retry `2400b95`, D-106 bounded retry `1fc30ab`, source-selection `8ebe7c1`; build-mode re-anchor + effort-bounded skip implemented (x.ts/x.test.ts; 92/92 target tests pass; full content 174/175 with one PRE-EXISTING unrelated `network.test.ts:153` failure). Real-save live proof exists (`run_20261123_113112_1e6fbb`, x_items 2104->2107); do NOT narrate the +3-in-28-min result as a cap (D-107).
- **D-097 progress-stall root cause found + fixed + live-watchdog verified** (`run_20261123_063149_11a5a7`, RUN_NOW retry:true from committed cursor `run_20261122_233431_622c93`: 97 roots/184 seen/208 saved): stayed `running` ~10 min past the 180 s watchdog, `network_wait.last_seen` age 1-2 s, zero `X_COLLECTOR_PROGRESS_STALLED`, checkpoint scroll_y 9168->172196, 11/11 visible tweets already-captured (legitimate skip-scrolling). Stale-tab hypothesis DISPROVEN.
- Extension dist markers present (`X_CAPTURE_MISS`, `X_CHECKPOINT_UPDATE`, `build_mode`, 180k main-tab budget); latest content generation marker `5huxr7`. x.test.ts 82/82 pass; tsc clean; vite content build ok; main `npm run build --prefix config` succeeds after main restored Vite source `extension/app.html`.
- Browser-use: on timeout/issues kill/reconnect daemon/session only (PID dead + port refused, remove stale runtime), then retry - no Brave/tab kill, no `--reload`, no concurrent invocations; watcher `C:\Scripts\watcher.ps1` auto-clicks Allow; NEVER stop brave.exe.
- Dead soak threads never contacted: `70170a13-d8ed-472f-b795-4cfe03de32c4`, `mcp:14d36f89-de98-43a8-b27b-e5bcf14a151a`. `Tweet Intelligence Soak Driver` Disabled.

## 3. Why the last soak was killed (the failure class to never repeat)

Flat-archive incident: run `run_20261121_054351_ae0771` reported "advancing, N new posts detected" while the archive stayed flat (0 saves); empty `seenTweetIds`/`knownCheckpointSet` burned the whole per-run budget re-reading captured cards. Counsel confidence 8.7/10; fix direction recorded then, implemented later via the §18 build-mode re-anchor. Full history: soak detail §3. Never repeat: never claim progress from `items_saved=0`.

## 4. What a future soak must look like (contract to hand the process)

1. Script scrolls + saves continuously; no cycle boundary, no "wait for new posts", no stopping at the last captured tweet.
2. Start from the committed cursor (`2123965280447594699`), never item zero; work **downward into older posts** (the top of the feed is already captured).
3. Observer only observes; it reports capture misses (full-tweet / thread / article expansion) with ids, never claims progress it cannot evidence.
4. Progress evidence = `items_saved>0` in the run record + `items_count` / checkpoint advance.
5. Detector D-069 attached, self-tested, clean.
6. Fix the budget-allocation defect (§3) **before** promising a rate; even fixed, +826 new items depends on how much uncaptured backlog exists inside scroll reach.


## 5. Rate reality (measured, so nobody re-derives it wrongly)

Soak started 2026-11-19T06:17Z; 1,497 items, +174 new over ~52 h ≈ **3.6 net-new/hour**, cycles every ~2-3 min. Reaching +826 at that rate ≈ **9.5 days**. His expectation ("a 1000-item scrape should take 1-2 hours") is correct for a script that walks uncaptured posts; the measured rate is the symptom of the budget-allocation defect in §3, not of X's posting rate.


## 6. Soak mistakes to never repeat (from journals + Area A history)

1. Short soaks that stop at storage/exhaustion instead of one long run (temp-patching).
2. Children dying on free-usage limits and then being silently "re-armed".
3. Claiming progress from "detected" markers with `items_saved=0` (the flat-archive incident — §3).
4. Thread-status confusion ("thread completed" read as "soak finished", or vice-versa).
5. Sending a stale, pre-clarification prompt to a soak thread after it was killed (happened twice — user had to repeat himself).
6. **Token-cost bloat:** the notes file ballooned to ~978 KB and cycles echoed full quoted text. Fix applied: notes rewritten compact (this file), id-based summaries, terse detector runs when 0 candidates, dedup prefetch. Target ~3,000 tokens/cycle. Never let an area file grow by append-only narration again.


## 7. Open loops / gaps (all owners - nothing dropped in compaction)

Still open - main/capture area:
1. **Budget-allocation fix (§3)** - designed, counseled; build-mode re-anchor implemented (§18.7) but LIVE proof of saving before the effort bound was missing at implementation time - §19 later delivered real saves (2104->2107). Formal soak restart remains USER-GATED. -> main; detail: reliability §18.
2. **D-069 detector proof on a real run** - cannot be shown while no soak runs. -> main; detail: reliability §12b; residuals R1/R2/R3 live in `work areas\X Script Robustness and Reliability.md` (R2 owner: capture/observer live verification).
3. **Home-feed scope** and **minimized-window permission** - user's calls (Area B). -> main; detail: soak §14 open loop 4.
4. **Notifications-ON account list** - needed ONLY if a deliberate X block is ever proven (D-106a); not collected; do NOT assume from captured-ID set. Currently NOT triggered (§15). -> main §12d; detail: reliability §12d.
5. **707 historical unresolved ledger rows** need a narrow resolve-contract decision -> owner MAIN (D-104/OF-195). -> main; detail: reliability §20.
6. **NO_MATCHING_LANGUAGE two recurring videos** - data-availability -> owner YouTube/B area, not X. -> main; detail: reliability §20.
7. **X_DISPATCH_INITIAL_SEND_FAILED recovery hardening** - optional, NOT a blocker -> owner MAIN/X. -> main; detail: reliability §21.
8. **Pre-existing `network.test.ts:153` failure** ("pause retains the document.", reproduces in isolation) -> owner MAIN. -> main; detail: reliability §18.7.
9. **D-069/D-103 miss-observer residuals** R1 (LOW, stale `misses[]` test-only), R2 (MEDIUM, no natural live miss observed; owner capture/observer live verification), R3 (LOW, per-skip visibility) -> live untouched in `work areas\X Script Robustness and Reliability.md`.
10. **Hidden tabs do not paginate** - X only paginates in the visible/focused tab (`document.visibilityState`); exact interaction with the two past runs that reported scrollY->272k remains unconfirmed. -> main; detail: soak §14 open loops 6/8.

Still open - read-only investigations (full statements in detail files):
- Profile pagination stopped ~scrollHeight 13.6k after 53/1,791 posts (sustained reach unverified); search pagination stopped ~41 results in one window (multi-window stream unverified); capture mechanics on profile/search posts NOT exercised (IDs only); browser tab `61434EEA...` reloaded to `/home` (deep scroll reset). -> soak §14 open loops 2,3,5,7.
- Raw `x_live_activity` snapshots live in extension chrome.storage.local (no Core endpoint, 404) - needed to confirm seed=184; collector feed region at 07:30 not recoverable; whether `getXCapturedIds()` returned 2104 or fell back to 100 needs Core logs; no per-add-reason telemetry. -> reliability §16.7.
- 503 `STORAGE_BUSY`: exact transaction holding the lock during the 12-min window unpinpointed (needs live instrumentation); `detected_x_handle=null` worker overwrite bug untested; captured-ID fallback=100 risk (wasted budget, not silent misses); D-072a not exercised end-to-end. -> reliability §12b.
- `skipRegionKind` reflects LAST settled-bottom pass, not aggregate; live seed-completeness caveat (empty/100-fallback seed => "captured" message not emitted); 1734/1806 seen-add deferral = future hardening only. -> reliability §18.7 / §18.6.
- Bounded-retry live behavior: 3-retry exhaustion `X_SOURCE_UNAVAILABLE` NOT EXERCISED in live runs (unit-only 88/88); full `location.reload()` still belongs to worker watchdog/resume; ceiling "already-captured backlog" label path live-unverified. -> reliability §12c / soak §17.
- Scheduled-X normal-window fallback (G3) AV-B live-verify NOT RUN; main-tab load-timeout class cause open (tab-load slowness vs stale Profile 5). -> reliability §10.
- `tests/unit/test_x_progress_stall.py` test added but NOT RUN in subagent env (pytest/pytz unavailable) - main to run. -> reliability §11.

Do-not-revisit / gated (superseded decisions): A1 "no committed save for N min" watchdog detector ADVERSARIALLY REJECTED by main - fresh `last_seen` is the legitimate skip-scroll heartbeat (commit 076662d); do NOT re-implement (reliability §13). Do NOT use own-profile scraping / date-scoped search as the NORMAL collector source - D-106a backfill-only and gated OFF (§15). Do NOT touch `writeSkipLiveStage` (§18.7). No item-zero reset (D-097). D-107: keep actively driving from the committed cursor; do not narrate a yield dip as a limit; do not wait for scheduled runs.

## 8. User context & working style (this area)

He reads X himself as a spot-check and compares against the archive ("if I see the complete posts, it's a real success; if not, I fail you every time"). He accepts a marked partial over a fake complete. He reasons from evidence he can see, not from mechanism. He has no patience for repeated misreadings of his own stated intent — when he corrects a definition, it must land in the docs and stay landed.


## 12d. D-106a - CONDITIONAL BUILD-MODE BACKFILL PIVOT (2026-11-23, user-verbatim, PERMANENT; full text G notes §4ac/D-106a)

**User (verbatim):** "if that is some kind of a temporary error, that's good we can continue as normal. But if in case with supported web research evidence or some hard evidence, it is proven that X is deliberately and repeatedly blocking us from seeing older timeline items ... for the build mode backfill only, you would have to have to pivot for the backfill, and for all the people that I have post 'notifications ON' for you would have to, using a sub-agent, go into each of that person for which I follow and have notifications on for, not the people that i follow but I don't have the notifications on for. For those people's individual profile, you'd have to scroll and capture their X items till the last six months ... this is going to be for build mode backfill only. It's not going to be the per profile scraping, it's not going to be required for the actual extension"

**Gated action (only if deliberate block is PROVEN — web-research evidence or hard evidence; never on a single/suspected error):**
- Keep normal timeline capture if the deep-scroll error is temporary (D-106: retry a few times first). **Prerequisite now implemented (this subagent, 2026-11-23):** `x.ts` has bounded ≤3 Retry recovery with classified `X_SOURCE_UNAVAILABLE` on exhaustion (full detail in §12c). This satisfies "retry a few times first" but is NOT proof of a deliberate block. **Web research is now DONE (§15): NO X deliberate block → pivot NOT triggered, so the notifications-ON account list is NOT needed.** If a deliberate block is ever proven later, that list becomes a prerequisite.
- If proven deliberate block: BUILD-MODE BACKFILL pivot — using a sub-agent, scroll & capture each **notifications-ON followed account's individual profile** back to the **last six months**. Explicitly EXCLUDE followed accounts without notifications ON.
- HARD scope: build-mode backfill ONLY; NOT a per-profile-scraping feature; NOT part of the actual extension.
- **Open loop:** need the list of accounts the user follows with notifications ON (X settings "Notifications" / per-account bell state). Not yet collected. Do not assume it from the captured-ID set.


## 9. Pointers (not duplicated here)

- **NEW detail files (D-093 verbatim relocation):** `work areas\A - X capture - reliability & errors detail.md` (original sections 10/11/12/12b/12c/13/15/16/18/20/21) and `work areas\A - X capture - soak & live proof detail.md` (original sections 3/5/17/19/14). Section numbers in the Evidence index refer to those originals.
- Capture-completeness audit (30 partial tweets / 22 pending videos / 1 failed video / 2 preview articles; read-only 2026-11-23): `work areas\A - X capture - completeness audit.md` (left untouched).
- Miss-observer residuals R1/R2/R3: `work areas\X Script Robustness and Reliability.md` (left untouched).
- D-108 (never idle / always orchestrate gaps across multiple areas; do not wait on one or two subagents) is mirrored in `work areas\G - protocol.md` §4ae and AGENTS.md - not owned by this area.
- Journals: `docs/X-SOAK-JOURNAL.jsonl` (authority), `docs/X-SOAK-STATE.json`, `docs/X-SOAK-CYCLE-PROMPT.md`, `docs/X-SOAK-WATCHDOG.md`.
- Structural rules: `work areas/A - X capture.md`. Run lifecycle/scheduling: `work areas/B - run lifecycle.md`. Full D-097 root-cause/fix/self-review: `work areas\X Script Robustness and Reliability.md` §9.

## Evidence index - moved sections (verbatim in the two detail files)

- **§10 G3 scheduled-X fallback** - normal window created for scheduled runs when none focused; implemented + unit-tested; AV-B live-verify NOT RUN; main-tab load-timeout gap open. -> reliability §10.
- **§11 D-097 progress-stall** - root cause = skip-scrolling 2104 captured cards produces no batch commits so `records_processed` stays 0; 3-part fix (content heartbeat / worker force-persist / scheduler liveness); run `run_20261123_063149_11a5a7` PASS; 5 files changed, ready for main to commit. -> reliability §11.
- **§12 D-097 source-end false exhaustion** - 27-min run finalized clean `success` with saved=0; fixed by suppressing `sourceEndObserved` on captured-dominated overlap + loud `X_CAPTURE_WEIRD_ISSUE` at the ceiling; hash `483DBFE1...`; live-only proof owned by main. -> reliability §12.
- **§12b reliability-gap diagnosis** - 503 STORAGE_BUSY NOT A BUG; x_handle null honest sentinel; captured-ID seeding fully wired via `/v1/x/captured-ids` (2104); D-072a not exercised end-to-end. -> reliability §12b.
- **§12c deb3aed live verification + bounded retry** - run `run_20261123_073036_16940e` PASS for the bug fix (loud classified failure, NOT clean 0-save success); real blocker was X's reload page -> D-106 <=3 retry implemented (generation `16omzcd`->`mlq75u`, hash `0DC85711B2A46...`, 88/88 tests); web research later showed no deliberate block. -> reliability §12c.
- **§13 gap sweep** - A1 watchdog detector ADVERSARIALLY REJECTED (do NOT re-implement); A2 `X_CAPTURE_ERROR` durable queue + 3x retry FIXED (worker.ts:465/477/510/1863..., 133/133 tests, hash `84DBF163EADDA31CBC63...`). -> reliability §13.
- **§15 web research + D-106a** - NO documented X feed scroll cap; "Something went wrong / Retry" = transient fetch failure; rate limiting real (180 req/15min; ~150 requests for 3000); feeds ranked, not archives. **NO X deliberate block -> D-106a pivot NOT triggered**; keep retry + backoff. -> reliability §15.
- **§16 counter reconciliation** - `skipped_count = seen - seed` (seed=184), NOT capture density; "~73%" dissolves; no uncaptured ID can be cheap-skipped; one MEDIUM loud-failure coverage gap (source selection, not data loss) + two LOW residuals. -> reliability §16.
- **§18 design + implementation** - root cause = deep captured-saturated resume + fixed 24-check ceiling; design = build-mode re-anchor to top + effort-bounded skip + truthfulness fix; IMPLEMENTED (x.ts:34-42/1538-1547/1887-1929/1969-1976; x.test.ts 92/92); re-anchor semantic sign-off flag; live proof later in §19. -> reliability §18.
- **§17 retry-fix live verification** - build/deploy PASS; retry behavior NOT OBSERVED (no reload page appeared despite scroll ~334k), goal not advanced; criteria (a)(b)(d) NOT EXERCISED, (c) NO, (e) NOT triggered; source selection remained blocker. -> soak §17.
- **§19 final source-selection proof (8ebe7c1)** - run `run_20261123_113112_1e6fbb`: status success, saved=4/updated=2, **x_items 2104->2107**, marker `5huxr7`, re-anchor confirmed (started at feed top), no false 0-save success; +3 net in ~28 min is THIS run's result, not a cap (D-107); scheduled `run_20261123_120344_ebbb7b` failed/timeout and is terminal - ignore. -> soak §19.
- **§14 reachability investigation** - uncaptured posts ARE reachable (own profile 1,791 posts ~100% uncaptured; followed feed 92-95% uncaptured at depth; date-scoped search works); **X only paginates in the visible/focused tab** (hidden tabs render ~4 posts, flat scrollHeight); 7 open loops listed in §7. -> soak §14.
- **§20 error-ledger audit** - ALL 2150 ledger rows paged (`limit=100`, offsets 0..2100); top classes (MANUAL_RUN_FAILED 47, X_COLLECTOR_PROGRESS_STALLED 12, X_CAPTURE_FAILED 9, X_CAPTURE_WEIRD_ISSUE 8, NO_MATCHING_LANGUAGE 7, X_COLLECTOR_LOST 4) are HISTORICAL recency-slice counts, NOT totals; only 3 writes in the last hour; **17:25Z MANUAL_RUN_FAILED is NOT a regression** - `run_20261123_171211_151cf8` saved=2, loud failure, no stall, bounded retry DID fire 3 attempts (§17 had "not observed"); no class actively accruing; no time-based auto-stale (ledger_total 2150 / unresolved 707 / actionable 3); resolve needs an explicit UI/ops contract, NOT done. -> reliability §20.
- **§21 X_DISPATCH_INITIAL_SEND_FAILED** - `run_20261123_191855_83f741`: 7 receipts, saved 12 + updated 3, failed=0, records_processed=15, terminal `failed` with a single `MANUAL_RUN_FAILED`; **8 occurrences over ~40 days**, transient, data committed, no silent loss -> NOT a defect, no ObservedFailures row; state advanced to 2144 / errors:[]. Optional recovery hardening owner MAIN/X. -> reliability §21.

## 2026-12-16 X Capture & Cloud Pipeline Hardening (Waves 46–51)
- **Mega-Wave 46–48 (`e58c60e`, SHIPPED):**
  - **Critical silent X Article drop fix (`extension/src/xApiCollector.ts`):** Keyed dedup/items as `${kind}:${article_id || tweet_id}` so X Articles sharing a parent `tweet_id` are never silently dropped, and added `extended_entities?.media` extraction.
  - **Watchlist cloud sync (`scripts/sync_watchlist_cloud.ps1`):** Fixed source path to gitignored `data/x_watchlist.json` + added shrinkage guard.
  - **MV3 service-worker resilience (`extension/src/worker.ts`, `outbox.ts`):** Added `onStartup` hook, single-flight alarms, and IndexedDB retry.
- **Mega-Wave 49–50 (`0f88d59`, VERIFIED LIVE — Audit #27 `P0 × 0 | P1 × 0 | P2 × 1`):**
  - **GitHub Actions `cloud-x-feed` durability:** History-wipeout guard + `fetch-depth: 1`.
  - **Cloud collector (`scripts/x_cloud_collector.py`):** Shared 429 cooldown across handles + atomic `fsync` writes.
- **Wave 51 & Branch Consolidation (`master`):** `soak/detail-tab-load-budget-180s` consolidated into `master` & retired per Bharat's branch simplification directive; `8c4470f` kind-aware ranked dedupe preserved in `scripts/x_cloud_collector.py`.

## 2026-12-15 Ground-Truth `device_follow` Purity Fix (Waves 29–30, VERIFIED LIVE)
- **Ground-Truth Audit (`@OverTimeBharat`)**: Live `friends/list.json` pagination (463 followed accounts) + 22 pages of `device_follow.json` (737 tweets, 22/22 authors a 100% subset of `notifications: true`) proved **exactly 30 notifications-ON handles**.
- **Root Causes Eliminated Permanently**:
  1. `origin/master:config/x_watchlist.json` (112 → **30**, commit `d183cd8`): removed **92 polluted Wave-3c handles** (81 not followed + 11 notifications-OFF) and restored **10 missing true handles**.
  2. `extension/src/xApiCollector.ts::extractTimelineTweetIds` (`55bd220`): removed fallback to all `globalObjects.tweets` keys so local watchlist can never re-pollute (`xApiCollector.test.ts` 17/17 PASS; Brave Profile 5 reloaded cleanly).
  3. `scripts/x_cloud_collector.py` (`d1e9764` on `master` + `55bd220` on `soak`): tagged emitted quote-parents with `"is_quote_parent": True`.
  4. `go/internal/llm/drain.go` (`55bd220`): gated all tweet candidate queries & unclassified stats to `watchlist` so **zero LLM credits** ever burn on non-watched authors or quote-only strangers.
  5. `go/internal/search/engine_sync.go` (`6908675`): gated `SyncCloud` to `watchlist` + their referenced `quote_tweet_id`s (`skipped_non_watchlist` counter).
  6. `origin/cloud-x-feed:feed.json` (`a191252`): pruned **2,000 → 154 records** (`3.77 MB → 324 KB`, 1,846 strangers dropped); live `sync-cloud` **2.87s**, **0 strangers ingested**.
  7. `data/ti.sqlite` purge (after verified `VACUUM INTO` backup): purged **3,213** polluted stranger tweets, retained **306** A30 quote-parents with `ai_class=NULL`, `GET /v1/rejected-posts` polluted handles = `[]`.
- **2026-12-16 (Wave 55 `25e0963`):** `scripts/x_cloud_collector.py` and `engine_sync.go` now `html.unescape` tweet text, flag truncated 140-char `RT @...…` / 255–295-char NoteTweet stubs as `content_state='partial'` (never falsely `'complete'`), and preserve `TweetMediaFTSText` on `SyncCloud` updates.
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified):** Added `ti-core reconcile-db` idempotent DB self-healing (zero-false-positive `complete`→`partial` stub downgrade, legacy HTML entity unescape, safe `^[A-Za-z0-9_]{1,15}$` `@`-handle normalization across `tweets`/`articles`/`authors`/`chunk_meta`/`fts`, orphaned `tweet_media` cleanup) plus write-path fixes in `engine_enrich.go`, `engine_sync.go`, and `author_display.go`.

## Live State Snapshot (2026-12-18 20:25 IST — Mega-Wave 79 Deployed @ `d2f8ae4d`, source `4685f587` · ALL External Blockers CLOSED -> Wave 80 / Loop 19 Next)
- **Watchlist, Tests, Extension & Cloud Collector (`d2f8ae4d`):** **33/33** watchlist parity; Python `unittest` **`12/12` PASS**; Vitest **68/68 files, `807/807` tests PASS**; **9/9** Go PASS; `tweets.posted_ts IS NULL = 0`; `17,569` tweet `chunk_meta` (`0` NULL `date_ts`); `0` paused runs; W78 RT stub ingestion guard (`runs.go`) + reconcile apply shipped. **CLOSED (2026-12-18):** Brave unpacked extension (`C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\dist`) reloaded via CDP and verified **`ENABLED` with zero manifest or runtime errors**.
- **D-128 Cloud X Bookmarks (CLOSED & LIVE-PROVEN 2026-12-18):** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) extracted via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged) & configured on `BharatOk/tweet-intelligence`; live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**); Loop 19 verifies live local `sync-cloud`, Vision, and MCP retrieval.
