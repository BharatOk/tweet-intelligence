# Tweet Intelligence project guidance

These project-level rules supplement the global `AGENTS.md` instructions.

## Production DuckDB ownership

- Treat `data/tweet_intelligence.duckdb` as owned by one running Tweet Intelligence core. If `http://127.0.0.1:3010/v1/status` reports `core_available: true`, do not start a second core or open the production database file directly. Use the core HTTP API and its maintenance endpoints.
- Tests must use temporary databases; never point a test at the production database file.
- Do not run `scripts/backfill_embeddings.py --direct` against the production database while the core is active. Use the live HTTP maintenance path instead.
- Before running `scripts/stop.ps1`, verify that the process listening on port 3010 belongs to Tweet Intelligence. The script stops any listener it finds on that port.

## Database lock diagnosis

- Do not treat `DatabaseLockError` alone as proof that another process holds the database. `db_owner.py` wraps every `duckdb.IOException` as `DatabaseLockError`, including I/O failures that may have another cause. Establish the actual holder, process context, and filesystem access failure from evidence before assigning a cause. Do not conclude that permissions are or are not the cause without evidence.

## Observed app failures — mandatory persistent ledger

- The project-root `ObservedFailures.md` is the durable, evidence-linked ledger for every app-related failure, including brief or partial failures and verification blockers. Before moving on, every worker that observes a failure must add or update the relevant numbered entry.
- Immediately after proposing or trying a fix, or instructing another worker to try one, update that same entry with the current hypothesis, action, observed result (or pending state), status, next smallest action, and dependencies. Revisit conclusions and plans when new facts arrive; preserve prior reasoning in the entry history and distinguish evidence from hypotheses and user reports.
- Record exact evidence sources and classify product behavior separately from tool/sandbox-only blockers. Keep NOTRUN/BLOCKED when live evidence is absent. Link related observations; never invent a root cause.
- Commit each `ObservedFailures.md` update before that worker moves on. Stage only the intended file; do not include unrelated changes. For `AGENTS.md`, preserve existing user edits and stage only the protocol hunk.
