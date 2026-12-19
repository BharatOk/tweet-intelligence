# Project & Session Notes

## Standing instructions
- Preserve detail over compression; keep this file and `project intelligence.md` current; never print raw secrets; evidence-only reports; no visible shell windows; never kill/restart Brave.
- Repo: `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence` (`BharatOk/tweet-intelligence`, `master`).

## Current state (`D-119` / `D-133`)
- **HEAD:** `d0109a14a8890a9f4015a861357b49a3b530db59` (`BIN_SHA_107B`; `SOURCE_SHA_107B` `765074ea4b995d1a2d354357b958d261bbbebadc`)
- **Mega-Wave 107b:** `Narrow` fallback emits `desc [metadata]:` / `desc [AI-summary]:` only - **zero** `desc [verbatim]:` (live probe `0`). Mega-Wave 107 closed Audit Loop 34 P1/P2/P3 gaps across Areas A-J.
- **Auditors (`D-136`):** 3 Gemini Tasks web threads with `Neon` selected; full fallback T3 `SubQ Savant 1.4` (`max`).

## Verified (Mega-Wave 107b)
- Suites: Go **9/9** PASS (`go vet` 0, including `TestWave107NarrowNoVerbatimMarker`) - Vitest **40/40** files (**318/318**) + build exit 0 - Python **35/35** OK.
- Binaries (`765074ea`, `vcs.modified=false`): `ti-mcp` `0 net/http`, `0 crypto/*`, `.data` `705,152 B` virtual / `136,192 B` raw; `ti-core` `720,000 B`; `ti-bridge` `381,768 B` (all `< 1 MiB`).
- Bridge `\TweetIntelBridge` Running (PID `7096`), `HWND=0`, WS `7.68 MiB` (`< 10 MiB`), `/health` `200` in `50 ms`, wake `200` in `573 ms` (`wake_ms=558`); 8/8 `\TweetIntel*` tasks `Hidden=True`; 5/5 `D-122` clients wired to `http://127.0.0.1:3011/mcp`.
- `research` is an evidence-pack tool returning excerpts (not a manifest); all manifest surfaces (`search`, `whats_new`, `narrow`) have **0** `D-060` verbatim leaks.

## Open loops
- Upstream X cloud collector `HTTP 403` (`degraded_all_failed`) - `X_AUTH_TOKEN`/`X_CT0` are `v20` app-bound-encrypted in Brave/Chrome/Edge; refresh requires a signed-in browser session from Bharat.
- Cold-start/reboot, packaging clean-install e2e, and live mid-write/>25-record interruption gates remain `NOTRUN` (user-gated on live laptop).

## Next steps
- Run **Audit Loop 35** via **3 Gemini Tasks `Neon` threads** (`D-135` lean context, `D-131` gap-only) at Mega-Wave 107b `DOCS_SHA`.
- Refresh X cookies when Bharat supplies a signed-in session, then re-verify cloud collector `200`.
