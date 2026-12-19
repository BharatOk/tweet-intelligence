# Neon Independent Adversarial Self-Audit — Mega-Wave 97 (`D-124` / `D-127`)

- **Date:** 2026-12-19 | **Locked Code/Binary SHA:** `e466c37b00fccf8cd1e7d3d533462c71ab7c329e` (source `2a8662187510404dc16740b32cbc5ad3e593eb7e`, `vcs.modified=false`)
- **Core Question (`D-124`):** *"Are there any remaining gaps that would disappoint Bharat when using Tweet Intelligence?"*

## Empirical Verification Ledger (Mega-Wave 97A Live Proofs)
- **Suites:** `go vet ./...` (0 warnings) · `go test -count=1 ./...` (**9/9 PASS**) · `config/ npm test` (**71/71 files, 804/804 tests PASS**) · `config/ npm run build` (exit 0).
- **Binary Provenance (`D-125`):** `bin/ti-core.exe`, `bin/ti-mcp.exe`, `bin/ti-bridge.exe` all `vcs.revision=2a866218`, `vcs.modified=false`, `0` `net/http`, `0` `crypto/*`, PE `.data < 1 MiB`.
- **RAM Discipline (`D-125` / `D-110`):**
  - 3× 36-call `bin/ti-mcp.exe` stdio runs: **Run 1** `20.90 MiB` WS / `23.61 MiB` PF · **Run 2** `20.54 MiB` WS / `22.65 MiB` PF · **Run 3** `20.57 MiB` WS / `22.74 MiB` PF (**3/3 `< 24.0 MiB` PASS**).
  - `ti-core.exe drain-llm -limit 100`: PeakWS **`17.48 MiB`** / PeakPriv `19.70 MiB` (**`< 50 MiB` PASS**).
  - `ti-bridge.exe`: `Running`, `HWND=0`, WS **`7.57 MiB`** (**`< 10 MiB` PASS**).
- **Streamable HTTP MCP (`D-122`) & Security:**
  - `POST :3011/mcp`: `pull(linkedin:7536414419652694016, include_images=true)` -> **`imgs=2`**; `narrow(linkedin:...)` -> hydrated author/date/text; `expert_dossier` (`Eric Nowoslawski` & `outboundphd`) -> **`has_X=True, has_YT=True, has_LI=True`**; `search(queries=["cold email deliverability"], offset=0 vs 8)` -> **`overlap=0`**.
  - `GET :3010/v1/diagnostics` vs `/v1/status` `ledger_stale`: **`819 == 819`**.
  - `OPTIONS :3011/mcp` disallowed origin -> **`403`**; `:3010` `chrome-extension://` -> **`403`**; `:3010` `CF-Connecting-IP`/`X-Forwarded-For` -> **`403`**.
  - Windows clients migrated: T3 Code (`http://127.0.0.1:3011/mcp`, `Bearer ${MCP_BRIDGE_TOKEN}`), OpenCode (`mcp.tweet-intelligence` remote `:3011/mcp`, `{env:MCP_BRIDGE_TOKEN}`), Antigravity (`serverUrl: http://127.0.0.1:3011/mcp`).
- **Live Ops & Data Hygiene:** `reconcile-db -dry-run` = **`total_changes: 0`**; `data/task-logs/enrich.log` = clean ASCII UTF-8 (`0` non-ASCII, `0` `U+FFFD`); `\TweetIntelLLMDrain` has `--log llm_drain.log`; Chrome NativeMessaging key removed; verified backup includes `linkedin_posts: 50`, `linkedin_media: 30`.

## Honest Remaining Risks (Pre-Loop 25)
1. **Area A (External Upstream X 403):** Cloud X collector `degraded_partial` is caused by upstream X/FxEmbed 403 throttling on 32/33 handles (outside local Go code, though `sources.x.errors` now surfaces it honestly and `cancel-in-progress: true` stops overlapping CI runs).
2. **Area E/F (OpenCode CLI `opencode mcp list`):** OpenCode CLI reports `No MCP servers configured` despite valid `opencode.jsonc` schema (`mcp.tweet-intelligence` remote); verify whether OpenCode v2.5.1 uses a different config path or CLI flag.
3. **Area D/C (8 YouTube `>=13m` videos in `extra_vecs` vs `chunk_meta`):** All 8 are semantically searchable via `extra_vecs` (`backfill-vectors -dry-run = 0/0/0/0`), though `chunk_meta` only holds pre-rebuild IVF rows.

- **Neon Self-Audit Pre-Loop 25 Estimate:** Code & runtime gaps from Loop 24 are closed across B, C, E, F, G, H, I, J, X-BM; ready for **Audit Loop 25** (`Gemini 4 Helium` `xhigh`).
