# Tweet Intelligence — Project & Session Notes

Forward brief. Read alongside [`project intelligence.md`](project%20intelligence.md) (`D-001`–`D-133`), [`context/AUDIT_LOOP_PROTOCOL.md`](context/AUDIT_LOOP_PROTOCOL.md) (**MANDATORY before every audit round**, `D-126`/`D-131`–`D-133`, `v1.5`), [`context/AUDIT_LOOP_LOG.md`](context/AUDIT_LOOP_LOG.md) (`D-127` overwrite-in-place `>= 9.9/10` x 2 streak counter), [`context/NEON_SELF_AUDIT.md`](context/NEON_SELF_AUDIT.md) (overwrite-in-place latest Neon audit), [`context/LIVING_PLAN_AND_BRAINSTORM.md`](context/LIVING_PLAN_AND_BRAINSTORM.md), [`context/USER_PROMPTS_VERBATIM.md`](context/USER_PROMPTS_VERBATIM.md), [`context/RAM_AND_CPU_PLAN.md`](context/RAM_AND_CPU_PLAN.md), [`context/x-listening-initial-plan.md`](context/x-listening-initial-plan.md) (`D-121`), [`context/X_BOOKMARKS_INITIAL_PLAN.md`](context/X_BOOKMARKS_INITIAL_PLAN.md) (`D-128`), and [`context/LINKEDIN_INITIAL_PLAN.md`](context/LINKEDIN_INITIAL_PLAN.md) (`D-129`). One unified file per work area (`A`–`J`, indexed in [`CONTEXT_INDEX.md`](CONTEXT_INDEX.md)).

**Rule (D-049/D-093):** Keep this root document lean (`<= 15,000` CRLF chars), current, and goal-focused.

## Current Snapshot (2026-12-19 — Mega-Wave 96A Deployed @ `1f223522` (source `76ce4c4`) + Wave 96B Docs + `D-122` Full Client Migration -> Audit Loop 24 Ready)

- **Active Commit (`master`) & Binary Provenance:** Clean `master` @ **`1f223522cadd36f2b093b7a4c9281b9ec5a776c4`** (source **`76ce4c4`**) + Mega-Wave 96B doc push (`D-133`); all 3 binaries `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data` **`149,504 / 136,192 / 77,312 B`** (`< 1 MiB`); Bridge `State=Running`, `HWND=0`, WS **`6.83 MiB`** (`< 10`).
- **`D-122` Streamable HTTP Primary Transport (Server AND ALL Client Configs — Reinforced 2026-12-19):** Stateless `POST http://127.0.0.1:3011/mcp` (`2025-03-26`, unauth `OPTIONS /mcp -> 204` with `Mcp-Session-Id, MCP-Protocol-Version`, `GET -> 405`, `DELETE -> 200`). `MCP_BRIDGE_TOKEN` set in Windows User env; **OpenCode** (`opencode.jsonc`) and **T3 Code** (`tweet-intelligence` MCP) migrated off slow Windows `ti-mcp.exe` stdio onto `http://127.0.0.1:3011/mcp`. Stdio (`ti-mcp.exe`, 36-call Peak WS **`20.55 MiB`** / Peak Priv **`22.94 MiB`** PASS `< 24`) remains strictly a legacy fallback.
- **Strict Loopback CORS & Standalone Localhost UI (`D-130`):** `:3011` and `:3010` block prefix-bypass origins (`http://127.0.0.1.evil.example -> 403`, zero `ACAO: *`). `OnboardingWizard.tsx` completes end-to-end with `chrome` undefined (**71/71 files / 804/804 Vitest PASS**, `dist/` rebuilt cleanly).
- **Live Data & Test Baseline (Wave 96A @ `1f223522`, 0 P0s):** `reconcile-db` Pass T/U/V healed `72` rows (`50` poisoned AI, `17` empty complete, `4` FTS dupes) -> **`-dry-run=0`**; `drain-llm` healed bookmarks to **0/20** `"No text content%"`; **`backfill-vectors -dry-run = 0/0/0/0`**; `data/task-logs/enrich.log` stripped of UTF-16LE BOM + `1,526` NUL bytes -> clean UTF-8; Suites: `go vet` 0, **9/9 Go PASS**, **71/71 (804/804) Vitest PASS**.

## Locked Session Directives (`D-127`, `D-131`, `D-132`, `D-133`)

- **`D-127` Release Gate:** Continue autonomously through build -> deploy -> live-verify -> audit loops until **ALL auditors (Neon self-audit AND `Gemini 4 Helium` `xhigh`)** honestly score **`>= 9.9 / 10` TWO CONSECUTIVE ROUNDS** on EVERY SINGLE work area (`A`, `X-BM`, `B`–`J`).
- **`D-131` Gap-Only Third-Party Audits:** Third-party auditors report ONLY gaps, severity (`P0`–`P3`), empirical proof, and honest scores — never ask them for fix suggestions.
- **`D-132` Auditor Routing:** `Gemini 4 Helium` (`antigravity/gemini-helium`, `xhigh`) on all 3 audit threads; temporary fallback `SubQ Savant 1.4` (`max`) ONLY when Helium 5h quota runs out. Never revert to `Hydrogen`.
- **`D-133` GitHub MCP Push-First:** Neon pushes all doc/source edits via GitHub MCP (`push_files`); `TI Glm` strictly for Windows-only builds/restarts/local DB.

## Active Loop 23 -> Loop 24 Tracker (`0/11` Certified)

- **Loop 23 Scorecard (`Gemini 4 Helium` `xhigh` @ `89d01fd3`, 0 P0s):** A `6.8` (`8.2`) · X-BM `7.6` (`8.0`) · B `9.0` · C `8.7` · D `9.1` · E `8.4` (`5 P1` -> **ALL 5 CLOSED in W96A**) · F `9.1` · G `6.4` (**CLOSED in W96B**) · H `9.3` · I `9.0` · J `9.3`.
- **Known Open Item for Wave 97:** `pull(refs=["linkedin:7536414419652694016"], include_images=true)` returned `0` image blocks despite `linkedin_media` rows; plus `35` remaining non-bookmark tweets from transient 503 during `drain-llm`.
