# Delegated YouTube Manual Run Packet

## Mandatory Simplicity and Quota Gate

- Exact requirement: Primary Run now must collect X and YouTube, and YouTube transcript fetching must run and persist through the sole port-3010 core.
- Why now: `POST /v1/runs` currently creates/coalesces a run but schedules no YouTube pipeline; `run_youtube_pipeline` already exists and the scheduled path demonstrates reuse.
- Simplest sufficient method: Add a FastAPI background task only for a newly created manual `scope='youtube'` run, execute the existing pipeline, and persist summary/status through a conditional update that cannot overwrite cancellation. Keep `scope='all'` unchanged.
- Lowest-layer evidence: Read the route, scheduler coalescing result, pipeline summary, run schema, and existing tests before changing code; verify only using temporary-database unit tests.
- Smallest bounded output: One backend implementation, focused temporary-DB tests, exact results, separate commits for changed files.
- Quota and stop: Target 10–12 tool calls; stop and reassess if complexity or repeated failure grows. No production database/service operation.
- Necessity/complexity: Reuse existing pipeline and core-owned DB; no new tables, transport, or live operational steps.

## Findings

- `run_youtube_pipeline` returns `channels_synced`, `gaps_detected`, `transcripts_completed`, and `transcripts_failed`; it records per-channel/video errors on the run.
- Manual run coalescing is reported by `scheduler.execute_manual_run` as `coalesced`; only a newly created run may enqueue work.
- Runs schema permits `running`, `success`, `partial`, `failed`, `interrupted`, `paused`, and `needs_user`.
- Completion must be conditional on the row still being a running manual YouTube run so cancellation cannot be overwritten.

## Planned check

1. New manual YouTube run invokes the existing pipeline exactly once and stores returned counts plus terminal success.
2. Coalesced request does not enqueue a second pipeline.
3. Pipeline exception records an error and terminal failed state.
4. Cancellation performed during pipeline is preserved after the pipeline returns.

Tests must use the existing temporary `DatabaseOwner` fixture pattern; never open production DuckDB.

## Test attempt and diagnosis

- Command: `.\\.venv\\Scripts\\python.exe -m unittest tests.unit.test_api_core.TestApiCore.test_manual_youtube_run_executes_pipeline_once_and_persists_summary tests.unit.test_api_core.TestApiCore.test_coalesced_manual_youtube_request_does_not_schedule_pipeline_again tests.unit.test_api_core.TestApiCore.test_manual_youtube_run_failure_is_recorded_and_cancel_is_not_overwritten`
- Expected: three tests execute against disposable DuckDB files under `%TEMP%`.
- Observed: all three setup phases failed before assertions with `_duckdb.IOException: IO Error: Cannot open file "C:\\Users\\mohit\\AppData\\Local\\Temp\\test_core_api_...\\test.duckdb": Access is denied.` wrapped as `DatabaseLockError`.
- Self-audit: command matches documented stdlib unittest runner; fixtures use per-test temporary directories and do not refer to `data/tweet_intelligence.duckdb`.
- Working reference: prior same-session project work successfully ran focused stdlib unittest against temporary DBs using elevated command permission after this sandbox Access Denied.
- Next atomic test: rerun the exact same focused test command with elevated permissions, limited to those temporary DB fixtures; no production DB or service access.

## Reviewer follow-up: preserve partial progress

- Exact requirement: a failed manual YouTube run must retain truthful counts for pipeline work committed before the exception.
- Why now: independent review found the exception path overwrites known progress with an empty count object.
- Simplest sufficient method: persist the existing per-channel and per-transcript counters at their existing increment points, and on exception read those run counts before terminalizing as failed.
- Lowest-layer evidence: inspect the existing `feed_results`, `transcripts_completed`, and `transcripts_failed` counters and their actual persistence boundaries in `run_youtube_pipeline`.
- Smallest bounded output: surgical code plus one test injecting a late exception after a successful transcript upsert, proving saved counts and error are retained.
- Quota and stop: <=10 tool calls before checkpoint; no production DB/service, browser, global count diff, new schema, or transport. Stop if implementation widens.
- Necessity/complexity: existing `runs.counts` is already the durable progress field; use it and no new mechanism.
- Implementation: progress is persisted after each successful channel sync, after gap detection, and after each transcript/video terminal state write. A conditional repository update ignores runs that are no longer active manual YouTube runs. The exception handler reads persisted `runs.counts` and passes them to terminal failure update.
- Verification: `tests.unit.test_api_core.TestApiCore.test_late_youtube_pipeline_failure_retains_committed_transcript_counts` passed after the final ordering change (`Ran 1 test in 1.476s; OK`). The test commits one transcript and then injects a second-video worker exception; stored counts retain one completed transcript and the terminal error is present.
