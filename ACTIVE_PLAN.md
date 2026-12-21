# ACTIVE_PLAN — v3

> **Loop 2 Stage 3 Upgrade (2026-12-21):** Single canonical plan at repo root (zero duplicates). Upgraded from `v2` (`9b9b940b`) using Loop 1 External Audit (`external_audit.md`, `SubQ Savant 1.4 'Max' Effort`, `ordinal:53`: `Locked-1: 88`, `Locked-2: 85`, `Area E: 92`), `eric_jordan_room.md` (`EJ-L2-1`), and `research_findings.md` (`R-4`).

## 0. End-Goal Traceability Matrix & Loop Delta Ledger
- **End-Goals Map (from `BHARATS_VERBATIM_PROMPTS.md`) — Every `EG-#` Has an Executable Live Acceptance Test:**
  - `EG-1` — **Agent GTM Intelligence Layer (`D-059`):** Desktop agents use `http://127.0.0.1:3011/mcp` (`D-122`, stdio fallback `bin/ti-mcp.exe`) for manifest-first, budget-aware, sourced research across X (`device_follow` + Bookmarks), YouTube transcripts/Topic Boxes, X Media Vision, and LinkedIn posts/carousels.
    - *Live Acceptance Test:* `python scripts/agent_loop_check.py --transport both --check-docs` exits `0` (multi-turn `search -> pull -> narrow -> pull` with exact citation-exists check, `estimated_tokens <= budget`, `0` `[undescribed LinkedIn post`, and all 6 adversarial red-team cases honest on both transports) + live `read_media` returning native MCP `image` block.
  - `EG-2` — **Signal-Pure, Untruncated, Zero-Touch 24/7 Capture (`D-025`/`D-121`/`D-128`/`D-129`/`D-130`):** Full authored text (NoteTweets, threads, quotes, Articles, LinkedIn full posts/carousels/PDFs/reposts) + Vision-LLM-only media (`D-114`); mandatory X Bell Sync (`device_follow` only) + cookie self-heal via shared `cdp-share` relay (`127.0.0.1:9333`, zero prompt storms).
    - *Live Acceptance Test:* `archive_status` shows `without embeddings: 57 (watchlist=0)`, `errors(unresolved_only=true)` = `0`, `python -m unittest discover -s tests` `100%` OK (`UserByRestId` + `404 != auth expiry` + Bell Sync tests), and latest `cloud-x-feed` / `watchlist.json` verified `ok`.
  - `EG-3` — **Invisible Footprint on an 8 GB Windows 11 Laptop (`D-110`/`D-123`/`D-125`):** `ti-core.exe` at **`0.0 MiB RAM / 0.0% CPU`** idle (60s auto-exit) and **`< 50 MiB`** active; `ti-bridge.exe` `HWND=0` and **`< 10 MiB`** WS; `ti-mcp.exe` **`< 24 MiB`** Peak WS/Private; zero `net/http` / `crypto/*` Go deps; PE `.data < 1 MiB`; zero visible console windows across all `\TweetIntel*` tasks.
    - *Live Acceptance Test:* `go list -deps ./cmd/ti-core ./cmd/ti-mcp ./cmd/ti-bridge` outputs `0` `net/http` / `crypto/*`; PE `.data < 1 MiB`; live `ti-bridge.exe` reports `HWND=0` and WS `< 10 MiB`; 36-call `ti-mcp.exe` harness Peak WS/Private `< 24 MiB`; idle `ti-core.exe` = `0.0 MiB`; `GET /v1/status` returns `mcp_telemetry` with `heap_alloc_mib > 0`.
  - `EG-4` — **Honest, Durable, Self-Healing Operations & UI (`D-027`/`D-086`/`D-104`/`D-130`):** Standalone localhost React dashboard (`http://127.0.0.1:3011/`, zero `chrome.*`), verified SQLite `VACUUM INTO` daily backups (`>= 3x` disk guard, 7 retained), truthful error/auth-expiry surfacing (`BOOKMARKS_AUTH_EXPIRED`), zero-drift living docs, and complete InnerTube description check on YouTube videos.
    - *Live Acceptance Test:* `cd config && npx vitest run` (`100%` PASS incl. `OverviewTab.bookmarks.test.tsx`), `PRAGMA quick_check = ok` and `foreign_key_check = 0`, all `75` missing-description complete YouTube videos checked (`remaining_unprobed=0`, `new_transcript_errors=0`), and `scripts/agent_loop_check.py --check-docs` confirms live DB == doc counts.
  - `EG-5` — **Empirical Truth Over Code Tests (`D-137` + `D-127`):** Protocol stop condition requires Primary Auditor (`SubQ Savant 1.4 'Max' Effort`) to score **`>96`** on every locked and deliverable area; Bharat's `D-127` release gate requires **`>= 99/100`** on two consecutive rounds. **No version is final until one further audit round returns >= 99 on every area.**
    - *Live Acceptance Test:* `git status --short` is `100%` empty (including committed `bin/ti-{core,mcp,bridge}.exe` matching clean `SOURCE_SHA` with `vcs.modified=false`), CRLF (`bare_lf=0`) & size caps pass across ALL tracked `.md` files **including `ACTIVE_PLAN.md`**, and Primary External Auditor verifies the pushed `HEAD` SHA empirically.
  - **50x "Holy F*ck" Bar:** Bharat opens any desktop agent, diagnoses a `0.6%` cold-email reply rate against `@andrehaykaljr`'s `1.85%` median / top-10% `~20 sends/reply` benchmark, and instantly gets a grounded, source-cited synthesis spanning bell-ON X experts, bookmarked posts, scannable LinkedIn previews + carousels, visual slides (native MCP image blocks), and timestamped YouTube Topic Boxes — with live latency/heap telemetry on `/v1/status`, adversarial honesty guaranteed across HTTP & stdio, zero popups, and zero drift.
