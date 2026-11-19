# Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product) (Project & Session Notes)

Owning file for Area E's live state and next actions. Definition: `work areas/E - retrieval-mcp (intelligence).md`.
Intent: `docs/PRODUCT-INTENT-MCP.md`. Spend/quota: `docs/QUOTA-ONE-PAGER.md`. Evidence: `docs/AGENT-LOOP-LIVE-2026-11-18.txt`, `docs/LLM-LAYER-LIVE-2026-11-18.json`, `docs/INDEX-OOM-EVIDENCE.txt`, `docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`, `docs/X-SOURCE-PROJECTION-NOV12.json`.

## 1. Project identity (area)

The product itself: the local MCP server as his desktop agents' intelligence layer, so an agent he already runs can search his archive intelligently and autonomously work from it on his behalf - sourced, budgeted, minimally polluting, never a wall of context.

## 2. Goals register (area)

**Explicit:** the MCP server is the product (D-059); every claim traceable to a stored record (D-031); manifest-first descriptions never exact text, ads/stories rejected, one description per long post/thread/article (D-060); one ref returns one whole Topic Box (D-061); batching to the minimum request count (D-060 amendment); the protected set changes only through Littlebird (D-063).
**Implicit:** he will never open the Library; he judges the product by handing an agent a real problem (his 0.6% reply-rate example) and watching it work; token budget is a feature; "placeholder" is a visible lie; he wants an archive that feels like a well-read friend; one clean request beats ten small ones.

## 3. Current state

