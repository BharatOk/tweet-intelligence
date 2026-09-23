# Tweet Intelligence — Project-Level Instructions

> **Who this file is for:** Every agent session (Codex, Gemini, Antigravity) that continues
> work on this project. Read this file completely and in full before touching any file or
> running any command. It prevents every class of failure that actually happened during
> the original build session.

---

## 1. Project Identity & Purpose

**Tweet Intelligence** is a fully local, private intelligence archive for Bharat's
`@OverTimeBharat` Twitter/X account and YouTube subscriptions, fed into Claude Desktop
via a FastMCP SSE server. There is no cloud backend, no third-party API subscription,
and no browser data leaves the machine.

**What it does, end-to-end:**

1. A Brave MV3 browser extension (Profile 5) automates X collection:
   - Navigates from `x.com/notifications` → clicks the "New post notifications for …" card
     → lands on `x.com/i/timeline` (the followed-creators timeline, not Home)
   - Scrolls and captures tweet text, threads, and long-form articles
   - Stages batches in IndexedDB and POSTs them to `http://127.0.0.1:3010/v1/x/batches`
2. A Python FastAPI daemon (`tweet_intelligence`) runs on port 3010:
   - Stores everything in DuckDB with 384-dimensional embeddings (`all-MiniLM-L6-v2`)
   - Exposes a FastMCP SSE server at `/sse` with 9 retrieval tools
3. Claude Desktop connects to `http://localhost:3010/sse` via `mcp-remote` and can
   run semantic search queries over the entire archive

**Technology stack:**
- Backend: Python 3.14 (`pythonw.exe`), FastAPI, DuckDB 1.x, sentence-transformers
- Extension: MV3 (Manifest V3), TypeScript/React, Vite, IndexedDB outbox
- Transport: SSE (Server-Sent Events) for FastMCP — NOT stdio, NOT streamable HTTP
- Build: `npm run build` from workspace root (reads `config/vite.config.ts`)
- Runtime: `.venv` at `C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv`

---

## 2. Complete File & Folder Map

