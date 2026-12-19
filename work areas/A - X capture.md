# Work Area A - X capture

> **Live Status (2026-12-19 - Wave 101B (`D-134`/`D-135`/`D-136`) @ `89aedad1` · Loop 28: `6.8/10` (code `8.4`) · 0 P0 - 1 P1 - 5 P2 - 2 P3 -> Audit Loop 29 Ready):**
> - **Wave 101A (`D-134`) closures:** repo purged to `255` tracked files; Go `9/9` PASS (`go vet` 0); Vitest `40/40` files (`318/318`); Python `32/32`.
> - **Known gap:** upstream X cloud collector returns `HTTP 403` on 33/33 handles -> `degraded_partial` / `degraded_all_failed`. `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; DPAPI on `app_bound_encrypted_key` fails, so a refresh needs a signed-in browser session (blocked, Mega-Wave 102).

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
- Only verified sources are trusted; data from unknown senders is rejected before storage. Capture trust starts here.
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

## 9. Do not revisit
<!-- WAVE72_AREA_A_DNR_START -->
- **Brave extension polling for X Bookmarks (`D-128` override, 2026-12-18).** Hard no — explicitly REJECTED by Bharat (*"I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job"*). Use 100% remote GitHub Actions cloud worker (`X_AUTH_TOKEN` + `X_CT0` Secrets, `curl_cffi` Chrome TLS/HTTP2) + optional Phase-2 static-IP remote VM fallback (`context/X_BOOKMARKS_INITIAL_PLAN.md` v1.2).
<!-- WAVE72_AREA_A_DNR_END -->

- **Same-tab navigation of the timeline.** Hard no - it destroyed the source document.
- **Partial stored as complete / preview accepted as article.** Hard no.
- **Selector- or class-based expansion detection.** Hard no.
- **Widening capture scope to the home feed without his word.** Not now - a scope decision, not a defect.
- **Replaying verified prefixes to fix a narrow issue.** Hard no (D-020).
- **Removing canonical identity checks to reduce requests.** Hard no - it trades completeness for speed.

## 11. Open loops / tasks / jobs
<!-- WAVE72_AREA_A_BOOKMARKS_START -->
- **100% Cloud X Bookmarks Sync (`D-128`, LIVE-PROVEN 2026-12-18 — `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.2; Brave Extension Polling REJECTED):** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) configured on `BharatOk/tweet-intelligence` via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged); live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**) → writes `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1` (non-destructively preserved past watchlist pruning) + full media/Vision (`D-114`)/FTS5/vectors.
<!-- WAVE72_AREA_A_BOOKMARKS_END -->

- **Detail-tab navigation and quoted-thread assembly under load.** Known: the mechanisms exist and pass focused tests. Unknown: whether they hold across a long real run with virtualization and bfcache. Next action: one long real-feed run with per-item completeness assertions; failures go to the ledger, not into a rewrite.
- **Home-feed scope.** Known: 4 of 4 visible home-feed posts were absent; the collector reads notifications. Unknown: whether he wants home-feed coverage. Next action: ask only when he raises it or when the product gate is otherwise clear; do not widen capture unasked.
- **Minimized-window rendering gates.** Known: not yet exercised. Unknown: whether rendering settles while minimized. Next action: exercise when a run is already minimized; never minimize his window for a test without his word.
- **Journal as the single capture truth.** Wired for stop truth and saved counts; resume/continuation still reads the checkpoint object (shared with Area B, OF-106/OF-121).

## 7. Open loops / gaps (all owners - nothing dropped in compaction)

