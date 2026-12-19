# Tweet Intelligence - Contemporaneous Audit Loop Log (`D-126` / `D-127` / `D-131` / `D-135` / `D-136`)

> **Policy:** overwritten in place every round. Release gate (`D-127`) needs EVERY area (`A`, `X-BM`, `B`-`J`) at `>= 9.9/10` for TWO consecutive rounds from Neon's self-audit AND the third-party auditors.
> **Auditors (`D-136`):** primary = 3 Gemini Tasks web threads with `Neon` selected; full fallback = T3 `SubQ Savant 1.4` (`max`).
> **Locked SHA after Mega-Wave 104:** `64493588abe174b10178c2202837725c4374438f` (source `e5dc0297929972b10362af02592b7502aafd16e1`).

## Audit Loop 31 Scores (@ `b9adc0ef` - 3 Gemini Tasks Neon Primary Auditors)
- **H:** `8.9` | **I:** `8.9` | **F:** `8.8` | **D:** `8.7` | **C:** `8.6` | **G:** `8.3` | **B:** `8.0` | **X-BM:** `7.8` | **J:** `7.1` | **A:** `6.8` | **E:** `6.8`

## Loop 31 -> Mega-Wave 104 closures (2026-12-19)

| Gap | Area | Severity | Status and proof |
|---|---|:--:|---|
| `ResearchBookmarked` queried non-existent `created_at` column & discarded error | E | P0 | **FIXED.** Switched to `posted_at`/`posted_ts`, error checked, keyword relevance scoring + `TestWave104ResearchBookmarkedAndD060Manifests` PASS. Live `research(bookmarked_only=true)`: `isError=false`, `text_len=8,937`, 9 refs. |
| 4 `D-060` verbatim-text manifest leaks in `research.go` | E | P1 | **FIXED.** Removed verbatim fallbacks in `linkedInManifestHits`, `bookmarkedManifestSearch`, and `buildManifestItem` (tweet & thread); unit-tested in `wave104_test.go`. |
| `handleSettings` PUT wiped nested `llm.layers.*` secrets & mutated SQLite before atomic `settings.json` write | C | P1/P2 | **FIXED.** Preserved nested secrets on GET->PUT round-trip and reordered atomic file write before DB mutation. |
| `server.go:185-188` marked stale paused scheduled X runs (`saved > 0`) as `completed`; reaped runs skipped `errors`; `runs.go:358` empty `item_id` dedup bug | B | P1/P2 | **FIXED.** Reaped runs with `saved > 0` marked `partial` (3 legacy test expectations updated), errors recorded, empty `item_id` dedup fixed. |
| `ytdlp.go` bare `exec.CommandContext` (`D-123`); WEB metadata helpers bypassed `TI_YT_PROXY`; unbounded upcoming/premiere retries | D | P1/P2 | **FIXED.** Split `ytdlp_windows.go` (`CREATE_NO_WINDOW`/`HideWindow: true`) + `ytdlp_other.go`; wired proxy; capped retries at `att < 15`. |
| `SyncLinkedInMedia` dropped `verr`/never wrote `linkedin_media.error` (infinite retries), missed `enabled=1`, `LinkedInStatus()` missed `failed_media`; `SyncLinkedInFeed` swallowed JSON error & skipped `runs` row; `linkedin_cloud_collector.py` all-failed status | J | P1/P2 | **FIXED.** All 5 code fixes merged & tested; `work areas/J - linkedin.md` synced. |
| `x-cloud-collector.yml` `cancel-in-progress: true` canceled sibling feeds; `SyncBookmarksFeed` skipped `runs` row & stub check | A, X-BM | P2 | **FIXED.** Concurrency fixed; `runs` row + `isTruncatedTweetStub` added in `engine_sync.go`. |
| `shell.ts` empty `wakeCoreOnce`; `ti-bridge` stacked 60s deadlines & `isSSE` on `POST /mcp`; `backup.go` disk guard & 14-table floor; `ChannelsTab` `limit=100` vs `info.total`; `/v1/diagnostics` missing 5 tables; `AnalyzeImageFile` blank thumb; `CollectMediaBlocks` raw vs base64 budget | C, E, F, H, I | P2/P3 | **FIXED.** All 7 fixes verified in `e5dc0297`/`64493588`; live `/v1/diagnostics` shows `tweet_media 1276`, `linkedin_posts 50`, `linkedin_media 30`, `watchlist 33`, `pins 0`; `backup` `10,061 ms` `verified=true`. |
| `D-122` Cursor & T3 Code MCP configs missing; `bare_LF > 0` on docs | E, G | P1/P2 | **FIXED.** All 5 clients (Claude, Gemini, OpenCode, T3 Code, Cursor `~/.cursor/mcp.json`) wired to `:3011/mcp`; all 14 living `.md` docs normalized to CRLF (`bare_LF=0`). |
| External: X cloud collector `HTTP 403` on 33/33 handles; user-gated `NOTRUN` gates | A, X-BM, B, C, F | P1/P3 | **OPEN (external/user-gated).** X cookies require fresh signed-in browser session from Bharat; reboot/packaging/mid-write gates remain `NOTRUN`. |

- **Verdict:** `D-127` gate **NOT MET**. Proceeding autonomously to **Audit Loop 32** on 3 Gemini Tasks `Neon` primary auditor threads.
