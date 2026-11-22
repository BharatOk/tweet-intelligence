# Area A - X source, identity & capture fidelity - notes (2026-11-21, rewritten to current truth)

**Why this file was rewritten (2026-11-21):** it carried two contradictory soak-status blocks ("soak live, ord 268/280" next to "soak killed"), plus duplicated §13/§13b sections. That stale language is the documented cause of the repeated soak misunderstanding (user, verbatim: "this repeated mistake is probably happening because you are not actively updating the context documents and you're not removing stale directives and stale or superseded language"). Rule for this file: one current truth block, no ord-by-ord narration (the journal owns that), no duplicate sections.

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

## 2. Current state (verified live 2026-11-22T13:30Z)

- `/v1/status`: `sources.x.status=idle`, `items_count=1752`, `active_run=null`; `/v1/x/checkpoints?limit=1` = `2124406901186441326`. Core restarted on fixed code (PID 17444, healthy).
- Recent runs: `run_20261122_091731_5d202a` interrupted, `saved/total/receipts=null`; `run_20261122_090442_e0a509` interrupted, same null shape; `run_20261122_075152_7511ab` failed 30-min timeout, 51 receipts/detail-mount misses. **No clean D-097 live proof yet** (`saved>0` + status items_count + checkpoint advance in one verified run).
- Extension dist markers present in `extension/worker.js`+`content_x.js`: `X_CAPTURE_MISS`, `X_CHECKPOINT_UPDATE`, `build_mode`, 180k main-tab budget. `npx vitest run extension/src/content/x.test.ts extension/src/worker.test.ts` = **180/180 pass**.
- Browser-use: prior SW `Runtime.evaluate` timed out; watcher auto-clicks Allow. Per user directive, on timeout/issues always kill/reconnect browser-use daemon/session only (PID dead+port refused, remove stale runtime), then retry - no Brave/tab kill, no `--reload`, no concurrent invocations. Current pass: runtime cleaned; attach/reconnect in progress.
- **Dead soak threads never contacted:** `70170a13-d8ed-472f-b795-4cfe03de32c4`, `mcp:14d36f89-de98-43a8-b27b-e5bcf14a151a`. `Tweet Intelligence Soak Driver` Disabled.
- Build target **3000 past X items stored** while project incomplete; gap ~1248 from 1752.

## 3. Why the last soak was killed (the failure class to never repeat)

The child reported "advancing, N new posts detected" every cycle while the archive never moved: active run `run_20261121_054351_ae0771` was flat (no saves, archive count unchanged) — it re-saved already-captured posts, never advanced the cursor, and never reached older uncaptured posts. Diagnosis (counsel, code-grounded in `extension/src/content/x.ts`): a fresh run starts with an empty `seenTweetIds` and an empty `knownCheckpointSet` (D-072 dedup-disable fulfils `/v1/x/checkpoints` with `[]`), so **"already captured" is treated as neither a skip nor a stop** — every card gets a detail fetch and counts toward `maxPostsPerRun` (live 220), so the run's whole budget is spent re-reading the captured region and it never reaches the uncaptured backlog. Counsel confidence 8.7/10; the fix direction (already-captured = cheap skip, count only genuinely-new toward the cap, seed the full captured set rather than the 500-checkpoint cap, re-base the exhaustion detector on `sourceEndObserved` + `saved=0`) is **recorded but NOT implemented** — it is a capture-file change that needs the user's go-ahead to restart a soak.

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

## 7. Open items

- **Budget-allocation fix (§3)** — designed, counseled, not implemented; gated on the user deciding to run the soak again.
- **D-069 detector proof on a real run** — cannot be shown while no soak runs.
- **Home-feed scope** and **minimized-window permission** — user's calls (Area B).

## 8. User context & working style (this area)

He reads X himself as a spot-check and compares against the archive ("if I see the complete posts, it's a real success; if not, I fail you every time"). He accepts a marked partial over a fake complete. He reasons from evidence he can see, not from mechanism. He has no patience for repeated misreadings of his own stated intent — when he corrects a definition, it must land in the docs and stay landed.

## 9. Pointers (not duplicated here)

- Journals: `docs/X-SOAK-JOURNAL.jsonl` (authority), `docs/X-SOAK-STATE.json`, `docs/X-SOAK-CYCLE-PROMPT.md`, `docs/X-SOAK-WATCHDOG.md`.
- Structural rules for this area: `work areas/A - X capture (intelligence).md`.
- Run lifecycle / scheduling: `work areas/B - run lifecycle (notes).md`.

## 10. G3 — scheduled X with no normal window: extension fallback implemented 2026-11-21

- **Mechanism:** `extension/src/worker.ts` `collectXRun` — when no normal window exists (`chrome.windows.getLastFocused` rejects — caught with `lastFocusedError`; `run.data?.trigger === 'scheduled'` via `defaultApiClient.getRun`), call `chrome.windows.create({type:'normal', focused:true})`; reuse the created window's tab as `targetTab` (previously: rejection → `SCHEDULED_X_RUN_FAILED / 'No last-focused window'`; manual runs rethrow `lastFocusedError` — loud as before).
- **Structure note:** `chrome.Windows.Window` is not compilable here (`types.d.ts`: `chrome: any` — no namespace); structural type: `{ id: number; tabs?: Array<{ id?: number; windowId?: number; url?: string }> } | null`.
- **Evidence (2026-11-21):** `npx tsc` clean (config); `dist\worker.js` rebuilt — AV-A1 present; extension suite from repo root: `npx vitest run` = 56 files / 651 tests passed; new test in `worker.test.ts` ('creates a normal window for a scheduled run when no window is open and reuses its tab'; asserts checkpoint `x_resume_focus-run.window_id=901`; `tabs.create` not called).
- **Live-verify (AV-B):** NOT RUN — Brave is open (10 brave procs). Journal: no new `SCHEDULED_X_RUN_FAILED` events; new-process runs run_20261121_053049_27a8c3 / run_20261121_053642_5f678e failed at the main-tab load class (~60 s, 0 saved — not progress); run_20261121_054351_ae0771 survived + advanced (records 0→336); run_20261121_063235_4f01a2 (2026-11-21T06:37Z) also main-tab load timeout (~61 s, 0 saved). New gap surfaced: **main-tab load-timeout class** (X tab not loading within the ~60 s online budget; journal tail of run_20261121_063235_4f01a2 says so). Cause open (no extension present to diagnose); candidate: tab load slowness in this profile or stale Profile 5 state. Zero data loss. Next scheduled X run due 2026-11-22 07:00 EST (live `schedule.x.next_due_time`). When Brave is closed and the run fires: expected Profile 5 window + run proceeds + saved>0 → AVILI. Trust rule: `items_saved>0` only — new-process runs at 0 saves are NOT progress.
