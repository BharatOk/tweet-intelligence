# Independent implementation investigation

Date: 2026-10-09 (America/New_York). Baseline: Git HEAD 3532ed3, with pre-existing working-tree changes retained. This is a fresh audit by the main task, not an endorsement of previous reports. No production database was opened by an inspection process.

## Method and evidence boundaries

Read current implementation, the amended REQUIREMENTS and ACCEPTANCE documents, project instructions, and failure/evidence indexes. Trace X from content DOM through worker, outbox, API, repository and terminal reporting; inspect startup, scheduler, YouTube and search consumers. Re-run the entire existing unit/UI baseline once and use independent temporary-database probes to challenge claims. Historical live logs are observations, not fresh live passes. Source inspection proves wiring and missing code, not installed-browser behavior.

Fresh artifacts in this session's outputs folder: `independent-python-baseline.txt`, `independent-ui-baseline.txt`, `independent_probes.py`, `independent-probes.json`. The script uses only a temporary DuckDB database. Existing fixture tests are insufficient to establish release completion.

### Fresh results

| Check | Observed result | Meaning |
|---|---|---|
| Vitest baseline | 17 files / 184 tests pass | Existing assertions pass; important missing cases below remain untested |
| Python unit baseline | 157 tests; 7 failures and 1 error | Full suite is not green. Several assertions/mocks describe old contracts; inspect rather than reverting correct safeguards |
| 13 x 384 native float binding | Python list 5587.60ms; JSON parameter 11.27ms; both exactly preserve fixture float values | Reproduces the claimed binding bottleneck independently; retain the X repair. Transcript binding still passes nested lists |
| Embedding generation throws | `_auto_embed` raises NameError: logger is not defined | Confirmed broken error path, not merely degraded embeddings |
| Scheduled pipeline returns one failed transcript | Scheduler writes success and zero committed/discovered counters | Confirmed false success from mismatched summary keys |
| Pause/resume a successful run | Terminal row becomes running | Confirmed invalid state transitions |
| Current Core | No port3010 listener and no matching daemon process | Offline is confirmed; cause of its previous exit remains unknown |
| Installed Windows task | Foreground launcher action, Ready, restart count0, PT72H time limit | Installer source currently expects Background, so source and machine disagree. Neither state proves durable startup |
| Browser-use inventory | Current connected target inventory has no X page or Tweet Intelligence extension target | Correct-profile live gate currently blocked. No new profile, fake collector, or unrelated-tab navigation used |
| V22 actual terminal record | interrupted/user_cancelled, counts{}, thread-member capture error | Previous notes saying retest underway are stale; this is not a 200-item pass |

## 1. What is fundamentally wrong with the approach?

1. **Repairs were repeatedly validated against narrow assertions rather than the complete capture contract.** The 184 passing UI tests coexist with article completeness based on body length, no content-script Pause behavior, and loss of the underlying thread-member failure reason. A succession of small passes was allowed to drive the next random live run. Required correction: one explicit case matrix for ordinary/long/thread/article/quoted content, then one broad observed gate after those contracts pass.
2. **Diagnosis and operational verification were mixed with uncontrolled browser/process context.** V21 selected another profile; V22 never saved its first thread. Runtime build identity and target ownership must be preconditions. The observer serializes every native tab and entire batch payload every two seconds, despite needing only run-owned targets and changes. Repeated connection work adds no product reliability once the correct profile is unavailable.
3. **There is no single coherent run lifecycle.** Backend Pause/Resume mutates rows, worker collection continues independently, active collector ownership exists only in an in-memory map, duplicate Run now can coalesce in Core but dispatch another local collector, and thread failures are condensed after continuing more work. Fix lifecycle edges before increasing observation duration. Conflicting AGENTS guidance also encourages wrong startup assumptions.

Stop doing: broad runs immediately after a narrow patch; treating build hashes as executed-worker proof; repeated Core restarts without checking process/health; printing full vectors/tab inventories per observation; adding another observer for each run; lowering gates to get a pass.

## 2. Simplest complete X architecture

Keep the native MV3 collector, the notification entry route, one owned unfocused normal window, account guards, scoped native focus, durable outbox and one HTTP/DuckDB owner. These match settled user decisions. Do not rewrite extraction around browser automation or hidden network endpoints.

The amended acceptance contract explicitly requires canonical detail verification for every new post and each thread member. A DOM-only shortcut would therefore cut scope. Keep those visits, but eliminate duplicate concurrent collectors; fail immediately on the first unverified member; preserve the exact failing ID/reason; and make actual controls affect actual execution. A reusable detail tab can reduce attachment/navigation overhead, but is a later measured optimization, not a prerequisite or a speculative rewrite: first make the current ownership/cleanup paths correct.

