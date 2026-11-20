# D-082 gap fix specs — grounded prep for the D-063 brainstorm (2026-11-20)

Status: **PREP ONLY.** These are read-only, code-grounded fix OPTIONS for the seven D-082 user-level MCP gaps (OF-185..191). No protected file is changed, no method is committed, nothing is implemented. All fixes live in the D-063 protected set (`mcp_research_tools.py`, `research.py`, `manifest.py`, `search.py`, `vector_index.py`, `llm*.py`) and therefore require (a) the batched Littlebird brainstorm — LAST-only, at 2323 items or honest exhaustion — and (b) counsel >9.4 at implementation time. Non-protected workarounds that already work today are called out so they can be shipped independently.

Evidence base: `docs/OF-185-CROSS-PLATFORM-AUTHOR-REPRO-2026-11-20.json`, `docs/REPRO-OF-186-187-189-191-2026-11-20.md`, `docs/REPRO-OF-186-OF-190-timestamp-paths.md`, `docs/DIRECTIVE-D-082-TEST-LIKE-USER-NEVER-ASSUME-DONE.md`. Every locus below was read in the installed source this date.

---

## OF-185 — unified cross-platform author identity

**Live gap (repro):** the same real person is two archive authors — `@ENowoslawski` (X, 32 posts) and `@ericnowoslawski` (YouTube, 45 transcripts). `research(author="Eric Nowoslawski")` → `AMBIGUOUS_AUTHOR: candidates @ENowoslawski, @ericnowoslawski`; each handle returns ONE platform only. A user asking "everything by this person" must make two calls and stitch manually.

**Root cause (verified):** `search.py:327 resolve_author_filter()` reads the `authors` table and matches handle/name/aliases after casefold+`@`-strip; the two platform handles are two rows with distinct `author_id`s and no canonical link, so a name matching both returns `ambiguous=True`. `manifest.py:83-89 _mask()` applies `snap.author_id == res["author_id"]` — one id, one platform. `list_experts()` (`mcp_research_tools.py:88`) lists each handle separately.

**Fix options for Littlebird (choose one, do not commit now):**
1. **Canonical-person table / `canonical_author_id` column** linking the two rows; `resolve_author_filter` returns the set of linked ids; `_mask` applies `snap.author_id IN (...)`. Richest, needs a schema migration + a mapping source (name/alias heuristic or curated). Highest quality, highest cost.
2. **Alias-based grouping without schema change**: add the YT handle as an alias of the X author row (or vice versa) and change resolution to collapse aliases to one id. Cheaper, but the `authors` rows are per-source and collapsing could break source-specific counts/metrics — needs verification that nothing keys on the separate rows.
3. **Tool-level orchestration only (non-protected surface)**: teach `research()`/`list_experts()` docstrings + a new `author_all` helper to fan out one call per resolved candidate and merge packs. Does not touch the mask logic; leaves the identity model unresolved but removes the user-facing stitch. Lowest cost, least "correct" — a bridge, not a fix.
4. **Status quo + honest error**: keep `AMBIGUOUS_AUTHOR` but make the message list the candidate handles WITH their platforms and counts so the user can make two informed calls. Already partly there; improves honesty, not capability.

Cross-cutting: `per_author` cap (`research.py:64`) must be interpreted per canonical person, not per platform row, in options 1/2, or the two platforms compete and one voice is throttled.

## OF-191 — `kind=` vocabulary is undocumented and asymmetric

**Live gap (repro):** `research`/`search` accept `tweet/article/video/youtube` but error generically on `x`, `x_post`, `all`, and any invalid value (`Error executing tool`, no suggestion); HTTP `/v1/search` accepts `all`. The tool docstring lists only `'tweet'|'article'|'youtube'`.

**Root cause (verified):** `research.py:38-39 KINDS` maps only `tweet/tweets/thread/article/articles/youtube/video/videos/transcript/transcripts` (→ `tweet|article|youtube`); `manifest.py:79-81` raises `ValueError("kind must be tweet, article, or youtube.")`. No alias for `x`/`x_post`/`all`; the error never lists the accepted set. MCP surfaces the ValueError as a generic tool error; the HTTP surface has its own path, hence the disagreement.

