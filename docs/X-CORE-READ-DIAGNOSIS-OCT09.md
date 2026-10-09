# Core read responsiveness during observed X capture

Scope: OF-033. Live evidence: X-CAPTURE-OCT09.jsonl. This finding does not establish that X capture or the 200-root gate passes.

## Exact failures and self-audit

- Command: session outputs/observe-x-200.py piped into C:\Python314\Scripts\browser-use.exe, with PYTHONUTF8=1. Browser interaction remained in browser-use; HTTP inspection used the running Core, never the production DuckDB file.
- First observer used urllib.request.urlopen(loopback path, timeout=4); run_20261009_180252_1f8971 stopped with `TimeoutError: timed out`. The endpoint was not logged. There were 229 DOM polls and 68 committed records, not 200 roots.
- Second observer used timeout=8 plus request-path timing; run_20261009_181300_cb0de9 stopped with `TimeoutError: timed out` on `/v1/status`, elapsed 8.0077316761 seconds, step23, three committed roots.
- Expected: status responds inside the extension's existing eight-second deadline. Actual: socket response-status read timed out. Both runs acknowledged Stop; subsequent Core reads showed connected storage and no active runs. An offline-server conclusion is unsupported.
- Input deviation: the first observer's four-second deadline differed from the eight-second API client contract. Correcting this did not resolve the second failure. The claim that this was exclusively an observer deadline problem is withdrawn.
- No manual-success assertion was supplied for this specific concurrent workload. Working reference: the same observer's successful preceding status/run/content reads in the same process and signed-in browser context.

## Differential and hidden variables

| Variable | Failed request / working reference | Assessment |
|---|---|---|
| Command/input | Same GET /v1/status in the second run | Request syntax is not the differing variable |
| Environment/method | Same local Core and urllib HTTP inspection | No demonstrated difference |
| Sequence/timing | Failure during concurrent collector activity; earlier reads succeeded | Storage wait/event-loop scheduling candidate |
| Parameters | First four seconds, second eight seconds; second run also had successful eight-second reads | Deadline alone does not explain repeat |
| Process lifecycle | Core answered afterward; Stop acknowledged | Exit not demonstrated; transient process scheduling remains candidate |
| OS behavior | Same Windows host | CPU scheduling/resource load candidate; no measurements proving it |
| Authentication | Same loopback API; browser continued signed-in page reads | Login is not required for this HTTP endpoint |
| Environment state | Same interpreter/working directory inside second run | No demonstrated configuration drift |
| Network state | Loopback; successful adjacent reads | DNS/public-network failure excluded for this URL; local contention remains candidate |
| Resource state | Shared storage owner with ingestion and polling | Storage contention candidate; no second owner introduced |
| Versions | Same running process across successful/failed requests | No version change within each run; reload needed to apply fix |
| Permissions | Adjacent GETs and writes succeeded | Persistent denied access not evidenced; do not infer ACL cause |
| Data specificity | Different X items/record sizes during the run | Batch/data cost candidate; not measured conclusively |

## Atomic prediction, result and fix

Highest-confidence source finding: synchronous repository reads inside async route handlers can block the event loop while waiting for storage. Prediction: holding one repository read with a temporary-database test barrier prevents concurrent /health from responding; moving that route to a normal def permits /health before the barrier is released.

Result: FAIL-before for run/tweet/thread/article reads; PASS-after for those plus article-by-url. Three unittest methods, including existing ingestion and finish responsiveness tests, pass. Test does not open the live DB. Five route declarations changed to def; payloads/repository/storage semantics unchanged. See tests/unit/test_core_responsiveness.py and backend/tweet_intelligence/core.py.

This follows [FastAPI's documented handling of synchronous path functions](https://fastapi.tiangolo.com/async/#path-operation-functions). It confirms event-loop blocking, not the precise cause of the historical /v1/status delay. If the live timeout repeats, preserve the exact request and distinguish /health scheduling from storage-dependent reads before another change. Do not raise the timeout again or start a duplicate Core.

Fix authorized by the user's continuing project/fix instructions; the user explicitly requested no approval pauses. Controlled restart verified idle state and sole repository Core listener; startup completed with PID15316 and health/status reads. Fresh actual minimized collector run_20261009_182508_5d52e7 is the live verification, still in progress. No categorical recovery claim yet.

## Repeated failure and transaction-lock diagnosis

run_20261009_210328_276334 timed out on GET /v1/status at8.0076239s; Stop acknowledged, storage healthy. The final committed batch receipt records8661.4587ms inside writes; activity adds1352.1837ms committing, total13538.4475ms including3341.4864ms embedding. Thus worker-pool scheduling alone cannot make a read acquire the exclusive owner lock within8s. Exact attribution of all historical timeouts remains unproved. Three idle concurrent HTTP probes returned health in0.005–0.262s and status in0.112–0.342s, evidence in X-CORE-CONCURRENT-READ-PROBE-OCT09.json.

Atomic temp-DB owner-transaction barrier: cold and warmed status both FAIL-before, waiting beyond0.5s. Repair checks the owner lock without waiting: while busy, return immutable last-verified snapshot with storage_busy/status_observed_at and current x_batch_activity. No prior snapshot returns retryable STORAGE_BUSY503. Counters/timestamp are not fabricated or advanced; UI explicitly says counters are from the last verified read. Once released, normal fresh status replaces the snapshot. Four Core regressions plus one UI sentence test PASS. Observer queues receipt/readback checks while storage_busy instead of opening another storage-dependent request during the known write. Production ingestion and atomic transaction semantics unchanged.

Actual installation/reload, busy-phase UI and broad collector acceptance remain NOTRUN at this source-check point. No categorical responsiveness claim.
