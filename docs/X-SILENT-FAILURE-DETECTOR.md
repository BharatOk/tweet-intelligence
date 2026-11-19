# X Silent-Failure Detector (additive to soak)

## Goal
Detect tweet cards traversed by the collector that carried an expansion affordance
(show more / show this thread / article) but were scrolled past WITHOUT a
corresponding expand/detail navigation and WITHOUT a complete capture.

## Design (passive side observer via CDP eval, no extension rebuild)
- Inject into the OWNED X tab only, via browser-use `eval` (separate from content script).
- MutationObserver + scroll listener.
- For each tweet node entering the traversed region:
  - extract canonical status id from status-link href (status/(\d+)).
  - detect affordances by visible text/structure:
    (a) "Show more" button -> affordance_type=show_more
    (b) "Show this thread" anchor -> affordance_type=show_thread
    (c) article indicators: /i/article/ href OR article card (Read/title) -> affordance_type=article
  - record ledger entry {id, affordance_type, scrollY, ts} keyed by id.
- Cross-check ledger against:
  - captured ids from /v1/x/batches and GET /v1/tweets/{id}
  - completeness marker (a preview row is NOT complete)
- Exclude ids already in durable seen set (dedup skips are legitimate).
- silent_failure_candidate if affordance-bearing id encountered but not fully captured.
- Append to docs/X-SOAK-JOURNAL.jsonl: {ts,event:'silent_failure_candidate',run_id,id,affordance_type,evidence}.
- If genuinely NEW missed content -> PAUSE via fix handshake + report; if dedup/complete -> log & continue.

## Self-test (to prove determinism)
1. Deliberately scroll past one known show-more/thread/article WITHOUT expanding; confirm flagged.
2. Properly expand one; confirm NOT flagged.
Record both outcomes as evidence.

## Status
LIVE in the owned X tab (x.com/notifications) since 2026-11-19T02:05Z. Installed via CDP
eval in the soak's owned tab; MutationObserver + scroll listener; canonical status id from
status-link href; affordance detection for show_more / show_thread / article; ledger keyed
by id and cross-checked against /v1/x/checkpoints + GET /v1/tweets/{id} completeness; durable
seen/dedup ids excluded. Self-test PASS 02:10Z (synthetic affordance-bearing card flagged;
synthetic plain card not flagged); synthetic nodes removed and verified clean 02:20Z. Detector
has reported `live, 0 candidates` on every soak cycle through 2026-11-19T10:06Z
(run_20261119_100539_80777c). Evidence: `docs/X-SOAK-JOURNAL.jsonl` events
`detector_installed` / `detector_selftest` / `selftest_cleanup` and each `cycle_finished`.
No genuine missed-content candidate to date; the soak continues toward its D-067 DONE
conditions. Never run concurrently outside the owned tab; never feed synthetic DOM as
candidate evidence (fault injection is a self-test, not a capture observation).
