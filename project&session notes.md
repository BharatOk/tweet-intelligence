# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **HEAD:** `275a4473a22a5269a90c0f8befecba8f6da993c0` (`BIN_SHA_111`; `SOURCE_SHA_111` `6743b823a908f7af8f2860085bf1db6861f04bd0`)
- **Mega-Wave 111:** $0/mo Apify X watchlist cascade + budget throttle, Brave CDP cookie self-heal (`scripts/x_cookie_self_heal.py`), and Audit Loop 38 Go/TS closures (`runs.go`, `server.go`, `media.go`, `research_bookmarked.go`, `linkedin.go`, `ChannelsTab.test.tsx`).
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), empirical verification only.

## Verified (Mega-Wave 111)
- Suites: Go **9/9** PASS (`go vet` 0) - Vitest **40/40** files (**320/320**) + build exit 0 (`0` `as any` in `ChannelsTab.test.tsx`) - Python **45/45 OK**.
- Binaries (`6743b823`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `720,000 B`; `ti-bridge` `381,768 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `7156`), `HWND=0`, WS `7.55 MiB`, `/health` `200` in `96 ms`, wake `200` in `672 ms` (`wake_ms=637`); 8/8 `\TweetIntel*` tasks `Hidden=True`; 5/5 `D-122` clients wired.
- Probes: `whats_new` both modes `0` leaks; `search(bookmarked_only)` `0` leaks; `kind="youtube"` rejected with and without queries; `narrow` `desc [verbatim]:` `0`; `backup` `10,133 ms` / `verified=true` / `19` tables; `ti-mcp` 3x36 RAM WS `13.25-13.39 MiB`, Private `16.79-17.07 MiB`.
- Cloud X collector run `50537049646` (dispatch): conclusion `success`, but `0` new records, so the workflow preserved `891` existing records; `origin/cloud-x-feed:feed.json` still reads `collector_status=degraded_partial`, `handles_polled=33`, `records_total=808`, no `provider` field (nothing pushed).
- Brave CDP `6726`: `brave_cdp_6726_reachable=True`, `cookies_found=False` (no cookie values read out).

## Open loops
- Upstream X collector still returns degraded results; `X_AUTH_TOKEN`/`X_CT0` refresh needs a signed-in browser session.
- `/v1/status` reports `accounts.is_matched=false`.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN`.

## Next steps
- Audit Loop 39 (empirical T3 `SubQ Savant 1.4` `max` per `D-137`) at Mega-Wave 111 `DOCS_SHA`.
