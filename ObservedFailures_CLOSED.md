# Observed Failures — CLOSED HISTORY (archive)

Fully-closed failures moved verbatim from `ObservedFailures.md` under D-081 rule 3 (counsel 9.5/10, 2026-11-20). These 126 rows are verified FIXED or Merged with commit/evidence pointers; their full diagnostic detail lives in git history (pre-compression commit `80bf9a5` and earlier) and the linked `docs/*EVIDENCE*` files. Nothing here is an active failure. This archive exists so `ObservedFailures.md` is a truthful active-failure ledger; it is fully discoverable and no record was deleted.

| Failure | Status | Next action |
|---|---|---|
| OF-006 — Merged → OF-040 | Merged | resolved (see git history). |
| OF-011 — Diagnostics stale status/errors/runs — independent live reads, cached emergency visibility through transport loss, authoritative supersession and native recovery now verified. | FIXED | resolved (see git history). |
| OF-012 — Merged → OF-005 | Merged | resolved (see git history). |
| OF-016 — Merged → OF-035 | Merged | resolved (see git history). |
| OF-017 — Merged → OF-008 | Merged | resolved (see git history). |
| OF-018 — Merged → OF-005 | Merged | resolved (see git history). |
| OF-019 — Merged → OF-005 | Merged | resolved (see git history). |
| OF-020 — Same-tab BFCache port loss — mounted timeline/reusable owned detail navigation now verified. | FIXED | resolved (see git history). |
| OF-022 — Merged → OF-003 | Merged | resolved (see git history). |
| OF-023 — Stale channel Checked Never — postboot native channel rows now match owner timestamps/status. | FIXED | resolved (see git history). |
| OF-025 — Authored thread boundary/reload/outage traversal — canonical authored-end and bounded recovery live-verified; exceptional scopes remain in linked entries. | FIXED | resolved (see git history). |
| OF-026 - Settings policy shows wrong persisted selection | FIXED | Closed 2026-11-18; the alternate-policy consumer is enforced and tested. Inert mismatch policy split out as OF-183. |
| OF-027 — Merged → OF-030 | Merged | resolved (see git history). |
| OF-028 — Library search falsely empty / overlapping responses | FIXED | Installed 2026-11-19: a stale slower search never overwrites the newer 50-row result, and a rejected search says "Could not load library items (SEARCH_FAILED)" instead of "No matching documents found". |
| OF-029 — Thread filter/empty detail — stored-thread-only candidates and retained-member detail now live-verified. | FIXED | resolved (see git history). |
| OF-030 - Settings account/channel aliases disagree | FIXED | Closed 2026-11-18: every UI alias mirrors to the runtime key, including include_archived_live, and the runtime consumes it. |
| OF-031 - Settings schedule diverges from scheduler / invalid input | FIXED | Closed 2026-11-18: independent per-source due times verified live, DST and malformed-file fallback covered by tests. |
| OF-034 — Capture cap skipped last root — pre-acceptance guard preserves exact configured root limit, last atomic delivery and cleanup; native saved-stop has separate proof. | FIXED | resolved (see git history). |
| OF-035 — Incorrect status date/counters/busy labels — latest attempt, canonical saved total and neutral storage-busy reporting match installed owner. | FIXED | resolved (see git history). |
| OF-037 — Legacy thread snapshots falsely labelled complete | FIXED | Structural snapshots stay partial/nonexhausted; installed Library recapture warnings preserved. |
| OF-038 — Thread semantic noise — model-compatible member scores and measured floor retain paraphrases/reject tested negatives. | FIXED | resolved (see git history). Fresh 2026-12-13: 4 offline tests + live MCP search kind=thread (positive 0.60 vs negative 0.31, WEAK COVERAGE warning). |
| OF-039 — Library remains OFFLINE after Core recovery | FIXED | Installed 2026-11-19: failed Settings mount shows an explicit error plus Retry (no endless loading), Retry recovers the full form, an unsaved draft survives an offline-to-connected transition, and the header reconnects by itself. |
| OF-041 — Blank/preview article marked complete — canonical full body/blocks/authored end verified for direct and quoted sources. | FIXED | resolved (see git history). |
| OF-044 — Media spinner mistaken for source loading — source-scoped settlement excludes player buffering; exact post verified. | FIXED | resolved (see git history). |
| OF-045 — Seen-only viewports falsely exhausted timeline — unchanged-height bottom settlement supports verified200+ traversal. | FIXED | resolved (see git history). |
| OF-046 — Thread bottom budget expired — bounded final settlement verifies actual canonical members/authored end. | FIXED | resolved (see git history). |
| OF-048 - Embedding failure logging raises NameError | FIXED (9d03cf3) | Source survives an encoder outage and the item is named in the run's errors; observe the next natural outage live. |
| OF-049 - Empty source indexed as placeholder/metadata | FIXED (9d03cf3) | Generator removed (empty text can never keep a vector); run one production `backfill-embeddings` to clear legacy placeholder rows. |
| OF-051 — Invalid date for unknown legacy source — honest Unknown date without invented metadata. | FIXED | resolved (see git history). |
| OF-054 — Invalid timezone accepted — shared IANA validation rejects before persistence; installed original settings restored. | FIXED | resolved (see git history). |
| OF-055 — Duplicate MCP @ prefix — normalize formatter prefix only; all nine actual tools retested. | FIXED | resolved (see git history). |
| OF-056 — Unnamed Settings fields — ten label/control associations verified in installed AX. | FIXED | resolved (see git history). |
| OF-057 — Malformed pagination500 — validated inputs return installed400 without storage mutation. | FIXED | resolved (see git history). |
| OF-058 — Invented X account/match — actual preflight identity and handle comparison drive verified mismatch UI. | FIXED | resolved (see git history). |
| OF-059 — Initial batch read escaped failure envelope — structured failure retains IDB; installed retry commits once. | FIXED | resolved (see git history). |
| OF-061 — Re-enable hid unresolved channel error — retained error determines Partial/Idle; all four installed controls retested. | FIXED | resolved (see git history). |
| OF-062 — Missing author alias editor/API — installed save/rejection/cancel/removal and MCP ambiguity/exact resolution verified. | FIXED | resolved (see git history). |
| OF-063 — Document modal focus escaped — focus/wrap/restore survives polling and alias controls in native tests. | FIXED | resolved (see git history). |
| OF-065 - Embedding tuple becomes inconsistent during model outage recapture | FIXED (9d03cf3) | Tuple written or cleared whole; invariant pinned across tweet/article/transcript by `test_embedding_recap`. |
| OF-067 - Hidden Overview retains old status and queue count | FIXED | Installed reversed response order and popup hidden-to-visible freshness verified; busy-ACK/navigation branches already PASS. |
| OF-068 — Error writers omitted occurrence fields/duplicates — common write normalization merges identity and preserves resolved history. | FIXED | resolved (see git history). |
| OF-069 — Setup queried unloaded X document — read only mounted documents; explicit Open X and account recovery verified. | FIXED | resolved (see git history). |
| OF-072 — Unnamed responsive navigation — labelled five route buttons verified in installed AX/native navigation. | FIXED | resolved (see git history). |
| OF-073 — Acceptance CLI invented passes — execute actual suites/propagate exit; default NOTRUN, bounded audit passes. | FIXED | resolved (see git history). |
| OF-074 — MCP rejected days=null — optional cutoff preserves complete installed all-history paging. | FIXED | resolved (see git history). |
| OF-075 — Channel summaries OOM at bounded DB memory — separated scalar/nested projections preserve complete installed pages. | FIXED | resolved (see git history). |
| OF-076 — Universal tweet/thread duplicates — canonical family dedup before ranking/paging, installed owner/SSE/Library verified. | FIXED | resolved (see git history). |
| OF-077 — Thread search hid unread media — retained root/member flags now match installed owner/SSE/Library. | FIXED | resolved (see git history). |
| OF-078 — Oversized delivery exceeded HTTP limit — chunk/hash whole atomic envelope; actual collector four-chunk lost-ACK, retained IndexedDB and native failed/successful Retry verified. | FIXED | resolved (see git history). |
| OF-079 — Canonical RSS root omitted UC prefix — normalize only proven canonical link/author identity; real feeds/coordinator verified. | FIXED | resolved (see git history). |
| OF-081 - Complete transcript hides failed semantic indexing | FIXED (9d03cf3) | Same rule on the X batch path; observe the next natural encoder outage. |
| OF-082 — Transcript badge followed another fetch — retained-track content state separated from acquisition warning. | FIXED | resolved (see git history). |
| OF-083 — Search projection exhausted DuckDB bound —8-track-key projection preserves installed responses/concurrency at256MB. | FIXED | resolved (see git history). |
| OF-085 — Transcript rendered all cues —200-cue paging verifies all16668source cues/links without truncating parent. | FIXED | resolved (see git history). |
| OF-086 — Library omits planned author/date/status filters | FIXED | Installed 2026-11-19 on a naturally ambiguous author (`chris` → @chrislevan, @chrislevan24): the alert offers the candidates instead of claiming a load failure, and every Library filter control now has an accessible name. |
| OF-087 — Exact-video success cleared full-channel warning — scoped completion preserves unrelated channel status/full-success time. | FIXED | resolved (see git history). |
| OF-088 — Retrieval ties depended on physical order — stable source/kind tie keys preserve installed pre/post-compaction responses. | FIXED | resolved (see git history). |
| OF-092 — Selected normal text contrast failed — installed shared palette ratios meet requirement for repaired scope. | FIXED | resolved (see git history). |
| OF-095 - Form input boundaries fail control contrast | FIXED | Measured on the built stylesheet Brave loads: control boundary 7.54:1, focus 5.21:1, requirement 3:1. |
| OF-096 — Merged → OF-033 | Merged | resolved (see git history). |
| OF-097 - Missing local HTTP/MCP trust boundary | FIXED | Closed 2026-11-18: six HTTP cases plus /sse reject foreign origins and forged Hosts with FORBIDDEN_ORIGIN; local and extension origins allowed. |
| OF-098 — Configuration loss on transient read failure | FIXED | Installed 2026-11-19: a live transient failure and a corrupt-config 500 each show the reason plus Retry with zero inputs, so no default is substituted; Retry restores the stored config and Core's settings JSON is unchanged. |
| OF-100 — Article block style mismatch | FIXED | Installed 2026-11-19 on a real archived article: 39 stored h1/h2 blocks rendered as 39 bold 15px headings, 13 stored blockquotes rendered with the accent left border, body at 13px. Fresh 2026-12-13: article 2122007143432003761, 263 blocks 1:1 (39 headings h1:14+h2:25, 13 blockquotes, 126 p, 85 li). |
| OF-102 - MCP blocks async transport - an 8.1 s six-query MCP `search` over SSE kept `/health` at median 3 ms (max 200 ms) and `/v1/status` at median 3 ms with 0 errors. | FIXED | evidence: docs/CLAUDE-RELIABILITY-REVIEW.md. |
| OF-103 - Working-directory-dependent archive - project root from `__file__`, pointer-selected archive, relative pointer anchored to the installation, no fallback on an invalid/unavailable pointer; changed-cwd launch resolves the real archive and creates no stray one. | FIXED | evidence: docs/CLAUDE-RELIABILITY-REVIEW.md. |
| OF-107 — Standalone maintenance errors hidden — Diagnostics now renders independent errors.log failures and the recovered verified-backup date. | FIXED | resolved (see git history). |
| OF-109 — Driverless X Retry/early error clear — worker dispatch with Core guard reaches actual atomic source storage. | FIXED | resolved (see git history). |
| OF-110 — Stale/wrong-profile execution — pin context and verify actual script bytes; current loaded profile natively reloaded from migrated dist. | FIXED | resolved (see git history). |
| OF-112 — Late X network reply emits stale emergency error — closed/cancelled reporters suppress late alerts while real active-report failures remain visible. | FIXED | resolved (see git history). |
| OF-113 — Reload accepted an old document or missed its receiver — require replacement document identity plus idempotent receiver registration; installed recovery and original-source end reproduction pass. | FIXED | resolved (see git history). |
| OF-114 — Restored extension view unreadable — typed navigation of same owned target restores verified management/app access. | FIXED | resolved (see git history). |
| OF-115 — Whole-page resources blocked mounted X — main-frame interactive/complete readiness allows verified downstream collection. | FIXED | resolved (see git history). |
| OF-117 — Tall article exhausted thread scroll passes — advance past retained root body, verify actual authored continuation/end. | FIXED | resolved (see git history). |
| OF-118 — Article widgets replaced authored text — semantic code/Draft/image/video descriptions exactly match full stored article. | FIXED | resolved (see git history). |
| OF-119 — Cancelled orphan left an owned X tab — acknowledged cancellation now cleans persisted same-session/window X tabs; rejection/ownership guards verified. | FIXED | resolved (see git history). |
| OF-122 — Pause raced loading documents — preflight latch and missing-listener reinjection hold real replacement DOM; same-run Resume dispatch and Stop cleanup verified. | FIXED | resolved (see git history). |
| OF-124 — Quoted article waited for reply-page bottom — authored-body settlement yields exact installed parent/article storage. | FIXED | resolved (see git history). |
| OF-125 — X Retry aborted on busy receipt — bounded retry only explicit retryable storage busy, native linked continuation verified. | FIXED | resolved (see git history). |
| OF-126 — Refresh required missing exact anchor — durable seen-ID dedup preserves roots/counts and captures unseen/reordered cards. | FIXED | resolved (see git history). |
| OF-128 — Lost owned detail locator — persist before attach/navigation; verified same-run restart/continuation closes owned tabs only. | FIXED | resolved (see git history). |
| OF-130 — Failed Core Stop lost intent — persist owned cancellation before dispatch, reconcile it before paused recovery; native preflight/article Stop, worker replacement and no later delivery verified. | FIXED | resolved (see git history). |
| OF-131 — Diagnostics failures hid Stop — retain last-known controls, report unavailable receipts, recover and remove terminal controls; native failure/Stop/recovery verified. | FIXED | resolved (see git history). |
| OF-132 — Article masked quoted thread intent — honor visible thread intent alongside article intent; native eight-record nested capture, full article and production restoration verified. | FIXED | resolved (see git history). |
| OF-133 — Numeric drafts became defaults — preserve drafts and native bounds/required/step validity; invalid Save sends no settings request, valid cap persists/controls collector and original preferences restore. | FIXED | resolved (see git history). |
| OF-134 — New X delivery commits after acknowledged Stop | FIXED | Commit fences reject new cancelled-run delivery; receipt replay and explicit manual Retry preserve full source/staging identity. |
| OF-137 - Repository interprets literal source prose as JSON - installed HTTP+UI projection verified: prose round-trips as strings, structured stays structured, no stored bytes changed; UI clean_text display derivative noted. | FIXED | evidence: docs/X-SOURCE-PROJECTION-NOV12.json.. |
| OF-143 - MCP thread retrieval ignores stored membership/order | FIXED | Closed 2026-11-18 on installed MCP: stored order returned exactly on 5- and 11-member threads. |
| OF-144 - Legacy stdio bypasses Core retrieval/ownership contracts | FIXED | Closed 2026-11-18 on installed bridge: identical schemas/results to SSE, no archive opened, explicit error on dead port. |
| OF-145 - Cross-kind search scores incompatible model vectors | FIXED | Closed 2026-11-18/19 on live MCP: five kinds in one manifest with sane ranks; nonsense queries now carry an explicit WEAK COVERAGE line. |
| OF-146 - Standalone backfill falls back to direct live-file access | FIXED | Closed 2026-11-18 on installed CLI: dead port and live-listener branches both refuse with exit 1, no archive opened; route is real (405 on GET). |
| OF-151 — Channel-list read failures look like an empty archive | FIXED | Installed 2026-11-19: initial failure shows an explicit unreachable alert plus Retry with 19 rows retained; Retry recovers in one click; a failed refresh keeps rows; a stale slower read never overwrites the newer list. |
| OF-152 — Local Diagnostics reads hid independent results — each read owns its status; installed count failure/pending callback, server recheck, error recovery and truthful export verified. | FIXED | resolved (see git history). |
| OF-153 — Channel manager and onboarding silently stop at the first page | FIXED | Installed 2026-11-19: a synthetic two-page total of 60 renders all 60 with both ends visible; a missing second page is reported as incomplete with Retry and prior rows kept. |
| OF-154 — Failed status counts masquerade as a healthy empty archive | FIXED | Installed 2026-11-19: 400 rapid samples mid-drain gave 275 storage_busy responses, every one carrying status_observed_at and a non-empty archive, plus 125 healthy reads with real counts. |
| OF-155 — Offline tests contacted acquisition — mock the actual requests feed transport and provide deterministic feed input for real concurrent channel writes. | FIXED | resolved (see git history). Fresh 2026-12-13: 5 passed, mocked RSS transport, no acquisition contact. |
| OF-156 — Disposable gate omitted recorded DOM — include the referenced fixture; unchanged extraction/end assertions pass offline. | FIXED | resolved (see git history). Fresh 2026-12-13: 2 backend + 32/32 Vitest recorded DOM fixtures PASS. |
| OF-158 — Paused YouTube restart lost manual hold — retain same paused row and rebuild its driver; installed restart/native Resume/re-Pause preserve counts and queue. | FIXED | resolved (see git history). |
| OF-159 — Manual backup false timeout — explicit backup waits for completion; lost replies report an unconfirmed outcome, with native long-wait/success/lost-response proof. | FIXED | resolved (see git history). |
| OF-160 — Merged → OF-123 | MERGED | resolved (see git history). |
| OF-161 — Optional checkpoint rejected by concurrent UPDATE — existing finish preserves durable COMMIT/WAL; exact contention, abrupt reopen and installed successful run verified. | FIXED | resolved (see git history). |
| OF-162 — Malformed/HTTP-rejected success trusted — strict response envelopes preserve retained source; native read/direct/staged rejection and exact IDB/popup recovery verified. | FIXED | resolved (see git history). |
| OF-163 — Offline harness duplicated repository modules — guard-only PYTHONPATH preserves one namespace; unchanged responsiveness and full backend suite pass. | FIXED | resolved (see git history). Fresh 2026-12-13: 5 passed, guard-only PYTHONPATH. |
| OF-164 - Recovered queue hid partial X continuation - explicit X-only collection Retry preserves prefix/counters; native app and popup successors/source readback verified. | FIXED | resolved (see git history). |
| OF-165 - Library search author filter stays ambiguous for the exact suggested candidate | FIXED | fixed in 211515187516. |
| OF-166 - X quoted-post detail capture failure terminates the run | FIXED | Tall-article scroll budget now scales to the remaining distance. Live-verified 2026-11-18: the @coldemailchris article that failed four times is stored complete (35,787 chars, 639 blocks, authored closing line) in run_20261118_154114_a219b8. |
| OF-167 - Attention banner counts all historical unresolved errors - current-run actionable counts now live (3 vs 1885 historical rows). | FIXED | evidence: docs/INDEXING-RECOVERY-LIVE-OCT11.json. |
| OF-168 - Error-card Retry no-op for failed scheduled runs | FIXED | fixed in 212133103756. |
| OF-169 - Library search 500s on a large archive - semantic scoring now reads the in-memory chunk index instead of the nested vector column; live all/tweet/thread/article/transcript return semantic scores. | FIXED | resolved (see git history). |
| OF-170 - Backup snapshot 500s on a large archive - batches halve after a vector-allocation OOM and the pool is reclaimed between them; live snapshot of the 954MB archive verifies in 283s. | FIXED | resolved (see git history). |
| OF-171 - LLM "Test connection" 400 "contents is not specified" - the test now sends the `test` layer's real text body; live provider answers about quota/availability instead of a missing body. | FIXED | resolved (see git history). |
| OF-172 - LLM queue ignored the provider's own backoff on 429 - `retryDelay`/"retry in" now sets the retry time; live queue went quiet for 3h+ after the quota burst instead of retrying every 15 minutes. | FIXED | resolved (see git history). |
| OF-173 - Transcript search silently lost every semantic score - per-term freshness signature plus explicit rewrite invalidation; live kind=transcript returns real `semantic_similarity`. | FIXED | resolved (see git history). |
| OF-174 - Abandoned backup attempts leaked DuckDB spill directories - stale-attempt cleanup called `unlink` on a directory and never removed it; it now removes directories too, live-verified. | FIXED | resolved (see git history). |
| OF-175 - One unverifiable thread member still terminates the whole X run - the reusable detail tab failed to navigate within a fixed 10s window on a quoted-thread member and the run terminalized (71 saved / 1 failed) instead of delivering a marked partial. | FIXED at the run finalizer | fixed in d40ba7a. |
| OF-177 - A provider-wide 429 became 1,282 per-row parks, with no circuit breaker and no attempt ceiling - the queue honours the provider's `retryDelay` per row (OF-172, correct) but has no concept of "the provider is down", so one global limit parks every item independently; `*_attempts` is incremented and never read, and a transcript over `max_input_chars` is expressed as a 30-day retry rather than a terminal rejection. | FIXED (`e8b75a3`) | Live gate: the 03:00 EST wake must turn 1,282 parks into one gate, not a second stampede. |
| OF-178 - A NULL timestamp cutoff silently hid every row written after an empty index build - `_refresh_table` takes the incremental path when `max(ts)` is NULL, and `>= NULL` selects nothing while the new signature is still stored as seen, so the rows stay invisible until the 30-minute full rebuild (19 of 25 trials lost the first row). | FIXED | evidence: docs/MERGE-PROPOSAL-llm-index.md. |
| OF-179 - A cold index build runs out of memory on the transcripts freshness check, so every query answers SEARCH UNAVAILABLE - the `chunk_spans` JSON backstop needs ~169 MiB of operator memory and the 244 MiB ceiling is consumed before its 16 MiB allocation; evict-then-retry cannot free operator memory, so both attempts fail. | FIXED | evidence: docs/INDEX-OOM-EVIDENCE.txt. |
| OF-180 - The queue served the 314 un-batchable videos before the ~1,300 text rows that cost 11 requests, so under a scarce daily quota every post, thread and article an agent reads stays a placeholder for ~16 days while the cheapest, highest-coverage work waits behind it. | FIXED (`next_llm_job` reordered) | Live gate: the 03:00 EST wake must show short/long batches first and boxes last. |
| OF-176 — Every memory-answer comes from YouTube; tweets and articles never rank | FIXED | evidence: docs/TRANSFORMATION-MAP.md. |
| OF-181 — No setting on the Settings page could ever be saved | FIXED | fixed in 6f48a34. |
| OF-182 — PUT /v1/settings returned a different shape than GET, and the interface crashed rendering it | FIXED | fixed in 6f48a34. |
| OF-053 - Backup pruning and error reporting | FIXED | Fresh 2026-12-13: byte-exact backup_20261213_050837_079802.duckdb 670,314,496 B == last_verified_backup.json, 3 backups (cap 7). Moved from active ledger Wave 1b. |
| OF-183 - The Account Mismatch Policy setting changes nothing | FIXED | Fresh 2026-12-13 live: all 3 policies (strict_match, warn_only, visible_on_demand) verified live in OverviewTab banner; config restored to @OverTimeBharat / visible_on_demand; capture block unchanged. Commit ee65330. |
| OF-184 - A self-paused X run silently blocks every later Run now with no user-visible Resume path | FIXED | Fresh 2026-12-13 live: Pause then RUN_NOW returned coalesced:true, needs_explicit_resume:true; Resume X collection banner shown; Resume cleared alert and continued same run run_20261213_091452_6585ae. Commit ee65330. |
| OF-198 - No dedicated third LLM layer / opencode-CLI backlog path | FIXED | Fresh 2026-12-13 live: Core restarted via scripts/restart.ps1; TI_LIVE_LLM_TEST=1 10/10 pass; opencode/big-pickle + opencode/iceman-free verified in OpenCode session_v2; per-layer opencode routing landed. Commit ee65330. |
| OF-033 - Core responsiveness during storage and logging | FIXED | Fresh 2026-12-13 Wave 2: /v1/search all-kind warm median 8.327s (tweet 0.373s, article 0.232s, thread 3.571s, youtube 9.297s residual), well under the 30s UI timeout; /health pump during a 9.47s search 79/79 HTTP 200 (p50 3.8ms, p95 74.2ms, max 275.8ms). Fix commit e861d0b (indexed scoring generalized to tweets/articles/threads). Moved from active ledger Wave 2b. |
