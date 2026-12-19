# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **HEAD:** `351c87a160d305bfa550549cd145fc66e29d72b3` (`SOURCE_SHA_112`; `BIN_SHA` `275a4473a22a5269a90c0f8befecba8f6da993c0` unchanged - no Go changes)
- **Mega-Wave 112:** Brave CDP cookie self-heal now prefers an existing page target (`Network.getAllCookies`, `/json/version` fallback), `config/vitest.config.ts` pins the Vitest root, Enrich task re-run healthy.
- **Auditors (`D-137`):** each auditor gets its own dedicated T3 Code thread on `SubQ Savant 1.4` (`max`), empirical verification only.

## Verified (Mega-Wave 112)
- Suites: Go **9/9** PASS (`go vet` 0) - Vitest **40/40** files (**320/320**) via both `npm test` and plain `npx vitest run` - Python **47/47 OK**.
- Bridge `\TweetIntelBridge` Running (PID `7156`), `HWND=0`, WS `7.55 MiB`, `/health` `200` in `96 ms`; 8/8 `\TweetIntel*` tasks `Hidden=True`; `\TweetIntelEnrichIncomplete` re-run `LastTaskResult=0` (was `4294967295`).
- Brave CDP `6726`: `brave_cdp_6726_reachable=True`, `cookies_found=False` - no X secrets were refreshed and no new workflow run was dispatched.
- X cloud collector run `50537049646`: conclusion `success`, but `0` new records, so `891` existing records were preserved; `origin/cloud-x-feed:feed.json` remains `collector_status=degraded_partial`, `handles_polled=33`, `records_total=808`, no `provider`.
- DB live: bookmarks `24` (`16` with Vision), videos `907` (`828` described), transcripts `842`, `tweet_media` `1,282`, LinkedIn `50` posts / `30` media.

## Open loops
- Brave CDP returned no X cookies, so `X_AUTH_TOKEN`/`X_CT0` could not be refreshed and the collector stays degraded.
- `/v1/status` reports `accounts.is_matched=false`.
- Cold-start/reboot and packaging e2e gates remain `NOTRUN`.

## Next steps
- Audit Loop 40 (empirical T3 `SubQ Savant 1.4` `max` per `D-137`) at Mega-Wave 112 `DOCS_SHA`.
