# GTM research playbook for agents (Claude Code / Claude Desktop)

Paste this into the project's CLAUDE.md. It tells an agent how to use the Tweet Intelligence MCP tools
without flooding its context.

## What the archive is
Posts, threads, X Articles and YouTube transcripts from experts Bharat follows. It is **expert opinion**,
collected passively. Archived does not mean endorsed or true. Media in posts is not read.

## Workflow for any GTM problem (e.g. "campaign X has a 0.6% reply rate")
1. **Frame**: write 3-6 *specific angles* of the problem (list quality, targeting, offer, copy, subject line,
   deliverability, follow-up cadence, benchmarks). Do not search the raw problem statement only.
2. **Search (manifests, no content)**: call `search(queries=[...angles...])` - one labeled table of contents per angle (relevance, ~token cost,
   description, ref; videos show Topic Boxes with timestamp ranges). Choose rows by value per token, then **pull** them all in ONE
   `pull(refs=[...], budget=...)`. (`research` still exists as a one-shot evidence pack; prefer search -> pull.)
   When the problem narrows mid-task, `narrow(refs=[...already seen...], question=...)` re-ranks what you hold: high = read it, all low = search again.
3. **Check coverage**: if thin or one-sided, call `list_experts` and re-run with `author=`, `kind=`, or
   `days=` (use `days=90` for "latest thinking"). Call `archive_status` before concluding "nobody said anything".
4. **Go deep only where it matters**: `read_source(ref)` on the 2-4 most relevant refs. For YouTube it starts at
   the matching moment. Follow `more:` cursors only if still useful. Never read whole transcripts by default.
   **Timestamps:** the manifest's `at` value is a coarse navigation hint (often start-only); trust the `[start-end]`
   cue ranges returned by `pull()` / `read_source()` as authoritative and cite those exact ranges (OF-190).
5. **Cross-check**: `related_content(ref)` to see whether other experts agree or contradict.
6. **Diagnose with the campaign's own data** (the user's browser/tools), then map findings to expert guidance.
7. **Deliver**: separate (a) what the data shows, (b) what experts recommend, with attribution (name, date, ref/link),
   (c) where experts disagree, (d) your recommended actions ranked by expected impact and effort. Say what
   the archive did not cover.

## Rules
- Prefer agreement among independent experts over any single post; flag single-source claims.
- Weigh recency (tactics decay: deliverability and platform rules change fast).
- Quote sparingly; cite refs/links so Bharat can verify.
- Keep each tool call's output small; ask for more only after reading what you have.
- Cite a timestamped passage from the pulled text (`pull`/`read_source`), not from the manifest summary; whole-video
  (`#N`-less) rows can be abstractive, so confirm the cited words are verbatim before attributing them (OF-187/OF-190).
- Tools: research, read_source, related_content, list_experts, whats_new, archive_status
  (plus the legacy search_* / get_* tools; avoid get_video_transcript, which returns the entire transcript).
