# Work Area D - youtube

> **Live Status (2026-12-19 - Mega-Wave 104 @ `64493588` (`BIN_SHA`), source `e5dc0297` · Loop 30: `9.1/10` -> Audit Loop 32 Ready):**
> - **Mega-Wave 104 live DB:** `904` videos, `842` transcripts (`336/344` `>=13m` boxed in `chunk_meta.box`, remaining `8/344` indexed via `558` `extra_vecs`); `sync-youtube` & `backfill-published` now run `BelowNormal` priority.

## 1. Standing directives & user standards (area-scoped)

- **D-029 [YouTube] (D).** Use the isolated API worker; no acquisition tabs. Honour policies. Persist channels, full parents, raw cues, chunks and vectors, and valid staging until ACK.
- **D-030 [source-links] (D).** Only an explicit original-source or timestamp click may open YouTube; close owned test tabs after verification. Never re-investigate confirmed personal YouTube browsing as an app fault.
- **D-031 [embeddings] (E, shared).** Verify parents, spans, pinned model and cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- **D-003 [project] (global).** YouTube is second to X; second does not mean optional.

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

## 9. Do not revisit

- Browser-tab transcript acquisition. Hard no.
- One-track shortcuts / translated-as-requested. Hard no.
- Channel metadata as completion. Hard no.
- A targeted success erasing a full-channel warning. Hard no.
- Endless retry on a permanently unavailable video. Hard no - cooldown and a reason instead.

## 11. Open loops / tasks / jobs

- **Description coverage for videos:** Live DB has **336/344** `>=13m` complete videos in `chunk_meta.box`; the remaining `8/344` are indexed via `558` `extra_vecs` rows (`backfill-vectors` = `0` missing; `<13m` intentionally unboxed by gate 13). `videos.description` is populated on **768/842** complete videos (live total videos **904**, transcripts **842**).
- **Policy/track variants and honest-unavailability paths.** Next: exercise premieres, no-caption, wrong-language and source-block cases without needing him present.
- **Real-transcript chunking quality and 2-hour ingest timing.** Thresholds are synthetic-only.
- **YouTube IP-blocking strategy — RESOLVED / IMPLEMENTED in Mega-Wave 79 (2026-12-18).** Directed by Bharat; proxy (`curlx` `DoWithProxy`/`GetWithProxy`, `ResolveYouTubeProxy`) + `yt-dlp` fallback (`ytDlpMu` `D-125` cap=1, `fetchTranscriptViaYtDlp`, `shouldFallbackToYtDlp`, `sync.go`, `wave79_test.go` 3 tests) implemented for IP-block/429/PO-token errors (`D-086` unchanged for genuinely uncaptioned videos).

## 7. Open questions & next steps

1. **Description coverage — GATE 13 APPLIED, BOXES PRODUCING (2026-11-23; detail §A1–A3).** Effective `llm.box_min_minutes=13` from 18:06:47Z (first PUT hit wrong level, no-op; corrected via `{"llm":{"box_min_minutes":13}}`). Eligible 53 → pending 50; drain **334→347+ with 0 errors**; 3 newly boxed 13–15-min videos confirmed. "2 sub-threshold" was a rounding artifact (retracted); gate 14→25, 13→53, 12→78 newly eligible; "9 videos at 13-15 min" = curated subset, not a count. 9 curated IDs queue behind newer `fetched_at DESC` videos and box automatically. Any further gate change = product decision (owner main).
2. **Policy/track variants & honest unavailability — PARTIAL (detail §B1/B4).** Code IMPLEMENTED + live instances for captions_disabled / no_matching_language / premiere-unavailable / blocked / cooldown / policy-exclusion (55 disabled-shorts rows in 7 enabled channels). Niche edges (timeout / no_captions / PoToken) not exercised, so no full PASS. 21 pending shorts = inert residue in disabled @RickAstleyYT, not a daily-run stall (main owns terminal-marking decision).
3. **Real-transcript chunking quality and 2-hour ingest timing** - thresholds are synthetic-only. [STILL OPEN]
4. **YouTube IP-blocking strategy (proxy + `yt-dlp`) — RESOLVED / IMPLEMENTED in Mega-Wave 79 (2026-12-18).** Explicitly directed by Bharat; implemented in `go/internal/curlx/curlx.go`, `go/internal/youtube/ytdlp.go`, `go/internal/youtube/sync.go`, and `go/internal/youtube/wave79_test.go` (3 unit tests; `D-125` concurrency=1 cap via `ytDlpMu`; `D-086` preserved for genuinely uncaptioned videos).
5. **D-085 — CLOSED.** `_1f-o0nqpEI` recovered (`complete`, `content_kind=regular`, 320,843-char en transcript); `8l7ke2AuNls` stays terminal in the disabled channel; live pending unknown-kind = 0 (legacy Python `core.py` retired under `D-134`, logic ported to `go/internal/youtube/sync.go`).
6. **D-086 — CLOSED by direct user decision (2026-11-20): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* Do NOT build or research any caption-generation fallback (no Whisper/ASR or fabricated captions) for genuinely uncaptioned videos; Mega-Wave 79 `yt-dlp`/proxy fallback applies strictly to transient IP-block/429/PO-token transport errors on captioned videos, never to `captions_disabled`/`no_captions`. These videos stay honestly uncaptioned — reported unavailable, never fabricated, never retried forever. Littlebird's ASR research retained only as historical record, NOT to be implemented. `no_matching_language` (`blFyqYF1LSI`, Czech) is a correct rejection, no translation. Full decision + IDs in §3 and detail §E1.
7. **Recurring NO_MATCHING_LANGUAGE terminal-status fix — CLOSED by LIVE PROOF.** Terminal `no_matching_language` rows never retry indefinitely (legacy Python MCP retired under `D-134`, Go MCP `errors` tool surfaces facet/source/stale state).
8. **D-092 — CLOSED:** 3-tier LLM routing + 429 fallback key live in `go/internal/llm/drain.go` (legacy SPEC file retired under `D-134`).

## 10. What "Done" looks like to him & how things are supposed to work

Tracked channels are fully transcribed without him opening a tab, with parents, raw cues, chunks and vectors audited complete, in the configured languages, honouring the Shorts and live policy. Staging is retained until ACK; a targeted success never erases a full-channel warning. Premieres, missing captions and wrong-language videos are reported honestly as pending or unavailable - never fabricated as ready, never retried forever. He asks "what did they say about X" and gets the actual segment with a timestamp from a 290,000-character transcript, not a summary. Failures to him: a channel silently untracked, a transcript claiming complete with missing cues, or a video retrying forever instead of saying why it cannot.
- **2026-12-16 (Waves 55–56 `25e0963`/`d140d35`):** `go/internal/youtube/sync.go` retries recent ≤14d `unavailable`/Premiere videos (up to 5 attempts), stamps `model_name='all-MiniLM-L6-v2'` only when all spans embed, and backfills/sets `content_kind` (`short`/`regular`); `runs.go` unified on `llm.BoxMinDurationMs`.
