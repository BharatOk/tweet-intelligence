# Neon Independent Adversarial Self-Audit - Mega-Wave 98A/98B (`D-124` / `D-127`)

- **Date:** 2026-12-19 | **Locked Code/Binary SHA:** `5bc8181f49440ecb983bdddb6ea649d1466f7ee9` (source `6a591600eb571c8d6a976552453fbb742f0bb096`, `vcs.modified=false`)
- **Core Question (`D-124`):** *"Are there any remaining gaps that would disappoint Bharat when using Tweet Intelligence?"*

## Empirical Verification Ledger (Mega-Wave 98A Live Proofs)
- **Suites:** `go vet ./...` (0 warnings) - `go test -count=1 ./...` (**9/9 PASS**) - `npm test` (**71/71 files, 804/804 tests PASS**) - `npm run build` (exit 0).
- **Binary Provenance (`D-125`):** `bin/ti-core.exe`, `bin/ti-mcp.exe`, `bin/ti-bridge.exe` all `vcs.revision=6a591600`, `vcs.modified=false`, `0` `net/http`, `0` `crypto/*`, PE `.data` 149,504 / 136,192 / 77,312 B (`< 1 MiB`).
- **RAM Discipline (`D-125` / `D-110`):**
  - 3x 36-call `bin/ti-mcp.exe` stdio runs (PeakWorkingSetSize / PeakPagefileUsage): **Run 1** `20.85 MiB` / `23.32 MiB` - **Run 2** `20.96 MiB` / `23.51 MiB` - **Run 3** `20.84 MiB` / `23.50 MiB` (**3/3 `< 24.0 MiB` PASS**, 0 errors each).
  - `ti-core.exe drain-llm -limit 100`: PeakWS **`17.48 MiB`** / PeakPriv `19.70 MiB` (**`< 50 MiB` PASS**).
  - `ti-bridge.exe` daemon: `Running`, `HWND=0`, WS **`8.28 MiB`** (**`< 10 MiB` PASS**).
  - `ti-core.exe` idle: **`0.0 MiB`** (exits after the 60 s idle timeout).
- **Streamable HTTP MCP (`D-122`) & Security:**
  - `POST :3011/mcp`: `pull(linkedin:7536414419652694016, include_images=true)` -> **`imgs=2`**; `narrow(linkedin:...)` -> hydrated author/date/text (not `(indexed in extra_vecs)`); `expert_dossier(author="Eric Nowoslawski")` and `expert_dossier(handle="outboundphd")` -> unified **X + YouTube + LinkedIn**.
  - `search(queries=["cold email deliverability"], offset=0 vs 8)` -> **`overlap=0`** (stable page-sequence pagination).
  - `OPTIONS /mcp` `:3010` vs `:3011`: **identical** `Allow` / `Access-Control-Allow-Methods` / `Access-Control-Allow-Headers` / `MCP-Protocol-Version` / expose headers; disallowed origin -> **403 on both**.
  - `CF-Connecting-IP` and `X-Forwarded-For` -> **403 on both ports, authed and unauthed (8/8)**.
  - `GET :3010/v1/status`: `x_state == sources.x.status` (`degraded_all_failed`) and `sources.x.errors` populated (**10 items**, `HTTP Error 403`).
  - `GET :3010/` returns **200** (standalone dashboard served), not `404`.
- **Windows clients (`D-122`):** `opencode mcp list` -> **`tweet-intelligence connected`** + `tinyfish connected`; T3 Code `settings.json` registers `http://127.0.0.1:3011/mcp` with `Bearer ${MCP_BRIDGE_TOKEN}` (`sensitive: true`); Antigravity `mcp_config.json` uses `serverUrl` + Bearer.
- **Live Ops & Data Hygiene:** `8/8` `\TweetIntel*` tasks execute `ti-bridge.exe` (**0** direct `powershell.exe`); `\TweetIntelDailyBackup` uses `ti-bridge.exe` + `-Hidden` + `-no-register-task`; `\TweetIntelCloudTrigger` manual run **rc=0** (`HTTP 204`); `linkedin_media_fts` **30 rows** + `linkedin_media.error` column live; backup verified (`linkedin_posts 50`, `linkedin_media 30`); `dist/` contains only `app.html` + `assets/`; headless `:3011/` render **0 console errors** and `0` `'Open X for setup'`; stale `errors.log` and `windowless.log` deleted.
- **Python (`tests/`):** full `pytest` = **785 passed, 3 skipped, 2 pre-existing unrelated failed** (+231 subtests); Wave 72 + notifications subsets remain `32/32`.

## Honest Remaining Blockers (Pre-Loop 26)
1. **Upstream X `HTTP 403` across all handles** (`degraded_all_failed`) - expired `X_AUTH_TOKEN`/`X_CT0` vs an X rate-limit; the logs cannot distinguish which, and no secret was printed.
2. **Elevated Administrator shell needed** to re-register `\TweetIntelBridge` and `\TweetIntelEnrichIncomplete` (access denied from the interactive shell).
3. **`~/.claude.json` and `~/.gemini/settings.json` are not yet registered** for `tweet-intelligence` `:3011/mcp` (0 references each).
4. **2 pre-existing unrelated `pytest` failures** (`test_stdin_fence_argv_routes_topic_to_big_pickle`, `test_collect_dedupes_caps_and_prunes`).

- **Neon Self-Audit Estimate for Loop 26:** A `6.8`, X-BM `9.3`, B `8.8`, C `8.8`, D `9.1`, E `9.1`, F `8.8`, G `5.5`, H `9.4`, I `8.4`, J `9.0` -> `D-127` gate **NOT MET (`0/2`)**; blockers 1-3 are the highest-value next gaps.