**Workspace root:** `C:\Users\mohit\OneDrive\Documents\Gemini CLI\`

All paths below are relative to the workspace root unless stated otherwise.

| Path | Role |
|---|---|
| `backend/tweet_intelligence/` | Core Python package — all server logic |
| `backend/tweet_intelligence/core.py` | FastAPI app, startup/shutdown, all HTTP routes, `EmbeddingEngine` init |
| `backend/tweet_intelligence/db_owner.py` | `DatabaseOwner` class — enforces single-process exclusive DuckDB lock |
| `backend/tweet_intelligence/repository.py` | All SQL CRUD. `upsert_tweet`, `upsert_article`, `upsert_transcript` each call `_auto_embed()` |
| `backend/tweet_intelligence/search.py` | `EmbeddingEngine` (loads `all-MiniLM-L6-v2`) + reciprocal rank fusion |
| `backend/tweet_intelligence/mcp_server.py` | FastMCP SSE server object with 9 tools, mounted at `/sse` |
| `backend/tweet_intelligence/scheduler.py` | Background scheduler for daily X and YouTube runs |
| `backend/tweet_intelligence/channels.py` | YouTube RSS feed parsing, channel handle resolution |
| `backend/tweet_intelligence/youtube_worker.py` | Transcript fetching via subprocess with 120s timeout |
| `backend/tweet_intelligence/config.py` | Pydantic settings model (`data_dir = "data"`, defaults) |
| `backend/tweet_intelligence/sql/schema.sql` | 8-table DDL: tweets, articles, threads, transcripts, videos, channels, runs, counters |
| `extension/manifest.json` | MV3 manifest. Extension ID: `jfifbdkieikenoclifikagoibdekehpf` in Brave Profile 5 |
| `extension/src/worker.ts` | Background service worker: alarms, outbox flush, `RUN_NOW` dispatch, `START_X_COLLECTION` |
| `extension/src/content/x.ts` | **Primary X automation script** — see Section 6 for behavioral contracts |
| `extension/src/content/selectors.ts` | CSS selectors, `assertSafeTarget()` — 21 prohibited action selectors |
| `extension/src/content/extract.ts` | Tweet text extraction, `content_state` flagging (`partial` for truncated `…`) |
| `extension/src/outbox.ts` | IndexedDB-backed outbox — batches captured content before POST |
| `extension/src/api.ts` | Typed API client for the core HTTP server |
| `extension/src/ui/popup.tsx` | Extension popup (420×600px) — status pill, Run Now button, Open Full App |
| `extension/src/ui/app.tsx` | Full-screen app shell (`#/overview`, `#/channels`, `#/library`, `#/settings`, `#/diagnostics`) |
| `extension/src/ui/components/SettingsView.tsx` | Settings UI — includes `max_posts_per_run` and `max_videos_per_channel` inputs |
| `data/tweet_intelligence.duckdb` | **THE live database. Single-writer exclusive lock. See Section 5.** |
| `data/settings.json` | Runtime config (schedule, limits, accounts) |
| `data/errors.log` | Unhandled error log |
| `data/backups/` | Timestamped DuckDB backup snapshots |
| `data/staging/` | SHA-256-verified chunk staging for large X article payloads (≤128 KiB each) |
| `dist/` | Compiled MV3 extension bundle. **Brave loads from here — must NOT be moved.** |
| `config/package.json` | npm config (moved from root, commit `bcc9a35`) |
| `config/vite.config.ts` | Vite build config (moved from root) |
| `config/tsconfig.json` | TypeScript config (moved from root) |
| `config/index.html` | Extension HTML entrypoint (moved from root) |
| `config/requirements.in` | Python dependency spec |
| `config/requirements.lock` | Locked Python deps |
| `config/README.md` | Project README (moved from root) |
| `scripts/start.ps1` | Start the backend daemon (uses `pythonw.exe`, polls `/health` 30×500ms) |
| `scripts/stop.ps1` | Stop any listener on port 3010 |
| `scripts/install.ps1` | First-time setup (venv, npm, native host registry) |
| `scripts/verify.ps1` | Full preflight doctor + Python tests + Vitest |
| `scripts/package.ps1` | Generate distribution zip |
| `scripts/uninstall.ps1` | Clean teardown |
| `scripts/run_acceptance_gates.py` | 23-gate acceptance test runner |
| `scripts/backfill_embeddings.py` | Vector embedding backfill via HTTP API (see Section 5) |
| `src/` | Root UI mounting (App.tsx, main.tsx) and Vitest test suites |
| `tests/unit/` | 12 unit test modules (core API, CLI, scheduler, repository, vector search, YouTube workers) |
| `tests/integration/` | Fault injection and chunk staging tests |
| `tests/stress/` | Concurrency, durability soak, YouTube timeouts, FastMCP SSE retrieval, X stress |
| `tests/fixtures/x/` | Authentic HTML DOM fixtures (notifications.html, timeline.html, etc.) |
| `docs/` | Docs: troubleshooting.md, assistant-instructions.md, failure_research.md |
| `.venv/` | Python 3.14 virtual environment — **non-relocatable, hardcoded paths inside** |
| `node_modules/` | Node modules for Vite/TypeScript build |
| `INSTRUCTIONS.md` | This file |
| `ACCEPTANCE_REPORT.md` | 23-gate release audit matrix |
| `RECURSIVE_TEST_REPORT.md` | 6-vector stress test metrics and 5 surgical bug fix evidence |
| `LIVE_REAL_BROWSER_E2E_REPORT.md` | Live Brave Profile 5 E2E evidence report |

