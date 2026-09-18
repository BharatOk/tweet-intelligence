# Tweet Intelligence - Troubleshooting Guide

Plain English guide for diagnosing and resolving common operational issues in Tweet Intelligence on Windows 11.

---

## 1. Port 3010 Conflicts

### Symptoms
- `scripts/start.ps1` warns: `Port 3010 is already in use`.
- FastAPI fails with `OSError: [WinError 10048] Only one usage of each socket address is normally permitted`.

### Cause
Another instance of Tweet Intelligence or a lingering background `pythonw.exe` process is already listening on loopback port `127.0.0.1:3010`.

### Solution
1. Stop the running server cleanly:
   ```powershell
   powershell -File scripts/stop.ps1
   ```
2. Verify port 3010 is released:
   ```powershell
   Get-NetTCPConnection -LocalPort 3010 -ErrorAction SilentlyContinue
   ```
3. If a lingering process refuses to terminate, find the owning process ID and kill it:
   ```powershell
   Get-Process -Id (Get-NetTCPConnection -LocalPort 3010).OwningProcess | Stop-Process -Force
   ```
4. Restart the server:
   ```powershell
   powershell -File scripts/start.ps1 -Background
   ```

---

## 2. Brave Profile 5 Detection & Setup

### Symptoms
- Preflight doctor displays: `[WARN] Profile 5 not found at default location`.
- Extension does not see your logged-in X (Twitter) session.

### Cause
Tweet Intelligence is designed to run in a dedicated, isolated Brave browser profile (Profile 5) to keep your personal browsing completely separate from automated ingestion.

### Solution
1. Open Brave Browser.
2. Click your profile avatar in the upper-right corner and select **Add** to create a dedicated profile named **Profile 5**.
3. Log into your X account in this profile.
4. Navigate to `brave://extensions/`, enable **Developer mode** (top right toggle), and click **Load unpacked**.
5. Select the `dist/` directory from this project root (`C:\Users\mohit\OneDrive\Documents\Gemini CLI\dist`).
6. If your profile path is in a non-standard location, set the environment variable:
   ```powershell
   $env:BRAVE_PROFILE_PATH = "C:\Users\<username>\AppData\Local\BraveSoftware\Brave-Browser\User Data\Profile 5"
   ```

---

## 3. DuckDB File Locks & Concurrent Access

### Symptoms
- Error: `DatabaseLockError: Resource temporarily unavailable` or `Cannot open file ... file is locked by another process`.

### Cause
DuckDB is an embedded database engine that permits only **one writer process at a time**. The application's `db_owner.py` manages exclusive read/write access under thread locks. If an external tool (such as DBeaver, DuckDB CLI, or VS Code extension) opens `data/tweet_intelligence.duckdb`, the server cannot acquire the database file.

### Solution
1. Close any external database browsers, notebooks, or CLI tools accessing `tweet_intelligence.duckdb`.
2. Do not run parallel Python scripts directly accessing the `.duckdb` file while the core server is running.
3. Access database contents through the core API (`http://127.0.0.1:3010/v1/...`) or MCP tools.
4. If a process crash left a stale lock, run `scripts/stop.ps1`, verify no python process is running, and restart.

---

## 4. Safe Daily Backups & Disk Space Shortages (Gate 22)

### Symptoms
- Doctor or API reports `low_disk_space` or raises `InsufficientDiskSpaceError`.
- Backup creation fails with an alert on available storage.

### Behavior & Guarantees
- Tweet Intelligence executes safe daily backups using atomic checkpoints and temporary file copies.
- Every backup copy is verified by opening in **read-only mode** and inspecting all 8 tables before finalizing.
- **Sole Verified Backup Preservation (X-014 / Gate 22):** The system **NEVER prunes the sole verified backup**, under any configuration or setting, even if `max_backups` is exceeded or set to 0.
- If available disk space is below 50 MB, backups halt cleanly with a clear error rather than corrupting disk storage or deleting valid backups.

### Solution
1. Check available disk space:
   ```powershell
   .venv\Scripts\python.exe -m tweet_intelligence doctor
   ```
2. Free space on drive `C:` or move older manual archive exports to an external storage drive.
3. Verify backups stored in `data/backups/`:
   ```powershell
   Get-ChildItem -Path "data\backups\*.duckdb"
   ```

---

## 5. YouTube RSS Feed & Subprocess Transcripts

### Symptoms
- RSS feed returns 404 or fails to parse.
- Video transcript fetch returns `no_captions`, `timeout`, or `blocked`.

### How It Works
- YouTube channel RSS feeds are fetched using Atom XML over standard HTTPS requests (`https://www.youtube.com/feeds/videos.xml?channel_id=UC...`).
- A failure on one channel never stops or affects other channels.
- Transcripts are retrieved using `youtube-transcript-api` inside an isolated Python subprocess with a strict 120-second timeout.
- If captions are not available, the video status is marked as `no_captions` rather than crashing the ingestion pipeline.

### Solution
- Ensure you provide canonical channel IDs starting with `UC...`. To resolve a channel handle (`@username`) or custom URL, use the channel resolution API:
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:3010/v1/channels/resolve?input_str=@username"
  ```
- If YouTube blocks automated transcript requests temporarily, the scheduler retains the video as `pending` and applies bounded backoff.

---

## 6. MCP SSE Connection & Claude Desktop Integration (Gate 20/21)

### Symptoms
- Claude Desktop does not list Tweet Intelligence tools.
- MCP client logs connection refusal or timeout.

### How It Works
- Protocol: Server-Sent Events (SSE) over HTTP mounted on `http://127.0.0.1:3010/sse`.
- Claude Desktop connects via `npx -y mcp-remote http://localhost:3010/sse`.
- The embedding model (`all-MiniLM-L6-v2`) stays warm in memory inside the FastAPI process on port 3010, executing search queries in ~20-30ms without process spawn overhead.
- **YourMemory Protection:** The installer and MCP configuration helper strictly preserve your existing `yourmemory` server entry in `claude_desktop_config.json`.

### Solution
1. Ensure the core loopback server is running:
   ```powershell
   powershell -File scripts/start.ps1 -Background
   ```
2. Run the MCP test command:
   ```powershell
   .venv\Scripts\python.exe -m tweet_intelligence test-mcp --sse
   ```
3. Check `%APPDATA%\Claude\claude_desktop_config.json` and ensure it contains:
   ```json
   "tweet-intelligence": {
     "command": "npx",
     "args": ["-y", "mcp-remote", "http://localhost:3010/sse"]
   }
   ```
4. Restart Claude Desktop.

---

## 7. Outbox Synchronization & Emergency Errors

### Symptoms
- Extension popup displays pending outbox items that do not decrease.
- Emergency error banner appears in popup.

### How It Works
- Posts captured by the content script are stored in browser IndexedDB (the outbox) until acknowledged by the loopback server.
- If the core server is stopped or restarting, data remains safely buffered in IndexedDB without loss.
- Once the server is running, the background worker automatically flushes the outbox in small batches (up to 128 KiB).
- Emergency errors are cached in `chrome.storage.local` and logged to `data/errors.log`.

### Solution
1. Verify the core server is healthy:
   ```powershell
   Invoke-RestMethod -Uri "http://127.0.0.1:3010/v1/status"
   ```
2. Inspect the emergency error log:
   ```powershell
   Get-Content -Path "data/errors.log" -Tail 20
   ```
3. Export a complete sanitized diagnostic report:
   ```powershell
   Invoke-RestMethod -Uri "http://127.0.0.1:3010/v1/diagnostics" | ConvertTo-Json -Depth 5
   ```
