# H — YouTube error surfacing & Channels-tab counts (topic-owning file)

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 - Loop 19: Savant `9.6/10` - Neon `9.6/10`, 0 P0s - @ `feb142fa`: `70/70` files / `803/803` Vitest PASS, `dist/` rebuilt (Brave reload pending), `/v1/linkedin/status` 200 (`post_count:50 media_count:30 pending_media:10 pending_vision:0`) -> Audit Loop 20 Next, `D-119`/`D-120`/`D-121`/`D-129`):**
> - **Loop 18 Verified Live (`32d5acd1`, 0 P0s):** Default `cd config && npm test` passes **70/70 files, `803/803` tests** (`config/vite.config.ts` 30s timeout); `LinkedInTab.test.tsx` **`10/10` PASS**, `worker.wave76.test.ts` **`5/5` PASS**, `ChannelsTab.retry-after.test.tsx` `4/4` PASS, `api.bridge-wake.test.ts` `3/3` PASS; `dist/` fresh (fresher than every `extension/src` file) & manifest SHA-256 exact; **18/18 enabled channels**, **0 orphan videos**, **0** YT fail-open `COALESCE(y.enabled,1)`, `/v1/status`<->`/v1/diagnostics` exact parity (**`2 == 2`**: **`2`** `SCHEDULED_X_RUN_FAILED` + **`0`** LLM); live `GET /v1/linkedin/status` returns **14 keys including `last_error`** (`last_error:null`, `missing_optional:true`, `linkedin_feed_missing:true`, `post_count:0`, `enabled_experts:2`, etc.).
> - **Wave 78 Note:** Running Brave (started 10:35 AM local) still predates the 22:20 `dist/` rebuild, so a manual extension reload by Bharat is needed to serve the verified build live; LinkedIn UI truthfully shows setup banner until Bharat adds `APIFY_TOKEN` in GitHub Secrets.
<!-- WAVE69_STATUS_END -->

You are reading the continuation record for the "reveal past+future YouTube transcript-fetch errors in the UI" task. It was extracted at a `<conversation-checkpoint>` from the working session and is the single authoritative home for this task's goals, evidence, decisions and current code state. The two root docs are at their hard ceilings (35,000 / 15,000 chars) so this detail lives here, not there. Read the whole file before continuing. The soak child never touches this file; the main agent owns it.

## Project Identity

Tweet Intelligence = local-first archive of Bharat's followed X accounts + tracked YouTube channels, stored in DuckDB with embeddings, served over a loopback HTTP server + local MCP tools as his desktop agents' intelligence layer ("does this replace me opening X?"). This work area is the **UI-honesty** slice: making stored YouTube transcript failures and per-channel storage state visible in the extension, rather than silently hidden. UI is "honesty only — quiet correctness he never has to look at" (D-063 product definition); this task is squarely that.

## Goals Register

