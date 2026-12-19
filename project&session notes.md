# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **Source SHA:** `d5fcf012e2c93905f244ea794e7938846b8d1175` (`SOURCE_SHA_115`)
- **Bin SHA:** `0751605360e24e27f81b64adfaad1f8aa5ee7a05` (`BIN_SHA_115`, rebuilt from `d5fcf01`)
- **Mega-Wave 115:** stale serve-lock reclamation + bridge wake retry on premature child exit; 2 consecutive cold wakes `741 ms` / `429 ms`, stale-lock wake `417 ms`; 9 pending Vision rows drained (`pending_vision 0`, error `2718` resolved); Go `10/10`, Vitest `41/41` (`323/323`), Python `49/49`.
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
- Audit Loop 43 (empirical T3 `SubQ Savant 1.4` `max` per `D-137`) at Mega-Wave 115 `DOCS_SHA`.
