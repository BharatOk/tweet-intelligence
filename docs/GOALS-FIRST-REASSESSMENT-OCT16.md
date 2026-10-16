# Goals-first reassessment — Tweet Intelligence

Status: IN PROGRESS. Live testing paused by the user on October16. This is an independent source/design review, not a release certificate. Do not resume live probes or install the failed backup draft while this review is incomplete.

## Authority and outcome

Source request: C:\Users\mohit\.codex\attachments\33465a3c-d925-4bbc-9deb-054646b12542\Pasted text.txt. The user wants a complete, reliable local intelligence tool, not an indefinitely repaired collection script. Think from the beginning about their goals; rewriting everything is neither requested nor justified. Current code, earlier model authorship, test totals and prior success reports do not establish fitness. A file's author is not evidence of a defect.

Product outcomes: unattended complete followed-account X posts/threads/direct and quoted articles; API-only YouTube acquisition with persistent channel policies/full parent/cues; local semantic retrieval and truthful keyword fallback; usable full-source Library/assistant retrieval; durable daily scheduling, acknowledged Pause/Resume/Stop, data-preserving restart and backups; every advertised control has a real effect and useful failure feedback. Minimized collection must preserve the user's working window/tabs. Preserve long-term source fidelity, source identity and previous archive. RAM and aesthetic polish remain last.

## What I must change in my approach

- Stop turning each new exception into a separate live experiment before checking the shared contract and other callers.
- Treat green fixture tests as limited evidence: tests that alter production behavior for JSDOM can conceal actual traversal failures.
- Read the whole path before editing: source recognition → expansion/end proof → complete delivery → durable ACK/checkpoint → projection/retrieval/UI.
- First establish one explicit responsibility for each state change. Preserve useful behavior; consolidate inconsistent entry points instead of growing exception lists.
- Separate facts, hypotheses and improvements. Reproduce a source-established defect offline; do not spend live runs validating a speculative cause.
- Use a small deterministic workflow suite for ordinary, long, thread, article, quote, interruption and outage outcomes; use archive-sized fixtures for storage. Return to live acceptance only after the structural work and regression checks are complete.

## Preservation contract — applies before EVERY code edit

For each changed behavior record: current callers/inputs/outputs, useful behavior to retain, negative cases, persisted data/compatibility, and focused regression evidence. No removal of controls, policies, source fields, warning states or recovery semantics to make tests pass. Preserve full-over-partial upserts, eight-table schema/natural keys, atomic root+descendant receipts, ACK-before-outbox-delete, permanent rejection retention/manual Retry, complete-only overlap, committed-prefix continuation, terminal history, account/window ownership, no social actions, offline/pause budget exclusions, configured caps, source-link behavior, all transcript tracks/raw cues/full parents/spans/vectors, aliases/filters/paging, honest degraded/partial states and verified-backup retention. Existing evidence remains scoped, not automatically invalidated or promoted.

## Design from the goals — provisional until remaining sources are read

Keep the extension for signed-in X DOM access and current-window owned tabs; keep one local data owner and API-only isolated transcript workers. A platform replacement would introduce migration risk without demonstrated benefit. Keep source adapters separate from delivery and run lifecycle. Both small and oversized content must use one validated atomic commit contract. Derive UI status from acknowledged work, with distinct source completeness/indexing/queued states. A failed maintenance operation must never invalidate the archive. Operations must shut down producers before closing their storage owner.

Avoid new frameworks, generic job engines, database tables, profile setup, or blanket module splitting merely because files are large. Rebuild a bounded responsibility where its existing implementation demonstrably cannot meet the contract; retain tested adapters otherwise.

## Source findings — verified by direct reading, impact needs caller/regression confirmation

| Finding | Source | Consequence / decision still required |
|---|---|---|
| Legacy single-item staging does direct sequential upserts, deletes staging, then updates errors/counts; batch staging delegates to atomic receipt ingestion. | backend/tweet_intelligence/core.py upload_content_chunk | Two success contracts. Trace callers/compatibility, then converge atomicity and acknowledgement without losing any API behavior. |
| Several async routes still execute blocking DB/config operations directly (start run, Add/update channel, Retry, settings, aliases), while search/finish explicitly offload. | core.py | Responsiveness fix was incomplete. Use one consistent request-boundary rule, preserving errors/background job semantics. |
| Pipeline reads global config and global app embedding state rather than the creating app's injected resources. | core.py run_youtube_pipeline | Test isolation/runtime ownership depend on globals. Verify alternate app/custom path and remove ambiguous resource selection. |
| Scheduler shutdown joins producers for5seconds, clears thread references, and lifespan then closes the DB even if work remains. | scheduler.py stop_background_runner; core.py lifespan | Review cancellation/draining before owner close; do not claim runtime failure without reproduction. |
| Long-lived worker/content request owns the entire X run, with recovery and recursive detail calls spread through one message dispatcher. | extension/src/worker.ts; content/x.ts | Make ownership/stage/cancellation explicit before restructuring; preserve working navigation/member/article checks and same-run recovery. |
| Production coordinator and legacy collectTimelineTweets/extractThread implement different completeness/overlap rules; legacy extractThread declares complete without source-end proof. | content/x.ts; content/threads.ts | Caller scan shows extractThread has no production caller; do not misreport it as the live bug. Prevent misleading tests/contracts from treating legacy behavior as production acceptance. |
| Timeline/thread/article settlement relies on bounded stability and English headings plus X-specific containers. | content/x.ts; selectors.ts | DOM durability needs a centralized adapter and explicit uncertainty, not promises of compatibility with arbitrary future DOM. Preserve actual semantic controls and ownership checks. |
| Backup candidate64MB destination still cannot checkpoint real nested transcript/vector volume. | db_owner.py; BACKUP-FAILURE-CONTAINMENT-OCT16.json | Failed draft is not deployable. Decide memory/transaction/export strategy from actual whole-workload requirements rather than more guessed batch sizes. |

## File disposition and review coverage

No final rewrite decision until source/caller coverage is complete. Fully read: core.py, db_owner.py, config.py, scheduler.py, transcripts.py, youtube_worker.py, youtube_retries.py; worker.ts; content/{x,selectors,extract,articles,threads,network}.ts; messages.ts, detailResponse.ts, xBackgroundFocus.ts. maintenance.py and outbox.ts require completion of truncated output. Remaining production modules, UI, build/install/native launchers and corresponding tests must still be read. Source inventory will record hashes and final disposition per file.

## Features unfinished or not fully established

The user outcomes above are not certified. Existing acceptance documents retain X exceptional fidelity/recovery, YouTube source/policy/recovery/indexing, startup/persistence/backup, retrieval/assistant/UI integration, and resource gaps. This review must decide which require implementation changes and which only lack evidence. Do not relabel an unimplemented outcome as a test-only gate.

## Tests/gates remaining — separate from missing features

Complete source/caller review and preservation matrix; reproduce confirmed structural defects with disposable deterministic tests; complete focused and full offline regressions/production build; only then resume installed/live source/persistence/control acceptance. Preserve204observed roots; do not repeat the200-prefix for narrow regressions. Original release/control matrices remain authoritative for unpassed runtime scopes.

## Next work

Finish full source coverage, trace all entry points and persisted-state ownership, then finalize the per-file rewrite/transform/minimal/retain decisions with regression obligations. Implement coherent slices in dependency order; no further isolated live probing during this phase.
