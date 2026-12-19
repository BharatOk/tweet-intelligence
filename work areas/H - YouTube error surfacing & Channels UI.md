# Work Area H - YouTube error surfacing & Channels UI

> **Live Status (2026-12-19 - Mega-Wave 102 @ `78a24d74` (`BIN_SHA`), source `2349049f` - Loop 29 P2/P3 closed):**
> - **Mega-Wave 102:** `dist/assets/app-*.js` `chrome.*` = `0` (standalone dashboard); Vitest `40/40` files (`318/318`).
> - **Wave 101A (`D-134`) closures:** headless `:3011/` render HTTP `200`, `0` console errors, `0` 404s (inline SVG favicon); `dist/` spotless (`app.html` + `assets/`); Vitest `40/40` (`318/318`); `22/22` bookmarks; `50/50` LinkedIn posts (`30/30` media).

## Requirements, Standards & Constraints

- **Hard:** no fabrication; prove-don't-declare; Core sole DB writer / never open production SQLite directly; never touch `x.com/home`; never kill Brave/browser_harness/Core; close every owned tab.
- **Hard:** one browser-use invocation at a time, timeout >= 900000 ms; run `C:\Scripts\watcher.ps1 -BrowserProcess brave,chrome,msedge` if "Allow remote debugging?" appears; never click Allow manually; never retry a timed-out Allow.
- **Hard:** GLOBAL RELOAD SAFETY GATE — `GET /v1/status`; defer any dashboard reload while a run is running/queued/paused.
- **Hard (protected):** `core.py` must keep the literal `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/` (asserted `tests/unit/test_extension_identity.py:14`). All 11 candidate files are FREE to edit (none in D-054/D-063 protected set or D-051 Claude-authored inventory).
- **Hard:** counsel >9.4 before ordinary method changes; protected fixes need counsel >9.4 AND Littlebird. This task's method clears 9.6, no protected file touched.
- **Standard:** no silent failure of ANY YouTube channel, past or future; counts truthful; generic rendering (no error-code branches) so future errors auto-appear.
- **Working style:** concise, easy to understand, evidence-led; specific paths/identifiers; never claim live PASS from builds/fixtures/flags; preserve NOTRUN/BLOCKED honestly.

## Do Not Revisit Register

- Backend unified error surface / `?source=` filter NOW — needs Core restart, disrupts soak, recording already works.
- Fixing transcript-fetch root causes (classification, captions-disabled) — deliberate safety behavior; out of this task's scope.
- Relying on `last_error` alone — lossy single slot, cannot show past errors.
- Hardcoding error codes / per-code UI branches — defeats the class-level requirement.
- Triggering external YouTube discovery from the 5s poll — "new videos not yet stored" uses `transcript_status IN ('pending','fetching')`, no new external calls.

## Open Loops / Next Steps (ordered)

1. ~~Verify + finish the three edited files~~ **DONE:** `tsc --noEmit` exit 0.
2. ~~Add tests~~ **DONE:** `api.error-surface.test.ts` (5 tests) + ChannelsTab/DiagnosticsView rendering + filter tests; migrated stale `getErrors` mocks → `getErrorLog`; `--testTimeout=60000`.
3. **Suites:** standalone dashboard Vitest `40/40` files (`318/318` tests) green; Go `9/9`; Python `32/32`.
4. ~~Build~~ **DONE:** `cd config && npm run build` exit 0; new strings present in hashed bundles (`app-CRZAOj_q.js`, `styles-DKXGvlfS.js`). Soak-install reload deliberately not performed (GLOBAL RELOAD SAFETY GATE + soak browser ownership); isolated fresh-profile verification covers the identical built code.
5. ~~End-to-end live verification~~ **DONE + PASSED:** see Live Evidence (final). All 19 channels truthful counts cross-checked against live API; YouTube error ledger + Diagnostics YouTube filter render real error text. Zero correction needed.
6. **Soak stays untouched** — same child cycling; last read ord 128 streak 23, items 1423 (+100/1000); 900 new items still needed. Never patch/finish/cancel/reset the soak. Main stays read-only to soak browser/DB/Core.
7. **Littlebird LAST** — only at 2323 OR honest exhaustion AND D-081 met; exact prefix + one batched goal-level question. Not yet triggered (items 1423).
<!-- WAVE72_AREA_H_LINKEDIN_UI_START -->
8. **Dedicated LinkedIn Experts UI Tab (`D-129`, Shipped Wave 72 -> Verified Wave 74 — `work areas/J - linkedin.md`):** `LinkedInTab.tsx` (**`9/9`** Vitest PASS) is shipped alongside YouTube Channels UI (`app.tsx` + `CommandPalette.tsx`) with live `post_count`/`media_count` from `GET /v1/linkedin/experts`, `PATCH` enable/disable toggle, and initial-mount `GET /v1/linkedin/status` rendering the truthful `linkedin-setup-banner` when `missing_optional || linkedin_feed_missing || post_count === 0` (built & verified in `dist/`). Live LinkedIn posts await user secret `APIFY_TOKEN`.
<!-- WAVE72_AREA_H_LINKEDIN_UI_END -->

## What exactly "Done" looks like to him & how things are supposed to work

- Open the Channels tab: every tracked channel shows truthful "Stored: N of M" and "Not yet stored: K" counts derived from real `transcript_status`.
- Any YouTube transcript failure — past (ledger) or future (next error recorded) — appears in the UI automatically with its raw message, without a per-code change; no channel fails silently.
- Diagnostics shows recent errors filterable by All/X/YouTube with an honest recorded-count label.
- Stale errors on retried/pending videos are labelled "last attempt", never presented as a current failure.
- All of the above verified live against the installed build (browser reload once the run gate clears), with tests + suites green and zero correction needed by Bharat.

## All user standards (this work area)

Class-level not one-off; no fabrication; prove-don't-declare; truthful counts; generic error rendering for future-proofing; no browser/DB/Core disruption to the soak; no Core restart while a run is active; concise evidence-led reporting; preserve NOTRUN/gated honestly. See root `project intelligence.md` D-002/D-003/D-028/D-062/D-079/D-080 for global standards.
- **2026-12-16 (Waves 55–57 `25e0963`/`d140d35`/`97315a8`, live-verified):** `DiagnosticsView.tsx` expanded error filters to `All/X/YouTube/LLM/Media/Core` + `'cancelled'` terminal state; `/v1/diagnostics` `need_attention` achieved 100% parity with `/v1/status` (`0 == 0`; `87–133 ms` vs `77–82 ms`).
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified):** Standalone Dashboard (:3011/) & error surfacing (`api.ts`, `app.tsx`, `state.ts`, `OverviewTab.tsx`, `DiagnosticsView.tsx`, `ErrorsView.tsx`, `LlmSettingsCard.tsx`): eliminated phantom Errors badge via `errors_need_attention` vs `llm_needs_attention`, fixed `DiagnosticsView` `LLM`/`Media`/`Core` facet filters, surfaced `media.failed` + health badges (`backup.stale`, `disk_space.status==='low'`, `embed_ready===false`), and fixed `LlmSettingsCard` `tweets` double-counting & `agy` provider display.
