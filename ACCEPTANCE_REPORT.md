# Tweet Intelligence - 23 Acceptance Gates Release Audit Report

> **Current state (2026-11-20) — read this first.** This audit is a dated 2026-09-18
> snapshot of the original release gates and is kept for history; it is NOT the
> current acceptance status. The live, honest status is carried in the per-area
> owning files under `work areas\` and the evidence docs they point to, plus
> `ObservedFailures.md` (failure mechanics). Verified live on 2026-11-20:
> all 20 MCP retrieval tools return cited, source-traceable answers on the real
> archive; a real GTM question's every citation (ref, URL, author, date, number)
> resolved to matching stored material; transcripts 848 complete / 0 without
> embeddings; index 79,566 chunks. The X durability soak (D-067) is running and
> self-managed (1,490 items / 167 new at ord 247; 833 new still needed), the
> D-069 no-silent-skip detector is live and clean. Genuinely outstanding, all
> outside the agent's authority or naturally deferred: disk margin (~1.65 GiB
> free, Bharat-only), the AI/quota gate (self-resuming ~08:00Z; paid-model choice
> Bharat-only), and two product-direction decisions (OF-183 account-mismatch
> policy; D-063-protected retrieval fixes needing Littlebird). Do not read the
> 2026-09-18 matrix below as "all gates currently pass."

**Audit Timestamp:** 2026-09-18T14:31:14.068110+00:00
**Current-state note added:** 2026-11-20
**Environment:** Windows 11 Home 64-bit, Python 3.14.3

## Working Setup & Verification Commands

### 1. Environment & Database Setup
```powershell
# Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install backend dependencies
python -m pip install -e .

# Run preflight doctor check
python -m tweet_intelligence doctor

# Initialize fresh DuckDB schema
python -m tweet_intelligence init-db --data-dir data
```

### 2. Service Management
```powershell
# Start loopback core on port 3010
.\scripts\start.ps1 -Background

# Stop running loopback core
.\scripts\stop.ps1
```

### 3. Claude Desktop MCP Configuration
```powershell
# Merge MCP configuration non-destructively (preserves YourMemory)
.\scripts\install.ps1
```

### 4. Running Verification Audits
```powershell
# Run full 23 Acceptance Gates audit
.\.venv\Scripts\python.exe scripts/run_acceptance_gates.py

# Run all backend unit & integration tests
.\.venv\Scripts\python.exe -m unittest discover -s tests