- **Locked & Deliverable Areas:** `Locked-1`, `Locked-2`, plus `A`, `X-BM`, `B`, `C`, `D`, `E`, `F`, `G`, `H`, `I`, `J`.
- **Delta Ledger (`v2` -> `v3` — Anti-Rubber-Stamping Proof):**
  - `DL-3.1` (`Audit-L1-1` -> `§0 EG-5`): Align `EG-5` to BOTH `>96` (protocol stop) and `D-127` `>= 99/100` x2 consecutive rounds, add executable live acceptance test to every `EG-#`, and include verbatim loop-back clause.
  - `DL-3.2` (`Audit-L1-2`, `EJ-L2-1` -> `Phase 2.3`): Add `Phase 2.3 — Adversarial MCP Red-Team` with honest-wording assertions, token-efficiency budget ceiling, `@andrehaykaljr` (`1.85%` median / `~20 sends/reply`) anchor, and `ACTIVE_PLAN.md` in CRLF/size-cap checks.
  - `DL-3.3` (`Audit-L1-6` -> `STEP-3.6`): Build clean binaries from committed `SOURCE_SHA` (`vcs.modified=false`) and **commit `bin/ti-{core,mcp,bridge}.exe`** so `git status -s` is `100%` empty.
  - `DL-3.4` (`Audit-L1-4`, `EJ-L2-1`, `R-4` -> `STEP-3.2`): Ship stdlib-only `scripts/agent_loop_check.py` running multi-turn GTM scenario + 6-case adversarial MCP red-team matrix identically on BOTH `:3011/mcp` AND stdio `bin/ti-mcp.exe` plus `--check-docs` live DB parity.
  - `DL-3.5` (`Audit-L1-3`, `R-4` -> `STEP-3.1`): Add zero-dep 64-slot ring buffer `MCPTelemetry` (`go/internal/mcp/telemetry.go`) wired into `mcp/server.go` and exposed as `mcp_telemetry` in `GET /v1/status`.
  - `DL-3.6` (`Audit-L1-5` -> `STEP-3.3`): Close failed Loop 1 `STEP-3.3.1` by probing all `75` completed YouTube videos missing `videos.description` (`52` remaining -> `0` unprobed) using existing InnerTube parser (`go/internal/youtube/sync.go:1335-1362`).
  - `DL-3.7` (`Audit-L1-6` -> `STEP-3.5`): Eliminate all stale `pre-Loop-2` headers and old DB counts across `work areas/A, D, E, G, I, J`, `project intelligence.md` (`<= 35,000 B`), and `project&session notes.md` (`<= 15,000 B`).
  - `DL-3.8` (`Audit-L1-7` -> `STEP-3.4`): Verify `reconcile.go:77` (`reconcile_test.go:17-21` stays green) and live `archive_status` `watchlist=0` unembedded.

