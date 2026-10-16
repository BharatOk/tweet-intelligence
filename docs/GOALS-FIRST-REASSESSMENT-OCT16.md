# Goals-first reassessment — Tweet Intelligence

Status: SOURCE REVIEW COMPLETE; IMPLEMENTATION IN PROGRESS. Live testing paused by the user on October16. This is an independent source/design review, not a release certificate. Do not resume live probes or deploy revisions until the justified changes and offline preservation gates are complete.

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

## Transformation authority

The user explicitly exempts this transformation from the global surgical-only rule. Edit size and current file boundaries are not constraints: restructure or rewrite a responsibility when that is the best complete solution. Preserve every useful behavior and unrelated work/data. Do not choose a sequence of tiny patches merely to minimize the diff; choose coherent contracts with preservation evidence.

## Preservation contract — applies before EVERY code edit

For each changed behavior record: current callers/inputs/outputs, useful behavior to retain, negative cases, persisted data/compatibility, and focused regression evidence. No removal of controls, policies, source fields, warning states or recovery semantics to make tests pass. Preserve full-over-partial upserts, eight-table schema/natural keys, atomic root+descendant receipts, ACK-before-outbox-delete, permanent rejection retention/manual Retry, complete-only overlap, committed-prefix continuation, terminal history, account/window ownership, no social actions, offline/pause budget exclusions, configured caps, source-link behavior, all transcript tracks/raw cues/full parents/spans/vectors, aliases/filters/paging, honest degraded/partial states and verified-backup retention. Existing evidence remains scoped, not automatically invalidated or promoted.

## Design from the goals — selected architecture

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
| Backup candidate64MB destination still cannot checkpoint real nested transcript/vector volume. | db_owner.py; BACKUP-FAILURE-CONTAINMENT-OCT16.json | Bounded isolated destination now passes archive-sized full-row comparison using the existing owner256MB budget (BOUNDED-BACKUP-OWNER-BUDGET-OCT16.json). Whole-database EXPORT fails the source budget; do not repeat it. Candidate is not installed; RAM and installed daily/failure/concurrency gates remain. |

## File disposition and review coverage

All production backend modules/schema, extension worker/content/API/outbox/UI/components/styles, thin src harness, native host/manifest, install/start/stop/uninstall/package/verify/backfill scripts and build inputs have been fully read. Per-file hashes, disposition and reason: GOALS-FIRST-FILE-DISPOSITIONS-OCT16.json. Generated outputs/dependency trees and historical observer scripts are excluded. Affected tests are read before each change; no claim that every historical test has been audited.

### Additional source-established gaps and preservation obligations

| Boundary / gap | Decision | Must preserve / regression oracle |
|---|---|---|
| Repository guesses JSON from any string prefix, including literal post/article/transcript text and names. | Minimal schema-aware decoding; no migration. | All eight tables: exact prose/IDs/titles/errors remain strings; aliases/cues/coverage/blocks/spans stay structured; vectors and non-downgrade unchanged. |
| Legacy stdio MCP opens a second DB and duplicates retrieval; installed SSE uses owner. SSE thread retrieval ignores stored member ordering. | Replace alternate storage authority with shared transport/contract; repair stored thread projection. | Nine advertised tools, optional days/exact tracks/full parents/media/coverage/paging; offline errors never open archive. |
| Standalone backfill can direct-open after any failed HTTP health probe and still uses placeholder/NULL-only indexing logic. | Reuse maintenance semantics; explicit offline-file operations only with verified ownership. | Source bytes, all tracks/cues/spans, no invented vectors, honest unavailable model, root-independent paths. |
| Packager pins obsolete origin; uninstaller checks old task action/wrong registry hive and deletes staging. | One installed ownership contract across lifecycle scripts. | Sole pinned ID, foreign task/process refusal, settings/database and all unacknowledged deliveries; disposable install/uninstall tests first. |
| UI polling can overlap and overwrite newer control results; initial channel failure resembles empty state; local outbox failure resembles server outage. | Minimal shared response ownership and explicit local/source states. | Acknowledged Pause/Resume/Stop, last-known busy controls, source policies, total/paging, no optimistic saved claims. |
| RSS success still depends on ancillary HTML classification; metadata identity can be taken from unrelated nested content. | Independent discovery/classification outcomes, identity-bound metadata and explicit unknown coverage. | Bootstrap dates/caps, Shorts/live policy, redirects/304/retries, persistent sources and API-only transcripts. |
| Source-specific vector selection and lifecycle/global-resource ownership need contract proof. | Reproduce before altering; one app/resource owner and pinned-model ranking. | Keyword fallback, ranking/filter order, exact tracks, cancellation fences and unrelated run history. |

### Transformation order and stop conditions

1. Storage/projection fidelity and atomic delivery: exact values, prepared embedding outcomes, one receipt/ACK contract. Prove with disposable databases and deterministic fault injection.
2. Run/resource ownership: one app-owned pipeline/coordinator; cooperative stop/drain, readiness, request responsiveness and maintenance isolation. Archive-scale copy passes; installed daily/failure/concurrency acceptance remains mandatory.
3. Retrieval and YouTube: one source contract across HTTP/MCP; isolated API acquisition, strict identity and policy truth. Preserve source data through every failure.
4. X coordinator and UI: exercise the actual production state machine offline, then change only demonstrated ownership/uncertainty gaps; preserve semantic adapters and all useful detail checks.
5. Install/package lifecycle: validate on disposable configuration/process/task fixtures; build the release. Live source/control/restart gates follow only after these changes. RAM and aesthetics last.