**Fix options:**
1. Extend `KINDS` with `x`/`x_post`→`tweet` and `all`→`None` (no filter), and make the ValueError message list the accepted values. One-line data fix + better error; resolves the common natural inputs.
2. Add a `kind_values()` discovery tool (or a line in every tool docstring) that prints the exact accepted vocabulary, so users never guess. Pairs with option 1.
3. Reconcile the MCP and HTTP surfaces to one shared vocabulary constant so `all` behaves identically everywhere.

## OF-186 — box enumeration + fetch-by-timestamp

**Live gap (repro):** `pull(youtube:ID@box:b9)` works (verbatim 53:36-59:43 box) — a non-protected fetch-by-ref workaround already available. But `@5:54` timestamp-form ref → `(no saved transcript)`, and no tool lists a video's boxes. `#N` numeric indexing works.

**Root cause (verified):** `mcp_research_tools.py:148-150 pull()` resolves refs from manifests (`@box:bN`, `#N`); the ref parser has no timestamp form and no enumerate-routing. Boxes exist in the data model (`llm.py:345-358` builds them) but are only discoverable via a prior `search()` manifest row.

**Fix options:**
1. New registered tool `list_boxes(video_id)` returning `{box_id, description, start, end}` — read-only, non-protected helper over existing topic-box data; ships without the D-063 gate if it only reads the DB via the existing read path.
2. Extend `pull()` ref grammar with `@HH:MM` / `@SSs` → resolve to the box whose `[start,end]` contains the timestamp. Touches the protected ref parser (gate).
3. Both — enumerate first (option 1, cheap, non-protected), timestamp fetch second (option 2, gated).

## OF-187 — extractive vs abstractive rows are unlabeled

**Live gap (repro):** a manifest row's `desc` is a model-written third-person summary (`Q1.2 ... "Outbound volume negates luck through a monthly setup of 50 Porkbun domains..."`) while `pull()` of the same `@box:b9` returns verbatim transcript (`[53:36-59:43] >> coldo infrastructure right...`). Nothing marks the summary as a summary; a user citing the manifest desc as "what he said" would mis-cite. Source-kind labels (`X post`, `YouTube topic`, `X Article`) do not convey this.

**Root cause (verified):** descriptions are LLM-generated (`llm.py` DETAILED_PROMPT / box prompts); `manifest.py:206` sets `desc=box["description"]` with no provenance field. The manifest schema has a TYPE label for source kind only.

**Fix options:**
1. Add an explicit `desc_is` / `provenance` field to each manifest row with values `verbatim` | `AI-summary`, set by construction (`box`/thread/article descriptions are AI-summary; any verbatim span is verbatim). Render it in `format_pack`/manifest. Protected schema change (gate).
2. Ratchet in the doc layer only (non-protected): update `docs/gtm-agent-playbook.md` so agents treat every manifest `desc` as a summary and always `pull()` before quoting. Already partially done for OF-190; generalize. Zero code risk, relies on agent discipline.
3. Both — label in schema (option 1) AND document the precaution (option 2). Preferred for citation integrity.

## OF-189 — videos with NO Topic Boxes (refutes "no boxes" claim)

**Live gap (repro):** the original "NO boxes on the 69-Minute videos" claim is NOT reproducible — `nofbCndcUno` has boxes #0/#1/#2/#3/#10. The real gap: other long videos fell back to numeric segments because Topic Boxes were never built — manifest says `(segment; Topic Boxes not built for this video)` (`ww0umCkadco`, `O5ymq1UoPVk`).

**Root cause:** those videos' LLM topic pass did not complete / was not queued; retrieval degrades to raw segments. This is a coverage/pipeline backlog, not a retrieval-code defect. `archive_status()` (same session): transcripts complete=843; video transcript status complete=834, pending=75, captions_disabled=6, failed=3, no_matching_language=1.

**Fix options:**
1. Queue a Topic-Box build for the specific no-box long videos through the existing LLM queue worker (operational, not a protected-code change); verify boxes appear and re-check the manifest label.
2. Add an honest `boxes_pending` marker to the manifest for such videos so agents know the segment fallback is provisional.
3. Leave as a documented coverage gap (already honest in the manifest text) — lowest priority.

## OF-190 — timestamp granularity differs by path (non-protected half DONE)

