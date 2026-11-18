# The one decision that unblocks the product - LLM quota

Written 2026-11-18 evening EST, for Bharat. Everything below is measured on the live
archive, not estimated, except where a line says "estimate".

## 1. What is blocked, in his terms

His top YouTube concern was "find the moment inside a long video". That mechanism now
works: a search returns a timestamped segment, and pulling it costs ~218 tokens instead
of ~7,302 for the whole video (live proof: `tools/segment_retrieval_check.py`, PASS).

What is missing is the *intelligence* on top of it. Every video row currently renders:

    (segment; Topic Boxes not built for this video)

and every tweet row renders `(AI description pending)`. The agent gets the right passage
and no idea what it is about until it reads it. That gap is not code. It is 1,324 rows
waiting on a provider quota that is exhausted.

## 2. The numbers

Live `/v1/llm/status` right now:

| bucket | waiting | done |
|---|---|---|
| topic boxes (videos) | 314 | 11 |
| short posts | 612 | 0 |
| long posts | 230 | 0 |
| threads | 139 | 0 |
| articles | 29 | 0 |
| **total** | **1,324** | **11** |

Provider: `gemini-2.5-flash`, free tier. Last error, 11:10 EST today:

    429 - "You exceeded your current quota, please check your plan and billing details"

Pacing is not the constraint: the worker waits `seconds_between_calls=2`, and the queue
has been paced by the provider's daily cap, which has been running at roughly **20
requests/day**.

Requests are not rows, and since 2026-11-18 they are not per-item either: one request
carries as much as the minute window allows, and every result comes back keyed by the id
that was sent, so each stored row still traces to its own request entry.

Measured on the verified backup (`%TEMP%\opencode\batch_plan.py`, read-only) and then
**rehearsed end to end with a stub provider** (`tools\drain_dry_run.py`, clock moved to the
wake, on a disposable backup):

| bucket | rows due | requests |
|---|---|---|
| short posts | 576 | 4 (150 per request) |
| long posts + threads + articles | 373 | 7 (60 per request) |
| topic boxes | 314 | 314 (one transcript per request; cannot batch) |
| **total** | **1,263** | **325** |

The rehearsal is the stronger evidence: 325 requests cleared every due row with **zero
parked and zero terminal**, and the selector then returned nothing.

Re-run on a fresh backup taken after the 2026-11-18 capture (`backup_20261118_233004`,
which includes the 13 new short posts, 5 long items, 1 thread and 1 article that run
added): **326 jobs in 164 s - 314 box, 5 short, 7 long** - again zero parked, zero
terminal, `next job after drain: None`, gate `False`. The text batches still go first,
so a drain that is cut short by the daily limit still leaves every post, thread and
article described before any video box is attempted.

Short and long batches are sized by the **response**, not the input: 65,535 output tokens
at ~200 tokens per described item. The earlier shape was 58 short calls and 398
one-item calls, so this is ~2.4x fewer requests and each one now uses 15-57% of a
250k-token minute instead of a few hundred tokens.

Boxes are the floor: a transcript is up to 700k characters, so one video is one request.
At ~20 calls/day that is ~16 days for boxes and the text backlog clears inside the first
day. Nothing else in the project is gated on it except description coverage.

The queue serves the text first and the videos last (OF-180). It used to serve the newest
due video before any post, which under ~20 calls/day meant ~16 days of video-only work
while every post, thread and article an agent reads stayed a placeholder. Text costs ~11
requests for all 1,263 rows; videos cost 314, so the cheap work now lands first and the
videos take whatever the day's allowance leaves.

## 3. The options

**(a) Paid Gemini API key, keep `gemini-2.5-flash`.**
Boxes dominate the token count (largest transcript 619k chars, ~30k tokens average input
over the box rows) so the whole backlog is roughly 10-12M input tokens and 1-2M output
tokens. At Flash-class list pricing that is **single-digit dollars, under ~$15** for
everything, and at 250k tokens per minute it finishes in **hours**, not 40 days - the
batching change already cut short and long text to ~2.4x fewer requests.

**(b) Keep the free tier and change nothing.** The backlog drains in ~40 days at ~20
calls/day. Zero spend. The product shows placeholders until then, and every new capture
joins the same queue.

**(c) Free tier + scope cut: boxes only.** 314 calls instead of ~326 -> ~16 days. Video
rows stop lying; tweet rows keep "(AI description pending)" but tweets already carry
their own text in the passage, so the loss is smaller there than it is for video.

**(d) A different provider's free tier.** Not recommended: it means re-validating five
prompt layers against a new model, and the schema guarantees (every chunk lands in a box)
were tuned to this one. That is a day of work to save a few dollars.

## 4. Recommendation

**(a), the paid Flash key.** It is the smallest spend in the project, it removes the only
remaining blocker on his stated top concern, and it converts a 40-day wait into an
afternoon. If he would rather not spend: (c) is the honest fallback, because it fixes the
rows that are actually misleading.

Whatever he picks, the code needs nothing. The queue, the gate, the attempt ceiling, the
terminal state and the requeue button all exist and are live (`e8b75a3`).

## 5. What I am not doing without his word

Not choosing the provider, not buying a key, not switching models, not cutting scope. All
four are business decisions (D-062). The one thing I will do on his word alone is paste a
key into Settings and watch the queue drain.
