# Work Area E - retrieval-mcp

> **Unified Authoritative Work Area Document** (merged from `E - retrieval-mcp (intelligence).md` + `E - retrieval-mcp (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 — Wave 71 `2d7d0dbc` Shipped → Loop 12 In Progress, `D-118`–`D-122`, `D-128`, `D-129`):**
> - **Loop 11 Certified (`abe600d6`, `8.8/10`, 0 P0s) → Wave 71 (`2d7d0dbc`):** `D-122` stateless Streamable HTTP `POST http://127.0.0.1:3011/mcp` (`MCP-Protocol-Version: 2025-03-26`, `GET -> 405`, `DELETE -> 200`, `OPTIONS -> 204`, **32 tools**, 91/91 param descriptions) + stdio fallback `bin/ti-mcp.exe` (`18.39/21.89 MiB` WS/Priv); `ti-core.exe` IDLE `0.0 MiB / 0.0%`. Wave 71 shipped `DailyBrief`/`BriefBundle` raw `RT @` filter, `CampaignDiagnose` Section 5 YT `authorCap` via `CuratedXForYT`, `ti-bridge` caller `Origin` forwarding, `research` `<0.15` `NotShown` exclusion, and unit tests.
> - **Planned Unified Retrieval (`D-128` v1.1 + `D-129` v1.0):** Extend FTS5, `extra_vecs`, Vision media summaries, and MCP tools (`research`, `search`, `pull`, `read_source`, `expert_dossier`, `trending_topics`, `archive_status`) to unify **100% Cloud X Bookmarks** (`D-128`, `origin/cloud-x-feed:bookmarks_feed.json` → `ti-core.exe sync-cloud` with `is_bookmarked=1`, preserved past watchlist pruning; Brave polling REJECTED) and **Cloud LinkedIn Experts** (`D-129`, full untruncated posts + multi-image carousels, Work Area `J`).
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area E's durable record. Root: `project intelligence.md`. Sibling: `work areas/E - retrieval-mcp.md`.
Intent: `docs/PRODUCT-INTENT-MCP.md`. Evidence: `docs/EMBEDDING-*`, `docs/LLM-LAYER-LIVE-2026-11-18.json`, `docs/AGENT-LOOP-LIVE-2026-11-18.txt`.

## 1. Standing directives & user standards (area-scoped)

- **D-031 [embeddings] (E).** Verify parents, spans, pinned model and cross-kind semantic retrieval. Reject placeholders and shared-token coincidence as proof.
- **D-051 [claude-scope] (global).** Claude-authored files are outside transformation; surgical defect fixes only, and only when extremely confident.
- **D-054 / D-063 [mcp-layer] (E, global).** `mcp_research_tools.py`, `research.py`, `manifest.py`, `vector_index.py`, `search.py` and the `llm*.py` layer are the most sophisticated part of the project. Never transformed. A change is surgical, targets a named defect, and must be brainstormed with Littlebird first; she is the only endorser. Claude is removed from the pipeline permanently.
- **D-059 [product-is-mcp] (global).** The product is the local MCP server as his agents' intelligence layer. An automated daily brief is not wanted; the brief is parked, not deleted (see root D-059 amendment).
- **D-060 [manifest-content-rules] (E).** A manifest never shows exact post text - it shows an AI description. ≤380-char posts are classified keep/ad/story; pure ads and personal/general-business stories with no actionable info are rejected to the rejected-posts tab. Long posts, threads (2+) and X Articles get one detailed description each. Embeddings = content chunks + short description-line vectors.
- **D-061 [one-ref-per-box] (E).** One ref returns one whole Topic Box as text in a single MCP response. Chunk refs only as a fallback for videos without boxes.
- **D-056 / D-058 [advisor] (G).** One complete batched advisor prompt per exchange; a long advisor chat gets a new chat.
- **D-062 [agent-owns-operations] (global).** Tuning, ordering, restarts and "good enough" are the agent's decisions. Model and spend are his.

## 2. Area overview (his terms)

One thing, and it is the reason the project exists: his own desktop agents connect to the local MCP server and can intelligently search this archive and autonomously work from it on his behalf - an answer drawn from his archive the way an assistant answers from memory, short, sourced, expandable, never a wall of context.

He corrected the earlier framing on 2026-11-18: an automated daily brief is not wanted (D-059).

## 3. What "Done" looks like to him & how things are supposed to work

This is what everything else exists to feed, and he has said what it is twice: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library," and "I don't want the harness. I want the app." Done has three faces.

- **The agent, unattended.** He points an agent he already uses at the local MCP server with a real GTM problem - his own example is a campaign at a 0.6% reply rate - and the agent can work it end to end: frame angles, `search` for tables of contents, `pull` the best refs under one budget, `narrow` as the question sharpens, `read_source` only where it matters. Full coverage across tweets, threads, X Articles and long videos, and no context flooded with irrelevant tokens.
- **The answer.** He types "what's working in cold email right now, with examples" into his agent and gets a tight, sourced answer drawn from his own archive - intent decomposed into a search cone, budgeted evidence, minimal context pollution, sources expandable on demand. A question about what people are saying does not come back as twenty videos and zero tweets when 174 tweets match.
- **The trust bar.** An answer is trustworthy only if every citation resolves to a real stored item. The model can never invent a source, and an answer that cannot be verified says so instead of guessing. Placeholder vectors or shared-token coincidence are never proof.
- What embarrasses him: a "SEARCH ERROR" greeting him, a 470-item "need attention" pile, an answer citing something not in the archive, a brief that reads like a status report.
- What genuinely good looks like: he stops being able to tell the difference between asking his archive and asking a well-read friend.
- The Library exists so he can verify storage. It is never the destination, and polishing it is not progress.

## 4. All user standards

- The one-sentence test governs every choice here: does this replace him opening X? (D-003/D-048)
- No invented sources, no unverifiable answers, no summary standing in for a citable segment.
- Every claim carries an addressable ref - `tweet:`, `thread:`, `article:`, `youtube:VID:lang:gen#IDX`, `youtube:VID:lang:gen@box:bN`.
- Evidence packs are budgeted and cited; never dump the archive into context (D-031).
- Verify parents, spans, pinned model and cross-kind semantic retrieval. Reject placeholder vectors and shared-token coincidence as proof.
- Filters precede ranking; draft criteria stay separate from applied filters.
- The app never lies: truthful statuses, explicit degraded states, real attention counts.
- No feature may demand his supervision to operate.
- The model and tier behind the LLM layer are his decision, not mine. No brief work is owed (D-059). The brief surface still exists as `/v1/brief` and the `daily_brief` MCP tool and stays - the tool is inside the D-063 protected set; the UI's `#/brief` landing route was removed (`653f140`) because the brief is not the landing surface. Never delete `brief.py`, `brief_routes.py` or `daily_brief`.
- The Library view is a storage-verification surface. Do not polish it.
- Manifest content rules are exact (D-060): descriptions, never text; rejected ads/stories in their own tab; one description per long post/thread/article; one ref per box (D-061).
- Requests to the LLM are batched to the minimum count that fits the response ceiling; every result is keyed by the id that was sent (D-060 amendment, 2026-11-18).

## 5. Requirements & constraints

**Hard requirements**
- Every answer traceable: every citation resolves to a stored record and expands by ref.
- Manifest-first: `search` returns tables of contents (description + ref + token cost), never passage text; tweets are their own row.
- `pull` fetches exact content under one total budget; a shared chunk is paid once; over-budget items are truncated fairly and listed.
- `narrow` re-ranks what is already held without touching the database when the index is warm.
- One ref = one whole Topic Box (D-061); chunk refs only when boxes do not exist.
- No empty or silent answer, ever: a stale index is flagged, an unavailable index is explicit.
- No monoculture: every kind/family present in the archive gets a floor of slots.

**Functional**
- `research` (1-8 angles, hard budget, per-source and per-author caps, dedup, timestamped YouTube links) as the one-call path; `read_source`, `related_content`, `list_experts`, `whats_new`, `archive_status`.
- Classification and description jobs: batched, keyed by sent id, retried on the row when missing, terminal on content-shaped failure.
- Provider gate: one in-memory gate for a provider-wide limit; rows stay pending with a reason; durable per-row backstop; a cold restart costs one probe.
- Rejected-posts store + restore endpoint + UI tab.
- Settings-driven LLM call: key, endpoint, headers, request JSON and prompts all from settings.

**Non-functional**
- In-memory vector index refreshes incrementally and is read-only; Core stays the only writer.
- Index must not take `HEAVY_WORK`; a failed rebuild must never be reported as an empty archive.
- Batches sized to fit the response ceiling (thinking tokens count against `maxOutputTokens`).
- Text jobs before video jobs, because text is ~11 requests for 1,263 rows and video is 314.

**Non-negotiables**
- No passage text in a manifest; no exact tweet text in the description column.
- No placeholder vector, no partial stored as complete, no queued-as-saved.
- No change to the protected set without Littlebird's endorsement.

**Soft preferences**
- Smallest request count that is safe; never trade a truthful per-row trace for a bigger batch.
- Measure a constant before changing it; if it does not clearly win, file it.

## 6. Problem landscape

**Resolved**
- **Dumping whole documents into an agent's context.** The original server searched then returned whole documents; `get_video_transcript` alone could put 100k tokens into context. Replaced by manifest-first `search` / `pull` / `narrow` (Claude, Oct 13-15).
- **A cold search taking ~11 s** because every query rescanned and decoded every vector. Replaced by the in-memory vector index (~250 MB per 100k chunks).
- **A search whose cost grew with the length of the question** (OF-050, measured 2026-11-18). The REST keyword branch ran one regex scan per query word over every transcript, so `kind=youtube` took 7.4 s for 1 word, 16.5 s for 12 and **28.4 s for 30** while the extension aborts at 30 s - a longer question was answered by a timeout instead of a result. One alternation over the same whole-word patterns is a single pass: 3/12/30 words now 3.3-10.3 s, tweets 0.4-1.0 s, with the counts proven identical on 63 cases and pinned by `test_a_long_query_still_counts_every_word`. The **first** search after a Core start was measured at 30.3 s once on a cold disk and **5.0 s** on a warm one (build ~1.7 s); a startup warm now builds the index before anyone asks (`07f4659`), gated on free memory so it cannot take RAM from an active drain.
- **A video-heavy archive producing a monoculture** (OF-176). The ranker cut each branch by score alone, so other kinds were unreachable before ranking. Fixed with per-kind and per-family floors (`_branch_ranks`, `_chunk_order`, `_select_balanced`, `WEAK_FAMILY_REL = 0.35`). His three questions now return 4 kinds each.
- **Cross-kind duplicate rows** (OF-176 mechanism 4): one long post stored as `tweet:<id>` and `article:<id>` with identical text. Now one source per post; strongest score, richer capture on a tie. Measured live, 6 queries x 8 rows: before = 3 of 6 queries carried a cross-kind duplicate and 32,589 tokens were wasted; after = 0 and 0, with the answer reporting `4 duplicate rows hidden` and freed slots refilling with distinct sources.
- **`rel` normalised per query, so a nonsense question read `rel 1.0`.** `search` prints `best sem` and, since `3b1e6d1`, a whole line: `WEAK COVERAGE: best semantic similarity 0.37 is below 0.55 - rel is rank within this query, not match quality; reword before trusting these rows.` Measured live before the change: real queries best sem **0.64 / 0.66 / 0.71**, nonsense **0.35 / 0.37 / 0.39 / 0.53**, and every one of them printed `rel 1.0` for its top row. After: the three real queries are byte-identical and silent, every nonsense query carries the warning. This is an honesty fix, not a cutoff - no row is hidden. Threshold 0.55 sits above all four measured nonsense queries and below all three real ones; `tests/test_manifest.py` 21/21 with two new cases pinning both directions.
- **A provider-wide 429 becoming 1,282 per-row parks** (OF-177). The old `_fail` copied the provider's `retryDelay` onto every row, so one global limit became N independent parks with no circuit breaker; `*_attempts` was incremented and never read; and a permanent condition (a transcript over `max_input_chars`) was expressed as a 30-day retry. Now one in-memory `_PROVIDER_GATE` trips on a provider-shaped failure and the row stays pending with its reason (`ai_error` / `box_error`), the stored per-row `retry_after` is the durable backstop so a cold restart costs one probe call, and `step()` refuses to reach the provider while the gate is open. A real attempt ceiling goes `terminal`; terminal is operator-reversible via `requeue_terminal` / `POST /v1/llm/requeue`; content-shaped conditions are terminal at first failure (`PermanentJobError`). `queue_status` reports pending / waiting / needs_attention / done, with the gate as a banner from `/v1/llm/status` (`provider_gate.paused`, cleared by a restart because the gate is in-memory), never as a bucket.
- **A NULL timestamp cutoff hiding rows after an empty index build** (OF-178): the incremental refresh filters `>= max(ts)`, and on an empty table that cutoff is `NULL`, so `>= NULL` selected nothing while the new signature was stored as seen - every row present at that moment stayed invisible until the 30-minute full rebuild. Found by the concurrent-writer test Littlebird set as the gate on divergence 2, reproduced 19/25, fixed by forcing a full load when `old[-1] is None`.
- **Every cold index build OOMed on the transcripts freshness check** (OF-179): operator memory over `json_exists` on 38 MB of spans. Fixed with the 512 MB ceiling, a streaming `COALESCE(sum(length(...)))` backstop, and eviction at 75% of the ceiling.
- **The empty-index window** (7 minutes wide, reopened on every restart): `snapshot()` took `HEAVY_WORK` and a backup held the lock. Measured on a copy of production with `tools/empty_index_window_check.py` (`docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`): a cold `snapshot()` with a 5 s wait returned **0 sources** while a real backup held the lock for 414.2 s, and the same build without the lock finished in **17.0 s with 2,089 sources**. Fixed by option 1 (no lock) + option 3 (a failed rebuild can never again read as an empty archive: the last good snapshot is served flagged `Snapshot.stale`, or `IndexUnavailable` is raised with an explicit "do not conclude the archive is empty" line - and `manifest.search`, `manifest.narrow`, `research.research` (`index_stale` / `degraded`) plus `archive_status` each say so in their own answer) and option 2 (`_HeavyDb`, `HEAVY_WORK` taken per statement, never across the 180 s `call_llm` window).
- **The embedding path as one atomic tuple** (B.4, `9d03cf3`): `_auto_embed` returns `provided`/`computed`/`empty`/`unavailable`; no text can never keep a vector; vectors without spans are recomputed, never stored half-consistent; and an encoder exception on the X batch path no longer rejects the batch - the source is written and the existing `EMBEDDING_FAILED` channel names the item.
- **Placeholder descriptions were invisible as a cause.** Every row without a box or description now says so instead of pretending: video rows render `(segment; Topic Boxes not built for this video)`, tweets render `(AI description pending)`, and a row that cannot be described yet says why (`(partial capture - no description until the post is captured whole)`).
- **A listing that promised work nobody would do.** Measured live 2026-11-18: `whats_new` showed **31 rows as `(AI description pending)` while the queue reported zero description work outstanding**. Two causes, one class - the listing described rows by a rule the worker does not use:
  - Thread members were listed individually. A member is described through its thread row, so the listing promised a description that already existed. The listing now uses the queue's own `STANDALONE` predicate, and threads themselves are listed once (dated by the root post, carrying the thread's description) - they had been missing from a listing headed "long-form posts only" even though they are the most common long-form kind (`c7f1cbd`).
  - `articles` counted `content_state='complete'` alone while the picker also requires 200 characters, so one short complete article sat as `pending` for hours with nothing ever picking it. The bucket now uses the picker's predicate (`bed6cae`).
  - Live after the fix: 118 rows = 84 tweets + **18 threads** + 9 videos + 7 articles, **0 pending**, and every thread row carries a real description.
