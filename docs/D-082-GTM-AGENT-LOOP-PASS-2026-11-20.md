# D-082 user-level PASS — full real-GTM agent loop through the MCP chain (2026-11-20)

Purpose: Bharat's own one-sentence product test — "does this replace me opening X?" — applied to a real campaign problem through the registered `tweet-intelligence` MCP tools only. Read-only; no protected code, Core, DB or browser touched. This is a POSITIVE proof (the chain works); it is NOT an ObservedFailures row and does not affect D-081.

## The question (his worked-example class)

> "our cold outbound reply rate is 0.6 percent and prospects say the offers are generic; what specific changes do the experts I follow recommend"

## Chain executed and observed

1. `research(questions=q, max_tokens=3200, per_author=3)` → `EVIDENCE PACK | 16 passages, 15 sources, 9 authors | ~3154/3200 tokens`. Spanned X and YouTube, with verbatim snippets, `ref:` ids and direct URLs (e.g. `youtube:Bn88FvvflW8:en:True#118` @1:02:23, `tweet:2109370768479883351` @bretonwill, `tweet:2122816821761876072` @NickAbraham12). Token budget respected.
2. `search(queries="low reply rate generic cold email personalization", rows_per_query=5)` → MANIFEST `5 rows | best sem 0.75 | 11 duplicate rows hidden`, each row with rel/token cost/source-kind/author/date/AI description and a citable `ref` (e.g. `thread:2122435991973532013`, `youtube:M-fEEXAhorc:en:True@box:b5`). No passage text leaked into the manifest.
3. `pull(refs=[tweet:2109370768479883351, thread:2122435991973532013, youtube:...@box:b5], budget=3600)` → full verbatim content with an HONEST truncation notice (`truncated (over their share) ... re-pull them alone with a larger budget`). The bretonwill post returned complete (~full "offer is the ceiling" text: 4 offer tiers, PTL benchmarks, no-brainer = free front-end + risk reversal + proof in PS).
4. `related_content(ref="tweet:2109370768479883351")` → `5 passages, 4 sources, 3 authors`, surfacing corroboration from @coldemailchris (offer-first, "the order is offer, then targeting, then copy"; offer test criteria) and an X Article with the contacts-per-lead test. Cross-source agreement, not a monoculture.

## Answer the chain supports (all sourced)

- **0.6% is roughly average, not a crisis**: US cold outbound ~0.5-1% reply rate overall (GTM Talks box), 4-5% is "very good" (Reply/Youtube panels). So the user's benchmark expectation should be recalibrated.
- **The offer is the ceiling, not the list or copy** — two independent experts corroborate (@bretonwill 3.5M+ emails/mo; @coldemailchris offer-first). Fix order: offer → targeting → copy.
- **Generic AI personalization actively underperforms** (itsjacobbreton thread, 4,055 scripts / 1,160 campaigns): generic AI openers 0.27% vs first-name ~10% vs verified business variables 14.5%. Directly answers "prospects say the offers are generic."
- **Concrete no-brainer recipe**: free front-end value + risk reversal + checkable proof in the PS; CTA "want the free audit?" over "got 15 minutes?"; test 3-5 offers with 1,000+ sends each, contacts-per-lead <500 as the bar.

## Verdict (honest)

The registry tools together let an agent answer a real GTM question with sourced, cross-checked, verbatim-traceable material and honest budget/truncation signalling — without opening X. This is a genuine PASS of the core product thesis for this query class. It does NOT prove every workflow (the OF-185..191 gaps still stand — cross-platform author identity, box enumeration, abstractive labelling, kind vocabulary, box coverage). It prepares exit condition #2 (Bharat's judgment of the refs on one full real-GTM loop) with a concrete worked example; only HE can rule on that condition (D-062/D-064).
