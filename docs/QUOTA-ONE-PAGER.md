# The provider decision - refreshed 2026-11-19 (supersedes the 2026-11-18 version)

For Bharat. The 2026-11-18 version argued "paid key vs a 40-day free wait." **That question is superseded by events — no spend is being asked of you.**

## 1. Where things actually stand (live, not estimated)

The backlog that the old one-pager said needed a paid key is draining **for free** through the `agy` provider swap. Live `/v1/llm/status` at refresh:

| bucket | pending | done |
|---|---|---|
| topic boxes (videos) | ~130 | ~197 |
| short posts | 0 | 632 |
| long posts | 0 | 238 |
| threads | 0 | 140 |
| articles | 0 | 28 |

All text is done; only video boxes remain, finishing for free. Gate open, worker alive, `needs_attention` 0 throughout (D-066: monitored so it cannot fail silently). The "find the moment inside a long video" mechanism already works — a segment costs ~218 tokens vs ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS). Description coverage is filling in without spending a rupee.

## 2. So what is actually left to decide

**Not spend.** The paid-key-vs-40-day choice is moot; the drain is free and nearly done.

**One genuine business decision remains, and it applies AFTER the drain — not now:** which provider runs *steady-state daily captures* (~20 items/day), given that `agy` was a bulk-drain tool and `hydrogen` was the standing mandate for the LLM queue.

| Option | Case | Cost |
|---|---|---|
| `hydrogen` (http) for daily runs | Archive's existing descriptions were built with it — consistent style aids retrieval ranking; it was your standing mandate. At ~20/day there is no backlog for agy's speed to help. | Within existing quota |
| `agy` for daily runs | Proven speed and parallelism; demonstrably did not corrupt `needs_attention`. But speed is a backfill property, largely irrelevant at ~20/day. | Free so far |

**Recommendation to surface:** `agy` = bulk-drain tool when a backlog spikes; `hydrogen` = steady-state daily runs. Revert production to `provider=http`, `model=gemini-4-hydrogen` when the drain clears.

## 3. Verification done for this recommendation

- **Embeddings-untouched (verified from code, 2026-11-19):** every vector is computed locally by `engine.embed_chunks` with `all-MiniLM-L6-v2` (`FLOAT[384]`). The LLM provider (agy or hydrogen) only writes text `description`/`facets` via `call_llm`/`parse_detailed`; those strings are then embedded locally. Provider changes never touch the vector space — no re-embedding cost, no mismatch. Source: `backend/tweet_intelligence/llm_queue.py` `_embed_lines`, `_store_ai`, `embed_catchup`.
- **10-vs-10 description-quality comparison: NOT YET DONE.** Counsel flagged this as desirable evidence for the choice. It requires generating ~10 agy and ~10 hydrogen descriptions for comparable content. Until it exists, the provider choice is the **final small decision** — present it once, with the above framing, and do not re-ask.

## 4. What is not being done without your word

Not buying a key, not switching the daily provider, not cutting scope — all are yours (D-062). Nothing about the code needs changing for the drain; the queue, gate, attempt ceiling, terminal state and requeue button are live.
