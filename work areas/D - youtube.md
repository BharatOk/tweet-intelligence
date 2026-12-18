# Work Area D - youtube

> **Unified Authoritative Work Area Document** (merged from `D - youtube (intelligence).md` + `D - youtube (notes).md` per Bharat's 1-file-per-work-area directive, 2026-12-14). Zero flattening: all durable standards, "What Done looks like", architectural decisions, empirical proofs, and active open loops are preserved below.

<!-- WAVE69_STATUS_START -->
> **Live Status (2026-12-18 - Loop 19: Savant `8.9/10` (`9.0` code) - Neon `8.9/10` (`9.0` code), 0 P0s - @ `feb142fa`: `backfill-vectors -dry-run` `missing_youtube_spans=0 missing_youtube_videos=0`, 18/18 channels, 903 videos (842 complete) -> Audit Loop 20 Next, `D-119`/`D-120`/`D-125`):**
> - **Loop 18 Verified Live (`32d5acd1`, 0 P0s):** **18/18 enabled channels** healthy (`0` `last_error`); **901** videos (**841** complete, `0` orphan); **`56,790`** YT `chunk_meta` (`0` NULL `date_ts`, `764` distinct videos); **`796`** YT `extra_vecs` rows across **`77`** videos (`backfill-vectors -dry-run` = **`0` missing** across all kinds); **`336/343` `>=13m` complete videos boxed** (`7` `>=13m` complete videos have `0` `chunk_meta` rows); `3` `LIVE_STREAM_OFFLINE` videos backed off `+6h`; Wave 77 YT deep-match scoring (`gtm_intel.go`, `TestWave77YouTubeDeepTranscriptScoring` PASS); default `npm test` **70/70 files, `803/803` tests PASS**.
> - **Mega-Wave 79 YouTube IP-Blocking Strategy (RESOLVED / IMPLEMENTED, directed by Bharat 2026-12-18):** Proxy + `yt-dlp` fallback implemented for IP-block/429/PO-token errors (strictly preserving `D-086` no-fallback for genuinely uncaptioned videos): `go/internal/curlx/curlx.go` (`DoWithProxy`/`GetWithProxy` `--proxy <url>`), `go/internal/youtube/ytdlp.go` (`ResolveYouTubeProxy(dataDir)` `TI_YT_PROXY` env -> `data/config.json` `youtube_proxy_url`, `ytDlpMu` `D-125` concurrency=1 cap, `fetchTranscriptViaYtDlp` `--skip-download --write-subs --write-auto-subs --sub-lang <langs> --sub-format json3/srv3 --no-warnings --no-playlist --retries 2 [--proxy <url>]`, `shouldFallbackToYtDlp` on `blocked`/`429`/`exp=xpe`/`bot`/`no innertube_api_key`), `go/internal/youtube/sync.go` (proxy-aware `curlx` + `yt-dlp` fallback), and `go/internal/youtube/wave79_test.go` (3 unit tests: `TestWave79ResolveYouTubeProxy`, `TestWave79ShouldFallbackToYtDlp`, `TestWave79FetchTranscriptViaYtDlpParsesJSON3`).
> - **Remaining Open Items:** (1) Bounded `videos.description` backfill (`315/841` complete / `371/901` total still open); (2) real 2h transcript chunking/timing & niche unavailability variant tests.
<!-- WAVE69_STATUS_END -->

## Part 1 — Architecture, Standards & What Done Looks Like

Owning file for Area D's durable record. Root: `project intelligence.md`. Sibling: `work areas/D - youtube.md`.
Evidence: `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`, `docs/NEW-TRANSCRIPT-SEMANTIC-RETRIEVAL-OCT18.json`.

## 1. Standing directives & user standards (area-scoped)

- **D-029 [YouTube] (D).** Use the isolated API worker; no acquisition tabs. Honour policies. Persist channels, full parents, raw cues, chunks and vectors, and valid staging until ACK.
- **D-030 [source-links] (D).** Only an explicit original-source or timestamp click may open YouTube; close owned test tabs after verification. Never re-investigate confirmed personal YouTube browsing as an app fault.
- **D-031 [embeddings] (E, shared).** Verify parents, spans, pinned model and cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- **D-003 [project] (global).** YouTube is second to X; second does not mean optional.

## 2. Area overview (his terms)

The channels he tracks are fully transcribed and searchable, and he can find the moment inside a long video rather than scrubbing it. YouTube is second to X, but it is the place where "ask my archive" should feel most magical, because the answer is buried in two hours of speech.

## 3. What "Done" looks like to him & how things are supposed to work

- New videos arrive through the isolated API worker, transcribed with parents, raw cues, chunks and vectors audited complete, in the configured languages, honouring the Shorts and live policy.
- Staging is retained until ACK, and a targeted success never erases a full-channel warning.
- Premieres, missing captions and wrong-language videos are reported honestly as pending or unavailable, never fabricated as ready and never retried forever.
- The payoff he personally asked for: he asks "what did they say about X" and gets the actual segment, with a timestamp, from a 290,000-character transcript - not a summary of the whole video.
- What he would call a failure: a channel that silently stops being tracked, a transcript that claims complete with missing cues, or a video that retries forever instead of saying why it cannot.

## 4. All user standards

- Transcript acquisition uses the isolated API worker; never browser tabs (D-029).
- Only an explicit original-source or timestamp click may open YouTube; owned test tabs are closed after verification (D-030).
- Persist full parents, raw cues, hash, chosen track, end, spans and vectors. Channel metadata is not transcript completion.
- Valid unacknowledged staging is retained until ACK; a targeted success never erases a full-channel warning.
- Translation never substitutes for the requested language.
- Policies hold exactly as configured: 45 videos per channel, `en`, `include_shorts=false`, `include_live=true`, `include_archived_live=true`.
- YouTube is second to X and must never starve X work, but second does not mean optional.
- Unavailable is an honest answer: no captions, wrong language and premieres are reported, and source blocks trigger cooldown rather than endless attempts.
- Transcript completeness is audited, never assumed, and identity rules prevent wrong-channel capture.

## 5. Requirements & constraints

**Hard requirements**
- Acquisition only through the isolated API worker; no browser tabs, no scraping tabs.
- Full parent row: video identity, channel identity, language, chosen track, hash, raw cues, start/end, spans, vectors.
- Staging retained until ACK; a partial channel run cannot erase a full-channel warning.
- Requested language only; translation is never a substitute.

**Functional**
- Discovery honours 45/channel, `en`, shorts excluded, live + archived live included.
- Premieres, missing captions, wrong language and source blocks are terminal or cooled-down with a reason.
- Re-chunking and Topic Boxes consume stored chunks without altering the transcript.
- Segment retrieval returns the moment with a timestamp and a token cost far below the whole transcript.

**Non-functional**
- No acquisition tabs in his browser; no user-window disturbance.
- Ingest cost bounded; semantic chunking embeds sentence units (slower ingest, accepted).
- No infinite retry on a permanently unavailable source.

**Non-negotiables**
- Never fabricate a transcript; never claim complete with missing cues.
- Never let a targeted success erase a full-channel warning.

**Soft preferences**
- Prefer an honest "unavailable" over a fabricated ready.
- Keep YouTube strictly behind X in priority.

## 6. Problem landscape

**Resolved**
- Channel metadata mistaken for transcript completion - resolved: completion is parent + cues + hash + track + end + spans + vectors.
- A targeted success erasing a full-channel warning - resolved: warnings are separate state.
- Translation substituting for the requested language - resolved: rejected.
- Whole-video retrieval for a moment question - mechanism proven: a timestamped segment costs ~218 tokens against ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS).
- Re-chunking breaking semantic retrieval - fixed with a regression test (Claude, Oct 14).

