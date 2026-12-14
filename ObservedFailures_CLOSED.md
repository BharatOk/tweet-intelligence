# Observed Failures — CLOSED HISTORY (archive)

Fully-closed failures moved verbatim from `ObservedFailures.md` under D-081 rule 3 (counsel 9.5/10, 2026-11-20). These 148 rows are verified FIXED or Merged with commit/evidence pointers; their full diagnostic detail lives in git history (pre-compression commit `80bf9a5` and earlier) and the linked `docs/*EVIDENCE*` files. Nothing here is an active failure. This archive exists so `ObservedFailures.md` is a truthful active-failure ledger; it is fully discoverable and no record was deleted.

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
| OF-035 — Incorrect status date/counters/busy labels — latest attempt, canonical saved total and neutral storage-busy reporting match installed owner. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: UI labels verified live in Brave. |
| OF-037 — Legacy thread snapshots falsely labelled complete | FIXED | Structural snapshots stay partial/nonexhausted; installed Library recapture warnings preserved. |
| OF-038 — Thread semantic noise — model-compatible member scores and measured floor retain paraphrases/reject tested negatives. | FIXED | resolved (see git history). Fresh 2026-12-13: 4 offline tests + live MCP search kind=thread (positive 0.60 vs negative 0.31, WEAK COVERAGE warning). |
| OF-039 — Library remains OFFLINE after Core recovery | FIXED | Installed 2026-11-19: failed Settings mount shows an explicit error plus Retry (no endless loading), Retry recovers the full form, an unsaved draft survives an offline-to-connected transition, and the header reconnects by itself. |
| OF-041 — Blank/preview article marked complete — canonical full body/blocks/authored end verified for direct and quoted sources. | FIXED | resolved (see git history). |
| OF-044 — Media spinner mistaken for source loading — source-scoped settlement excludes player buffering; exact post verified. | FIXED | resolved (see git history). |
| OF-045 — Seen-only viewports falsely exhausted timeline — unchanged-height bottom settlement supports verified200+ traversal. | FIXED | resolved (see git history). |
| OF-046 — Thread bottom budget expired — bounded final settlement verifies actual canonical members/authored end. | FIXED | resolved (see git history). |
| OF-048 - Embedding failure logging raises NameError | FIXED (9d03cf3) | Source survives an encoder outage and the item is named in the run's errors; observe the next natural outage live. Fresh 2026-12-13 Wave 6: test_embedding_path_of048.py 5 passed (deterministic simulated-outage; Trigger-A caveat recorded in Batch 25). |
| OF-049 - Empty source indexed as placeholder/metadata | FIXED (9d03cf3) | Generator removed (empty text can never keep a vector); run one production `backfill-embeddings` to clear legacy placeholder rows. |
| OF-051 — Invalid date for unknown legacy source — honest Unknown date without invented metadata. | FIXED | resolved (see git history). |
| OF-054 — Invalid timezone accepted — shared IANA validation rejects before persistence; installed original settings restored. | FIXED | resolved (see git history). |
| OF-055 — Duplicate MCP @ prefix — normalize formatter prefix only; all nine actual tools retested. | FIXED | resolved (see git history). |
| OF-056 — Unnamed Settings fields — ten label/control associations verified in installed AX. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 6: #/settings CDP AXTree 29/29 controls non-ignored with matching axName (10 SettingsView + 17 LlmSettingsCard). |
| OF-057 — Malformed pagination500 — validated inputs return installed400 without storage mutation. | FIXED | resolved (see git history). |
| OF-058 — Invented X account/match — actual preflight identity and handle comparison drive verified mismatch UI. | FIXED | resolved (see git history). |
| OF-059 — Initial batch read escaped failure envelope — structured failure retains IDB; installed retry commits once. | FIXED | resolved (see git history). |
| OF-061 — Re-enable hid unresolved channel error — retained error determines Partial/Idle; all four installed controls retested. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5: channels leg + UI re-enable verified. |
| OF-062 — Missing author alias editor/API — installed save/rejection/cancel/removal and MCP ambiguity/exact resolution verified. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: author alias/MCP resolution verified. |
| OF-063 — Document modal focus escaped — focus/wrap/restore survives polling and alias controls in native tests. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: modal focus trap/wrap/restore verified. |
| OF-065 - Embedding tuple becomes inconsistent during model outage recapture | FIXED (9d03cf3) | Tuple written or cleared whole; invariant pinned across tweet/article/transcript by `test_embedding_recap`. |
| OF-067 - Hidden Overview retains old status and queue count | FIXED | Installed reversed response order and popup hidden-to-visible freshness verified; busy-ACK/navigation branches already PASS. Fresh 2026-12-13 Wave 5-P2: hidden Overview counts refresh verified. |
| OF-068 — Error writers omitted occurrence fields/duplicates — common write normalization merges identity and preserves resolved history. | FIXED | resolved (see git history). |
| OF-069 — Setup queried unloaded X document — read only mounted documents; explicit Open X and account recovery verified. | FIXED | resolved (see git history). |
| OF-072 — Unnamed responsive navigation — labelled five route buttons verified in installed AX/native navigation. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: labelled responsive navigation verified. |
| OF-073 — Acceptance CLI invented passes — execute actual suites/propagate exit; default NOTRUN, bounded audit passes. | FIXED | resolved (see git history). |
| OF-074 — MCP rejected days=null — optional cutoff preserves complete installed all-history paging. | FIXED | resolved (see git history). |
| OF-075 — Channel summaries OOM at bounded DB memory — separated scalar/nested projections preserve complete installed pages. | FIXED | resolved (see git history). |
| OF-076 — Universal tweet/thread duplicates — canonical family dedup before ranking/paging, installed owner/SSE/Library verified. | FIXED | resolved (see git history). |
| OF-077 — Thread search hid unread media — retained root/member flags now match installed owner/SSE/Library. | FIXED | resolved (see git history). |
| OF-078 — Oversized delivery exceeded HTTP limit — chunk/hash whole atomic envelope; actual collector four-chunk lost-ACK, retained IndexedDB and native failed/successful Retry verified. | FIXED | resolved (see git history). |
| OF-079 — Canonical RSS root omitted UC prefix — normalize only proven canonical link/author identity; real feeds/coordinator verified. | FIXED | resolved (see git history). |
| OF-081 - Complete transcript hides failed semantic indexing | FIXED (9d03cf3) | Same rule on the X batch path; observe the next natural encoder outage. |
| OF-082 — Transcript badge followed another fetch — retained-track content state separated from acquisition warning. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: transcript badge/track state verified. |
| OF-083 — Search projection exhausted DuckDB bound —8-track-key projection preserves installed responses/concurrency at256MB. | FIXED | resolved (see git history). |
| OF-085 — Transcript rendered all cues —200-cue paging verifies all16668source cues/links without truncating parent. | FIXED | resolved (see git history). |
| OF-086 — Library omits planned author/date/status filters | FIXED | Installed 2026-11-19 on a naturally ambiguous author (`chris` → @chrislevan, @chrislevan24): the alert offers the candidates instead of claiming a load failure, and every Library filter control now has an accessible name. |
| OF-087 — Exact-video success cleared full-channel warning — scoped completion preserves unrelated channel status/full-success time. | FIXED | resolved (see git history). |
| OF-088 — Retrieval ties depended on physical order — stable source/kind tie keys preserve installed pre/post-compaction responses. | FIXED | resolved (see git history). |
| OF-092 — Selected normal text contrast failed — installed shared palette ratios meet requirement for repaired scope. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: styles.css contrast fixed (.btn-primary 6.04:1-6.98:1, .hero-cta 6.04:1-7.88:1 Light and Dark). |
| OF-095 - Form input boundaries fail control contrast | FIXED | Measured on the built stylesheet Brave loads: control boundary 7.54:1, focus 5.21:1, requirement 3:1. Fresh 2026-12-13 Wave 5-P2: styles.css fixed (.form-input border 3.98:1 Light, 3.50:1 Dark). |
| OF-096 — Merged → OF-033 | Merged | resolved (see git history). |
| OF-097 - Missing local HTTP/MCP trust boundary | FIXED | Closed 2026-11-18: six HTTP cases plus /sse reject foreign origins and forged Hosts with FORBIDDEN_ORIGIN; local and extension origins allowed. |
| OF-098 — Configuration loss on transient read failure | FIXED | Installed 2026-11-19: a live transient failure and a corrupt-config 500 each show the reason plus Retry with zero inputs, so no default is substituted; Retry restores the stored config and Core's settings JSON is unchanged. |
| OF-100 — Article block style mismatch | FIXED | Installed 2026-11-19 on a real archived article: 39 stored h1/h2 blocks rendered as 39 bold 15px headings, 13 stored blockquotes rendered with the accent left border, body at 13px. Fresh 2026-12-13: article 2122007143432003761, 263 blocks 1:1 (39 headings h1:14+h2:25, 13 blockquotes, 126 p, 85 li). |
| OF-102 - MCP blocks async transport - an 8.1 s six-query MCP `search` over SSE kept `/health` at median 3 ms (max 200 ms) and `/v1/status` at median 3 ms with 0 errors. | FIXED | evidence: docs/CLAUDE-RELIABILITY-REVIEW.md. |
| OF-103 - Working-directory-dependent archive - project root from `__file__`, pointer-selected archive, relative pointer anchored to the installation, no fallback on an invalid/unavailable pointer; changed-cwd launch resolves the real archive and creates no stray one. | FIXED | evidence: docs/CLAUDE-RELIABILITY-REVIEW.md. |
| OF-107 — Standalone maintenance errors hidden — Diagnostics now renders independent errors.log failures and the recovered verified-backup date. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: Diagnostics independent errors.log verified. |
| OF-109 — Driverless X Retry/early error clear — worker dispatch with Core guard reaches actual atomic source storage. | FIXED | resolved (see git history). |
| OF-110 — Stale/wrong-profile execution — pin context and verify actual script bytes; current loaded profile natively reloaded from migrated dist. | FIXED | resolved (see git history). |
| OF-112 — Late X network reply emits stale emergency error — closed/cancelled reporters suppress late alerts while real active-report failures remain visible. | FIXED | resolved (see git history). |
| OF-113 — Reload accepted an old document or missed its receiver — require replacement document identity plus idempotent receiver registration; installed recovery and original-source end reproduction pass. | FIXED | resolved (see git history). |
| OF-114 — Restored extension view unreadable — typed navigation of same owned target restores verified management/app access. | FIXED | resolved (see git history). |
| OF-115 — Whole-page resources blocked mounted X — main-frame interactive/complete readiness allows verified downstream collection. | FIXED | resolved (see git history). |
| OF-117 — Tall article exhausted thread scroll passes — advance past retained root body, verify actual authored continuation/end. | FIXED | resolved (see git history). |
| OF-118 — Article widgets replaced authored text — semantic code/Draft/image/video descriptions exactly match full stored article. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 6: article 2122007143432003761 in #/library modal 263/263 blocks 1:1 (39 headings, 13 blockquotes, 211 regular, 0 empty). |
| OF-119 — Cancelled orphan left an owned X tab — acknowledged cancellation now cleans persisted same-session/window X tabs; rejection/ownership guards verified. | FIXED | resolved (see git history). |
| OF-122 — Pause raced loading documents — preflight latch and missing-listener reinjection hold real replacement DOM; same-run Resume dispatch and Stop cleanup verified. | FIXED | resolved (see git history). |
| OF-124 — Quoted article waited for reply-page bottom — authored-body settlement yields exact installed parent/article storage. | FIXED | resolved (see git history). |
| OF-125 — X Retry aborted on busy receipt — bounded retry only explicit retryable storage busy, native linked continuation verified. | FIXED | resolved (see git history). |
| OF-126 — Refresh required missing exact anchor — durable seen-ID dedup preserves roots/counts and captures unseen/reordered cards. | FIXED | resolved (see git history). |
| OF-128 — Lost owned detail locator — persist before attach/navigation; verified same-run restart/continuation closes owned tabs only. | FIXED | resolved (see git history). |
| OF-130 — Failed Core Stop lost intent — persist owned cancellation before dispatch, reconcile it before paused recovery; native preflight/article Stop, worker replacement and no later delivery verified. | FIXED | resolved (see git history). |
| OF-131 — Diagnostics failures hid Stop — retain last-known controls, report unavailable receipts, recover and remove terminal controls; native failure/Stop/recovery verified. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: Diagnostics failure retains Stop controls verified. |
| OF-132 — Article masked quoted thread intent — honor visible thread intent alongside article intent; native eight-record nested capture, full article and production restoration verified. | FIXED | resolved (see git history). |
| OF-133 — Numeric drafts became defaults — preserve drafts and native bounds/required/step validity; invalid Save sends no settings request, valid cap persists/controls collector and original preferences restore. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5-P2: numeric drafts/bounds/save verified. |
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
| OF-158 — Paused YouTube restart lost manual hold — retain same paused row and rebuild its driver; installed restart/native Resume/re-Pause preserve counts and queue. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 6: test_youtube_run_controls.py 40 passed (paused-restart + pause-during-embedding). |
| OF-159 — Manual backup false timeout — explicit backup waits for completion; lost replies report an unconfirmed outcome, with native long-wait/success/lost-response proof. | FIXED | resolved (see git history). |
| OF-160 — Merged → OF-123 | MERGED | resolved (see git history). |
| OF-161 — Optional checkpoint rejected by concurrent UPDATE — existing finish preserves durable COMMIT/WAL; exact contention, abrupt reopen and installed successful run verified. | FIXED | resolved (see git history). |
| OF-162 — Malformed/HTTP-rejected success trusted — strict response envelopes preserve retained source; native read/direct/staged rejection and exact IDB/popup recovery verified. | FIXED | resolved (see git history). |
| OF-163 — Offline harness duplicated repository modules — guard-only PYTHONPATH preserves one namespace; unchanged responsiveness and full backend suite pass. | FIXED | resolved (see git history). Fresh 2026-12-13: 5 passed, guard-only PYTHONPATH. |
| OF-164 - Recovered queue hid partial X continuation - explicit X-only collection Retry preserves prefix/counters; native app and popup successors/source readback verified. | FIXED | resolved (see git history). |
| OF-165 - Library search author filter stays ambiguous for the exact suggested candidate | FIXED | fixed in 211515187516. |
| OF-166 - X quoted-post detail capture failure terminates the run | FIXED | Tall-article scroll budget now scales to the remaining distance. Live-verified 2026-11-18: the @coldemailchris article that failed four times is stored complete (35,787 chars, 639 blocks, authored closing line) in run_20261118_154114_a219b8. |
| OF-167 - Attention banner counts all historical unresolved errors - current-run actionable counts now live (3 vs 1885 historical rows). | FIXED | evidence: docs/INDEXING-RECOVERY-LIVE-OCT11.json. |
| OF-168 - Error-card Retry no-op for failed scheduled runs | FIXED | fixed in 212133103756. Fresh 2026-12-13 Wave 5-P2: error-card Retry for failed scheduled runs verified. |
| OF-169 - Library search 500s on a large archive - semantic scoring now reads the in-memory chunk index instead of the nested vector column; live all/tweet/thread/article/transcript return semantic scores. | FIXED | resolved (see git history). |
| OF-170 - Backup snapshot 500s on a large archive - batches halve after a vector-allocation OOM and the pool is reclaimed between them; live snapshot of the 954MB archive verifies in 283s. | FIXED | resolved (see git history). Fresh 2026-12-13 Wave 5: 424.6s backup of 3,060-item archive, 0 OOM at 512MB. |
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
| OF-007 | FIXED | Live RUN_NOW X dispatch 2,721->2,929 + popup Run now, Wave 5-P2 Brave (dist reloaded, popup_tabs_after=0, x.com/home untouched). |
| OF-050 | FIXED | 9-word Library search 50 cards/153 items in 13.14s (<30s, has500 False); cold archive_status 117,912ms -> 314.2ms fixed in 5ffbb4f. |
| OF-064 | FIXED | Soft Removal dialog focus trap + Escape verified installed, Wave 5-P2. |
| OF-080 | FIXED | Reconfirmed Wave 5 Group 1: stale_total == ledger_stale (828->819), errors beyond latest 50 runs retained (2,337+ rows). |
| OF-094 | FIXED | Fixed in styles.css (5ffbb4f): 390x844 #/settings 47 controls + 3 checkbox labels below44Count=0; #/overview 20 controls below44Count=0. |
| OF-101 | FIXED | POST /v1/backups 200 in 424.6s (backup_20261213_181006_011965.duckdb), source served throughout, 0 OOM at 512MB. |
| OF-106 | FIXED | Live 30-record idempotent atomic replay POST /v1/x/batches 200 (accepted:30, saved:0, updated:30, replayed:true) + test_x_batch_atomic green. |
| OF-135 | FIXED | disk_space free_bytes=23460151296, ingestion_paused=false, status=ok; thresholds 512MiB/1GiB/5GiB live Wave 5. |
| OF-138 | FIXED | test_repository_error_concurrency.py fresh rerun PASS Wave 5 (deterministic). |
| OF-139 | FIXED | test_youtube_commit_atomicity.py fresh rerun PASS Wave 5 (deterministic). |
| OF-140 | FIXED | test_youtube_app_resources.py fresh rerun PASS Wave 5 (deterministic). |
| OF-141 | FIXED | test_producer_shutdown.py fresh rerun PASS Wave 5 (deterministic). |
| OF-142 | FIXED | test_archive_compaction.py fresh rerun PASS Wave 5 (deterministic); production compaction remains final-RAM-gate decision. |
| OF-148 | FIXED | test_channel_resolution_identity.py fresh rerun PASS Wave 5 (deterministic). |
| OF-149 | FIXED | test_discovery_classification_contract.py fresh rerun PASS Wave 5 (deterministic). |
| OF-150 | FIXED | 750/750 Vitest incl. 18 unowned-sender + 5 session/window + 2 content control-ownership tests, Wave 5. |
| OF-194 - research() evidence packs show rel 1.0 on nonsense/off-domain queries with no weak-coverage caveat | FIXED | Already FIXED + live-verified 2026-11-20; detail archived Wave 5-P4 (no status change). |
| OF-201 - Honest terminal transcript statuses flipped back to pending on RSS re-discovery (LIVE VERIFIED 2026-11-23) | FIXED | Already LIVE VERIFIED 2026-11-23; detail archived Wave 5-P4 (no status change). |
| OF-203 - MCP tool exceptions bypassed the universal ledger (G-M1) | FIXED | Already CLOSED (G-M1 MCP exception ledger); detail archived Wave 5-P4 (no status change). |