### External reference paths (not in workspace)
| Path | Role |
|---|---|
| `C:\Users\mohit\Documents\Codex\2026-09-15\prompt-build-the-tweet-intelligence-local\outputs\` | Original Codex build spec: IMPLEMENTATION.md, CONTRACTS.md, ACCEPTANCE_CRITERIA.md |
| `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json` | Claude Desktop MCP config (YourMemory port 3000 + tweet-intelligence port 3010) |

---

## 3. Non-Relocatable Directories — Never Move

| Directory | Why it cannot move |
|---|---|
| `.venv/` | `pyvenv.cfg` contains hardcoded absolute C: paths. Moving it breaks the entire Python environment without a full reinstall. |
| `dist/` | Brave Browser has this exact path pinned as the "Load unpacked" extension location. Moving requires re-registering in Brave. |
| `.git/` | Git repo root. All relative paths in `.gitignore`, hooks, and submodule config are relative to this. |

**The workspace root (`C:\Users\mohit\OneDrive\Documents\Gemini CLI\`) is fixed and permanent.**

---

## 4. Architecture Rules (Non-Negotiable)

### 4.1 DuckDB Exclusive Lock — The Most Critical Rule

> **RULE:** `data/tweet_intelligence.duckdb` allows exactly ONE process to hold it open at
> a time on Windows. This is a fundamental DuckDB Windows behavior, not a permissions error,
> not a bug, not an ACL issue, and not an OneDrive sync conflict.

The `DatabaseOwner` class (`db_owner.py`) wraps every `duckdb.IOException` as
`DatabaseLockError`. The exact Windows error message when a second process tries to open
the file while the daemon holds it is:

```
duckdb.IOException: IO Error: Could not set file lock on "data/tweet_intelligence.duckdb":
Access is denied.
```

**What this means, unambiguously:**
- PID 13404 (or whatever the current daemon PID is) is running `pythonw.exe -m tweet_intelligence run-server --port 3010` and holds the exclusive lock.
- Any second Python process that tries `duckdb.connect("data/tweet_intelligence.duckdb")` will always fail with this error — regardless of ACLs, OneDrive, Windows Defender, or user privileges.
- **The solution is always: route through `http://127.0.0.1:3010`.**
- Do NOT use Windows Restart Manager to find the lock holder. It does not detect headless `pythonw.exe` processes reliably. Use `netstat -ano | findstr :3010` or `Get-NetTCPConnection -LocalPort 3010`.

**Correct diagnosis workflow:**
```powershell
# Step 1: Check if server is already running
(Invoke-RestMethod http://127.0.0.1:3010/health).ready   # True = running

# Step 2: If running, use API — never open .duckdb directly
# Step 3: If NOT running, start it:
.\scripts\start.ps1 -Background
```

### 4.2 FastMCP Protocol — SSE Only

The FastMCP server uses **SSE (Server-Sent Events)** mounted at `http://127.0.0.1:3010/sse`.

- **NOT stdio** — Windows pipe deadlocks on Windows 11 when PowerShell prints diagnostic messages to stdout alongside binary-framed MCP output.
- **NOT streamable HTTP** — SSE is the chosen stable transport.
- Claude Desktop config: `npx -y mcp-remote http://localhost:3010/sse`
- The `/sse` endpoint and the REST API share the same FastAPI process and the same DuckDB connection. Zero extra processes needed.

### 4.3 Backend Startup — Only One Way

```powershell
.\scripts\start.ps1 -Background
```

The script:
1. Resolves `.venv\Scripts\pythonw.exe` relative to `$PSScriptRoot\..`
2. Launches `pythonw.exe -m tweet_intelligence run-server --port 3010`
3. Polls `http://127.0.0.1:3010/health` up to 30 times × 500ms
4. Returns success once health probe returns `{"ready": true}`

**Anti-pattern: Do NOT run `python -m tweet_intelligence run-server` while the server is already running.** This causes a DuckDB lock collision.

**Anti-pattern: Do NOT implement Chrome Native Messaging for the "Start backend" button.** This was attempted by Codex and wasted 30+ minutes. Native Messaging on Windows requires binary-framed stdout, breaks if PowerShell prints any diagnostic text, and is fundamentally fragile. The extension button is not needed for backend startup — `start.ps1` is the only correct mechanism.

**To run on Windows startup:** Create a Windows Scheduled Task or `shell:startup` shortcut pointing to `.\scripts\start.ps1 -Background`. The extension never starts the backend.

### 4.4 Testing — Never Touch the Live Database

All Python unit and integration tests use in-memory or temporary databases:
```python
db = duckdb.connect(":memory:")          # unit tests
db = duckdb.connect("test.duckdb", ...)  # integration (temp file, deleted after)
```

**Never point a test at `data/tweet_intelligence.duckdb` while the daemon is running.** It will fail with `DatabaseLockError` and tell you nothing useful.

**Accepted test commands:**
```powershell
# Python suite (153 tests, ~108s)
.\.venv\Scripts\python.exe -m pytest tests\  # or: python -m unittest discover -s tests

# Frontend/Vitest suite (95 tests)
npm test --prefix config

# Full preflight + both suites
.\scripts\verify.ps1

# 23 Acceptance Gates (some require live server)
.\.venv\Scripts\python.exe scripts\run_acceptance_gates.py
```

### 4.5 Extension Build — Always Rebuild After Code Changes

