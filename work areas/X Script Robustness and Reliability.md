# Work Area: X Script Robustness and Reliability

Owning file for the X capture script/observer robustness contract. Created 2026-11-21 from direct user directive. 
Related: `work areas\A - X capture (notes).md` (capture fidelity/soak state), `work areas\A - X capture (intelligence).md`, `work areas\B - run lifecycle (notes).md`, `docs/X-SOAK-STATE.json`, `docs/X-SOAK-JOURNAL.jsonl`.

## 0. D-101 — deterministic miss observer + pause/fix/resume (2026-11-22, VERBATIM, PERMANENT)

**User verbatim:** "Just a little clarification about the XCapture miss. It has to be made sure deterministically that the observer (and delegate it to a sub-agent, a hy4 flash sub-agent). Don't do it yourself. You need to orchestrate sub-agent agents through the whole length of this project. So you and the sub-agents should figure out a deterministic way where the script keeps running, and the observer somehow keeps observing it, but in a deterministic way, where every time a truncated post expansion fails or every time a thread expansion fails, or every time a Xarticle expansion fails any weird thing, any kind of miss from my x timeline, you know, you and the subagent are notified, so the fix can be done into the script before the fix is applied and the script resumes from the same place. Do you understand now. please save all that i'm saying here permanently into the context document, so you never forget it"

**Meaning (durable):**
- The observer must be **deterministic**: every miss class — truncated post expansion (`Show more`/`...`), `Show this thread`, X article expansion, **and any weird/unclassified miss from his followed timeline** — must notify main + subagent without exception. No silent skips (ties to D-069).
- The X script **keeps running** while the observer watches; on a miss → **pause (not stop)**, notify, let a subagent write the fix into the script, **then resume from the exact same item/scroll cursor**. Never restart from item zero.
- **Orchestration rule (strengthens D-100):** use subagents (Hy4 flash) for this work — main must NOT implement the observer itself; main owns orchestration/integration/verification.
- These are goal mechanics, not user-decision blockers (D-098). Never pause the goal over them.

## 0c. D-103 — X script must be deterministic about NOT MISSING ITEMS (2026-11-23, VERBATIM intent, PERMANENT)

**User:** "our X script aside from being durable and long standing, should also be as deterministic as possible into not accidentally missing any X items at all because if it does it would be a silent failure and nobody would know about it here. This is what I am worried about."

**Standard:** beyond durability (D-102) and miss-notification (D-101), the X script must be **deterministic about completeness** — it must never silently drop an X item. Any item that cannot be captured/verified must produce a detectable, surfaced signal (never a quiet skip). This applies to `extension/src/content/*` and the capture/ingest path. Combined with D-101/D-102: durable selectors + every miss surfaced + no item silently lost.

## 0b-open (2026-11-23) — D-102 implementation status + residual gaps (live sweep)

**Directive (verbatim, prompt 6716):** "using a sub-agent actually do a deep investigation with the current X timeline DOM, and compare that with our content script and standards to see all the gaps that can be uncovered... how many gaps can be fixed." Also prompt 6216: X script must become "permanently durable for years to come."

**Status:** standard saved (§0b); deep DOM-investigation subagent ran (`ses_df96a33feffeuknQ0jZALpEn2x`). FIXED + committed `43ded77`: ARIA fallbacks for account detection (`selectors.ts`, `x.ts`), Show-more `data-testid` (`extract.ts`), metric `aria-label` (`extract.ts`), plus D-103 no-silent-miss surfacing. Verified present in code 2026-11-23.

