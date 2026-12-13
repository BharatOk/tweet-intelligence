# Product Intent & MCP Contract

Owner: the *why* behind the retrieval layer. Read this before changing anything in
`research.py`, `manifest.py`, `mcp_research_tools.py`, `vector_index.py` or `search.py`.

Source: Bharat's own words in the Claude conversation that produced the layer
(shared 2026-11-18), plus Claude's delivery notes. This file records intent, not
implementation status.

---

## 1. What the archive is for (his words)

> "A database with semantic search and appropriate embeddings. What I want to do with it
> is for just GTM related use for many kinds so that autonomous agents like Claude Code ...
> can do my GTM delegated work for me based on the latest ideas from the experts that I
> follow on YouTube and X."

So the archive is **input to delegated work**, not a reading surface. The consumer is an
agent he already runs. If an agent cannot take a real GTM problem and work it from this
data, the project has not delivered, however good the archive is.

## 2. The worked example that defines "good enough"

> "Let's say a specific campaign has a 0.6% (very low) reply rate. I just tell you in Claude
> Code to figure it out using my browser and the MCP tool to get all the related data for
> this specific problem ... This tool should be the best tool for Claude to search and get
> all the relevant data, the exact specific and good amount of data needed for any specific
> problem, from X and YouTube."

Two halves, both required:
- **Coverage** - the right material is reachable: list quality, targeting, offer, copy,
  subject line, deliverability, cadence, benchmarks. Spans tweets, threads, X Articles and
  YouTube transcripts, because the experts split across all four.
- **Restraint** - "not so much data that Claude's context window gets unnecessarily filled
  with hundreds of thousands of tokens accidentally of irrelevant data."

This is the single constraint that shaped the whole layer. A tool that returns the right
answer as 100k tokens has failed just as badly as one that returns nothing.

## 3. The contract that follows from it

Claude's own framing of the defect it was fixing:

> "Your MCP server was built to search and then dump whole documents.
> `get_video_transcript` can put 100k tokens into Claude's context, and `search_*` returns
> one excerpt per parent with no budget."

The replacement is three verbs, and they are the product:

1. **`search(queries[])`** - tables of contents only, no passage text (tweets are their own
   row). Each row carries relevance, estimated token cost, a description and a ref. Threads
   show the first tweet plus one AI sentence; articles show an AI summary; videos show Topic
   Boxes with exact timestamp ranges. Near-duplicates are hidden; the same item across
   queries is flagged.
2. **`pull(refs[], budget)`** - many refs in one call under one total budget. A chunk shared
   by several refs is paid for once. Over-budget items are truncated fairly and listed.
3. **`narrow(refs[], question)`** - re-ranks what the agent already holds against a new
   sub-question, with zero database queries when the index is warm.

`research` (one-shot evidence pack, 1-8 angles, hard token budget, per-source and per-author
caps, dedup, timestamped YouTube links) predates the three verbs and remains the one-call
path. `read_source` expands a ref with context and a cursor. `related_content` finds
agreement or contradiction. `list_experts`, `whats_new`, `archive_status` cover who is in
the archive, what is recent, and what is missing.

`docs/gtm-agent-playbook.md` is the agent-facing version of this workflow.

## 4. Content rules he set for what appears in a manifest

These are his instructions, not Claude's preferences.

**Short posts (380 characters or fewer).** Sent to the LLM in budget-sized batches (up to
150 posts per request as of 2026-11-18; his directive: "minimum number of requests are
made"), every result keyed by the id that was sent. Strict JSON,
one verdict each: `keep`, `ad`, or `story`. Rejected categories, in his words:

> "pure advertisement with no actionable info at all" and "personal, or even general
> business story or a joke with no business related specific actionable info at all".

- A rejected post **never appears in any manifest**, but he must still be able to see it in a
  dedicated tab of the extension (`GET /v1/rejected-posts`, with a restore endpoint).
- A post the model omits or garbles is retried later, never guessed.
- A kept post gets an LLM-written description of the specific tactics, numbers, tools and
  problems it contains. **That description is the manifest description column - exact tweet
  text no longer appears there.**

**Long posts (>380 chars), whole threads (2+ tweets), X Articles.** All treated the same:
one detailed description covering topics, specific problems, solutions, tools and numbers.
A thread's members are not described one by one. Manifest rows show the description, never
exact text.

**Why descriptions exist at all.** His reasoning:

> "the input limit on the MiniLM model ... is around 150 to 200 words, so I don't understand
> how that similarity threshold or embeddings can be trusted when the similarity ... has to
> be based on content of the entire X article or entire X long post, not just their beginning."

The answer that was built keeps both: content chunks stay embedded as before, and the
description gets short extra vectors - one for the description, one per line such as
`Problem: ...`, `Tool: ...`, `Solution: ...` - because MiniLM handles short lines well.
Video Topic Box descriptions get vectors too. Every extra vector resolves back to its parent
post, thread, article or box, so a manifest shows one row per item.

**Topic Box refs.** One `@box:bN` ref returns the whole box as text in a single response,
plus neighbouring context up to the topic edge or ±2 minutes. Chunk refs (`#37`) only appear
for videos whose boxes have not been built yet.

## 5. Decisions Claude left to him

- **Unclassified posts stay visible** with a marked fallback snippet, so nothing is
  invisible while the LLM is off or failing. The cost: a not-yet-classified ad can show
  briefly. Hiding them instead is a one-line choice.
- **Backlog cost.** The existing archive gets classified on the first pass; Gemini cost and
  time should be checked before enabling broadly.
- **Renamed layers.** `thread_summary` and `article_summary` became `short_tweet` and
  `detailed_description`; any UI built against the old names must switch.

## 6. Known gaps in the layer itself

- **Author weighting.** Implemented Wave 7 (`author_weights` settings; live boost + restore proven). Unweighted by default.
  per-expert weight in settings would let him favour people whose results he trusts.
- **Topic clustering.** Implemented Wave 7 (deterministic `Topic:` grouping, proven live in the GTM loop).
- **Chunk-ref stability.** Implemented Wave 7: stable anchors survive re-chunking (anchored `pull` proven live); legacy pre-anchor refs may still drift.
  afterwards, because chunk numbering changes.
- **Ingest cost.** Semantic chunking embeds every sentence unit, so a long video takes
  longer to ingest.
- **Chunking is untuned** on real transcripts; thresholds were only exercised on synthetic
  text.
- **YouTube blocking** is the biggest reliability risk. A proxy only helps with a
  residential proxy; a `yt-dlp` fallback adds a dependency. Both were left for his decision.
- **MCP tools are synchronous** in the original server, so a cold search can block status
  checks; `mcp_research_tools.py` registers async wrappers that run off the event loop.
- **No UI for the research layer.** A "Research" box in the Library view would let him see
  what the agent sees.

## 7. How to judge a change here

Ask, in this order:
1. Does it make an agent better at the 0.6%-reply-rate problem - more coverage, or the same
   coverage for fewer tokens?
2. Does it keep a claim traceable to a stored record, expandable by ref?
3. Does it avoid putting passage text into a manifest?
4. Does it keep working when the LLM is off, the index is cold, or a video has no boxes?
