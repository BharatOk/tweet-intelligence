# Area A - X source, identity & capture fidelity - notes (2026-11-23, compacted - current truth)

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


## 2. Current state (latest live observation 2026-11-23 ~19:24Z)

- `/v1/status`: `sources.x.items_count=3060` (2026-12-13 Wave 5: Tier2 +208, Tier1 cloud sync +131; 3,000 target exceeded), `status=partial`, `errors:[]`, `last_attempted_at=19:24:26Z`. Target **3000**; gap ~279. Wave 3 (`aea8789`): zero-DOM collector + cloud Tier 1 live; tests 727 backend + 748 extension PASS. x_items history: **2104 -> 2107** (final source-selection proof run) -> **2133 -> 2143** (19:18Z dispatch run) -> **2144**. The earlier 06:40Z snapshot (`items_count=2104`) is historical - detail index.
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
- D-108 (never idle / always orchestrate gaps across multiple areas; do not wait on one or two subagents) is mirrored in `work areas\G - protocol (notes).md` §4ae and AGENTS.md - not owned by this area.
- Journals: `docs/X-SOAK-JOURNAL.jsonl` (authority), `docs/X-SOAK-STATE.json`, `docs/X-SOAK-CYCLE-PROMPT.md`, `docs/X-SOAK-WATCHDOG.md`.
- Structural rules: `work areas/A - X capture (intelligence).md`. Run lifecycle/scheduling: `work areas/B - run lifecycle (notes).md`. Full D-097 root-cause/fix/self-review: `work areas\X Script Robustness and Reliability.md` §9.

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
