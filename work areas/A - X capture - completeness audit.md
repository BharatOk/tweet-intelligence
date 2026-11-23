# A — Capture-completeness audit (30 partial tweets / 22 pending videos / 1 failed video / 2 preview articles)

**Date:** 2026-11-23 (audit run ~19:3xZ). **Mode:** read-only. Created as a separate area-owning file because §21 of `A - X capture (notes).md` is owned by another agent (different topic).

## Method & evidence sources (all live / read-only)
- MCP `archive_status` (baseline + final): `tweets complete=2114, partial=30`; `articles complete=59, preview=2`; `video transcript status: complete=852, unavailable=56, pending=22, captions_disabled=6, no_matching_language=2, failed=1`.
- Backup DB opened **read-only**: `data\backups\backup_20261123_051237_549851.duckdb` (today 05:12). Live DB is exclusively locked (`/v1/status` → `storage_busy:true`), so it was never opened; plain file copy also failed with "used by another process".
- Live Core **GETs only**: `/health`, `/v1/status`, `/v1/channels`, `/v1/channels/UCuAXFkgsw1L7xaCfnd5JJOw/videos?limit=100&offset=…` (full 68-row channel), `/v1/videos/{id}` (22 pending + 1 failed + 4 active-channel probes), `/v1/tweets/{id}` (5 samples), `/v1/articles/{id}` (2).
- **No POST/write/requeue/UI/browser/run/Core restart.** No mass-resolve, no fabricated completeness.
- Backup-vs-live caveat: backup has 68 pending / 10 unavailable; live has 22 / 56. The 46 difference are all in 5 **active** channels and were resolved to `unavailable` ("EXCLUDED_BY_POLICY: shorts disabled.") by the 14:24 sync — verified live on 4 probes (`laeiFjsQl2s`, `_dhP3H9_f5I`, `TgcJJZOJ5zU`, `7mooAqd556A`). Therefore the live "22 pending" is exactly the Rick Astley residue set below.

---

## 1. Partial tweets — 30 (5 sampled live)

**Classification: honest marked gaps (D-059-style: marked partial preferred over fake complete). No genuine "unprocessed" case found in the sample. No stall.**

All 30 rows (backup) share: `content_error=NULL`, `show_more_clicked=false`, `detail_checked_at=NULL`, `thread_id=NULL`, `ai_attempts=0`. Raw text is ~275–281 chars and ends in `…` (X timeline truncation) — i.e. the detail/"Show more" expansion was never performed. The text that *was* captured is stored and embedded.

Sample (live GET `/v1/tweets/{id}` — all HTTP 200, `content_state=partial`, `content_error=null`, `show_more_clicked=false`, `detail_checked_at=null`, embeddings present):

| tweet_id | collected_at | raw_len | live evidence / reason | safe retry path? |
|---|---|---|---|---|
| 2101671987634450712 | 2026-09-21 22:29Z-04 | 276 | Text cut at "…Here are some other tactics that fall in this category: 1. Using "Re:"…" → timeline truncation, no detail pass | Yes — normal X re-capture with detail/"Show more" expansion; **no Core endpoint** forces it. Not executed (browser/run out of scope). |
| 2102084350456012821 | 2026-09-21 22:49Z-04 | 33 | Short stub "Buzzlead SDR is OOO today / FML…" still marked partial; never detail-checked | Same as above. Outlier by length, same root cause (no detail check). |
| 2102827588444197269 | 2026-09-25 02:10Z-04 | 281 | Cut at "…very primitive, but in 2023 that was…" | Same. |
| 2104662996374962212 | 2026-09-28 17:39Z-04 | 277 | Cut at "…set itself a $2 spend limit…" | Same. |
| 2102863191504191575 | 2026-09-25 02:07Z-04 | 279 | Cut at "…My…" | Same. |

Remaining 25 have identical markers (all 30 enumerated in backup query). **Reason for all 30:** timeline capture only; "Show more"/detail never clicked, so full body was never fetched — honestly flagged `partial`, not falsely `complete`. **Safe path exists** (ordinary X capture detail pass, no destructive write) but requires browser/run → owner MAIN/X; deliberately not run here.

---

## 2. Pending videos — 22 (all live-verified)

**Classification: inert residue in a DISABLED channel. NOT awaiting next sync, NOT a stall in any active channel. Count OUTSIDE the known disabled channel = 0.**

Channel evidence (live `/v1/channels`): `UCuAXFkgsw1L7xaCfnd5JJOw` = **@RickAstleyYT**, `enabled=false`, `status=paused`, `last_attempt_at=2026-10-20 09:32Z-04`, `last_full_success_at=2026-10-12 11:43Z-04`, `last_error="Channel disabled/paused; pending transcript residue is not being retried."` Full channel has 68 videos; live pagination shows exactly **22 pending = 21 shorts + 1 regular** (`c1AaQdWgP2c`), matching `archive_status` and the prior audit's "21 shorts + 1 regular".

All 22 (live `GET /v1/videos/{id}`): channel `UCuAXFkgsw1L7xaCfnd5JJOw` for every row; `retry_attempts=3`, `retry_after=null`, `last_attempt_at` all in Oct 2026; `transcript_error=null`.