- **Descriptions cut by character count, so a row ended mid-word.** Three places, one class of defect, one implementation (`research.clip_words`):
  - Topic Box descriptions were cut at a hard 300 chars (`b625eda`). Now `BOX_DESC_MAX = 420` with `_trim_words()` in `llm.py`, called from `parse_topics`: a sentence end inside the window wins, otherwise the cut lands on a whole word and is marked with `...`, never left looking finished. A description that stops on a whole word but never got its full stop is closed off, so it cannot read as an unfinished fragment (`786420a`).
  - `narrow()` cut each row at `[:240]`; it now word-clips at 240 (`786420a`).
  - `whats_new()` dumped each post's own text, truncated at 220 chars - a D-060 violation twice over. It now carries the AI description (word-clipped to 380), skips the `ad`/`story` rows the classifier already rejected, and says `(AI description pending)` when a post has none (`786420a`).
  - Live census after the fix went in: 92 done tracks, 1,218 boxes, 14 tracks carrying a bad tail, and every genuinely mid-word case (`...and the `, `...FDA/EU regu`, `...(~0`) sits in a track built before the parser fix. Proof that a track built *after* it is clean is `docs/BOX-DESCRIPTION-FIX-EVIDENCE.txt`.
- **Batch inefficiency:** one request per short post. Now one request carries up to 150 short posts or 60 long items, keyed by sent id; 612 short posts cost 5 requests, 398 long items cost 7.