- **PASS - the loop is proven live, unattended** (`tools/agent_loop_check.py`): `search -> pull -> narrow -> follow-up` on a real GTM problem, ~5,000 tokens total, against the same 19-tool server an agent uses (`research` is the first tool, "START HERE for any GTM question").
- **PASS - no monoculture** (OF-176 fixed and live): his three real questions return 3+ families every time on live MCP over SSE and 4 kinds on live `/v1/search`; per-kind and per-family floors with `WEAK_FAMILY_REL`.
- **PASS - one X post is one source** (OF-176 mechanism 4): cross-kind duplicate rows 3-of-6 queries -> 0, 32,589 wasted tokens -> 0, on the live server.
- **PASS - fusion weights measured and closed** for the MCP path (equal weights retained); REST `0.85/0.15` measured better on the Library pool but filed, not applied.
- **PASS - `search` names a weak query out loud** (`3b1e6d1`). `best sem` was already in the header, but the rows still printed `rel 1.0`, so a nonsense question read as a perfect match. Now any query whose best semantic similarity is under `WEAK_COVERAGE_SIM = 0.55` carries `WEAK COVERAGE: best semantic similarity 0.37 is below 0.55 - rel is rank within this query, not match quality; reword before trusting these rows.` Live MCP check: real queries 0.64 / 0.66 / 0.71 with no warning, nonsense 0.37 / 0.39 / 0.53 with the warning every time; the real-query output is byte-identical to before. No row is hidden - this is honesty, not a cutoff. `tests/test_manifest.py` 21/21 (two new cases).
- **PASS - breaker and queue honesty** (OF-177): one provider gate, durable per-row park, attempt ceiling -> terminal, `POST /v1/llm/requeue`, `PermanentJobError`, honest buckets pending/waiting/needs_attention/done.
- **PASS - index survives reality:** empty-index options 1+3 (`c5ecf50`), option 2 `_HeavyDb` per-statement lock (`52fca6c`), OF-178 NULL-cutoff fix (`22f988a`), OF-179 memory fix (`455a625` + `a7ed8d5`) - cold build completes, 0 OOM warnings, pool ~238/488 MiB.
- **PASS - batching shipped:** 150 short posts / 60 long items per request, keyed by sent id; `max_output_tokens` 65,535 with a 32,768 -> 16,384 -> 8,192 ladder; `_strip_json` salvage; `BatchGap` (20 attempts) for omitted rows; text-first job order (`e1bc93c`).
- **IN PROGRESS - the backlog drain.** Live at last check (2026-11-19): all text done (short 632, long 239, threads 141, articles 29), boxes **243 done / 84 pending and falling (fresh 2026-11-19 ~09:50Z)**, `needs_attention` 0, gate open, worker alive, monitor verdict `OK`, 0 missed runs, rejected posts {ad 83, story 288}. Monitor verified healthy ~09:26Z: Windows Task Scheduler job `Tweet Intelligence Backfill Monitor` (lastResult 0, 5-min cadence) — not a T3 task, so immune to the thread-binding defect that stalled the soak watchdog. Drain is **FREE via `agy`** — the paid-key question is resolved by events and never re-asked. **Measured box rate over a long window: 83 videos in 2h35m = ~1.9 min per video.** The earlier "1 box per ~3.7 min" was taken inside a gated window and is superseded. **D-066 amended by the user (2026-11-19):** after the AGY clarification he said, verbatim, "If you're using that method, keep monitoring AGY so it does not create silent failures." So the **AGY method stays** - the Core queue worker spawning short-lived `agy --print` calls through the production write path is the sole generator; the "idle for hours" observation was one leaked stale PID (16236 since 11/15), not the active drain (~1.9 min/video on fresh short-lived PIDs). Requirement now: **actively monitor AGY so it cannot fail silently** - poll `/v1/llm/status` + `/v1/llm/errors` on an interval; watch `needs_attention`, provider gate, box done/pending velocity and PID ages; surface a stall immediately. No claim/submit bridge and no second DB writer: counsel (8/10, below implement bar) noted generation still goes through `agy`, a protected D-063 file would take added risk, and a sub-agent cannot hold a 700k-char transcript. T3 sub-agents may monitor/report only. The "no Gemini" rule is lifted only for this backfill. **Monitor shipped (`a310f88`):** `scripts/monitor-backfill.ps1` + scheduled task `Tweet Intelligence Backfill Monitor` (5-min, principal Bharat/Interactive/Limited, `IgnoreNew`, 3-min cap). Read-only: polls `/v1/llm/status` + `/v1/llm/errors`, appends one JSON line to `%TEMP%\opencode\backfill-monitor.jsonl`, writes latest snapshot to `%TEMP%\opencode\BACKFILL-HEALTH.txt`. Verdicts: OK / GATED (visible cooldown, not a failure) / NEEDS_ATTENTION / STALL (no done-progress for 15 min with gate open) / DRAIN_COMPLETE / CORE_UNREACHABLE, with distinct exit codes. A true stall or Core-down cannot pass silently now. First live fire 01:01:46 EST `LastResult=0`; active drain advancing 151/176, worker alive, gate open, needs_attention 0.
- **PASS - the box-description truncation is fixed and proven on live data** (2026-11-18). Pre-fix, 5 of 14 boxes on `7mEK5wZHpto` ended mid-word ("...and the", "...FDA/EU regu"). After the parser fix, the next track built - `f4E1TLVThOM`, 8 boxes - ran 229-273 chars and **every one ends on a whole word and a full stop, 0 bad tails**. Second census after 12 more tracks were built during the drain: **+12 tracks and +162 described boxes produced zero new bad tails** (104 tracks, 1,350 described boxes, 98 bad - all 98 in the 11 pre-fix tracks). The census now skips a box marked `unclassified`, whose description is the synthetic label "Unclassified: chunks the topic pass did not assign" rather than a model sentence; counting it had inflated the number by 30. Evidence: `docs/BOX-DESCRIPTION-FIX-EVIDENCE.txt`. **Re-verified 2026-11-19 during the soak (Core HTTP API only, never opens the production DB): `done_tracks=145 described_boxes=2005 unclassified_skipped=48 tracks_with_a_bad_tail=0 boxes_with_a_bad_tail=0`** - the extra 41 tracks / 655 described boxes built since the last census added zero bad tails. Box-description acceptance criterion holds across the whole rebuilt archive.
- **PASS - the 11 pre-fix tracks are queued for repair, not filed.** The earlier claim that repairing them would cost 1,200 boxes was wrong: it is 11 tracks, one request each. `wipe_boxes(db, keys)` now takes optional tracks and `POST /v1/topic-boxes/rebuild {"video_ids": [...]}` rebuilds only those; live it wiped exactly 11 (queue 205 pending / 120 done -> 214 / 111) and touched no transcript data. Box jobs drain newest-fetched first, so these old tracks rebuild after the current drain; their new descriptions are verified when they land. `tests.test_llm_routes.test_rebuild_can_target_one_track` pins it.
- **PASS - listings carry descriptions, and never cut a word in half** (`786420a`, live after the restart to PID 11048). `whats_new` over 7 days: 30 rows, 0 raw post bodies, 2 rows honest `(AI description pending)`, rejected `ad`/`story` rows absent. `narrow` over 6 refs: 4 descriptions clipped, **0 mid-word, 0 over the 240-char bound**. `search`: 6 rows, `8 duplicate rows hidden`, descriptions intact.
- **PASS - the listing no longer promises work nobody would do** (`bed6cae`, `c7f1cbd`, live after the restart to PID 20904). Before: **31 rows read `(AI description pending)` while the queue reported zero outstanding description work.** The 31 were thread members (described through their thread) plus one sub-200-char complete article the picker never takes. After: **118 rows = 84 tweets + 18 threads + 9 videos + 7 articles, `pending=0`**, every thread row carrying a real description, and `articles` buckets now 0 pending / 28 done. Threads had been missing from a listing headed "long-form posts only" even though they are the most common long-form kind. A partial capture now says `(partial capture - no description until the post is captured whole)` instead of promising a description.
- **PASS - a search's cost no longer grows with the length of the question** (OF-050, live after the restart to PID 14012). Measured on the real archive before: `kind=youtube` 7.4 s / 1 word, 8.9 s / 3, 16.5 s / 12, **28.4 s / 30** against the extension's 30 s abort. After: 8.5 s / 3, 8.4 s / 12, 10.3 s / 30; tweets 0.4-1.0 s; `all` ~10 s. Rapid repeats and 6 s-gapped repeats are the same 7.8-8.4 s, so the residue is the per-call transcript read, not an index rebuild. Counts are unchanged - 63 equivalence cases and `test_a_long_query_still_counts_every_word`; `tests.unit.test_search*` + `test_thread_semantic` 47/47 OK. Remaining: the first search after a Core start paid a 22 s cold build on a cold disk (30.3 s end to end once); a restart with the OS file cache warm measures **5.0 s** (build ~1.7 s), and a startup warm now builds it before anyone asks (`07f4659`, gated on free memory).
- **PASS - the agent loop still fits its budget as the corpus grows.** `tools/agent_loop_check.py` after boxes went 11 -> 111: 19 tools, 5 angles, 40 rows, 5 kinds, **~6,930 tokens** for search + pull + narrow + follow (manifest 4,843 + pull 867 + narrow 685 + follow 535), 8 refs chosen inside an 8,000-token allowance.
- **PASS - the video half works through the new provider** (2026-11-18). First real Topic Box built by `agy`: video `7mEK5wZHpto` ("Mushrooms for the Mind & Immune System | Paul Stamets"), 301 chunks -> 14 boxes, `status=done`, box `b1` carries three chunk ranges `[262160-911680] [1063919-1100080] [3067680-3109040] ms` and ~2,875 estimated tokens, with a description naming the specific mechanisms and numbers. This is the path that could have failed on prompt size, and it did not.
- **PASS - independent audit of the backfill descriptions** (Gemini 3.8 Flash sub-agent, read-only, 2026-11-18). 179 items sampled: 72 short posts, 37 long posts, 20 full threads, 50 rejections (20 verified individually). Specificity PASS (benchmarks, named tools, exact numbers), no raw post text in place of a description (0 of 129), short-post classification PASS (29 keep / 27 story / 16 ad in the sample), rejection sanity PASS (no actionable tactic post discarded), 0 empty, 0 truncated, 0 duplicated, 0 hallucinated. Verdict: **keep, do not regenerate.**
- **FILED - REST `/v1/search` omits `ai_summary`** (found by the same audit). The MCP manifest already returns it as `desc` (`manifest.py` selects `ai_summary` for tweets/threads/articles and renders `desc:`), so the product surface is correct; only the REST endpoint returns `clean_text` with no description. Not a product defect, and `search.py` is in the D-063 protected set, so it stays filed until there is a Littlebird reason to touch it. **Sweep 2026-11-19 added a named companion residual (evidence doc Batch 3):** REST `/v1/search` for "cold email reply rate" returned 30 rows / 28 canonical families — 2 cross-kind duplicate families (same id once as thread/tweet, once as article, e.g. `2121349111941337196`, `2122803977267871784`) — while the MCP `search` tool returned 25 refs / 25 unique families (0 duplicates). The MCP product surface dedups; the REST verification surface diverges. Recorded, not patched (protected path); do not read the MCP "one post one source" PASS as covering REST.
- **PASS - provider swap for the one-time backfill** (`66fc6d1`, `b3163e9`): `provider=agy` runs the identical prompt through `agy --print`; every caller, parser, receipt and write path is production's. Live: `provider=agy`, `model=gemini-3.8-flash-medium`.
- **OPEN - legacy placeholder vectors** need one production `backfill-embeddings`.
- **OPEN - chunk-ref drift after a re-chunk** (`#37` can point at different text).
- **OPEN - no author weighting, no topic clustering** (named by Claude, not built).
- **OPEN - no UI for the research layer** (optional; not the product).
- **OPEN - MCP sync path** still exists beside the async wrappers.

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