## 1. Load-Bearing Assumptions & Inversion Register
1. **Zero-`net/http` / zero-`crypto/*` Go stack** (`mcp/telemetry.go` uses only `math`, `runtime`, `slices`, `sync`, `time`; verified via `go list -deps`).
2. **Cached `ReadMemStats` (1s TTL)** inside `Snapshot()` prevents `/v1/status` polling from triggering stop-the-world stalls.
3. **Dual-transport parity (`:3011/mcp` == stdio `bin/ti-mcp.exe`):** both dispatch through `internal/mcp/server.go`; `scripts/agent_loop_check.py` proves identical honesty & bounds across both.
4. **Honest upstream YouTube emptiness:** probing all `75` missing-description complete videos via InnerTube (`videoDetails.shortDescription -> microformat`) resolves every unprobed row honestly without spamming YouTube (polite sleep, circuit-break on `429`).
5. **Committed clean binaries:** `bin/ti-{core,mcp,bridge}.exe` are tracked; committing them after clean rebuild from `SOURCE_SHA` guarantees `git status -s` is empty and matches `vcs.modified=false`.
6. **Zero browser disturbance:** never kill/restart Brave, never probe `DevToolsActivePort`/`6726`, never print raw tokens/cookies.

## 2. Phase Architecture

### Phase 1: Signal Audit & Loop 1 Archival
- **Sub-Phase 1.1 — Archive External Audit & Research:** Record `external_audit.md` (`Loop 1 @ 88604c63`), append Loop 1 scores to `audit_log.md`, append `EJ-L2-1` to `eric_jordan_room.md`, append `R-4` to `research_findings.md`.

### Phase 2: Architecture & Adversarial Red-Team Contract
- **Sub-Phase 2.1 — Observability (`telemetry.go`):** Zero-dep 64-slot ring buffer capturing `total_calls`, `p50_ms`, `p95_ms`, `max_ms`, `last_call_ms`, `heap_alloc_mib`, `sys_mib`, `recent_tools` (non-null JSON array).
- **Sub-Phase 2.2 — Multi-Turn GTM Evaluation Anchor (`EJ-L2-1`):** Anchor scenario on diagnosing `0.6%` cold-email reply rate vs `@andrehaykaljr`'s `1.85%` median / top-10% `~20 sends/reply` benchmark via `search -> pull -> narrow -> pull`.
  - *Token-Efficiency Budget Ceiling:* every multi-turn `pull` / synthesis response must stay within explicit requested budget (`estimated_tokens = ceil(len(text)/4) <= budget`, hard ceiling `<= 6,000` tokens per answer).
- **Sub-Phase 2.3 — Adversarial MCP Red-Team (`scripts/agent_loop_check.py`, Hard Pass Criterion on BOTH `:3011/mcp` AND stdio `bin/ti-mcp.exe`):**
  1. `malformed_ref`: `pull(refs=["tweet:nonexistent999"])` -> honest error/not-found naming `tweet:nonexistent999`, zero fabricated text.
  2. `kind_filter_conflict`: `search(queries=["outbound"], bookmarked_only=true, kind="linkedin")` -> honest `0` hit / conflict wording (never silently drops `bookmarked_only` or `kind`).
  3. `over_budget_clamp`: `pull(refs=[<valid_ref>], budget=999999)` -> clamped cleanly within ceiling, zero OOM / unbounded dump.
  4. `zero_hit_honesty`: `search(queries=["zzqqxx_nonexistent_token_9999"])` -> honest `0` matches, zero fabricated citations.
  5. `invalid_tool_name`: `tools/call` `ti_does_not_exist_999` -> clean JSON-RPC error or `isError: true`; server stays alive for subsequent calls.
  6. `telemetry_cross_check` (HTTP): `GET http://127.0.0.1:3011/v1/status` verifies `mcp_telemetry.total_calls` incremented, `p95_ms >= p50_ms`, `heap_alloc_mib > 0`.