## Archived detail - OF-202 (compressed in active ledger Wave 5-P4; full text moved verbatim)
## OF-202 - D-104 universal error capture/surfacing + zero-write stale marking (mechanism LIVE VERIFIED 2026-11-23; legacy refs used OF-195, a colliding ID)
- **ID mapping (2026-11-23):** this umbrella was historically labelled OF-195, but table row OF-195 belongs to a DIFFERENT issue (`narrow()` rewriting @box:bN, FIXED). To give every header its own status row, the umbrella is now OF-202. Older docs still saying "OF-195 (D-104 umbrella)" mean OF-202. No history was rewritten — only disambiguated.

- **Status:** PARTIAL
- **Classification:** product gap closure / protected-change gate record (D-104)
- **Found by:** D-104 investigation (2026-11-23, area G 4b-findings) + subagent implementation/review passes.
- **Hypothesis / established cause:** Established. Errors were siloed (LLM jsonl only, scheduler/backup/watchdog logger-only, core run_id=None to errors.log, no MCP errors tool, no single UI errors screen). D-104 requires no silent failure across facets and surfacing in one UI screen + MCP.
- **Evidence:** D-104 files: repository.py, scheduler.py, backend/tweet_intelligence/core.py (protected), backend/tweet_intelligence/llm_queue.py (protected), backend/tweet_intelligence/mcp_research_tools.py (protected), extension/src/api.ts, extension/src/ui/components/ErrorsView.tsx, extension/src/ui/app.tsx, tests/unit/test_d104_universal_errors.py, work areas/D-104 counsel substitute (adversarial self-review).md. 2026-11-23 addendum: `pytest tests/unit/test_d104_universal_errors.py tests/unit/test_durable_error_contract.py -q` => **10 passed, 1 warning**. Live MCP transport: `mcp.client.sse` + `ClientSession` against `http://127.0.0.1:3010/sse` returned `TOOLS 21, HAS_ERRORS True`; `errors(unresolved_only=True,limit=5)` returned live unresolved errors; `errors(unresolved_only=False,limit=10,facet='llm')` returned `LLM_DETAILED_BATCH_FAILED` from `system:llm`. Same-origin UI: browser-use 3.0 (`BU_CDP_URL=http://127.0.0.1:6726`) on installed extension tab `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk/app.html#/errors` showed "Core Connected", real error rows, facet/source controls including `llm`/`system:llm`; selecting facet `llm` showed `LLM_DETAILED_BATCH_FAILED`, `facet: llm`, `source: system:llm`, `run: system:llm`, occurrences/timestamps/action. Synthetic per-facet injection: real paths on in-memory DB (not prod; prod duckdb owned by PID 22448) - `llm_queue.log_error` (llm, recorded as `LLM_TOPIC_BOXES_FAILED` with D104_TEST message/ref, occurrences=2), `scheduler._record_scheduler_error` (scheduler), `core.log_error(run_id=None,...)` (core), `repository.record_error(..., facet=storage|mcp|ui)` (storage/mcp/ui). Temp FastAPI `/v1/errors` showed all injected items with correct facet/source/run_id/system_error/occurrences=2; cleaned up to zero remaining.
- **Tried / results:** Sentinel `system:<facet>` reuse in runs.errors; resolve guards; core/llm/scheduler writers mirrored; MCP `errors()` tool; `#/errors` UI screen. Review fixes: `get_latest_run` excludes `system:%`; ErrorsView stable filter options. Added `repository.resolve_system_errors(db, facet, codes=None)` (narrow, sentinel-only, no cross-facet/real-run mass resolve) + targeted test. No prod DB mutation.
- **Not yet tried:** Prod-DB synthetic injection (unsafe: Core owns DB). Browser/X capture facet synthetic injection (no safe allowed-path in this scope). Core API route for system sentinel resolve (intentionally omitted; narrow repo function exists; needs explicit UI/ops contract). Committed build/reload of extension in user browser session beyond existing installed tab proof.
- **Dependencies:** D-063/D-054 protected-file gate honored by adversarial self-review >=9.4 and this OF row; counsel NOT obtained (quota blocked). No schema change; no 8-table invariant change.
- **Related:** D-104, G1-G10 from 4b-findings, OF-184 (pause visibility gap, different).
- **Next action (updated 2026-11-23 by zero-write subagent; NOT FIXED — mechanism BUILT, 8/8 tests green, NOT committed, NOT live-verified):** Counsel (Tidepool Alpha) rated the previously-built `acknowledged` write-path `POST /v1/errors/acknowledge` **4/10** and recommended the strictly safer **read-side derivation**; main reverted the write path (`work areas/G - protocol (notes).md` §11a now describes only the zero-write design). Implemented: derived `stale = unresolved AND run_id not in active/latest run ids` (same `reports = active or [latest]` set as `/v1/status`), no ledger writes, no new endpoint, no suppression. `core.py` adds `_live_error_run_ids`/`_error_is_stale` (`core.py:101/:120`); `/v1/errors` adds per-item `stale` + `stale_total` (`:3016/:3023/:3033`); `/v1/status error_counts` adds `ledger_stale` (`:1432`) while `ledger_unresolved` stays ALL unresolved and `actionable_unresolved` is unchanged; MCP `errors()` prints `UNRESOLVED [stale]` + optional `stale_only=False` (`mcp_research_tools.py:178/:254`); `api.ts:114` adds `stale?: boolean`; `ErrorsView.tsx:171-184` shows muted "Stale — no live activity" for stale-unresolved, red "Unresolved" for live. Tests: `PYTHONIOENCODING=utf-8 .venv\Scripts\python.exe -m pytest tests/unit/test_d104_stale_errors.py -q` → **8 passed** (a–h all covered); regression `test_d104_universal_errors.py + test_durable_error_contract.py + test_status_count_failure.py + test_api_core.py` → **57 passed / 17 subtests**; `npx tsc -p config/tsconfig.json` clean. No prod DB write, no Core restart by this subagent. **Owner = MAIN:** (1) restart Core; (2) live-verify `/v1/errors` rows carry `stale` + `stale_total`, `/v1/status error_counts.ledger_stale` populated, MCP `errors()` prints `[stale]`, and `#/errors` shows the muted badge while live rows stay red; (3) final commit/push + UI build/dist-sync. Read-only live GET at build time still returned the OLD shape (no `stale_total` / `ledger_stale`) because Core has not reloaded — live verification is pending. Secondary unchanged: browser/X capture facet real-path surfacing proof. Status stays PARTIAL / NOT FIXED until MAIN live-verifies. Full detail: `work areas/G - protocol (notes).md` §11a.

