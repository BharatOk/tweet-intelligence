# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119`)
- **BIN_SHA:** `0a89faeef841ac6be082a3bbdf8954de5c3d3255` (`HEAD` is the latest living-docs commit on top of `BIN_SHA`)
- **SOURCE_SHA:** `48afb68e20d6ef2aea0ee42015acddda16298fa5`
- Wave 101A (`89aedad1`, `D-134` purge) + Wave 101B (`D-134`/`D-135`/`D-136` docs). `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`.
- Auditors (`D-136`): 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Wave 101A)
- Suites: Go **9/9** PASS (`go vet` 0) - Vitest standalone dashboard **40/40** files (**318/318**) - Python **32/32**; `dist/` = `app.html` + `assets/` only.
- Bridge `\TweetIntelBridge` Running, `HWND=0`, WS `~4-6 MiB` (`< 10 MiB`); 8/8 `\TweetIntel*` tasks execute `ti-bridge.exe` (0 direct `powershell.exe`).
- `D-122` clients: `opencode mcp list` -> `✓ tweet-intelligence connected`; `.claude.json` and `.gemini/settings.json` registered; T3 `"sensitive": true`.
- Repo: **255** tracked files after the purge.

## Open loops
- Upstream X `HTTP 403` (`degraded_partial` / `degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` refresh needed.
- Loop 28 Area E `P2-1`: DB-backed HTTP endpoints can time out during concurrent `backfill-vectors` + `drain-llm`.
- `\TweetIntelBridge` / `\TweetIntelEnrichIncomplete` need an Administrator shell to re-register.

## Next steps
- Audit Loop 29 via **3 Gemini Tasks `Neon` threads** with lean `D-135` context (only `project intelligence.md` + assigned `work areas/*.md`).
- Refresh X cookies, then re-verify the cloud collector.