**LOOPS STATUS:**
1. **CLOSED 2026-11-23 (subagent `ses_df8db8840ffeuAla3sdnWKhgX0`) — D-102 residual article-selector volatility + dead selectors.** Both residual gaps fixed:
   - **Block-type detection (`articles.ts`)** rewritten to be semantic/ARIA-first per D-102 ranking: (1) semantic tags `p/h1/h2/h3/blockquote`; (2) ARIA `role="heading"` + `aria-level` (1/2/3, default h2), `role="blockquote"`, `role="listitem"` / `<li>` / `<ol>/<ul>/[role=list]` ancestor (ordered = `<ol>` ancestor); (3) X's volatile `longform-*` CSS classes demoted to LAST-RESORT fallback only, with explicit D-102 comments, and can no longer override a stable signal. Fallback candidate query expanded with `li`, `[role="heading"]`, `[role="blockquote"]`, `[role="listitem"]` so ARIA blocks still parse when `data-block` is absent. `li` detection is no longer class-only.
   - **Dead selectors (`selectors.ts`)** removed: `notification`, `threadLink`, `userAvatar`, `quoteTweet`, `metrics.bookmark` — all verified unused (`grep SELECTORS.<key>` across `extension/src` + tests; no computed `SELECTORS[...]` access; the only `SELECTORS.notification` hit is a self-contained local literal in `scripts/debug_find_notif.py`). A D-102 header comment records that the live equivalents of `notification`/`quoteTweet` survive as inline literals in `x.ts`/`extract.ts` (production must edit there) and that `threadLink`/`userAvatar`/`metrics.bookmark` have no live production usage. Survivors verified by grep: `tweet, tweetText, showMore, articleCard, articlePreview, articleRoot, articleTitle, articleBody, userName, accountSwitcher, profileLink, postsHeading, timestamp, media, metrics.like/reply/retweet, challenge` — none deleted.
   - **Evidence (2026-11-23):** 6 new tests in `articles.test.ts` (semantic headings; ARIA heading/blockquote; role/listitem + `<ol>`-parent ordered; volatile classes fallback-only and cannot override stable signals; div-only class fallback for ordered li; ARIA-only fallback query) — `npx vitest run --config config/vite.config.ts extension/src/content/articles.test.ts extension/src/content/extract.test.ts` → **42/42 passed** (28 articles + 14 extract). Full content suite → 160/161 passed; the 1 failure is a pre-existing, unrelated `network.test.ts` pause-timing test (reproduces in isolation; network.ts imports only `assertSafeTarget`, untouched). `npx tsc -p config/tsconfig.json` → clean. `npm run build --prefix config` → success, `assert-content-scripts.mjs` verified 2 manifest content scripts are standalone classic JS with no imports/exports; bundle contains `aria-level`/`role="listitem"`/`longform-*` signals; only `dist/content_x.js` hash differed from `extension/` → synced to `extension/content_x.js` (worker.js/manifest/x_page_errors hashes identical).
2. **STILL OPEN — Live Article-page DOM not inspected** — no `x.com/.../articles/...` page was available, so real-Article markup durability is unverified against a live page. Fixture-based verification used `tests/fixtures/x-article-canonical.html` (real captured DOM: semantic `h2`/`li`/`blockquote` carrying the `longform-*` classes, `<ol>`/`<ul>` parents). This is the ONLY remaining gap for this work item; needs a real Article page when one is available. Reason it cannot be closed here: task scope forbids touching browser/X capture runs; no live Article page was provided.
3. **D-103 residual (separate, non-durability)** — `knownCheckpointSet` cheap-skip can't be Core-verified from content; intentional dedup skips emit no visibility signal; `.catch(()=>{})` on diagnostics/checkpoint sends. Ranked LOW/MEDIUM by audit; not item loss.
4. **CLOSED 2026-11-23 (final D-102 article-selector gaps, code-aware Beam sweep) — preview text + candidate selection.** Gap 1: `articles.ts` preview description now uses `findPreviewDescription()` — stable `data-testid` → ARIA → semantic `dir="auto"`+line-clamp → volatile `.article-preview-desc` LAST (commented). Gap 2: `[data-block="true"]` kept as documented PRIMARY, but the semantic/ARIA candidate query (`p/h1/h2/h3/blockquote/li` + roles) is now ALWAYS unioned in (node-deduped, doc-ordered), so a marker-less new block type is never silently dropped; `detectBlockType` untouched. Gap 3 (`extract.ts:29` show-more text) REVIEWED, ACCEPTABLE — unchanged. Evidence: 4 new tests → `articles.test.ts` **32/32 PASS**, `tsc` clean, `npm run build --prefix config` success + content-script assertion, `dist/content_x.js` synced to `extension/`. Full content suite 167/168 — only the pre-existing unrelated `network.test.ts:153` pause-timing failure (reproduces in isolation). Detail in `work areas\G - protocol (notes).md` "Code-level gaps".

## 0b. D-102 — Content-script durability standard (2026-11-23, VERBATIM intent, PERMANENT)

**User:** "The content script should be carefully thought about and created in a way that it detects, it intelligently detects from elements that are least prone to breakage and 2nd, least prone to future X code changes. So we want the content script to work perfectly ... potentially for years to come."

