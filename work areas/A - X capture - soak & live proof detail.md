# Area A - X capture - soak & live proof detail

Compaction D-093 (2026-11-23): verbatim relocation of soak-history and live-proof sections out of "A - X capture (notes).md". This file is the authority for these facts; the main notes file keeps only pointers plus current-truth verdicts. Section headers and all content below are copied verbatim from the original notes file.

Index: 3 = why the last soak was killed (flat-archive incident, never repeat) | 5 = measured rate reality | 19 = final live proof of source-selection fix 8ebe7c1 (x_items 2104 to 2107) | 17 = live verification of retry fix (retry NOT OBSERVED) | 14 = read-only reachability investigation (uncaptured posts reachable; hidden tabs do not paginate; 7 open loops).

## 3. Why the last soak was killed (the failure class to never repeat)

The child reported "advancing, N new posts detected" every cycle while the archive never moved: active run `run_20261121_054351_ae0771` was flat (no saves, archive count unchanged) — it re-saved already-captured posts, never advanced the cursor, and never reached older uncaptured posts. Diagnosis (counsel, code-grounded in `extension/src/content/x.ts`): a fresh run starts with an empty `seenTweetIds` and an empty `knownCheckpointSet` (D-072 dedup-disable fulfils `/v1/x/checkpoints` with `[]`), so **"already captured" is treated as neither a skip nor a stop** — every card gets a detail fetch and counts toward `maxPostsPerRun` (live 220), so the run's whole budget is spent re-reading the captured region and it never reaches the uncaptured backlog. Counsel confidence 8.7/10; the fix direction (already-captured = cheap skip, count only genuinely-new toward the cap, seed the full captured set rather than the 500-checkpoint cap, re-base the exhaustion detector on `sourceEndObserved` + `saved=0`) is **recorded but NOT implemented** — it is a capture-file change that needs the user's go-ahead to restart a soak.


## 5. Rate reality (measured, so nobody re-derives it wrongly)

Soak started 2026-11-19T06:17Z; 1,497 items, +174 new over ~52 h ≈ **3.6 net-new/hour**, cycles every ~2-3 min. Reaching +826 at that rate ≈ **9.5 days**. His expectation ("a 1000-item scrape should take 1-2 hours") is correct for a script that walks uncaptured posts; the measured rate is the symptom of the budget-allocation defect in §3, not of X's posting rate.


## 19. FINAL LIVE PROOF of source-selection fix 8ebe7c1 (2026-11-23, subagent ses_df88495d7ffeA3LbN1ByS6IE3z) — **PASS: real saves, x_items 2104→2107**

- Run `run_20261123_113112_1e6fbb` (11:31:12→12:02:36Z, 31 min): `status=success`, `{saved:4, failed:0, updated:2, errors:[]}`. **x_items 2104→2107**; checkpoint advanced (new top IDs `2124804165658681651`, `2124799670186918008`). New generation marker `5huxr7`. Isolated `bu-xverify` daemon; one RUN_NOW retry:true from cursor; collector tab visible.
- **Re-anchor confirmed:** started at feed TOP (scroll_y≈3.2k), NOT the old deep resume → saved within ~1 min. Two batches: `{accepted:5,saved:3,updated:2}` + `{accepted:1,saved:1}`. Cheap-skip of captured prefix, no re-save, no 24-check ceiling (effort bound = 30 min). No reload error (retry path still unit-only), no `STORAGE_BUSY`, no stalls (paused_ms=0, last_seen fresh). Truthful: clean `success` WITH real saves, no false 0-save success.
- **Run result (facts only, no blocker framing — D-107):** +3 net new items in ~28 min; after initial top saves no further batches committed in that run. This is THIS run's result, not a cap/exhaustion — the timeline just keeps scrolling deep (D-096). Keep actively driving the next run from the committed cursor; do not narrate a yield dip as a limit, and do not wait for scheduled runs (D-107). D-106a profile-pivot stays gated OFF (no deliberate block proven).
- A scheduled Core X run `run_20261123_120344_ebbb7b` started immediately after (12:03:44Z) and FAILED (30-min timeout, 0 saved) — scheduled runs are for after build, NOT to be waited on in build mode (D-107). It is terminal; ignore it.
- No code changed; no commits; no UI/LLM/D-104 touched.