**Explicit (user's own words, this task):** "reveal past+future YouTube transcript-fetch errors in the UI (permanently fix a possible error CLASS, not a one-off patch) so no YouTube channel has silent failures; and make the Channels tab accurately show per-channel videos-stored count and new videos that appeared but are not yet stored." Class-level is the operative word — future errors must auto-appear with no per-code special cases.

**Implicit (signalled by context):** zero fabrication, prove-don't-declare; Core is sole DB writer / no direct DuckDB; end-to-end with zero correction needed; do not disrupt the soak child's single browser; no Core restart (a healthy X run is/was active — GLOBAL RELOAD SAFETY GATE); UI reload must be deferred while a run is running.

## Current State (COMPLETE — verified live 2026-11-20)

- **Design FINAL, counsel 9.6/10** (above the >9.4 bar). No backend change, no Core restart, no DB write, no Core touch. Verification used an ISOLATED Brave profile loading the freshly built `dist/` against live Core 3010 — the soak's Brave, tabs and `x.com/home` were never touched.
- **Code edits are ON DISK, tested, built and LIVE-VERIFIED.** Final `git diff --stat`: api.ts +131, ChannelsTab.tsx +233, DiagnosticsView.tsx +37; tests api.error-surface.test.ts (new, +), ChannelsTab.test.tsx, DiagnosticsView.test.tsx. No backend/Core/DB change.
- Implemented in `extension/src/api.ts`: widened `ErrorLog`; new `ErrorLogPage`, `ChannelItem` (added `last_error`/`retry_after`/`last_attempt_at`/`last_full_success_at`, widened `status` to include `partial`/`running`/`failed`/`needs_user`), `ChannelVideoTrack`, `ChannelVideoItem`, `ChannelVideosResponse`; new `getChannelVideos(channelId,limit=100,offset=0)`; new `getErrorLog(source?,cap=100,maxPages=20)` + `getYoutubeErrors(cap=100)`.
- `extension/src/ui/components/DiagnosticsView.tsx`: `errorSource`/`errorTotal`/`errorHasMore` state; `runDiagnosticsCheck` now calls `api.getErrorLog(errorSource==='all'?undefined:errorSource)` (replacing `getErrors(5)`); effect depends on `[coreConnected, errorSource]`; All/X/YouTube filter button group + "N recorded" label renders above the error list.
- `extension/src/ui/components/ChannelsTab.tsx`: imports `ChannelVideoItem`/`ErrorLog`/`defaultApiClient`; `ChannelVideoInfo`, `transcriptStatusLabel()` (generic, unknown values literal), `summarizeVideos()` (stored/pending/attention from `transcript_status`); per-channel effect fetches `getChannelVideos(id,100)` once per channel-identity (`channelKey`), not on the 5s poll; `loadErrors()` calls `getYoutubeErrors(100)`; per-channel rendering of Stored/Not-yet-stored/Needs-attention counts, `last_error` alert, failing-video `<details>` with generic transcript_error + per-track `completion_error`, and a "pending video(s) with a last-attempt error" `<details>`; a global "YouTube transcript errors" panel renders the ledger generically (code, timestamp, message, action, item link).
- **ALL DONE (2026-11-20):** tests added/adjusted; `tsc --noEmit` exit 0; `npm run build` exit 0; end-to-end live verification PASSED in an isolated profile (see Live Evidence). Browser reload of the SOAK install was deliberately not performed (safety gate + soak ownership); the built `dist/` was verified instead, which is the same code a reload would load.

## Requirements, Standards & Constraints

- **Hard:** no fabrication; prove-don't-declare; Core sole DB writer / never open production DuckDB directly; never touch `x.com/home`; never kill Brave/browser_harness/Core; close every owned tab.
- **Hard:** one browser-use invocation at a time, timeout >= 900000 ms; run `C:\Scripts\watcher.ps1 -BrowserProcess brave,chrome,msedge` if "Allow remote debugging?" appears; never click Allow manually; never retry a timed-out Allow.
- **Hard:** GLOBAL RELOAD SAFETY GATE — `GET /v1/status`; defer any `chrome.runtime.reload()` while a run is running/queued/paused.
- **Hard (protected):** `core.py` must keep the literal `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/` (asserted `tests/unit/test_extension_identity.py:14`). All 11 candidate files are FREE to edit (none in D-054/D-063 protected set or D-051 Claude-authored inventory).
- **Hard:** counsel >9.4 before ordinary method changes; protected fixes need counsel >9.4 AND Littlebird. This task's method clears 9.6, no protected file touched.
- **Standard:** no silent failure of ANY YouTube channel, past or future; counts truthful; generic rendering (no error-code branches) so future errors auto-appear.
- **Working style:** concise, easy to understand, evidence-led; specific paths/identifiers; never claim live PASS from builds/fixtures/flags; preserve NOTRUN/BLOCKED honestly.

## Decisions Log (full reasoning)

- **DECISION — UI-side, read-only-endpoint fix (counsel FINAL 9.6/10).** Context: 1,693 stored YouTube errors invisible in the UI. Decision: fix consumption in the extension; no backend/Core/DB changes. Reasoning: recording already works (`core.py:460-466`, `:761-770` log to `runs.errors`; `repository.list_errors` reads it); the defect is the 5-item window in DiagnosticsView + missing `ChannelItem.last_error` + absent `getChannelVideos()`. Alternatives rejected: (1) backend unified error feed / `?source=` filter — best in a vacuum but needs Core restart (disrupts soak) and is unnecessary; (2) write-time logging — already implemented; (3) fix transcript root cause (classification/captions-disabled) — deliberate safety behavior (D-029/D-038), network-fragile, and doesn't make future errors visible. Status: firm.
- **CORRECTIONS applied through the counsel chain (verifiable, all folded in):** initial counsel 9/10 gave 4 corrections — (a) fix DiagnosticsView too with X/YouTube/All filter and one shared helper; (b) don't rely on `last_error` alone (lossy single slot, cleared at `core.py:841`) — combine `/v1/errors` (past) + `last_error` (current channel) + `transcript_error`/`completion_error` (current video); (c) derive counts from `transcript_status`, render any error text generically; (d) label stale `transcript_error` on `pending` as "last attempt" (`youtube_retries.py:64` leaves it). Re-rating 8/10 found 2 gaps (each 9.5): (e) X/All filter needs a source-parameterized helper, not a youtube-only one → `getErrorLog(source?)`; (f) `/v1/errors` has no source filter and envelope `total` is all-sources (1,971) → page to a bounded cap and compute total from matches actually seen. Both fixed → FINAL 9.6/10. My earlier premise "/v1/errors shows only X errors" was RETRACTED.
- **Counsel mechanism (verified working):** subagent gets ONLY the verbatim prompt + threadId `7b5aa934-f97c-4a37-b5b0-1246413d0ea8`; it reads the main thread itself via `t3_thread_read`. Counsel reads the thread, so corrected plans must be POSTED as assistant messages in the main thread before re-rating (learned after two stale re-ratings).

## Do Not Revisit Register

- Backend unified error surface / `?source=` filter NOW — needs Core restart, disrupts soak, recording already works.
- Fixing transcript-fetch root causes (classification, captions-disabled) — deliberate safety behavior; out of this task's scope.
- Relying on `last_error` alone — lossy single slot, cannot show past errors.
- Hardcoding error codes / per-code UI branches — defeats the class-level requirement.
- Triggering external YouTube discovery from the 5s poll — "new videos not yet stored" uses `transcript_status IN ('pending','fetching')`, no new external calls.

## Open Loops / Next Steps (ordered)

1. ~~Verify + finish the three edited files~~ **DONE:** `tsc --noEmit` exit 0.
2. ~~Add tests~~ **DONE:** `api.error-surface.test.ts` (5 tests) + ChannelsTab/DiagnosticsView rendering + filter tests; migrated stale `getErrors` mocks → `getErrorLog`; `--testTimeout=60000`.
3. ~~Run suites~~ **DONE:** 40/40 affected tests green. Full extension suite **650/650 GREEN** (2026-11-20). The earlier 643/650 gap was a test-mock defect — `worker.test.ts` mocked `storage.local` with only `get`/`set` while production `worker.ts:792` calls the real `chrome.storage.local.remove()`; added `remove` to both mocks (test-only, no production change) → 121/121 in that file, 650/650 full suite, `VITEST_EXIT=0`. Backend suite 622 with 1 failure + 3 errors purely from live-Core WinError 32 file-lock contention under concurrent load; isolated rerun 4/4 pass, no regression.
4. ~~Build~~ **DONE:** `cd config && npm run build` exit 0; new strings present in hashed bundles (`app-CRZAOj_q.js`, `styles-DKXGvlfS.js`). Soak-install reload deliberately not performed (GLOBAL RELOAD SAFETY GATE + soak browser ownership); isolated fresh-profile verification covers the identical built code.
5. ~~End-to-end live verification~~ **DONE + PASSED:** see Live Evidence (final). All 19 channels truthful counts cross-checked against live API; YouTube error ledger + Diagnostics YouTube filter render real error text. Zero correction needed.
6. **Soak stays untouched** — same child cycling; last read ord 128 streak 23, items 1423 (+100/1000); 900 new items still needed. Never patch/finish/cancel/reset the soak. Main stays read-only to soak browser/DB/Core.
7. **Littlebird LAST** — only at 2323 OR honest exhaustion AND D-081 met; exact prefix + one batched goal-level question. Not yet triggered (items 1423).
<!-- WAVE72_AREA_H_LINKEDIN_UI_START -->
8. **Dedicated LinkedIn Experts UI Tab (`D-129`, Shipped Wave 72 -> Verified Wave 74 — `work areas/J - linkedin.md`):** `LinkedInTab.tsx` (**`9/9`** Vitest PASS) is shipped alongside YouTube Channels UI (`app.tsx` + `CommandPalette.tsx`) with live `post_count`/`media_count` from `GET /v1/linkedin/experts`, `PATCH` enable/disable toggle, and initial-mount `GET /v1/linkedin/status` rendering the truthful `linkedin-setup-banner` when `missing_optional || linkedin_feed_missing || post_count === 0` (built & verified in `dist/`). Live LinkedIn posts await user secret `APIFY_TOKEN`.
<!-- WAVE72_AREA_H_LINKEDIN_UI_END -->

## Live Evidence (read-only, captured this segment)

- `/v1/errors`: total 1,971; by source `x`=278, `youtube`=1,693; resolved youtube=1,064, unresolved youtube=629. Top codes: FAILED 648, RSS_SYNC_FAILED 477, YOUTUBE_CLASSIFICATION_UNKNOWN 305, MANUAL_RUN_FAILED 132, X_CAPTURE_FAILED 90, BLOCKED 52, DISCOVERY_PARTIAL 51, NETWORK_UNAVAILABLE 47, CAPTIONS_DISABLED 41, NO_MATCHING_LANGUAGE 38, YOUTUBE_SOURCE_COOLDOWN 26, others.
- `/v1/channels`: 19 channels, ~37–78 videos each (one `limit=100` fetch covers all); 8 have `last_error`. Live `transcript_status` values: complete 834, pending 75, captions_disabled 6, failed 3, no_matching_language 1 (buckets cover 100%).
- Endpoint facts: `/v1/errors` `limit` ge=1 le=100 (counsel confirmed 100; the earlier "cap 50" probe was a different observation); no `source` filter; `total` is all-sources. `/v1/channels/{id}/videos` returns `transcript_status`, `transcript_error`, `transcripts[].completion_error`.

## Live Evidence (final — isolated fresh-profile, freshly built `dist/`, live Core 3010, 2026-11-20)

- **Method:** dedicated Brave `--user-data-dir` profile loading freshly built `dist/` (same manifest key → same extension ID), driven via raw CDP; owned process killed + profile deleted after. Shared soak browser, tabs and `x.com/home` untouched. No `chrome.runtime.reload()` on the soak install (safety gate + ownership).
- **Channels tab — all 19 channels truthful counts, `COUNTS_READY True`:** UI `Stored of total` values were 61/61, 78/78, 47/47, 55/55, 45/59, 35/37, 10/11, 45/45, 7/19, 4/4, 51/51, 55/55, 59/60, 48/48, 44/49, 55/63, 42/68, 49/60, 44/49 — **exact match** to the 19 live API totals from `/v1/channels/{id}/videos` fetched read-only in the same window. `Not yet stored` and `Needs attention` render for the channels that have them (e.g. Cody Schneider 45 stored / 14 pending; Dean Fiacco 35/37 with 2 errors; Rick Astley 42/68 with 22 pending + 4 errors).
- **Root cause found & fixed during verification:** first run showed every channel as `Stored: 0 of 0` despite 834 `complete` videos live. `/v1/channels/{id}/videos` decodes nested transcript artifacts (~9s for a 61-video channel; ~30s+ for the 68-video channel under soak load) and exceeded `ApiClient`'s default 8s budget → `res.ok=false` → empty `0 of 0`. Fix in `api.ts` (per-call 60s timeout for `getChannelVideos` and `getErrorLog`) + `ChannelsTab.tsx` (load 2 channels at a time instead of 19-at-once so Core stays responsive). After fix the two largest channels (Rick Astley 68, Taylor Haren 60) render correctly. This is why the earlier "0 of 0" snapshot in this file is NOT the final state.
- **Global error ledger panel:** renders "YouTube transcript errors … 100 recorded+ … 100 unresolved shown" with real message text (e.g. `Subtitles are disabled for this video … Action: Check logs and retry`).
- **Diagnostics YouTube filter:** `DIAG_YT_NONZERO True` — clicking YouTube returns real recorded error text; All/X/YouTube group + "N recorded" label honest.
- **Tooling artifact (not a product bug):** the shared CDP daemon's `page_info()`/`Runtime.evaluate` hit D-083-class 5s/30s `TimeoutError` under soak load; isolated profile avoided it entirely. `cdp()` already unwraps `result`, so a double-nested `ev()` returned None — helper corrected.
- **Screenshots (evidence, not the claim):** `C:\Users\mohit\AppData\Local\Temp\opencode\ytui_final_channels.png`, `ytui_final_diagnostics.png`. Text DOM capture is the proof; images are supporting only.

## Re-confirm sweep 2026-11-20 (main, read-only) — the "I open the UI and find it broken" fear

- **No stale build:** newest shipped production source is `extension/src/ui/components/ChannelsTab.tsx` (2026-11-20 03:35:03) and `extension/src/api.ts` (03:34:56); newest `dist/` artifacts are 03:36:13–15 — build is newer than ALL production source (only `worker.test.ts` 03:52:44 is newer, a test file that does not ship). `extension/manifest.json` and `dist/manifest.json` are identical (Tweet Intelligence v0.1.0, manifest v3, background `worker.js`, popup `popup.html`). The installed `dist/` is current.
- **UI is extension-bound:** Core serves no UI (`GET /` on 3010 → 404); `dist/app.html` uses absolute `/assets/`, so there is no extension-free render path. Full extension suite re-run this session: 56 files, 650/650 passed in 127s (vitest v3.2.7).
- **Full 19-tool MCP smoke re-confirm:** all registered `tweet-intelligence` tools answered live (search/research/pull/narrow/get_thread/get_tweets_by_author/get_channel_videos/search_youtube_transcripts/read_source/daily_brief/etc.). One `daily_brief` call returned a transient "Core MCP unavailable"; it returned full briefs on immediate retry (24h and 48h) — transient Core blip, not a product gap. Three earlier "errors" were my wrong argument names (`narrow` needs `question`, `get_article` needs `article_id_or_url`), not defects.

## What exactly "Done" looks like to him & how things are supposed to work

- Open the Channels tab: every tracked channel shows truthful "Stored: N of M" and "Not yet stored: K" counts derived from real `transcript_status`.
- Any YouTube transcript failure — past (ledger) or future (next error recorded) — appears in the UI automatically with its raw message, without a per-code change; no channel fails silently.
- Diagnostics shows recent errors filterable by All/X/YouTube with an honest recorded-count label.
- Stale errors on retried/pending videos are labelled "last attempt", never presented as a current failure.
- All of the above verified live against the installed build (browser reload once the run gate clears), with tests + suites green and zero correction needed by Bharat.

## All user standards (this work area)

Class-level not one-off; no fabrication; prove-don't-declare; truthful counts; generic error rendering for future-proofing; no browser/DB/Core disruption to the soak; no Core restart while a run is active; concise evidence-led reporting; preserve NOTRUN/gated honestly. See root `project intelligence.md` D-002/D-003/D-028/D-062/D-079/D-080 for global standards.
- **2026-12-16 (Waves 55–57 `25e0963`/`d140d35`/`97315a8`, live-verified):** `DiagnosticsView.tsx` expanded error filters to `All/X/YouTube/LLM/Media/Core` + `'cancelled'` terminal state; `/v1/diagnostics` `need_attention` achieved 100% parity with `/v1/status` (`0 == 0`; `87–133 ms` vs `77–82 ms`).
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified):** Extension UI & error surfacing (`api.ts`, `app.tsx`, `state.ts`, `OverviewTab.tsx`, `DiagnosticsView.tsx`, `ErrorsView.tsx`, `LlmSettingsCard.tsx`): eliminated phantom Errors badge via `errors_need_attention` vs `llm_needs_attention`, fixed `DiagnosticsView` `LLM`/`Media`/`Core` facet filters, surfaced `media.failed` + health badges (`backup.stale`, `disk_space.status==='low'`, `embed_ready===false`), and fixed `LlmSettingsCard` `tweets` double-counting & `agy` provider display.

