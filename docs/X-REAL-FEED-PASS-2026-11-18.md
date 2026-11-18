# Real-feed capture pass - 2026-11-18

The Area A gate: "is anything I can see on X missing from here?" Run against the
production archive with the rebuilt extension (`a812d26`, journal wired).

## The run

| | |
| --- | --- |
| run | `run_20261118_231359_8b7843` (manual, x) |
| window | 18:13:59 - 18:15:54 EST |
| status | `success`, 0 errors, no stop reason |
| counts | saved 23, failed 0, updated 4, records processed 27, timeline items examined 15 |
| coverage | 14 batch receipts, every one `accepted == saved`, no `updated` mismatch |

## Journal, written live by the capture path

Read from the extension's own IndexedDB (`tweet_intelligence_journal` / `run_events`)
while the run was still going, then again at the end:

- 72 events: `run_started` 1, `batch_reserved` 14, `batch_retained` 14,
  `batch_submitted` 14, `batch_acknowledged` 14, `batch_committed` 14, `run_finished` 1.
- Zero `batch_failed`, zero gaps in `seq` (1..72).
- Journal `saved` (sum of commit receipts) = 23 = Core's `counts.saved`. The two
  surfaces agree without being derived from each other (OF-040).

## Fidelity

Every id the run committed resolves in the archive:

- 22 unique root ids captured, `GET /v1/tweets/{id}` returns a record for **22 of 22**.

So nothing the collector saw was lost between the feed and the archive. The
failures this class of run used to produce (queued-but-counted-saved, retained
partials, lost acknowledgements) did not occur.

## Scope finding (product decision, not a defect)

The collector reads **`x.com/notifications`**, not the home timeline. Measured in a
fresh tab on the same profile:

- 4 posts visible on `x.com/home` (1h-6h old): **0 of 4 in the archive**.
- 5 old notifications (Oct 12-26 replies to him, far back in the feed): 0 of 5 in
  the archive - they sit outside the per-run first-screen window.

So "what he can see on X" is wider than "what the product captures". Whether home
timeline coverage is wanted is a scope decision for Bharat, not a capture bug.

## Instrument caveat

Hidden tabs stop loading feed items (6 scroll passes yielded 4-5 articles), so
feed-side counts here are small samples. The capture-side numbers are exact:
Core counts, batch receipts and journal agree.
