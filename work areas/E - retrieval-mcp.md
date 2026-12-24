# Work Area E - retrieval-mcp

> **Live Status (`v22` — `SOURCE_SHA_v22 = a9555fcf54556219bd15f2230f8b914d6347ab42`, `BIN_SHA_v22 = b39f4eec443e83ee2fde326b7e39d3b768bee717`):**
> - **Live DB parity (`v22`):** `28/28 bookmarks` (`17/17` media Vision), `55 LinkedIn posts` (`32/32 LinkedIn media Vision`), `3,300 complete tweets` (`32` partial, `watchlist=0` unembedded, `2,765` `extra_vecs`), `923 videos (845 complete)`, `tweet_media` `1,312/1,196/730` (`total/downloaded/vision`).
> - **Server-Side `exclude_refs` + `exclude_ledger_path` (`v22` LIVE-PROVEN):** All 19 discovery tools expose & enforce pre-truncation exclusion across stdio & Streamable HTTP (`:3011/mcp`) with live `[exclude_refs: N unique (excluded M known hits)]` telemetry footer, truthful `BROWSE MANIFEST (0 net-new rows — excluded 28 known hits of 28)` exhaustion notice, and uniform non-oracle `[exclude warning: exclude_ledger_path unreadable or invalid]`.
> - **Wave 109-110 Area E:** media base64 single-image cap + legacy OCR label, bookmarked manifest param clamps, `Narrow` metadata-only fallback (0 `desc [verbatim]:`).
> - **Mega-Wave 112 closures:** `D-060` `browseManifest` emits `[undescribed]` (never verbatim `clean_text`); `search.InputSchema` exposes `query` alias; `research.InputSchema` exposes `bookmarked_only` wired to `ResearchBookmarked`; `search_tweets.historical` fixed; redundant per-tool GC removed (centralized in `reclaimAfterCall`); `ti-bridge` bounded `120s`/`30s` proxy deadlines + dead-PID early wake exit + dead CORS cleanup; SSE full-channel returns `503 session_queue_full`; `TestWave103ToolSchemasAndBackpressure` PASS. Concurrent `backfill-vectors`+`drain-llm` while querying `status`+MCP `search`/`pull`/`archive_status`: **5/5 HTTP 200**, 0 timeouts (`P2-1` **CLOSED**).
> - **`D-122` status:** 5/5 desktop clients wired to `http://127.0.0.1:3011/mcp` (Claude, Gemini, OpenCode, T3 Code, Cursor); stdio is legacy fallback only.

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

## 11. Open loops / tasks / jobs

- **Unified Cloud X Bookmarks Retrieval (`D-128`, LIVE-PROVEN):** `28/28` bookmarks (`17/17` media Vision) live in SQLite + FTS5 + `extra_vecs`; MCP `bookmarked_only` live across `search`, `research` (`ResearchBookmarked`), and `whats_new`.
- **Unified LinkedIn Experts Retrieval (`D-129`, LIVE-PROVEN):** `55` LinkedIn posts + `32/32` media Vision live in SQLite + `linkedin_posts_fts` + `linkedin_media_fts` + `extra_vecs`; full MCP coverage (`search`, `research`, `pull`, `read_source`, `read_media`, `expert_dossier`, `list_experts`, `whats_new`, `daily_brief`, `archive_status`).
- **`D-122` desktop clients:** 5/5 wired to `http://127.0.0.1:3011/mcp` (Claude, Gemini, OpenCode, T3 Code, Cursor); stdio is legacy fallback only.
- **Drain queue:** `drain-llm --limit 5` exits `0` cleanly via HTTP failover.
- **Optional Research UI:** Not required (`D-059`: MCP server is the product, not a UI).

## 10. What "Done" looks like to him & how things are supposed to work

Everything else exists to feed this. "I'm never going to use the library... The whole point of this app is so that I never have to look at any library," and "I don't want the harness. I want the app." Done has three faces. **The agent, unattended:** he points an agent at the local MCP server with a real GTM problem - his own example is a campaign at a 0.6% reply rate - and the agent works it end to end: frame angles, `search` for tables of contents, `pull` the best refs under one budget, `narrow` as the question sharpens, `read_source` only where it matters, across tweets, threads, articles and long videos, with no context flooded. **The answer:** he asks "what's working in cold email right now, with examples" and gets a tight sourced answer from his own archive - intent decomposed into a search cone, budgeted evidence, sources expandable, and a question about what people are saying does not return twenty videos and zero tweets when 174 tweets match. **The trust bar:** an answer is trustworthy only if every citation resolves to a real stored item; the model can never invent a source, and an answer that cannot be verified says so. What embarrasses him: a "SEARCH ERROR", a 470-item "need attention" pile, a citation not in the archive, a brief that reads like a status report. What good looks like: he stops being able to tell the difference between asking his archive and asking a well-read friend. The Library exists so he can verify storage; it is never the destination, and polishing it is not progress.