**Standing standard for this project (apply to every content-script change and review):**
1. **Selector/detection resilience is a first-class requirement**, not an afterthought. Prefer elements and signals **least prone to breakage** and **least prone to future X code changes**.
   - Rank detection sources by stability: semantic/stable attributes (e.g. `data-testid`, ARIA roles, canonical link structure, tweet-id in permalink URLs) > textual content > positional/DOM-depth/order assumptions > transient CSS classes.
   - Prefer multiple independent fallback signals for any critical detection; degrade gracefully rather than hard-fail when one selector changes.
   - Avoid depending on X's volatile generated class names, deep DOM nesting, or exact element order.
2. **Built to last years**: every new selector/detection path must be judged by "will this still work after X changes its markup?" — choose the option that survives the most future change.
3. **Enforce via review + tests**: this standard applies to `extension/src/content/*` (x.ts, extract.ts, selectors.ts, threads.ts, articles.ts, network.ts) and its tests. Any gap found against it is legitimate work.
4. **Deep DOM investigation is sanctioned**: compare the live X timeline DOM against the script and this standard; fix every gap that can be fixed safely.

## 1. Standing directives & user standards (durable, verbatim-sourced 2026-11-21)

**D-097 [x-script-robustness] (A/B, direct user directive, 2026-11-21).** This is a separate work area from soak-driving/cycle management.

1. **No auto-waking driver.** "The x observer's job is not to set a driver that waits for new tweets to appear. Kill the auto-waking driver. that is not needed." The Windows Task Scheduler job `Tweet Intelligence Soak Driver` is **Disabled** (verified 2026-11-21). No T3/scheduled wake carrier should auto-wake a dead or observational X soak thread. Do not re-enable it.
2. **Observer job = constant observation, not waiting.** "When it comes to the X observer, its whole job is that the content script should keep scrolling down and the X Script observation worker keeps observing constantly and notices any weird issues or post expansion misses anytime they appear so you can fix them. Multiple of them could appear over the course of the Thousand X items..." The observer proactively and deterministically detects capture misses/issues during scrolling; it does not wait for new tweets.
3. **Volume target while project is being made: 3000 past items.** "when it comes to X I actually want 3000 items stored from the past into the database. Tweet exhaustion is not a problem because the content script should keep scrolling down and keep saving tweets from the past..." Current baseline is ~1497 X items / committed cursor `2123965280447594699` (live 2026-11-21). Target for this work area is **3000 total X items stored from the past** (not 2323/1000-new-soak framing while this directive is active). Progress evidence remains `items_saved > 0` + `/v1/status` `sources.x.items_count` and `/v1/x/checkpoints` advance.
4. **Disable stop-at-last-saved during project build.** "and while the project is being made and not complete, the mechanism that stops the script when it encounters the last saved X item, that mechanism needs to be disabled for the time that the project is being made..." This extends/supersedes the temporary D-072 framing for the build phase: no-stop-at-last-captured while building; script keeps scrolling older. Re-enable only when project is complete and user wants normal incremental behavior.
5. **Deterministic miss notification.** "the observer constantly and proactively observes the script using some kind of a way that deterministically 'notifies it and thus, you every time any post expansion"show more", or "...", thread expansion"show this thread or article expansion miss happens." Notification must be deterministic/high-confidence and actionable (item id/url, affordance type, scroll position/context, run id). No silent failures (reinforces D-069).
6. **Pause, not stop, on weird issue; resume from last position.** "Whenever a weird issue happens the worker should pause the X script, it should not stop it. Once that issue is fixed the X script should then continue and start working from the last item and the last scroll place from timeline that it's left off from. Script should not start from the start." Pause preserves run state/checkpoint/scroll cursor/seen IDs; fix then resume same run/context. Zero item-zero restart.

## 2. What "Done" looks like to him

- No auto-waking soak driver exists/runs. No stale wake system contacts dead threads.
- X content script can scroll deep into older timeline and store up to **3000 past X items** while project is being built, without stopping at last already-saved item.
- An observer worker continuously watches capture and deterministically reports any missed `Show more`/`...`, `Show this thread`, or article expansion/open capture miss, with enough evidence to fix.
- On any weird issue, capture **pauses** (state retained), issue is fixed, capture resumes from last item/scroll place - never from start.
- Evidence is live: item count/checkpoints advance, pause/resume proof shows same logical position, miss notifications are recorded with ids and outcomes.

## 3. Current state (2026-11-21)