**Unresolved**
- **The manifest is mostly placeholders.** Audited read-only: 789 failed tweets / 441 null-pending, 25 failed articles, 134 failed threads, 314 box-failed transcripts; ~11 Topic Boxes and zero short/long/thread summaries completed before the batching work. D-060's content rules cannot be met by a placeholder, so the backlog is product work.
- **Quota.** The configured model's free tier is 20 requests/day. Batching cut the backlog to ~326 requests; the 314 un-batchable boxes are the floor. The one-time Antigravity backfill is the chosen path (see notes).
- **Legacy placeholder vectors** from the old generator still need one production `backfill-embeddings`.
- **Chunk refs drift after a re-chunk** (`#37` points at different text). Not fixed.
- **Author weighting and topic clustering: BUILT Wave 7** (commit `41cde9d`) - opt-in `author_weights` multiplier `[0.25, 4.0]` + deterministic semantic topic clustering `thresh=0.82`, both empirically verified live (boost/restore + GTM `Topic:` grouping).
- **No UI for the research layer** - he cannot see what the agent sees without asking an agent.
- **Chunking is untuned** on real transcripts (shared with Area D).
- **MCP tools are synchronous** in the original server; async wrappers exist, but the sync path remains a trap for a caller.

## 7. Solutions archive

- **[TESTED - PASS] Manifest-first three verbs** (`manifest.py`): `search` (tables of contents, refs, token costs), `pull` (one budget, shared chunk paid once, fair truncation), `narrow` (re-rank held material, zero DB queries when warm).
- **[TESTED - PASS] `research.py` evidence pack** (1-8 angles, hard budget, per-source/per-author caps, dedup, timestamped YouTube links) and `read_source`, `related_content`, `list_experts`, `whats_new`, `archive_status`.
- **[TESTED - PASS] In-memory vector index** (`vector_index.py`): read-only, incremental refresh, keyword-searchable items that were saved but never embedded.
- **[TESTED - PASS] Per-kind and per-family floors** (`search.py`, `manifest.py`) with `WEAK_FAMILY_REL` so a far-below-top row is not padded in.
- **[TESTED - PASS] Empty-index options 1+3 and option 2** (`c5ecf50`, `52fca6c`).
- **[TESTED - PASS] Divergence 1 - invalidate plus a `json_exists` count backstop** (`6619862`): a stored index signature that disagrees with the table is invalidated rather than trusted, and the row count of `json_exists` catches the case where the signature would otherwise look consistent.
- **[TESTED - PASS] OF-177 breaker** (`e8b75a3`): gate, durable park, attempt ceiling, terminal + requeue, `PermanentJobError`, honest buckets.
- **[TESTED - PASS] OF-178 cutoff fix** (`22f988a`) and **OF-179 memory fix** (`455a625`, `a7ed8d5`).
- **[TESTED - PASS] B.4 embedding tuple** (`9d03cf3`).
- **[TESTED - PASS] Batched LLM requests** with per-id keying, `_strip_json` salvage, a ceiling ladder 65,535 -> 8,192, and `BatchGap` (20 attempts for omitted rows).
- **[TESTED - PASS] Provider swap for the one-time backfill** (`agy` provider, `66fc6d1`): identical prompt through `agy --print`, every caller/parser/receipt/write path unchanged.
- **[TESTED - PASS] Text-first job order** (`e1bc93c`): short batch -> long batch -> one video.
- **[TESTED - PASS] Agent loop live** (`tools/agent_loop_check.py`): `search -> pull -> narrow -> follow-up` on a real GTM problem, unattended, ~5,000 tokens total.
- **[ACCEPTED] Descriptions get short extra vectors** (one for the description, one per `Problem:`/`Tool:`/`Solution:` line) while content chunks stay embedded. His MiniLM concern: the description vectors make a long post findable by topic, while chunks keep the text searchable when the LLM is off.
- **[ACCEPTED] Unclassified posts stay visible with a marked fallback snippet**, so nothing is invisible when the LLM is off or failing; the cost is that a not-yet-classified ad can show briefly.
- **[MEASURED - NOT APPLIED] REST fusion `0.85/0.15`** beats `0.7/0.3` on the Library pool (authors 4.33 -> 5.00, head similarity 0.614 -> 0.632) but would add a third constant; filed for the one-core rebuild.
- **[ABANDONED] Embedding only the LLM description.** Rejected - it loses detail the description omits and makes content unsearchable when the LLM is off.
- **[ABANDONED] Hiding unclassified posts.** Rejected - invisibility is worse than a briefly visible ad.
- **[ABANDONED] A second search implementation for the brief.** The brief is not the product (D-059).

- **[TESTED - PASS, 2026-11-20] Embeddings + retrieval end-to-end through the live product surface (D-079/D-080).** Independent verification agent (Beam) + live MCP probes, no production DB, protected files untouched. Model path: local CPU ONNX `all-MiniLM-L6-v2`, 384-dim, spans/vectors aligned (dimension, determinism, cosine ordering tests delegated to the verifier). Live `archive_status`: tweets complete 1389 / partial 30 with 21 missing embeddings; articles 30 complete / 2 preview with 1 missing; transcripts 843 complete with 0 missing; index 77,614 chunks. Semantic paraphrase with no lexical overlap ("how to get replies from cold outreach prospects") returned cold-email/outbound/reply-rate content top at 0.904/0.883/0.84; literal keyword ("DataForSEO Treg OpenSEO self-host") returned the exact tweet #1 at 0.999. Nonsense query: raw `search_all` printed `Score 0.979` with no warning — RESOLVED as correct behaviour, not a bug: that field is a rank-fusion score (0.9·RRF + 0.1·recency in `search.py:1129`), not a semantic-similarity claim. The honesty floor lives on the intended D-059 manifest surface: `search()` (manifest.py) on the same nonsense query emitted `WEAK COVERAGE: best semantic similarity 0.44 is below 0.55 - rel is rank within this query, not match quality`. One home for the fact: the score-display distinction is owned here; the weak-coverage fix mechanism is in Area E notes §3.
- **[TESTED - PASS, verifier reported 2026-11-20] Embedding engine internals + cross-kind coherence.** Independent Beam verifier (read-only, no production DB, no file change): `get_default_engine()` `degraded=False`, model `all-MiniLM-L6-v2`, device `cpu`, onnxruntime `CPUExecutionProvider`; `embed_query` → shape `(384,)`, all finite; `generate_content_embeddings` 1 chunk/1 vector and long-text 3 chunks/3 vectors, all dim 384, spans slice exactly and 1:1 aligned. Semantic ordering sim(a,b)=0.2552 > sim(a,c)=-0.1336 (b,c=-0.0713). Determinism: identical vectors on repeat, max drift 0.0. Cross-kind `research()` on deliverability: YouTube 20 + X 7 passages, relevance strictly descending 1.000→0.505. No degraded-mode faking: degraded state propagates, keyword-only fallback explicit. Four findings: **(a) NOT A DEFECT — design distinction:** verifier flagged `search_all` nonsense query "no weak-coverage warning, scores 0.83–0.63"; confirmed that field is RRF rank-fusion (`search.py:1129`), not a similarity claim, and the intended D-059 surface `manifest.search` DOES emit `WEAK COVERAGE` (best sem 0.44 < 0.55). Do not "fix" the raw score. **(b) REAL, low-sev, deferred (protected):** per-item missing-embedding status not exposed in `search_content`/`_format_item` (`mcp_server.py:101-145`); only aggregate counts in `archive_status` and `Semantic Rank: -` hint. **(c) REAL, low-sev, deferred (protected):** `vector_index.py:511/534` `n=min(len(arr),len(spans))` silently drops trailing spans on a count mismatch and `:542-545` discards ALL vectors of a source when any one span has empty text (whole-source lexical fallback), losing partial semantic coverage. **(d) REAL, edge-case, deferred (protected):** `search.py:305-313` fallback chunk sets `end_char=len(embed_text)` while MiniLM truncates ~256 word pieces, so span claims whole text but vector covers the head only. All three real gaps are in D-063 protected files (Core process); a Core restart is disallowed mid-soak, so they are queued for the post-soak protected-file gate (Littlebird brainstorm + >9.4), NOT rushed now and NOT suppressed to make D-081's ledger smaller. Cannot claim them closed.

## 8. Decision log (area)

- **Manifest-first, budget-aware, minimal pollution.**
  - Reasoning: his worked example requires the exact useful data, not hundreds of thousands of irrelevant tokens. A tool that returns the right answer as 100k tokens has failed as badly as one that returns nothing.
  - Alternatives: whole-document search (rejected - the original defect); summary-only (rejected - not citable); fixed top-N excerpts (rejected - no budget, no expansion).
  - Status: firm.
