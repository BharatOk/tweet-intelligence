# X first-failure and collector ownership checks

2026-10-09. Scope: worker dispatch/verification lifecycle. This is fixture/build evidence, not live acceptance.

## Reproduction before repair

- Focused Vitest: 5 failures / 1 pass. The failed-member variants returned ok=true/partial thread and continued requests; quoted partial case requested member202 after member201 failed.
- Duplicate Run now: first pending collector plus a second immediate collector response returned a fresh successful collection rather than coalesced ownership. The initial never-resolving mock timed out; replaced it with a bounded, explicitly completed fixture so the test tests ownership rather than hanging teardown. That fixture failed its coalesced assertion before repair.

## Repair and results

| Case | Checked failure/outcome | Result |
|---|---|---|
| Child content error | Thread201/member201 retains ARTICLE_INCOMPLETE and body-settlement message; no202 request | Fixture PASS |
| Partial body | Explicit content_state=partial; no202 request | Fixture PASS |
| Wrong identity | Existing response normalizer rejects999 as malformed; parent retains failure and requested201 | Fixture PASS |
| Wrong author | Parent retains actual @other and member201; no202 request | Fixture PASS |
| Quoted partial thread | Parent fails QUOTED_THREAD_INCOMPLETE with child/member ID; no202 request | Fixture PASS |
| Successful quoted thread | Ordered thread/tweets, member verification and root flags preserved | Fixture PASS |
| Detail cleanup | Both root/member owned detail tabs removed after failed verification | Fixture PASS |
| Duplicate Run now | One window/START dispatch; duplicate reports coalesced; Stop still cancels original and removes window once | Fixture PASS |
| Existing lifecycle protections | Wrong-window rejection, native detach failure, stalled-response Stop and capture-error persistence remain passing | Fixture PASS |

After repair: `node node_modules/vitest/vitest.mjs run --config config/vite.config.ts -t 'X run background focus integration'`: **12 passed**,177 skipped. Skipped tests were not rerun or claimed passing here.

`npm --prefix config run build`: TypeScript, both Vite builds and standalone content-script assertion **PASS**.

## Live gate

**NOTRUN/BLOCKED:** one existing-daemon browser-use inventory check returned unrelated working pages and no X/Tweet Intelligence extension target. No page was navigated, no collector launched, and the built worker has not been verified as loaded. This is a tool/context blocker, not proof the X account is logged out.

Next acceptance: use the intended signed-in installed collector on an exact failed-member case; verify immediate run halt, persisted ID/cause, no later member request, no failed record delivered as complete, owned cleanup, then duplicate/Stop behavior. The >=200 gate remains unpassed.
