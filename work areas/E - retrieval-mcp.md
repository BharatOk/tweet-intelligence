# Work Area E - retrieval-mcp

> **Live Status (2026-12-19 - Mega-Wave 102 @ `78a24d74` (`BIN_SHA`), source `2349049f` - Loop 29 P2/P3 closed):**
> - **Mega-Wave 102:** MCP `23` tools (`69/69` param descriptions); 10/10 loopback requests `200` under maintenance load (max `455 ms`, 0 timeouts; `P2-1` closed).
> - **Wave 101A (`D-134`) closures:** `69/69` param descriptions; `23` default MCP tools; `D-122` clients connected (`opencode`, `.claude.json`, `.gemini/settings.json`).
> - **Known gap:** Loop 28 `P2-1` DB-backed HTTP endpoints can time out during concurrent `backfill-vectors` + `drain-llm` maintenance.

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
<!-- WAVE72_AREA_E_UNIFIED_START -->
- **Unified Cloud X Bookmarks Retrieval (`D-128`, Code-Ready Wave 74 — `context/X_BOOKMARKS_INITIAL_PLAN.md` v1.1; Brave REJECTED):** `SyncBookmarksFeed`, `OR COALESCE(is_bookmarked,0)=1` in `media_sync`/`media_vision`/`drain`/`MediaStats`, MCP `bookmarked_only` (`search`, `whats_new` exact empty wording), and `9/9` Python `unittest` are verified; live ingestion of `bookmarks_feed.json` awaits user GitHub Secrets `X_AUTH_TOKEN` + `X_CT0`.
- **Unified LinkedIn Experts Retrieval (`D-129`, Wave 74 Verified -> Wave 75 Code-Complete — `context/LINKEDIN_INITIAL_PLAN.md` v1.0 & `work areas/J - linkedin.md`):** `search(kind="linkedin")`, `research(kind="linkedin")`, `pull(linkedin:<id>)`, `read_media(linkedin:<id>)`, `expert_dossier`, `list_experts`, `whats_new`, `daily_brief`, `archive_status`, `LinkedInVisionFunc` (`D-114`/`D-125`), and post-text `extra_vecs` are live-verified. Wave 75 closes `read_source(linkedin:<id>)`, re-embedding/FTS-indexing `vision_summary`, by-ref `enabled=1` joins, and LinkedIn MCP tool descriptions; live cloud feed awaits user GitHub Secret `APIFY_TOKEN`.
<!-- WAVE72_AREA_E_UNIFIED_END -->

- **Drain the backlog** (314 boxes + remaining text). Then the manifest stops being placeholders, which is the last of Littlebird's five conditions that is still open in substance.
- **One production `backfill-embeddings`** to clear legacy placeholder vectors.
- **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle, with numbers reported.
- **Author weighting** and **topic clustering** - named, not built; evaluate against the 0.6%-reply-rate use case before adding.
- **Research UI** - optional; a "Research" box would let him see what the agent sees. Not the product.
- **Chunk-ref drift after re-chunk** - a stored ref can point at different text; either version refs or accept the drift explicitly.
- **MCP sync path** - confirm no production caller blocks the event loop.
- **Littlebird's remaining condition:** one clean backup-window morning cycle with the queue inside budget and his judgment of the refs.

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

## 10. What "Done" looks like to him & how things are supposed to work

Everything else exists to feed this. "I'm never going to use the library... The whole point of this app is so that I never have to look at any library," and "I don't want the harness. I want the app." Done has three faces. **The agent, unattended:** he points an agent at the local MCP server with a real GTM problem - his own example is a campaign at a 0.6% reply rate - and the agent works it end to end: frame angles, `search` for tables of contents, `pull` the best refs under one budget, `narrow` as the question sharpens, `read_source` only where it matters, across tweets, threads, articles and long videos, with no context flooded. **The answer:** he asks "what's working in cold email right now, with examples" and gets a tight sourced answer from his own archive - intent decomposed into a search cone, budgeted evidence, sources expandable, and a question about what people are saying does not return twenty videos and zero tweets when 174 tweets match. **The trust bar:** an answer is trustworthy only if every citation resolves to a real stored item; the model can never invent a source, and an answer that cannot be verified says so. What embarrasses him: a "SEARCH ERROR", a 470-item "need attention" pile, a citation not in the archive, a brief that reads like a status report. What good looks like: he stops being able to tell the difference between asking his archive and asking a well-read friend. The Library exists so he can verify storage; it is never the destination, and polishing it is not progress.