- **Auto-wake driver:** `Tweet Intelligence Soak Driver` Scheduled Task = **Disabled** (verified). `scripts/soak_driver.py` exists but task disabled; do not re-enable. T3 X-SOAK-WATCHDOG was previously disabled per docs; verify no other scheduled carrier before declaring clean.
- **Soak threads:** both dead (`70170a13...`, `mcp:14d36f89...`); never contact.
- **Live X:** `/v1/status` at 2026-11-21 showed `x_items=1497`, `active_run=null`, `status=error`, max checkpoint `2123965280447594699`, disk ~26.9GB free after restart. No active capture.
- **Known capture defect:** D-072a - fresh run spends `maxPostsPerRun` budget re-reading already-captured cards because seen/captured sets are empty/default-limited; overlap stop removed by D-072 method but budget allocation still broken. Fix direction designed, not live-proven. Must be solved for 3000-item deep scroll.
- **D-069:** detector design exists in notes; live proof on real run still needed.
- **Main-tab load timeout:** prior 60s budget caused ~61s failures; raised to 180s in `extension/src/worker.ts` (`223d7e7` committed/pushed) but extension reload/live proof still needed.

## 4. Problem landscape

- **D-072a budget allocation (open, blocking deep capture).** Already-captured cards consume cap; run never reaches uncaptured older backlog. Need cheap-skip for already-captured IDs, count only genuinely-new IDs toward cap, seed full captured-id set (or equivalent durable set), re-base exhaustion on `sourceEndObserved + saved==0`.
- **Stop-at-last-saved mechanism (open, must be disabled during build).** D-072 disabled overlap-stop via empty checkpoints in soak method; D-097 requires this disabled while project being made for 3000 past items. Implementation must be robust and reversible, not a fragile manual interception.
- **Pause/resume from exact scroll/item (open).** Worker currently has checkpoints/cursor; pause-on-weird-issue and resume-from-last-scroll-place needs explicit state contract (run id, last processed item id, scroll/timeline cursor, seen IDs, pending detail tab state). Must not restart from item zero.
- **Deterministic miss notification channel (open).** Need a deterministic signal from content script to observer/main (storage/event/log/endpoint) for missed affordances and weird issues. D-069 covers detection concept; D-097 requires deterministic notification and pause/fix/resume workflow.
- **Observer ownership (open).** No auto-wake driver; observation should run as part of active capture session/worker with explicit lifecycle, not a scheduled "wait for new tweets" driver.

## 5. Solutions / implementation direction

- **[DESIGNED, NOT LIVE-PROVEN] D-072a fix in extension/content capture:** cheap-skip already-captured ids; only new ids count toward cap; seed full captured ids via `/v1/x/captured-ids` (Core endpoint added, live after restart) with checkpoint fallback; exhaustion only when `sourceEndObserved && saved==0`. Unit/build verified; needs extension reload + real run proof.
- **[IMPLEMENTED, NEEDS LIVE PROOF] Main-tab 180s budget:** `extension/src/worker.ts` load timeout 60s->180s.
- **[NEEDED] Pause/resume contract:** add explicit pause state in run/checkpoint (reason, last_tweet_id, scroll token/cursor, seen ids snapshot, detail-tab state), worker halts scroll/collection loop but keeps run resumable; resume endpoint/control continues same run. Avoid item-zero restart.
- **[NEEDED] Deterministic miss event log:** emit structured event on missed show-more/thread/article expansion or weird issue; persist to run journal/outbox/Core endpoint for observer consumption; include evidence fields and dedupe key.
- **[NEEDED] Build-mode no-stop-at-last-saved switch:** explicit config/flag for project-build deep backfill (disable stop-at-last-saved), default off after project complete. Must be visible in status/docs.

## 6. Decisions / tradeoffs

- **Auto-wake driver disabled, not replaced by equivalent hidden wake loop.** User explicitly killed it. Any future automation must be intentional, visible, and not "wait for new tweets".
- **Pause != stop.** Stop/fail loses position; pause retains resumable state. This is a contract change, may require worker/content-script protocol work.
- **3000 past items target during build** supersedes prior 1000-new-soak target for this work area while project incomplete; do not treat 2323 as completion.
- **No dead-thread contact.** `70170a13...` and `mcp:14d36f89...` remain off-limits.

## 7. Open loops / next actions