Status: `pull()`-as-authoritative rule already added to `docs/gtm-agent-playbook.md` + `docs/REPRO-OF-186-OF-190-timestamp-paths.md` (non-protected half complete). Remaining: manifest rows show start-only timestamp while `pull()` returns the full `[start-end]` range. Fix option: carry the full range into the manifest row (protected `manifest.py`), or keep the doc-layer rule and treat the manifest timing as approximate.

## OF-194 — research() weak-coverage caveat missing (filed per counsel 9.5/10)

**Live gap (repro):** `research(questions="qzxwv potato umbrella quantum banana")` -> confident `EVIDENCE PACK ... rel 1.0` on sweet-potato/Taiwan snippets, no caveat. Same `search()` -> `best sem 0.41` + `WEAK COVERAGE ... reword before trusting these rows.` Honesty/trust asymmetry (D-059/Area E); not data loss.
**Root cause:** `research.py:195/223` `score=fused/top` (best always 1.0 by design); `format_pack()` (:229-258) prints no caveat, while `manifest.py:36-39/418` states it in words. Commit `3b1e6d1` fixed search/manifest only; `research.py` never fixed. OF-145 (CLOSED) is the search-side row.
**Fix options for Littlebird (choose one, do not commit now):**
1. Add `best_sem` absolute score to the research result and have `format_pack()` print the same `WEAK COVERAGE ... reword before trusting these rows.` line as manifest.py (preferred — mirrors the proven search behavior, honest).
2. Document-only (already shipped as the non-protected playbook mitigation); accept the asymmetry.
**Non-protected mitigation LANDED:** `docs/gtm-agent-playbook.md` tells agents `rel` is rank-within-query, confirm with `search()` `best sem`/WEAK COVERAGE before trusting. Row stays OPEN.

## Gaps 8-10 (OF-192/OF-193/OF-194) — fold into the final prompt

OF-192 (read_source ignores @box), OF-193 (related_content ignores @box) and OF-194 (research weak-coverage) were filed AFTER this prompt was drafted. Their fix options live in `docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md` (OF-192/193) and this file (OF-194). When the LAST-only batched question is actually sent (exit conditions 1-7 met), append these three as items (8)/(9)/(10) — do not send a partial series (D-056). Non-protected mitigations for all three are already live in the playbook; rows stay OPEN pending the protected fixes.

## Batched Littlebird brainstorm question (ONE prompt, D-056; send LAST only)

> On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me- Seven real MCP-tool gaps were found by Bharat testing the product as a user and reproduced live (evidence: docs/DIRECTIVE-D-082-..., docs/D-082-GAP-FIX-SPECS-..., docs/OF-185-...json, docs/REPRO-OF-186-... and REPRO-OF-186-OF-190...). All fixes are in the protected MCP/retrieval/manifest set. For each gap below, judge what "done" looks like and which option best serves an agent working unsupervised from this archive; do not minimize cost at the expense of citation integrity or cross-platform completeness: (1) same person is two author rows on X/YouTube — canonical identity vs alias collapse vs tool-level fan-out? (2) `kind=` vocabulary undocumented and asymmetric with the HTTP surface — shared vocabulary + discovery? (3) no box enumeration / no fetch-by-timestamp — which of enumerate-first / timestamp-ref grammar? (4) manifest descriptions are unlabeled AI summaries vs verbatim pull — schema provenance field + doc precaution? (5) some long videos have no Topic Boxes — queue a build vs mark pending? (6) manifest start-only timestamps vs pull full range — carry full range or doc-rule? Also: which of these are worth doing at all versus honest documented gaps, and what order maximizes the "does this replace me opening X?" test? Give a decision per gap with reasoning and any risk you see in the code-locus choices above.

## What is already shippable without the gate

- OF-186 `list_boxes(video_id)` helper if it reads only through the existing read path (verify D-051/D-054 scope before touching).
- OF-187/190 doc-layer "manifest desc is a summary; `pull()` before quoting" rule — `docs/gtm-agent-playbook.md` already updated for OF-190; extend to all summary-bearing kinds.
- OF-185 better `AMBIGUOUS_AUTHOR` message listing candidate platforms/counts (small, protected `search.py` — still gated, but low-risk).