- **Descriptions are the manifest column; exact text never appears there.**
  - Reasoning: MiniLM cannot represent a long post from its opening, and exact text in a manifest wastes the agent's budget. A description is also what makes an ad/story rejectable.
  - Alternatives: show exact text (rejected - token cost and no topical signal); show the first 200 chars (rejected - the truncation he explicitly rejected).
  - Status: firm.
- **Both content chunks and description vectors.**
  - Reasoning: description-only loses detail and breaks when the LLM is off; chunks-only cannot surface a post by a topic it discusses implicitly.
  - Alternatives: description-only (rejected); chunks-only (rejected - the MiniLM limit he raised).
  - Status: firm.
- **One ref returns one whole Topic Box.**
  - Reasoning: a ref per chunk forces the agent to assemble a topic from fragments and pay for each; one box is one coherent answer unit.
  - Status: firm (D-061).
- **Every kind/family gets a floor of slots.**
  - Reasoning: cutting each branch by score alone lets a video-heavy archive make other kinds unreachable; a floor is the only structural guarantee of coverage.
  - Alternatives: raise the video penalty (rejected - arbitrary); re-rank globally (rejected - hides the archive's real shape).
  - Status: firm.
- **Fusion weights measured and left alone.**
  - Reasoning: the keyword branch is the only length-neutral signal and counterbalances semantic length bias; changing weights while measuring floors would confound both. The REST pool prefers `0.85/0.15`, but that is a third constant for the rebuild.
  - Status: revisitable only with a clean one-core rebuild.
- **One provider gate, durable per-row park, no re-arm.**
  - Reasoning: a global limit is one event, not N row failures; a durable park means a cold restart costs one probe; re-arming 1,282 rows would spend the next day's quota on a probe storm.
  - Alternatives: per-row parks (rejected - the OF-177 bug); drop the rows (rejected - data loss); unlimited retries (rejected - burns quota).
  - Status: firm.
- **Littlebird's five conditions define "the MCP layer is done"** (18:58 UTC, chat `d2e33f47-19e2-4054-b4bd-a57855203492`; the chat itself no longer exists, so the ruling lives here): (1) no empty or silent answers, ever; (2) no monoculture in any answer; (3) the unattended loop runs inside budget and Bharat judges the refs good; (4) `research.py`'s answer path is wired as the product, not a side tool; (5) one clean backup-window morning cycle.
  - Reasoning: she was asked what "done" means for the product and answered with conditions rather than features; each maps to a failure class already seen live.
  - Status: firm. Conditions 1 and 2 are met and proven; 3, 4 and 5 remain open in substance (see section 11).
- **Batch to the minimum request count that fits the response ceiling.**
  - Reasoning: his directive - "20 requests a day does not mean only one item ... just give lots and lots of items to Gemini in one time". The binding limit is the response, because thinking tokens count against `maxOutputTokens`.
  - Alternatives: one item per request (rejected - 775+ requests); a batch larger than the response ceiling (rejected - truncation and salvage).
  - Status: firm.
- **Boxes stay one request per video.**
  - Reasoning: a transcript is up to 700k characters; batching boxes would either truncate or blow the ceiling.
  - Status: firm (314 requests is the floor).
- **Text before video in the job order.**
  - Reasoning: at ~20 requests/day, videos first would spend ~16 days before any post, thread or article an agent reads stopped being a placeholder.
  - Status: firm.
- **Provider swap for the backfill, not a stop-the-world script.**
  - Reasoning: production DuckDB is locked by Core; swapping the provider drains the queue through the identical production path (prompt, parser, receipt, write), so the backfill is also a live test of the real code.
  - Alternatives: stop Core for hours (rejected - downtime, and no live coverage); a separate script writing rows (rejected - bypasses receipts and parsers).
  - Status: firm for the one-time backfill; production returns to the configured Gemini provider afterwards.
- **The drain runs in Core's single worker; it is not delegated to parallel sub-agents.**
  - Reasoning: two hard blockers, both mechanical rather than stylistic. (1) A DuckDB file has exactly one writer and Core holds it (D-028), so no child process can open the archive at all. (2) Core's HTTP surface is `status / requeue / unpark / errors / test / rejected-posts / topic-boxes-rebuild` - nothing accepts "here is a description for row X", so a child has nothing to submit to. Making that possible means building a claim+submit API inside `llm_queue.py`, a D-063 protected file. The ceiling is also RAM, not agent count: 7.8 GB total with 412 MB available, 91% commit, 4 cores and ~216 MB per `agy` call - two in parallel is survivable, four risks Core dying mid-write.
  - Alternatives: two box workers inside Core (rejected - `llm_queue.py` has no claim mechanism, so two workers can pick the same box and double-spend; the gain was ~1.5 h of overnight time); a stop-the-world script (rejected as above); a claim+submit API so children write their own rows (rejected - more code than the drain itself, inside the protected set).
  - Status: firm for this backfill. Revisitable only on a machine with headroom and only if a claim mechanism is first added deliberately, not as an optimisation.
  - Sub-agents are instead used for what is genuinely parallel and read-only: the independent Gemini 3.8 audit of the freshly generated descriptions.
- **Claude "Add custom connector" dialog cannot host our MCP server; the working path is the local Desktop config.** (2026-11-20, verified from source + live handshake.)
  - Decision: when Bharat asks what URL to paste into Claude's public-connector dialog, answer that nothing pasteable works there. Our server is local-only HTTP `http://127.0.0.1:3010/sse`; the dialog requires public HTTPS. Core's trust boundary (`core.py:95-116`) rejects any request whose Host/Origin is not loopback/registered-extension with `403 FORBIDDEN_ORIGIN`, so a public tunnel alone would still be rejected. The working setup is already in the Desktop config: `npx -y mcp-remote http://127.0.0.1:3010/sse`, then restart Claude Desktop.
  - Reasoning: verified from installed source, not assumed; a bounded raw handshake against `127.0.0.1:3010/sse` returned `HTTP/1.1 200 OK`, `event: endpoint`, `data: /messages/?session_id=...`, no `FORBIDDEN_ORIGIN` — the told path is tested.
  - Alternatives: paste loopback URL into the public dialog (rejected — not HTTPS, cloud cannot reach loopback); public HTTPS tunnel without a boundary change (rejected — still 403); widening Core's trust boundary (not done — deliberate security change, only with counsel + explicit authorization).
  - Status: firm; revisitable only if Bharat explicitly authorizes a public endpoint plus the Core boundary change.

## 9. Do not revisit

- Whole-document dumps into an agent's context. Hard no.
- Exact post text in a manifest. Hard no.
- One description per thread member. Hard no.
- A ref per chunk when a box exists. Hard no (D-061).
- Description-only embeddings. Hard no.
- Hiding unclassified posts. Hard no.
- Building brief features / email push / written edition. Hard no (D-059).
- Polishing the Library as progress. Hard no.
- Raising a batch past the response ceiling. Hard no.
- Re-arming 1,282 parked rows to "fix" the queue. Hard no (OF-177).
- Changing the protected set without Littlebird's endorsement. Hard no (D-063).
- Parallelising the drain across sub-agent processes. Hard no while Core owns the only DB handle and no submit endpoint exists - a child cannot write a row, and RAM is the real ceiling. Read-only sub-agents (audits, verification) are fine and were used.

## 10. What was understood but not said

- He will never open the Library. Any time spent making it pretty is time not spent making an agent smarter.
- He judges the product by handing an agent a real problem and watching it work; a passing test suite is invisible to him.
- Token budget is a product feature, not an optimisation: the archive must answer inside an agent's context, or it is useless.
- "Placeholder" is a lie he can see. A row that says `(AI description pending)` is honest but still an unfinished product.
- He wants the archive to feel like a well-read friend, not a search engine - which means synthesis, sourcing and restraint at once.
- He does not want a daily artefact he must read; he wants his agents to do the reading.
- He would rather have one clean request than ten small ones, even at the cost of a more complex prompt.

## 11. Open loops / tasks / jobs
<!-- WAVE72_AREA_E_UNIFIED_START -->
- **Unified Cloud X Bookmarks Retrieval (`D-128`, Planned Enhancement — `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.1; Brave REJECTED):** Ingest `origin/cloud-x-feed:bookmarks_feed.json` via `ti-core.exe sync-cloud` with `is_bookmarked=1`, index into FTS5, `extra_vecs`, and Vision `tweet_media_fts` (`D-114`), non-destructively preserve bookmarked rows past watchlist pruning, and support bookmark-aware filtering/boosting in `research`, `search`, `pull`, `read_source`, and `archive_status` without polluting non-bookmark watchlist purity (surfacing `BOOKMARKS_AUTH_EXPIRED` honestly via `errors()`).
- **Unified LinkedIn Experts Retrieval (`D-129`, Planned Enhancement — `context/LINKEDIN_INITIAL_PLAN.md` v1.0 & `work areas/J - linkedin.md`):** Ingest cloud-collected full untruncated LinkedIn posts + ALL attached images/multi-image carousels (`cloud-x-feed:linkedin_feed.json`) into SQLite + Vision LLM (`D-114`) + FTS5 + `extra_vecs`, addressable via `linkedin:<id>` refs across `research`, `search`, `pull`, `read_source`, `read_media`, `expert_dossier`, `campaign_diagnose`, and `archive_status`.
<!-- WAVE72_AREA_E_UNIFIED_END -->

- **Drain the backlog** (314 boxes + remaining text). Then the manifest stops being placeholders, which is the last of Littlebird's five conditions that is still open in substance.
- **One production `backfill-embeddings`** to clear legacy placeholder vectors.
- **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle, with numbers reported.
- **Author weighting** and **topic clustering** - named, not built; evaluate against the 0.6%-reply-rate use case before adding.
- **Research UI** - optional; a "Research" box would let him see what the agent sees. Not the product.
- **Chunk-ref drift after re-chunk** - a stored ref can point at different text; either version refs or accept the drift explicitly.
- **MCP sync path** - confirm no production caller blocks the event loop.
- **Littlebird's remaining condition:** one clean backup-window morning cycle with the queue inside budget and his judgment of the refs.

## 12. Shared language (area)

- **Manifest** - the table of contents an agent sees: description, ref, token cost, relevance.
- **Ref** - an addressable pointer (`tweet:`, `thread:`, `article:`, `youtube:...#IDX`, `@box:bN`).
- **Pull** - fetch exact content for refs under one total budget.
- **Narrow** - re-rank held material against a sharper question.
- **Evidence pack** - the budgeted, sourced output of `research`.
- **Topic Box** - a described topic range of a video; one ref returns the whole box.
- **Family / kind** - the retrieval grouping used for coverage floors (video, post, article, thread, box).
- **Monoculture** - one kind dominating an answer because the ranker cut by score alone.
- **Placeholder** - a row whose description or box was never generated; always labelled, never faked.
- **Gate** - the in-memory provider-wide pause; a banner, never a bucket.
- **Park** - a durable per-row `retry_after` backstop, not a failure.
- **Terminal** - a row that exhausted its attempts; operator-reversible.
- **Batch** - one LLM request carrying many items keyed by sent id.

## 13. Quality fingerprint (observed)

- The bar was always the agent's real task, never a component's green state.
- Depth: ranking, token accounting, embedding geometry, DuckDB memory, provider error shapes.
- What worked: measure the failure on production data, then change the structure that produced it.
- What he pushed back on: component-level wins presented as product progress, placeholder-heavy surfaces, and any answer that could not be traced to a record.

## 14. Conversation tone & relationship map (area)

- He leads with the work he wants delegated; the assistant leads with the retrieval contract that makes delegation possible.
- Feedback is a worked example (0.6% reply rate) and a rejection of the wrong product (the brief, the library).
- He is comfortable with a measured trade-off and uncomfortable with an unmeasured constant.
- Register: product-first, technical, allergic to ceremony and to status-report prose.

## Moved global directives (from project intelligence.md)

- D-066 [backfill-agy-monitored] (E, global) 2026-11-19, direct user directive, **amended same day.** Original: use T3 sub-agents for every need, including the backfill drain, because an idle `agy` looked broken. **Amendment (verbatim): "Your AGY clarification clears that up for me. If you're using that method, keep monitoring AGY so it does not create silent failures."** The AGY method stays - the Core queue worker spawning short-lived `agy --print` calls through the production write path is the sole generator; the "idle for hours" observation was one leaked stale process (PID 16236 since 11/15), not the active drain (~1.9 min/video). Required now: **active monitoring so AGY cannot fail silently** - poll `/v1/llm/status` + `/v1/llm/errors`, watch `needs_attention`, the provider gate, box counts and PID ages, and surface a stall immediately. T3 sub-agents may monitor/report only; no claim/submit HTTP bridge, no second DB writer (counsel rejected: it adds archive risk to a D-063 protected file and sub-agents cannot hold a 700k-char transcript). The "do not use Gemini" rule is lifted **only** for this backfill. Operational handling stays the agent's (D-062).

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area E's live state and next actions. Definition: `work areas/E - retrieval-mcp.md`.
Intent: `docs/PRODUCT-INTENT-MCP.md`. Spend/quota: `docs/QUOTA-ONE-PAGER.md`. Evidence: `docs/AGENT-LOOP-LIVE-2026-11-18.txt`, `docs/LLM-LAYER-LIVE-2026-11-18.json`, `docs/INDEX-OOM-EVIDENCE.txt`, `docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`, `docs/X-SOURCE-PROJECTION-NOV12.json`.
Detail files (D-093): `work areas\E - retrieval - LLM queue & model routing detail.md` (provider/settings/backfill/ceiling/queue/box-gate/drain/monitor operational history); `work areas\E - retrieval - evidence archive.md` (full PASS/sweep/A-B/OF-fix history, raw ID/endpoint logs). One home per fact: historical specifics live there; main holds current truth, directives, standards, owners and open loops.

- **D-092 (2026-11-20, DIRECTIVE): LLM model routing + fallback key + third topic-box layer + opencode backlog path - authoritative spec `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`.** Classifier -> 3.1 Flash Lite; description writer -> Gemini 4 Hydrogen + 3.8 Flash fallback; NEW third hydrogen-class layer for non-short YouTube topic boxes ONLY (one transcript per request; remove topic-box logic from description layer); 429 quota -> auto-swap to backup key (NOT a hard gate); during build/backlog route LLM through local opencode CLI (Iceman free / Big Pickle), Gemini API path reserved for after project complete + backlog cleared. 429 is NOT a Bharat-only blocker. Status: OF-198 CLOSED live 2026-12-13 (restart.ps1; TI_LIVE_LLM_TEST=1 10/10; big-pickle/iceman session_v2); OF-197 PARTIAL. Full routing detail: LLM detail file §A; Q1-Q4 SPEC decisions: SPEC file.

## 1. Project identity (area)

The product itself: the local MCP server as his desktop agents' intelligence layer, so an agent he already runs can search his archive intelligently and autonomously work from it on his behalf - sourced, budgeted, minimally polluting, never a wall of context.

## 2. Goals register (area)

**Explicit:** the MCP server is the product (D-059); every claim traceable to a stored record (D-031); manifest-first descriptions never exact text, ads/stories rejected, one description per long post/thread/article (D-060); one ref returns one whole Topic Box (D-061); batching to the minimum request count (D-060 amendment); the protected set changes only through Littlebird (D-063).
**Implicit:** he will never open the Library; he judges the product by handing an agent a real problem (his 0.6% reply-rate example) and watching it work; token budget is a feature; "placeholder" is a visible lie; he wants an archive that feels like a well-read friend; one clean request beats ten small ones.

## 3. Current state (Waves 39–58 live state, 2026-12-16; historical 2026-11-23 archive in evidence archive §1-3)

- **Native Go MCP server (`bin/ti-mcp.exe`, 32 MCP tools):** Stdio MCP server over SQLite WAL + FTS5 + `extra_vecs` + `tweet_media` + `tweet_media_fts` (0 `net/http`, 0 `crypto/*`, `.data < 1 MiB`). Live footprint (Wave 45 `83f3cb4` + Audit #25 `P0 × 0 | P1 × 0 | P2 × 1`): **`ti-mcp.exe` 14.93 MiB Peak WS**, **`ti-core.exe` IDLE `0.0 MiB / 0.0%`**. 32 registered tools include manifest-first `search` / `pull` / `narrow` / `research`, `read_source`, `read_media`, `whats_new`, `weekly_pulse`, `daily_brief`, `expert_dossier`, `pinned_playbooks`, `pin_item`, `unpin_item`, `compare_experts`, `playbook_synthesis`, `trending_topics`, `campaign_diagnose`, `hook_bank`, `list_experts`, `related_content`, `archive_status`, `errors`.
- **Strict 30-handle `device_follow` (A30) watchlist purity:** Enforced across all retrieval, brief, pulse, `WhatsNew`, `DrainMedia`, `drain.go` (`tweets`, `threads`, `articles`), and `llmQueueCounts` (including legacy `tweets.needs_attention`, Wave 42 `635f51d`). Zero stranger leakage.
- **Multimodal Vision LLM & `tweet_media_fts` fast path (D-114):** `mediaManifestHits` uses `tweet_media_fts` FTS5 fast path (Wave 40 `957883b`); 2-tier Vision LLM failover with **zero OCR fallback**; `WEAK COVERAGE` suppressed on `[vision]` hits; `story` visual recall + quoted/thread media inlining; `pull` defaults to `include_images=false` (opt-in `include_images=true`). Media inventory tracked in Area I (`A30 unregistered=0`).
- **`WhatsNew`, `BriefBundle` & X↔YouTube Unification (Waves 42–48):** `WhatsNew` enforces `enabled=1`, reserves up to **6 YouTube + 4 Article slots** (Wave 44 `7620b99`), and unmarshals canonical `{"boxes":[...]}` into verbatim `[Topic: ...]` descriptions (Wave 45 `83f3cb4`). Mega-Wave 46–48 (`e58c60e`) shipped single-pass `BriefBundle(hours)` and X↔YouTube creator unification (`CuratedYTForX`/`CuratedXForYT`).
- **Mega-Wave 49–50 (`0f88d59`, VERIFIED LIVE — Audit #27 `P0 × 0 | P1 × 0 | P2 × 1`):** `ti-mcp.exe` **5s parent-PID watchdog + 30m idle self-exit + ctx-cancel/broken-pipe stdio (`0.02s` EOF exit)**; SQLite WAL **`4.16 MiB → 0 B`**; Audit #25 P2 closure (`WhatsNew`/`BriefBundle` `MAX(published_ts, fetched_ts)`); `shell.ts` `document.hidden` timer guards + remaining UI view race guards.
- **Wave 51 (`master`):** `search` empty-query browse + `read_media` path hygiene + `8c4470f` ranked dedupe preserved (`soak/detail-tab-load-budget-180s` consolidated into `master` & retired per Bharat's branch simplification directive).
- **Durable batching & monitoring rules (retained from baseline):** 150 short / 60 long keyed by sent id; `WEAK_COVERAGE_SIM=0.55`; OF-177 provider gate; D-066 active drain monitoring; 3-worker parallel `short_tweet` drain (`38fd379`). (Legacy 2026-11-23 DuckDB §12/§13 snapshots below are historical and superseded by this Wave 39–51 live state.)

## 4. Requirements, standards & constraints

**Hard requirements:** every citation resolves to a stored record and expands by ref; manifest-first `search`/`pull`/`narrow`; one ref = one whole Topic Box; no empty or silent answer; every kind/family gets a floor of slots; batches keyed by sent id.
**All user standards**
- "Does this replace me opening X?" governs every choice here.
- No invented sources, no unverifiable answers, no summary standing in for a citable segment.
- Every claim carries an addressable ref (`tweet:`, `thread:`, `article:`, `youtube:VID:lang:gen#IDX`, `youtube:VID:lang:gen@box:bN`).
- Evidence packs are budgeted and cited; never dump the archive into context (D-031).
- Verify parents, spans, pinned model and cross-kind retrieval; reject placeholder vectors and shared-token coincidence as proof.
- Filters precede ranking; draft criteria stay separate from applied filters.
- The app never lies: truthful statuses, explicit degraded states, real attention counts.
- No feature may demand his supervision.
- Model and spend are his decision; no brief work is owed (D-059 as amended).
- The Library is a storage-verification surface; do not polish it.
- Manifest content rules are exact (D-060): descriptions never text; ads/stories to their own tab; one description per long post/thread/article; one ref per box (D-061).
- Requests are batched to the minimum count that fits the response ceiling; every result keyed by sent id.
**Functional:** `research` (1-8 angles, hard budget, per-source/per-author caps, dedup, timestamped links), `read_source`, `related_content`, `list_experts`, `whats_new`, `archive_status`; classification/description jobs; provider gate; rejected-posts store + restore + UI tab; settings-driven LLM call.
**Non-functional:** in-memory index read-only and incremental; Core the only writer; index never takes `HEAVY_WORK` across an LLM call; batches sized to the response ceiling; text jobs before video jobs.
**Non-negotiables:** no passage text in a manifest; no placeholder vector; no partial stored as complete; no queued-as-saved; no change to the protected set without Littlebird.
**Soft preferences:** smallest safe request count; measure a constant before changing it, and file it if it does not clearly win.

## 5. Decisions log (area)

- **Manifest-first, budget-aware, minimal pollution.** His worked example needs the exact useful data, not 100k tokens. Firm.
- **Descriptions are the manifest column; exact text never appears there.** Firm (D-060).
- **Both content chunks and description vectors.** Description-only loses detail and breaks when the LLM is off. Firm.
- **One ref = one whole Topic Box.** Firm (D-061).
- **Every kind/family gets a floor.** Structural guarantee against monoculture. Firm.
- **Fusion weights measured, left alone.** The keyword branch is the only length-neutral signal. Revisitable only in a clean one-core rebuild.
- **One provider gate, durable park, no re-arm.** A global limit is one event, not N failures. Firm.
- **Batch to the minimum request count that fits the response ceiling.** His directive; thinking tokens count against `maxOutputTokens`. Firm.
- **Boxes stay one request per video.** A transcript is up to 700k chars; 314 requests is the floor. Firm.
- **Text before video.** At ~20 requests/day, videos first would delay every readable row by ~16 days. Firm.
- **Provider swap for the backfill, not a stop-the-world script.** Production is locked by Core; swapping the provider drains through the identical production path. Firm for the one-time backfill.
- **AGY method stays; monitor it so it cannot fail silently (D-066 as amended by the user, 2026-11-19).** Bharat first directed monitorable sub-agents ('no background processes') after seeing a process idle for hours, but after the AGY clarification he ruled verbatim: "If you're using that method, keep monitoring AGY so it does not create silent failures." The idle process was one leaked stale PID, not the active drain. So the Core queue worker spawning short-lived `agy --print` calls is the sole generator through the production write path; T3 sub-agents may monitor/report only. No claim/submit bridge and no second DB writer - counsel (8/10) found generation still goes through `agy`, a D-063 protected file would take added risk, and a sub-agent cannot hold a 700k-char transcript. The no-Gemini rule is lifted only for this backfill. Do not hand this decision back to him.
- **Claude "Add custom connector" dialog cannot host our MCP server (2026-11-20).** Core is local-only `127.0.0.1:3010/sse` behind a 403 `FORBIDDEN_ORIGIN` trust boundary; the dialog needs public HTTPS. Working path: Desktop config `npx -y mcp-remote http://127.0.0.1:3010/sse` (live handshake PASS). Detail: evidence archive §1. Wave 38–45: native `ti-mcp.exe` stdio (**32 MCP tools**, 14.62–16.88 MiB Peak WS) is the default MCP path for desktop agents and T3 Code/OpenCode.

## 6. Do not revisit register

- Whole-document dumps into an agent's context. Hard no.
- Exact post text in a manifest. Hard no.
- One description per thread member. Hard no.
- A ref per chunk when a box exists. Hard no.
- Description-only embeddings. Hard no.
- Hiding unclassified posts. Hard no.
- Brief features / email push / written edition. Hard no (D-059).
- Polishing the Library as progress. Hard no.
- Raising a batch past the response ceiling. Hard no.
- Re-arming parked rows to "fix" the queue. Hard no (OF-177).
- Changing the protected set without Littlebird's endorsement. Hard no (D-063).
- No captions fallback of any kind for videos with genuinely no generated captions (D-086, CLOSED by user 2026-11-20). Hard no; do not present as pending. (The separate D-085 YouTube proxy/yt-dlp decision is not a captions fallback and remains open.)
- Disproved/false-alarm items in evidence archive: `daily_brief` gap, OF-188 phantom, the "boxes are linear" report, the sleep-toolkit rank-6 "#1 priority", the 9x resume-gate abort, full-suite failures (environmental). DO NOT RE-FILE / RE-LITIGATE.

## 6b. SPEC 2 fallback (2026-11-21)

- **SPEC 2 (D-092):** `_call_description_writer` in `llm_queue.py` retries `detailed_description`/`detailed_batch` once on HTTP 429 with `gemini-3.8-flash` + explicit fallback endpoint; scrubs primary+fallback keys on exhaustion. 14 deterministic working-tree tests pass (6 fallback incl. AGY model-only + 8 OF-177). AGY provider: endpoint override irrelevant because `_call_agy` path; fallback is model-only and tested. Live opportunistic 429 confirmation pending by policy; no forced 429. Counsel 9.5/10 conditional satisfied for code/tests/evidence/AGY handling. OF-197 PARTIAL; protected-file change uncommitted; evidence-reconciled only after scoped commit/evidence. Full detail: LLM detail file §A.

## 7. Open questions & next steps

1. **Provider model choice (Bharat-only, ASK ONCE, do not assume).** agy-for-spikes vs hydrogen-steady-state for daily runs, framed in `docs\BHARAT-ASKS-PACKET.md` #3 (recommendation: agy for spikes, hydrogen steady-state; applies AFTER the drain). Embeddings-untouched verified from code (provider writes text descriptions only; vectors are local `all-MiniLM-L6-v2`). 10-vs-10 quality comparison not done (reversible default, not a gate). Restore recipe + settings proof: LLM detail file §B-C.
2. **Ceiling step-down 512 -> 384 -> 256 (GATED, owner: main/agent).** Measurement experiment ("keep the smallest stable ceiling, report the numbers"), not a mandate to end at 256. `memory_limit` hardcoded `'512MB'` at `backend\tweet_intelligence\db_owner.py:207` (no HTTP setting); a real step-down means editing that line + bounded Core restart (`scripts\restart.ps1`, ~12.2 s), never while a drain is active or disk near 1 GiB. 512 was chosen over 256 after a 2026-11-18 OOM (`docs\INDEX-OOM-EVIDENCE.txt`, 237/244 MiB) - now retest with OF-179 backstop. **GATED until soak terminal + disk recovers; RAM last (D-003).** Full mechanism: LLM detail file §D.
3. **Author weighting + topic clustering: IMPLEMENTED Wave 7** (live boost/restore + Topic grouping proven; 718 backend passed).
4. **Chunk-ref stability: IMPLEMENTED Wave 7** (stable anchors; legacy refs may drift).
5. **REST `/v1/search` ai_summary parity: FIXED Wave 7** (`41cde9d`, live-proven).
6. **MCP sync path** - confirm no production caller blocks the event loop.
7. **Littlebird's last condition:** one clean backup-window morning cycle with the queue inside budget, and his judgment of the refs. The refs-judgment request (5c) is written up ONCE in `docs\BHARAT-ASKS-PACKET.md` #1 with the full real-GTM evidence (`docs\AGENT-LOOP-LIVE-2026-11-18.txt`, 0.6% reply-rate example) - verify it was actually presented to Bharat in chat (writing the doc != surfacing the gate).
8. **Trigger-A ledger embedding re-probes** (OF-048/049/065/081/084/147 + OF-145/173, OF-089/090) - enabled by the idempotent backfill; not recorded as done.
9. **Embeddings E2E deeper engine checks** (384-dim, determinism, cosine ordering, cross-kind research) delegated to independent verifier; record its numbers when reported.
10. **Box gate 13 (D-098) remaining drain:** 50 -> 24 eligible videos still pending at ~3 min each; the 9 curated 13-15 min IDs still pending (picker sorts `fetched_at DESC`). Owner: the automatic Core worker; main only if he wants the 9 prioritised. Detail: LLM detail file §F.
11. **OF-185 STAGE 3** canonical-author auto-merge still gated on disk healthy + backup restored + soak complete + Bharat ratifies default behavior. **OF-189 CLOSED Wave 7** (bounded segments + longest-first picker). **D-083** run-end/upsert-stall classes root-caused, permanent fix counsel-gated (>9.4) - do not re-file. Full: evidence archive §2-3.
12. **D-092 SPEC 2 / OF-197** protected-file change uncommitted; evidence reconciliation after scoped commit. **Ceiling experiment** as in item 2.
13. **No UI for the research layer** - OPEN but optional; not the product.

## 7b. D-071 - no time-bound dependencies (permanent)

**(2026-11-19, direct user directive, whole project.)** Never set or wait for any dependency hours/days away; do needed work whenever. Applies to backfill throughput and provider/cooldown reasoning: the user challenged the hours-long backfill as unnecessarily slow ("we do not have that many items; models return in 1-2 min regardless of input size"). Counsel mandatory before choosing/changing any method. Honest exhausted/drained results and single-writer invariant still hold. Full text in `project intelligence.md` D-071.

## 8. User context & working style (area)

He hands the agent a real problem and watches it work; a passing test suite is invisible to him. He cares about token cost as a product property. He will not open the Library. He is comfortable with a measured trade-off and uncomfortable with an unmeasured constant. He wants the archive to feel like a well-read friend, not a search engine.

## 9. Quality fingerprint (area)

- The bar is the agent's real task, never a component's green state.
- Depth: ranking, token accounting, embedding geometry, DuckDB memory, provider error shapes.
- Proactivity: measure the failure on production data, then change the structure that produced it.
- Push-back: no component-level wins presented as product progress; no placeholder-heavy surface presented as done.
- Format: live tool output, token counts, refs, run ids.
- Tone: product-first, technical, allergic to ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

Everything else exists to feed this. "I'm never going to use the library... The whole point of this app is so that I never have to look at any library," and "I don't want the harness. I want the app." Done has three faces. **The agent, unattended:** he points an agent at the local MCP server with a real GTM problem - his own example is a campaign at a 0.6% reply rate - and the agent works it end to end: frame angles, `search` for tables of contents, `pull` the best refs under one budget, `narrow` as the question sharpens, `read_source` only where it matters, across tweets, threads, articles and long videos, with no context flooded. **The answer:** he asks "what's working in cold email right now, with examples" and gets a tight sourced answer from his own archive - intent decomposed into a search cone, budgeted evidence, sources expandable, and a question about what people are saying does not return twenty videos and zero tweets when 174 tweets match. **The trust bar:** an answer is trustworthy only if every citation resolves to a real stored item; the model can never invent a source, and an answer that cannot be verified says so. What embarrasses him: a "SEARCH ERROR", a 470-item "need attention" pile, a citation not in the archive, a brief that reads like a status report. What good looks like: he stops being able to tell the difference between asking his archive and asking a well-read friend. The Library exists so he can verify storage; it is never the destination, and polishing it is not progress.

## 11. D-063 box-ref fix - counsel gate CLEARED, fix LANDED (2026-11-20)

- **All gates cleared and fix landed.** Littlebird's D-063 endorsement captured verbatim via hy4-flash vision subagent (`ses_e05819c15ffestAKoQeMjDaBAh`, sentinel paste PASS): she endorsed all 10 D-082 gaps, gap 10 with rider "file the OF row first". Full reply: `C:\Users\mohit\.windows-harness\scripts\LB_CLIP_p1reply.txt`. Counsel ~9.5-9.6 (>9.4) + endorsement satisfied. Rider honored: OF-195 row filed FIRST.
- **Fix:** one-line change to protected `manifest.py:narrow()` - box rows emit the original `@box:bN` (scored by best constituent); segments unchanged. Regression test `test_narrow_preserves_box_identity_and_still_pulls` in `tests/test_manifest.py`; all 22 tests pass. Full suite 623 collected / 620 pass / 1 failure (environmental disk-dip 503 STORAGE_BUSY) / 0 errors / 2 skipped. Ledger OF-195 OPEN -> FIXED. The "NOT LIVE YET / do not restart Core mid-soak" claim was SUPERSEDED by counsel 9.6 (restart gate scoped only to the memory-ceiling experiment, not pure code fixes); fixes went live via `scripts\restart.ps1` (~12.2 s) with the soak child steered to resume from cursor.
- **Protected D-082 batch landed 2026-11-20 ~20:50-23:xxZ:** OF-191/192/193/194 + OF-186/187/190 (list_boxes, AI/verbatim labels, full non-contiguous ranges) - 20 MCP tools registered, 13 tests pass, ledger rows flipped FIXED; OF-188 stays INVALID, OF-189 open (quota-gated). A/B harnesses, counsel threads, byte-identical proof, test-interpreter gotcha (`.venv\Scripts\python.exe` only, not `C:\Python314\python.exe`) and false alarms are in evidence archive §2-3. Box pipeline stays intact (non-contiguous grouping by design); do NOT rebuild it.
- **OF-185 STAGE 1** (curated cross-platform author display, 8 merges, two Christians kept separate, Harsh/Harshbir excluded) landed + live-verified, ledger OPEN -> PARTIAL; STAGE 3 auto-merge still gated (see §7 item 11). Curated map: `docs\OF-185-CURATED-AUTHOR-MAP-2026-11-20.md`.

## 12. Live Area E verification 2026-11-23 (read-first; NO protected file changed)

- **2 parked rows - CLOSED operationally, no code change.** `waiting` = `ai_status='failed' AND ai_retry_after > now` (llm_queue.py `_bucket_counts`, ~L780). The 17:17:56Z `detailed_batch` call returned JSON `{'id','kind','title','content'}` - an INPUT item echoed back, with no `description`/facets. `parse_detailed_batch` (llm.py:495-535) -> `_rows_from` finds no `results`/`result`/`items`/`descriptions`/`output`/`responses` list and no list-of-dicts, so it raises "Response has no 'results' list". With `status=None` and no provider `retry_after`, `_fail` (llm_queue.py:~195-228) treats it as non-provider: bumps attempts and parks 15 min. This is a transient MODEL output-shape miss, not a code defect. Accepting that shape would have copied raw item `content` into the AI description (D-060 violation), so the parser was CORRECT. Narrow unpark via existing `POST /v1/llm/unpark` (`tables:["tweets"]` 1 row; `tables:["articles"]` 1 row) restored both to pending and the worker completed them (long 412->413, articles 56->57). **Do not harden the parser for this shape - hardening would fake an AI description.**
- **Box drain 334 -> 363+ with 0 errors (gate 13 applied).** `PUT /v1/settings {"llm":{"box_min_minutes":13}}` at 18:06:47Z (the earlier top-level `{"box_min_minutes":13}` was a no-op - worker reads `data.llm.box_min_minutes`, llm_queue.py:733,789,868 / llm_routes.py:42). `boxes.pending` 0->53 then done 334->335->336->337->...->363, 0 errors; pending 24 at the later poll. Full: LLM detail file §F-G.
- **MCP surface re-verified LIVE (2026-11-23T17:30Z):** fresh SSE client (`mcp.client.sse.sse_client("http://127.0.0.1:3010/sse")` + `ClientSession`) -> `list_tools()` returned **21 tools** (including `errors`); `call_tool("errors", {"facet":"llm","unresolved_only":True,"limit":10})` returned `CALL_OK True` and "Errors: 707 unresolved / 2150 total recorded. Showing 2 unresolved error(s) facet=llm" - both `LLM_DETAILED_BATCH_FAILED` rows (05:26 "8 items", 17:17 "2 items"). Tool is live and honest. (Stale/amber ledger counts: Area G notes, G agent.)
- **Error-ledger rows are historical log, not queue state:** `/v1/errors/retry` accepts only `source=x|youtube` and retries SOURCE CAPTURE; a `source=llm` call would 400 `INVALID_SOURCE`. No HTTP route resolves one ledger row; `repository.resolve_errors_for_item` deliberately skips `system:*` sentinel runs and facet errors (D-104). Do NOT mass-resolve and do NOT call `/v1/errors/retry` on them.
- **Protected-file gate:** no edit to `llm*.py`/`mcp*.py`; no counsel verdict or OF row required.

## 13. Retrieval-quality gap: embeddings-null rows vs the stale "fully drained" claim (2026-11-23, subagent, read-only)

- **26 empty-text tweets, 15 no text/no media + 11 image-only - OPEN, structural. Owner: product decision (main).** All `content_state=complete`, `ai_status=NULL`, no queue row. Root cause proven in source: `indexing.py:backfill_embeddings` selects only rows with `trim(COALESCE(NULLIF(clean_text,''),raw_text,''))<>''` (L26) and clears vectors on empty-source rows (L23-25). They are structurally un-embeddable; embedding them would require inventing text from images or fabricating placeholders (D-060). No safe existing endpoint. Options needing a real decision: keep as keyword-only shells (current honest behavior), re-capture text via a detail pass (capture path, browser), or accept as permanent flagged gaps (D-059). Exact IDs + probe method: evidence archive §4.
- **`test_art_123` test artifact leaked into production articles - OPEN, data hygiene. Owner: main.** url `https://x.com/i/article/test_art_123`, title "test article fallback url", empty text, collected 2026-09-18. No delete endpoint exposed; destructive removal needs his call. Inflates `articles complete` by 1 and is the one article without embeddings.
- **32 gate-held pending AI jobs - not a defect. Owner: Bharat (model/spend choice).** provider 429 `FreeUsageLimitError` with explicit `retryAfterMs≈18,938,000` (≈5.26 h) - an observed limit, NOT an assumption. They drain when the quota gate lifts / provider changes; do not unpark, do not switch provider/model. Poll 19:26Z/19:33Z: boxes pending 24/done 363; short 3/946; long 3/414; threads 1/232; articles 1/57; waiting=0, needs_attention=0 in every bucket. Full: LLM detail file §G.
- **30 partial tweets / 2 preview articles - CLOSED as honest D-059 marks; no owner needed.** They HAVE text and embeddings, `ai_status=NULL` but no `ai_summary`; these are marked partial/preview ("prefer marked partial over fake complete"), already searchable. Do not requeue, do not mass-resolve. IDs in evidence archive §4.
- **CONTRADICTION RESOLVED - supersedes the stale "fully drained / placeholders cleared" claim:** "0 pending" was true at 17:31Z only; 32 gate-held jobs now exist, and the 26+1 embeddings-null rows were never drainable (no queue row). No drained/cleared claim without re-checking `archive_status` and `/v1/llm/status`.
- **2026-12-16 (Waves 55–57 `25e0963`/`d140d35`/`97315a8`, live-verified):** 91/91 (100%) MCP parameter descriptions; `WeeklyPulse`/`PulseData` emit valid `youtube:<id>` refs; `daily_brief` emits overflow telemetry; `read_media` uses `extracted_text:` (zero `ocr_text:`); `pull` labels quoted images distinctly (`#### Quoted Tweet Images`) and includes `thread:<id>`; `Research`/`Search` apply `detectTemporalIntent` (15/15 top hits Oct–Dec 2026); `TrendingTopics` enforces multi-author & stopword filters; `ExpertDossier` enforces quality floor & `sanitizeArticleTitle`; `drain.go` fails over `agy` 429→Gemini HTTP; `drain-llm` queue reached **0 remaining unclassified** (`Peak WS 7.89 MiB`).
- **2026-12-16 (Mega-Wave 58, `dc25805`, verified — MCP 10× GTM intelligence):** `research.go`, `tools.go`, `dossier.go`, `gtm_intel.go` — `Research` adds `extra_vecs` + `tweet_media_fts` + inline `↳ Visual:` summaries + `'story'` exclusion; `Pull`/`ReadSource` include reply parent + thread header/quotes + article media; clickable YouTube `[MM:SS-MM:SS](url)` deep links in `Pull`/`ListBoxes`/`ExpertDossier`; visual `tweet_id` dedup + orphan-thread rescue in `BriefBundle`; unified `extractTrendingTokens` for current vs prior-30d baseline in `TrendingTopics`.

## Live State Snapshot (2026-12-17 — Loop 11 `abe600d6` `8.8/10` (0 P0s) → Wave 71)
- **Primary Transport (`D-122`) & Memory (Loop 11 Live, 0 P0s):** Stateless Streamable HTTP `POST http://127.0.0.1:3011/mcp` (`MCP-Protocol-Version: 2025-03-26`, `GET /mcp -> 405`, `DELETE /mcp -> 200`, `OPTIONS /mcp -> 204`, **32 tools**, 91/91 param descriptions; `ti-core.exe` IDLE `0.0 MiB / 0.0%`, active `< 50 MiB`). Stdio fallback `bin/ti-mcp.exe` (`debug.SetMemoryLimit(11 << 20)` + `FreeOSMemory`) → Peak WS **`18.39 MiB`** / Peak Private **`21.89 MiB`** (`< 24 MiB` PASS).
- **Wave 71 P1/P2 Closures:** `DailyBrief`/`BriefBundle` excludes raw `RT @` rows across `IN BRIEF`, `posts`, `threads`, `visuals`, and `CROSS-PLATFORM CONVERGENCE` (`TestWave71DailyBriefExcludesRawRetweets`); `CampaignDiagnose` enforces shared max-3/author `authorCap` across Section 5 (YouTube) via `CuratedXForYT` (`TestWave71CampaignDiagnoseYouTubeAuthorCap`); `ti-bridge` preserves caller `Origin` header when provided; `research` excludes trimmed `<0.15` low-rel tail rows from `NotShown`.

<!-- WAVE72_AREA_E_TAIL_START -->
- **Wave 71 Shipped (`2d7d0dbc`) → Loop 12 & Unified Multi-Source Roadmap (`D-128`, `D-129`):** Wave 71 Area E P1/P2 closures shipped (`TestWave71DailyBriefExcludesRawRetweets`, `TestWave71CampaignDiagnoseYouTubeAuthorCap`). Next retrieval milestones: (1) 100% Cloud X Bookmarks unified search/Vision/MCP preservation (`D-128` `is_bookmarked=1`, `origin/cloud-x-feed:bookmarks_feed.json` → `ti-core.exe sync-cloud`, `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.1; Brave polling REJECTED); (2) LinkedIn full-post + multi-image carousel unified search/Vision/MCP (`D-129`, `context/LINKEDIN_INITIAL_PLAN.md` v1.0, `work areas/J - linkedin.md`).
<!-- WAVE72_AREA_E_TAIL_END -->
