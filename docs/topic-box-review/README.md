# Topic Box prompt — review samples (D-092 build mode)

Generated 2026-11-22 via local **opencode CLI** (`opencode/big-pickle`, hydrogen-class),
per D-092 SPEC 4 ("during build, route LLM work through local opencode; Gemini API
reserved for after project + backlog"). These are **review samples only** — the
Topic Box prompt has NOT been applied to the full backlog, and no project source,
DB, queue, or Core state was modified.

## What to judge

Whether the current Topic Box prompt produces the right granularity:
- **not** many micro-topics (one per chunk / trivial labels), and
- **not** one broad "sales" bucket that hides findable detail.

The current prompt is copied verbatim at the bottom of this file.

## Samples (5 videos, all 100% chunk coverage, 0 missing)

| File | Video | Chunks | Topics | Topics/chunk |
|---|---|---|---|---|
| `_1f-o0nqpEI.txt` | Lex Fridman #459 — DeepSeek/China/OpenAI/NVIDIA/xAI/TSMC/Stargate | 638 | 39 | 1 / 16.4 |
| `jlOjM7pQSEY.txt` | How I Get 8M+ Leads Using Claude Code (Taylor Haren) | 46 | 13 | 1 / 3.5 |
| `5OXWqY6l8vc.txt` | How To Bootstrap A New Company To $1M (Nick Abraham) | 46 | 11 | 1 / 4.2 |
| `4jG4kKFpo4I.txt` | 10,000 Cold Emails A Day Setup (Christian Plascencia) | 46 | 10 | 1 / 4.6 |
| `laJNhfk5JWQ.txt` | Claude Code Runs My $200k/mo Business (Taylor Haren) | 42 | 15 | 1 / 2.8 |

Two files per video:
- **`{id}.FULL.txt` — READ THIS ONE.** Each topic shows its one-line description
  followed by the **full joined transcript text of every chunk it covers** (with
  timestamps). This is what to judge — you can read what each box actually contains
  without hunting chunk IDs.
- `{id}.txt` — compact index: description + chunk IDs + counts (for reference).

Both have 100% chunk coverage (0 missing).

## Note on the 638-chunk video

The single-pass prompt worked (39 specific topics, full coverage), but the model's
first response included prose before the JSON and had to be JSON-extracted. At this
size the model can also time out / truncate — which is why the queue's windowed
topic-box path exists. The granularity here is the thing to judge, not the transport.

## Current Topic Box prompt (verbatim, from `backend/tweet_intelligence/llm.py`)

```
You are indexing one long video transcript for a research archive used by sales/GTM agents.
Video: {video_title} (channel: {channel})

The transcript is split into numbered chunks (with timestamps). Read ALL of them, then decide how many DISTINCT
topics the video really contains (no preset number). For each topic write ONE specific one-line description of what is
actually said (concrete claims, tactics, numbers; never a generic label like "Introduction" or "Tips").

Rules:
- Assign every chunk to one or more topics. A chunk that touches two topics belongs in BOTH. Never force-fit.
- Chunks of the same topic that are far apart in the video belong in the same topic.
- Write each description as ONE complete sentence of at most 45 words, ending with a full stop. Never leave one unfinished.
- Every chunk id must appear in at least one topic. Anything truly unclassifiable goes in a topic whose description
  starts with "Unclassified".
Return ONLY JSON: {"topics":[{"description":"...","chunk_ids":[0,1,2]}]}
```

## Next step (per your instruction)

You judge the 5 files. If the granularity is right, give the go-ahead and I fill the
full backlog using this build-mode opencode path. If it needs changing, tell me how
(e.g., target topics-per-chunk, merge threshold, description length) and I regenerate
a fresh sample set for your approval before any full fill.