After modifying **any** extension source file (`extension/src/**`, `extension/manifest.json`):
1. Rebuild: `npm run build --prefix config` (or from root with `npm run build`)
2. Reload in Brave: `brave://extensions` → Tweet Intelligence → ↻ (reload icon)
3. Re-verify with CDP if doing automated testing

**The `dist/` directory is what Brave actually runs.** Source changes are invisible until rebuild.

---

## 5. DuckDB — Complete Operational Guide

### 5.1 Connecting (Correct)
```python
# External scripts and agents: NEVER do this while daemon is running:
# BAD: conn = duckdb.connect("data/tweet_intelligence.duckdb")

# CORRECT: use the HTTP API
import httpx
result = httpx.get("http://127.0.0.1:3010/v1/search?q=cold+email").json()
```

### 5.2 Backfill Embeddings (Correct Method)
The file `scripts/backfill_embeddings.py` has two modes:
- `--http` (default, safe): calls `POST http://127.0.0.1:3010/v1/backfill-embeddings` — the daemon computes and writes vectors without releasing its lock.
- `--direct` (UNSAFE while daemon running): opens `.duckdb` directly — **only use when daemon is stopped**.

```powershell
# Correct — while server is running
.\.venv\Scripts\python.exe scripts\backfill_embeddings.py --http
```

### 5.3 Embedding Architecture

Every content insert auto-computes 384-dim vectors:
- `repository.py` → `upsert_tweet()`, `upsert_article()`, `upsert_transcript()` each call `_auto_embed(data, text)`
- `_auto_embed()` calls `EmbeddingEngine.encode(text)` → normalized float32 array → stored in `embeddings` column
- Model: `all-MiniLM-L6-v2` loaded at server startup in `core.py`
- Retrieval: 0.7 semantic cosine + 0.3 keyword reciprocal rank fusion (`search.py`)

**Verify embeddings are populated:**
```python
# Via HTTP (safe while running)
r = httpx.get("http://127.0.0.1:3010/v1/search?q=test")
# Via direct (only when stopped)
conn.execute("SELECT count(*) FROM tweets WHERE embeddings IS NULL").fetchone()  # must be 0
```

### 5.4 Current Live State (as of 2026-09-23)
- **56 tweets**, 3 articles, 1 thread, 25 transcripts, 32 videos, 3 channels tracked
- All rows have 384-dim embeddings (null_count = 0 verified)
- Daemon PID varies per session — always check with `Get-NetTCPConnection -LocalPort 3010`
- Health endpoint: `http://127.0.0.1:3010/health` → `{"ok": true, "ready": true}`
- Status endpoint: `http://127.0.0.1:3010/v1/status` → full state JSON

---

## 6. Extension Behavioral Contracts

### 6.1 Notification Card Click — CRITICAL

**X uses React 18 with synthetic event delegation. Standard `.click()` does NOT trigger navigation.**

```typescript
// WRONG — React 18 ignores this:
notificationCard.click();

// CORRECT — dispatchHumanClick() in extension/src/content/x.ts:
function dispatchHumanClick(el: Element) {
  el.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
  el.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true }));
  el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
}
dispatchHumanClick(notificationCard);
```

The notification card pattern to match: `"New post notifications for [Name] and X others"`
Found via `findNewPostNotificationLink()` in `x.ts`.

### 6.2 Back Navigation from Thread Permalink — CRITICAL

**After visiting a thread status URL (`x.com/[handle]/status/[id]`), `window.history.back()` does NOT reliably trigger React Router navigation in the MV3 isolated world.**

```typescript
// WRONG — breaks React Router in isolated world:
window.history.back();

// CORRECT — click the actual DOM element:
const backBtn = document.querySelector('[data-testid="app-bar-back"]');
backBtn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
// then poll pathname until it returns to /i/timeline
```

### 6.3 Route Transition Detection — Always Poll, Never Fixed Wait

```typescript
// WRONG — fixed waits are unreliable:
await new Promise(r => setTimeout(r, 3000));

// CORRECT — poll until pathname changes:
async function waitForRoute(expected: string, timeoutMs = 8000): Promise<boolean> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (location.pathname.startsWith(expected)) return true;
    await new Promise(r => setTimeout(r, 500));
  }
  return false;
}
```

### 6.4 Timeline Navigation Source — NEVER Direct URL

**Navigating directly to `x.com/i/timeline` (or `x.com/home`) yields 0 tweets.** The SPA only mounts the followed-creator timeline session when navigated to via the notification card click flow.

