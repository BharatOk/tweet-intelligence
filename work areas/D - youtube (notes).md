# Work Area D - YouTube acquisition, transcripts & policies (Project & Session Notes)

Owning file for Area D's live state and next actions. Definition: `work areas/D - youtube (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.
- **D-092 (2026-11-20):** a THIRD LLM layer (hydrogen-class) is required for non-short YouTube topic boxes only — one transcript per request, separate passes, topic boxes are YouTube-only. Remove topic-box logic from the description-writer layer. Full spec: `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Pending counsel >9.4 + OF rows.

## 1. Project identity (area)

The second source: tracked YouTube channels transcribed into the same archive so an agent can find the moment inside a long video, with a timestamp, instead of scrubbing two hours of speech.

## 2. Goals register (area)

**Explicit:** fully transcribed tracked channels; isolated API worker; full parents/cues/chunks/vectors; staging until ACK; policies 45/en/no-shorts/live-included; translation never substitutes; YouTube second to X (D-029-D-031).
**Implicit:** YouTube matters as retrieval, not as a library; he will never browse a channel list - he will ask a question; a missing caption is acceptable if stated; acquisition must not touch his browser.

## 3. Current state

- **2026-11-21 (transcript window): G2 YouTube fix DONE** - `rss.py` classifies RSS entries `regular` when grid classification is empty, plus a watch-page `published_at` fallback; verified 15/15 feed videos get kind + date; lands on Core restart. Full: `work areas\2026-11-21 - gap sweep & current state (notes).md`.

- **PASS - acquisition, archive and recovery implemented**; full parents/cues/chunks/vectors audited (`docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`).
- **PASS - segment retrieval mechanism**: a timestamped moment costs ~218 tokens vs ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS).
- **PASS - semantic chunking** (topic-change splits, ~150-word cap, graceful fallback to the old chunker if the embedder is unavailable).
- **PASS - re-chunk invalidation** fixed in the index with a regression test.
- **OPEN - description coverage.** Video rows without a Topic Box render as `(segment; Topic Boxes not built for this video)`; the moment is findable but the manifest cannot advertise it. This is the Area E backlog.
- **NOTRUN - unverified policy/track variants and honest-unavailability paths** (premieres, no captions, wrong language, source block).
- **OPEN - YouTube blocking decision** (proxy / `yt-dlp` / neither) - his call, not built.
- **D-085 root cause PROVEN (2026-11-20, main, Core HTTP read-only + API probed): the 2 `failed` videos are a transient DNS outage class, NOT video-specific.** Live enumeration of all 19 channels: 2 `failed` / 7 `captions_disabled` / 1 `no_matching_language`. The two failed: `_1f-o0nqpEI` (@lexfridman, "DeepSeek, China, OpenAI…#459", discovered 2026-10-10, last attempt 2026-10-12, retry_attempts=3) and `8l7ke2AuNls` (@RickAstleyYT, "Love This Christmas (Bloopers)"), both with `NameResolutionError … getaddrinfo failed ([Errno 11001])` on `www.youtube.com`. `Resolve-DnsName www.youtube.com` SUCCEEDS today, and a direct read-only `YouTubeTranscriptApi().list()` probe on both returns OK (`_1f-o0nqpEI`: en manual + en generated; `8l7ke2AuNls`: en generated). So the rows terminalized during an October DNS outage that is now over. Recovery path is the Core sole-writer `POST /v1/errors/retry {"source":"youtube","item_url":"…"}` -> `requeue_manual` (linked retry, preserves D-022 immutability); class-prevention requires the DNS/network failure path to use a durable backoff instead of burning the 3-attempt budget. Counsel-gate before any permanent code change.
- **D-085 requeue attempted (2026-11-20, post-checkpoint) - exposed a deeper classification-gate class.** Requeued both DNS-failed videos via Core `POST /v1/errors/retry`. `_1f-o0nqpEI` (@lexfridman) was accepted and reset `pending`, run `run_20261120_192828_16f90f` started - then the run FAILED at a channel-level gate: `YOUTUBE_CLASSIFICATION_UNKNOWN` "Video type is unverified; pending sources retained until Shorts/live policy can be enforced." Verified in code: `core.py:540-566` sets `excluded=['live_pending']` then appends `'short'` because policy `include_shorts=false`, so `require_known_kind=True` and the fetch query adds `content_kind IS NOT NULL`; `core.py:590-594` also skips unknown-kind pending rows. The video has `content_kind=NULL`. Kind is set ONLY at discovery in `rss.py:375-414` / `rss.py:501-516` from channel grid surfaces (videos/shorts/streams); there is NO on-demand classification fallback for an already-pending row whose kind was never determined. **All 60 pending videos in enabled channels have `content_kind=NULL`** (archive total pending 81; the rest in disabled channels) - so this is NOT a 2-video issue; the whole pending set is held behind the gate. Live policy: `include_shorts=false`, `include_live=true`, `include_archived_live=true`. The gate itself is CORRECT and conservative (it prevents ingesting a Short the user excluded); the gap is the missing on-demand classification path. Do NOT blindly ingest unknown-kind rows (would violate the Shorts exclusion) - fix decision pending counsel >9.4 + correct method. `8l7ke2AuNls` requeue returned `RETRY_ITEM_NOT_FOUND`: @RickAstleyYT is `enabled:false`, so it is residue from a disabled/untracked channel, correctly NOT recoverable, NOT a live archive gap (its 3 `captions_disabled` videos are in that same disabled channel).
- **The 7 `captions_disabled` + 1 `no_matching_language` (exact IDs, 2026-11-20):** `_PDyuT197r8` & `apilc-2xrxI` (@Dean_Fiacco), `w6Lytksj-hE` (@nickabraham12), `F-p5Mlq6pMI` (@ReplyappIopage), `JIOPB36ALMM` / `RuTc8h6SGzo` / `a5-m422jFkA` (@RickAstleyYT) = 7 `captions_disabled` ("Subtitles are disabled for this video"); `blFyqYF1LSI` (@Woodpeckerco, "Jak zdobywać więcej klientów w 2026 roku") = `no_matching_language` (Czech, no `en` track — correct rejection per D-029, translation never substitutes). D-086 deep-research request on the best captions-disabled fallback is DELEGATED to the hy4-flash vision subagent (`opencode/hy4-flash-free`), separate chat, exact prompt `C:\Users\mohit\.windows-harness\scripts\LB_PROMPT_2_CAPTIONS.txt`; **HER REPLY IS IN (2026-11-20, verbatim `C:\Users\mohit\.windows-harness\scripts\LB_CLIP_p2reply.txt`, separate new chat "Tweet Intelligence YouTube Fallback", sentinel PASS).** Verdict: `captions_disabled` = player response has NO `captionTracks` at all — no innertube/po-token/third-party caption trick can help; the ONLY fallback family is audio-side ASR. Recommended two-stage "provenance sandwich": Stage A = yt-dlp audio-only download + local faster-whisper (small/int8, ~500MB model, ephemeral audio deleted) with explicit `transcript_source`/`model`/`captured_at`/`language_detected` provenance on the row; Stage B = keep the existing 360/1440/4320-min retry ladder, and if YouTube later gains a real track, re-fetch and REPLACE the ASR transcript. Quality must be labeled (ASR = reconstruction, never quoted as verbatim YouTube captions — the "comfortable lie" class). Worker does fetch/ASR, Core stays sole DB writer. `no_matching_language` (`blFyqYF1LSI`, Czech) = correct rejection, NOT a fallback target, no translation. **FINAL DECISION (2026-11-20, direct user clarification, SUPERSEDES the earlier "blocked on ratification / build after he nods" plan): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* Do NOT build and do NOT research any fallback — no yt-dlp, no Whisper/ASR, no po-token/innertube/third-party caption tricks, no proxy. These 7 `captions_disabled` videos stay honestly uncaptioned: reported as unavailable, never fabricated as ready, never retried forever. Littlebird's ASR research (`LB_CLIP_p2reply.txt`) is retained only as a historical record; it is NOT to be implemented. `no_matching_language` (`blFyqYF1LSI`, Czech) stays a correct rejection, no translation. GUI technique + D-087 rule: `docs\DIRECTIVE-D-084-085-LITTLEBIRD-AVAILABLE-FIX-NOT-REPORT.md`.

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
- **No proxy / `yt-dlp` fallback built.** A dependency or a residential proxy is his business decision.

## 6. Do not revisit register

- Browser-tab acquisition. Hard no.
- One-track shortcuts; translated-as-requested. Hard no.
- Channel metadata as completion. Hard no.
- Targeted success erasing a full-channel warning. Hard no.
- Endless retry on a permanently unavailable video. Hard no.

## 7. Open questions & next steps

1. **Description coverage for videos** - drain the Area E backlog; then a video row can advertise its segments.
2. **Policy/track variants and honest-unavailability paths** - exercise premieres, no captions, wrong language, source block; record PASS or an honest NOTRUN.
3. **Real-transcript chunking quality and 2-hour ingest timing** - thresholds are synthetic-only.
4. **Blocking decision** (proxy / `yt-dlp` / neither) - keep open; do not build unasked.
5. **D-085 (SUPERSEDED by the requeue finding above): the 2 DNS-failed videos** were transient-outage residue, now re-diagnosed. `8l7ke2AuNls` is in a DISABLED channel -> leave as immutably terminal, do not re-arm. `_1f-o0nqpEI` is requeued `pending` but stuck behind the classification gate (code-verified above); recovering it requires an on-demand classification path, NOT just re-arming. Two class fixes remain, both counsel-gated >9.4: (a) DNS/network failures must use a durable backoff so a transient outage cannot exhaust the 3-attempt budget; (b) an on-demand kind-classification fallback for pending rows with `content_kind=NULL` that respects the Shorts exclusion (affects all 60).
6. **D-086: captions-disabled fallback - CLOSED by direct user decision (2026-11-20): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim decision: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* This OVERRIDES the earlier "blocked on ratification / build after he nods" plan AND the ASR fallback research. Do NOT build or research any fallback (no yt-dlp, no Whisper/ASR, no po-token/innertube/third-party tricks, no proxy). These videos stay honestly uncaptioned — reported unavailable, never fabricated as ready, never retried forever. Littlebird's ASR research (`LB_CLIP_p2reply.txt`) is retained only as historical record; NOT to be implemented. `no_matching_language` (`blFyqYF1LSI`, Czech) is a correct rejection, no translation. Full decision + ID list in the D-086 bullet above.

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
