# Tweet Intelligence - Contemporaneous Audit Loop Log (`D-126` / `D-127` / `D-131` / `D-135` / `D-136`)

> **Policy:** overwritten in place every round. Release gate (`D-127`) needs EVERY area (`A`, `X-BM`, `B`-`J`) at `>= 9.9/10` for TWO consecutive rounds from Neon's self-audit AND the third-party auditors.
> **Auditors (`D-136`):** primary = 3 Gemini Tasks web threads with `Neon` selected; full fallback = T3 `SubQ Savant 1.4` (`max`).
> **Locked SHA after Mega-Wave 105:** `4c4730d67df3f0b4bf3c47d4cbc163ee36cc7e54` (source `9b02b9d7bcf8b4eeec520ebea3ba4808b1b1a30e`).

## Audit Loop 32 Scores (@ `1bed4a29` - 3 Gemini Tasks Neon Primary Auditors)
- **F:** `9.0` | **C:** `8.9` | **H:** `8.9` | **B:** `8.8` | **D:** `8.8` | **J:** `8.6` | **E:** `8.5` | **I:** `8.5` | **X-BM:** `8.2` | **G:** `8.2` | **A:** `6.6`

## Loop 32 -> Mega-Wave 105 closures (2026-12-19)

| Gap | Area | Severity | Status and proof |
|---|---|:--:|---|
| `whats_new(bookmarked_only=true)` leaked verbatim `clean_text` (`D-060`) | E | P1 | **FIXED.** Removed `clean_text`/`raw_text` fallback in `tools.go`; unit-tested in `wave105_test.go`; live `whats_new(bookmarked_only=true)` `24 refs`, **0 verbatim leaks**. |
| `handleChannelVideos` silently clamped `limit=500` -> `50` | H | P1 | **FIXED.** Raised limit ceiling to `500` in `runs.go`; live `GET /v1/channels/UCtxj6PpRTLW6WipKNHBaXOQ/videos?limit=500` returned **78/78** items. |
| `youtube/sync.go:652` SQL `retry_attempts < 5` made `att < 15` dead code | D | P1 | **FIXED.** Raised SQL filter to `retry_attempts < 15` so upcoming/premiere retry branch is reachable. |
| `SyncLinkedInMedia` permanently stranded transient 503/429/timeout errors; `vision_queued` & `linkedin_media_fts` drift | J | P1/P2 | **FIXED.** Added transient-error clearing, enabled/error-filtered `vision_queued`, and incremental `linkedin_media_fts` reconciliation. |
| `ResearchBookmarked` 1st passage could exceed `maxTok`; `browseManifest` overwrote `ai_summary` with `title`; `article` pending `prov="verbatim"` | E | P1/P2 | **FIXED.** Strict `maxTok` truncation + framing overhead (`wave105_test.go` PASS), preserved `ai_summary` in `browseManifest`, set `prov="pending"`. |
| `ti-bridge` unbounded body read deadline, `ensureUpstreamReady` +10s overrun/orphan child, `/health` 5xx reported as `sleeping`, unbounded `--exec-hidden` log | C, E, F | P2 | **FIXED.** Added `proxyWriteTimeout` read deadline, strict `totalDeadline` + orphan kill, `HTTP 5xx` -> `core: "unhealthy"`, `2 MiB` log cap. |
| `runs.go` TOCTOU status guards, `NULL` empty `errors`, over-broad X error resolve, `BEGIN IMMEDIATE` error check, stale FTS on tweet update, `capture-errors` `resolved=0` | B | P2 | **FIXED.** All 6 fixes merged and verified (`go test` 9/9 PASS, `wave41_test.go` updated for scoped resolve). |
| `backup.go` missed vector/FTS/settings tables & `powershell.exe` lacked `HideWindow` | F | P2 | **FIXED.** 19-table verification live (`backup` `6,088 ms`, `verified=true`, includes `extra_vecs 2221`, `fts 4203`, `chunk_meta 76693`, `tweet_media_fts 696`, `settings 11`) + `backup_windows.go` `HideWindow: true`. |
| `DiagnosticsView` wiped last known report on transient error; Python collector 429/5xx fallback & 1.1 status/auth check; cross-doc stale counts (`1,268`->`1,276`, `19`->`18` channels, `D-122` 5/5) | A, G, H, I | P2 | **FIXED.** All code fixes merged (`318/318` Vitest, `32/32` Python) and living docs reconciled. |
| External: X cloud collector `HTTP 403` on 33/33 handles; upstream LLM transient `503`; user-gated `NOTRUN` gates | A, X-BM, B, C, F, I | P1/P3 | **OPEN (external/user-gated).** X cookies require fresh signed-in browser session from Bharat; reboot/packaging/mid-write gates remain `NOTRUN`. |

- **Verdict:** `D-127` gate **NOT MET**. Proceeding autonomously to **Audit Loop 33** on 3 Gemini Tasks `Neon` primary auditor threads.