## 17. LIVE VERIFICATION of retry fix, resumed (2026-11-23, subagent ses_df88495d7ffeA3LbN1ByS6IE3z) — BUILD PASS / RETRY "NOT OBSERVED" / GOAL NOT ADVANCED

- **Verdict:** build/deploy PASS; retry behavior itself INCONCLUSIVE (never triggered — no reload-error page appeared in either run despite scroll ~334k); goal (3000) NOT advanced. "Not observed", not broken. Unit tests (88/88) cover retry-click/resume/exhaustion.
- Setup: extension reloaded, SW target changed, new content generation marker `fqgz5z` live in ISOLATED world (old `16omzcd` gone); collector tab visible/focused at `/i/timeline` throughout.
- **Run A** `run_20261123_082733_ce7a3b` (08:27→08:55Z, 27.7 min): `running` throughout, last_seen 1-2s fresh, paused_ms=0, 0 errors. Stage 'Skipping already-captured posts' seen 224→714, skipped 40→530, scroll_y 15.5k→337k. No reload error (reloadErr=false, retryBtns=0 at every sample). Terminal: **`failed`** `{saved:0, failed:1, records_processed:0}` with `X_CAPTURE_WEIRD_ISSUE` ("stayed inside already-captured backlog after bounded skip-scroll ceiling, refusing clean success") + `MANUAL_RUN_FAILED`. **Loud classified failure, NOT clean 0-save success, no NOT_LOGGED_IN** — source-end fix still holds.
- **Run B** `run_20261123_090017_3f37e4` (started 09:00:17Z, still running at 09:17:44Z): continued_from Run A (cursor chain preserved), same pattern, no reload error passed 272k, x_items 2104→2104 saved 0. Two transient 503 STORAGE_BUSY (expected, §12b). Left running deliberately.
- Criteria: (a)(b) retry-click/survive = NOT EXERCISED; (c) x_items>2104 = NO (last_item_id unchanged `2118763194756010469`); (d) 3-retry exhaustion X_SOURCE_UNAVAILABLE = NOT EXERCISED; (e) D-106a pivot = NOT triggered; no false clean success = PASS.
- **Real blocker remains source selection (§14/§16):** collector sits in captured-dense recent region, hits skip ceiling; uncaptured posts exist deeper/own-profile. This fix cannot advance yield by design. Browser used `bu-retry` daemon (isolated from bu-ui-design); no daemon/Brave kills; only own tabs closed.


## 14. READ-ONLY REACHABILITY INVESTIGATION (2026-11-23, subagent `ses_df89caf7effemew2zKx9V0pdwa`) - **UNCAPTURED OLDER POSTS ARE REACHABLE**

**Verdict (evidence-backed, direct DOM sampling of logged-in @OverTimeBharat session):** the counsel premise that "the followed feed only re-serves the captured region, so 3000 is unreachable" is **NOT supported by direct observation**. Multiple source paths expose a sustained stream of uncaptured posts, including genuinely old ones. Details:

