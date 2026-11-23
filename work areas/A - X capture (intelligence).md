# Work Area A - X source, identity & capture fidelity (Project Intelligence)

Owning file for Area A's durable record. Root: `project intelligence.md` (global registers, index).
Sibling: `work areas/A - X capture (notes).md` (state and next actions).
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

- D-069 [no-silent-affordance-skip] (A/B) 2026-11-19, direct user directive. **During any X run, deterministically and high-confidence proactively detect when the content script scrolls past a "Show more" link, a "Show this thread" link, or an article without opening/capturing it — he does not want ANY silent failures.** Verbatim: "the subagent must find some kind of a deterministic high-confidence way to proactively detect that during the X run, if whenever any 'show more' link or 'show this thread' link or any article was scroll past by the content script or not opened or captured by the content script because I do not want any silent failures. and I don't know what is the way to do that but it's your job and sub agent's job to figure all that out." The mechanism is the agent's/sub-agent's job; it must be deterministic and proven (not a guess/flag/count). Added ON TOP of the D-067 1000-item soak — the soak child builds and runs the detector in parallel and must NOT stop the 1000-item run to build it. Related: "do not stop the thousand run sub agent — talk to it instead" (steer the running child, do not cancel it). **Littlebird goal-clarification 2026-11-19: (a) fault-injection + cursor-resume evidence COMPLEMENTS the 1000-item target, never replaces it — inject only REAL failure classes (watchdog kill mid-batch, exception after partial bundle, browser/extension restart, paused overnight), never synthetic DOM mutation; log it as gathered IN ADDITION TO volume. (b) The 8 older `x.com/notifications` posts (all 404 in the archive) are NOT a D-069 silent skip - silent skip requires reachable content in an ACTIVE run's `/i/timeline` traversal. One targeted permalink check, then an explicit marked gap. Detail in `work areas\A - X capture (notes).md`.**

- D-072 [disable-dedup-scroll-older] (A) 2026-11-19, **direct user directive, temporary for the 1000-item X soak. PARTIALLY SUPERSEDED 2026-11-21 by D-072a - the mechanism recorded here removes the overlap STOP but does not fix the run's budget allocation.** Verbatim: "you would have to temporarily disable this built-in DDU mechanism, of course, and no more waiting for new posts just let the content script run normally and let it keep scrolling to older posts. If everything's clear, please go ahead." **Rule: for the 1000-item soak, disable the built-in dedup/overlap stop so the content script keeps scrolling into OLDER followed-feed posts; no cooldown and no waiting for new posts at the top.** This SUPERSEDES the earlier deep-backfill rejection in D-071/A§8d, which stood only because it looked like it needed a forbidden protected-file patch (— the user has now explicitly authorized disabling dedup, so find a runtime/reversible method first; protected `x.ts`/`worker.ts` still must not be patched unless genuinely unavoidable and counsel-cleared >9.4). Invariants unchanged: 1000 STANDS, genuinely-new uncaptured ids only (DB upsert keyed on tweet_id means re-scanning an existing id cannot inflate count), no fabricated/reclassified rows, no second writer, SAME child/browser, `x.com/home` untouched, D-069 observer stays live. Counsel mandatory before choosing the method. **Method proved 2026-11-19 (ord 37):** the soak child's CDP `Fetch.enable` interception fulfils `/v1/x/checkpoints` with empty `checkpoints` - 167 examined / 35 new, items 1376→1405; no protected patch, restart or second writer. **Superseded in effect by D-072a: this removes the stop, not the budget defect.**

- D-072a [x-capture-budget-defect] (A) 2026-11-21, **root cause established; fix designed, NOT implemented.** D-072's empty-checkpoint method removes the overlap stop, but the run still spends its whole `maxPostsPerRun` budget on already-captured cards: `extension/src/content/x.ts` adds every card to `seenTweetIds` and increments `totalCollected` (~L1246-1248), then breaks at the cap (~L1307) long before reaching uncaptured backlog. Evidence: `run_20261121_054351_ae0771` was a flat run (no saves; archive count unchanged) - it re-walked already-stored posts and the committed cursor never advanced. Compounding: `/v1/x/checkpoints` defaults to 100 rows and filters `content_state='complete'`, so captured-but-incomplete rows are invisible to the overlap check and re-processed each run. **Durable fix direction (needs the user's go-ahead before a soak restart, because it is a capture-file change):** already-captured = cheap skip that does NOT count toward the cap; count only genuinely-new ids; seed the full captured id set rather than the 100-row checkpoint default; re-base the exhaustion detector on `sourceEndObserved` + `saved=0` instead of `hitOverlap`. Progress evidence is `items_saved > 0` only. Full detail: `work areas\A - X capture (notes).md`.

- D-096 [feed-not-exhaustible] (A) 2026-11-21, direct user clarification. Feed exhaustion is effectively impossible: as the content script scrolls, older tweets from followed accounts keep reappearing (tens of thousands over ~3 months). Do not let 'exhaustion' block capture; resume deep-scroll toward ~3,000 items. Stop-at-last-captured must be disabled during build (D-072). D-072a exhaustion detector must be `sourceEndObserved + saved==0`, never naive feed-end. Detail: `work areas\A - X capture (notes).md`.

- D-097 [progress-stall-liveness] (A/C) 2026-11-23, diagnosed+fixed+live-verified. A live X collector that is ALIVE skip-scrolling the already-captured backlog (D-072a cheap skips, ~2104 IDs) produces no batch commits, so Core watchdog `records_processed` stayed 0 and paused the run at 180s (`X_COLLECTOR_PROGRESS_STALLED`) then finalized it failed on restart. Stale/hung-tab hypothesis disproven (fresh tab also stalled); await-locus and empty-timeline fixes were necessary but insufficient. Fix = 3 coordinated parts: content sends `X_CHECKPOINT_UPDATE` liveness on skip-scroll iterations; worker `persistXNetwork(force)` makes fresh `last_seen` mean real content liveness (no more unconditional 15s spam); scheduler.py treats fresh last_seen (<=90s) as liveness. Live proof: run `run_20261123_063149_11a5a7` stayed running ~10 min past 180s with fresh heartbeat and 0 errors — freeze/watchdog class fixed. Caveat: no new captures committed in the window (collector still traversing captured backlog; not a capture-binding bug — 11/11 visible tweets were captured), so end-to-end capture proof still needs a longer unattended run. Changed files: x.ts, x.test.ts, worker.ts, scheduler.py, test_x_progress_stall.py. Detail: `work areas\A - X capture (notes).md` §11.

