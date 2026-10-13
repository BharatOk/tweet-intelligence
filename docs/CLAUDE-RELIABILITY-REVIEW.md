# Claude reliability recommendations - October13

Scope: supplied Claude review and latest user goals. Work is isolated from the active checkout/archive on fix/claude-reliability-review. No production restart or extension replacement from this side task.

| Item | Verified defect and current disposition |
|---|---|
| Blocking API handlers | Four blocking handlers run in FastAPI threads; channel resolution is explicitly offloaded. Route/HTTP tests pass. Installed verification remains separate. |
| Local trust boundary | Pure ASGI Host/Origin validation applies to HTTP/SSE/messages; exact extension origin rather than all extensions. MCP wildcard trust removed. Foreign/malformed origins rejected; real SSE regression passes. A simple POST cannot call a PUT handler, contrary to Claude's phrasing; POST cancellation was nevertheless exposed. |
| Settings preservation | Read/permission errors propagate and cannot overwrite existing configuration. Corrupt bytes quarantined before replacement; failed quarantine preserves original. Unknown consumed dates disable automatic schedules. Returning live defaults on unreadable files was intentionally rejected. |
| Native automatic Start | Implemented native Start/recheck after failed online health, bounded145s against actual20s launcher+120s readiness contract; offline/challenge/healthy paths do not launch. Regression PASS. |
| Article block rendering | Canonical h1/h2/h3/blockquote types recognized while preserving legacy header/quote. Seven canonical/legacy block types covered by rendering regression; TypeScript/Vite/native build PASS. |
| Daily backup/cursor survival | Independent15minute maintenance checks create one verified snapshot per configured local day. Source-preserving MVCC copy through an owner cursor, bounded8key writes, keeps main cursor/connection alive. Windows open-file copying was rejected after real WinError32; rollback/finalization retains prior copies. Cursor/full nested transcript/vector/one-day/catalog regressions PASS. A blocked YouTube scheduling thread does not prevent the real snapshot callback. Standalone failure logs are now shown in Diagnostics. |
| Dead collector continuation | Worker evaluation/status alarm probe authoritative active runs and committed cursor. Unknown-ACK replay advances durable root metadata before removal; same run/window/cursor/counts resume. Missing/bad owned cursor or pending rejected delivery pauses with visible cause. Runs belonging to other profiles are ignored. Manual pause overrides restart auto-resume; browser-session nonce prevents old numeric IDs touching working tabs. Regression PASS; real installed worker-kill gate NOTRUN. |
| MCP scheduling | Async registered dispatch offloads sync implementations, retaining direct Python contracts. Existing real SSE tests pass; Concurrency regression proves transport dispatch yields while direct Python calls remain synchronous. MCP never creates an independent DB owner. |
| Working-directory independence | Default archive/config/staging/log/backup and CLI paths anchored to installed source root. Configured relative transcript staging resolves against that root. Changed-cwd regression creates no stray archive. |
| Permanent rejected outbox | Non-retryable rejected content stays durably blocked until manual Retry; unrelated/transient deliveries continue. Generic legacy503 HTTP_ERROR is not mistaken for permanent rejection. Thrown failure attempts are persisted. Regression PASS. |

Additional correctness repair: one canonical root plus all descendants/articles uses one atomic delivery through existing bounded HTTP staging. Prior25record splitting allowed checkpoint advancement before remaining descendants committed. A30member regression verifies31records in one delivery with explicit root identity. Stored-record labels distinguish archive rows from fully indexed captures; partial/error completion guard remains authoritative.

## Verification performed

- PASS: 149 Python tests across configuration, maintenance/resources, scheduler, MCP direct/SSE, HTTP, YouTube controls, CLI, staged/atomic X batches and network state.
- PASS: 118 frontend tests across X capture, worker continuation/preflight, rejected outbox, background focus and article rendering; 9 additional Diagnostics tests. Total: 127.
- PASS: final TypeScript, Vite UI/worker, standalone content-script assertions and native-host build, exit0.
- PASS: temporary disk snapshot preserves the exact full parent/cues/nested chunks/vectors and an already-open cursor; independent backup dispatch while YouTube schedule work is blocked.
- Initial broad suite found an obsolete assertion expecting the runner without its new backup callback; corrected to verify both pipeline and callable backup. Two mistyped test module names caused collection errors; corrected invocation passed. No tests were suppressed.
- Rejected implementation: copying the open Windows database file produced WinError32. The implemented owner-created MVCC snapshot avoids closing the shared connection.

Commands (repository cwd; Python is the existing environment interpreter):

```powershell
python -m unittest tests.unit.test_claude_reliability tests.unit.test_scheduler tests.unit.test_db_resources tests.unit.test_maintenance tests.unit.test_mcp_server tests.unit.test_mcp_stdio tests.unit.test_youtube_run_controls tests.unit.test_api_core tests.unit.test_cli tests.unit.test_staged_batches tests.unit.test_x_batch_atomic tests.unit.test_x_network_wait
node node_modules/vitest/vitest.mjs run --config config/vite.config.ts extension/src/worker.test.ts extension/src/worker.reliability.test.ts extension/src/outbox.rejection.test.ts extension/src/content/x.test.ts extension/src/xBackgroundFocus.test.ts extension/src/ui/components/DocumentDetailModal.test.tsx extension/src/ui/components/DiagnosticsView.test.tsx
npm --prefix config run build
```

The actual Vitest run used a temporary wrapper of config/vite.config.ts with one worker and a worktree-local cache, keeping the shared node_modules cache untouched. That wrapper changes no tests or runtime configuration.

## Implementation scope

All ten supplied recommendations/gaps have source changes and focused verification. Changes deliberately preserve the sole database owner, full source documents and existing managed launcher. Additional root-bundle atomicity and maintenance-error visibility repairs follow directly from correctness/honesty requirements. This review is not a claim that the whole project's historical acceptance matrix has passed.

## Installed tests and gates still to pass

These are NOTRUN for this branch:

1. Actual Brave extension native cold-start and scheduled automatic cold-start.
2. Kill/restart the installed extension worker and Core mid-run; verify identical run ID, cursor, counts, pending delivery acknowledgement and no verified-prefix replay. Include browser restart, manual Pause and debugger notice dismissal.
3. True IndexedDB permanent rejection, browser restart persistence, manual repair/retry, and transient outage recovery.
4. Real archived article typography and standalone backup failure visibility in installed Diagnostics.
5. Automatic daily backup over a real logon/day boundary, concurrent installed ingestion/MCP, failure/retry and retained-copy verification.
6. Existing whole-project release gates remain tracked in docs/RELEASE-GATES.md; none is silently closed by these unit tests.

No installed extension was replaced and no production Core/archive was restarted or modified. The active checkout had unrelated changes, so this branch must be integrated deliberately before those installed checks. The migrated production checkout is C:\Users\mohit\OneDrive\Documents\Tweet Intelligence; the former Gemini CLI path is not the active checkout.