| OF-105 - Dead service worker continuation missing | FIXED | Fresh 2026-12-13 Wave 6: worker.resume-journal.test.ts 6/6 passed + Wave 1b 3-run live journal proof (zero duplicate commits). |
| OF-084 - Transcript search mixes parent and vector tracks | FIXED | Fresh 2026-12-13 Wave 6: live census all 19 channels - 978 videos, 900 single-track, 78 zero-track, 0 multi-track; branch cannot manifest on this archive. |
| OF-189 - Box coverage gaps in long high-value interviews (nofbCndcUno) | FIXED | Fresh 2026-12-13 Wave 7 live proof on ww0umCkadco: bounded +/-2min segments for videos with no Topic Boxes + longest-first queue picker (commit 41cde9d). No-topic-box videos now return bounded segments instead of a dead end. |

## Wave 16 archive (2026-12-13) - Group C obsolete/superseded rows moved verbatim from ObservedFailures.md

| OF-032 — Stop guard rejects Windows venv redirector owner | OBSOLETE - Go cutover (was PARTIAL) | Archived Wave 16 2026-12-13; Python venv-redirector owner shape cannot occur on the default Go ti-core.exe path and the legacy Python Core task is Disabled; full detail moved below and preserved in git history; not a FIXED claim. |
| OF-070 — Runtime package/RAM targets and missing DuckDB bounds | OBSOLETE - Go cutover (was DEFERRED) | Archived Wave 16 2026-12-13; DuckDB bounds and Python-era RAM targets superseded by the SQLite Go core, whose family RAM was measured live in Waves 9-14 (ti-core idle 0.0 MiB, peaks under 50 MiB); DuckDB is rollback-only; not a FIXED claim. |
| OF-111 — Allocation failures during installed collection | OBSOLETE - sandbox-only (was DEFERRED) | Archived Wave 16 2026-12-13; historical allocation failures explicitly cannot be reconstructed and installed response-contract handling was verified; no surviving product defect on the Go engine; not a FIXED claim. |
| OF-188 - Phantom/whole-video refs rank high with no citable content (MuLVnMXLAEo) | INVALID - NOT REPRODUCIBLE (false alarm, counsel 9.6/10, 2026-11-20) | Row preserved, NOT deleted/hidden and NOT marked FIXED (nothing was fixed). Decisive: the product's own research() output carried the CORRECT id `youtube:MuLVnMXLaEo:en:True#0` (index-8 char `a`=97, citable); the reporting model retyped it as `MuLVnMXLAEo` (`A`=65) in prose, then "proved" the gap by calling read_source/get_video_transcript on ITS OWN TYPO. Live: `get_video_transcript("MuLVnMXLAEo")` -> "not found" (CORRECT - that id does not exist); `get_video_transcript("MuLVnMXLaEo")` -> Status [complete], full transcript; `read_source("youtube:MuLVnMXLaEo:en:True#0")` -> citable [0:00] text. No phantom, no missing content, no uncitable ranking. Real adjacent issues preserved under OF-187 (whole-video abstractive ranking) / OF-189 (box coverage) / near-duplicate-id data-quality note. Detail: D-082 directive gap 4. |
| OF-200 - Core responsiveness during storage and logging — G8 environmental flake (PermissionError WinError 32 on settings.json cleanup) | SURFACED, NOT FIXED | **A/B (2026-11-21, main, Tweet Intelligence `.venv`):** `tests/unit/test_core_responsiveness.py` + `tests/unit/test_x_retry_dispatch.py::test_core_rejects_driverless_retry_without_run_or_error_mutation` → 1 failed / 1 passed / 5 skipped; failure: `PermissionError [WinError 32]` deleting `settings.json` at tempdir cleanup (file "used by another process"); flaky — failing subtests vary per run; also fails in isolation. Pre-fix `llm.py` gives identical A/B results (independent of any diff). Standalone runs PASS; only full-suite load reproduces → environmental (AV/file-lock race). Pre-existing/unmodified test files. Later full suite: 650 passed / 2 skipped. |


