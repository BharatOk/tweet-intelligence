# D-067 soak evidence pack — live assembly

Purpose: Littlebird's D-067 DONE condition 4 requires an **evidence pack** — run IDs, count deltas, cursor IDs, anomaly inventory, journal path — and states "green flags alone count for nothing." This file is that pack, assembled from the authoritative journal. It is a **living document, updated in place**; this is NOT a DONE claim. The only DONE/2323 or honest-exhaustion declaration belongs to the SAME soak child; main never declares it and never steers the child to fake it.

**Status: IN PROGRESS — 1326 items (+3 of the needed +1000 toward 2323).** Last updated 2026-11-19 ~12:17Z.

## Authoritative sources

- Journal: `docs/X-SOAK-JOURNAL.jsonl` — **authoritative**. 37 lines, strict-JSONL parse clean (verified 12:17Z: 0 bad cp1252 `0x97` bytes, no BOM). Read with `utf-8-sig`; always strict-parse before treating as evidence (a single bad byte once made the whole file fail).
- Claim: `docs/X-SOAK-CLAIM.json` — resume/queue guard. At 12:16:14Z: `stateVersion 22`, `awaitingCycle:true`, watchdog queued one cycle (delta 30.88 min), `queuedRunId:null`, `currentRunId:null`, `lastCycleFinishedAt 11:45:10Z`.
- Stale — DO NOT treat as authoritative: `docs/X-SOAK-STATE.json` (`new_unique_count:0`, `committed_cursor:2123220102778667418`, `last_progress_at 07:16Z`). The journal supersedes it.

## Volume / count deltas

Baseline **1323** → current **1326** = **+3 net new**; target **2323** (needs +1000). Deltas by run (journal `new_unique_count`):