**Unresolved**
- **Description & Topic Box coverage (reconciled Loop 16):** Live DB has **336/343** `>=13m` complete videos boxed (`7` `>=13m` complete videos have `0` `chunk_meta` rows; `796` `extra_vecs` rows across `77` videos; `backfill-vectors -dry-run` = `0` missing; `<13m` unboxed by gate 13). `videos.description` is populated for **315/841** complete videos (**371/901** total), still open for bounded backfill.
- **YouTube IP-blocking strategy — RESOLVED / IMPLEMENTED in Mega-Wave 79 (2026-12-18):** Directed by Bharat; implemented proxy-aware `curlx` (`DoWithProxy`/`GetWithProxy`) + `D-125`-capped (`ytDlpMu` concurrency=1) `yt-dlp` transcript fallback (`go/internal/youtube/ytdlp.go`, `sync.go`, 3 unit tests in `wave79_test.go`) on `blocked`/`429`/`exp=xpe`/`bot`/`no innertube_api_key` errors (`D-086` genuinely-uncaptioned rule preserved).
- **Unverified policy/track variants and honest-unavailability paths** are NOTRUN.
- **Chunking is untuned on real transcripts** - thresholds were only exercised on synthetic text; a 2-hour transcript timing was requested and not completed.

## 7. Solutions archive

