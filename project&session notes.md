# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **BIN_SHA:** `4c4730d67df3f0b4bf3c47d4cbc163ee36cc7e54` (`HEAD` is the latest living-docs commit on top of `BIN_SHA`)
- **SOURCE_SHA:** `9b02b9d7bcf8b4eeec520ebea3ba4808b1b1a30e`
- **Mega-Wave 105:** Closed Loop 32 P1/P2 code gaps across 15 files (D-060 `whats_new(bookmarked_only=true)`, `ResearchBookmarked` strict `maxTok`, `handleChannelVideos` `limit=500`, `youtube/sync.go` `att < 15` SQL cap, `linkedin.go` transient-error retry + FTS reconciliation + `vision_queued` alignment, `runs.go` D-022 status guards + FTS refresh + scoped resolve, `ti-bridge` body deadline / 5xx `unhealthy` / orphan kill / log cap, `backup.go` 19-table verify + `HideWindow`, `DiagnosticsView` report retention, Python collector 429/5xx fallback + 1.1 status/auth check).
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 105)
- Suites: Go **9/9** PASS (`go vet` 0, including `TestWave105WhatsNewBookmarkedD060AndBudget`) - Vitest **40/40** files (**318/318**, via `config/`) + build exit 0 - Python **32/32** OK.
- Binaries (`9b02b9d7`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `720,000 B`; `ti-bridge` `381,640 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `7188`), `HWND=0`, WS `7.6 MiB` (`< 10 MiB`), `/health` `200` in `60 ms`, wake `200` in `730 ms` (`wake_ms=632`); 8/8 `\TweetIntel*` tasks `Hidden=True`.
- `D-122` MCP clients (**5/5 wired** to `http://127.0.0.1:3011/mcp`): Claude (`~/.claude.json`), Gemini (`~/.gemini/settings.json`), OpenCode (`~/.config/opencode/opencode.jsonc`), T3 Code (`~/.t3/userdata/settings.json`), and Cursor (`~/.cursor/mcp.json`).
- Live probes: `whats_new(bookmarked_only=true)` `24 refs`, **0 verbatim leaks** (`D-060` clean); `GET /v1/channels/UCtxj6PpRTLW6WipKNHBaXOQ/videos?limit=500` returned **78/78** items; `backup` exit `0` in **6,088 ms** (`verified=true`, **19 tables** including `extra_vecs 2221`, `fts 4203`, `chunk_meta 76693`, `tweet_media_fts 696`, `settings 11`); `ti-mcp` 3x36 RAM Peak WS `13.20-13.32 MiB`, Private `16.76-17.05 MiB` (`< 24 MiB`); `/v1/diagnostics` `tweet_media 1276`, `linkedin_posts 50`, `linkedin_media 30`, `watchlist 33`, `pins 0`.
- Honest live caveat: `drain-llm --limit 5` exited `0` cleanly (`unclassified_tweets=6`, `15,752 ms`) but upstream Gemini returned transient `HTTP 503` ("high demand", `classified=0`).

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN` (user-gated on live laptop).

## Next steps
- Run **Audit Loop 33** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 105 `DOCS_SHA`.
- Refresh X cookies when Bharat supplies a signed-in session, then re-verify cloud collector `200`.
