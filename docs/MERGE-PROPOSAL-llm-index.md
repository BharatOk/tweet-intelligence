# Merge proposal - Claude's newer LLM/index revisions (for the D-063 brainstorm)

Written 2026-11-18. Littlebird asked for this as a written proposal: Claude's
hunks first, my re-applied fixes as clearly labelled hunks on top, with the two
nuances she flagged called out. Nothing here is committed; the protected files
are unchanged pending the brainstorm.

Sources compared:
- `files2.zip` (Claude's later delivery, `C:\Users\mohit\OneDrive\Desktop\files2.zip`):
  `llm.py`, `llm_queue.py`, `vector_index.py`, `manifest.py`, `llm_routes.py`, `FEATURES-1-2.md`.
- `files.zip` (the earlier research-layer delivery): `semantic_chunking.py`,
  `research.py`, `mcp_research_tools.py`, tests, `gtm-agent-playbook.md`.
- The repo at `bc56243`.

---

## 1. Headline: the merge question has mostly resolved itself

The "never integrated, ~12 and ~22 lines newer" finding from the earlier audit is
**stale**. The repo now carries Claude's newer revisions. Proof by diffing the
zip against commit `1a298ab` (what was actually integrated) and against the repo:

| File | zip vs `1a298ab` | zip vs repo now | Verdict |
|---|---|---|---|
| `llm.py` | identical | 36 lines differ, all mine (brief prompt, `test`/`daily_brief` layers, retry-delay parser) | nothing of Claude's pending |
| `llm_routes.py` | identical | 1 line, mine (`thread_summary` → `test`) | nothing pending; the zip still contains that bug |
| `llm_queue.py` | 10 lines (optional `semantic_chunk_transcript` import guard) | 49 lines, all mine + that guard already present | nothing pending |
| `manifest.py` | — | 77 lines, mine (OF-176) | Claude's version is the base; no pending revision |
| `vector_index.py` | 22 lines (freshness-signature rework) | 248 lines | **already present in the repo**, restructured |

For `vector_index.py` specifically, every one of Claude's 22 newer lines is in the
repo today: `base = table[3:]`, the `ai_` cleared-row predicate
(`ai_done_at IS NOT NULL AND ai_embeddings IS NULL`), `sig[-1]` instead of
`sig[2]`, `CAST(? AS TIMESTAMPTZ)`, and the `count(*) FILTER (WHERE ai_class IN
('ad','story'))` term. They arrived in `d805d57` and `f1722cf`, restructured to
fit the 256 MB pool.

So the merge proposal is not "take his file or mine". It is **three specific
divergences** where my restructuring replaced his mechanism with a different one.

## 2. Divergence 1 - how a re-chunk is noticed

**Claude's mechanism (zip):** poll a proxy column.
`count(*) FILTER (WHERE json_exists(chunk_spans, '$[0].method'))` inside the
`transcripts` signature. A semantic re-chunk changes that count, so the next
poll rebuilds.

**Mine (repo):** `count(*) FILTER (WHERE model_name IS NOT NULL)` and
`max(model_name)`, plus an explicit `vector_index.invalidate("transcripts")`
call from `rechunk_transcript` once the rewrite returns a row.

**Why I changed it:** `array_length(embeddings) > 0` over the nested vector
column is a ~90 MB read on this archive and fails inside the pool; `model_name`
is a cheap scalar that is written with the vectors and cleared with them. But
`model_name` does **not** change on a re-chunk, so correctness now depends on the
writer calling `invalidate`. That is exact rather than heuristic, and cheaper -
but it is a coupling Claude did not have.

**Risk:** if any future writer rewrites `chunk_spans` without calling
`invalidate`, the index silently serves stale chunks. There is one writer today.

**Proposal:** keep my mechanism, and add the zip's `json_exists` count as a
second cheap term for `transcripts` only, so a re-chunk is caught even if a writer
forgets. It is one extra scalar aggregate, not the vector read. This is additive
and testable.

## 3. Divergence 2 - the fused signature became per-term queries

**Claude's mechanism:** one `SELECT` per table with all terms fused.
**Mine:** one `SELECT` per term (`_scalar`), because the fused query makes DuckDB
hold the nested vector column and every aggregate input at once, which exceeds
the 256 MB pool on a 954 MB archive.

This is exactly Littlebird's nuance (b): split queries can produce a
transiently inconsistent signature under concurrent writes.

**Analysis:** the four terms are `count(*)`, model-count, `max(model_name)`,
`max(ts)`. A write landing between two reads can only make the signature *look
changed* (spurious rebuild - cost only) or *look unchanged until the next poll*
(one `max_age=3s` window - no data loss). A silently *missed permanent* change
would require the write to land after the last read and never be visible again,
which is impossible for an append or an in-place update carrying a new timestamp.
So the worst case is a redundant rebuild, never a stale answer. I judge this
acceptable and will prove it with a concurrent-writer test rather than argue it.

## 4. Divergence 3 (found while writing this) - HEAVY_WORK starvation

Littlebird's nuance (a), confirmed and worse than a latency concern.

`HEAVY_WORK` is a single process-wide lock held by three things:

| Holder | Typical hold |
|---|---|
| LLM queue worker, per `step()` | seconds to tens of seconds |
| Vector index snapshot refresh | the rebuild |
| **Daily backup snapshot write** | **~5 minutes** (measured: 564 MB, 15:21:36 → 15:26:51 UTC today) |

`VectorIndex.snapshot()` waits up to `HEAVY_WAIT_SECONDS = 120`, then:

```python
return self._snap if self._snap is not None else Snapshot({})
```

**On a cold index that returns an empty snapshot - zero memory answers, no
error, no warning.** That is the failure class Bharat named directly: a
comfortable lie beats no answer. It is reachable whenever a search arrives while
a backup is copying and the index has not been warmed yet (a Core restart during
the backup window, which is exactly when a restart is likely to be issued).

Today's evidence that the window is real: four backup attempts at 08:11, 10:11,
10:19 and 10:26 local, each ~5 minutes, the first three failing and retrying
(`failures remain eligible for retry`); the fourth verified. ~20 minutes of the
lock held in one morning.

**Proposal (three options, in order of preference):**

1. **Never return an empty snapshot.** If the lock cannot be taken and
   `self._snap is None`, build the index anyway without the lock - the backup
   holds a read cursor on the same connection, so the memory risk is the pool,
   not correctness, and the OOM retry path already exists. Empty is strictly
   worse than slow.
2. **Separate the locks.** Backups need the pool budget; the index needs the
   same budget. But the queue worker does not need the *whole* budget for a
   network-bound LLM call - it holds the lock across a 10-second HTTP request it
   could release around. Narrowing the queue worker's hold removes the most
   frequent contention.
3. **Shorten the wait and answer honestly.** If the wait fails, serve the stale
   snapshot *and say so* in the tool response, so an agent knows it is looking at
   pre-write data. Honest staleness is acceptable; silent emptiness is not.

Option 1 is the smallest change that removes the lie and I would ship it first.

## 5. What is not in dispute

- `llm.py`, `llm_routes.py`, `llm_queue.py`, `manifest.py`: no Claude revision is
  pending. The only question is whether my additions on top are acceptable, and
  each was a named defect with a test (retry-delay parser, missing `test` layer,
  `id(db)` reuse, post-re-chunk index invalidation, queue step inside the budget
  lock).
- The research layer (`research.py`, `mcp_research_tools.py`,
  `semantic_chunking.py`) from `files.zip` is integrated and verified by 39
  edition + 31 MCP tests.

## 6. Decisions the brainstorm has to make

1. Divergence 1: keep the explicit `invalidate` and add the `json_exists` term
   as a backstop? (I recommend yes.)
2. Divergence 2: accept the per-term signature with a concurrent-writer test?
   (I recommend yes.)
3. Divergence 3: which of the three options, and is option 1 enough on its own?
4. Whether these three are one commit or three - they are independent defects and
   I would rather ship three, so a regression points at one cause.