- **[TESTED - PASS] Isolated API worker.** No acquisition tabs; the user's browser is untouched.
- **[TESTED - PASS] Full parent + raw cues + spans + vectors.** The audit (`docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`) is the standing proof.
- **[TESTED - PASS] Staging until ACK.** An interrupted ingest does not lose a valid transcript.
- **[TESTED - PASS] Semantic chunking with fallback** (Claude, `semantic_chunking.py`): splits at topic changes on sentence units, ~150-word cap, returns nothing if the embedder is unavailable so ingest falls back to the old chunker and never fails on this step.
- **[TESTED - PASS] Segment retrieval with timestamps** (~218 vs ~7,302 tokens).
- **[ACCEPTED] Translation never substitutes for the requested language.**
- **[IMPLEMENTED - Mega-Wave 79, 2026-12-18] Proxy + `yt-dlp` fallback for YouTube IP-blocking.** Directed by Bharat; `curlx.DoWithProxy`/`GetWithProxy` (`TI_YT_PROXY` env -> `data/config.json` `youtube_proxy_url`) + `ytDlpMu` (`D-125` concurrency=1) `fetchTranscriptViaYtDlp` fallback on `blocked`/`429`/`exp=xpe`/`bot`/`no innertube_api_key` (`go/internal/youtube/ytdlp.go`, `sync.go`, `wave79_test.go` 3 unit tests).
- **[UNTESTED] Policy/track variant matrix and honest-unavailability paths.**

## 8. Decision log (area)

- **API worker, never tabs.**
  - Reasoning: browser acquisition competes with X capture for the same browser and can disturb his tabs; the API path is isolated and restartable.
  - Alternatives: browser tabs (rejected - interference, focus theft); third-party transcript service (rejected - dependency and privacy).
  - Status: firm.
- **Full parent + cues + spans + vectors, or no claim of complete.**
  - Reasoning: a transcript without cues or spans cannot support segment retrieval or honest citations; a partial row that claims complete is the failure class he hates.
  - Status: firm.
- **Staging until ACK.**
  - Reasoning: ingest is long; a crash mid-write must not lose a valid transcript or erase a full-channel warning.
  - Status: firm.
- **Segment retrieval is the payoff, not a whole-video summary.**
  - Reasoning: his stated concern is finding the moment inside a ~290k-character transcript; a summary is not an answer he can act on.
  - Status: firm; mechanism proven, **336/343** `>=13m` complete videos boxed (`7` `>=13m` complete have `0` `chunk_meta` rows; `315/841` complete have `videos.description`; `<13m` unboxed by gate 13).
- **Translation is not a fallback for the requested language.**
  - Reasoning: a translated transcript answers a different question; silently substituting it corrupts retrieval.
  - Status: firm.

## 9. Do not revisit

- Browser-tab transcript acquisition. Hard no.
- One-track shortcuts / translated-as-requested. Hard no.
- Channel metadata as completion. Hard no.
- A targeted success erasing a full-channel warning. Hard no.
- Endless retry on a permanently unavailable video. Hard no - cooldown and a reason instead.

## 10. What was understood but not said

- YouTube matters to him as retrieval, not as a library. He will never browse a channel list; he will ask a question.
- He expects the archive to know where in a two-hour video something was said, because that is what he cannot do himself.
- A missing caption is acceptable if the app says so; a silent skip is not.
- He wants YouTube to stay behind X in priority even though he values it; the ordering is his, not a technical accident.
- He does not want acquisition touching his browser at all.

## 11. Open loops / tasks / jobs

- **Description coverage for videos (reconciled Loop 16):** Live DB has **336/343** `>=13m` complete videos boxed (`7` `>=13m` complete videos have `0` `chunk_meta` rows; `796` `extra_vecs` rows across `77` videos; `backfill-vectors -dry-run` = `0` missing; `<13m` intentionally unboxed by gate 13). Remaining metadata gap: `videos.description` is populated on **315/841** complete videos (**371/901** total).
- **Policy/track variants and honest-unavailability paths.** Next: exercise premieres, no-caption, wrong-language and source-block cases without needing him present.
- **Real-transcript chunking quality and 2-hour ingest timing.** Thresholds are synthetic-only.
- **YouTube IP-blocking strategy — RESOLVED / IMPLEMENTED in Mega-Wave 79 (2026-12-18).** Directed by Bharat; proxy (`curlx` `DoWithProxy`/`GetWithProxy`, `ResolveYouTubeProxy`) + `yt-dlp` fallback (`ytDlpMu` `D-125` cap=1, `fetchTranscriptViaYtDlp`, `shouldFallbackToYtDlp`, `sync.go`, `wave79_test.go` 3 tests) implemented for IP-block/429/PO-token errors (`D-086` unchanged for genuinely uncaptioned videos).

## 12. Shared language (area)

- **Parent** - the video row that owns cues, hash, track, spans and vectors.
- **Cue** - a raw timed caption line.
- **Chunk** - a semantic unit of speech with start/end and video id.
- **Topic Box** - a topic grouping of chunk indices with a description and timestamp range; stores indices, never text.
- **Segment** - a chunk or box returned with a timestamp and token cost.
- **Staging** - a valid, unacknowledged transcript awaiting ACK.

