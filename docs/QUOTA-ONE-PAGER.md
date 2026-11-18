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

Requests are not rows: short posts are batched 10 per call.

- short posts 612 -> ~62 calls
- long posts 230 -> ~230 calls
- threads 139 -> ~139 calls
- articles 29 -> ~29 calls
- boxes 314 -> ~314 calls (a few long videos may need 2)
- **~775-800 calls total**

At ~20 calls/day that is **~40 days**, with the 03:00 EST wake doing the work unattended.
Nothing else in the project is gated on it except description coverage.

## 3. The options

**(a) Paid Gemini API key, keep `gemini-2.5-flash`.**
Estimate, with the caveat that pricing must be confirmed on the billing page: boxes
dominate the token count (840 transcripts, largest 619k chars, ~30k tokens average input
over the 314 box rows) so ~10-12M input tokens and ~1-2M output tokens for the whole
backlog. At Flash-class list pricing that is **single-digit dollars, under ~$15** for
everything, and it finishes in **hours**, not 40 days.

**(b) Keep the free tier and change nothing.** The backlog drains in ~40 days at ~20
calls/day. Zero spend. The product shows placeholders until then, and every new capture
joins the same queue.

**(c) Free tier + scope cut: boxes only.** 314 calls instead of ~800 -> ~16 days. Video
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