## OF-032 — Stop guard rejects Windows venv redirector owner

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Windows venv redirector used base interpreter image; task Stop could leave child alive.
- **Evidence:** docs/CORE-RELIABILITY-CHECKS-OCT09.md: guarded real stop/restart PASS.
- **Tried / results:** Exact command/port/task plus venv/base identity accepted; no broad process kill.
- **Not yet tried:** NOTRUN: remaining pythonw/managed wrapper stop and reboot durability scopes.
- **Dependencies:** No active collector.
- **Related:** OF-001
- **Next action:** Exercise remaining stop shape only during required maintenance.
- **Wave 16 closure (2026-12-13):** OBSOLETE on Go cutover - Windows venv redirector shape is Python-venv-only; default engine is native ti-core.exe and legacy Python Core is Disabled. Moved verbatim from ObservedFailures.md; not a FIXED claim.

## OF-070 — Runtime package/RAM targets and missing DuckDB bounds
- **2026-12-13 Wave 3 (measured progress, stays DEFERRED):** Core PrivateMemory 1,749 -> 737 MiB fresh-restart (1,347 MiB under load) via float16 VectorIndex (cosine drift <=4.5e-05, 25/25 top-5 exact) + interned tokens; DuckDB validated at 512MB (256MB OOMs YouTube search, 384MB OOMs concurrent commits), so the ceiling step-down is resolved as keep-512. Whole-family targets (150 MiB idle / 350 MiB active) remain unmet; RAM stays last.

