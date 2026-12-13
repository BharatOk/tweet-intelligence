# Work Area D - YouTube acquisition, transcripts & policies (Project & Session Notes)

Owning file for Area D's live state and next actions. Definition: `work areas/D - youtube (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/YOUTUBE-*`, `docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json`.
Long gate/status evidence and superseded history: `work areas\D - youtube - gate & status detail.md` — every "detail §X" pointer below resolves there.
- **D-092 (2026-11-20) [CLOSED Wave 1 as OF-198]:** a THIRD LLM layer (hydrogen-class) is required for non-short YouTube topic boxes only — one transcript per request, separate passes, topic boxes are YouTube-only. Remove topic-box logic from the description-writer layer. Full spec: `work areas\LLM architecture - model routing, fallback key & opencode backlog path (SPEC).md`. Pending counsel >9.4 + OF rows.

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
- **GATE 13 APPLIED, TOPIC BOXES PRODUCING (2026-11-23; full evidence detail §A1/A2/A3).** The nested gate correction: main's first `PUT /v1/settings {"box_min_minutes":13}` was a **NO-OP** — it created a stray top-level `data.box_min_minutes=13` while both picker and status bucket read `data.llm.box_min_minutes` (`llm_queue.py:733,789,868`; `llm_routes.py:42`), which stayed 15. Corrected at **18:06:47Z** with `PUT /v1/settings {"llm":{"box_min_minutes":13}}` (documented `_deep_merge`, no Core restart; worker re-reads settings every `step()` at `llm_queue.py:868`). Stray top-level `13` remains but is ignored by every picker/status path — not proof of the gate. Eligible set 53 → `pending=50`; box drain `334→335→336→337` across 18:10–18:14:58Z and continued **334→347+ with 0 errors**; `waiting=0`, `needs_attention=0`. Three new 13–15-min videos verified live (`h-D-p9Xpzmk` 8 boxes/38 chunks, `DFD0nxNpsKI` 7/29, `C4cecMK0a8c` 8/32, all @Taylor Haren, concrete descriptions). Picker priority: short posts → long posts → boxes LAST (`llm_queue.py:715-737`); cadence 2s busy / 15s idle, worker auto-starts in Core lifespan (`llm_queue.py:849-864`, `llm_routes.py:52-63`) — no trigger/restart. No destructive endpoint called (`topic-boxes/rebuild`/`requeue`/`unpark` cannot target these NULL/pending rows); only write was the settings PUT. The 9 curated IDs (E notes §12) were `pending`/0 boxes at window end, ARE inside the 53-row eligible set, queue behind newer `fetched_at DESC` videos and box automatically. **Reconciliation:** gate 15 = 0, 14 = 25, 13 = 53, 12 = 78 newly eligible; the "9 videos at 13-15 min" is a **curated subset, not a count** (9 pending IDs + already-recovered `_1f-o0nqpEI` in `docs/topic-box-review/candidates.json`). Earlier "2 sub-threshold / lower to 14" was a rounding artifact, retracted. Any further gate change is a product decision (owner main). Wave 7: OF-189 CLOSED - bounded +/-2min segments for unboxed videos (`ww0umCkadco` proven live) + longest-first queue picker (`41cde9d`).
- **CLOSED at gate 15 - description coverage.** 334 videos boxed, 0 pending/waiting/needs_attention; all 334 videos ≥15 min boxed, 0 unboxed eligible rows at that gate; 524 segment rows = 471 <13 min + 53 in 13-15 min. Any gate change is a product decision. Detail §A2/A3.
- **PARTIAL - policy/track variants & honest-unavailability paths.** Code paths all IMPLEMENTED; live ledger has real instances for captions_disabled / no_matching_language / unavailable(premiere) / blocked / source-cooldown **and policy exclusion (55 `EXCLUDED_BY_POLICY: shorts disabled.` rows in 7 enabled channels)**. Not a controlled exercise of every niche edge (timeout / no_captions / PoToken) — keep PARTIAL, do not claim a full PASS. Detail §B1/B4 (earlier "policy-exclusion NOTRUN / all channels include shorts" retracted).
- **OPEN - YouTube blocking decision** (proxy / `yt-dlp` / neither) - his call, not built.
- **D-085 DNS pair — CLOSED (detail §B3; historical §D1/D2).** `_1f-o0nqpEI` (@lexfridman) recovered via requeue: `complete`, `content_kind=regular`, en manual 320,843 chars / 8,004 cues / 638 chunks / 638 embeddings. `8l7ke2AuNls` (@RickAstleyYT) stays `failed`, `content_kind=NULL`, in the DISABLED channel — correctly immutably terminal, NOT a live gap; leave it; do not re-arm. Both October DNS `NameResolutionError` sequences remain in the immutable ledger. **Both earlier "class fixes remain (a)+(b)" claims SUPERSEDED:** on-demand classification IS implemented (`core.py:567-582` calls `rss.fetch_video_content_kind` for pending unknown-kind rows) and network-failure queue/budget preservation IS implemented (`core.py:841-854`); live pending unknown-kind = 0 (22 pending = 21 short + 1 regular), so the gate holds no backlog. No code change needed.
- **Captions/language reclassification — 6 `captions_disabled` + 2 `no_matching_language` (detail §B2/E1).** captions_disabled: `_PDyuT197r8`, `apilc-2xrxI` (@Dean_Fiacco), `w6Lytksj-hE` (@nickabraham12), `JIOPB36ALMM`, `RuTc8h6SGzo`, `a5-m422jFkA` (@RickAstleyYT, disabled). no_matching_language: `blFyqYF1LSI` (@Woodpeckerco, Czech) and **`F-p5Mlq6pMI` (@ReplyappIopage) — RECLASSIFIED from captions_disabled** (Korean-only generated track, no `en`; still a correct D-029 rejection, no translation). Separate new case `bOXXksb_5_Q` (@EmailBison) = `unavailable` (premiere/live-not-started), not one of the original 8. **D-086 FINAL DECISION (2026-11-20, direct user clarification): NO fallback of any kind for videos with genuinely no generated captions.** Verbatim: *"for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."* Do NOT build and do NOT research any fallback — no yt-dlp, no Whisper/ASR, no po-token/innertube/third-party caption tricks, no proxy. All stay honestly uncaptioned: reported unavailable, never fabricated as ready, never retried forever. Littlebird's ASR research (`LB_CLIP_p2reply.txt`) is historical record only, NOT to be implemented. GUI technique + D-087 rule: `docs\DIRECTIVE-D-084-085-LITTLEBIRD-AVAILABLE-FIX-NOT-REPORT.md`.
- **21 pending shorts — NOT a daily-run stall; inert residue in DISABLED @RickAstleyYT (detail §B4).** All 21 (plus 1 pending non-short `c1AaQdWgP2c`) discovered 2026-09-24, `last_attempt_at` 2026-10-12, `retry_attempts=3`, `retry_after=NULL`, `transcript_error=NULL`. Retry dispatch is `enabled_only=True` (`youtube_retries.py:33`), `requeue_manual` rejects non-enabled channels (`youtube_retries.py:93-94`), policy-exclusion UPDATE runs only inside the synced-channel loop (`core.py:588-596`) — so rows stay mislabeled `pending` forever. No capacity consumed, no retry scheduled; same inert-residue class as `8l7ke2AuNls` and the 3 RickAstley captions_disabled videos. Leave as-is — main owns any terminal-marking decision.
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
- **No proxy / `yt-dlp` fallback built.** A dependency or a residential proxy is his business decision.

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
4. **Blocking decision** (proxy / `yt-dlp` / neither) - keep open; do not build unasked. [STILL OPEN — his call]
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