- **Captured set** (`GET /v1/x/captured-ids`, live): 2104 IDs / 2104 unique; 2 test IDs (`test_tw_123`, `test_embed_tweet_9999`); 2102 numeric. By decoded snowflake month: 2026-11 = 1111, 2026-10 = 809, 2026-09 = 148, 2026-06 = 7, 2026-03 = 13, 2026-01/02/04/05/07/08 = 1-6 each, 2021-09 = 2, 2021-11 = 1, 2025-06 = 1. Numeric max `2124704473230561656` = 2026-11-23 03:19Z. So the archive is dense ONLY for ~Sep-Nov 2026; almost everything older is uncaptured.
- **Source path A1 - followed feed, "For you"** (existing visible tab `61434EEA...`, deep scroll to sy 34k, scrollHeight 8.7k→38.5k, NO reload-error page): **122 sampled IDs, 116 uncaptured, 6 captured**. Newest uncaptured `2124767804247379968` (2026-11-23 07:31); older uncaptured included `2120244660123902315` (2026-11-10) and `2118799296917070172` (2026-11-06). Pagination stayed live throughout.
- **Source path A2 - followed feed, "Following" tab** (clicked role=tab "Following", same visible tab, sy→30k, scrollHeight 9.2k→32.7k, no error): **106 sampled, 98 uncaptured, 8 captured** (all uncaptured dated 2026-11-19→23). So even the exact tab the collector uses still contains uncaptured posts at depth.
- **Source path B - own profile `x.com/OverTimeBharat`, Posts tab** (visible tab; profile header says **1,791 posts**): **53 sampled, 53 uncaptured, 0 captured**. Uncaptured range **2020-05-14 → 2026-11-23** (10 from 2021-03, 6 from 2022-05, 5 from 2026-10, etc.). This is a huge, essentially untouched pool (~1,791 posts) that alone can fill the ~896 gap.
- **Source path C - date-scoped search** `x.com/search?q=from%3AOverTimeBharat%20since%3A2026-01-01%20until%3A2026-06-30&src=typed_query&f=live` (Latest tab): **41 sampled, 41 uncaptured, 0 captured**, range **2026-01-01 → 2026-06-24**. Genuinely old posts, reachable and filterable by month window.
- **Mechanical finding (likely cause of earlier 0-yield fresh-tab runs):** X only paginates in the **visible/focused tab**. `document.visibilityState` was `hidden` for the tab I first navigated (fresh `/home` and `/OverTimeBharat` rendered only 4 posts, scrollHeight flat) and `visible` for tab `61434EEA...` (paginated normally on the same URLs). Any collector run must operate the visible tab; a background tab will never scroll into uncaptured posts.
- **Browser left as found:** 7 tabs before and after; only 2 existing tabs were navigated (visible `61434EEA...` and initially-blank `19CA17F706DB4F9CB06FD8DC27F9AFD3`), both restored to original URLs (`https://x.com/home` and `about:blank`); no tabs closed, no captures saved, no detail/Extraction triggered.

**Recommendation to main (if scope permits):** target the **own-profile Posts tab** as primary source for the remaining ~896 (1,791 posts, ~100% uncaptured), with **date-scoped `from:OverTimeBharat since:/until: ... f=live` search** as a deterministic month-window fallback. Keep the followed feed only as supplemental. Do NOT spend more effort on reload-Retry machinery for the followed feed: reachability is proven, the failure is source selection + tab-visibility. Note: the collector currently hardcodes the followed-feed source, so a source-path change needs code work (out of this read-only scope).

**Open loops / gaps found:**
1. Prior soak counters (`seen 221→679`, `skipped 37→495` = ~73% "already captured") conflict with direct sampling (~5-8% captured on followed feed). Counter semantics or run-time captured-seed contents need reconciliation; not resolved here.
2. Profile pagination stopped at scrollHeight ~13.6k after only 53 of 1,791 posts; whether sustained scrolling reaches all 1,791 is unverified (read-only scope).
3. Search pagination likewise stopped at ~41 results in one month window; sustained multi-window stream unverified.
4. Whether the user's OWN posts are in capture scope is a user/Area-B decision ("Home-feed scope" remains his call).
5. Capture mechanics on profile/search posts (detail-record extraction) were NOT exercised - this investigation sampled IDs only, by design.
6. Hidden-tab non-pagination explains fresh-tab 0-yield but the two past runs reported scrollY→272k, so the exact interaction of tab visibility with those runs is still unconfirmed.
7. Browser tab `61434EEA...` was reloaded back to `/home`, so its deep scroll position was reset; content/state otherwise intact.