- **Status:** DEFERRED
- **Classification:** product failure
- **Hypothesis / established cause:** Whole-service RAM limits remain unmet despite equivalent ONNX, bounded projections/BLAS and retention repairs; DuckDB cache is not total process memory.
- **Evidence:** docs/BLAS-RESOURCE-LIVE-OCT12.json: installed equivalent queries, whole resident503439360bytes exceeds targets. docs/ISOLATED-INFERENCE-WORKLOADS-OCT12.json: full751-span workload partial boundary357347328bytes excludes wrappers/storage/concurrency, not PASS.
- **Tried / results:** Package<500MiB PASS; same-model fp32/vector/span equivalence retained. Installed DuckDB256MB/2threads/256MBtemp, BLAS2,8-row scoring, selective transcript/list/detail reads, source-local release, verified compaction and pinned-cache fast path. No production inference proxy adopted.
- **Not yet tried:** NOTRUN: whole-family150MiB idle/350MiB active including launchers/storage/concurrency/fault behavior; natural acquisition retention. User requires RAM LAST.
- **Dependencies:** Functional/integration completion first. docs/CORE-MEMORY-ATTRIBUTION-OCT12.json separates cache/model contributions. Rejected paths: disable_prepacking no benefit;128MB DB real OOM; checkpoint/cache shrink insufficient; model unload residual exceeds idle; chunk-first/full-source isolation and concurrent two-worker bounds exceed active. Detail/equivalence proofs remain in topic JSON, not retested from scratch.
- **Next action:** After integration, measure complete process family using retained workloads; choose further change only from that evidence without altering fidelity.
- **Wave 16 closure (2026-12-13):** OBSOLETE on Go cutover - DuckDB ceiling/Python RAM targets superseded by SQLite Go core with live-measured family RAM (Waves 9-14). Moved verbatim from ObservedFailures.md; not a FIXED claim.