Use separate sets for timeline IDs examined and content IDs already verified. Thread descendants already captured must not conceal a newly observed timeline item from the 200-item metric. Keep collection batching bounded and commit-acknowledged. Capture events should state phase, source ID, expected feature, observed result and timestamp; record full source bodies once at delivery/HTTP readback, not every poll.

## 3. Exact capture defects and uncertainty

### Confirmed source defects

- `worker.ts`, EXTRACT_X_DETAIL member loop: failed member verification sets a flag and continues opening other members. It discards the child error and returns a generic partial thread. This directly violates stop-on-first-failure and makes diagnosis needlessly expensive. Return the original failure with the member ID immediately; do not deliver an incomplete thread as complete.
- `content/x.ts`, thread traversal: unresolved continuation controls are detected but never opened. The collector waits out its budget rather than attempting a safe, identity-scoped continuation. Controls inside quoted content must not be confused with authored-thread continuations or social reply actions. Add authentic test evidence before broad use.
- `articles.ts` + `content/x.ts`: structured body >50 characters and four initial stability checks are treated as full article proof. The full-body path does not traverse lazy-loaded blocks to a settled end or reject an unresolved article continuation. Body length is not an exhaustion signal. Capture complete ordered blocks across source traversal and retain explicit completion evidence.
- `content/extract.ts`, handleShowMore: one fixed 500ms wait can reject a successful slower expansion; other call sites do not wait at all. Poll a bounded identity-preserving condition: fuller current text and removed expansion control. Stop if the card is recycled or navigation changes identity.
- `content/x.ts`: thread-member IDs are inserted into the same seen set used for timeline item counts. Metrics can undercount actual timeline observations and checkpoint detection can be bypassed for an already-seen descendant. Separate traversal accounting from enrichment deduplication.
- `worker.ts`: manual duplicate Run now dispatches collection again after Core returns an existing active run; the map is overwritten and an earlier collector can lose ownership. Return the existing local run state instead.
- Pause/Resume is backend-only; there is no content-script pause message or wait boundary. It cannot currently guarantee paused collection.

### Claims not established

Earlier blank details do not prove logout, viewport failure, network failure, Brave defects, or resource starvation. Prior Core exits do not prove every exit was Uvicorn/pythonw; the mechanism was reproduced for a particular launch, but an unlogged disappearance is not a trace. Native messaging itself is supported; Gemini's assertion that every framed host is inherently unreliable is too strong. Manual PowerShell start does not satisfy an in-extension Start button. Keep the existing fixed START bridge pending real verification rather than inventing another architecture.

V22's raw terminal failure establishes that a member could not be verified, not why. Preserve child errors so the next reproduction answers that question.

## 4. Core exits and storage latency

The X JSON binding repair is supported by a fresh independent measurement and preserves native FLOAT arrays. Do not revert it. The equivalent transcript path still binds Python nested lists; repair when reaching YouTube.

Current `scripts/start.ps1` uses hidden python.exe with redirected logs; the old AGENTS pythonw mandate is stale. Current scheduled task runs the foreground action, whereas installer expects Background. Prefer a single task-owned foreground process with hidden execution and persistent logs for logon durability; verify that exact action and ownership before changing it. PT72H and zero restart attempts are inappropriate evidence for an indefinitely running service. Establish failure ancestry/logs before claiming recovery solves every previous outage.

The embedding error path has an undefined logger. Additionally, generating embeddings can silently produce none while content is still stored complete; model degradation must be visible and stored rows must remain eligible for backfill. These are distinct from text completeness.

## 5. Efficient live verification plan

1. Verify expected signed-in account, installed extension identity/build, app/X browser context, Core health, no active collector and run-owned normal window behavior. If unavailable, record exact blocker once and continue only independent code verification.
2. Use the real collector on a small case set: ordinary, delayed Show more, ellipsis without button, timeline Show this thread, long thread, direct article, quoted article, quoted thread, deleted/unavailable child, loader stall, duplicate run and Stop/Pause/Resume. Each case checks ID/text/relationships → batch → commit receipt → HTTP stored body/hash/vector spans → terminal cleanup. Fixtures reproduce mechanics but cannot replace actual live cases.
3. Only after fixing first failures, run >=200 unique timeline items in one actual observed run with temporary checkpoint bypass. Poll every few seconds, only owned targets and changed DOM/phase state. Detect missing expected expansion/article, no progress, Core errors and unknown acknowledgement; immediately Stop on a real failure. Do not count related records as timeline items.
4. Read back source text and hashes, vectors/model/spans and run counters. Verify user windows untouched and owned window/native sessions removed. Then restore and verify production checkpoint behavior. Screenshot relevant transitions and failure evidence; do not repeatedly serialize every working tab or full vector matrix.