| video_id | kind | discovered_at (-04:00) | last_attempt_at (-04:00) | retry_after |
|---|---|---|---|---|
| E_MGy41IYVw | short | 2026-09-24 14:12:56 | 2026-10-12 01:02:56 | null |
| ihRdK3x3cUY | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:03 | null |
| JjI4o2w6D5A | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:34 | null |
| GdbjNGtWPe4 | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:34 | null |
| YJi5uH8YHG8 | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:35 | null |
| WmXE7IfqXQ8 | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:35 | null |
| S069PVmKXZ4 | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:36 | null |
| jbHtuMS-7m0 | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:36 | null |
| QVpvmDYrnPo | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:37 | null |
| qB6u-nqQ67w | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:38 | null |
| Jtnz8GsmWCI | short | 2026-09-24 14:12:56 | 2026-10-12 01:03:38 | null |
| -0FVExAgmps | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:45 | null |
| 5E1MOlBDWgQ | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:44 | null |
| 5Vwlej9WZPk | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:41 | null |
| 9EbYYsgqjDs | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:42 | null |
| GU-4ma439m8 | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:40 | null |
| R4PW5MJldqE | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:40 | null |
| UibTaF8XSws | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:46 | null |
| _OZLXvxxv20 | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:44 | null |
| wrVg1eDFICc | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:42 | null |
| zhp51BbvYQk | short | 2026-10-11 10:29:16 | 2026-10-12 01:03:43 | null |
| c1AaQdWgP2c | **regular** | 2026-10-10 21:27:01 | 2026-10-16 01:08:01 | null |

Notes:
- 9 of the 22 already carry a transcript row with `content_state=complete` + embeddings (stale status flag, data actually present); 13 have no transcript row. Neither set is being retried because the channel is disabled.
- No bounded fix warranted: re-enabling the channel is a product decision (owner MAIN/Youtube) and would be a write; not done. No safe endpoint to "just finish" these.

---

## 3. Failed video — 1

- `8l7ke2AuNls` — "Rick Astley - Love This Christmas (Bloopers)" — channel **@RickAstleyYT (disabled/paused)**, `discovered_at=2026-10-10 21:27Z-04`, `last_attempt_at=2026-10-12 00:00Z-04`, `retry_attempts=3`, `retry_after=null`.
- Error (live): `HTTPSConnectionPool(host='www.youtube.com'…): Max retries exceeded … NameResolutionError … getaddrinfo failed ([Errno 11001])` — transient October DNS outage, not video-specific.
- **Classification: terminal-by-retry-budget (D-022: terminal failed rows immutable; successor must be an explicit linked retry).** Not an unrecoverable-content terminal state: the known safe recovery path is the Core sole-writer `POST /v1/errors/retry {"source":"youtube","item_url":"…"}` → `requeue_manual` (prior audit D-085 verified DNS now resolves and a direct transcript probe succeeds). That is a **write** and the video sits in a disabled channel, so it was **not** called here. Owner: MAIN/Youtube — decide whether requeue is worthwhile given the channel is paused. Prior audit's second failed video (`_1f-o0nqpEI`, @lexfridman) is no longer failed; live failed count is 1.

---

## 4. Preview articles — 2

**Classification: honest previews (D-060-style). No stuck active retry.**

Both live `GET /v1/articles/{id}` → HTTP 200, `content_state=preview`, `content_error=null`, `full_body_checked_at=null`, embeddings present:

| article_id | author | title | raw/text | preview_text | collected_at (-04:00) |
|---|---|---|---|---|---|
| art_1789782865367_06zmx | @MitchellKeller_ | "Untitled Article" | 16 chars = "Untitled Article" | empty | 2026-09-18 22:25:25 |
| art_1789782865368_8hnv1 | @MitchellKeller_ | "Untitled Article" | 16 chars = "Untitled Article" | empty | 2026-09-18 22:25:25 |

Reason: only a placeholder title was stored; the X Article full body was never fetched (`full_body_checked_at=null`). Honestly flagged `preview`, not faked `complete`. Safe retry path exists via X Article full-body capture, but no Core endpoint forces it and browser/run work is out of scope → owner MAIN/X. Not executed.

---

## 5. Endpoints called & effect (before/after)

- GETs only (listed in Method). **Before = after**: `archive_status` unchanged (`partial=30`, `pending=22`, `failed=1`, `preview=2`); `/v1/status` `x_items=2144`, `youtube.items_count=861`, `storage_busy:true`. No writes, no requeue, no count changes. No bounded fix was warranted from a read-only audit.

## 6. Remaining gaps & owners

| gap | count | honest class | owner / next step |
|---|---|---|---|
| Partial tweets | 30 | marked gap, safe X detail-pass retry exists | MAIN/X — optional detail expansion run; no Core endpoint |
| Pending videos | 22 (21 short + 1 regular) | inert residue in disabled @RickAstleyYT; 0 outside | MAIN/Youtube — decision only (leave residue or re-enable + reprocess) |
| Failed video | 1 | terminal-by-budget, transient DNS; explicit requeue path exists | MAIN/Youtube — decide `POST /v1/errors/retry` (write, not done here) |
| Preview articles | 2 | honest previews, no body fetched | MAIN/X — X Article full-body capture |
| Backup freshness | — | backup 05:12 vs live 14:24 sync; 46 pendings→unavailable already reconciled live | noted; no action |

**Open loop (audit-scope):** the 13 pending videos with no transcript row are genuinely missing transcript data, but their channel is intentionally disabled — resolving them requires a product decision, not a safe automatic fix.