Whole-file rewrites are justified only for duplicated unsafe alternate implementations (legacy stdio/backfill). A larger file is not itself a reason to split or rewrite. Potential races/UX gaps above are source-review findings until focused tests establish the precise behavior; do not invent live incidents.

## Features unfinished or not fully established

The user outcomes above are not certified. Existing acceptance documents retain X exceptional fidelity/recovery, YouTube source/policy/recovery/indexing, startup/persistence/backup, retrieval/assistant/UI integration, and resource gaps. This review must decide which require implementation changes and which only lack evidence. Do not relabel an unimplemented outcome as a test-only gate.

## Tests/gates remaining — separate from missing features

Complete source/caller review and preservation matrix; reproduce confirmed structural defects with disposable deterministic tests; complete focused and full offline regressions/production build; only then resume installed/live source/persistence/control acceptance. Preserve204observed roots; do not repeat the200-prefix for narrow regressions. Original release/control matrices remain authoritative for unpassed runtime scopes.

## Implemented preservation scope

Repository projection now decodes only schema JSON fields. Error append/resolution now share the locked owner connection across their full update and compose with caller rollback. Five regressions failed before repair and pass afterward;15 repository and51 affected ingestion/YouTube/error tests pass. Exact evidence: REPOSITORY-FIDELITY-REPAIR-OCT16.json. No installation/live claim. Legacy whole-item staging now shares the atomic envelope commit/receipt path; strict UTF-8, metadata, cancellation, counters and ACK-before-delete are covered. Prepared model outages do not retry inside the transaction; ordinary repository recovery is preserved. Sixty affected tests plus six final staged-item tests pass (overlapping scopes, not a summed total); disposable process-crash rollback included. Evidence: SHARED-INGESTION-REPAIR-OCT16.json. Seven blocking request operations now use the thread pool; controlled concurrent-request cases fail before/pass after and92 affected API/source-control/configuration tests pass (REQUEST-WORK-BOUNDARIES-OCT16.json). YouTube parent/video completion now shares one SQL transaction, rollback leaves a retryable staged candidate, and prepared model failures do not re-encode under the commit lock. Both regressions FAIL-before/PASS-after;61 affected tests PASS (YOUTUBE-COMMIT-REPAIR-OCT16.json). All app YouTube entry points now use one bound pipeline with explicit config/model/staging; two isolated apps preserve opposite policies and exact resources,84 affected tests PASS (YOUTUBE-APP-RESOURCES-OCT16.json). Producer shutdown now retains live handles, cancels paused/fetching work cooperatively, tracks full manual finalization and refuses owner closure on an incomplete drain.102 affected tests and six final focused shutdown tests PASS (overlapping scopes; PRODUCER-SHUTDOWN-REPAIR-OCT16.json). Failure-isolated bounded backup now passes archive-sized all-row equality and retained source cursor/connection, with40 focused owner/maintenance/reliability/shutdown tests PASS; all-table row-count verification rejects source omission before finalize (BOUNDED-BACKUP-OWNER-BUDGET-OCT16.json). Logical-snapshot compaction guard now compares full rows instead of physical file bytes; late source writes/failed replacement remain protected,32 affected tests PASS (OFFLINE-COMPACTION-GUARD-OCT16.json). No production compaction/RAM work performed. MCP thread retrieval now follows stored membership/order with missing-source and raw-text/coverage fidelity; three regressions FAIL-before/PASS-after and73 affected tests PASS, including real disposable SSE transport (MCP-THREAD-RETRIEVAL-REPAIR-OCT16.json). Legacy stdio now forwards to Core with shared nine-tool schemas/results, no DB/model authority and guarded/root-independent config. Three regressions FAIL-before/PASS-after;31 combined MCP tests PASS including actual stdio→SSE full-result equality/outage/restart (MCP-STDIO-BRIDGE-REPAIR-OCT16.json). Tweet/article/transcript semantic scoring now enforces query-model provenance like threads, preserving literal fallback/listings. Two regressions FAIL-before/PASS-after;39 affected search tests PASS including actual MiniLM paraphrase/fusion (SEARCH-MODEL-COMPATIBILITY-OCT16.json). Core/CLI backfill now share source-fenced tuple/error commits, all-track resolution and source-aware verification; HTTP never falls back to direct DB ownership. Four regression methods FAIL-before/PASS-after;26 preservation tests PASS (SHARED-BACKFILL-CONTRACT-OCT16.json). Channel resolution now binds to page head/typed renderer and rejects explicit identity conflicts; four regressions FAIL-before/PASS-after,37 affected channel/RSS/discovery tests PASS (CHANNEL-RESOLUTION-IDENTITY-OCT16.json). Remaining source/YouTube/X/UI/install transformations and installed gates are pending.

## Next work

Implement the ordered preservation contracts above. Storage projection, shared ingestion and pipeline ownership foundations are repaired; next address remaining indexing/source/retrieval/UI/install contracts. Commit bounded changes with failing-before/passing-after tests; do not substitute document expansion for implementation. No isolated live probing during this phase.
