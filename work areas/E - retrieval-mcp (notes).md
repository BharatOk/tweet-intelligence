# Work Area E - Retrieval, embeddings, UI & MCP/LLM (the product) (Project & Session Notes)

Owning file for Area E's live state and next actions. Definition: `work areas/E - retrieval-mcp (intelligence).md`.
Intent: `docs/PRODUCT-INTENT-MCP.md`. Spend/quota: `docs/QUOTA-ONE-PAGER.md`. Evidence: `docs/AGENT-LOOP-LIVE-2026-11-18.txt`, `docs/LLM-LAYER-LIVE-2026-11-18.json`, `docs/INDEX-OOM-EVIDENCE.txt`, `docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`, `docs/X-SOURCE-PROJECTION-NOV12.json`.
Detail files (D-093): `work areas\E - retrieval - LLM queue & model routing detail.md` (provider/settings/backfill/ceiling/queue/box-gate/drain/monitor operational history); `work areas\E - retrieval - evidence archive.md` (full PASS/sweep/A-B/OF-fix history, raw ID/endpoint logs). One home per fact: historical specifics live there; main holds current truth, directives, standards, owners and open loops.

- **D-092 (2026-11-20, DIRECTIVE): LLM model routing + fallback key + third topic-box layer + opencode backlog path - authoritative spec `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`.** Classifier -> 3.1 Flash Lite; description writer -> Gemini 4 Hydrogen + 3.8 Flash fallback; NEW third hydrogen-class layer for non-short YouTube topic boxes ONLY (one transcript per request; remove topic-box logic from description layer); 429 quota -> auto-swap to backup key (NOT a hard gate); during build/backlog route LLM through local opencode CLI (Iceman free / Big Pickle), Gemini API path reserved for after project complete + backlog cleared. 429 is NOT a Bharat-only blocker. Status: SPEC 2 (fallback) implemented + 14 unit tests pass, OF-197 PARTIAL, protected-file change uncommitted, live 429 confirmation pending by policy. Full routing detail: LLM detail file §A; Q1-Q4 SPEC decisions: SPEC file.

## 1. Project identity (area)

The product itself: the local MCP server as his desktop agents' intelligence layer, so an agent he already runs can search his archive intelligently and autonomously work from it on his behalf - sourced, budgeted, minimally polluting, never a wall of context.

## 2. Goals register (area)

**Explicit:** the MCP server is the product (D-059); every claim traceable to a stored record (D-031); manifest-first descriptions never exact text, ads/stories rejected, one description per long post/thread/article (D-060); one ref returns one whole Topic Box (D-061); batching to the minimum request count (D-060 amendment); the protected set changes only through Littlebird (D-063).
**Implicit:** he will never open the Library; he judges the product by handing an agent a real problem (his 0.6% reply-rate example) and watching it work; token budget is a feature; "placeholder" is a visible lie; he wants an archive that feels like a well-read friend; one clean request beats ten small ones.

## 3. Current state (2026-11-23; full PASS/verification history in evidence archive §1-3)

- **Batched path (verbatim):** 150 short posts / 60 long items per request, keyed by sent id; `max_output_tokens` 65,535 with a 32,768 -> 16,384 -> 8,192 ladder; `_strip_json` salvage; `BatchGap` (20 attempts) for omitted rows; text-first job order (`e1bc93c`).
- **PASS baseline (numbers/commits in evidence archive):** agent loop proven live/unattended (~5,000 tokens, 19-tool server); no monoculture (OF-176, 3+ families, 4 kinds); one X post one source (32,589 wasted tokens -> 0); fusion weights measured and closed (MCP equal; REST 0.85/0.15 filed, not applied); weak-query honesty (`WEAK_COVERAGE_SIM=0.55`, `3b1e6d1`, 21/21 tests); breaker/queue honesty (OF-177); index survives reality (`c5ecf50`, `52fca6c`, `22f988a`, `455a625`/`a7ed8d5`); box descriptions end on whole words (0 bad tails across 145 tracks / 2005 boxes); listings never cut a word and never promise undone work; search cost independent of question length (OF-050, 28.4 s -> 10.3 s at 30 words); budget ~6,930 tokens as corpus grows; independent embed audit (179 items, keep/do-not-regenerate).
- **D-066 (verbatim user directive, 2026-11-19): "If you're using that method, keep monitoring AGY so it does not create silent failures."** The AGY method stays - the Core queue worker spawning short-lived `agy --print` calls through the production write path is the sole generator; T3 sub-agents may monitor/report only; no claim/submit bridge, no second DB writer; the no-Gemini rule is lifted only for this backfill. Monitor shipped (`a310f88`) + live proof of a real 503 auto-pause caught without silence: LLM detail file §E.
- **Live truth is §12/§13 below, not the old "0 pending / fully drained" snapshot.** That 17:31:23Z reading was moment-in-time; §13 supersedes it (32 gate-held pending jobs; 26 tweets + 1 article embeddings-null by design). Operational history: LLM detail file §B-H.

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
- **Claude "Add custom connector" dialog cannot host our MCP server (2026-11-20).** Core is local-only `127.0.0.1:3010/sse` behind a 403 `FORBIDDEN_ORIGIN` trust boundary; the dialog needs public HTTPS. Working path: Desktop config `npx -y mcp-remote http://127.0.0.1:3010/sse` (live handshake PASS). Detail: evidence archive §1.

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
3. **Author weighting and topic clustering** - evaluate against the 0.6%-reply-rate use case before adding. (owner: product/main)
4. **Chunk-ref drift after re-chunk** - version refs or accept the drift explicitly.
5. **REST `/v1/search` omits `ai_summary`** while the MCP manifest returns it as `desc`; a REST-only agent must do N+1 fetches to judge relevance. Filed, not fixed: `search.py` is protected (D-063) and the MCP surface is the product. (REST also showed 2 cross-kind duplicate families; MCP dedups.)
6. **MCP sync path** - confirm no production caller blocks the event loop.
7. **Littlebird's last condition:** one clean backup-window morning cycle with the queue inside budget, and his judgment of the refs. The refs-judgment request (5c) is written up ONCE in `docs\BHARAT-ASKS-PACKET.md` #1 with the full real-GTM evidence (`docs\AGENT-LOOP-LIVE-2026-11-18.txt`, 0.6% reply-rate example) - verify it was actually presented to Bharat in chat (writing the doc != surfacing the gate).
8. **Trigger-A ledger embedding re-probes** (OF-048/049/065/081/084/147 + OF-145/173, OF-089/090) - enabled by the idempotent backfill; not recorded as done.
9. **Embeddings E2E deeper engine checks** (384-dim, determinism, cosine ordering, cross-kind research) delegated to independent verifier; record its numbers when reported.
10. **Box gate 13 (D-098) remaining drain:** 50 -> 24 eligible videos still pending at ~3 min each; the 9 curated 13-15 min IDs still pending (picker sorts `fetched_at DESC`). Owner: the automatic Core worker; main only if he wants the 9 prioritised. Detail: LLM detail file §F.
11. **OF-185 STAGE 3** canonical-author auto-merge still gated on disk healthy + backup restored + soak complete + Bharat ratifies default behavior. **OF-189** (box coverage) stays open (quota-gated). **D-083** run-end/upsert-stall classes root-caused, permanent fix counsel-gated (>9.4) - do not re-file. Full: evidence archive §2-3.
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