1. **Prove/fix D-072a live** on a real deep-scroll run after extension reload; confirm saved>0 and checkpoint/items advance into uncaptured older backlog.
2. **Implement pause-on-weird-issue + resume-from-last-position** protocol; add deterministic event/notification path; test with injected/found miss cases.
3. **Disable stop-at-last-saved during build** via explicit build-mode flag/config and verify it does not regress normal incremental mode when turned off.
4. **Run broad live verification** across X capture, observer events, pause/resume, YouTube, LLM queue, MCP/retrieval until no gaps remain.
5. **Update docs/registers** as each item becomes proven; remove stale soak-cycle language.

## 8. Evidence log
- 2026-11-23 FINAL D-102 article-selector gaps CLOSED (this subagent): `articles.ts` stable-first preview lookup + always-on semantic candidate union; 4 new tests → articles.test.ts 32/32 PASS, tsc clean, build success + content-script assertion, dist/content_x.js synced (SHA256 96227131…BDDD). Gap 3 (extract show-more text) reviewed-acceptable. Full content suite 167/168, sole failure is pre-existing unrelated network.test.ts:153. Full detail in §0b item 4 and `work areas\G - protocol (notes).md` "Code-level gaps".
- 2026-11-23 D-102 residual gaps CLOSED (subagent `ses_df8db8840ffeuAla3sdnWKhgX0`): `articles.ts` semantic/ARIA-first block detection with volatile classes demoted to last-resort; 5 dead keys removed from `selectors.ts`; 6 new tests; 42/42 targeted tests pass, tsc clean, build + content-script import assertion pass, only `content_x.js` hash differed and was synced to `extension/`. Full detail in §0b "LOOPS STATUS" item 1. Only remaining gap: live Article-page DOM inspection (item 2).
- 2026-11-23 transcript reconciliation (unverified by this doc pass): x_items 2104, `run_20261123_014743_3cc63e` paused `X_COLLECTOR_PROGRESS_STALLED` saved=164/upd 13, no durable final result written by frozen content; `43ded77` finalization fix in dist not live-reloaded/verified. D-102/D-103 standards saved; DOM audit + finalization committed; target remains 3000 past X items.


- 2026-11-21: User directive recorded (this file created). `Tweet Intelligence Soak Driver` task verified `Disabled`. Dead soak threads confirmed dead; never contact.
- 2026-11-21: D-072a code/build verified locally (extension tests/build/tsc pass; Core `/v1/x/captured-ids` live after restart) but no live run proof yet.
- 2026-11-21: Main-tab load timeout raised 60s->180s (`extension/src/worker.ts`, commit `223d7e7` pushed) but extension reload/live proof pending.
- 2026-11-22T00:59Z D-097 controlled live proof (Brave, existing profile, browser-use CLI attach verified; no reload/kill/concurrency): on active build-mode run `run_20261122_052809_34ca9b` (manual, 00:28:09-05:00) injected deterministic `X_CAPTURE_MISS` via extension messaging (`code=X_SHOW_MORE_MISSED`, item `2120592471969128460`, scroll_y `215787`, pause=true). Core recorded error (`recorded=true, duplicate=false`, run.errors includes X_SHOW_MORE_MISSED timestamp 05:52:50.840055Z). Run moved `running -> paused` with `collector_pause.since=2026-11-22T05:58:05.505573+00:00`; content-script checkpoint preserved same logical position (`last_item_id=2120591417735078091`, `after_tweet_id=2120592471969128460`, `saved_count=139`; scroll_y observed `216587` before pause, `10` after pause - scroll value drift noted, position anchors preserved). After explicit resume (`/v1/runs/{id}/resume` + content-script unpause), run returned `running` and advanced: `saved 139->142, upd 19, total 158->161`, X items `1622->1625` by 00:59:01 ET. Remaining for full D-097 closure: natural/unprompted miss observation during deep scroll, confirm scroll_y restoration semantics on resume, and continued advancement toward 3000.
- 2026-11-23 D-097 false-source-end BLOCKER fixed by subagent `ses_df8c2c4fbfferric06diBgVItV` (details in §9 below); tests 85/85, tsc clean, build clean, `dist/content_x.js` synced to `extension/content_x.js` (hash `483DBFE1...`).

## 9. D-097 BLOCKER - false source-end inside captured backlog (FIXED 2026-11-23)