## 13. Quality fingerprint (observed)

- Transcript work was audited at the parent/vector level, never by "the job finished".
- Depth: caption tracks, cue timing, chunk boundaries, embedding spans.
- What worked: prove the mechanism with a token measurement, then name the remaining gap.
- What he pushed back on: whole-document answers, silent skips, acquisition touching his browser.

## 14. Conversation tone & relationship map (area)

- He frames YouTube by the question he wants answered, not by the pipeline.
- He accepts "second to X" and still expects completeness.
- Feedback is a use case ("what did they say about X"), not a spec.
- Register: practical, retrieval-first, no interest in channel management UI.

## Part 2 — Live State, Empirical Proof & Open Loops

Owning file for Area D's live state and next actions. Definition: `work areas/D - youtube.md`.
Root: `project&session notes.md`. Evidence: `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.
Long gate/status evidence and superseded history: `work areas\D - youtube - gate & status detail.md` — every "detail §X" pointer below resolves there.
- **D-092 (2026-11-20) [CLOSED Wave 1 as OF-198]:** a THIRD LLM layer (hydrogen-class) is required for non-short YouTube topic boxes only — one transcript per request, separate passes, topic boxes are YouTube-only. Remove topic-box logic from the description-writer layer. Full spec: `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Pending counsel >9.4 + OF rows.

## 1. Project identity (area)

The second source: tracked YouTube channels transcribed into the same archive so an agent can find the moment inside a long video, with a timestamp, instead of scrubbing two hours of speech.

## 2. Goals register (area)

**Explicit:** fully transcribed tracked channels; isolated API worker; full parents/cues/chunks/vectors; staging until ACK; policies 45/en/no-shorts/live-included; translation never substitutes; YouTube second to X (D-029-D-031).
**Implicit:** YouTube matters as retrieval, not as a library; he will never browse a channel list - he will ask a question; a missing caption is acceptable if stated; acquisition must not touch his browser.

## 3. Current state