## OF-111 — Allocation failures during installed collection

- **Status:** DEFERRED
- **Classification:** tool/sandbox-only verification blocker
- **Hypothesis / established cause:** OS/Node/PowerShell allocation failures overlapped the historical blank response/observation loss; its exact cause cannot be reconstructed. Current response handling is verified independently.
- **Evidence:** docs/X-DETAIL-RESPONSE-CONTRACT-LIVE-OCT15.json: installed missing, invalid-shape and wrong-identity replies each yield source-specific validation errors, zero writes/ACK, visible Diagnostics and owned cleanup. Shape case was deliberately stopped before final aggregate; source-specific durable error is verified.
- **Tried / results:** Six response-contract tests PASS; all three installed corruption cases PASS in stated scope. Checker repaired without replaying passed cases; settings/user tabs/window state/focus preserved. Historical allocation evidence remains in docs/X-WORKER-RECOVERY-LIVE-OCT14.jsonl.
- **Not yet tried:** NOTRUN: resource boundary/whole-service RAM gate; original unobserved reply cannot be reconstructed.
- **Dependencies:** RAM LAST; one browser stream; use Windows PowerShell for existing verified tooling path.
- **Related:** OF-070, OF-123
- **Next action:** Resume resource work only at the final RAM gate; do not repeat response-contract checks or historical diagnosis.
- **Wave 16 closure (2026-12-13):** OBSOLETE sandbox-only - original allocation cause cannot be reconstructed, response contract verified, no product defect on Go engine. Moved verbatim from ObservedFailures.md; not a FIXED claim.

## Wave 17 archive (2026-12-14) - Live-proved Wave 16 rows moved from ObservedFailures.md

