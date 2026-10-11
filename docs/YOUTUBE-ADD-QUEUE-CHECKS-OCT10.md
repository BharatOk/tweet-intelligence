# YouTube coalesced Add queue

## Reproduction

`test_add_different_channel_is_persisted_on_coalesced_run` failed before repair with `KeyError: youtube_channels`: Add A, then B, then repeated B created only one job but retained no B request.

## Verified scope

- PASS temporary database: Add A/B/B dispatches one worker and persists requested `[UC_test, UC_second]` once each.
- PASS temporary database: a B request arriving during A pipeline drains before terminalization; aggregate completed count 2 and processed IDs A/B.
- PASS temporary database: BLOCKED A stops dispatch; B request remains in durable run coverage instead of source retry flooding.
- PASS: all 17 focused `test_youtube_run_controls` tests, including cancellation, schedule failure, Pause recovery, language inheritance, Retry dispatch and checkbox status.
- Owner lock serializes Add/coalescence/queue against the final queue check. No lock is held during source fetching.

## Gates remaining

PASS installed Add Mitchell→Pause→Add Lex→Resume on b9c744: one run retains/drains both IDs and commits19 transcripts before one IpBlocked/fetch_cues failure. NOTRUN queued request readback across a service restart. Existing interrupted run coverage remains available; restart marks its old worker interrupted, not successful. This is not automatic reconstruction of a paused worker.

## Staged transcript integrity

Corrupt `complete` worker response with wrong video identity/empty cues reproduced **two invalid parent commits** before repair. Core now validates raw→normalized cues, ordered timestamps, full reconstructed text, SHA-256, count/end and metadata before embeddings/storage. After repair the exact pipeline test retains zero transcript rows and explicit `INVALID_TRANSCRIPT_PAYLOAD` errors. Nine independently corrupted fields are rejected. Combined 26 offline run-control/worker tests PASS; the artificial network video test was deliberately excluded. Actual archive validation/installed ingestion remains a separate live gate.

Blocked worker responses retain the actual exception class (`RequestBlocked`, `IpBlocked` or `PoTokenRequired`) and list/fetch stage so the next source failure can be diagnosed from its own evidence.

## Installed readback

`YOUTUBE-QUEUE-LIVE-OCT10.json` retains actual UI clicks, paused snapshots, requested/processed IDs and terminal partial/19completed/1blocked. `YOUTUBE-45-PARENT-AUDIT-OCT10.json` validates all45 Mitchell complete parents against stored raw cues/text/hash/count/end, and384-dimensional finite normalized vectors. This is archive integrity, not a fresh-source equality check for every old generated snapshot.

Intermediate second-batch progress incorrectly reset from14+ to0; source now carries aggregate prior counts into batch progress. Regression PASS; installed aggregation retest NOTRUN. Counts eventually terminalized correctly at19.
