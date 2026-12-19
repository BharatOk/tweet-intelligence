# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **BIN_SHA:** `44513d6e73ba8d500acb948cb5a4cae869445c43`
- **SOURCE_SHA:** `05dfd7c738411cf9c7000a8990c1ecc9b28c219e`
- **Mega-Wave 106:** Closed Audit Loop 33 P1/P2/P3 gaps across 17 files (detail: `context/AUDIT_LOOP_LOG.md`): `reapStaleScheduledXRuns` schema, `runs.go` `409 RUN_ALREADY_TERMINAL` + dedup + article FTS, bridge chunked-copy deadlines + `2xx` health, loopback proxy-header rejection, disk hysteresis, `/v1/errors` server-side filters, LinkedIn `D-060` (deadlock-free), `ResearchBookmarkedE` FTS5/UTF-8, `D-114` OCR removal, media/LinkedIn fixes, Python collector budgets and auth rotation.
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 106)
- Suites: Go **9/9** PASS (`go vet` 0, all `TestWave106*`) - Vitest **40/40** files (**318/318**, via `config/`) + build exit 0 - Python **32/32** OK.
- Binaries (`05dfd7c7`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `720,000 B`; `ti-bridge` `381,768 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `5228`), `HWND=0`, WS `7.66 MiB` (`< 10 MiB`), `/health` `200` in `42 ms`, wake `200` in `622 ms` (`wake_ms=537`); 8/8 `\TweetIntel*` tasks `Hidden=True`.
- `D-122` MCP clients (**5/5 wired**): Claude, Gemini, OpenCode, T3 Code, Cursor all on `http://127.0.0.1:3011/mcp`.
- Live probes: `whats_new(bookmarked_only:false)` `0` 80-char leaks + `4` `[LinkedIn post, N words]`; `whats_new(bookmarked_only:true)` `0` leaks; `search(bookmarked_only:true)` `0` leaks; `research(bookmarked_only:true)` `1` residual verbatim leak; `backup` exit `0` in **5,952 ms** (`verified=true`, **19 tables**); `ti-mcp` 3x36 RAM Peak WS `13.20-13.30 MiB`, Private `16.82-17.06 MiB` (`< 24 MiB`).

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- `research` manifest still emits one verbatim post sentence (`D-060` residual).
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN` (user-gated on live laptop).

## Next steps
- Run **Audit Loop 34** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 106 `DOCS_SHA`.
- Refresh X cookies when Bharat supplies a signed-in session, then re-verify cloud collector `200`.
