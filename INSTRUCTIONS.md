# Tweet Intelligence — Technical Architecture Reference

> **Purpose:** This file contains ONLY the technical details that cause agent rabbit holes
> when unknown. Project purpose, file map, goals, and workflow are already in the
> Conversation-to-Project documents. Read this before touching any code or running any command.

> **Wave 25 reconciliation (2026-12-15, D-093):** the live architecture is the native Go core
> (`bin/ti-core.exe` HTTP :3010, `bin/ti-mcp.exe` stdio MCP, `bin/ti-bridge.exe` :3011 wake proxy)
> on SQLite (`data/ti.sqlite`), plus the 24/7 Cloudflare Worker `ti-x-cloud-cron`
> (`4,19,34,49 * * * *`) driving the Tier-1 collector on `master`, and the Brave-loaded extension
> from `dist/`. Everything below that described DuckDB / `pythonw` / SSE-3010 as the live path is
> superseded: Python remains only as the `-LegacyPython` rollback in `scripts/start.ps1`.

---

## 1. Non-Relocatable Directories — Never Move

| Directory | Why it cannot move |
|---|---|
| `dist/` | Brave Browser has this exact path pinned as the "Load unpacked" extension location. Moving requires re-registering in Brave. |
| `data/` | Live SQLite store (`data/ti.sqlite` + WAL), settings, backups. Paths are resolved cwd-independently by the Go binaries; moving the folder strands the archive. |
| `bin/` | Built Go binaries (`ti-core.exe`, `ti-mcp.exe`, `ti-bridge.exe`) launched by absolute path from `scripts/start.ps1` and the native host. |
| `.git/` | Git repo root. All `.gitignore`, hooks, and config paths are relative to this. |

