# Work Area A - X capture

> **Live Status (2026-12-19 - Mega-Wave 108 @ `1ed0cd0c` (`BIN_SHA`) / `4c17c153` (`SOURCE_SHA`) · Loop 35 -> Audit Loop 36 Ready):**
> - **Mega-Wave 108 live:** `SOURCE_SHA_108 4c17c153` / `BIN_SHA_108 1ed0cd0c`; Go `9/9`, Vitest `40/40` (`318/318`), Python `36/36`; `270` tracked files; `3,262` tweets + `22/22` bookmarks live (`is_bookmarked=1`); `D-130` browser extension retired (`0 chrome.*` in `dist/`); `D-122` `5/5` clients wired.
> - **Known external gap (P1):** upstream X cloud collector returns `HTTP 403` on 33/33 handles (`degraded_all_failed`). `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; DPAPI on `app_bound_encrypted_key` fails, so cookie refresh requires a signed-in browser session from Bharat.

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

## 2. What "Done" looks like to him & how things are supposed to work

- He picks any post he personally read on X in the last week - a 12,000-character long post, a quote-post wrapping a 34,000-character article, a 40-post thread - and the archive holds the full authored text, ending where the author ended, with the quoted post, the parent and the author intact and identity verified.
- Nothing he could see on X is silently missing from the archive. Silence is the failure; a recorded gap is not.
- A quoted article is either captured whole or marked partial as an explicit, visible state, while the post that quoted it is still captured. He never gets a preview dressed as the full thing.
- "Show this thread" resolves to the actual thread. An article's identity is proven to the article's end, not to the end of a preview block.
- Deleted posts, tombstones, logout walls and account restrictions are recorded honestly as what they are - never converted into a fake capture and never retried forever.
- What he would check: he would not run tests. He would spot-check the three things he read that morning, and he would hunt for the row that looks complete and is not.
- Tolerable: a marked, recorded gap with a reason. Unforgivable: a comfortable lie - a row that says complete while the text stops mid-sentence.

## 3. All user standards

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

## 4. Requirements & constraints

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

## 5. Do not revisit
<!-- WAVE72_AREA_A_DNR_START -->
- **Brave extension polling for X Bookmarks (`D-128` override, 2026-12-18).** Hard no — explicitly REJECTED by Bharat (*"I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job"*). Use 100% remote GitHub Actions cloud worker (`X_AUTH_TOKEN` + `X_CT0` Secrets, `curl_cffi` Chrome TLS/HTTP2) + optional Phase-2 static-IP remote VM fallback (`context/X_BOOKMARKS_INITIAL_PLAN.md` v1.2).
<!-- WAVE72_AREA_A_DNR_END -->

- **Same-tab navigation of the timeline.** Hard no - it destroyed the source document.
- **Partial stored as complete / preview accepted as article.** Hard no.
- **Selector- or class-based expansion detection.** Hard no.
- **Widening capture scope to the home feed without his word.** Not now - a scope decision, not a defect.
- **Replaying verified prefixes to fix a narrow issue.** Hard no (D-020).
- **Removing canonical identity checks to reduce requests.** Hard no - it trades completeness for speed.

## 6. Open loops / tasks / jobs
<!-- WAVE72_AREA_A_BOOKMARKS_START -->
- **100% Cloud X Bookmarks Sync (`D-128`, LIVE-PROVEN 2026-12-18 — `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.2; Brave Extension Polling REJECTED):** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) configured on `BharatOk/tweet-intelligence` via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged); live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**) → writes `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1` (non-destructively preserved past watchlist pruning) + full media/Vision (`D-114`)/FTS5/vectors.
<!-- WAVE72_AREA_A_BOOKMARKS_END -->

- **Detail-tab navigation and quoted-thread assembly under load.** Known: the mechanisms exist and pass focused tests. Unknown: whether they hold across a long real run with virtualization and bfcache. Next action: one long real-feed run with per-item completeness assertions; failures go to the ledger, not into a rewrite.
- **Home-feed scope.** Known: 4 of 4 visible home-feed posts were absent; the collector reads notifications. Unknown: whether he wants home-feed coverage. Next action: ask only when he raises it or when the product gate is otherwise clear; do not widen capture unasked.
- **Minimized-window rendering gates.** Known: not yet exercised. Unknown: whether rendering settles while minimized. Next action: exercise when a run is already minimized; never minimize his window for a test without his word.
- **Journal as the single capture truth.** Wired for stop truth and saved counts; resume/continuation still reads the checkpoint object (shared with Area B, OF-106/OF-121).

## 7. Open loops / gaps (current)

1. **External P1 — X cloud collector `HTTP 403` (`X_AUTH_TOKEN`/`X_CT0` refresh):** Upstream X GraphQL returns `403` on 33/33 handles (`degraded_all_failed`); local browsers encrypt cookies with `v20` app-bound DPAPI, so refresh requires fresh tokens from Bharat's signed-in session.
2. **Home-feed scope:** Collector tracks notifications-ON (`device_follow`) accounts (`D-121`/`D-130`); home-feed widening remains an explicit user scope decision, not a defect.
3. **Minimized-window / long real-run local-capture gates:** Retired as primary path under `D-130` (cloud collector is primary); any legacy local-capture interruption gates remain `NOTRUN` unless re-enabled.
4. **Do-not-revisit:** Never use Brave extension polling for X Bookmarks (`D-128`), never widen to home feed unasked, never store partial previews as complete (`D-025`), and never use own-profile scraping as the normal collector source (`D-106a`).
