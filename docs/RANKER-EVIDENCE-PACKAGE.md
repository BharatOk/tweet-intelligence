# Ranker evidence package - for the D-063 brainstorm (Littlebird + Claude)

Written 2026-11-18 for the required brainstorm under **D-063**. Nothing in this
document proposes a code change to a protected file; it is the evidence the
brainstorm needs to decide one.

Protected set (D-054/D-063): `mcp_research_tools.py`, `research.py`,
`manifest.py`, `vector_index.py`, `search.py`, the `llm*.py` layer.

---

## 1. The failure as Bharat experiences it

His test for the whole product is "does this replace me opening X". The retrieval
layer failed that test in the most direct way possible: it answered X questions
with YouTube.

Live `POST /v1/search`, 2026-11-18, his own three questions, `limit=20`:

| Question | Result before any fix |
|---|---|
| what's working in cold email right now, with examples | 11 youtube, 6 thread, 3 tweet - and the single best semantic match in the whole archive (a tweet, `semantic_rank=1`) came 7th, behind a video at `semantic_rank=5` that merely also had a keyword hit |
| how are agencies pricing cold email retainers | 16 youtube, 2 article, 1 thread, 1 tweet |
| what did they say about deliverability and inbox rotation | **20 youtube out of 20**, zero tweets |

The third question is the one that matters most: deliverability and inbox
rotation is exactly what the practitioners he follows write about *on X*. A
20/20 video answer to that question is the product misrepresenting his niche.

## 2. The archive is not the problem

- 1,293 stored tweets, 31 articles, plus threads and video transcripts.
- `kind=tweet` on the same query returns four relevant tweets. So the content
  exists, is embedded, and is retrievable - this is ranking, not capture.
- For the deliverability question, the same query matched **174 tweets, 119
  threads and 28 articles** at candidate generation while returning zero of
  them.

## 3. The four mechanisms, each confirmed from live `rank_components`

1. **Global branch cap.** `branch_ranks` cut each branch at 100 *sources* in
   score order. A video-heavy archive takes every slot, so the other kinds get
   no rank at all and no later stage can recover them. Structural, not a bias.
2. **Max-over-chunks.** A document's semantic score is the max over all of its
   chunks. A two-hour transcript with hundreds of chunks beats a single-chunk
   tweet almost every time. Length wins, not relevance.
3. **Fusion weighting.** `0.3/(60+kw_rank)` at keyword rank 10 is larger than
   `0.7/(60+1)`, the semantic branch's rank-1 score. One keyword hit outranks
   the entire semantic branch.
4. **No content-hash dedupe.** Six identical thread rows ("If you want to learn
   cold email for free you should watch my youtube:") occupied ranks 14-20 of
   the first query.

## 4. What has already been changed, and under what authority

Mechanisms **(1)** and **(2)** are fixed at the point where the loss happened, in
commits `31eb81b` and `14c7b36`. This landed **31 minutes after D-063 was stated
to Littlebird and before it reached this session** - recorded as a known breach
in `project intelligence.md`, disclosed here rather than reverted unilaterally.

- `search.py`: `branch_ranks` became module-level `_branch_ranks`, giving every
  kind present a floor of `max(2, 100 // (kinds * 5))` slots before the rest
  fill in score order. Alternate caption tracks still collapse to one slot.
- `manifest.py`: `_chunk_order` gives every family its own head beyond the global
  top 80; `_select_balanced` reserves a per-family floor of the row budget,
  guarded by `WEAK_FAMILY_REL = 0.35`; the score-ordered pool cap that dropped
  every post before the balancer ran is gone.

Deliberately **not** touched: (3) fusion weights, (4) content-hash dedupe.
Separate defects with their own evidence; changing them in the same commit would
have made the measurement unreadable.

## 5. Measured state after the change (live Core, restarted while idle)

MCP `search` over SSE - the surface his agents actually use - 8 rows per query:

| Question | Rows |
|---|---|
| what's working in cold email | 5 video segment, 2 X post, 1 X article |
| agency pricing retainers | 4 video, 1 post, 2 article, 1 thread |
| deliverability and rotation | 3 video, 2 topic box, 2 post, 1 article |

`/v1/search` returns all four kinds on all three questions. Zero video-only
results on either surface. 554 tests pass, including five new regression tests
that pin the behaviour.

**Honest limit:** every query is no longer single-kind, but not every family
appears in every query. Deliverability returns no article because the best
article scored 0.24 of the top video and the guard refuses to reserve a slot for
it. That is the intended trade-off - coverage is worth a slot, junk is not - and
the guard is the first thing to lower if a real question ever misses a family
that genuinely has material.

## 6. What the brainstorm has to decide

1. **Keep or revert** mechanisms (1) and (2) as implemented. My position: keep.
   They are floors, not rewrites; they cannot make a bad row good, only make a
   missing family reachable. Evidence above.
2. **Mechanism (3), fusion weighting.** The arithmetic is not in dispute; the
   question is what the right weighting is when a keyword hit and a semantic hit
   describe the same passage. A similarity-aware fusion (weight by the actual
   score, not the rank) is the candidate; rank-only fusion is the defect.
3. **Mechanism (4), content-hash dedupe.** Six identical rows are noise in a
   manifest. Collapsing them by content hash is cheap and safe, but it changes
   what a count means, so it is a separate decision.
4. **Ranking within a family.** Still unjudged. The right test is not a query
   list, it is a real GTM problem worked end to end - which now exists:
   `tools/agent_loop_check.py` walks `search -> pull -> narrow -> follow-up` on
   his own 0.6% reply-rate example for ~5,000 tokens, and the judgement of
   whether the eight chosen refs were the right eight is his, not a test's.

## 7. Evidence files

- `ObservedFailures.md` OF-176 - full mechanism evidence, the fix, the
  verification, and the two retracted claims.
- `docs/AGENT-LOOP-LIVE-2026-11-18.txt` - the end-to-end loop transcript.
- `tools/agent_loop_check.py` - re-runnable against a live Core; exits non-zero
  on an empty step, a single kind, or a pull that overruns its budget.
