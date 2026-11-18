# Littlebird continuation - carry this into the next chat

Written 2026-11-18 ~17:00 EST, per her instruction: keep thread
`d2e33f47-19e2-4054-b4bd-a57855203492` until the gate closes and the breaker ships, then
open a fresh chat with this document.

Prefix every message with:
"On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this
on behalf of him because he directed me-"

## Ruling ledger (all binding, newest last)

| # | ruling | where it landed |
|---|---|---|
| 1 | Keep OF-176's ranker (per-kind + per-family floors) | `search.py` / `manifest.py`, live |
| 2 | Divergence 1: `invalidate` + a count backstop on the signature | `6619862`; backstop later became the streaming sum (ruling 9) |
| 3 | Divergence 2: accept the per-term signature **only if** the concurrent-writer test passes | passed; OF-178 found and fixed by it (`22f988a`) |
| 4 | Divergence 3: three separate commits | done |
| 5 | Empty-snapshot: ship option 1 + option 3 together first, option 2 after | `c5ecf50`, then `52fca6c` |
| 6 | Her five conditions for "done" on the MCP layer | no empty/silent answers; no monoculture; loop in budget; `research.py` path as the product; one clean backup-window morning cycle |
| 7 | A.1 order: Pattern 3 -> Pattern 2 -> **only Pattern 1's prerequisite** (new files, no write-path change) | `3a3f2bf`, `e3c3de8`, `764e60e` |
| 8 | OF-177: breaker + attempt ceiling + terminal + buckets + no re-arm; (f) order Pattern 1 prereq -> B.4 -> segment retrieval last; (g) re-measure the backup window under load | `e8b75a3`, `9d03cf3`, `docs/QUEUE-LOAD-WINDOW-*.txt` |
| 9 | OF-179: endorse all four - streaming backstop with `COALESCE`, evict before a check, standing 512MB, keep the diagnostic | `a7ed8d5` |
| 10 | Long-video segment retrieval is **not a project**; the gap is description coverage; order the remainder as "drain the backlog" | `docs/TRANSFORMATION-MAP.md` |
| 11 | (g) is closed: the contract was "the worker never holds the window shut", not "the window never stretches" | loaded 494.5 s vs idle 409.8 s, 1 call, no held lock |
| 12 | Ceiling: keep 512MB standing, then step down 512 -> 384 -> 256 after one clean backup-plus-build cycle; report the numbers | open |
| 13 | Thread: keep until gate closes + breaker ships, then a fresh chat with this document; one more batch after this one, at most two | this document |

## Departures I made inside her shapes (disclosed, not hidden)

1. **Threshold-gated eviction** (`_EVICT_AT = 0.75`): she said "evict before each table's
   freshness check"; unconditional eviction would flush the pool under every search because
   `snapshot()` re-checks as often as every 3 s. Triggered only above 75% of the ceiling.
2. **512MB as an operational constant** before her ruling (she then endorsed it).
3. B.4: no `_embed_or_record` in `repository.py` and no shared non-downgrade `CASE` builder.

## Open decisions

1. **Quota - Bharat's, not hers, not mine.** `docs/QUOTA-ONE-PAGER.md`: 1,324 rows waiting,
   ~775-800 provider calls, ~20 free requests/day (~40 days), single-digit dollars if paid.
   Recommendation: paid Gemini 2.5 Flash key; fallback: boxes-only scope cut (~16 days).
2. **Next area to build.** A.1's remaining piece (wiring the journal into `worker.ts`) is
   blocked by her "not in this window". By the map's order the next area is B.1
   (`core.py` structure), then E (queue scheduler half), then F (app shell). No ruling yet.
3. **`backfill-embeddings` timing.** She said one production run after the breaker ships and
   the queue is stable, but not on the same night as anything ambitious (3.8 GB free disk).
4. **Ingest-side `chunk_spans.method` validation** - she named it as a one-line follow-up,
   not built.

## Watch list

- **03:00 EST wake (13:30 IST)**: 1,282+ parked rows become due. First call either succeeds
  or 429s once and trips the gate. Watch `waiting` / `needs_attention` and the banner. Her
  contingency: breaker live by 02:30 or the worker pauses - the breaker is live.
- **Ceiling step-down** after one clean backup-plus-build cycle (ruling 12).
- **Backup window** tonight: the per-statement lock holds; re-check only if the window
  stretches past ~414 s with no queue load explanation.
- **One clean backup-window morning cycle** is the last of her five conditions.

## State at handoff

- Core live (PID 676, restarted 16:32 EST), 512MB ceiling, pool 238.2/488.2 MiB, zero OOM
  warnings, cold build completes.
- `agent_loop_check.py` PASS (~4,993 tok, 8 refs, 4 kinds). `segment_retrieval_check.py`
  PASS (~218 tok for a moment vs ~7,302 for the whole video).
- Backend 574 tests OK (skipped=2). Queue: 1,324 waiting, 11 boxes done, gate not paused.
- Product surface is honest but placeholder-heavy: every row without a box or description
  says so instead of pretending.
