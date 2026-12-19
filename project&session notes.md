# Tweet Intelligence — Project & Session Notes (2026-12-19)

- **Repo & Locked SHA (`D-119`):** `BharatOk/tweet-intelligence` (`master`) · Clean Binaries `e466c37b00fccf8cd1e7d3d533462c71ab7c329e` (Source `2a8662187510404dc16740b32cbc5ad3e593eb7e`, `vcs.modified=false`) · Rolling data-only orphan branch `cloud-x-feed`.
- **Permanent Release Gate (`D-127`):** Continue autonomously until **ALL 11 work areas (`A`, `X-BM`, `B`, `C`, `D`, `E`, `F`, `G`, `H`, `I`, `J`) honestly score `>= 9.9 / 10` TWO CONSECUTIVE ROUNDS** with BOTH Neon and third-party `Gemini 4 Helium` (`xhigh`) auditors.

## Active Directives (2026-12-19)
- **`D-122` (Streamable HTTP Primary Transport — Server & ALL Windows Clients):** Stateless Streamable HTTP `POST http://127.0.0.1:3011/mcp` (`2025-03-26`, `GET -> 405`, `DELETE -> 200`, `OPTIONS -> 204` on allowed loopback origins / `403` on disallowed origins). Migrated T3 Code (`Bearer ${MCP_BRIDGE_TOKEN}`), OpenCode (`mcp.tweet-intelligence` remote `:3011/mcp`, `{env:MCP_BRIDGE_TOKEN}`), and Antigravity (`serverUrl: http://127.0.0.1:3011/mcp`). `ti-mcp.exe` stdio is strictly legacy fallback.
- **`D-130` (Standalone Localhost Dashboard):** Browser extension & native messaging host permanently retired; React Dashboard served directly at `http://127.0.0.1:3011/` (0 `ti-core.exe` wake on static load); `scripts/package.ps1` updated; Chrome NativeMessaging registry key removed.
- **`D-131` / `D-132` / `D-133`:** Gap-only third-party audits (no fix suggestions from auditors); `Gemini 4 Helium` (`antigravity/gemini-helium`, `xhigh`) primary auditor (fallback `SubQ Savant 1.4` `max` only on 5h quota exhaustion; NEVER use Helium for mechanical tasks); GitHub MCP `push_files` first for all doc/source edits (`TI Glm` strictly Windows-only).

## Mega-Wave 97A/97B Verified Results (`e466c37b`, 2026-12-19)
- **Build & Suites:** `go vet` 0 warnings · **Go 9/9 PASS** · **Vitest 71/71 files (804/804 tests) PASS** · `npm run build` exit 0 · Clean binaries `vcs.revision=2a866218`, `vcs.modified=false`, `0 net/http`, `0 crypto/*`, PE `.data < 1 MiB`.
- **RAM & Ops (`D-125` / `D-110` / `D-123`):**
  - 3× 36-call `ti-mcp.exe` stdio: Run 1 `20.90 / 23.61 MiB`, Run 2 `20.54 / 22.65 MiB`, Run 3 `20.57 / 22.74 MiB` (**3/3 `< 24.0 MiB` PASS**).
  - `ti-core.exe drain-llm -limit 100`: PeakWS **`17.48 MiB`** / PeakPriv `19.70 MiB` (`< 50 MiB` PASS; classified `32`, kept `32`).
  - `ti-bridge.exe`: `Running`, `HWND=0`, WS **`7.57 MiB`** (`< 10 MiB` PASS).
  - Wave 98A (`6a591600` -> `5bc8181f`): `9/9` Go, `71/71` (`804/804`) Vitest, `opencode mcp list` connected, spotless `dist/`, headless `:3011/` render `0` console errors; 3x 36-call stdio RAM `20.85/23.32`, `20.96/23.51`, `20.84/23.50 MiB` (all `< 24`); Bridge WS `8.28 MiB` `HWND=0`; `linkedin_media_fts` `30` rows + `linkedin_media.error` column; `sources.x.errors` non-empty (`10`); proxy headers `403` `8/8`; `reconcile-db -dry-run` = **`total_changes: 0`**; backup verified (`linkedin_posts: 50`, `linkedin_media: 30`).
- **Live MCP & HTTP Security Proofs:**
  - `pull(refs=["linkedin:7536414419652694016"], include_images=true)` -> **`imgs=2`**; `narrow(linkedin:...)` -> hydrated author/date/text; `expert_dossier` (`Eric Nowoslawski` & `outboundphd`) -> **`has_X=True, has_YT=True, has_LI=True`**; `search(queries=["cold email deliverability"], offset=0 vs 8)` -> **`overlap=0`**.
  - `/v1/diagnostics` vs `/v1/status` `ledger_stale`: **`819 == 819`**; `sources.x.errors` populated on degraded cloud runs.
  - Strict CORS/proxy hardening: `OPTIONS :3011/mcp` disallowed origin -> **`403`**; `:3010` `chrome-extension://` -> **`403`**; `:3010` `CF-Connecting-IP`/`X-Forwarded-For` -> **`403`**.
  - `OnboardingWizard.tsx`: removed standalone `"Open X for setup"`, added `onClose()` on `#/channels`, fixed `getChannels` raw-array test stub.
- **Living Docs (`Mega-Wave 97B`):** Updated ALL 17 living docs (root docs, `AUDIT_LOOP_*`, `NEON_SELF_AUDIT`, both plans, and all 10 `work areas/A..J`) -> **Audit Loop 25 Ready**.