**Root cause (definitive evidence: read-only monitor `run_20261123_063149_11a5a7`):** a 27-min deep-scroll run finalized `status=success` with `{saved:0, records_processed:0, timeline_items_examined:0}`, zero errors. In build mode, cheap-skipped captured cards are added to `seenTweetIds`; once the last visible backlog screen is fully seen, `newTweetEls.length===0` routes traversal to the bottom-settled `else` branch, where `settledBottomChecks>=20` unconditionally set `sourceEndObserved=true` even though `totalSaved===0` and every visible card was already captured. With `sourceEndObserved=true`, the D-072a terminal guard was bypassed -> `result.ok=true` -> worker `finishXRun(completed)` -> Core `success`. `x_live_activity.stage` froze at "Reading followed posts" for the whole run because the only liveness writes were `X_CHECKPOINT_UPDATE` scroll-cursor heartbeats. Violates D-096 (followed feed effectively non-exhaustible); 3000-item target unreachable.

**Fix (file: `extension/src/content/x.ts`, all inside `executeTimelineScrape`):**
- L34-43: constants `BACKLOG_SKIP_CEILING=24` (settled checks after the 20-check window, ~29s) and `LIVE_SKIP_STAGE_MIN_INTERVAL_MS=2000`.
- L1271-1272 / L1371: `initialSavedCount` and `initialSeenCount` captured at run start; "newly saved" = `totalSaved - initialSavedCount` (robust for resumed runs with savedCount>0).
- L1403-1430: `backlogSkipChecks` counter + throttled `writeSkipLiveStage()` writing `x_live_activity` = `{run_id, stage:'Skipping already-captured posts', item_id?, seen_count, skipped_count, updated_at}` directly to `chrome.storage.local` (content has `storage` permission per manifest). Additive to, and does not alter, the 3 existing `X_CHECKPOINT_UPDATE` watchdog heartbeats (076662d).
- L1481/1488/1699: `newTweetEls>0` path resets `backlogSkipChecks`, flags cheap skips via `skippedCapturedThisPass`, and writes the skip stage when only captured cards were skipped and 0 new committed.
- L1736-1776: bottom-settled build-mode guard. At `settledBottomChecks>=20`, compute visibleIds and `knownOrSeen` (ID in `knownCheckpointSet` OR `seenTweetIds`); `overlapDominated` = majority. If `overlapDominated && newlySaved===0`: increment `backlogSkipChecks`; past the ceiling -> `totalFailed++` + `reportFailure(... 'already-captured backlog', fatal=true)` + break with `sourceEndObserved=false` (worker maps `ok:false` to `status:'failed'` via `xFinalizationOutcome`). Otherwise keep scrolling. Genuine exhaustion (not overlap-dominated, or new items were saved) still sets `sourceEndObserved=true` and ends cleanly.
- Non-build mode is untouched (still `sourceEndObserved=true` at settled bottom).

**Tests (`extension/src/content/x.test.ts`, new `describe('D-097: no false source-end inside captured backlog')`):** (a) settled bottom + all-captured + 0 saved -> `ok:false`, error matches /already-captured backlog/, no X_BATCH; (b) genuine exhaustion with no overlap + a real save -> clean success; (c) skip-scroll emits `x_live_activity` stage update with seen/skipped counts. Self-review block in the test file header documents infinite-scroll/false-miss/cheap-skip/watchdog/idempotency/min-change angles (confidence 9/10).

**Verification (all green):** `npx vitest run --config config/vite.config.ts extension/src/content/x.test.ts` = 85/85 passed; `npx tsc -p config/tsconfig.json` clean; `npm run build --prefix config` success; `dist/content_x.js` hash differed -> synced to `extension/content_x.js` (`483DBFE19BE8D...`); bundle contains new strings and has 0 import/export statements (standalone classic script assertion passed).

**Remaining gaps (open, NOT closed by this subagent):** (1) live proof that a resumed run past the new ceiling surfaces as a classified failure (not clean success) and that skip-stage appears in `x_live_activity` during a real deep run - needs a browser/capture run, explicitly out of this subagent's scope; (2) live proof that the followed feed actually exposes uncaptured older posts below the captured backlog (D-096 assumes it; if X virtualizes away older posts, the run will now correctly fail instead of falsely succeeding, but still won't reach 3000); (3) the ceiling is intentionally modest (24 checks, ~29s) - tune only with live evidence; (4) monitor-side `/v1/runs/{id}` intermittent 503 and `detected_x_handle=null` remain separate diagnosis-subagent gaps.

