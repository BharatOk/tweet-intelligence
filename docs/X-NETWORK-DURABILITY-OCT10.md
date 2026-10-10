# X network durability - 2026-10-10

## Cause and scope

User confirms run_be8f48's reload screen followed a brief Wi-Fi outage. No causal claim for earlier blank-shell incidents. Wall-clock timers and immediate error-screen rejection did not handle this legitimate waiting state.

## Implementation

- Offline/online page events pause online-time clocks; canonical navigation, extraction, thread/article traversal, account mounting, Show more and timeline settlement wait rather than consume their budget or establish source end.
- Retry/Refresh source controls are matched by visible text outside post cards and clicked in place once per observed outage; canonical identity and all existing completeness guards remain.
- Worker receives authenticated state only from this run's owned tabs. Extraction and run deadlines pause; Stop remains bounded. Core stores server-timed waiting intervals separately from item counters, with15s liveness renewal; its35min lost-worker guard excludes recorded outages and rejects stale waiting exemptions after90s.
- Diagnostics exposes waiting for network. Observer excludes explicitly offline pages from blank/stall classification, while online stalls remain fatal.

## Automated evidence

-100 focused content/navigation/extraction/worker checks PASS, expanded102 checks including existing Diagnostics tests PASS.
-6 focused network/worker checks PASS: repeated60s outages, exact online-time budget, in-place Retry vs post prose, navigation pause, offline Stop, resumed online timeout.
-5 temporary-database tests PASS: HTTP state/invalid data/terminal non-resurrection,110min outage resume, lost offline worker expiry and retained counters, prior watchdog tests.
-Production TypeScript/Vite/native host build PASS after fixing two test-only unknown result types and one explicit callback type.

## Live gates

Brief/repeated outage,60.05s outage, same-post durable exact440-character storage and offline Stop handshake/cleanup: scoped live PASS in run_f88a39, docs/X-NETWORK-LIVE-OCT10.json.36 offline DOM observations/30 waiting UI observations; Stop0.439s. Run callback acknowledgment inconsistency found and corrected separately; retest pending. Actual visible Retry-screen recovery, offline bootstrap and >35min actual outage remain NOTRUN. >=200 distinct roots in one observed actual run: NOTPASSED. No full completion claim.

Network fault testing uses only owned collection pages through browser-use/CDP; never changes the user's NIC or working tabs. Reference: https://chromedevtools.github.io/devtools-protocol/tot/Network/ .