- **2026-12-16 — Native Go YouTube Sync (Waves 45–48, SHIPPED):**
  - **Wave 45 (`83f3cb4`, Audit #25):** 4-worker concurrent `sync-youtube` measured live at **4.65s** (**7.5× faster** than 34.7s, **17/17 channels** at Wave 45 (now **18/18 enabled channels**), `errors: null`, **14.15 MiB Peak WS**).
  - **Mega-Wave 46–48 (`e58c60e`):** 3-worker concurrent YouTube transcript fetching + X↔YouTube creator unification (`CuratedYTForX`/`CuratedXForYT`).
- **2026-11-21 (historical baseline): G2 YouTube fix DONE** - `rss.py` classifies RSS entries `regular` when grid classification is empty, plus a watch-page `published_at` fallback; verified 15/15 feed videos get kind + date; lands on Core restart. Full: `work areas\2026-11-21 - gap sweep & current state (notes).md`.
- **PASS - acquisition, archive and recovery implemented**; full parents/cues/chunks/vectors audited (`docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`).
- **PASS - segment retrieval mechanism**: a timestamped moment costs ~218 tokens vs ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS).
- **PASS - semantic chunking** (topic-change splits, ~150-word cap, graceful fallback to the old chunker if the embedder is unavailable).
- **PASS - re-chunk invalidation** fixed in the index with a regression test.
- **GATE 13 APPLIED, TOPIC BOXES PRODUCING (2026-11-23; full evidence detail §A1/A2/A3).** The nested gate correction: main's first `PUT /v1/settings {"box_min_minutes":13}` was a **NO-OP** — it created a stray top-level `data.box_min_minutes=13` while both picker and status bucket read `data.llm.box_min_minutes` (`llm_queue.py:733,789,868`; `llm_routes.py:42`), which stayed 15. Corrected at **18:06:47Z** with `PUT /v1/settings {"llm":{"box_min_minutes":13}}` (documented `_deep_merge`, no Core restart; worker re-reads settings every `step()` at `llm_queue.py:868`). Stray top-level `13` remains but is ignored by every picker/status path — not proof of the gate. Eligible set 53 → `pending=50`; box drain `334→335→336→337` across 18:10–18:14:58Z and continued **334→347+ with 0 errors**; `waiting=0`, `needs_attention=0`. Three new 13–15-min videos verified live (`h-D-p9Xpzmk` 8 boxes/38 chunks, `DFD0nxNpsKI` 7/29, `C4cecMK0a8c` 8/32, all @Taylor Haren, concrete descriptions). Picker priority: short posts → long posts → boxes LAST (`llm_queue.py:715-737`); cadence 2s busy / 15s idle, worker auto-starts in Core lifespan (`llm_queue.py:849-864`, `llm_routes.py:52-63`) — no trigger/restart. No destructive endpoint called (`topic-boxes/rebuild`/`requeue`/`unpark` cannot target these NULL/pending rows); only write was the settings PUT. The 9 curated IDs (E notes §12) were `pending`/0 boxes at window end, ARE inside the 53-row eligible set, queue behind newer `fetched_at DESC` videos and box automatically. **Reconciliation:** gate 15 = 0, 14 = 25, 13 = 53, 12 = 78 newly eligible; the "9 videos at 13-15 min" is a **curated subset, not a count** (9 pending IDs + already-recovered `_1f-o0nqpEI` in `docs/topic-box-review/candidates.json`). Earlier "2 sub-threshold / lower to 14" was a rounding artifact, retracted. Any further gate change is a product decision (owner main). Wave 7: OF-189 CLOSED - bounded +/-2min segments for unboxed videos (`ww0umCkadco` proven live) + longest-first queue picker (`41cde9d`).
- **Topic Box `>=13m` coverage (reconciled Loop 16; historical gate-15 baseline 334 boxed).** Live Loop 18 (`32d5acd1`): **336/343** `>=13m` complete videos boxed (`7` `>=13m` complete videos have `0` `chunk_meta` rows; `796` `extra_vecs` rows across `77` videos; `backfill-vectors -dry-run` = `0` missing; `videos.description` populated on **315/841** complete / **371/901** total). Any further gate change is a product decision. Detail §A2/A3.
- **PARTIAL - policy/track variants & honest-unavailability paths.** Code paths all IMPLEMENTED; live ledger has real instances for captions_disabled / no_matching_language / unavailable(premiere) / blocked / source-cooldown **and policy exclusion (55 `EXCLUDED_BY_POLICY: shorts disabled.` rows in 7 enabled channels)**. Not a controlled exercise of every niche edge (timeout / no_captions / PoToken) — keep PARTIAL, do not claim a full PASS. Detail §B1/B4 (earlier "policy-exclusion NOTRUN / all channels include shorts" retracted).
- **RESOLVED / IMPLEMENTED (Mega-Wave 79, 2026-12-18) — YouTube IP-blocking strategy (Proxy + `yt-dlp`):** Directed by Bharat. `go/internal/curlx/curlx.go` adds `DoWithProxy`/`GetWithProxy` (`--proxy <url>`); `go/internal/youtube/ytdlp.go` adds `ResolveYouTubeProxy(dataDir)` (`TI_YT_PROXY` env -> `data/config.json` `youtube_proxy_url`), `ytDlpMu` (`D-125` concurrency=1 cap), `fetchTranscriptViaYtDlp` (`yt-dlp --skip-download --write-subs --write-auto-subs --sub-lang <langs> --sub-format json3/srv3 --no-warnings --no-playlist --retries 2 [--proxy <url>]`), and `shouldFallbackToYtDlp` (`blocked`/`429`/`exp=xpe`/`bot`/`no innertube_api_key`); `go/internal/youtube/sync.go` routes YouTube fetches through proxy-aware `curlx` and falls back to `yt-dlp` on IP-block/429/PO-token errors; `go/internal/youtube/wave79_test.go` adds 3 unit tests (`TestWave79ResolveYouTubeProxy`, `TestWave79ShouldFallbackToYtDlp`, `TestWave79FetchTranscriptViaYtDlpParsesJSON3`). `D-086` (no fallback for genuinely uncaptioned videos) remains strictly enforced.
- **D-085 DNS pair — CLOSED (detail §B3; historical §D1/D2).** `_1f-o0nqpEI` (@lexfridman) recovered via requeue: `complete`, `content_kind=regular`, en manual 320,843 chars / 8,004 cues / 638 chunks / 638 embeddings. `8l7ke2AuNls` (@RickAstleyYT) stays `failed`, `content_kind=NULL`, in the DISABLED channel — correctly immutably terminal, NOT a live gap; leave it; do not re-arm. Both October DNS `NameResolutionError` sequences remain in the immutable ledger. **Both earlier "class fixes remain (a)+(b)" claims SUPERSEDED:** on-demand classification IS implemented (`core.py:567-582` calls `rss.fetch_video_content_kind` for pending unknown-kind rows) and network-failure queue/budget preservation IS implemented (`core.py:841-854`); live pending unknown-kind = 0 (22 pending = 21 short + 1 regular), so the gate holds no backlog. No code change needed.
- **Captions/language reclassification — 6 `captions_disabled` + 2 `no_matching_language` (detail §B2/E1).** captions_disabled: `_PDyuT197r8`, `apilc-2xrxI` (@Dean_Fiacco), `w6Lytksj-hE` (@nickabraham12), `JIOPB36ALMM`, `RuTc8h6SGzo`, `a5-m422jFkA` (@RickAstleyYT, disabled). no_matching_language: `blFyqYF1LSI` (@Woodpeckerco, Czech) and **`F-p5Mlq6pMI` (@ReplyappIopage) — RECLASSIFIED from captions_disabled** (Korean-only generated track, no `en`; still a correct D-029 rejection, no translation). Separate new case `bOXXksb_5_Q` (@EmailBison) = `unavailable` (premiere/live-not-started), not one of the original 8. **D-086 FINAL DECISION (2026-11-20, direct user clarification): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* Do NOT build and do NOT research any fallback — no yt-dlp, no Whisper/ASR, no po-token/innertube/third-party caption tricks, no proxy. All stay honestly uncaptioned: reported unavailable, never fabricated as ready, never retried forever. Littlebird's ASR research (`LB_CLIP_p2reply.txt`) is historical record only, NOT to be implemented. GUI technique + D-087 rule: `docs\DIRECTIVE-D-084-085-LITTLEBIRD-AVAILABLE-FIX-NOT-REPORT.md`.
- **Historical (PURGED in Wave 68 — live DB now has `0` pending videos and `0` disabled channels): 21 pending shorts in DISABLED @RickAstleyYT (detail §B4).** All 21 (plus 1 pending non-short `c1AaQdWgP2c`) discovered 2026-09-24, `last_attempt_at` 2026-10-12, `retry_attempts=3`, `retry_after=NULL`, `transcript_error=NULL`. Retry dispatch is `enabled_only=True` (`youtube_retries.py:33`), `requeue_manual` rejects non-enabled channels (`youtube_retries.py:93-94`), policy-exclusion UPDATE runs only inside the synced-channel loop (`core.py:588-596`) — so rows stay mislabeled `pending` forever. No capacity consumed, no retry scheduled; same inert-residue class as `8l7ke2AuNls` and the 3 RickAstley captions_disabled videos. Leave as-is — main owns any terminal-marking decision.
- **Recurring NO_MATCHING_LANGUAGE re-selection — FIXED + LIVE PROOF (2026-11-23; full evidence detail §C0–C4; OF-197).** Real re-selection bug outside the error path: RSS re-discovery upserts `transcript_status='pending'` (`rss.py:610-621`) and `upsert_video` preserved status ONLY for `complete` (`repository.py:694`), so every honest-terminal status was overwritten → next full sync refetched it → another identical unresolved row (2 IDs `blFyqYF1LSI`, `F-p5Mlq6pMI`; 7 error rows, runs/tracks in §C1). `retryable:false` was correct by design (`no_matching_language` absent from retry set, `youtube_retries.py:10-12`; `core.py:818,834`). Fix: extend the `repository.py:694-695` CASEs (status AND transcript_error) to preserve terminal statuses when incoming != `complete`; counsel Big Pickle **9.4/10** (ses_df667499). **Regression found then fixed:** the broad set broke `test_rediscovery_requeues_unavailable_premiere_without_downgrading_saved_video` (premiere→pending is the ONLY requeue path for a later-available premiere; `unavailable` not retry-eligible per `youtube_retries.py:11`); counsel re-evaluated and re-confirmed **9.4/10** for narrowing to **`(complete, no_matching_language)` ONLY**. `no_captions` (retryable) intentionally omitted — minor inconsistency recorded. Tests: 43 targeted tests + 10 subtests green; `TestUpsertVideoTerminalStatus` 7 cases/2 subtests; full repository suite 22 passed/8 subtests. Explicit requeue (`youtube_retries.py:97/99`) and language-change reset (`core.py:2798`) are direct `UPDATE ... SET pending`, unaffected. **LIVE PROOF (2 targeted syncs, NO_MATCHING_LANGUAGE 30/45 unchanged, last_attempt_at 12:07 EST)** — supersedes the old "pending Core restart + live proof" / "do not claim CLOSED until live"; both videos stay terminal, no new rows. Optional (main's call): label terminal codes "Terminal — no action" instead of "Unresolved" (`ErrorsView.tsx:171-173`, `SourceCard.tsx:166`, MCP `mcp_research_tools.py:173-185`); no UI/MCP code changed.
- **2026-11-23 loop verification (read-only subagent, no code changed):** Core 127.0.0.1:3010 GETs + real MCP; DuckDB locked by Core PID 18452 so all counts came from Core GETs. L1–L6 closures + terminal-status evidence are in detail §A2/§B/§C.

## 4. Requirements, standards & constraints

**Hard requirements:** API worker only; full parent + raw cues + hash + chosen track + end + spans + vectors; staging until ACK; requested language only.
**All user standards**
- Isolated API worker; never browser tabs (D-029).
- Only an explicit source/timestamp click may open YouTube; close owned test tabs (D-030).
- Channel metadata is not transcript completion.
- Valid unacknowledged staging retained; a targeted success never erases a full-channel warning.
- Translation never substitutes for the requested language.
- Policies: 45 per channel, `en`, shorts excluded, live and archived live included.
- Second to X, but never optional; never starve X.
- Unavailable is an honest answer; source blocks trigger cooldown, not endless attempts.
- Completeness audited, never assumed; identity rules prevent wrong-channel capture.
**Functional:** discovery, ingest, re-chunk, Topic Boxes, segment retrieval with timestamps.
**Non-functional:** no acquisition tabs; bounded ingest cost; no infinite retry.
**Non-negotiables:** never fabricate a transcript; never claim complete with missing cues; never erase a full-channel warning.
**Soft preferences:** honest unavailable over fabricated ready; YouTube strictly behind X.

## 5. Decisions log (area)

- **API worker, never tabs.** Browser acquisition competes with X and disturbs his tabs. Firm.
- **Full parent + cues + spans + vectors, or no claim of complete.** Without them, segment retrieval and citations are impossible. Firm.
- **Staging until ACK.** Ingest is long; a crash must not lose a valid transcript. Firm.
- **Segment retrieval is the payoff, not a summary.** His stated concern is the moment inside a 290k-character transcript. Firm; coverage gap owned by Area E.
- **Translation is not a fallback.** It answers a different question. Firm.
- **Proxy + `yt-dlp` fallback for YouTube IP-blocking (RESOLVED / IMPLEMENTED in Mega-Wave 79, 2026-12-18).** Explicitly directed by Bharat: optional `TI_YT_PROXY` / `data/config.json` `youtube_proxy_url` via `curlx` `--proxy` plus `D-125`-serialized (`ytDlpMu` cap=1) `yt-dlp` fallback strictly on IP-block/429/PO-token errors (`blocked`/`429`/`exp=xpe`/`bot`/`no innertube_api_key`), while keeping `D-086` no-fallback intact for genuinely uncaptioned videos.

## 6. Do not revisit register

- Browser-tab acquisition. Hard no.
- One-track shortcuts; translated-as-requested. Hard no.
- Channel metadata as completion. Hard no.
- Targeted success erasing a full-channel warning. Hard no.
- Endless retry on a permanently unavailable video. Hard no.

## 7. Open questions & next steps

1. **Description coverage — GATE 13 APPLIED, BOXES PRODUCING (2026-11-23; detail §A1–A3).** Effective `llm.box_min_minutes=13` from 18:06:47Z (first PUT hit wrong level, no-op; corrected via `{"llm":{"box_min_minutes":13}}`). Eligible 53 → pending 50; drain **334→347+ with 0 errors**; 3 newly boxed 13–15-min videos confirmed. "2 sub-threshold" was a rounding artifact (retracted); gate 14→25, 13→53, 12→78 newly eligible; "9 videos at 13-15 min" = curated subset, not a count. 9 curated IDs queue behind newer `fetched_at DESC` videos and box automatically. Any further gate change = product decision (owner main).
2. **Policy/track variants & honest unavailability — PARTIAL (detail §B1/B4).** Code IMPLEMENTED + live instances for captions_disabled / no_matching_language / premiere-unavailable / blocked / cooldown / policy-exclusion (55 disabled-shorts rows in 7 enabled channels). Niche edges (timeout / no_captions / PoToken) not exercised, so no full PASS. 21 pending shorts = inert residue in disabled @RickAstleyYT, not a daily-run stall (main owns terminal-marking decision).
3. **Real-transcript chunking quality and 2-hour ingest timing** - thresholds are synthetic-only. [STILL OPEN]
4. **YouTube IP-blocking strategy (proxy + `yt-dlp`) — RESOLVED / IMPLEMENTED in Mega-Wave 79 (2026-12-18).** Explicitly directed by Bharat; implemented in `curlx.go`, `youtube/ytdlp.go`, `youtube/sync.go`, and `youtube/wave79_test.go` (3 unit tests; `D-125` concurrency=1 cap via `ytDlpMu`; `D-086` preserved for genuinely uncaptioned videos).
5. **D-085 — CLOSED (detail §B3/D1/D2).** `_1f-o0nqpEI` recovered (`complete`, `content_kind=regular`, 320,843-char en transcript); `8l7ke2AuNls` stays terminal in the disabled channel — do not re-arm. Both class fixes implemented (`core.py:567-582`, `core.py:841-854`); live pending unknown-kind = 0.
6. **D-086 — CLOSED by direct user decision (2026-11-20): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* Do NOT build or research any fallback (no yt-dlp, no Whisper/ASR, no po-token/innertube/third-party tricks, no proxy). These videos stay honestly uncaptioned — reported unavailable, never fabricated, never retried forever. Littlebird's ASR research retained only as historical record, NOT to be implemented. `no_matching_language` (`blFyqYF1LSI`, Czech) is a correct rejection, no translation. Full decision + IDs in §3 and detail §E1.
7. **Recurring NO_MATCHING_LANGUAGE terminal-status fix — CLOSED by LIVE PROOF (detail §C).** 2 targeted syncs, NO_MATCHING_LANGUAGE 30/45 unchanged, last_attempt_at 12:07 EST. Remaining optional (main's call): terminal-code surfacing label in `ErrorsView.tsx:171-173` / MCP `mcp_research_tools.py:173-185` (§C3); no UI/MCP code changed.
8. **D-092 — CLOSED (OF-198 Wave 1):** third LLM layer spec pending counsel >9.4 + OF rows (header; `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`).

## 8. User context & working style (area)

He asks questions of the archive, not of a channel list. He values YouTube as retrieval and accepts it being second in priority. He will not accept a silent skip or a whole-video dump as an answer.

## 9. Quality fingerprint (area)

- Depth: caption tracks, cue timing, chunk boundaries, embedding spans.
- Proactivity: prove the mechanism with a token measurement, then name the remaining gap.
- Push-back: no "job finished" as completeness; no summary standing in for a segment.
- Format: timestamps, token costs, audit file paths.
- Tone: retrieval-first, no pipeline narration.

## 10. What "Done" looks like to him & how things are supposed to work

Tracked channels are fully transcribed without him opening a tab, with parents, raw cues, chunks and vectors audited complete, in the configured languages, honouring the Shorts and live policy. Staging is retained until ACK; a targeted success never erases a full-channel warning. Premieres, missing captions and wrong-language videos are reported honestly as pending or unavailable - never fabricated as ready, never retried forever. He asks "what did they say about X" and gets the actual segment with a timestamp from a 290,000-character transcript, not a summary. Failures to him: a channel silently untracked, a transcript claiming complete with missing cues, or a video retrying forever instead of saying why it cannot.
- **2026-12-16 (Waves 55–56 `25e0963`/`d140d35`):** `youtube/sync.go` retries recent ≤14d `unavailable`/Premiere videos (up to 5 attempts), stamps `model_name='all-MiniLM-L6-v2'` only when all spans embed, and backfills/sets `content_kind` (`short`/`regular`); `runs.go` unified on `llm.BoxMinDurationMs`.

## Live State Snapshot (2026-12-18 — Loop 18 Completed on Mega-Wave 77 `32d5acd1`, source `e4f68326`: Savant `8.9/10` · Neon `8.9/10`, code `9.0/10`, 0 P0s -> Mega-Wave 79 Active)
- **Channels, Videos & Vectors (Loop 18 Live):** **18/18 enabled channels** healthy (`0` `last_error`), **901** videos (**841** complete, **0 orphan**), **`56,790`** YT `chunk_meta` (`0` NULL `date_ts`, `764` distinct videos), **`796`** YT `extra_vecs` rows across **`77`** videos (`backfill-vectors -dry-run`: **`0` missing** across all kinds), **`336/343`** `>=13m` complete videos boxed (`7` `>=13m` complete videos have `0` `chunk_meta` rows), `3` `LIVE_STREAM_OFFLINE` (`bOXXksb_5_Q`, `WkU5lOl1GqU`, `E2ey-qguh2g`) with `+6h` `retry_after`; Wave 77 YT deep-match scoring (`TestWave77YouTubeDeepTranscriptScoring` PASS). **Mega-Wave 79 IMPLEMENTED:** Proxy + `yt-dlp` YouTube IP-blocking fallback (`curlx.go` `DoWithProxy`/`GetWithProxy`, `youtube/ytdlp.go` `ResolveYouTubeProxy`/`ytDlpMu` `D-125` cap=1/`fetchTranscriptViaYtDlp`/`shouldFallbackToYtDlp`, `youtube/sync.go`, `youtube/wave79_test.go` 3 unit tests). **Still open:** `videos.description` (`315/841` complete / `371/901` total) and 2h/niche YT tests.
- **Verified Tests:** `go test` **9/9** packages PASS (+ 3 Mega-Wave 79 unit tests in `youtube/wave79_test.go`) + `ChannelsTab.retry-after.test.tsx` `4/4` PASS + default `npm test` **68/68 files, `807/807` tests PASS**.