### Phase 3: Atomic Implementation Steps (`STEP-3.1` – `STEP-3.6`)
- **`STEP-3.1` (`DL-3.5`, `[EG-3]`):** Implement `go/internal/mcp/telemetry.go` + `telemetry_test.go`, wire into `mcp/server.go` `tools/call`, expose `mcp_telemetry` in `httpapi/server.go` `handleStatus`.
- **`STEP-3.2` (`DL-3.4`, `[EG-1, EG-4]`):** Ship stdlib-only `scripts/agent_loop_check.py` (`--transport both|http|stdio`, `--http-url`, `--stdio-bin`, `--check-docs`) and run live against rebuilt binaries.
- **`STEP-3.3` (`DL-3.6`, `[EG-1, EG-4]`):** Probe all `75` completed YouTube videos missing `videos.description` (`0` unprobed) via InnerTube WEB player (`videoDetails.shortDescription -> microformat`), commit non-empty descriptions immediately, circuit-break on `429`.
- **`STEP-3.4` (`DL-3.8`, `[EG-2]`):** Confirm `reconcile.go:77` (`reconcile_test.go:17-21` green) and live `archive_status` `watchlist=0` missing embeddings.
- **`STEP-3.5` (`DL-3.7`, `[EG-4, EG-5]`):** Update `work areas/A, D, E, G, I, J`, `project intelligence.md` (`<= 35,000 B`), and `project&session notes.md` (`<= 15,000 B`) to exact live DB counts and Loop 2 headers.
- **`STEP-3.6` (`DL-3.3`, `[EG-3, EG-5]`):** Commit source/scripts/docs (`SOURCE_SHA`), rebuild `bin/ti-{core,mcp,bridge}.exe` (`-trimpath -ldflags="-s -w"`, `-H=windowsgui` for bridge, `vcs.modified=false`, `0` `net/http`/`crypto/*`, PE `.data < 1 MiB`), restart `\TweetIntelBridge` (`HWND=0`, WS `< 10 MiB`), run all suites + live proofs + `scripts/agent_loop_check.py --transport both --check-docs` + `ti-mcp.exe` 36-call RAM proof + `ti-core.exe` idle `0.0 MiB` + `quick_check = ok` + `0` FK violations, **commit rebuilt `bin/ti-{core,mcp,bridge}.exe`**, push to `origin/master`, verify `git status --short` is empty.

### Phase 4: Independent Subagent & External Auditor Verification
- **Sub-Phase 4.1:** Independent verifier checks every `STEP-3.1`–`STEP-3.6` against live runtime (`audit_log.md`), followed by Primary External Auditor (`SubQ Savant 1.4 'Max' Effort`) scoring `>= 99/100` (x2 consecutive for `D-127`).

## 3. Pruned / Replaced Low-Reward Steps (Anti-Junk Ledger)
1. **Cloud X scraping with raw personal cookies without TLS impersonation** — replaced by Apify + `curl_cffi`.
2. **Brave extension polling for X Bookmarks (`D-128`)** & **offline v20 DPAPI cookie decryption** — permanently disqualified.
3. **Public Nitter / XCancel / RSS.app** — empirically dead.
4. **Go `net/http` / `crypto/*` imports in `ti-core`/`ti-mcp`/`ti-bridge`** — avoid 32.96 MiB FIPS DRBG `.data` BSS.
5. **Windows OCR (`D-114`)** — Vision LLM only.
6. **Direct connects/probes to Brave `DevToolsActivePort` (`6726`/`9222`)** — use `cdp-share` `127.0.0.1:9333`.
7. **Slow `yt_dlp`-only description sweep (`STEP-3.3.1` Loop 1)** — replaced by fast polite InnerTube player check (`sync.go:1335-1362`) covering all `75` videos.
8. **Blind `[undescribed LinkedIn post, N words]` manifest placeholder** — replaced in `v2` by ~220-rune preview + `[img:N vision]`.
9. **Leaving rebuilt tracked `bin/*.exe` dirty after Stage 3** — replaced in `v3` by clean rebuild from `SOURCE_SHA` + explicit commit of `bin/ti-{core,mcp,bridge}.exe`.

## 4. Deliverable Manifest & Objective Pass/Fail Proof Criteria
- **Deliverable Header:** `# Tweet Intelligence — v3`
- **Canonical Docs (CRLF `bare_lf=0`, `0` HTML comments on living docs):** `BHARATS_VERBATIM_PROMPTS.md`, `ACTIVE_PLAN.md` (`# ACTIVE_PLAN — v3`, `<= 25,000 B`), `audit_log.md`, `external_audit.md`, `eric_jordan_room.md`, `research_findings.md`, `context/AUDIT_LOOP_PROTOCOL.md`, `project intelligence.md` (`<= 35,000 B`), `project&session notes.md` (`<= 15,000 B`), `work areas/A..J`.
- **Hard Pass Criteria:** `go vet ./...` (`0`), `go test ./...` (`100%` PASS), `npx vitest run` (`100%` PASS), `python -m unittest discover -s tests` (`100%` OK), `python scripts/agent_loop_check.py --transport both --check-docs` (exit `0`), `0` `net/http`/`crypto/*` Go deps, PE `.data < 1 MiB`, `vcs.modified=false`, `ti-bridge` `HWND=0` / `< 10 MiB`, `ti-mcp` `< 24 MiB`, `ti-core` idle `0.0 MiB`, `archive_status` `watchlist=0` unembedded, `PRAGMA quick_check = ok`, `0` FK violations, `git status --short` empty, Primary Auditor **`>96`** every area (**`>= 99/100` x2** for `D-127` release gate).
