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

Purpose, kept in the file header: this ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch.

- Capture trigger: the moment you observe any app-related failure, however small, record it in this file before moving to anything else. This is mandatory.
- The file is EDIT-IN-PLACE. A new observation about an existing failure updates that failure's fields directly. Never append dated update subsections. Never create a second entry for a known failure.
- New failure = new entry with the next stable sequential ID (OF-0NN) and an Index row. Nothing else ever appends to the bottom of the file.
- Entry contract. Every entry always shows, each in its named field: (1) Status; (2) Hypothesis / established cause; (3) Evidence; (4) what has been tried, with results; (5) what has not yet been tried, if anything; (6) Dependencies; (7) the single smallest Next action. When a new observation changes none of these, it does not belong in this file.
- Hypothesis discipline: always state the current best hypothesis the evidence supports, never stronger. Revise it in place the moment new evidence arrives. Never promote a hypothesis to a confirmed cause without evidence. When a hypothesis is superseded, replace it with the new one and mention the superseded one in a single line (the full prior text is in git history).
- Preserve NOTRUN and BLOCKED wherever live evidence is absent. A passing code or fixture test never establishes live behavior.
- Every observation is classified exactly once: product failure, user-reported, or tool/sandbox-only verification blocker. State it in the right field; do not re-disclaim it elsewhere.
- Link related observations rather than multiplying root causes. One underlying failure keeps one entry; use the Related field and stable IDs to connect them.
- Include enough source paths, run IDs, and identifiers for a future session to resume without reconstructing prior diagnosis.
- Record results, not intentions. No "pre-retry" or "about to try" entries; update the entry after the result exists.
- Git history is the audit trail. Never preserve narration inside this file to prove what was done; commit messages do that.
- Keep the existing git commit discipline: update and commit the relevant entry as part of the same change as the code it describes.


## Project notes — permanent maintenance protocol

- This file is EDIT-IN-PLACE with fixed sections. Never add dated sections, session logs, or narrative blocks. Git history is the audit trail.
- Respect the responsibility split above. If content is about a failure, it never comes here. If it is about one gate/control, it goes to the evidence matrix, not here.
- "Current state" and "Current next steps" must always reflect now. When something historical is still relevant, it becomes a one-line entry under "Settled decisions" with its date and reasoning - otherwise it leaves the file.
- Update cadence: update state and next steps at natural milestones (a decision is made, a run terminalizes, a phase completes) - not per observation.
- Size guardrail: this file stays under 10KB. If an addition would exceed it, the detail belongs in the file that owns that topic.
- considerations.md is the only place concern-tracking grows. When a concern is addressed, mark it there with the chosen approach, one line of reasoning, and applicable evidence.

Respect PROJECT_NOTES.md responsibility split: failures only in ObservedFailures.md; gate/control evidence in docs/LIVE-INTERACTION-CHECKS.md and handoffs; considerations only in considerations.md. Read PROJECT_NOTES.md at session start and after compaction.
