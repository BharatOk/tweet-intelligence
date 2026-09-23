# Tweet Intelligence — Technical Architecture Reference

> **Purpose:** This file contains ONLY the technical details that cause agent rabbit holes
> when unknown. Project purpose, file map, goals, and workflow are already in the
> Conversation-to-Project documents. Read this before touching any code or running any command.

---

## 1. Non-Relocatable Directories — Never Move

| Directory | Why it cannot move |
|---|---|
| `.venv/` | `pyvenv.cfg` contains hardcoded absolute `C:` paths. Moving breaks the entire Python environment without a full reinstall. |
| `dist/` | Brave Browser has this exact path pinned as the "Load unpacked" extension location. Moving requires re-registering in Brave. |
| `.git/` | Git repo root. All `.gitignore`, hooks, and config paths are relative to this. |

**The workspace root (`C:\Users\mohit\OneDrive\Documents\Gemini CLI\`) is fixed and permanent.**

---

## 2. DuckDB — The Single Most Critical Rule

> `data/tweet_intelligence.duckdb` allows **exactly ONE process** to hold it open at a time
> on Windows. This is fundamental DuckDB Windows behavior. It is not a permissions error,
> not a bug, not an ACL issue, and not an OneDrive sync conflict.

### 2.1 What the Error Looks Like

```
duckdb.IOException: IO Error: Could not set file lock on "data/tweet_intelligence.duckdb":
Access is denied.
```

This message means the daemon is already running and holds the lock. Period. Not that ACLs
are wrong, not that OneDrive has the file open, not that Windows Defender is blocking it.

### 2.2 Diagnosis Workflow — Always This First

```powershell
# Step 1: Is the server already running?
Invoke-RestMethod http://127.0.0.1:3010/health
# {"ok": true, "ready": true}  → server IS running, DO NOT open .duckdb directly

# Step 2: Find who owns port 3010 (if you need the PID)
Get-NetTCPConnection -LocalPort 3010 | Select-Object State, OwningProcess
Get-Process -Id (Get-NetTCPConnection -LocalPort 3010).OwningProcess
# This will show pythonw.exe — that's the daemon holding the lock
```

**Do NOT use Windows Restart Manager (`rstrtmgr.dll`) to find the lock holder.** It does
not reliably detect headless `pythonw.exe` processes. `Get-NetTCPConnection` is the correct tool.

### 2.3 The Only Correct External Access Pattern

```python
# WRONG — always fails while daemon is running:
conn = duckdb.connect("data/tweet_intelligence.duckdb")

# CORRECT — route through the HTTP API:
import httpx
status = httpx.get("http://127.0.0.1:3010/v1/status").json()
items = httpx.get("http://127.0.0.1:3010/v1/search?q=cold+email").json()
```

### 2.4 DatabaseOwner and DatabaseLockError

`db_owner.py` wraps every `duckdb.IOException` as `DatabaseLockError`. This means:
- `DatabaseLockError` is NOT proof that another process holds the lock
- Any I/O failure — including filesystem errors — gets wrapped as `DatabaseLockError`
- **Always establish the actual holder from `Get-NetTCPConnection` before assuming lock contention**

### 2.5 DuckDB Thread Cursor Isolation

DuckDB connections in this codebase use `threading.RLock` and return `_LockedResult` objects
to prevent multi-threaded cursor corruption. **Never share a single `duckdb.Connection`
across threads without locking.** The `DatabaseOwner` class handles this internally — do not
bypass it by creating a second `duckdb.connect()` call.

### 2.6 Embedding Architecture

Every content insert auto-generates 384-dim vectors:
- `repository.py`: `upsert_tweet()`, `upsert_article()`, `upsert_transcript()` each call `_auto_embed(data, text)`
- `_auto_embed()` → `EmbeddingEngine.encode(text)` → normalized float32 array → stored in `embeddings` column
- Model: `all-MiniLM-L6-v2` loaded once at server startup inside `core.py`
- **If embeddings are NULL:** the model loaded during preflight but the ingestion pipeline never called it. The fix is to wire `_auto_embed()` into the upsert methods — NOT to reload the model.

**Verifying embedding coverage (safe while server is running):**
```powershell
# Via HTTP — correct
(Invoke-RestMethod "http://127.0.0.1:3010/v1/status").data.sources.x.items_count

# Via direct SQL — only when daemon is STOPPED
.\.venv\Scripts\python.exe -c "import duckdb; c=duckdb.connect('data/tweet_intelligence.duckdb'); print(c.execute('SELECT count(*) FROM tweets WHERE embeddings IS NULL').fetchone())"
```

**Backfill embeddings correctly (while server is running):**
```powershell
# HTTP mode — safe, routes through daemon, daemon computes and writes vectors:
.\.venv\Scripts\python.exe scripts\backfill_embeddings.py --http
# NOT: --direct (that tries to open the .duckdb file directly → DatabaseLockError)
```

### 2.7 Running Tests — Never Against Live Database

```python
# All unit and integration tests use:
db = duckdb.connect(":memory:")           # unit tests
db = duckdb.connect("test.duckdb", ...)  # integration (temp file, deleted after)
```

**Never point a test at `data/tweet_intelligence.duckdb` while the daemon is running.**

---

## 3. Backend Startup — One Correct Method

```powershell
.\scripts\start.ps1 -Background
```

What `start.ps1` does internally:
1. Resolves `.venv\Scripts\pythonw.exe` relative to `$PSScriptRoot\..`
2. Launches `pythonw.exe -m tweet_intelligence run-server --port 3010`
3. Polls `http://127.0.0.1:3010/health` up to 30 times × 500ms
4. Returns success once health returns `{"ready": true}`

**`pythonw.exe` is used deliberately** — it runs without a console window. Do not substitute
`python.exe` for background daemon operation or Windows will show a console window.

**Always check before starting:**
```powershell
try { (Invoke-RestMethod http://127.0.0.1:3010/health).ready } catch { $false }
# True → already running, do NOT start another
# False → safe to run start.ps1
```

### 3.1 Chrome Native Messaging — Explicitly Prohibited

**Never implement Chrome Native Messaging to let the extension start the backend.**

Why: Native Messaging requires binary-framed stdout (4-byte length prefix + JSON). If
PowerShell prints any diagnostic text to stdout alongside the binary frame, the Chrome
message parser corrupts the frame and the connection fails. There is no reliable way to
suppress all PowerShell stdout. This was attempted and wasted 30+ minutes.

**The backend is started by `start.ps1 -Background`. The extension never starts the backend.**
To run on system boot: create a Windows Scheduled Task or `shell:startup` shortcut pointing
to `start.ps1 -Background`.

### 3.2 Never Run Two Daemons

```powershell
# WRONG — causes immediate DatabaseLockError:
python -m tweet_intelligence run-server --port 3010  # while 3010 is already up
```

The second process will fail at DuckDB connection with `Access is denied`. This is not a
bug in the second process — it's DuckDB's exclusive lock working correctly. Stop the first
daemon (`.\scripts\stop.ps1`) before starting a new one.

**`scripts\stop.ps1` stops any process listening on port 3010.** Before running it, verify
the PID belongs to Tweet Intelligence — it kills whatever is on that port.

---

## 4. FastMCP Protocol — SSE Only

The FastMCP server runs at `http://127.0.0.1:3010/sse`.

- **NOT stdio** — Windows 11 + PowerShell deadlocks pipe I/O when shell output mixes with binary MCP frames.
- **NOT streamable HTTP** — SSE is the stable, tested transport for this project.
- The `/sse` endpoint shares the same FastAPI process and same DuckDB connection as the REST API. Zero extra processes.

**Claude Desktop config (never overwrite — only merge):**
```json
{
  "mcpServers": {
    "YourMemory": { "command": "...", "args": ["..."] },
    "tweet-intelligence": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:3010/sse"]
    }
  }
}
```
Path: `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json`

`YourMemory` (port 3000) must always be preserved alongside this entry.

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

## 6. Embedding & Search Architecture Details

### 6.1 MiniLM is CPU-Only

`all-MiniLM-L6-v2` runs on CPU — no CUDA, no GPU acceleration in this setup.
Encoding 25 long transcripts takes ~340 seconds of CPU time. Plan accordingly.
Do not attempt to configure GPU acceleration — it is not set up and not needed.

### 6.2 SentenceTransformer Local Files Mode

During doctor preflight and server startup, `SentenceTransformer` must use
`local_files_only=True` if the model cache already exists locally, or on machines without
internet access. Without it, the library attempts network downloads on every startup.

### 6.3 Long Transcripts Are Stored Unchunked

A 315-minute video transcript (290,179 chars) is stored as a single `text` field in DuckDB.
Search uses embeddings computed on the full concatenated text — there is no chunking that
splits transcripts into multiple rows. `get_video_transcript` MCP tool returns the full text.

### 6.4 Retrieval — 0.7 Semantic + 0.3 Keyword Reciprocal Rank Fusion

`search.py` fuses:
- Semantic: cosine similarity between query embedding and stored 384-dim vectors (weight 0.7)
- Keyword: parameterized whole-word/phrase SQL scan without FTS index tables (weight 0.3)
- 90-day recency decay applied to scores

If semantic search returns poor results, first check that `embeddings IS NULL` count is 0
before assuming a search logic bug.

---

## 7. YouTube Pipeline Details

### 7.1 Transcript Worker Isolation

`youtube_worker.py` runs in an **isolated subprocess with a 120-second timeout**. The parent
daemon process is never blocked by transcript fetch operations. Error types surfaced:
- `no_captions` — video has no captions at all
- `captions_disabled` — captions explicitly disabled by creator
- `blocked` — YouTube returned a block/geo-restriction response
- `timeout` — 120s limit exceeded (typically very long live streams)

### 7.2 Channel Handle Resolution with OpenGraph Fallback

`channels.py` resolves YouTube channel handles via primary API + `og:url` fallback.
If the primary YouTube handle-to-channel-ID resolution fails, it falls back to parsing
the `<meta property="og:url">` tag from the channel page to extract the channel ID.

### 7.3 Pinned Dependency

`youtube-transcript-api==1.2.4` is pinned in `config/requirements.lock`. Newer versions
have breaking API changes. Do not upgrade unless the API surface is verified compatible.

---

## 8. Live Environment Facts

| Fact | Value |
|---|---|
| Workspace root | `C:\Users\mohit\OneDrive\Documents\Gemini CLI\` |
| Python (interactive) | `.venv\Scripts\python.exe` |
| Python (daemon) | `.venv\Scripts\pythonw.exe` |
| Python base | `C:\Python314` |
| Extension ID in Brave Profile 5 | `jfifbdkieikenoclifikagoibdekehpf` |
| Browser | Brave Browser, Profile 5 (`@OverTimeBharat`) |
| CDP endpoint | `127.0.0.1:9222` |
| Core server | `http://127.0.0.1:3010` |
| FastMCP SSE | `http://127.0.0.1:3010/sse` |
| DuckDB file | `data/tweet_intelligence.duckdb` |
| X handle | `@OverTimeBharat` |
| Correct X timeline path | `x.com/i/timeline` (NOT `x.com/home`) |
| Claude Desktop config | `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json` |
| Codex spec directory | `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs\` |

### Current settings.json values (as of 2026-09-23)
```json
{
  "max_posts_per_run": 220,
  "max_videos_per_channel": 45,
  "schedule": { "x_time": "09:00", "youtube_time": "09:30", "timezone": "America/New_York" },
  "x": { "expected_account": "@OverTimeBharat" }
}
```

---

## 9. Anti-Patterns — Failures That Actually Happened

Every one of these cost real time during the original build or during Codex continuation.

### ❌ Chrome Native Messaging for Backend Startup (30+ min wasted)
**What was tried:** Registry keys + Chrome Native Messaging to let the extension button
start `pythonw.exe`.

**Why it fails:** Binary-framed stdout (4-byte length prefix + JSON). Any PowerShell
diagnostic output corrupts the frame. Breaks silently — no error visible to the user.

**Rule:** `scripts\start.ps1 -Background` is the only backend start mechanism. The
extension never starts the backend. Period.

### ❌ DuckDB "Access Denied" Misdiagnosed as Permissions Problem (1+ hr wasted)
**What was tried:** NTFS ACL checks, Windows Defender exclusions, OneDrive sync kill,
Restart Manager queries.

**The truth:** `pythonw.exe` (the daemon) held the exclusive DuckDB lock. The error
`duckdb.IOException: Access is denied` means DuckDB's file lock, not NTFS permissions.
No ACL fix will resolve it. Route through `http://127.0.0.1:3010`.

**Diagnostic:** `Get-NetTCPConnection -LocalPort 3010 | Select-Object OwningProcess`

### ❌ Starting a Second Daemon While One Is Running
```powershell
python -m tweet_intelligence run-server --port 3010  # while daemon already up
# → immediate DatabaseLockError
```
Check health first. Start only if not running.

### ❌ `window.history.back()` for Thread Back Navigation
Works at the browser history level. Does not re-trigger React Router's component lifecycle
in the MV3 isolated world. The timeline view does not remount. Use
`[data-testid="app-bar-back"]` DOM click (see Section 5.2).

### ❌ `element.click()` on X Notification Cards
React 18 synthetic event delegation requires `mousedown` before `click`. Standard `.click()`
dispatches only the `click` event. The notification card appears to be clickable but navigation
never fires. Use `dispatchHumanClick()` (see Section 5.1).

### ❌ Direct URL Navigation to Timeline
`location.href = 'https://x.com/i/timeline'` → 0 tweets. The SPA does not reconstruct
the followed-creator session from a cold URL. Must use the notification card click flow.

### ❌ Writing Standalone Python Scraping Scripts Instead of Testing the Extension
A standalone `live_x_automation.py` was built and had to be deleted. The testing agent's
job is to verify that the extension's built-in content script automation works — not to
write parallel scraping code that bypasses the extension entirely.

### ❌ `git add -A` at Workspace Root
The root contains external sub-projects (`build-env`, `AccentMuterApp`, `Backup`,
`reddit-cli`, `sharksight-extension`) that are `.gitignore`d. A recursive `git add -A`
stalls traversing external directories (e.g., Android SDK). Always stage specific files:
```powershell
git add extension/src/content/x.ts
git commit -m "fix(extension): description"
```

### ❌ Opening .duckdb Directly During Testing
```python
# WRONG while daemon is running:
conn = duckdb.connect("data/tweet_intelligence.duckdb")
# → DatabaseLockError immediately
```
Tests use `:memory:`. External queries use the HTTP API.

### ❌ Using Restart Manager to Detect DuckDB Lock Holder
`Restart Manager` does not reliably detect headless `pythonw.exe` processes.
Use `Get-NetTCPConnection -LocalPort 3010` instead.

### ❌ Assuming `DatabaseLockError` Means the Database Is Locked by Another Process
`db_owner.py` wraps **all** `duckdb.IOException` errors — including plain I/O failures —
as `DatabaseLockError`. Seeing this exception does not prove another process holds the lock.
Verify the actual state with `Get-NetTCPConnection` first.

### ❌ Moving .venv or dist/
`.venv` has hardcoded absolute paths in `pyvenv.cfg` — moving breaks Python completely
without a full reinstall. `dist/` is pinned in Brave's "Load unpacked" registration.

### ❌ Assuming Fixture-Based Test Passes Prove Live Behavior
During the original build, gates were marked "PASSED" based on Python fixture tests while
the live browser had real bugs: missing `tabs` permission in manifest, React click event
issue, direct URL navigation yielding 0 tweets. Always verify live in Brave Profile 5,
not just in unit tests.

---

## 10. API Reference (Core HTTP Routes)

Base URL: `http://127.0.0.1:3010`

| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{"ok": true, "ready": true}` |
| GET | `/v1/status` | Full system state (storage, runs, counters, schedule) |
| POST | `/v1/x/batches` | Ingest outbox batch (tweets, threads, articles) |
| POST | `/v1/x/ingest` | Alias for `/v1/x/batches` |
| POST | `/v1/x/content-chunks` | Stage large article chunks (≤128 KiB, SHA-256 verified) |
| GET | `/v1/x/checkpoints` | Get overlap checkpoint tweet IDs (stop condition for collection) |
| GET | `/v1/search` | Semantic + keyword hybrid search |
| POST | `/v1/search` | Same, with JSON body |
| GET | `/v1/channels` | List tracked YouTube channels |
| POST | `/v1/channels` | Add a new channel by handle |
| DELETE | `/v1/channels/{id}` | Soft-remove channel (data retained in DuckDB) |
| GET | `/v1/settings` | Get current settings |
| PUT | `/v1/settings` | Update settings (persists to `data/settings.json`) |
| POST | `/v1/runs` | Create a new run record |
| POST | `/v1/runs/{id}/cancel` | Cancel an active run → status=interrupted |
| POST | `/v1/backup` | Trigger hot DuckDB backup into `data/backups/` |
| POST | `/v1/backfill-embeddings` | Backfill NULL embeddings via in-process computation (safe while running) |
| GET | `/v1/diagnostics` | Full system diagnostics JSON |
| GET | `/sse` | FastMCP SSE endpoint (9 MCP tools) |

### FastMCP Tools (all at `/sse`)

| Tool | Description |
|---|---|
| `search_tweets` | Semantic + keyword search across tweet archive |
| `search_youtube_transcripts` | Semantic + keyword search across transcript archive |
| `search_all` | Cross-content semantic search |
| `get_thread` | Retrieve full thread by root tweet ID |
| `get_article` | Retrieve full X article by ID |
| `get_recent_tweets` | Get the N most recent tweets |
| `get_tweets_by_author` | Get all tweets by a specific handle |
| `get_video_transcript` | Retrieve full transcript for a YouTube video |
| `get_channel_videos` | List all tracked videos for a YouTube channel |

Verified latencies: 10.7ms – 62.0ms. All 9 tools sub-100ms confirmed.

---

*If a situation is not covered here, check `ACCEPTANCE_REPORT.md` and*
*`LIVE_REAL_BROWSER_E2E_REPORT.md` for additional evidence.*
