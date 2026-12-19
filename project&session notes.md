# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **Source SHA:** `46863d63005faba2e57db0707065637cc90ae370` (`SOURCE_SHA_114`)
- **Bin SHA:** `146c5eab7dc124593f74e8e9a0ed4341cd7e828e` (`BIN_SHA_114`, rebuilt from `46863d6`)
- **Mega-Wave 114:** bind-first `ti-core serve` (cold MCP `initialize` `422 ms`, `/health` max `59 ms`), same-origin dashboard API (`8/8` routes, `0` console errors twice), watchlist `34/34`, Vitest `41/41` (`323/323`), Python `49/49`, Go `9/9`.
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), empirical verification only.

## Verified (Mega-Wave 112b/113)
- Cloud feed (forced fetch of `cloud-x-feed`): `generated_at 2026-12-19T21:08:02Z`, `provider=apify:hyperbach~x-tweet-scraper`, `collector_status=ok`, `handles_polled=34`, `records_total=893`; stale tracking ref had shown `808`/`degraded_partial`.
- `bin\ti-core.exe sync-cloud -data-dir data`: exit `0`, `76.8 s`, `fetched=893`, `collector_status=ok`, `bookmarks_updated=24`, `linkedin_posts_saved=50`, `articles_skipped=19`.
- `/v1/status` (`:3011`): `sources.x.status=idle`, `x_state=idle`, `x_total=3285` then `3369` after the next cloud sync, `last_run=2026-12-19T21:34:49Z`; DB watchlist `34` (cloud polled `34`, 1:1).
- Port `41937` from the brief is **not listening**; the live Core was queried through the bridge on `:3011`.
- Brave CDP `6726`: TCP reachable, but `GET /json/list` returns an HTTP error (no page targets), so `Network.getAllCookies` could not be exercised; `cookies_found=False` via the `/json/version` fallback.
- Vitest: `npm test` `41/41` (`323/323`) and plain `npx vitest run` `41/41` (`323/323`); Go `9/9`; Python `49/49`.

## Open loops
- `X_AUTH_TOKEN`/`X_CT0` still cannot be refreshed from Brave CDP; `sources.x.status` is `idle` but the cloud collector's next run depends on the secrets.
- Brave CDP `6726` has no page targets, so X cookie refresh still depends on a working CDP profile.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN`.

## Next steps
- Audit Loop 42 (empirical T3 `SubQ Savant 1.4` `max` per `D-137`) at Mega-Wave 114 `DOCS_SHA`.
