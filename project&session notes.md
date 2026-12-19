# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **BIN_SHA:** `870a3ee73b49471adf20390d7792ee6a324a9107` (`HEAD` is the latest living-docs commit on top of `BIN_SHA`)
- **SOURCE_SHA:** `af7aa300be3f6e8378f0d038b8a13ccd26c39333`
- **Mega-Wave 103:** All Loop 30 code/doc/live-verification P1/P2/P3 gaps closed (authored in VM, pushed via GitHub MCP `push_files`; `TI Glm` Windows-only pull/build/restart/verify). `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`.
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 103)
- Suites: Go **9/9** PASS (`go vet` 0, including `TestWave103ToolSchemasAndBackpressure`) - Vitest standalone dashboard **40/40** files (**318/318**) - Python **32/32** (2 subtests); `dist/` = `app.html` + `assets/` (`chrome.* = 0`).
- Headless `:3011/` UI smoke: **5/5 routes** (`/`, `#/channels`, `#/linkedin`, `#/diagnostics`, `#/errors`) **0 404s, 0 dashboard console errors**.
- Bridge `\TweetIntelBridge` Running, `HWND=0`, WS `7.64 MiB` (`< 10 MiB`), `/health` `200` in `94 ms` (`core: sleeping`; `1500ms` probe distinguishes `busy`); 8/8 `\TweetIntel*` tasks `Hidden=True` (`0` direct `powershell.exe`).
- Live `drain-llm --limit 5`: **exit 0** (`classified=3, kept=1, rejected=2`, clean HTTP failover past missing `agy_adapter.cmd`).
- Concurrent load (`backfill-vectors` + `drain-llm`): **5/5 HTTP 200** (`status` 313/225 ms, MCP `search` 1,215 ms, `pull` 17 ms, `archive_status` 394 ms, 0 timeouts).
- Backup: **10,145 ms** wall, `verified=true`, **7/7 `quick_check=ok`**; `ti-mcp` 3×36 RAM peak WS `13.16–13.23 MiB`, Private `16.86–16.94 MiB` (`< 24 MiB`).
- `D-122` clients: `opencode` connected, `.claude.json` & `.gemini/settings.json` on `http://127.0.0.1:3011/mcp`; Cursor and T3 Code have no Tweet Intelligence MCP entry configured yet.
- Repo: **259** tracked files. Live DB: `3,262` tweets, `22` bookmarks, `904` YT videos / `842` transcripts, `50` LinkedIn posts / `30` media, `1,268` X media (`1,157` downloaded), `76,693` `chunk_meta` (`94,349` `index_chunks`).

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) — `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- Cursor & T3 Code `D-122` MCP client entries not yet registered (`Claude`, `Gemini`, `OpenCode` are wired to `:3011/mcp`).
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN` (user-gated on live laptop).

## Next steps
- Run **Audit Loop 31** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 103 `DOCS_SHA`.
- Refresh X cookies when Bharat supplies a signed-in session, then re-verify cloud collector `200`.
