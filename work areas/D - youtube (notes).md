# Work Area D - YouTube acquisition, transcripts & policies (Project & Session Notes)

Owning file for Area D's live state and next actions. Definition: `work areas/D - youtube (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.

## 1. Project identity (area)

The second source: tracked YouTube channels transcribed into the same archive so an agent can find the moment inside a long video, with a timestamp, instead of scrubbing two hours of speech.

## 2. Goals register (area)

**Explicit:** fully transcribed tracked channels; isolated API worker; full parents/cues/chunks/vectors; staging until ACK; policies 45/en/no-shorts/live-included; translation never substitutes; YouTube second to X (D-029-D-031).
**Implicit:** YouTube matters as retrieval, not as a library; he will never browse a channel list - he will ask a question; a missing caption is acceptable if stated; acquisition must not touch his browser.

## 3. Current state

- **PASS - acquisition, archive and recovery implemented**; full parents/cues/chunks/vectors audited (`docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`).
- **PASS - segment retrieval mechanism**: a timestamped moment costs ~218 tokens vs ~7,302 for the whole video (`tools/segment_retrieval_check.py`, PASS).
- **PASS - semantic chunking** (topic-change splits, ~150-word cap, graceful fallback to the old chunker if the embedder is unavailable).
- **PASS - re-chunk invalidation** fixed in the index with a regression test.
- **OPEN - description coverage.** Video rows without a Topic Box render as `(segment; Topic Boxes not built for this video)`; the moment is findable but the manifest cannot advertise it. This is the Area E backlog.
- **NOTRUN - unverified policy/track variants and honest-unavailability paths** (premieres, no captions, wrong language, source block).
- **OPEN - YouTube blocking decision** (proxy / `yt-dlp` / neither) - his call, not built.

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