| OF-196 - HTTP 429 quota hard-stop has no fallback key swap | FIXED - Wave 16 live proof 2026-12-14 (was DONE (Python-era SPEC-1)) | Wave 16 live proof 2026-12-14: CallLLM per-key attempt closure with HTTP 429 session-sticky fallback key swap (TWEET_INTELLIGENCE_FALLBACK_API_KEY / llm.fallback_api_key), 1200ms retry sleep, dual-key error scrubbing. Proved via unit tests + binary mock drain (key=primary then 429 then key=fallback after 1.262s gap, classified=3 kept=3, stderr 0 B, peak 20.59 WS / 24.89 Priv MiB, zero key leaks in logs/stdout/stderr). Full prior Python-era row preserved in git history. |
| OF-197 - One global model for all LLM layers; no per-layer routing / model fallback | FIXED - Wave 16 live proof 2026-12-14 (was PARTIAL (D-092)) | Wave 16 live proof 2026-12-14: per-layer model wins in fill map (lay[model] to model/headers). Proved via unit routing test + live settings GET surface + live short_tweet routing to gemini-3.1-flash-lite (drain-60 classified 58 in 12,544ms, peak 20.57 WS / 24.87 Priv MiB; detailed_batch/topic_boxes routing resolution verified, endpoint quota-blocked on hydrogen). Full prior D-092 row preserved in git history. |
| OF-199 - API key provisioning timing / fallback configuration exposure | FIXED - Wave 16 live proof 2026-12-14 (was OPEN (D-092)) | Wave 16 live proof 2026-12-14: sanitizeSettingsForResponse on HTTP GET/PUT (/api/settings on :3019, serve peak 14.77 WS / 18.96 Priv MiB): api_key empty + api_key_set=true, fallback_api_key removed + fallback_api_key_set=true, zero real/fake key leaks, PUT round-trip preserves stored credentials when omitted/empty/"***". Full prior D-092 row preserved in git history. |
| OF-186 - No box enumeration / no fetch-by-timestamp for a video | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe (peak 32.89 WS / 35.87 Priv MiB): list_boxes returns 7 boxes with refs+ranges; pull at 0:30 returns at 0:24-0:56 verbatim. Full prior Python-era row preserved in git history. |
| OF-187 - Manifest mixes extractive and abstractive rows without labeling | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: manifest rows carry desc [AI-summary]: and desc [verbatim]: labels. Full prior Python-era row preserved in git history. |
| OF-190 - Timestamp granularity differs by path (manifest start-only vs pull full range) | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: manifest Q1.1 returns full range at 0:00-0:56, 13:09-13:48, 23:19-23:51, 24:21-25:08. Full prior Python-era row preserved in git history. |
| OF-191 - Platform/kind filter asymmetry (X-side kind= values error) | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: kind=all/x/x_post/video/transcript all return EVIDENCE PACKs; boguskind rejected listing accepted values. Full prior Python-era row preserved in git history. |
| OF-192 - read_source(@box:bN) silently ignores box span (whole transcript from [0:00]) | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: read_source(@box:b5) begins at [11:13], not [0:00]. Full prior Python-era row preserved in git history. |
| OF-193 - related_content(@box:bN) -> 'No relevant passages' (dead end) | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: related_content(@box:b5) returns 28 passages. Full prior Python-era row preserved in git history. |
| OF-195 - narrow() rewrites @box:bN to a single best chunk (drops multi-range Topic Box) | FIXED - Wave 16 live proof 2026-12-14 (was FIXED (Python-era)) | Wave 16 fix + live proof 2026-12-14: resolveBoxRef + box-restricted scoring + best stays @box:bN for uncached refs. Live ti-mcp.exe proof: baseline FAIL (#1@35760 chunk rewrite) then after fix ref: youtube:M66YQuHFI6w:en:True@box:b13. Full prior Python-era row preserved in git history. |
| OF-202 - D-104 universal error capture/surfacing + zero-write stale marking | FIXED - Wave 16 live proof 2026-12-14 (was PARTIAL (mechanism live)) | Wave 16 live proof 2026-12-14: live ti-mcp.exe proof: errors reports 734 unresolved / 2511 total (819 stale), [UNRESOLVED [stale]] rows, stale_only filter works. Residual NOTRUN methods in moved detail below remain stated honestly; mechanism + stale marking live-verified on Go. Full prior row preserved in git history. |

## OF-202 - D-104 universal error capture/surfacing + zero-write stale marking (mechanism LIVE VERIFIED 2026-11-23; legacy refs used OF-195, a colliding ID)
- **Status:** PARTIAL (mechanism live-verified 2026-11-23; compressed Wave 5-P4 - full historical detail archived at end of `ObservedFailures_CLOSED.md`).
- **Mechanism (live):** sentinel `system:<facet>` ledger, `/v1/errors`, MCP `errors()`, `#/errors` UI; zero-write derived `stale` on 4 surfaces (Wave 5 reconfirm: stale_total == ledger_stale).
- **Residuals (NOTRUN methods, not missing capability):** prod-DB synthetic injection, browser/X facet injection, sentinel-resolve API contract.
- **Next action:** exercise residual verification methods only when a safe allowed path exists; do not claim FIXED.
- **Wave 17 closure (2026-12-14):** Live ti-mcp.exe proof: errors reports 734 unresolved / 2511 total (819 stale), [UNRESOLVED [stale]] rows, stale_only filter works. Moved verbatim from ObservedFailures.md.

## Wave 17 Step 3 archive (2026-12-14) - PASS_LIVE + SUPERSEDED_BY_GO rows moved verbatim from ObservedFailures.md

| OF-004 — Unexpected manual runs and scheduled overlap | PASS_LIVE - Wave 17 Step 2 (2026-12-14) | PASS_LIVE Wave 17 Step 2 (2026-12-14): Real due scheduled attempts today: CloudSync 20:45:58 then 0, CloudTrigger 20:46:58 then 0, YouTubeSync 20:34:47 then 0; DB trigger provenance retained (x scheduled 41, youtube scheduled 47); concurrent manual+scheduled runs completed without duplicate ingestion. |
| OF-036 — Parent identity/date and quoted text ownership | PASS_LIVE - Wave 17 Step 2 (2026-12-14) | PASS_LIVE Wave 17 Step 2 (2026-12-14): Archive-wide live DB check: 734 quote tweets with parent, 0 own-text prefix leaks of quoted text. |
| OF-060 — Runtime model encoding aborts keyword retrieval | PASS_LIVE - Wave 17 Step 2 (2026-12-14) | PASS_LIVE Wave 17 Step 2 (2026-12-14): Live fault-injection proof: renamed data/models away then live ti-mcp.exe search_tweets returned [DEGRADED MODE: Semantic model unavailable, using keyword retrieval] Found 150; restored data/models (minilm_l6_int8.bin verified back) then semantic search green. |
| OF-090 — Transcript chunk timing repeatedly rescans every cue | PASS_LIVE - Wave 17 Step 2 (2026-12-14) | PASS_LIVE Wave 17 Step 2 (2026-12-14): Go single-pass GroupSpans verified on live DB equivalence samples (cues 239/302/232 chars 7726/11259/8606 then spans 17/26/19, span chars 7948/11535/8819 incl. joining) + real-acquisition timing from Wave 15 syncs. |
| OF-089 — Stop or disable during YouTube embedding still commits | SUPERSEDED_BY_GO - Wave 17 Step 2 (2026-12-14) | SUPERSEDED_BY_GO Wave 17 Step 2 (2026-12-14): Python threaded embedding/control locus retired; Go sync-youtube is a sequential CLI with idempotent per-video commits (live Wave 15: 11 persisted), no embedding-phase controls exist in Go binaries. |
| OF-091 — Complete staged transcripts expire before acknowledgement | SUPERSEDED_BY_GO - Wave 17 Step 2 (2026-12-14) | SUPERSEDED_BY_GO Wave 17 Step 2 (2026-12-14): No staging/ACK lifecycle in Go: transcripts written complete directly at sync (953 rows, 0 without spans), no staging table in data/ti.sqlite. |
| OF-147 — Backfill lacks source/model commit fence | SUPERSEDED_BY_GO - Wave 17 Step 2 (2026-12-14) | SUPERSEDED_BY_GO Wave 17 Step 2 (2026-12-14): Python shared backfill indexer retired; Go embeds spans at ingest (extra_vecs youtube 99, kind-isolated), no DuckDB/Python indexer in Go binaries (go list -deps clean). |


## OF-004 — Unexpected manual runs and scheduled overlap

- **Status:** PARTIAL
- **Classification:** user-reported
- **Hypothesis / established cause:** Alarm trigger defaulted to manual; historical unexplained launch origin remains unknown.
- **Evidence:** run_20260923_171031_bb2854: user denied clicking; original origin was not retained.
- **Tried / results:** Scheduled dispatch/active-run guard and explicit automatic_retry provenance implemented; source tests/build pass. Installed 2026-11-12: observed the 07:00 America/New_York due window - Core last_attempted_at stayed at 2026-10-29, no new run was created, paused run and outbox (0) untouched, errors.log has no today entries (docs/X-SCHEDULED-DUE-ATTEMPT-NOV12.json). Outcome consistent with scheduler suppression/coalescing because a paused run already exists; provenance and daily-date consumption not verified by this single observation.
- **Not yet tried:** NOTRUN: installed due alarm/manual race,15-minute/five-check preflight and same-attempt daily-date rules.
- **Dependencies:** Source scheduler/extension alarms; no duplicate collector.
- **Next action:** Observe one real due attempt and verify provenance/coalescing/date consumption.
- **Wave 17 Step 3 closure (2026-12-14):** PASS_LIVE - real due scheduled attempts all Result 0 with DB trigger provenance retained and no duplicate ingestion under concurrent manual+scheduled runs. Moved verbatim from ObservedFailures.md.

## OF-036 — Parent identity/date and quoted text ownership

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Nested quote prose was stored as parent text; quote article controls lacking tweetText were missed. Own/quote identity repairs installed.
- **Evidence:** docs/X-QUOTE-OWNERSHIP-LIVE-OCT10.json: quote-only own text empty/related members exact. docs/X-QUOTE-ARTICLE-COMMITTED-OCT14.json: quoted article and binding exact.
- **Tried / results:** Canonical recursive quote verification and semantic article controls preserve separate parents. The distinct article/thread intent exclusion is tracked in OF-132.
- **Not yet tried:** NOTRUN: remaining metadata/date/author/Unicode/RTL/nested quote corpus in acceptance matrix.
- **Dependencies:** never substitute quote text as own prose.
- **Related:** OF-025, OF-005, OF-132
- **Next action:** Verify remaining concrete metadata/quote cases only.
- **Wave 17 Step 3 closure (2026-12-14):** PASS_LIVE - archive-wide live DB check: 734 quote tweets with parent, 0 own-text prefix leaks. Moved verbatim from ObservedFailures.md.

## OF-060 — Runtime model encoding aborts keyword retrieval

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Query encode exception aborted keyword search; degraded engine never retried; empty SSE results hid degradation.
- **Evidence:** docs/MODEL-OUTAGE-LIVE-OCT11.json: actual HTTP/SSE fallback and SAME model recovery PASS.
- **Tried / results:** Encode boundary/next-call recovery and labelled degraded results installed.
- **Not yet tried:** NOTRUN: browser degraded UI and ingestion fault breadth.
- **Dependencies:** do not mutate model cache/archive.
- **Related:** OF-065, OF-081
- **Next action:** Verify native browser outage/recovery during required model gate.
- **Wave 17 Step 3 closure (2026-12-14):** PASS_LIVE - live fault injection (models renamed away) degraded search green with Found 150, restored semantic search green. Moved verbatim from ObservedFailures.md.

## OF-090 — Transcript chunk timing repeatedly rescans every cue

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Chunk timing rescanned all cues for every chunk.
- **Evidence:** docs/CUE-INDEX-EQUIVALENCE-OCT12.json:619582char/16668cue/751span copy exactly equivalent in0.7696s.
- **Tried / results:** Local ordered positions/binary overlap replaces repeated scans; blank/repeated/Unicode/fallback semantics retained; installed source preserved.
- **Not yet tried:** NOTRUN: actual installed acquisition timing/native encoding controls.
- **Dependencies:** source/model unchanged.
- **Related:** OF-089, OF-070
- **Next action:** Measure during required real acquisition/embedding gate, not extra restart.
- **Wave 17 Step 3 closure (2026-12-14):** PASS_LIVE - Go single-pass GroupSpans equivalence on live DB samples + Wave 15 real-acquisition timing. Moved verbatim from ObservedFailures.md.

## OF-089 — Stop or disable during YouTube embedding still commits

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Cancellation checked before embedding but not again before transcript/video commit.
- **Evidence:** docs/YOUTUBE-EMBEDDING-COMMIT-FENCE-OCT12.json: threaded temp-source Stop/disable/Pause fences and installed archive preservation PASS.
- **Tried / results:** Final owner-locked cancellation/disable check serializes writes with controls; never holds owner lock during encode/Resume wait.
- **Not yet tried:** NOTRUN: actual installed encoding-phase native Stop/disable/Pause/Resume.
- **Dependencies:** Full staged source retained until ACK; sole owner.
- **Next action:** Observe real model phase and verify native control fence/retained candidate.
- **Wave 17 Step 3 closure (2026-12-14):** SUPERSEDED_BY_GO - Python threaded embedding/control locus retired; Go sync-youtube sequential CLI, idempotent per-video commits, no embedding-phase controls in Go binaries. Moved verbatim from ObservedFailures.md; not a FIXED claim on retired code.

## OF-091 — Complete staged transcripts expire before acknowledgement

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Cleanup deleted valid complete unacknowledged candidates older than24h.
- **Evidence:** docs/STAGING-RETENTION-INSTALL-OCT12.json: three-day reuse regression and installed18-channel/settings/full-parent preservation PASS.
- **Tried / results:** Retain fully validated complete identity/source candidates until ACK; aged failed/corrupt candidates still pruned.
- **Not yet tried:** NOTRUN: naturally aged installed coordinator recovery after a long pause.
- **Dependencies:** no synthetic production parent.
- **Related:** OF-008
- **Next action:** Verify natural aged-source reuse/ACK deletion when available.
- **Wave 17 Step 3 closure (2026-12-14):** SUPERSEDED_BY_GO - no staging/ACK lifecycle in Go; transcripts complete directly at sync (953 rows, 0 without spans), no staging table. Moved verbatim from ObservedFailures.md; not a FIXED claim on retired code.

## OF-147 — Backfill lacks source/model commit fence

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Established regressions: generation followed by unconditional ID update overwrote a changed parent with stale vectors, and incompatible nonempty models were skipped. Shared indexing now generates outside locks, compares exact parent/cues at commit, updates tuple/errors atomically and repairs incompatible provenance.
- **Evidence:** docs/SHARED-BACKFILL-CONTRACT-OCT16.json.
- **Tried / results:** Source-change/model-repair regressions FAIL-before/PASS-after;26 preservation tests PASS. Cue changes fence commit; error-update failure rolls back vectors; video errors remain unresolved until all saved nonempty tracks are indexed. Source-aware final counts use one owner lock.
- **Not yet tried:** Installed concurrent source/indexing/error recovery after transformation deployment.
- **Dependencies:** Generation outside lock; source-fenced atomic tuple/error update; matching tuples and full tracks preserved.
- **Related:** OF-065, OF-145
- **Next action:** Verify installed concurrent indexing, track/error recovery and source fidelity after deployment.
- **Wave 17 Step 3 closure (2026-12-14):** SUPERSEDED_BY_GO - Python shared backfill indexer retired; Go embeds at ingest (extra_vecs youtube 99, kind-isolated), go list -deps clean of DuckDB/Python indexer. Moved verbatim from ObservedFailures.md; not a FIXED claim on retired code.