## 7. Open questions & next steps

1. **Finish the backlog drain** - boxes are the floor (314 one-request videos); text jobs are ahead of them by design.
2. **Restore production provider settings** when the backlog clears: `provider=http`, `model=gemini-4-hydrogen`, endpoint `.../v1alpha/models/{model}:generateContent`. Whether agy stays for daily runs is a business decision (model choice) — framed as hydrogen-steady-state vs agy-for-bulk in `docs\BHARAT-ASKS-PACKET.md` #3 (recommendation: agy for spikes, hydrogen steady-state; applies AFTER the drain). **Embeddings-untouched verified from code** (full statement in Area G notes item 9): the provider writes text descriptions only, all vectors are local `all-MiniLM-L6-v2`, so provider swaps never touch the vector space. 10-vs-10 quality comparison not done (reversible default, not a gate). **Request shapes confirmed from installed source (2026-11-19, for the 13:16Z post-drain wake):** `PUT /v1/settings` uses `config.py:286 update_settings` -> `_deep_merge`, so a partial body `{"llm":{"provider":"http","model":"gemini-4-hydrogen","endpoint":...}}` merges correctly (no full-settings replace needed).
3. **One production `backfill-embeddings`** to clear legacy placeholder vectors. Installed OpenAPI confirms `POST /v1/maintenance/backfill-embeddings` takes no request body (200 response); call it once through Core HTTP only, never open the production DuckDB.
4. **Ceiling step-down 512 -> 384 -> 256** after one clean backup-plus-build cycle, with numbers reported.
5. **Author weighting and topic clustering** - evaluate against the 0.6%-reply-rate use case before adding.
6. **Chunk-ref drift after re-chunk** - version refs or accept the drift explicitly.
7. **REST `/v1/search` omits `ai_summary`** while the MCP manifest returns it as `desc`; a REST-only agent must do N+1 fetches to judge relevance. Filed, not fixed: `search.py` is protected (D-063) and the MCP surface is the product.
8. **MCP sync path** - confirm no production caller blocks the event loop.
9. **Littlebird's last condition:** one clean backup-window morning cycle with the queue inside budget, and his judgment of the refs. The refs-judgment request (5c) is written up ONCE in `docs\BHARAT-ASKS-PACKET.md` #1 with the full real-GTM evidence (`docs\AGENT-LOOP-LIVE-2026-11-18.txt`, 0.6% reply-rate example) — verify it was actually presented to Bharat in chat (writing the doc ≠ surfacing the gate).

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
