# Run receipt / control responsiveness — Oct09

Live run `run_20261009_213552_fe9e7a` stopped at its first receipt-read failure: GET /v1/runs/{id}8.011s timeout; Stop runtime callback8s timeout. Later HTTP confirmed active_runs=[]/storage ok and one committed parent. Batch af047da636d4ac7782c08368bf88a2f5c8c6cf8ea967a4aa1efa2018bd88e0af: embedding48549.67ms, lockwait119.89ms, commit8.89ms, total49012.03ms. The earlier >10s record-write explanation does not explain this batch. No200PASS.

## Confirmed / reproduced defects

- A status check and a following receipt read can race another transaction; the receipt handler waited on the owner lock. Real temporary-owner transaction barrier FAIL-before: receipt did not respond within0.5s. PASS-after: explicit503/STORAGE_BUSY/retryable while locked, then exact current record200 after release and missing record404. No receipt snapshot/fabricated success.
- Pause/Resume/Cancel synchronous storage work ran inside async endpoints. Each blocked concurrent /health in an isolated barrier test (three FAIL-before subcases). These three handlers now use FastAPI's normal synchronous worker pool. All five responsiveness tests PASS in6.228s, including existing status/embedding/finish cases.
- Observer handles ONLY explicit503/STORAGE_BUSY/retryable on the receipt path; preserves pending batch, continues actual observation, and requires eventual durable receipt/exact HTTP text. Timeout or other failure still stops the run.

## Ruled-out / open candidates

- Isolated identical model CPU test: default2threads/4logical CPUs, first encode0.1047s; fourthreads0.0168/0.0157s;384dim, norm≈1, cosine≈1. docs/X-MODEL-THREAD-LATENCY-OCT09.json. No speculative CPU/thread setting applied. This probe does not explain the production48.55s embedding interval; that remains OPEN.
- Ingest was already a synchronous route; no repeated async→def ingest patch.
- Live installed receipt/control fix verification PENDING. Fixtures do not prove production latency or all storage reads.
- Recording x-managed-core-oct09 produced0frames; DOM/runtime/API JSONL is evidence, no video/screenshot claim.

Tests ran through unittest. pytest is absent in the project venv; its invocation was NOTRUN, not a test failure.