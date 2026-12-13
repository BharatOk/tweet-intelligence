# Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product) (Project Intelligence)

Owning file for Area E's durable record. Root: `project intelligence.md`. Sibling: `work areas/E - retrieval-mcp (notes).md`.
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
