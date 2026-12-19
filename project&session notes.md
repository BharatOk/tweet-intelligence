# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **BIN_SHA:** `64493588abe174b10178c2202837725c4374438f` (`HEAD` is the latest living-docs commit on top of `BIN_SHA`)
- **SOURCE_SHA:** `e5dc0297929972b10362af02592b7502aafd16e1`
- **Mega-Wave 104:** All Loop 31 P0/P1/P2 code gaps closed across 19 files (delivered via compressed SHA-256-verified patch to `TI Glm`; clean 2-commit provenance). `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`.
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 104)
- Suites: Go **9/9** PASS (`go vet` 0, including `TestWave104ResearchBookmarkedAndD060Manifests`) - Vitest **40/40** files (**318/318**, via `config/`) + build exit 0 - Python **32/32** OK.
- Binaries (`e5dc0297`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `719,904 B`; `ti-bridge` `381,640 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `15036`), `HWND=0`, WS `7.7 MiB` (`< 10 MiB`), `/health` `200` in `85 ms` (`core:sleeping`, `bridge:ready`); 8/8 `\TweetIntel*` tasks `Hidden=True`.
- `D-122` MCP clients (**5/5 wired** to `http://127.0.0.1:3011/mcp`): Claude (`~/.claude.json`), Gemini (`~/.gemini/settings.json`), OpenCode (`~/.config/opencode/opencode.jsonc`), T3 Code (`~/.t3/userdata/settings.json`), and **Cursor** (`~/.cursor/mcp.json`, wired in Wave 104 with `${MCP_BRIDGE_TOKEN}`).
- Live probes: MCP `research(bookmarked_only=true, "cold email subject lines")` `isError=false`, `text_len=8,937`, **9 unique refs** (P0 `ResearchBookmarked` closed); `/v1/diagnostics` shows `tweet_media 1276`, `linkedin_posts 50`, `linkedin_media 30`, `watchlist 33`, `pins 0`; `backup` exit `0` in `10,061 ms` (`verified=true`, `2026-12-19T16:49:56Z`); `ti-mcp` 3x36 RAM Peak WS `13.14-13.22 MiB`, Private `16.75-16.91 MiB` (`< 24 MiB`).
- Honest live caveat: `drain-llm --limit 5` exited `0` cleanly but upstream Vision/LLM returned transient `HTTP 503` ("high demand", `classified=0`, `112,330 ms`).

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN` (user-gated on live laptop).

## Next steps
- Run **Audit Loop 32** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 104 `DOCS_SHA`.
- Refresh X cookies when Bharat supplies a signed-in session, then re-verify cloud collector `200`.