**The only correct flow:**
1. Ensure `x.com/notifications` is open in Brave Profile 5
2. Call `findNewPostNotificationLink()` → get the card element
3. `dispatchHumanClick(card)` → React router navigates to `/i/timeline`
4. Poll for `/i/timeline` pathname AND the `Posts` heading: `verifyPostsHeading(document) === true`
5. Only then call `collectTimelineTweets()`

### 6.5 Run Now Message Flow

The correct message chain for triggering a collection run:

```
popup.tsx: "Run Now" button
  → chrome.runtime.sendMessage({ type: 'RUN_NOW' })
  → worker.ts: RUN_NOW handler
      → POST http://127.0.0.1:3010/v1/runs (create run record)
      → find or open x.com/notifications tab
      → chrome.tabs.onUpdated: wait for tab status === 'complete'
      → chrome.tabs.sendMessage(tab.id, { type: 'START_X_COLLECTION' })
  → content/x.ts: chrome.runtime.onMessage listener
      → receives 'START_X_COLLECTION'
      → executes full collection: notifications → timeline → scroll → thread → back → repeat
```

### 6.6 Safety Constraints — assertSafeTarget()

`assertSafeTarget()` in `selectors.ts` enforces **21 prohibited interaction selectors**.
These include: likes, retweets, replies, bookmarks, follows, DM buttons, report actions.

