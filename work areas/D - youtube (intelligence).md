# Work Area D - YouTube acquisition, transcripts & policies (Project Intelligence)

Owning file for Area D's durable record. Root: `project intelligence.md`. Sibling: `work areas/D - youtube (notes).md`.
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
- **Description coverage is the real gap in "find the moment".** The mechanism works, but a video row without a Topic Box renders as a placeholder, so the segment is hard to find. This is the LLM backlog, owned by Area E.
- **YouTube blocking** is the biggest remaining reliability risk. A proxy only helps with a residential proxy; a `yt-dlp` fallback adds a dependency. Both were left as his decision and neither was built.
- **Unverified policy/track variants and honest-unavailability paths** are NOTRUN.
- **Chunking is untuned on real transcripts** - thresholds were only exercised on synthetic text; a 2-hour transcript timing was requested and not completed.

## 7. Solutions archive

- **[TESTED - PASS] Isolated API worker.** No acquisition tabs; the user's browser is untouched.
- **[TESTED - PASS] Full parent + raw cues + spans + vectors.** The audit (`docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`) is the standing proof.
- **[TESTED - PASS] Staging until ACK.** An interrupted ingest does not lose a valid transcript.
- **[TESTED - PASS] Semantic chunking with fallback** (Claude, `semantic_chunking.py`): splits at topic changes on sentence units, ~150-word cap, returns nothing if the embedder is unavailable so ingest falls back to the old chunker and never fails on this step.
- **[TESTED - PASS] Segment retrieval with timestamps** (~218 vs ~7,302 tokens).
- **[ACCEPTED] Translation never substitutes for the requested language.**
- **[ABANDONED - his decision pending] Proxy / `yt-dlp` fallback for blocking.** Not built; adds a dependency or requires a residential proxy.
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
  - Status: firm; mechanism proven, description coverage open (Area E).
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

- **Description coverage for videos** (owned by Area E's backlog drain). Without it, segment retrieval finds the moment but the manifest row cannot advertise it.
- **Policy/track variants and honest-unavailability paths.** Next: exercise premieres, no-caption, wrong-language and source-block cases without needing him present.
- **Real-transcript chunking quality and 2-hour ingest timing.** Thresholds are synthetic-only.
- **YouTube blocking decision** (proxy vs `yt-dlp` vs neither). This is a business/dependency decision, not a code question; keep it open and do not build unasked.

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
