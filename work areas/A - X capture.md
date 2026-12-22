# Work Area A - X capture

> **Live Status (2026-12-21 - Loop 3 Stage 3 / ACTIVE_PLAN v4 · Loop 2 Audit @ `6e3c956b`):**
> - **Cloud feed (2026-12-20):** `provider=apify:hyperbach~x-tweet-scraper`, `collector_status=ok`, `handles_polled=34`, `records_total=887` (`24/34` in current rolling feed snapshot; `29/34` total in SQLite `tweets`, `skipped_non_watchlist=0`). **5 quiet handles (`0` tweets in SQLite, `0` errors):** `capiab`, `georgeytishin`, `guslevitate`, `makowskialex_`, `tombeemsays` (no case/normalization bug — all 34 `watchlist` rows lowercase without `@`; mixed-case feed handles normalize cleanly). `cdp-share status` & `:9333/json/version` agree (`running: true`, `pid: 1052`, `rssMB: 7`, `upstream.connected: true`, HTTP `200`).
> - **MANDATORY X Bell Sync & Cookie Self-Heal (`D-121`/`D-130`, NOT optional — LIVE-PROVEN 2026-12-20):** `ENABLE_X_BELL_SYNC=true`; `X_AUTH_TOKEN` (`len=40`), `X_CT0` (`len=160`), and `X_TWID` (`len=23`) refreshed via the shared `cdp-share` relay (`127.0.0.1:9333`, zero Allow prompts, zero direct `DevToolsActivePort` attaches) and piped via stdin to GitHub Secrets. Workflow run **`50579907012`** (`c1427fa`) passed live: `ok: true`, `sync_status: "ok"`, `total_following: 471`, `pages_fetched: 3`, `handles_count: 34` (`added: 0`, `removed: 0`), published to `cloud-x-feed:watchlist.json` (`2026-12-20T04:17:04Z`). Loop 1 shipped `UserByRestId` `account_screen_name` resolution + `404` `queryId` self-heal (`404 != auth expiry`); live DB has `26/26` bookmarks, `3,300` complete tweets (`32` partial), `watchlist=0` unembedded.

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

- **Brave extension polling for X Bookmarks (`D-128` override, 2026-12-18).** Hard no — explicitly REJECTED by Bharat (*"I do not want it to be done through Brave. I want it to be done through the current GitHub worker or some remote machine or remote git job"*). Use 100% remote GitHub Actions cloud worker (`X_AUTH_TOKEN` + `X_CT0` Secrets, `curl_cffi` Chrome TLS/HTTP2) + optional Phase-2 static-IP remote VM fallback (`ACTIVE_PLAN.md`).


- **Same-tab navigation of the timeline.** Hard no - it destroyed the source document.
- **Partial stored as complete / preview accepted as article.** Hard no.
- **Selector- or class-based expansion detection.** Hard no.
- **Widening capture scope to the home feed without his word.** Not now - a scope decision, not a defect.
- **Replaying verified prefixes to fix a narrow issue.** Hard no (D-020).
- **Removing canonical identity checks to reduce requests.** Hard no - it trades completeness for speed.

## 6. Open loops & external gates

1. **MANDATORY X Cookie Self-Heal & Bell Sync (`D-121`/`D-130`, CLOSED LIVE 2026-12-20):** Cookie self-heal & X Bell Sync are **mandatory, not optional**. Prior `HTTP 404/404` on run `50578229868` occurred because `x.com/home` stopped embedding `rest_id`/`user_id` and `x-cloud-collector.yml` omitted `X_TWID`, falling back to retired `1.1/account/*` endpoints. Fixed at `c1427fa`: `scripts/x_cookie_self_heal.py` routes strictly through `cdp-share` (`BU_CDP_URL`, default `http://127.0.0.1:9333` — NEVER direct `DevToolsActivePort`/`6726`), `x-cloud-collector.yml` passes `X_TWID`, and live run **`50579907012`** succeeded (`ok: true`, `471` following, `3` pages, `34` bell-ON handles, `0` warnings). Upstream `account_screen_name` is blank because `x.com/home` HTML omits `screen_name` (`twid` gives `user_id`). Future cookie rotation refreshes via `127.0.0.1:9333` + stdin `gh secret set` (never print secret values).
2. **Home-feed scope:** Collector tracks notifications-ON (`device_follow`) accounts (`D-121`/`D-130`); home-feed widening remains an explicit user scope decision, not a defect.
3. **Minimized-window / long real-run local-capture gates:** Retired as primary path under `D-130` (cloud collector is primary); any legacy local-capture interruption gates remain `NOTRUN` unless re-enabled.
4. **Do-not-revisit:** Never use Brave extension polling for X Bookmarks (`D-128`), never widen to home feed unasked, never store partial previews as complete (`D-025`), and never use own-profile scraping as the normal collector source (`D-106a`).



- **100% Cloud X Bookmarks Sync (`D-128`, LIVE-PROVEN 2026-12-18 — `ACTIVE_PLAN.md`; Brave Extension Polling REJECTED):** `X_AUTH_TOKEN` (`len=40`, valid through `2027-04-13`, pushed `2026-12-18T14:33:07Z`) & `X_CT0` (`len=160`, pushed `2026-12-18T14:33:10Z`) configured on `BharatOk/tweet-intelligence` via Brave CDP (`127.0.0.1:6726`, zero raw secrets logged); live `workflow_dispatch` `.github/workflows/x-bookmarks-collector.yml` **Run `50316562052`** (`completed` / **`success`**) → writes `origin/cloud-x-feed:bookmarks_feed.json` ingested by `ti-core.exe sync-cloud` with `is_bookmarked=1` (non-destructively preserved past watchlist pruning) + full media/Vision (`D-114`)/FTS5/vectors.


- **Detail-tab navigation and quoted-thread assembly under load.** Known: the mechanisms exist and pass focused tests. Unknown: whether they hold across a long real run with virtualization and bfcache. Next action: one long real-feed run with per-item completeness assertions; failures go to the ledger, not into a rewrite.
- **Journal as the single capture truth.** Wired for stop truth and saved counts; resume/continuation still reads the checkpoint object (shared with Area B, OF-106/OF-121).