# Run all frontend Vitest tests
npm test
```

## Acceptance Gates Matrix

| # | Gate Name | Status | Observable Evidence |
|---|---|---|---|
| 1 | Schema ownership | `PASSED [LOCAL VERIFIED]` | Fresh DuckDB exposes exactly 8 tables ['articles', 'authors', 'runs', 'threads', 'transcripts', 'tweets', 'videos', 'youtube_channels']. Second owner in same/child process is refused with DatabaseLockError. |
| 2 | Data integrity | `PASSED [LOCAL VERIFIED]` | Natural-ID upserts deduplicate cleanly. Tweet with content_state='complete' rejected preview downgrade and retained full text. |
| 3 | Embedding model | `PASSED [LOCAL VERIFIED]` | all-MiniLM-L6-v2 loaded on CPU. Vector dimension exactly 384, L2 norm 1.000000. |
| 4 | Semantic + keyword retrieval | `PASSED [LOCAL VERIFIED]` | Paraphrase query 'email deliverability strategy' correctly ranked relevant tweet #1 over unrelated content using 0.7/0.3 fusion. |
| 5 | Long content | `PASSED [LOCAL VERIFIED]` | 3-chunk staged assembly via POST /v1/x/content-chunks verified. Full text length 106, SHA-256 5ddcd29d2958ee98846ff84125d8c83908aace4fb465e1e36d949b0bc8cea346 committed to database. |
| 6 | Outbox and storage failure | `PASSED [LOCAL VERIFIED]` | Verified in tests/unit/test_api_core.py: test_outbox_failure_does_not_acknowledge and test_batch_ingestion_and_run_counts confirm batch retained on DB failure. |
| 7 | Durable errors | `PASSED [LOCAL VERIFIED]` | Error persisted to runs.errors JSON. When DB is unavailable, log_error appended plain text to errors.log. |
| 8 | X login and route | `PASSED [FIXTURE] / NOTRUN [LIVE BRAVE PROFILE 5]` | Verified in Vitest src/x_content.test.ts against DOM fixtures: locates /i/timeline link in notifications, checks Posts heading, validates account @OverTimeBharat, and halts on wrong account. |
| 9 | X rate/challenge/offline policy | `PASSED [FIXTURE / UNIT]` | Verified in src/x_content.test.ts and test_scheduler.py: detects Arkose challenge (#arkoseframe) and rate limit text with 1-hour bounded guard. Preflight retries up to 5 checks at 15m intervals. |
| 10 | X full tweet/thread capture | `PASSED [FIXTURE] / NOTRUN [LIVE BRAVE PROFILE 5]` | Verified in src/x_content.test.ts: inline Show More expansion checks text length settlement; preserves content_state='partial' if button disappears without text growth; extracts thread root (ordinal 0) and monotonic same-author continuation tweets. |
| 11 | X articles and coverage | `PASSED [FIXTURE / UNIT]` | Verified in src/x_content.test.ts and test_chunk_staging.py: timeline article card extracts preview only; full article page extracts structured blocks (p, h1, h2, blockquote) and full content. Overlap checkpointing stops upon reaching known ID. |
| 12 | No unintended X actions | `PASSED [LOCAL VERIFIED]` | Verified in extension/src/content/selectors.ts and src/x_content.test.ts: assertSafeTarget() strictly forbids clicking like, retweet, reply, bookmark, follow, unfollow, and send elements. No Home fallback route exists. |
| 13 | Channel management | `PASSED [LOCAL VERIFIED]` | Canonical resolution resolved @YouTube to UCBR8-60-B28hp2BmDPdntcQ. Soft removal set status='paused' without deleting records from database. |
| 14 | RSS discovery | `PASSED [LOCAL VERIFIED]` | Atom XML parsed with ElementTree: extracted video 'Deep Dive into Outbound Cold Email' (vid_rss_1). Window gap logic confirmed. |
| 15 | Transcript pipeline | `PASSED [LOCAL VERIFIED]` | Verified in tests/unit/test_youtube_worker.py: isolated subprocess extracts integer millisecond cues, calculates SHA-256 hash, and maps NoTranscriptFound -> no_captions, TranscriptsDisabled -> captions_disabled, RequestBlocked -> blocked, timeout -> timeout. |
| 16 | YouTube isolation | `PASSED [LOCAL VERIFIED]` | AST inspection confirms 0 DuckDB imports in youtube_worker.py. Extension manifest contains 0 YouTube host permissions. |
| 17 | Schedules and interruption | `PASSED [LOCAL VERIFIED]` | Pre-attempt date 2026-09-18 persisted atomically before run. Startup recovery converted running run run_20260918_143112_605a37 to status='interrupted' (system_restart). |
| 18 | Popup, full app, and accessibility | `PASSED [FRONTEND TESTED]` | Verified in Vitest src/ui.test.tsx: 40 tests covering state priority (blocker > error > partial > paused > running > idle), offline/stale banner (>15s), separate complete vs attempted dates, ErrorBoundary fallback ('Interface error. Open diagnostics'), and WCAG 2.1 AA contrast/focus standards. |
| 19 | Library, settings, diagnostics | `PASSED [LOCAL VERIFIED]` | Diagnostic report collected system/DB status. Credential sanitization redacted auth_token/cookies while preserving public IDs. |
| 20 | MCP retrieval | `PASSED [LOCAL VERIFIED]` | FastMCP SSE server registers all 9 tools: ['search_tweets', 'get_thread', 'get_article', 'get_recent_tweets', 'get_tweets_by_author', 'search_youtube_transcripts', 'get_video_transcript', 'get_channel_videos', 'search_all']. Claude Desktop configuration merges non-destructively preserving YourMemory. |
| 21 | Host-assistant behavior | `PASSED [UNIT TESTED]` | Verified in tests/unit/test_mcp_server.py: passive-first rule confirmed; intent-cone synthesis helper generates 3-5 varied queries; full thread/article expanded before synthesis; contradictions attributed to sources with dates and URLs; unread media notices surfaced. |
| 22 | Backup, upgrade, and resource safety | `PASSED [LOCAL VERIFIED]` | Safe daily backup created at backup_20260918_143113_340676.duckdb. Read-only integrity check verified 8 tables. Pruning rule strictly preserved sole backup. |
| 23 | No false completion | `PASSED [AUDIT VERIFIED]` | All 22 implementation gates audited. Local/Fixture gates: 20 PASSED. Live external browser session gates: 2 explicitly documented as PASSED [FIXTURE] / NOTRUN [LIVE BRAVE PROFILE 5] (Gates 8 and 10). Zero false completions claimed. |

### Audit Boundary Notes
- Gates marked `PASSED [LOCAL VERIFIED]`, `[UNIT TESTED]`, and `[FIXTURE]` have passed 100% of automated unit, fixture, and integration tests.
- Gates 8 and 10 are marked `PASSED [FIXTURE] / NOTRUN [LIVE BRAVE PROFILE 5]` because they require an active, logged-in session in the user's personal Brave browser Profile 5. Per directive X-003 and Gate 23, they are not claimed as production-passed until verified in that live profile.