## 6. Remaining features versus verification

### Demonstrably defective / not fully built

- X first-failure member handling, exact child error reporting, content Pause/Resume, duplicate dispatch ownership, lazy article completion, delayed expansion settlement, timeline/enrichment accounting, unresolved continuation handling.
- Scheduler can revive terminal rows; scheduled YouTube reports success despite failed transcripts and uses incompatible counters (fresh probes).
- YouTube pipeline does not check cancellation between pending videos, extends pending scope beyond enabled channels, does not consume Shorts/live preferences in its selection, and retains slow transcript vector binding. Source inspection; actual behavior still needs live proof.
- Repository embedding-failure logging crashes. Search accepts semantic similarity >0.05 and rank fusion obscures weak matches; reliable negatives need a measured source-grounded decision, not a guessed threshold.
- Durable Core startup/recovery is not established; task action and installer differ. The extension START roundtrip remains unresolved.

### Implemented but not verified to the full intended scope

- Native notifications route, account guards, article opening/body extraction, thread ordering/member metadata, outbox atomic receipts and normalized vector storage have implementation and scoped examples, not broad reliability proof.
- YouTube add triggers background pipeline; channels/tracks/full parents/cues/spans have storage paths. Add-to-cap and restart persistence remain unverified comprehensively.
- Library filters/details, settings aliases/schedules, diagnostics/errors/export and counters have code and scoped prior fixes; source and tests alone do not establish all controls.
- MCP SSE retrieval, author resolution, backups, host-assistant instructions and resource limits require integration evidence.

### Tests and gates still unpassed

- Full Python suite has seven failures and one error. Replay receipt expectations and final-count tests need reconciliation with actual committed counters; YouTube mock signature lacks the new cap argument. Do not weaken production guarantees to satisfy outdated expectations.
- One >=200 unique-item observed X run; complete feature corpus; minimized working-window independence; first-failure/Stop/Pause/Resume/duplicate-run; queue/offline recovery; final checkpoint restoration.
- Every popup/app interactable with cascading checks; settings runtime consumers and real schedules; YouTube item-level hashes/tracks/cues/offsets and persisted channels after restart; semantic positives/negatives on actual stored content; startup/START; MCP; backups; integration.
- Original 23 gates and L01-L20 are not globally passed. Older partial passes cannot be aggregated into a release pass. Machine reboot/logon is not observed by restarting only Core.

## 7. Repair order and stop rules

| Order | Smallest work | Verification / stop rule |
|---|---|---|
| 1 | X first-failure/member error, duplicate dispatch, state transition protection | Failing regressions first; no further detail request after first failure; successful rows cannot revive |
| 2 | X expansion/article/thread guarantees and timeline accounting | Authentic fixtures for delayed/recycled/lazy/unresolved cases; require explicit completion evidence |
| 3 | Actual X Pause/Resume and progress boundaries | Pause halts further clicks/requests/storage at acknowledged checkpoint; Resume continues same active ownership; Stop cleans up |
| 4 | Core dependency, matching installed build, bounded live corpus, then 200 gate | One verified owner; do not retry unavailable profile blindly. Stop first product failure and retest that case |
| 5 | YouTube summary/cancel/disabled/preferences/vector binding | Temp DB failures + actual authorized channel ingestion/readback/restart; no fabricated transcripts |
| 6 | Embedding/retrieval negatives, UI controls, settings/scheduler, START/MCP/backups | Each part has separate live evidence before integration; do not silently green an unavailable test |
| 7 | Integrated original/supplemental release matrix | Every requirement reconciled; restore temporary testing settings; remaining blockers stay explicit |

## 8. What fits the next usage window?

No defensible percentage or completion promise can be inferred from token allowance. Source repairs and focused regressions can proceed now. A 200-item observed run necessarily takes real rendering/navigation/inference time; computer logon, correct signed-in profile, source availability and external transcript restrictions can block live gates. The efficient plan removes redundant diagnosis and repeated broad tests, not user requirements. Do not spend the remaining window manufacturing a green report.

## Execution tracking

This document is the repair plan. Subsequent implementation results belong in Git commits, current ObservedFailures entries, and named evidence files. PROJECT_NOTES carries a pointer and current next steps; this report's baseline findings remain historically scoped.