## Live State Snapshot (2026-12-18 — Loop 18 Completed on Mega-Wave 77 `32d5acd1`, source `e4f68326`: Savant `9.5/10` · Neon `9.5/10`, 0 P0s -> Mega-Wave 78 Active)
- **Channels Purity, LinkedInTab & Error Surfacing (Loop 18 Live, 0 P0s):** **18/18 enabled channels**, **0 orphan videos**, **0** YouTube fail-open `COALESCE(y.enabled,1)`, `/v1/status`<->`/v1/diagnostics` `need_attention` exact parity (**`2 == 2`**: `2` errors + `0` LLM); `ChannelsTab.retry-after.test.tsx` `4/4` PASS; `LinkedInTab.tsx` initial-mount `getLinkedInStatus()` + truthful `linkedin-error-banner` (`last_error`) + `linkedin-setup-banner` + `PATCH` toggle (**`10/10`** PASS, built in `dist/`); `api.ts` 12,000 ms wake timeout in source & bundle; `dist/` manifest SHA-256 matches `extension/manifest.json` (manual reload in Brave still pending so live UI matches built `dist/`); default `npm test` **68/68 files, `807/807` tests PASS**.
- **Remaining External Blocker:** Live `GET /v1/linkedin/status` returns **14 keys including `last_error`** (`last_error:null`, `missing_optional:true`, `linkedin_feed_missing:true`, `post_count:0`); populated LinkedIn counts await Bharat adding `APIFY_TOKEN`.
