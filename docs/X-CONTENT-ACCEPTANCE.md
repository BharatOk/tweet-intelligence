# X collector completion evidence

Scope: finish X independently before other subsystems, then integrated acceptance. No complete declaration until every required case has live evidence. Fixture/source/build results are separate.

## Required volume and observation

- At least **200 unique timeline items in one real acceptance run**, not seven records, thread members, retries, or updates counted as unique timeline items.
- Last-saved overlap bypass remains enabled during repeated traversal tests. Max-post setting is currently220. Restore and verify intended overlap stopping before release.
- Observe actual source tabs every few seconds, with timestamp/URL/DOM or screenshots. Record gaps/errors honestly; source capture, worker acknowledgment, Core run, committed parent/member text and metadata must reconcile.
- Identify live Show more/prose ellipsis, Show this thread, canonical articles and other blockers actually encountered. Missing live types are NOTRUN, not proof.

## Capture features / failure cases still requiring completion

| Case | Current evidence | State |
|---|---|---|
| Notifications → exact followed Posts timeline; no Home fallback | Earlier live routing; fixtures | PARTIAL |
| Saved account binding; wrong account/session expires mid-run | Source guards/fixtures, signed-in positive | PARTIAL |
| Every new post gets canonical detail check including ordinary text | Source changed; live pending | NOTRUN |
| Show more grows exact same post, survives replaced DOM node; canonical full text | Two real expanded thread roots; broader cases pending | PARTIAL |
| Ellipsis: decorative link label vs natural prose vs truncation | Live link decoration; fixture natural canonical ellipsis | PARTIAL |
| All parent-owned Show this thread links, excluding nested quote controls | Source exact status-link binding; live two threads | PARTIAL |
| Full authored sequence/order, direct member text, replies separated | Real3-member and2-member payloads; broad/long/deleted/branched cases pending | PARTIAL |
| Source end proof, lazy loading, virtualization, reordered/recycled nodes | Settled bottoms and neighbor-order regression; broad run pending | PARTIAL |
| Canonical article identity/full body/lazy blocks/oversize staging | Existing preview path insufficient; no live full article proof | FAIL |
| Quote/repost/link/media/poll representation and unknown source dates | Dates/URLs scoped evidence; remaining metadata concerns open | PARTIAL |
| Unicode/newlines/RTL survive capture/message/storage/readback | Fixtures and root newlines; broader live proof pending | PARTIAL |

## Runtime and delivery gates still requiring live evidence

| Gate / failure mode | Current evidence | State |
|---|---|---|
| ≥200 unique timeline items; useful source breadth | No qualifying run yet | NOTRUN |
| First-second visible run ID/stage and ongoing real progress | Run ID exists; item flushing source changed | PARTIAL |
| No indefinite stall; bounded actionable failure and durable run outcome | Detail timers/Core upper deadline exist; early/no-progress proof pending | PARTIAL |
| Stop during preflight/traversal/thread/member verification/save; no later click/save | Historical no-ack Stop; active handshake needs retest | PARTIAL |
| Navigation cleanup: only owned detail tabs close; original timeline/scroll survives; user focus respected | Two thread scopes survive; intervention cases pending | PARTIAL |
| Save each capture durably before next work; queued ≠ committed | Source fixed with unit evidence, matched live build pending | PARTIAL |
| Atomic authors/content/counts; rollback on poisoned record | Injected second-record failure rollback PASS | PARTIAL |
| Retry receipt prevents timeout/replay recount; new vs updated truthful | Unit PASS; old live run falsely49processed for7records | FAIL |
| Core/DB/offline/outbox errors visible; no lost full text, capacity pause, eventual replay | Prior payload retained/replayed; corrected live semantics pending | PARTIAL |
| Health/progress remain responsive while saving | Unit PASS; earlier live timeouts | PARTIAL |
| Challenge/rate/sensitive/login/deleted/unavailable/changed-markup paths | Source/fixture guards; real exception coverage pending | PARTIAL |
| Prohibited Like/Repost/Reply/Follow/Bookmark/Send never touched | Safety fixtures; sustained live observation pending | PARTIAL |
| Restore and live-test last-saved overlap behavior before release | Testing bypass intentionally still enabled | NOTRUN |

Raw source and readback packets: `docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl`. Failures/hypotheses: `ObservedFailures.md`. Scope success on two easy threads does not close these gates.