| Journal # | ts (Z) | run id | new | note |
|---|---|---|---|---|
| 4 | 01:46:17 | `run_20261119_064617_6c0bb4` | 0 | saved=0/examined=1, items 1323 |
| 5 | 01:46:41 | `run_20261119_064641_d1d2d8` | 0 | repeated zero-new |
| 6 | 01:47:17 | `run_20261119_064717_a3ac2c` | 0 | items 1323 |
| 7 | 01:47:40 | `run_20261119_064740_37b88c` | 0 | 4 zero-saves → anomaly (adjudicated #8) |
| 14 | 08:25 | `run_20261119_082510_303ed2` | 0 | correct dedup, items 1323 |
| 15 | 08:37 | `run_20261119_083655_de3658` | 0 | correct dedup, items 1323 |
| 16 | 09:24 | `run_20261119_092304_f5ab12` | **+3** | saved=5/examined=2, **items 1323→1326** (first real content) |
| 17 | 09:34 | `run_20261119_093335_fc69a0` | 3 | saved=0, items still 1326 (correct dedup) |
| 18 | 10:06 | `run_20261119_100539_80777c` | 3 | items still 1326 |
| 19 | 10:39 | `run_20261119_103858_22cd9c` | 3 | items still 1326 |
| 20 | 11:12 | (coalesced into prior run; `run_id:null`) | 3 | items still 1326, cursor advanced |
| 21 | 11:45 | `run_20261119_114418_e1da0c` | 3 | saved=0/examined=1, items still 1326 |

`new_unique_count` stays at 3 in rows 17–21 because it is a cumulative net figure, not a per-run increment — the count did not rise past 1326. The followed feed has been quiet; +3 in ~11 h. Counsel 9.2 math: at this rate the 1000 target is unreachable on a quiet feed, so the realistic terminal state is the child's honest-exhaustion numbers, not 2323 — but the count STANDS and the horizon extends over weeks; only the child may declare exhaustion.

## Cursor chain / resume integrity (D-067 condition 2 — "the actual durability claim")

- Checkpoint newest id advanced `2123220102778667418` → **`2123344295419879469`** (journal #20, 11:12Z) — a real tweet id, not item zero.
- Zero item-zero restarts in the journal. Every interruption resumed from the committed `after_tweet_id` / durable seen-ID checkpoint.
- `X-SOAK-STATE.json.committed_cursor` is stale (`2123220102778667418`); the journal's `2123344295419879469` is authoritative.

## D-069 no-silent-affordance-skip (condition 3)

- Detector installed 02:05Z in the owned X tab: passive MutationObserver + scroll listener, canonical status id from href, detects `show more` / `show thread` / `/i/article` affordances.
- Self-test PASS 02:10Z: synthetic card with affordance flagged `silent_failure_candidate`; card without affordance not flagged.
- Synthetic DOM nodes removed 02:20Z, verified absent (`innerHTML.indexOf` −1, `ledger.has` false, no re-flag). Fault injection is a COMPLEMENT, never evidence on its own; no synthetic DOM counts as a real capture.
- Every real cycle since: "D-069 detector live, 0 candidates." No silent skip observed on the active feed.

## Anomaly inventory

| Journal # | ts (Z) | event | disposition |
|---|---|---|---|
| 2 | 06:21 | `blocked` | `findpy.py` runaway walk broke `pwsh.exe` alias; shell restored, no data lost |
| 3 | 01:36 | `blocked` | stale extension id `jfifbdk…` → false "not installed"; correct id `abcckjflghfoiodbijgppbkfbojalidk` (counsel 9.5) |
| 4–7 | 01:46–01:47 | 4× zero-save runs | adjudicated 02:00 (#8) as CORRECT dedup (newest-first overlap stop, `x.ts:1251`), counsel 9/10 + Littlebird; no patch to protected capture path |
| 11 | 02:15 | `gap_disposition` | 8 old notification-feed ids (all 404) → legitimately outside followed-feed traversal, NOT D-069; explicit marked gap |
| 13 | 07:16 | `operational_idle_gap` | ~67 min idle from main-agent housekeeping, not a capture failure, not item-zero restart |
| 20 | 11:12 | coalesced run | watchdog send coalesced into prior completed run; cursor still advanced |
| 17 (child run ordinal) | 12:16:58 | child run FAILED | `opencode/beam-free` hit terminal `Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.` Died in ~5 s before step 1, so it never cleared the `awaitingCycle` guard -> watchdog step-4 holds it forever (`guard_held` at 12:18Z, 12:20Z). No capture step ran; cursor `2123344295419879469`, D-069 state and count 1326 unchanged. Recovery decision under counsel. |

Journal schema note: watchdog lines use inconsistent delta keys (`delta_minutes`, `nowMinusLastCycleFinishedAtMin`, `deltaMinutes`) and two lines had null/buggy deltas with explicit `correction` notes (#28, #33). These are watchdog telemetry, not capture evidence; the cycle lines (#4–21) carry the volume/cursor facts.

## Watchdog health (carrier, not DONE evidence)

Unbound X-SOAK-WATCHDOG `scheduled-task:09eb9b9f…`, own dedicated thread, 2-min cadence. Every fire since 11:47Z journaled `watchdog_pass`/equivalent with branch `too_soon` (correct — one cycle per ≥30 min gating). Fresh heartbeat 12:16:14Z; next cycle queued at delta 30.88 min. Last run `succeeded`.

## What completes this pack

- The SAME child records volume reaching 2323 OR honest exhaustion with numbers (feed state, elapsed time, cycles run, cursor id) in the journal.
- Then: zero item-zero restarts (§ cursor), D-069 clean (§ D-069), and this pack's status line flipped to DONE with the child's numbers — main only records them.
- `x.com/home` untouched throughout; nothing scraped outside the followed feed.

## Do not

- Do not declare exhaustion or DONE from main; do not steer the child to do so; do not set a premature numeric exhaustion threshold (would game Littlebird's alternative).
- Do not treat `X-SOAK-STATE.json` counters/cursor as authoritative over the journal.
- Do not rewrite the journal while the child appends; strict-parse it every time before use.
