# Tweet Intelligence

> **Local-first intelligence archive and retrieval engine for X (Twitter) bookmarks/feeds and YouTube transcripts, integrated directly into Claude Desktop via Model Context Protocol (MCP) Server-Sent Events (SSE).**

---

## Important Privacy & Data Disclosure

1. **100% Local Archive:** All captured tweets, threads, articles, YouTube video metadata, transcripts, and 384-dimensional vector embeddings are stored locally on your machine in an embedded DuckDB database (`data/tweet_intelligence.duckdb`).
2. **Zero Automated Cloud Uploads:** The local archive does not connect to any external cloud LLM or telemetry service.
3. **MCP Query Disclosure:** When you ask questions in **Claude Desktop** that query Tweet Intelligence via MCP, the specific search results retrieved from your local archive are sent to Anthropic's Claude API to generate the assistant's answer.
4. **Passive Collection Rule:** Storing a tweet, video, or article in your archive proves only that it was collected—it does not imply endorsement, agreement, or adoption.

---

## System Architecture

- **Database:** Single-owner embedded DuckDB with exactly 8 fixed tables (`articles`, `authors`, `runs`, `threads`, `transcripts`, `tweets`, `videos`, `youtube_channels`). No dynamic migration tables, index tables, or schema sprawl.
- **Search Engine:** Hybrid retrieval fusing cosine semantic search (`all-MiniLM-L6-v2`, 384 dimensions) and whole-word keyword matching (`0.7 * semantic + 0.3 * keyword`) with 90-day recency decay.
- **MCP Server:** High-performance FastMCP / MCPServer over Server-Sent Events (SSE) mounted at `http://127.0.0.1:3010/sse`. Keeps the embedding model warm in memory for ~20-30ms search queries, connected to Claude Desktop via `mcp-remote`.
- **Browser Extension:** Brave Manifest V3 extension in dedicated Profile 5. Uses isolated world content scripts, alarms, notifications, and IndexedDB outbox with loopback-only communication.
- **YouTube Pipeline:** Standard Atom XML RSS feeds for video discovery, with transcript fetching isolated in child Python subprocesses (120-second timeout, `youtube-transcript-api 1.2.4`, zero browser automation).
- **Safety & Maintenance:** Safe daily backups verified open in read-only mode before pruning. Strict guarantee: **NEVER prunes the sole verified backup** (Gate 22). Sanitized diagnostic exports (Gate 19).

---

## Required Absolute Commands

Execute all Python commands using the absolute virtual environment executable:

### 1. Preflight System Health Check (Doctor)
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence doctor
```

### 2. Initialize Fresh Database (8 Tables & Default Settings)
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence init-db --data-dir "C:\Users\mohit\OneDrive\Documents\Gemini CLI\data"
```

### 3. Validate X Content Script Parsing Fixtures
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence test-x-fixture
```

### 4. Test YouTube Channel RSS Feed Discovery
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence test-rss --channel-id "UC_x5XG1OV2P6uZZ5FSM9Ttw"
```

### 5. Test Subprocess Video Transcript Extraction
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence test-transcript --video-id "dQw4w9WgXcQ"
```

### 6. Test Temporary DuckDB Creation & Cleanup
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence test-db --temporary
```

### 7. Test MCP SSE Connection & 18 Retrieval Tools
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence test-mcp --sse
```

### 8. Run Core Server (Foreground)
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m tweet_intelligence run-server --port 3010
```

### 9. Run Backend Unit Test Suite (Python stdlib unittest)
```powershell
C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\python.exe -m unittest discover -s tests
```

### 10. Frontend Extension Management
```powershell
npm ci
npm run build
npm test
```

---

## PowerShell Operations Scripts

The `scripts/` directory provides complete automation for Windows 11:

- **`scripts/install.ps1`**: Executes system preflight checks, validates `.venv`, initializes DuckDB, and safely merges MCP configuration into `%APPDATA%\Claude\claude_desktop_config.json` without modifying existing servers like `yourmemory`.
- **`scripts/start.ps1`**: Launches the core loopback server. Supports `-Background` with `pythonw.exe` or foreground with `python.exe`.
- **`scripts/stop.ps1`**: Identifies and stops any server process bound to port 3010, and stops the managed startup task so the stopped state stays stopped.
- **`scripts/restart.ps1`**: Stops, starts the startup task again and waits for a verified ready Core. This is the deliberate-maintenance path; `stop.ps1` alone leaves Core down.
- **`scripts/uninstall.ps1`**: Stops servers and cleans temporary build/staging files while strictly preserving your intelligence database (`tweet_intelligence.duckdb`), backups, and configuration.
- **`scripts/verify.ps1`**: Runs doctor preflight, temporary database test, Python unit test suite, and Vitest test suite.
- **`scripts/package.ps1`**: Builds the extension with Vite into `dist/` and performs Manifest V3 security and structure verification.

---

## MCP Tools Reference (Claude Desktop)

When connected to Claude Desktop via `npx -y mcp-remote http://localhost:3010/sse`, the following 18 tools are exposed:

1. `search_tweets(query, author?, days?, historical=false, limit=50, offset=0)`: Hybrid search across tweets and replies.
2. `get_thread(thread_id)`: Retrieves full chronological thread by thread root ID.
3. `get_article(article_id_or_url)`: Retrieves long-form article by canonical URL or stored ID.
4. `get_recent_tweets(days=7, limit=50, offset=0)`: Lists recent tweets within time window.
5. `get_tweets_by_author(author, days?, limit=50, offset=0)`: Searches tweets by exact handle, display name, or alias.
6. `search_youtube_transcripts(query, channel?, days?, historical=false, limit=50, offset=0)`: Hybrid search across transcribed YouTube videos.
7. `get_video_transcript(video_id)`: Fetches full transcript text and cues for a video.
8. `get_channel_videos(channel, days=30, limit=50, offset=0)`: Lists discovered videos for a channel.
9. `search_all(query, author?, days?, historical=false, limit=50, offset=0)`: Unified cross-source retrieval across tweets, articles, and video transcripts.
10. `research(questions, max_tokens=6000, kind?, author?, days?, per_author=4, prefer_recent=true)`: Token-budgeted evidence pack over the archive; START HERE for any GTM question.
11. `read_source(ref, max_tokens=3000, cursor?)`: Read context around a passage (YouTube output has [mm:ss] markers; cursor pagination).
12. `related_content(ref, max_tokens=4000, per_author=3)`: Similar material to a source already found; excludes the source itself.
13. `list_experts(limit=40)`: Lists archived X authors and YouTube channels with counts and latest dates.
14. `whats_new(days=7, max_tokens=3000)`: Digest of long-form posts, articles and videos added in the last N days.
15. `archive_status()`: Coverage/quality report: counts, non-complete items, missing embeddings, transcript failures, index size.
16. `search(queries, rows_per_query=8, kind?, author?, days?, prefer_recent=true)`: Step 1 of search->choose->pull->narrow; manifest table of contents with NO passage text.
17. `pull(refs, budget=8000)`: Step 3: exact content for many refs in one call under one total token budget.
18. `narrow(refs, question)`: Step 4: re-rank material already in hand against a new sub-question without searching the archive.

---

## Troubleshooting & Diagnostics

- Plain English troubleshooting instructions are located in [`docs/troubleshooting.md`](file:///C:/Users/mohit/OneDrive/Documents/Gemini%20CLI/docs/troubleshooting.md).
- Verbatim host-assistant answer synthesis rules are in [`docs/assistant-instructions.md`](file:///C:/Users/mohit/OneDrive/Documents/Gemini%20CLI/docs/assistant-instructions.md).
- To inspect local diagnostics at runtime, visit `http://127.0.0.1:3010/v1/diagnostics` or run:
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:3010/v1/diagnostics" | ConvertTo-Json -Depth 5
  ```
- To export a sanitized diagnostic snapshot to local disk:
  ```powershell
  Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:3010/v1/diagnostics/export"
  ```
