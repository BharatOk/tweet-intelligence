# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current lock (`D-119`)
- **BIN_SHA:** `0a89faeef841ac6be082a3bbdf8954de5c3d3255` (`HEAD` is the latest living-docs commit on top of `BIN_SHA`)
- **SOURCE_SHA:** `48afb68e20d6ef2aea0ee42015acddda16298fa5`
- Wave 99A (`48afb68e -> 0a89faee`) deployed; Wave 99B zero-drift docs sync. `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`.
- **Audit Loop 27 scores:** Area E `9.9/10` (`1/2`), F `9.5`, H `9.5`, C `9.4`, X-BM `9.4`, I `9.4`, J `9.4`, D `9.2`, G `8.8`, B `8.8`, A `6.8` -> **Audit Loop 28 Ready** (`D-127` gate `>= 9.9/10` x 2 consecutive).

## Mega-Wave 99A Verified Results (2026-12-19)
- **Suites:** `go vet` 0 warnings - Go **9/9** PASS - Vitest **71/71** files (**804/804** tests) - `npm run build` exit 0 - `dist/` = `app.html` + `assets/` only (0 retired extension files, inline SVG favicon).
- **Standalone chrome.\* cleanup:** `dist/assets/*.js` `chrome.runtime 18 -> 17`, `chrome.tabs 6 -> 2`, `chrome. 42 -> 37`.
- **RAM (3x 36-call `ti-mcp.exe` stdio, Peak WS / Peak PF):** `20.93 / 23.42 MiB` - `20.59 / 23.28 MiB` - `20.63 / 23.66 MiB` - **3/3 < 24.0 MiB PASS**.
- **Bridge:** `\TweetIntelBridge` Running, `HWND=0`, WS **4.77 MiB** (< 10).
- **`D-122` clients:** `opencode.ps1 mcp list` -> `✓ tweet-intelligence connected` from both repo root and `%USERPROFILE%`; `.claude.json` (`mcpServers.tweet-intelligence`, Bearer) and `~/.gemini/settings.json` registered; T3 `settings.json` `"sensitive": true`. Antigravity `mcp_config.json` does not exist on this machine.
- **Task logs:** `cloud_trigger.log` 64 B clean UTF-8 (`non_ascii=0, nulls=0, bom=False`); `daily_backup.log` 2,511 B clean UTF-8; `\TweetIntelCloudTrigger` & `\TweetIntelDailyBackup` `LastTaskResult=0`.
- **Restore rehearsal (7/7 exact):** tweets `3251`, videos `903`, transcripts `842`, articles `90`, linkedin_posts `50`, linkedin_media `30`, linkedin_media_fts `30` (`PRAGMA quick_check = ok`).
- **Live probes:** `sources.x.last_complete_at = 2026-12-18T21:02:49Z` (last successful `cloud_sync`, not the degraded run); `x_state == sources.x.status` (`degraded_partial`); `sources.x.errors` 10 items; `OPTIONS /mcp` `Vary: Origin` on `:3010` and `:3011` with and without `Origin`; headless `:3011/` render 0 console errors, 0 404s.

## Open loops
- Upstream X `HTTP 403` (`degraded_partial` / `degraded_all_failed`) - expired `X_AUTH_TOKEN`/`X_CT0` vs rate limit.
- `\TweetIntelBridge` & `\TweetIntelEnrichIncomplete` need an Administrator shell to re-register.
- 2 pre-existing unrelated pytest failures.

## Next steps
- Audit Loop 27 -> close remaining P1/P2 gaps (highest: Area A X 403, Area G doc drift).
- Re-run `install-all-tasks.ps1` from an elevated shell when available.