Still open - main/capture area:
1. **Budget-allocation fix (§3)** - designed, counseled; build-mode re-anchor implemented (§18.7) but LIVE proof of saving before the effort bound was missing at implementation time - §19 later delivered real saves (2104->2107). Formal soak restart remains USER-GATED. -> main; detail: reliability §18.
2. **D-069 detector proof on a real run** - cannot be shown while no soak runs. -> main; detail: reliability §12b; residual R2 owner: capture/observer live verification.
3. **Home-feed scope** and **minimized-window permission** - user's calls (Area B). -> main; detail: soak §14 open loop 4.
4. **Notifications-ON account list** - needed ONLY if a deliberate X block is ever proven (D-106a); not collected; do NOT assume from captured-ID set. Currently NOT triggered (§15). -> main §12d; detail: reliability §12d.
5. **707 historical unresolved ledger rows** need a narrow resolve-contract decision -> owner MAIN (D-104/OF-195). -> main; detail: reliability §20.
6. **NO_MATCHING_LANGUAGE two recurring videos** - data-availability -> owner YouTube/B area, not X. -> main; detail: reliability §20.
7. **X_DISPATCH_INITIAL_SEND_FAILED recovery hardening** - optional, NOT a blocker -> owner MAIN/X. -> main; detail: reliability §21.
8. **Pre-existing `network.test.ts:153` failure** ("pause retains the document.", reproduces in isolation) -> owner MAIN. -> main; detail: reliability §18.7.
9. **D-069/D-103 miss-observer residuals** R1 (LOW, stale `misses[]` test-only), R2 (MEDIUM, no natural live miss observed; owner capture/observer live verification), R3 (LOW, per-skip visibility) -> live untouched.
10. **Hidden tabs do not paginate** - X only paginates in the visible/focused tab (`document.visibilityState`); exact interaction with the two past runs that reported scrollY->272k remains unconfirmed. -> main; detail: soak §14 open loops 6/8.

Still open - read-only investigations (full statements in detail files):
- Profile pagination stopped ~scrollHeight 13.6k after 53/1,791 posts (sustained reach unverified); search pagination stopped ~41 results in one window (multi-window stream unverified); capture mechanics on profile/search posts NOT exercised (IDs only); browser tab `61434EEA...` reloaded to `/home` (deep scroll reset). -> soak §14 open loops 2,3,5,7.
- Raw `x_live_activity` snapshots live in extension chrome.storage.local (no Core endpoint, 404) - needed to confirm seed=184; collector feed region at 07:30 not recoverable; whether `getXCapturedIds()` returned 2104 or fell back to 100 needs Core logs; no per-add-reason telemetry. -> reliability §16.7.
- 503 `STORAGE_BUSY`: exact transaction holding the lock during the 12-min window unpinpointed (needs live instrumentation); `detected_x_handle=null` worker overwrite bug untested; captured-ID fallback=100 risk (wasted budget, not silent misses); D-072a not exercised end-to-end. -> reliability §12b.
- `skipRegionKind` reflects LAST settled-bottom pass, not aggregate; live seed-completeness caveat (empty/100-fallback seed => "captured" message not emitted); 1734/1806 seen-add deferral = future hardening only. -> reliability §18.7 / §18.6.
- Bounded-retry live behavior: 3-retry exhaustion `X_SOURCE_UNAVAILABLE` NOT EXERCISED in live runs (unit-only 88/88); full `location.reload()` still belongs to worker watchdog/resume; ceiling "already-captured backlog" label path live-unverified. -> reliability §12c / soak §17.
- Scheduled-X normal-window fallback (G3) AV-B live-verify NOT RUN; main-tab load-timeout class cause open (tab-load slowness vs stale Profile 5). -> reliability §10.
- Progress-stall regression test NOT RUN (pytest/pytz unavailable in subagent env) - main to run under the current harness. -> reliability §11.

Do-not-revisit / gated (superseded decisions): A1 "no committed save for N min" watchdog detector ADVERSARIALLY REJECTED by main - fresh `last_seen` is the legitimate skip-scroll heartbeat (commit 076662d); do NOT re-implement (reliability §13). Do NOT use own-profile scraping / date-scoped search as the NORMAL collector source - D-106a backfill-only and gated OFF (§15). Do NOT touch `writeSkipLiveStage` (§18.7). No item-zero reset (D-097). D-107: keep actively driving from the committed cursor; do not narrate a yield dip as a limit; do not wait for scheduled runs.