**The workspace root (`C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\`) is fixed and permanent.**
`.venv/` still exists for the legacy rollback / collector tooling only — nothing live runs from it by default.

---

## 2. SQLite (`data/ti.sqlite`) — The Live Store

> The Go core stores everything in `data/ti.sqlite` (SQLite via `sqlite3.dll`, FTS5), opened by
> `go/internal/sqlite`. This replaced DuckDB in the Wave 9 cutover; DuckDB is retired as the runtime
> store (legacy Python rollback only).

### 2.1 Access pattern — HTTP/MCP first

- **Correct:** route reads/writes through `ti-core` HTTP (`http://127.0.0.1:3010/v1/...`) or the
  `ti-mcp` tools. The core owns the write path (single-writer discipline, dedup/author upserts).
- **Direct SQLite reads are safe for inspection** (WAL mode allows concurrent readers), e.g. a
  read-only `sqlite3` query or Python `sqlite3.connect("file:data/ti.sqlite?mode=ro", uri=True)`.
  Never write to `ti.sqlite` behind the core's back — bypassing the upsert path re-creates the
  duplicate/orphan classes Waves 22-24 cleaned (article orphans 11->0, extra_vecs 217->0).
- There is **no DuckDB file lock** anymore. `could not set file lock` / `DatabaseLockError` text is
  legacy-Python-only; if you see it, you are in the rollback path, not the live core.

### 2.2 Diagnosis workflow

```powershell
# Step 1: is ti-core already serving?
Invoke-RestMethod http://127.0.0.1:3010/health   # {"ok": true, "data": {"ready": true, ...}}
# Step 2: who owns port 3010?
Get-NetTCPConnection -LocalPort 3010 | Select-Object State, OwningProcess
# This will show ti-core.exe — that is the live owner. Do not start a second one.
```

### 2.3 Backups — `VACUUM INTO`, verified

`POST /v1/backup` and `ti-core backup` produce a verified SQLite backup (`VACUUM INTO` +
integrity check, keep newest 7) under `data/backups/`. The scheduled carrier is
`\TweetIntelDailyBackup` (Area F, verified by row counts + integrity readback — Wave 22-24 proof).
Never copy `ti.sqlite` as a backup method while the WAL is hot; use the backup endpoint/command.

### 2.4 Embedding architecture (Go)

- Embeddings are computed by the pre-quantized INT8 MiniLM (`minilm_l6_int8.bin`) in Go
  (see Section 6) and stored disk-backed in `vectors.ivf16`; upserts through the core keep vectors
  and rows together. Wave 22-24 cleanup drove `extra_vecs` 217 -> 0 and article orphans 11 -> 0.
- **Tests** use temp SQLite files / in-memory stores — never point a test at live `data/ti.sqlite`.

---

## 3. Core Startup — One Correct Method

```powershell
.\scripts\start.ps1 -Background
```

What `start.ps1` does by default (no `-LegacyPython`):

1. Launches **`bin\ti-core.exe` `serve`** on port 3010 (native Go core, < 50 MiB active RAM).
2. Polls `http://127.0.0.1:3010/health` plus a `/v1/diagnostics` data-dir contract check
   (bounded retries inside the native host's 20 s launcher wait) until ready.
3. `ti-core` **auto-exits after 60 s idle** (passive status/probe requests exempt) — idle drops to
   **0.0 MiB / 0.0% CPU**. Wake paths: extension native-host START, MCP stdio spawn, `ti-bridge` (:3011).

**The three live binaries:** `bin/ti-core.exe` (HTTP :3010), `bin/ti-mcp.exe` (stdio MCP, per agent
session), `bin/ti-bridge.exe` (:3011 Tailscale Funnel wake proxy, ~13 MiB Private always-on).

**Always check before starting:**

```powershell
try { (Invoke-RestMethod http://127.0.0.1:3010/health).data.ready } catch { $false }
# True -> already running, do NOT start another. False -> safe to run start.ps1 -Background.
```

Rebuild after Go edits: build the affected `cmd/` binary into `bin/` (the `~` backups beside the
exes are previous builds — never launch those). Python/DuckDB launches only via
`start.ps1 -LegacyPython` (rollback).

### 3.1 Native Messaging — the sanctioned wake path

The extension wakes the core through the native host (`TweetIntelligenceNativeHost.exe`,
`START_BACKEND` one-shot on UI mount; shell cooldown applies). The host launches
`scripts/start.ps1`, which launches `ti-core.exe`. The extension never spawns the core directly.
Note the historical PowerShell-stdout corruption hazard: any launcher on this path must keep stdout
clean for the native-messaging frame.

### 3.2 Never run two cores

One `ti-core` owns :3010 and the SQLite write path. A second instance has no valid owner claim —
check `/health` first, and stop the existing core (`scripts/stop.ps1`, verify the PID is
`ti-core.exe` first) before restarting. Idle auto-exit makes "already running" the common case
between requests: a cold first request is the wake path doing its job, not an outage.

---

## 4. MCP — `ti-mcp.exe` over stdio

MCP is served by **`bin/ti-mcp.exe` over stdio** (spawned per agent session by the client's MCP
config; exits with the session). 21 tools, including `search_tweets`, `search_all`,
`search_youtube_transcripts`, `get_thread`, `get_article`, `get_tweet`, `get_recent_tweets`,
`get_tweets_by_author`, `get_video_transcript`, `get_channel_videos`, `list_channels`,
`list_boxes`, `list_experts`, `whats_new`, `daily_brief`, `archive_status`, `errors`,
`related_content`, `research`, `read_source`, `narrow`/`pull`/`search` helpers.

- **NOT the old FastMCP SSE endpoint.** The legacy Python `:3010/sse` transport is superseded;
  do not configure `mcp-remote http://localhost:3010/sse` for new clients.
- There is no shared daemon MCP process to keep alive — each session owns its `ti-mcp.exe`
  (~17-36 MiB Private each; whole-desktop resident RAM scales with open agent sessions).
- **Claude Desktop config (merge, never overwrite):** point `tweet-intelligence` at
  `bin\ti-mcp.exe` (stdio) and preserve sibling servers (e.g. `YourMemory`).
  Path: `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json`.

---

## 5. Extension Behavioral Contracts

### 5.1 Notification Card Click — Standard `.click()` Does NOT Work

X uses React 18 with synthetic event delegation. Standard `element.click()` does not fire
`pointerdown` / `mousedown`, which React 18 requires to trigger its internal router.

```typescript
// WRONG — React 18 ignores this:
notificationCard.click();

// CORRECT — dispatchHumanClick() in extension/src/content/x.ts:
function dispatchHumanClick(el: Element) {
  el.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
  el.dispatchEvent(new MouseEvent('mouseup',   { bubbles: true, cancelable: true }));
  el.dispatchEvent(new MouseEvent('click',     { bubbles: true, cancelable: true }));
}
dispatchHumanClick(notificationCard);
```

The notification card to match: `"New post notifications for [Name] and X others"`
Matched by `findNewPostNotificationLink()` in `extension/src/content/x.ts`.

### 5.2 Back Navigation — `window.history.back()` Does NOT Work

After visiting a thread at `x.com/[handle]/status/[id]`, `window.history.back()` navigates
the browser history stack but **does not trigger React Router's internal state** in the MV3
isolated world. The React component tree does not re-mount the timeline.

```typescript
// WRONG — breaks React Router in isolated world:
window.history.back();

// CORRECT — click the DOM element directly:
const backBtn = document.querySelector('[data-testid="app-bar-back"]');
if (backBtn) {
  backBtn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
}
// Then poll pathname until it returns to /i/timeline:
await waitForRoute('/i/timeline', 8000);
```

### 5.3 Route Transition Detection — Poll, Never Fixed Wait

```typescript
// WRONG — fixed waits are unreliable on slow machines and fast machines alike:
await new Promise(r => setTimeout(r, 3000));

// CORRECT — poll pathname with timeout:
async function waitForRoute(expected: string, timeoutMs = 8000): Promise<boolean> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (location.pathname.startsWith(expected)) return true;
    await new Promise(r => setTimeout(r, 500));
  }
  return false;
}
```

### 5.4 Timeline Source — Never Direct URL Navigation

**`location.href = 'https://x.com/i/timeline'` yields 0 tweets.** The followed-creator
timeline session only mounts when navigated to via the notification card click flow.
The SPA does not reconstruct the session from a cold URL load.

**The only correct collection flow:**
1. `x.com/notifications` tab is open and loaded
2. `findNewPostNotificationLink()` → returns the notification `<article>` element
3. `dispatchHumanClick(card)` → React router navigates to `/i/timeline`
4. Poll: `await waitForRoute('/i/timeline', 8000)` AND `verifyPostsHeading(document) === true`
5. Only then: `collectTimelineTweets()`

### 5.5 Run Now Message Chain

The full message flow when "Run Now" is clicked in the popup:

```
popup.tsx: "Run Now" button
  → chrome.runtime.sendMessage({ type: 'RUN_NOW' })
  → worker.ts: RUN_NOW handler
      → POST http://127.0.0.1:3010/v1/runs  (create run record)
      → find or open x.com/notifications tab
      → chrome.tabs.onUpdated: one-time listener waits for status === 'complete'
      → chrome.tabs.sendMessage(tabId, { type: 'START_X_COLLECTION' })
  → content/x.ts: chrome.runtime.onMessage listener
      → receives 'START_X_COLLECTION'
      → full collection: findNewPostNotificationLink → dispatchHumanClick →
        waitForRoute('/i/timeline') → verifyPostsHeading → collectTimelineTweets
```

**The `tabs` permission must be present in `manifest.json`.** Without it, `chrome.tabs.sendMessage`
silently fails — the worker creates the run record on the backend but nothing triggers
the content script. This is a non-obvious silent failure.

### 5.6 assertSafeTarget() — Case-Insensitive, 21 Selectors

`assertSafeTarget()` in `extension/src/content/selectors.ts` enforces **21 prohibited
interaction selectors** (likes, retweets, replies, bookmarks, follows, DM buttons, report actions).

- Matching is **case-insensitive** (selector strings are normalized to lowercase before comparison)
- **Every automated click passes through this check** — the function throws if the target or
  any of its ancestors matches a prohibited selector
- Any testing agent must never click social action elements

### 5.7 Truncated Tweet Flagging

Tweets ending in `…` without a "Show more" button present in the DOM are flagged
`content_state = "partial"` and excluded from batch commit (`extension/src/content/extract.ts`).

Tweets with an inline "Show more" button: the button is clicked, DOM settlement is awaited
(text must grow in characters before proceeding), then the full expanded text is captured.

### 5.8 Extension Build — Mandatory After Every Source Edit

After modifying **any** file in `extension/src/**` or `extension/manifest.json`:
```powershell
npm run build  # from workspace root, reads config/vite.config.ts
# Then in Brave: brave://extensions → Tweet Intelligence → ↻ reload
```

The `dist/` directory is what Brave actually executes. Source edits are completely invisible
to the running extension until the bundle is rebuilt and the extension is reloaded.

`npm run build` uses `resolve(__dirname, ...)` paths relative to `config/vite.config.ts`.
Run from the workspace root or use `--prefix config`. Do not run from inside `extension/`.

---

## 6. Embedding & Search Architecture Details (Go core)

### 6.1 INT8 MiniLM is CPU-only, disk-backed

`minilm_l6_int8.bin` (33.7 MiB) runs the `all-MiniLM-L6-v2` weights quantized to INT8 on CPU,
cosine 0.99958-0.99972 vs the Python FP32 reference, ~70 ms p50 encode. The 23.4 MB WordPiece
table and the `vectors.ivf16` index (68.7 MiB) live on disk (`ReadAt`); RAM holds ~128 centroids
(192 KB) + 256 KB LUT. No CUDA/GPU path exists or is needed.

### 6.2 Python `SentenceTransformer` loading is legacy-only

The `local_files_only` / preflight rules in old revisions applied to the Python FP32 embedder.
The live Go embedder loads its on-disk quantized assets the same way every start — no network
download, no model-cache dependency.

### 6.3 Long transcripts are stored unchunked

A 315-minute video transcript (290,179 chars) is stored as a single `text` field; search embeds
the concatenated text with no per-chunk row split. `get_video_transcript` returns the full text.

### 6.4 Retrieval — Go search engine

`go/internal/search` fuses semantic (disk IVF16 over the INT8 embeddings) + keyword ranking with
recency decay. If semantic results look poor, first check embedding coverage through the core
(`/v1/status`, MCP `archive_status`) before assuming a ranking bug. Wave 22-24 verified:
20/20 live HTTP endpoints and 3/3 live MCP paths healthy; Vitest 653/653, Go suites 100%.

---

## 7. YouTube Pipeline Details (Go core)

### 7.1 `sync-youtube` — Go RSS + caption fetch

Scheduled job `\TweetIntelYouTubeSync` (2h) runs the Go `sync-youtube` command: RSS discovery,
InnerTube caption fetch, span embeddings. Published-date guard backfills NULL `published_at`
from the InnerTube microformat and never overwrites a stored date with an empty one. Bounded
failed-video retry (attempts < 3); terminal statuses are never re-fetched (D-086):
`no_captions`, `captions_disabled`, `no_matching_language`, `unavailable`, `blocked`. A transient
failure surfaces as `failed` with the attempt count — it is retried next run, loudly, not silently.

### 7.2 Channel handle resolution

`POST /v1/channels/resolve` (Wave 20A) resolves handles through the core; per-channel state is
owned by the Go engine_sync path. The old `channels.py` og:url fallback is legacy-only.

### 7.3 Dependency pinning is legacy-only

`youtube-transcript-api==1.2.4` pinning governed the Python worker. The live path is Go
(`go/internal/youtube`); change it under Go tests, not by editing the Python pin.

---

## 8. Live Environment Facts (Wave 25 verified, 2026-12-15)

| Fact | Value |
|---|---|
| Workspace root | `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\` |
| Core binary | `bin\ti-core.exe` (serve); legacy Python only via `start.ps1 -LegacyPython` |
| MCP binary | `bin\ti-mcp.exe` (stdio, 21 tools, per-session spawn) |
| Bridge binary | `bin\ti-bridge.exe` (:3011 wake proxy, ~13 MiB Private) |
| Store | `data/ti.sqlite` (+ WAL) via `sqlite3.dll`; backups `VACUUM INTO` -> `data/backups/` |
| Extension (built) | `dist/` loaded unpacked in Brave; source in `extension/src/` |
| Extension ID (Brave Profile 5) | `abcckjflghfoiodbijgppbkfbojalidk` (from manifest `key`; supersedes the stale `jfifbdkieikenoclifikagoibdekehpf`) |
| Browser | Brave Browser, Profile 5 (`@OverTimeBharat`) |
| CDP endpoint | `127.0.0.1:9222` |
| Core HTTP | `http://127.0.0.1:3010` (`/health`, `/v1/...`) |
| Cloud Tier-1 | Cloudflare Worker `ti-x-cloud-cron` (`4,19,34,49 * * * *`) -> GitHub Actions on `master` (`scripts/x_cloud_collector.py`) |
| X handle | `@OverTimeBharat` |
| Correct X timeline path | `x.com/i/timeline` (NOT `x.com/home`) |
| Claude Desktop config | `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json` |

### Living numbers (Wave 22-24 verified)

Quotes backfilled 142/143; `extra_vecs` 217 -> 0; article orphans 11 -> 0; truncated 58 -> 6.
Tests: Vitest 653/653, Go 100%, live HTTP 20/20, live MCP 3/3. RAM envelope: `ti-core` peak
38.5 WS / 41.1 Priv MiB; idle 0.0 MiB / 0.0% CPU (core self-exits; bridge/MCP instances excluded).

---

## 9. Anti-Patterns — Failures That Actually Happened

Every one of these cost real time. Historical entries are marked; the live rule follows each.

### ❌ Treating DuckDB/`pythonw` doctrine as live (superseded by Wave 9 + Wave 25)
The old `:3010` daemon was `pythonw.exe` holding an exclusive DuckDB lock; diagnosing
"Access is denied" as NTFS/Defender/OneDrive wasted 1+ hours. **Live rule:** the owner on :3010
is `ti-core.exe` over SQLite (`data/ti.sqlite`). DuckDB lock text means you are in the
`-LegacyPython` rollback path. Route through `http://127.0.0.1:3010` or `ti-mcp`.

### ❌ Configuring the old SSE MCP transport
`mcp-remote http://localhost:3010/sse` was the FastMCP-era client config. **Live rule:** stdio
`bin\ti-mcp.exe` (Section 4). An SSE config silently talks to nothing on the Go core.

### ❌ Starting a second core while one owns :3010
Check `/health` first. One `ti-core` owns the port and the SQLite write path; stop it
(verified PID) before restarting. `scripts/stop.ps1` kills the :3010 listener — verify ownership first.

### ❌ `window.history.back()` for Thread Back Navigation
Works at the browser history level. Does not re-trigger React Router's component lifecycle
in the MV3 isolated world. The timeline view does not remount. Use
`[data-testid="app-bar-back"]` DOM click (see Section 5.2).

### ❌ `element.click()` on X Notification Cards
React 18 synthetic event delegation requires `mousedown` before `click`. Standard `.click()`
dispatches only the `click` event. The notification card appears clickable but navigation
never fires. Use `dispatchHumanClick()` (see Section 5.1).

### ❌ Direct URL Navigation to Timeline
`location.href = 'https://x.com/i/timeline'` → 0 tweets. The SPA does not reconstruct
the followed-creator session from a cold URL. Must use the notification card click flow.

### ❌ Writing Standalone Python Scraping Scripts Instead of Testing the Extension
A standalone `live_x_automation.py` was built and had to be deleted. The testing agent's
job is to verify that the extension's built-in content script automation works — not to
write parallel scraping code that bypasses the extension entirely.

### ❌ `git add -A` / committing generated output (D-012)
Stage **named files only**. Never commit `data/`, `bin/`, `dist/`, `scratch/`, or stray untracked
files (e.g. stale build copies at `extension/` root — builds emit to `dist/`). A recursive
`git add -A` also stalls traversing external directories.

### ❌ Opening the live store for writes during testing
Tests use temp/in-memory SQLite. External writes go through the core HTTP/MCP write path —
direct writes behind the core re-create duplicate/orphan classes (Waves 22-24 cleanup).

### ❌ Moving `dist/` or `data/`
`dist/` is pinned in Brave's "Load unpacked" registration. `data/` holds the live SQLite store,
settings, and backups resolved by absolute contract paths.

### ❌ Assuming Fixture-Based Test Passes Prove Live Behavior
During the original build, gates were marked "PASSED" based on fixture tests while
the live browser had real bugs: missing `tabs` permission in manifest, React click event
issue, direct URL navigation yielding 0 tweets. Always verify live in Brave Profile 5,
not just in unit tests.

---

## 10. API Reference (Go core HTTP routes)

Base URL: `http://127.0.0.1:3010` (served by `bin/ti-core.exe`)

| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{"ok": true, "data": {"ready": true, ...}}` |
| GET | `/v1/status` | Full system state (storage, runs, counters, schedule) |
| POST | `/v1/x/batches` | Ingest outbox batch (tweets, threads, articles) |
| POST | `/v1/x/ingest` | Alias for `/v1/x/batches` |
| POST | `/v1/x/content-chunks` | Stage large article chunks (≤128 KiB, SHA-256 verified) |
| GET | `/v1/x/checkpoints` | Get overlap checkpoint tweet IDs (stop condition for collection) |
| GET | `/v1/search` | Semantic + keyword hybrid search |
| POST | `/v1/search` | Same, with JSON body |
| GET | `/v1/channels` | List tracked YouTube channels |
| POST | `/v1/channels` | Add a new channel by handle |
| POST | `/v1/channels/resolve` | Resolve a channel handle (Wave 20A) |
| DELETE | `/v1/channels/{id}` | Soft-remove channel (data retained in SQLite) |
| GET | `/v1/settings` | Get current settings |
| PUT | `/v1/settings` | Update settings (persists to `data/settings.json`) |
| POST | `/v1/runs` | Create a new run record |
| POST | `/v1/runs/{id}/cancel` | Cancel an active run → status=interrupted |
| POST | `/v1/backup` | Verified SQLite backup (`VACUUM INTO` + integrity check) into `data/backups/` |
| POST | `/v1/llm/test` | Test the configured LLM provider (Wave 20A) |
| POST | `/v1/topic-boxes/rebuild` | Rebuild topic boxes (Wave 20A) |
| POST | `/v1/rejected-posts/{id}/restore` | Restore a rejected post (Wave 20A) |
| GET | `/v1/diagnostics` | Full system diagnostics JSON |

### MCP tools (`ti-mcp.exe`, stdio — 21 tools)

`search_tweets`, `search_all`, `search_youtube_transcripts`, `get_thread`, `get_article`,
`get_tweet`, `get_recent_tweets`, `get_tweets_by_author`, `get_video_transcript`,
`get_channel_videos`, `list_channels`, `list_boxes`, `list_experts`, `whats_new`,
`daily_brief`, `archive_status`, `errors`, `related_content`, plus `search`/`pull`/`narrow`
helpers. Wave 22-24 live proof: 3/3 MCP paths green (initialize/tools-list/tools-call round-trip).

---

*Reconciled Wave 25 (2026-12-15). For evidence beyond this file see
`docs/EXIT-EVIDENCE-STATUS.md` and the per-area notes in `work areas/`.*
