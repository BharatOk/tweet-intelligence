# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **HEAD:** `1ed0cd0ca84fbcf38d430f96446c6758d8a5e03b` (`BIN_SHA_108`; `SOURCE_SHA_108` `4c17c153884261417eac7a7712730201c7285fcc`)
- **Mega-Wave 108:** closed all 11 Loop 35 P1-P3 code, UI, and collector gaps (`runs.go`, `server.go`, MCP media/manifest guards, `research.go`, Channels/Diagnostics UI, LinkedIn/X cloud/bookmarks collectors, Python tests).
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 108)
- Suites: Go **9/9** PASS (`go vet` 0) - Vitest **40/40** files (**318/318**) + build exit 0 - Python **36/36** OK.
- Binaries (`4c17c153`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `720,000 B`; `ti-bridge` `381,768 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `3872`), `HWND=0`, WS `7.65 MiB`, `/health` `200` in `111 ms`, wake `200` in `605 ms` (`wake_ms=588`); 8/8 `\TweetIntel*` tasks `Hidden=True`; 5/5 `D-122` clients wired.
- Probes: `whats_new` both modes `0` leaks; `search(bookmarked_only)` `0` leaks; `kind="youtube"` rejected both with queries and empty queries; `narrow` `desc [verbatim]:` `0`; `backup` `5,608 ms` / `verified=true` / `19` tables; `ti-mcp` 3x36 RAM WS `13.23-13.37 MiB`, Private `16.82-17.03 MiB`.
- `research` is an evidence-pack tool returning excerpts (not a manifest); all manifest surfaces (`search`, `whats_new`, `narrow`) have **0** `D-060` verbatim leaks.

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- `/v1/status` reports `accounts.is_matched=false` (detected vs expected X handle differ).
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN`.

## Next steps
- Run **Audit Loop 36** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 108 `DOCS_SHA`.