- All clicks on the page pass through this check
- Case-insensitive matching (fixed in stress test bug #4)
- **Any automated testing agent must never click social action elements.** The extension never will.

### 6.7 Truncated Tweet Detection

Tweets ending in `…` without a "Show more" button are flagged `content_state = "partial"` and excluded from the batch commit (fixed in stress test bug #5).
Tweets with an inline "Show more" button: the button is clicked, text growth is waited for with DOM settlement checks, then the full text is captured.

---

## 7. FastMCP SSE — 9 Tools

All 9 tools are served at `http://127.0.0.1:3010/sse`:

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

**Verified latencies:** 10.7ms – 62.0ms (all sub-100ms, spec requirement met).

**Claude Desktop config path:** `C:\Users\mohit\AppData\Roaming\Claude\claude_desktop_config.json`
```json
{
  "mcpServers": {
    "YourMemory": { "command": "...", "args": ["http://localhost:3000/sse"] },
    "tweet-intelligence": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:3010/sse"]
    }
  }
}
```
**YourMemory (port 3000) must always be preserved.** Never overwrite the entire config file — only merge/append the `tweet-intelligence` entry.

---

## 8. Live Environment Facts

| Fact | Value |
|---|---|
| Workspace root | `C:\Users\mohit\OneDrive\Documents\Gemini CLI\` |
| Python executable | `.venv\Scripts\python.exe` (interactive) / `.venv\Scripts\pythonw.exe` (daemon) |
| Python base | `C:\Python314` |
| Extension ID | `jfifbdkieikenoclifikagoibdekehpf` |
| Browser | Brave Browser, Profile 5 (`@OverTimeBharat`) |
| CDP endpoint | `127.0.0.1:9222` |
| Core server | `http://127.0.0.1:3010` |
| FastMCP SSE | `http://127.0.0.1:3010/sse` |
| DuckDB file | `data/tweet_intelligence.duckdb` |
| X handle | `@OverTimeBharat` |
| X timeline path | `x.com/i/timeline` (NOT `x.com/home`) |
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

## 9. All 20 Verified Gates (Real-World Stress Test Protocol v2)

All 20 gates passed in live Brave Profile 5 execution. Evidence committed at
`LIVE_REAL_BROWSER_E2E_REPORT.md` and `ACCEPTANCE_REPORT.md`.

| Gate | Description | Status |
|---|---|---|
| G-01 | Zero NULL embeddings across all content types (tweets, articles, transcripts) — 384-dim | ✅ PASSED (null_count=0 verified) |
| G-02 | Notification card click triggers React router navigation to `/i/timeline` | ✅ PASSED (live Brave) |
| G-03 | Timeline mounts with `Posts` heading and visible tweet cards | ✅ PASSED (live Brave) |
| G-04 | Viewport scroll drives progressive tweet loading (page 1 → page 2+) | ✅ PASSED (live Brave) |
| G-05 | Thread back navigation: `[data-testid="app-bar-back"]` DOM click returns to `/i/timeline` | ✅ PASSED (live Brave) |
| G-06 | Show More inline expansion — text growth verified with DOM settlement check | ✅ PASSED (live Brave) |
| G-07 | Overlap checkpoint stop — collection halts on seeing previously-seen tweet IDs | ✅ PASSED (live Brave) |
| G-08 | Settings UI has `max_posts_per_run` and `max_videos_per_channel` inputs | ✅ PASSED |
| G-09 | Popup counters match DuckDB counts; `Next due` shows real time; `Items captured` > 0 | ✅ PASSED (live Brave) |
| G-10 | Library view renders all items on mount; 4 filter tabs work; 150-char snippets; detail modal | ✅ PASSED (live Brave) |
| G-11 | Channel add persists to DuckDB; background auto-sync discovers videos and transcripts | ✅ PASSED (live Brave) |
| G-12 | Settings changes persist to `data/settings.json` and survive tab reload | ✅ PASSED (live Brave) |
| G-14 | Long transcripts (290,179 chars / 315-min video) stored unchunked, retrievable in full | ✅ PASSED |
| G-15 | Settings persistence cross-verified: `max_posts_per_run`, `max_videos_per_channel` | ✅ PASSED (live Brave) |
| G-16 | Diagnostics export produces valid JSON report; DuckDB status shown in Diagnostics view | ✅ PASSED (live Brave) |
| G-17 | All 9 FastMCP SSE tools verified; sub-100ms latency; semantic search returns real ranked results | ✅ PASSED |
| G-18 | Claude Desktop config: `tweet-intelligence` entry present; `YourMemory` preserved | ✅ PASSED |
| G-19 | Run cancellation: `POST /v1/runs/{id}/cancel` → status=interrupted, active_run=null | ✅ PASSED |
| G-20 | DuckDB hot backup: `POST /v1/backup` creates timestamped snapshot in `data/backups/` | ✅ PASSED |

---

## 10. Anti-Patterns — What NOT to Do

These are failures that actually happened during the build or during Codex continuation.
Each one cost significant time. Read all of them.

### ❌ Anti-Pattern 1: Chrome Native Messaging for Backend Startup
**What happened:** Codex attempted to implement Chrome Native Messaging + registry keys to
let the extension's "Start backend" button start the Python daemon. This required binary-framed
stdout, broke when PowerShell printed diagnostics, consumed 30+ minutes of debugging.

**The truth:** The backend is started by `scripts/start.ps1 -Background`. That's it. The
extension does not need to start the backend. If you want it to start on boot, use a Windows
Scheduled Task or `shell:startup` shortcut pointing to `start.ps1 -Background`.

**Rule:** Never implement native messaging, pipe-based IPC, or registry-based host launching
for the backend. The HTTP API at port 3010 is the only correct interface.

### ❌ Anti-Pattern 2: Diagnosing DuckDB Lock as a Permissions/OneDrive Issue
**What happened:** Codex saw `duckdb.IOException: Access is denied` and spent 1+ hour
checking NTFS ACLs, Windows Defender exclusions, OneDrive sync locks, and Restart Manager
queries.

**The truth:** DuckDB on Windows enforces an exclusive single-process lock. If `Access is
denied` appears, the daemon already has the file open. The fix is not to change permissions —
it is to route through `http://127.0.0.1:3010`.

**Diagnostic command:**
```powershell
Get-NetTCPConnection -LocalPort 3010 | Select-Object State, OwningProcess
Get-Process -Id (Get-NetTCPConnection -LocalPort 3010).OwningProcess
```

### ❌ Anti-Pattern 3: Running a Second Daemon While One Is Running
```powershell
# WRONG — causes immediate DatabaseLockError:
python -m tweet_intelligence run-server --port 3010  # while 3010 is already up
```
Always check `http://127.0.0.1:3010/health` first.

### ❌ Anti-Pattern 4: Using window.history.back() in Content Scripts
The X SPA uses React Router in the MV3 isolated world. `window.history.back()` navigates
the browser history stack but does not trigger React Router's internal state. Use
`[data-testid="app-bar-back"]` DOM click instead (see Section 6.2).

### ❌ Anti-Pattern 5: Using Element.click() for Notification Cards
Standard `.click()` does not fire the `pointerdown`/`mousedown` events that React 18 requires
for synthetic event delegation. Use `dispatchHumanClick()` (see Section 6.1).

### ❌ Anti-Pattern 6: Direct URL Navigation to the Timeline
`location.href = 'https://x.com/i/timeline'` or `window.open('https://x.com/i/timeline')`
yields an empty timeline (0 tweets). The followed-creator session only mounts via the
notification card click flow. Never bypass it.

### ❌ Anti-Pattern 7: Writing Standalone Scraping Scripts
The testing agent's job is to verify that the extension automation works — not to write
its own Twitter scraping script (`live_x_automation.py` was built and had to be deleted).
The extension's built-in content script is the automation under test.

### ❌ Anti-Pattern 8: Running `git add -A` at the Workspace Root
The workspace root contains external sub-projects (`build-env`, `AccentMuterApp`, `Backup`,
`reddit-cli`, `sharksight-extension`) that are `.gitignore`d. A recursive `git add -A`
will stall traversing Android SDK directories. Use explicit file paths for commits:
```powershell
git add path/to/specific/file.py
git commit -m "fix: description"
```

### ❌ Anti-Pattern 9: Moving .venv or dist/
See Section 3. Both directories have hardcoded paths that cannot be relocated.

### ❌ Anti-Pattern 10: Assuming Test Fixtures Prove Production Behavior
Gates 8 and 10 in the original 23-gate audit were `PASSED [FIXTURE] / NOTRUN [LIVE]`.
Fixture-based tests passed while live browser execution had real bugs (missing tabs
permission, React click event issue, etc.). Always verify live, not just in unit tests.

### ❌ Anti-Pattern 11: Using Restart Manager to Find DuckDB Lock Holder
`Restart Manager` (via `rstrtmgr.dll`) does not reliably detect headless `pythonw.exe`
processes. Use `Get-NetTCPConnection -LocalPort 3010` instead.

### ❌ Anti-Pattern 12: Running Tests Against Live DuckDB File
```python
# WRONG during server operation:
conn = duckdb.connect("data/tweet_intelligence.duckdb")
conn.execute("SELECT count(*) FROM tweets").fetchone()  # → DatabaseLockError

# CORRECT — use HTTP:
httpx.get("http://127.0.0.1:3010/v1/status").json()["data"]["sources"]["x"]["items_count"]
```

---

## 11. Git Discipline

Every file modification must be committed immediately with an atomic message:
```powershell
git add extension/src/content/x.ts
git commit -m "fix(extension): use dispatchHumanClick for notification card navigation"
```

**Never accumulate untracked mutations.** If something breaks after a change, `git diff`
should show exactly what changed.

Commit format: `type(scope): description`
- Types: `fix`, `feat`, `docs`, `test`, `refactor`, `chore`
- Scopes: `extension`, `backend`, `scripts`, `tests`, `config`

---

## 12. Session Start Checklist

When starting a new session to continue work on this project:

```powershell
# 1. Verify server state
Invoke-RestMethod http://127.0.0.1:3010/health

# 2. If not running, start it
.\scripts\start.ps1 -Background

# 3. Verify DuckDB health
(Invoke-RestMethod http://127.0.0.1:3010/v1/status).data.db.status  # "connected"

# 4. Check git status
git log --oneline -5
git status

# 5. Verify extension is loaded in Brave Profile 5
# Open Brave → brave://extensions → verify jfifbdkieikenoclifikagoibdekehpf is enabled
```

---

## 13. Key Hard-Won Technical Discoveries

These are non-obvious facts discovered during 5+ days of build and live testing:

1. **X notification cards lack standard anchor tags** — They are React-managed `<article>` elements. Navigation only works via the full pointer/mouse event sequence via `dispatchHumanClick()`.

2. **`x.com/i/timeline` vs `x.com/home`** — The followed-creator timeline is `/i/timeline`. The Home tab (`/home`) shows algorithmic content. These are different routes. The notification click always lands on `/i/timeline`.

3. **MiniLM-L6-v2 is CPU-only in this setup** — `all-MiniLM-L6-v2` loads on CPU (no CUDA). Encoding 25 long transcripts takes ~340 seconds of CPU time. Plan accordingly when backfilling.

4. **SentenceTransformer must use `local_files_only=True`** during doctor preflight on machines without internet access, or if the model cache exists locally. Without it, the library will attempt network downloads.

5. **`youtube-transcript-api==1.2.4` is pinned** — newer versions have breaking API changes.

6. **YouTube transcript subprocess isolation** — `youtube_worker.py` runs in an isolated subprocess with a 120-second timeout. The parent process is never blocked by transcript fetch. Error types: `no_captions`, `captions_disabled`, `blocked`, `timeout`.

7. **Long transcripts are stored unchunked** — A 315-minute video transcript (290,179 chars) is stored as a single `text` field in DuckDB without chunking. Search uses embeddings on the full concatenated text. The `get_video_transcript` MCP tool returns the full text.

8. **Channel handle resolution uses OpenGraph fallback** — If the primary YouTube API handle resolution fails, `channels.py` falls back to `og:url` in the page's `<meta>` tags to extract the channel ID.

9. **`DuckDB thread cursor isolation`** — DuckDB connections in this codebase use `threading.RLock` and return `_LockedResult` objects to prevent multi-threaded cursor corruption. Never share a single `duckdb.Connection` across threads without locking.

10. **`npm run build` must run from workspace root** — `vite.config.ts` uses `resolve(__dirname, ...)` relative to `config/`. The build command is: `npm run build --prefix config` or equivalently `npm run build` from the workspace root with a `package.json` symlink.

11. **Extension reload is mandatory after every source edit** — Brave caches the compiled bundle. A code change without `npm run build` + reload is invisible.

12. **The outbox is IndexedDB, not localStorage** — `extension/src/outbox.ts` uses the `idb` library. It survives service worker restarts and browser close/reopen cycles.

13. **`assertSafeTarget()` is case-insensitive** — Selector matching is normalized to lowercase before comparison. A bug where mixed-case selectors bypassed filtering was fixed in stress test bug #4.

---

## 14. Subagent Orchestration Rules

When this project requires subagents:

1. **Set a watchdog timer for every subagent** (90–300 seconds). Never wait idly.
2. **Inspect the subagent's actual transcript steps** on each watchdog trigger. Do not accept the subagent's self-report — read what it actually did.
3. **Adversarially critique** every "PASSED" claim. Ask: "What would need to be true for this to have failed?" and verify that failure mode was actually checked.
4. **Never delegate browser manipulation and code writing to the same subagent** unless necessary. Separation of concerns prevents cross-contamination.
5. **Each subagent must commit its changes atomically** before reporting completion. Untracked mutations are invisible if the subagent terminates unexpectedly.
6. **Straighten out stalling subagents immediately.** If a subagent is doing manual searches instead of observing automation, or writing standalone scripts instead of testing the extension, intervene with an explicit critique and exact corrective instructions.

---

## 15. API Reference (Core HTTP Routes)

Base URL: `http://127.0.0.1:3010`

| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{"ok": true, "ready": true}` |
| GET | `/v1/status` | Full system state (storage, runs, counters, schedule) |
| POST | `/v1/x/batches` | Ingest outbox batch (tweets, threads, articles) |
| POST | `/v1/x/ingest` | Alias for `/v1/x/batches` |
| POST | `/v1/x/content-chunks` | Stage large article chunks (≤128 KiB, SHA-256 verified) |
| GET | `/v1/x/checkpoints` | Get overlap checkpoint tweet IDs (stop condition) |
| GET | `/v1/search` | Semantic + keyword hybrid search |
| POST | `/v1/search` | Same, with JSON body |
| GET | `/v1/channels` | List tracked YouTube channels |
| POST | `/v1/channels` | Add a new channel by handle |
| DELETE | `/v1/channels/{id}` | Soft-remove channel (data retained) |
| GET | `/v1/settings` | Get current settings |
| PUT | `/v1/settings` | Update settings |
| POST | `/v1/runs` | Create a new run record |
| POST | `/v1/runs/{id}/cancel` | Cancel an active run |
| POST | `/v1/backup` | Trigger hot DuckDB backup |
| POST | `/v1/backfill-embeddings` | Backfill NULL embeddings via in-process computation |
| GET | `/v1/diagnostics` | Full system diagnostics JSON |
| GET | `/sse` | FastMCP SSE endpoint (9 MCP tools) |

---

*This file is the authoritative project context for any agent session. If you encounter a*
*situation not covered here, check `ACCEPTANCE_REPORT.md`, `RECURSIVE_TEST_REPORT.md`, and*
*`LIVE_REAL_BROWSER_E2E_REPORT.md` for additional evidence. If a decision contradicts*
*something in this file, this file wins unless Bharat explicitly overrides it.*
