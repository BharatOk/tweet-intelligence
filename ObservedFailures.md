# Observed Failures

This ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch. Git history and topic evidence files own the audit trail.

**Compression protocol (D-081, 2026-11-20):** Resolved failures are kept here as ONE line — OF id, title, FIXED status, and an evidence pointer (commit hash and/or `docs/*EVIDENCE*` file). Full diagnostic/verification detail for RESOLVED failures is intentionally NOT kept in this file; it is preserved in git history (pre-compression commit `80bf9a5` and earlier) and in the referenced evidence files. Full detail remains in this file ONLY for PARTIAL / OPEN / DEFERRED entries, per the governing rule: *"a resolved problem is recorded in one line; full detail is kept only while it is unresolved or its resolution is unverified."* A missing detail section on a FIXED row is therefore deliberate, not a hidden or deleted record. This restores the project's own validated Oct-15 convention (`FAILURE-LEDGER-PROTOCOL-OCT15.json`: `fixed_and_merged_details: 0`). Every FIXED row still carries its OF id + title + status + evidence, so no solved failure is forgotten.

| Failure | Status | Next action |
|---|---|---|
| OF-001 — Core availability and durable startup | PARTIAL | Verify installed logon/recovery when functional work is complete. |
| OF-002 — X stalls without terminal failure | PARTIAL | Verify a real held/stalled collector reports its cause and allows acknowledged control. |
| OF-003 — Run lifecycle, first-failure visibility and Stop | PARTIAL | Finish remaining lifecycle boundaries after the recovery rendering repair. |
| OF-004 — Unexpected manual runs and scheduled overlap | PARTIAL | Observe one real due attempt and verify provenance/coalescing/date consumption. |
| OF-005 — X capture completeness and navigation reliability | PARTIAL | Continue exceptional cases only; no repeated200-root traversal for narrow patches. |
| OF-006 — Merged → OF-040 | Merged | — |
| OF-007 — Run now inert report / dispatch acceptance | PARTIAL | Complete unpassed Run now control branches after X recovery. |
| OF-008 — YouTube channel, transcript and persistence pipeline | PARTIAL | Resume remaining API-source/recovery gates after X; do not flood blocked sources or invent archive completion. |
| OF-009 — Extension Start backend fails | PARTIAL | Verify migrated absent-Core Start when the blocked live action is available. |
| OF-011 — Diagnostics stale status/errors/runs — independent live reads, cached emergency visibility through transport loss, authoritative supersession and native recovery now verified. | FIXED | — |
| OF-012 — Merged → OF-005 | Merged | — |
| OF-016 — Merged → OF-035 | Merged | — |
| OF-017 — Merged → OF-008 | Merged | — |
| OF-018 — Merged → OF-005 | Merged | — |
| OF-019 — Merged → OF-005 | Merged | — |
| OF-020 — Same-tab BFCache port loss — mounted timeline/reusable owned detail navigation now verified. | FIXED | — |
| OF-021 — X content receiver absent after reload | PARTIAL | Verify remaining owned-document receiver boundaries after rendering repair. |
| OF-022 — Merged → OF-003 | Merged | — |
| OF-023 — Stale channel Checked Never — postboot native channel rows now match owner timestamps/status. | FIXED | — |
| OF-025 — Authored thread boundary/reload/outage traversal — canonical authored-end and bounded recovery live-verified; exceptional scopes remain in linked entries. | FIXED | — |
| OF-026 - Settings policy shows wrong persisted selection | FIXED | Closed 2026-11-18; the alternate-policy consumer is enforced and tested. Inert mismatch policy split out as OF-183. |
| OF-027 — Merged → OF-030 | Merged | — |
| OF-028 — Library search falsely empty / overlapping responses | FIXED | Installed 2026-11-19: a stale slower search never overwrites the newer 50-row result, and a rejected search says "Could not load library items (SEARCH_FAILED)" instead of "No matching documents found". |
| OF-029 — Thread filter/empty detail — stored-thread-only candidates and retained-member detail now live-verified. | FIXED | — |
| OF-030 - Settings account/channel aliases disagree | FIXED | Closed 2026-11-18: every UI alias mirrors to the runtime key, including include_archived_live, and the runtime consumes it. |
| OF-031 - Settings schedule diverges from scheduler / invalid input | FIXED | Closed 2026-11-18: independent per-source due times verified live, DST and malformed-file fallback covered by tests. |
| OF-032 — Stop guard rejects Windows venv redirector owner | PARTIAL | Exercise remaining stop shape only during required maintenance. |
| OF-033 — Core responsiveness during storage and logging | PARTIAL | Measure exact installed slow operation/health/control responsiveness; sample stack if it actually stalls. |
| OF-034 — Capture cap skipped last root — pre-acceptance guard preserves exact configured root limit, last atomic delivery and cleanup; native saved-stop has separate proof. | FIXED | — |
| OF-035 — Incorrect status date/counters/busy labels — latest attempt, canonical saved total and neutral storage-busy reporting match installed owner. | FIXED | — |
| OF-036 — Parent identity/date and quoted text ownership | PARTIAL | Verify remaining concrete metadata/quote cases only. |
| OF-037 — Legacy thread snapshots falsely labelled complete | FIXED | Structural snapshots stay partial/nonexhausted; installed Library recapture warnings preserved. |
| OF-038 — Thread semantic noise — model-compatible member scores and measured floor retain paraphrases/reject tested negatives. | FIXED | — |
| OF-039 — Library remains OFFLINE after Core recovery | FIXED | Installed 2026-11-19: failed Settings mount shows an explicit error plus Retry (no endless loading), Retry recovers the full form, an unsaved draft survives an offline-to-connected transition, and the header reconnects by itself. |
| OF-040 — Queued delivery falsely counted saved / replay counter inflation | PARTIAL | Verify mid-write/capacity boundaries; installed app/popup replay passed. |
| OF-041 — Blank/preview article marked complete — canonical full body/blocks/authored end verified for direct and quoted sources. | FIXED | — |
| OF-042 — Background/minimized X rendering / debugger cancellation | PARTIAL | Verify minimized recovery transition; retain intermittent scheduled-case evidence. |
| OF-043 — Show more delayed settlement / stale identity | PARTIAL | Observe a new relevant expansion variant and verify full source/store. |
| OF-044 — Media spinner mistaken for source loading — source-scoped settlement excludes player buffering; exact post verified. | FIXED | — |
| OF-045 — Seen-only viewports falsely exhausted timeline — unchanged-height bottom settlement supports verified200+ traversal. | FIXED | — |
| OF-046 — Thread bottom budget expired — bounded final settlement verifies actual canonical members/authored end. | FIXED | — |
| OF-047 — Fresh notifications entry / delayed source mount | PARTIAL | Verify remaining real entry/reload/outage case; no speculative Wi-Fi diagnosis. |
| OF-048 - Embedding failure logging raises NameError | FIXED (9d03cf3) | Source survives an encoder outage and the item is named in the run's errors; observe the next natural outage live. |
| OF-049 - Empty source indexed as placeholder/metadata | FIXED (9d03cf3) | Generator removed (empty text can never keep a vector); run one production `backfill-embeddings` to clear legacy placeholder rows. |
| OF-050 — Library detail and large-search delivery | PARTIAL | Finish only unpassed Library error/performance controls. |
| OF-051 — Invalid date for unknown legacy source — honest Unknown date without invented metadata. | FIXED | — |
| OF-052 — Channel actions and retry hide rejected responses | PARTIAL | Verify remaining source Retry branches when eligible without a retry flood. |
| OF-053 — Backup pruning and error reporting | PARTIAL | Natural daily boundary PASSED 2026-11-19 (byte-exact receipt, 5 backups, readable snapshot); only the low-disk UI case remains, bounded by OF-135. |
| OF-054 — Invalid timezone accepted — shared IANA validation rejects before persistence; installed original settings restored. | FIXED | — |
| OF-055 — Duplicate MCP @ prefix — normalize formatter prefix only; all nine actual tools retested. | FIXED | — |
| OF-056 — Unnamed Settings fields — ten label/control associations verified in installed AX. | FIXED | — |
| OF-057 — Malformed pagination500 — validated inputs return installed400 without storage mutation. | FIXED | — |
| OF-058 — Invented X account/match — actual preflight identity and handle comparison drive verified mismatch UI. | FIXED | — |
| OF-059 — Initial batch read escaped failure envelope — structured failure retains IDB; installed retry commits once. | FIXED | — |
| OF-060 — Runtime model encoding aborts keyword retrieval | PARTIAL | Verify native browser outage/recovery during required model gate. |
| OF-061 — Re-enable hid unresolved channel error — retained error determines Partial/Idle; all four installed controls retested. | FIXED | — |
| OF-062 — Missing author alias editor/API — installed save/rejection/cancel/removal and MCP ambiguity/exact resolution verified. | FIXED | — |
| OF-063 — Document modal focus escaped — focus/wrap/restore survives polling and alias controls in native tests. | FIXED | — |
| OF-064 — Channel dialog keyboard focus escapes to underlying controls | PARTIAL | Check pending-operation guard during the next necessary Add/remove test. |
| OF-065 - Embedding tuple becomes inconsistent during model outage recapture | FIXED (9d03cf3) | Tuple written or cleared whole; invariant pinned across tweet/article/transcript by `test_embedding_recap`. |
| OF-066 — Successful X receipt hides missing semantic indexing | PARTIAL | Test installed indexing shortcut/isolation and unchanged source. |
| OF-067 - Hidden Overview retains old status and queue count | FIXED | Installed reversed response order and popup hidden-to-visible freshness verified; busy-ACK/navigation branches already PASS. |
| OF-068 — Error writers omitted occurrence fields/duplicates — common write normalization merges identity and preserves resolved history. | FIXED | — |
| OF-069 — Setup queried unloaded X document — read only mounted documents; explicit Open X and account recovery verified. | FIXED | — |
| OF-070 — Runtime package/RAM targets and missing DuckDB bounds | DEFERRED | After integration, measure complete process family using retained workloads. |
| OF-071 — Installer upgrade violates ownership and configuration preservation | PARTIAL | Verify fresh-install path on disposable state after functional gates. |
| OF-072 — Unnamed responsive navigation — labelled five route buttons verified in installed AX/native navigation. | FIXED | — |
| OF-073 — Acceptance CLI invented passes — execute actual suites/propagate exit; default NOTRUN, bounded audit passes. | FIXED | — |
| OF-074 — MCP rejected days=null — optional cutoff preserves complete installed all-history paging. | FIXED | — |
| OF-075 — Channel summaries OOM at bounded DB memory — separated scalar/nested projections preserve complete installed pages. | FIXED | — |
| OF-076 — Universal tweet/thread duplicates — canonical family dedup before ranking/paging, installed owner/SSE/Library verified. | FIXED | — |
| OF-077 — Thread search hid unread media — retained root/member flags now match installed owner/SSE/Library. | FIXED | — |
| OF-078 — Oversized delivery exceeded HTTP limit — chunk/hash whole atomic envelope; actual collector four-chunk lost-ACK, retained IndexedDB and native failed/successful Retry verified. | FIXED | — |
| OF-079 — Canonical RSS root omitted UC prefix — normalize only proven canonical link/author identity; real feeds/coordinator verified. | FIXED | — |
| OF-080 — Recovery ignores retained errors beyond the latest50runs | PARTIAL | Use next eligible retained old error to verify exact resolution, without manufacturing production rows. |
| OF-081 - Complete transcript hides failed semantic indexing | FIXED (9d03cf3) | Same rule on the X batch path; observe the next natural encoder outage. |
| OF-082 — Transcript badge followed another fetch — retained-track content state separated from acquisition warning. | FIXED | — |
| OF-083 — Search projection exhausted DuckDB bound —8-track-key projection preserves installed responses/concurrency at256MB. | FIXED | — |
| OF-084 — Transcript search mixes parent and vector tracks | PARTIAL | Measured 2026-11-19: all 915 videos scanned, zero multi-track videos - no natural case exists; covered by regressions only. |
| OF-085 — Transcript rendered all cues —200-cue paging verifies all16668source cues/links without truncating parent. | FIXED | — |
| OF-086 — Library omits planned author/date/status filters | FIXED | Installed 2026-11-19 on a naturally ambiguous author (`chris` → @chrislevan, @chrislevan24): the alert offers the candidates instead of claiming a load failure, and every Library filter control now has an accessible name. |
| OF-087 — Exact-video success cleared full-channel warning — scoped completion preserves unrelated channel status/full-success time. | FIXED | — |
| OF-088 — Retrieval ties depended on physical order — stable source/kind tie keys preserve installed pre/post-compaction responses. | FIXED | — |
| OF-089 — Stop or disable during YouTube embedding still commits | PARTIAL | Observe real model phase and verify native control fence/retained candidate. |
| OF-090 — Transcript chunk timing repeatedly rescans every cue | PARTIAL | Measure during required real acquisition/embedding gate, not extra restart. |
| OF-091 — Complete staged transcripts expire before acknowledgement | PARTIAL | Verify natural aged-source reuse/ACK deletion when available. |
| OF-092 — Selected normal text contrast failed — installed shared palette ratios meet requirement for repaired scope. | FIXED | — |
| OF-093 — Full-app state changes have no polite live region | PARTIAL | Verify assistive-technology output during release accessibility gate. |
| OF-094 — Compact controls violate minimum hit targets | OPEN | Read retained artifact then verify only unpassed native target branches. |
| OF-095 - Form input boundaries fail control contrast | FIXED | Measured on the built stylesheet Brave loads: control boundary 7.54:1, focus 5.21:1, requirement 3:1. |
| OF-096 — Merged → OF-033 | Merged | — |
| OF-097 - Missing local HTTP/MCP trust boundary | FIXED | Closed 2026-11-18: six HTTP cases plus /sse reject foreign origins and forged Hosts with FORBIDDEN_ORIGIN; local and extension origins allowed. |
| OF-098 — Configuration loss on transient read failure | FIXED | Installed 2026-11-19: a live transient failure and a corrupt-config 500 each show the reason plus Retry with zero inputs, so no default is substituted; Retry restores the stored config and Core's settings JSON is unchanged. |
| OF-099 — Automatic preflight cannot start absent Core | PARTIAL | Verify migrated native cold Start then scheduled absent-Core preflight. |
| OF-100 — Article block style mismatch | FIXED | Installed 2026-11-19 on a real archived article: 39 stored h1/h2 blocks rendered as 39 bold 15px headings, 13 stored blockquotes rendered with the accent left border, body at 13px. |
| OF-101 — Daily backup invalidates storage after rollback OOM | PARTIAL | Isolate backup writes; verify failure containment and installed recovery. |
| OF-102 - MCP blocks async transport - an 8.1 s six-query MCP `search` over SSE kept `/health` at median 3 ms (max 200 ms) and `/v1/status` at median 3 ms with 0 errors. | FIXED | - |
| OF-103 - Working-directory-dependent archive - project root from `__file__`, pointer-selected archive, relative pointer anchored to the installation, no fallback on an invalid/unavailable pointer; changed-cwd launch resolves the real archive and creates no stray one. | FIXED | - |
| OF-104 — Permanent rejected outbox replay | PARTIAL | Full-browser restart remains; installed rejection/worker/alarm/Retry/mixed queue passed. |
| OF-105 — Dead service worker continuation missing | PARTIAL | Verify remaining interruption boundaries after the scoped handoff repair. |
| OF-106 — Root checkpoint could precede descendant commit | PARTIAL | Verify atomic collector interruption at descendant/ACK boundary. |
| OF-107 — Standalone maintenance errors hidden — Diagnostics now renders independent errors.log failures and the recovered verified-backup date. | FIXED | — |
| OF-108 — Folder migration changes extension identity | PARTIAL | Verify migrated-origin cold Start when permitted; remaining recovery/outbox/backups tracked separately. |
| OF-109 — Driverless X Retry/early error clear — worker dispatch with Core guard reaches actual atomic source storage. | FIXED | — |
| OF-110 — Stale/wrong-profile execution — pin context and verify actual script bytes; current loaded profile natively reloaded from migrated dist. | FIXED | — |
| OF-111 — Allocation failures during installed collection | DEFERRED | RAM last; installed malformed-reply validation is verified. |
| OF-112 — Late X network reply emits stale emergency error — closed/cancelled reporters suppress late alerts while real active-report failures remain visible. | FIXED | — |
| OF-113 — Reload accepted an old document or missed its receiver — require replacement document identity plus idempotent receiver registration; installed recovery and original-source end reproduction pass. | FIXED | — |
| OF-114 — Restored extension view unreadable — typed navigation of same owned target restores verified management/app access. | FIXED | — |
| OF-115 — Whole-page resources blocked mounted X — main-frame interactive/complete readiness allows verified downstream collection. | FIXED | — |
| OF-116 — Explicit Resume retains earlier debugger cancellation | PARTIAL | Verify real notice-dismissal separation; failed/successful explicit ACK and automatic Stop-intent recovery pass. |
| OF-117 — Tall article exhausted thread scroll passes — advance past retained root body, verify actual authored continuation/end. | FIXED | — |
| OF-118 — Article widgets replaced authored text — semantic code/Draft/image/video descriptions exactly match full stored article. | FIXED | — |
| OF-119 — Cancelled orphan left an owned X tab — acknowledged cancellation now cleans persisted same-session/window X tabs; rejection/ownership guards verified. | FIXED | — |
| OF-120 — Resumed timeline dispatch loses its result / Retry ignores retained prefix | PARTIAL | Verify exact resumed-dispatch failure cases after rendering repair. |
| OF-121 — Retained partial capture is incorrectly a completed checkpoint | PARTIAL | Verify unfinished source cannot stop a real retry/run. |
| OF-122 — Pause raced loading documents — preflight latch and missing-listener reinjection hold real replacement DOM; same-run Resume dispatch and Stop cleanup verified. | FIXED | — |
| OF-123 — Observer loss and Core collector deadline in linked existing-window run | PARTIAL | Use one stream; on another observer loss verify actual Pause and same-run resume. |
| OF-124 — Quoted article waited for reply-page bottom — authored-body settlement yields exact installed parent/article storage. | FIXED | — |
| OF-125 — X Retry aborted on busy receipt — bounded retry only explicit retryable storage busy, native linked continuation verified. | FIXED | — |
| OF-126 — Refresh required missing exact anchor — durable seen-ID dedup preserves roots/counts and captures unseen/reordered cards. | FIXED | — |
| OF-127 — Induced preflight worker Stop / injection failure | PARTIAL | After rendering repair, finish remaining scoped interruption gates. |
| OF-128 — Lost owned detail locator — persist before attach/navigation; verified same-run restart/continuation closes owned tabs only. | FIXED | — |
| OF-129 — Native focus gap during worker recovery | PARTIAL | Verify minimized handoff and remaining interruption boundaries. |
| OF-130 — Failed Core Stop lost intent — persist owned cancellation before dispatch, reconcile it before paused recovery; native preflight/article Stop, worker replacement and no later delivery verified. | FIXED | — |
| OF-131 — Diagnostics failures hid Stop — retain last-known controls, report unavailable receipts, recover and remove terminal controls; native failure/Stop/recovery verified. | FIXED | — |
| OF-132 — Article masked quoted thread intent — honor visible thread intent alongside article intent; native eight-record nested capture, full article and production restoration verified. | FIXED | — |
| OF-133 — Numeric drafts became defaults — preserve drafts and native bounds/required/step validity; invalid Save sends no settings request, valid cap persists/controls collector and original preferences restore. | FIXED | — |
| OF-134 — New X delivery commits after acknowledged Stop | FIXED | Commit fences reject new cancelled-run delivery; receipt replay and explicit manual Retry preserve full source/staging identity. |
| OF-135 — Planned low-disk ingestion thresholds absent | PARTIAL | Verify installed retained X delivery/native Retry and visible thresholds. |
| OF-136 — Account changes during detail extraction can cross delivery boundary | PARTIAL | Actual session transition remains unverified; post-detail and retained-delivery Resume fences pass installed tests. |
| OF-137 - Repository interprets literal source prose as JSON - installed HTTP+UI projection verified: prose round-trips as strings, structured stays structured, no stored bytes changed; UI clean_text display derivative noted. | FIXED | - |
| OF-138 — Concurrent run-error updates can overwrite each other | PARTIAL | Verify installed concurrent error visibility after reassessment repairs. |
| OF-139 — Transcript parent/video completion commits separately | PARTIAL | Verify installed source commit/recovery after offline transformation. |
| OF-140 — YouTube jobs read global app/config resources | PARTIAL | Verify installed policies/staging through shared app pipeline after transformation. |
| OF-141 — Shutdown discards live producer handles before owner close | PARTIAL | Verify installed shutdown/restart with retained source after transformation. |
| OF-142 — Offline compaction compares logical snapshot physical bytes | PARTIAL | Preserve repair; leave production compaction until the final RAM gate. |
| OF-143 - MCP thread retrieval ignores stored membership/order | FIXED | Closed 2026-11-18 on installed MCP: stored order returned exactly on 5- and 11-member threads. |
| OF-144 - Legacy stdio bypasses Core retrieval/ownership contracts | FIXED | Closed 2026-11-18 on installed bridge: identical schemas/results to SSE, no archive opened, explicit error on dead port. |
| OF-145 - Cross-kind search scores incompatible model vectors | FIXED | Closed 2026-11-18/19 on live MCP: five kinds in one manifest with sane ranks; nonsense queries now carry an explicit WEAK COVERAGE line. |
| OF-146 - Standalone backfill falls back to direct live-file access | FIXED | Closed 2026-11-18 on installed CLI: dead port and live-listener branches both refuse with exit 1, no archive opened; route is real (405 on GET). |
| OF-147 — Backfill lacks source/model commit fence | PARTIAL | Installed concurrent indexing/source/track recovery after deployment. |
| OF-148 — Channel resolver borrows unrelated page identity | PARTIAL | Installed resolution/Add identity after deployment. |
| OF-149 — Discovery/classification coupling loses valid feed or bypasses policy | PARTIAL | Installed discovery/policy/date recovery after deployment. |
| OF-150 — X runtime capture requests lack sender/run ownership | PARTIAL | Verify installed owned/rejected ingress and suspended delivery. |
| OF-151 — Channel-list read failures look like an empty archive | FIXED | Installed 2026-11-19: initial failure shows an explicit unreachable alert plus Retry with 19 rows retained; Retry recovers in one click; a failed refresh keeps rows; a stale slower read never overwrites the newer list. |
| OF-152 — Local Diagnostics reads hid independent results — each read owns its status; installed count failure/pending callback, server recheck, error recovery and truthful export verified. | FIXED | — |
| OF-153 — Channel manager and onboarding silently stop at the first page | FIXED | Installed 2026-11-19: a synthetic two-page total of 60 renders all 60 with both ends visible; a missing second page is reported as incomplete with Retry and prior rows kept. |
| OF-154 — Failed status counts masquerade as a healthy empty archive | FIXED | Installed 2026-11-19: 400 rapid samples mid-drain gave 275 storage_busy responses, every one carrying status_observed_at and a non-empty archive, plus 125 healthy reads with real counts. |
| OF-155 — Offline tests contacted acquisition — mock the actual requests feed transport and provide deterministic feed input for real concurrent channel writes. | FIXED | — |
| OF-156 — Disposable gate omitted recorded DOM — include the referenced fixture; unchanged extraction/end assertions pass offline. | FIXED | — |
| OF-157 — Failed scheduled X attempts hide explicit manual Retry | PARTIAL | Verify native popup condition; app Retry/capture pipeline passed. |
| OF-158 — Paused YouTube restart lost manual hold — retain same paused row and rebuild its driver; installed restart/native Resume/re-Pause preserve counts and queue. | FIXED | — |
| OF-159 — Manual backup false timeout — explicit backup waits for completion; lost replies report an unconfirmed outcome, with native long-wait/success/lost-response proof. | FIXED | — |
| OF-160 — Merged → OF-123 | MERGED | — |
| OF-161 — Optional checkpoint rejected by concurrent UPDATE — existing finish preserves durable COMMIT/WAL; exact contention, abrupt reopen and installed successful run verified. | FIXED | — |
| OF-162 — Malformed/HTTP-rejected success trusted — strict response envelopes preserve retained source; native read/direct/staged rejection and exact IDB/popup recovery verified. | FIXED | — |
| OF-163 — Offline harness duplicated repository modules — guard-only PYTHONPATH preserves one namespace; unchanged responsiveness and full backend suite pass. | FIXED | — |
| OF-164 - Recovered queue hid partial X continuation - explicit X-only collection Retry preserves prefix/counters; native app and popup successors/source readback verified. | FIXED | - |
| OF-165 - Library search author filter stays ambiguous for the exact suggested candidate | FIXED | - |
| OF-166 - X quoted-post detail capture failure terminates the run | FIXED | Tall-article scroll budget now scales to the remaining distance. Live-verified 2026-11-18: the @coldemailchris article that failed four times is stored complete (35,787 chars, 639 blocks, authored closing line) in run_20261118_154114_a219b8. |
| OF-167 - Attention banner counts all historical unresolved errors - current-run actionable counts now live (3 vs 1885 historical rows). | FIXED | - |
| OF-168 - Error-card Retry no-op for failed scheduled runs | FIXED | - |
| OF-169 - Library search 500s on a large archive - semantic scoring now reads the in-memory chunk index instead of the nested vector column; live all/tweet/thread/article/transcript return semantic scores. | FIXED | - |
| OF-170 - Backup snapshot 500s on a large archive - batches halve after a vector-allocation OOM and the pool is reclaimed between them; live snapshot of the 954MB archive verifies in 283s. | FIXED | - |
| OF-171 - LLM "Test connection" 400 "contents is not specified" - the test now sends the `test` layer's real text body; live provider answers about quota/availability instead of a missing body. | FIXED | - |
| OF-172 - LLM queue ignored the provider's own backoff on 429 - `retryDelay`/"retry in" now sets the retry time; live queue went quiet for 3h+ after the quota burst instead of retrying every 15 minutes. | FIXED | - |
| OF-173 - Transcript search silently lost every semantic score - per-term freshness signature plus explicit rewrite invalidation; live kind=transcript returns real `semantic_similarity`. | FIXED | - |
| OF-174 - Abandoned backup attempts leaked DuckDB spill directories - stale-attempt cleanup called `unlink` on a directory and never removed it; it now removes directories too, live-verified. | FIXED | - |
| OF-175 - One unverifiable thread member still terminates the whole X run - the reusable detail tab failed to navigate within a fixed 10s window on a quoted-thread member and the run terminalized (71 saved / 1 failed) instead of delivering a marked partial. | FIXED at the run finalizer | - |
| OF-177 - A provider-wide 429 became 1,282 per-row parks, with no circuit breaker and no attempt ceiling - the queue honours the provider's `retryDelay` per row (OF-172, correct) but has no concept of "the provider is down", so one global limit parks every item independently; `*_attempts` is incremented and never read, and a transcript over `max_input_chars` is expressed as a 30-day retry rather than a terminal rejection. | FIXED (`e8b75a3`) | Live gate: the 03:00 EST wake must turn 1,282 parks into one gate, not a second stampede. |
| OF-178 - A NULL timestamp cutoff silently hid every row written after an empty index build - `_refresh_table` takes the incremental path when `max(ts)` is NULL, and `>= NULL` selects nothing while the new signature is still stored as seen, so the rows stay invisible until the 30-minute full rebuild (19 of 25 trials lost the first row). | FIXED | - |
| OF-179 - A cold index build runs out of memory on the transcripts freshness check, so every query answers SEARCH UNAVAILABLE - the `chunk_spans` JSON backstop needs ~169 MiB of operator memory and the 244 MiB ceiling is consumed before its 16 MiB allocation; evict-then-retry cannot free operator memory, so both attempts fail. | FIXED | - |
| OF-180 - The queue served the 314 un-batchable videos before the ~1,300 text rows that cost 11 requests, so under a scarce daily quota every post, thread and article an agent reads stays a placeholder for ~16 days while the cheapest, highest-coverage work waits behind it. | FIXED (`next_llm_job` reordered) | Live gate: the 03:00 EST wake must show short/long batches first and boxes last. |

## OF-177 - A provider-wide 429 became 1,282 per-row parks

- **Status:** FIXED (`e8b75a3`) - live gate pending the 03:00 EST wake.
- **Classification:** product failure
- **Established cause:** Not a duplicate of OF-172. OF-172 fixed the *right* thing - the queue now honours the provider's own `retryDelay` instead of retrying every 15 minutes - and that fix is correct. The defect is what the queue did with that number: it recorded it **per row**, so a limit that applies to the whole provider was materialised as an independent park on every item. There was no circuit breaker anywhere: the queue had "this row failed", never "the provider is unavailable". Three consequences followed from the same missing concept. (1) `ai_attempts` / `box_attempts` were incremented in `_fail` and **never read** by `next_llm_job`, `next_catchup`, `next_backfill` or `queue_status`, so there was no ceiling and no escalation. (2) `process_box` raised `retry_after=30 * 86400` when a transcript exceeded `max_input_chars`: a permanent condition expressed as a 30-day retry. (3) A global limit and a per-row failure were indistinguishable in every surface.
- **Evidence:** Read-only audit of the verified backup `data/backups/backup_20261118_152136_394847.duckdb`. Tweets 789 failed / 441 null-pending, articles 25 failed / 3 pending, threads 134 failed / 5 pending, transcripts 314 box-failed / 515 pending. **Every** failed row carried `retry_after = 2026-11-19 02:59:59-03:00:00`, i.e. ~13 h from the moment of failure, because Gemini's real `retryDelay` was copied onto each row. Only ~11 topic boxes and zero short/long/thread summaries have ever completed, which is why almost every manifest row an agent reads is a placeholder string rather than an AI description (D-060's promise, unimplemented on ~99% of rows).
- **Fixed as (Littlebird, 2026-11-18):** a provider-shaped failure (408/429/5xx, or a transport error carrying the provider's own `retryDelay`) trips one in-memory gate (`_PROVIDER_GATE`) and leaves the row pending with its reason in `ai_error`/`box_error` - the per-row `retry_after` already stored stays the durable backstop, so a cold restart costs one probe call, not 1,282. `step()` refuses to reach the provider while the gate is open. The attempt ceiling now reads the columns already written and, at the ceiling, the row goes `terminal`; terminal is operator-reversible via `requeue_terminal` and `POST /v1/llm/requeue`. Content-shaped conditions are terminal at first failure (`PermanentJobError`; the oversized transcript is the first tenant). `queue_status` reports `pending / waiting / needs_attention / done`, and the gate is a banner from `/v1/llm/status`, never a bucket. Live in Core: `/v1/llm/status` reports the four buckets and an unpaused `provider_gate`.
- **Tried / results:** the seven tests in `tests/test_llm_queue_of177.py`, plus the two `tests/test_topics.py` tests rewritten from the old per-row park to the gate. Backend 569 tests OK (skipped=2).
- **Not yet tried:** the live 03:00 EST wake. Not re-armed, per Littlebird (e): the 1,282 rows wake on their own schedule into the fixed queue.
- **Timezone note (2026-11-18, from Littlebird):** the machine's system timezone is GMT-5 (EST) while Bharat's day runs on IST, and these rows carry a `-03:00` offset. Every schedule in this project must therefore be stated with an explicit offset ("03:00 machine-local EST = 13:30 IST"), never bare. Changing the machine timezone is Bharat's decision - it would move every `schtasks` trigger, including BraveDebugWatcher - so it is logged here and left alone.
- **Dependencies:** D-062 (operational decisions are mine, but the model/quota strategy is Bharat's), D-060 (the manifest promise this defect breaks).
- **Related:** OF-172 (the honoured-backoff fix this defect sits on top of), OF-081 (a complete source with no durable record of a failed embedding), OF-048, OF-049, OF-065.
- **Next action:** Observe the 03:00 EST wake. Expected: the parked rows become due, the first provider call either succeeds (and the queue drains at 20/day) or 429s once and trips the gate, with `waiting` staying small and `needs_attention` staying at 0. If instead a second per-row park cycle appears, this entry reopens.
- **Follow-on, same root (2026-11-18, direct user directive):** the queue also spent one request per item, so a 250k-tokens-per-minute window was being paid for with a few hundred tokens. Bharat's words: "just give lots and lots of items to Gemini in one time ... minimum number of requests are made". Now one request carries a whole budget-sized batch - short posts up to 150 per call (`short_tweet_batch`/`short_batch_chars`), long posts/threads/articles up to 60 per call (`long_batch_items`/`long_batch_chars`) - and every result comes back keyed by the id that was sent, so a missing or garbled item is retried on its own row and never applied to a neighbour. The response ceiling is the binding constraint, so `call_llm` raises `maxOutputTokens` to 65,535 on every call (the 8k default would truncate a batch mid-array and lose all of it), including bodies already stored in settings. 150 and not more because Gemini counts thinking tokens against that same ceiling, and a truncated array loses - then re-parks - every row in it; if it does truncate anyway, `_strip_json` now keeps the complete objects that did arrive and the missing ids are retried on their own rows, so the blast radius of one bad response is the tail of one batch, never 150 rows. Measured on the verified backup: 612 short posts -> 5 requests, 398 long items -> 7 requests, against 58 + 398 before; boxes stay one request per video because a transcript is up to 700k characters. Evidence `%TEMP%\opencode\batch_plan.py`. Two failure modes batching itself introduced are closed the same day: the live model is `gemini-4-hydrogen` on `v1alpha`, so a ceiling it rejects would answer 400 - a content-shaped error that would have terminalised every row - and `call_llm` now steps 65,535 -> 32,768 -> 16,384 -> 8,192 on a `maxOutputTokens` rejection and remembers the accepted rung for every later call; and an item the model simply leaves out of a batch (`BatchGap`) no longer spends the row's attempt budget (20 chances, not 5), so a truncating model cannot terminalise good rows by dropping the same tail. The whole drain is rehearsed end to end without spending a request (`tools/drain_dry_run.py`, stub provider, clock moved to the wake, disposable backup): 1,263 due rows cleared in **325 requests** (314 boxes + 4 short batches + 7 long batches), every row completed, **zero parked, zero terminal**, and the selector then returned nothing.

## OF-180 - The cheap text backlog queued behind the expensive videos

- **Status:** FIXED (2026-11-18) - live gate pending the 03:00 EST wake.
- **Classification:** product failure (selection order, not batching)
- **Established cause:** `next_llm_job` checked transcripts first and returned the newest due video whenever one existed, before ever looking at posts. That was defensible when every item cost one request and boxes were the flagship feature; batching inverted the economics and nobody re-checked the order. A video cannot be batched (a transcript is up to 700k characters, one request each), while 150 short posts or 60 long items share one request. So the queue spent its whole allowance on the 314 videos - 314 requests - while the 1,263 text rows that would have taken 11 requests, and that are what `manifest` actually prints for posts, threads and articles, sat untouched.
- **Evidence:** `tools/drain_dry_run.py` against `data/backups/backup_20261118_152136_394847.duckdb` on `e923ea6`: `jobs: 325 ... by kind: {'box': 314, 'short': 4, 'long': 7}` - all 314 video calls completed before the first post batch was even selected. At the free tier's ~20 requests/day that is ~16 days of video-only work with zero descriptions on any post.
- **Fixed as:** text first, videos last. `next_llm_job` now returns a due short batch, then a due long batch, then one video. Nothing about the video path changed; it simply waits until the cheap work is done, and because new captures keep arriving the box lane still gets the remainder of every day's allowance (~13 of 20 requests at current volume). The test that encoded the old order (`tests/test_topics.py`, "boxes outrank tweets") now asserts the new one, and `tests/test_llm_queue_of177.py` pins it: a due batch of posts must not queue behind a due video, and the video is still served once the text is done.
- **Tried / results:** backend 586 tests OK (skipped=2) after the reorder. The full drain was rehearsed end to end on the committed batching code before the reorder (`e923ea6`): 1,263 due rows, 325 requests, zero parked, zero terminal, nothing left to select.
- **Dependencies:** D-060 (the manifest promise), D-062 (ordering is an operational decision), `docs/QUOTA-ONE-PAGER.md` (the quota that makes order matter).
- **Related:** OF-177 (the batching follow-on that changed the economics this order was written for).
- **Next action:** Observe the 03:00 EST wake. Expected: `short` then `long` jobs first (~11 requests), then boxes; `waiting` falls on the text tables to 0 while boxes drain at whatever the allowance leaves.



Purpose, kept in the file header: this ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch.

- Structure: the file has two tiers — the index table at top, and at most one detail section (`## OF-0NN`) per entry. Only entries that are OPEN, PARTIAL, or DEFERRED may have a detail section. Every FIXED entry lives only as an index row.
- Capture trigger: the moment you observe any app-related failure, however small, record it in this file before moving to anything else. This is mandatory.
- Before assigning a new ID: search the index for an existing failure with the same root cause. If one exists, update that entry — new ID only for a genuinely new root cause.
- The file is EDIT-IN-PLACE. A new observation about an existing failure updates that failure's fields directly. Never append dated update subsections. Never create a second entry for a known failure.
- New failure = new entry with the next stable sequential ID (OF-0NN), an Index row, and a detail section. Nothing else ever appends to the bottom of the file.
- Retirement: when an entry becomes FIXED with no remaining unverified live gate, replace its detail section with nothing and shrink its index row to: what it was, and the rule or mechanism its fix produced. The full fix history stays in git, not here. If any live gate remains NOTRUN or BLOCKED, the entry is not retired — its Next action is that gate.
- Re-evaluation: when repairs in an area are installed and verified, re-check every OPEN entry in that area and update or retire each one accordingly. Do not leave an OPEN entry pointing at evidence from before the area was repaired.
- Merged entries: a merged ID exists only as an index row stating "Merged → OF-0XX". It never gets a detail section.
- Index rows are summaries only: one-line failure, Status, and Next action. Evidence detail never goes in index cells — it lives in the entry's detail section.
- Evidence discipline: one identifier (path, ID, or run reference) per claim. No raw timestamp dumps; git and evidence JSON files hold the full record.
- Entry contract (applies to every detail section). Each always shows, each in its named field: (1) Status; (2) Hypothesis / established cause; (3) Evidence; (4) what has been tried, with results; (5) what has not yet been tried, if anything; (6) Dependencies; (7) Next action. When a new observation changes none of these, it does not belong in this file.
- Hypothesis discipline: always state the current best hypothesis the evidence supports, never stronger. Revise it in place the moment new evidence arrives. Never promote a hypothesis to a confirmed cause without evidence. When a hypothesis is superseded, replace it with the new one and mention the superseded one in a single line (the full prior text is in git history).
- Preserve NOTRUN and BLOCKED wherever live evidence is absent. A passing code or fixture test never establishes live behavior.
- Every observation is classified exactly once: product failure, user-reported, or tool/sandbox-only verification blocker. State it in the right field; do not re-disclaim it elsewhere.
- Link related observations rather than multiplying root causes. One underlying failure keeps one entry; use the Related field and stable IDs to connect them.
- Include enough source paths, run IDs, and identifiers for a future session to resume without reconstructing prior diagnosis.
- Record results, not intentions. No "pre-retry" or "about to try" entries; update the entry after the result exists.
- Git history is the audit trail; no history narratives in this file.

## OF-001 — Core availability and durable startup

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Managed launch/child ownership, native readiness budget and output-drain faults were established and repaired. Older unexplained disappearances/startup delay remain unattributed.
- **Evidence:** docs/CORE-RELIABILITY-CHECKS-OCT09.md: crash recovery and sole-owner preservation PASS. docs/CORE-SLOW-RESTART-OCT10.txt: later idle stack does not establish slow-start cause.
- **Tried / results:** Managed task retries child exit after15s, direct-file logs and guarded maintenance stop installed; absent-Core UI worked before migration.
- **Not yet tried:** NOTRUN: logon/reboot, battery,72h soak, killed supervisor/hung Core and startup-delay cause.
- **Dependencies:** Sole Core owner; stop supervisor before maintenance; migrated-origin Start has a separate linked gate.
- **Related:** OF-108
- **Next action:** Verify installed logon/recovery when functional work is complete; if delay recurs, sample the alive loading child without restarting it.

## OF-002 — X stalls without terminal failure

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Orphaned rows lacked terminalization; a deadline guard does not establish fine-grained stall detection.
- **Evidence:** run_20261007_004246_540453: zero-count running row stopped without collector ACK.
- **Tried / results:** Thirty-second watcher and terminal deadline tests pass; active failures now surface, but stalled-source breadth is unverified.
- **Not yet tried:** NOTRUN: live deadline expiry, stalled-member Stop and offline/dead-worker distinction.
- **Dependencies:** Linked lifecycle and rendering recovery; bounded owned live case.
- **Related:** OF-003, OF-129
- **Next action:** Verify a real held/stalled collector reports its cause and allows acknowledged control.

## OF-003 — Run lifecycle, first-failure visibility and Stop

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Core-only Pause and paused-run discovery/UI lost the collector; ACK/status repairs installed. Missing pre-delivery stage/current-post reporting was also confirmed and repaired with one run-bound local activity snapshot; Core remains authoritative for stored counts.
- **Evidence:** docs/X-OVERVIEW-PAUSE-RETEST-OCT10.json: installed app Pause/Resume and held DOM PASS. docs/X-POPUP-LIFECYCLE-OCT10.json: popup.html controls/paused Diagnostics Stop PASS. docs/X-GENERAL-OBSERVER-EXCEPTION-OCT10.json: actual observer loss held same run before/after commits.
- **Tried / results:** Terminal revival/offline Stop/current paused status repaired. Activity regressions FAIL-before/PASS-after;88focused tests/full build pass. docs/X-LIVE-ACTIVITY-OCT15.json: native View progress shows current post with zero counts, delivery then settled success/counts; two parents/model/spans pass; production stopping/cap restored. Latest cleanup/volume proof supersedes prefix replay. docs/X-NATIVE-ORDINARY-STOP-OCT15.json proves ordinary-detail Stop/unchanged delivery/owned cleanup/user state. docs/X-NATIVE-THREAD-STOP-OCT15.json proves thread-extraction Stop/unchanged five ACKs/cleanup; window changed with unknown attribution, so preservation/minimized scope is unproven. Five preceding parents match observed canonical text/normalization/model/spans. Installed member Pause/Resume retains prior ACKs/completes pending root; deliberate Stop cleans owned tabs (docs/X-MEMBER-PAUSE-RESUME-LIVE-OCT15.json). Direct/staged post-Stop commit fences/native Retry pass; OF-134 retired.
- **Not yet tried:** NOTRUN: exceptional activity/recovery visibility, toolbar lifecycle, first-member/stalled boundaries and full restart/notice semantics.
- **Dependencies:** preserve ACK/current item and immutable terminal history.
- **Related:** OF-002, OF-116, OF-129
- **Next action:** Finish remaining lifecycle boundaries after the recovery rendering repair.

## OF-004 — Unexpected manual runs and scheduled overlap

- **Status:** PARTIAL
- **Classification:** user-reported
- **Hypothesis / established cause:** Alarm trigger defaulted to manual; historical unexplained launch origin remains unknown.
- **Evidence:** run_20260923_171031_bb2854: user denied clicking; original origin was not retained.
- **Tried / results:** Scheduled dispatch/active-run guard and explicit automatic_retry provenance implemented; source tests/build pass. Installed 2026-11-12: observed the 07:00 America/New_York due window - Core last_attempted_at stayed at 2026-10-29, no new run was created, paused run and outbox (0) untouched, errors.log has no today entries (docs/X-SCHEDULED-DUE-ATTEMPT-NOV12.json). Outcome consistent with scheduler suppression/coalescing because a paused run already exists; provenance and daily-date consumption not verified by this single observation.
- **Not yet tried:** NOTRUN: installed due alarm/manual race,15-minute/five-check preflight and same-attempt daily-date rules.
- **Dependencies:** Source scheduler/extension alarms; no duplicate collector.
- **Next action:** Observe one real due attempt and verify provenance/coalescing/date consumption.

## OF-005 — X capture completeness and navigation reliability

- **Status:** PARTIAL
- **Classification:** user-reported
- **Hypothesis / established cause:** Expansion/article/quote and observation gaps had multiple repaired causes; remaining fidelity breadth must not be inferred from item counts. Offline regressions establish test-only traversal shortcuts hid production behavior and a stable empty viewport falsely returned successful source completion before any tweet mounted (docs/X-PRODUCTION-TRAVERSAL-OCT19.json).
- **Evidence:** docs/X-OBSERVED-ROOT-RECONCILIATION-OCT14.json:204 distinct committed/directly observed roots,0 gaps. docs/X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json:366 parents/33 threads pass structural audit.
- **Tried / results:** Combined/nested quotes, long posts and direct/quoted articles now have installed source/storage proofs; obsolete <200 claims removed. Controlled visible rate-limit/challenge banners yield durable Diagnostics errors/zero deliveries/ACK and owned cleanup; challenge auto-terminal failed, rate-limit deliberately stopped after error (docs/X-SOURCE-BLOCKERS-LIVE-OCT15.json). One prose-false-positive regression PASS.
- **Not yet tried:** NOTRUN: remaining exceptional source/metadata/DOM/end cases in docs/X-CONTENT-ACCEPTANCE.md.
- **Dependencies:** Preserve verified prefix and the paused collector. Offline source traversal now uses the production loop:102 focused tests PASS; both prior traversal cases and the empty-bottom regression FAIL-before/PASS-after. Installed empty-shell case remains NOTRUN; docs/X-PRODUCTION-TRAVERSAL-OCT19.json owns scope.
- **Related:** OF-025, OF-036, OF-043, OF-129
- **Next action:** Continue exceptional cases only; no repeated200-root traversal for narrow patches.

## OF-007 — Run now inert report / dispatch acceptance

- **Status:** PARTIAL
- **Classification:** user-reported
- **Hypothesis / established cause:** Original inert-button report was unverified; subsequent live clicks dispatch jobs. All-source/control breadth remains open.
- **Evidence:** docs/X-RETRY-LIVE-OCT13.jsonl: native X Retry dispatches and stores; source Run now tested in later fault probes. docs/DIRECT-CAPTURE-EVIDENCE-2026-11-19.json: installed 2026-11-19 00:45 EST real "Run now" control dispatched the **all-source cascade** - X `run_20261119_054507_67975c` (success, 8 saved / 0 failed) and YouTube `run_20261119_054507_8af55a` started in the same second, proving one click fans out to both collectors on the installed build; user's own x.com/home tab untouched.
- **Tried / results:** Run-specific dispatch/coalescing exists; driverless X Retry repaired separately. Installed 2026-11-12: idle reload of an isolated owned non-collector X tab (x.com/home) completed with readyState complete, no error markers and no collector side-effects; user's own x.com/home tab preserved untouched (docs/X-RECEIVER-RELOAD-NOV12.json). Installed 2026-11-19: all-source "Run now" cascade PASS (see Evidence) - this closes the "every popup/app/all-source Run now cascade" branch for the source/all success path. Run now while a paused run exists deferred: it is a state-changing action (chrome.runtime RUN_NOW source=all) that could coalesce/resume the preserved paused run run_20261030_011101_66447c before the planned deliberate Batch-2 resume; no coalescing/guard observation made this pass.
- **Not yet tried:** NOTRUN: pending/offline/mismatch and paused-run branches of Run now. NOTRUN: Run now while paused run exists (deferred, state-changing; see Tried/results). All-source success cascade is now PASS (above).
- **Dependencies:** current context/executing bytes and UI matrix.
- **Related:** OF-109
- **Next action:** Complete unpassed Run now control branches after X recovery.

## OF-008 — YouTube channel, transcript and persistence pipeline

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Discovery identity/date, queue/progress, public transcript API, persistence, transport classification and staging contracts had established defects. Current upstream IP/availability responses are not proven product causes.
- **Evidence:** docs/ARCHIVE-PARENT-VECTOR-AUDIT-OCT18.json: verified snapshot500tracks plus13new owner-HTTP tracks pass parent hash/cues/chunk coverage/vector integrity; live summaries report513tracks. docs/CHANNELS-POSTBOOT-UI-OCT12.json:18 tracked channel objects/rows match owner after reboot. docs/YOUTUBE-PARENT-READBACK-OCT10.json: full-source audit. docs/YOUTUBE-NATURAL-RECOVERY-OCT12.json: natural cooldown recovery PASS.
- **Tried / results:** October18 installed native same-row restart Resume commits24new transcripts; several real feeds return upstreamHTTP500 and unknown video classifications retain pending sources. No acquisition browser tabs; final job outcome partial with one blocked transcript in docs/YOUTUBE-RESTART-RESUME-LIVE-OCT18.jsonl.  Approved Mitchell Add and45 complete parents audited; API-only acquisition, policy/language/retry/queue/cancellation and long source repairs installed. Source/raw cues/end/spans/vectors retained;30-parent audit preserved an older generated snapshot differing from current captions rather than rewriting it. Natural scheduled sync 2026-11-13 12:07-05:00 (run_20261113_170749_bbfba8) exercised previously NOTRUN natural cases live: CAPTIONS_DISABLED (video _PDyuT197r8, subtitles disabled by uploader) and NO_MATCHING_LANGUAGE (video blFyqYF1LSI, only auto-generated fr/pl/pt tracks, all marked TRANSLATABLE; en requested, translation NOT exercised) both occurred; 2x DISCOVERY_PARTIAL ("Channel page has no discovery data." UCjNrOMGm7_ODMMBS-71xBcA; "Video type unknown: bOXXksb_5_Q" UCHw2Es0h8FsZDdt7x4Ibxwg) and 7x YOUTUBE_CLASSIFICATION_UNKNOWN (pending sources retained across 8 channels) left youtube_state=partial with 831 stored records; all retryable=false per /v1/status.
- **Not yet tried:** NOTRUN: aggregate queue-progress retest; natural304/redirect/track/no-caption/translation/live/post-premiere cases; installed network failure/recovery and exceptional cap/policy combinations.
- **Dependencies:** Sole owner; cap45/English/both policies baseline; approved Mitchell ID UCCGG9j6abrpdKNgKlMBh6Ag.
- **Related:** OF-023, OF-081, OF-089, OF-091, OF-148, OF-149
- **Next action:** Resume remaining API-source/recovery gates after X; do not flood blocked sources or invent archive completion.

## OF-009 — Extension Start backend fails

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Launcher ownership/readiness and shared UI refresh caused absent-Core Start failure; original-origin fix live-verified, migrated native origin not yet proven.
- **Evidence:** docs/CORE-START-UI-SERIAL-RETEST-OCT09.json: actual offline Start/sole child/header/receipt PASS before migration.
- **Tried / results:** Managed task, native bridge and serialized UI receipt refresh installed.
- **Not yet tried:** BLOCKED: migrated-origin cold Start live action; logon/reboot in OF-001.
- **Dependencies:** Fixed origin/native host and sole owner.
- **Related:** OF-108
- **Next action:** Verify migrated absent-Core Start when the blocked live action is available.


## OF-021 — X content receiver absent after reload

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Missing receiver/classic-bundle and reload dispatch defects repaired; historical causes not all attributed.
- **Evidence:** docs/X-PRODUCTION-RESTORE-OWNERSHIP-OCT14.json: executing restored worker matches disk. docs/X-WORKER-NO-DEBUGGER-POSTACK-OCT14.jsonl: scoped remount/recovery PASS.
- **Tried / results:** Standalone classic content build; idempotent injection and known missing-listener retry installed.
- **Not yet tried:** NOTRUN: remaining stale-document/reload/reinjection boundaries; minimized before-first-ACK recovery PASS, later boundaries NOTRUN (OF-129).
- **Dependencies:** idle reload only.
- **Related:** OF-113, OF-120, OF-129
- **Next action:** Verify remaining owned-document receiver boundaries after rendering repair.

## OF-026 — Settings policy shows wrong persisted selection

- **Status:** FIXED 2026-11-18 (`0beffd1`)
- **Classification:** product failure
- **Hypothesis / established cause:** Persisted visible_on_demand policy had no matching select option.
- **Evidence:** 5209ebd: live matching option and unchanged save/readback passed. **Closed 2026-11-18:** the remaining question was whether an alternate policy value is actually consumed downstream, not merely stored. The archived-live policy switch was the case in point: `channels.include_archived_live` was saved by Settings and read by nothing. The predicate is now single-sourced in `core.archived_live_allowed` and used by all three pipeline gates; live PUT false -> GET channels=false youtube=false -> restored true/true. Pinned by `tests/unit/test_settings_consumers.py` (6 gate tests).
- **Tried / results:** Matching option/type/aliases implemented; baseline restored; consumer enforcement implemented and measured.
- **Not yet tried:** Nothing on the recorded finding. The *account mismatch* policy is a separate, still-inert switch - filed as OF-183 rather than folded in here.
- **Dependencies:** Keep account baseline.
- **Related:** OF-058, OF-030, OF-183
- **Next action:** None.

## OF-028 — Library search falsely empty / overlapping responses

- **Status:** FIXED 2026-11-19 (installed verification of the two remaining branches)
- **Classification:** product failure
- **Hypothesis / established cause:** Stale/fresh status transitions reissued successful Library searches; controlled FullApp regression and installed suspension/resume prove the corrected known-reachable flag avoids refetch/loading. Silent errors and overlapping-response ownership have prior repairs; remaining exceptional response gates are unverified.
- **Evidence:** docs/LIBRARY-REFRESH-TRANSITIONS-OCT19.json owns current actual request trace. docs/SEMANTIC-LIVE-OCT11.json: normal search/filter/full parents pass installed scope. **Installed verification 2026-11-19** on the built extension:
  - **Racing searches, older one resolving last:** a first search was delayed 8 s and returned a single `STALE ITEM` while a second search submitted in the same mount returned the real pool. After the delayed response landed the page held **50 real result cards**, the stale row never appeared, and no error was shown - `latestRequestId` ownership holds in the installed app.
  - **Rejected search:** a `500` with `{ok:false, error:{code:'SEARCH_FAILED'}}` renders **"Could not load library items (SEARCH_FAILED). Try Search again."** and never **"No matching documents found."** - a rejection is not presented as an empty archive.
- **Tried / results:** Stale transition regression FAIL-before/PASS-after;27related tests and full production build PASS. Installed semantic card, all267native paged cues, exact9877char parent and timestamp URLs PASS independently (docs/NEW-TRANSCRIPT-SEMANTIC-RETRIEVAL-OCT18.json).  Explicit load errors/latest-owner guard and paging installed.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** read-only archive.
- **Related:** OF-039, OF-050
- **Next action:** None.

## OF-030 — Settings account/channel aliases disagree

- **Status:** FIXED 2026-11-18 (`0beffd1`)
- **Classification:** product failure
- **Hypothesis / established cause:** Deep merges retained stale preference aliases; mirrors now use UI precedence.
- **Evidence:** docs/SETTINGS-LIVE-OCT11.json: live edited aliases/save/reload/original restoration PASS. **Closed 2026-11-18:** the last alias with no mirror was `include_archived_live` - Settings wrote `channels.include_archived_live` and the runtime read neither that key nor `youtube.include_archived_live`. config.py now mirrors it like every other UI key, and the pipeline consumes it. Live: PUT `{"channels":{"include_archived_live":false}}` -> response and GET both report `channels=false youtube=false`; restored true/true.
- **Tried / results:** Handle/policy/cap/language/Shorts/live mirrors repaired; API regressions pass. `tests/unit/test_settings_consumers.py` pins the mirror for every UI key and the gate for each level.
- **Not yet tried:** Nothing on the recorded finding. `accounts.background_policy` is saved and mirrored but read by no consumer - a different setting, filed as OF-183.
- **Dependencies:** preserve baseline.
- **Related:** OF-031, OF-008, OF-026, OF-183
- **Next action:** None. Any new UI key must land with a mirror and a consumer in the same commit.

## OF-031 — Settings schedule diverges from scheduler / invalid input

- **Status:** FIXED 2026-11-18
- **Classification:** product failure
- **Hypothesis / established cause:** UI schedule fields diverged from scheduler; malformed/null input reset defaults.
- **Evidence:** docs/SETTINGS-LIVE-OCT11.json: save/reload aliases and timezone rejection PASS. **Closed 2026-11-18 with the production schedule in place:** `GET /v1/status` reports independent due times per source - `next_due_times: {"x":"2026-11-19T07:00:00-05:00","youtube":"2026-11-19T09:30:00-05:00"}` under `time_zone: America/New_York` - so the two sources no longer share one instant. DST boundaries are covered by `test_timezone_and_dst_schedule_evaluation` (spring-forward 2026-03-08 and fall-back 2026-11-01); invalid IANA zones are rejected without touching the file (`test_invalid_timezone_update_preserves_settings_file`); a corrupt file falls back to defaults with `automatic_enabled` forced off (`test_corrupted_file_recovery`). `tests.unit.test_scheduler` 10/10.
- **Tried / results:** Independent HH:MM/shared timezone and validation implemented; tests pass; independent due firing observed live.
- **Not yet tried:** Sleep/resume across a due instant is still observed only through the morning run, not forced. It is not a code path this entry owns - the scheduler recomputes due from the clock on each tick.
- **Dependencies:** Complete the linked gates before retirement. Source review also establishes that legacy single-item staging bypasses the atomic receipt/cancellation path, replaces invalid UTF-8 and deletes staging before counter/error updates; four legacy regressions FAIL-before/PASS-after: counter rollback retains staging, replay does not recount, cancellation holds for explicit Retry, invalid UTF-8 remains retained. Both legacy item and staged batch formats now share the direct-envelope commit helper.
- **Related:** OF-004, OF-054
- **Next action:** Verify independent due-source/date behavior with restored production settings.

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

## OF-033 — Core responsiveness during storage and logging

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Blocking async handlers, storage lock waits and output-pipe logging were established; all historical timeouts cannot be attributed to one cause. Seven controlled ASGI cases establish settings read/write, run start, channel Add/update, Retry and alias operations blocked unrelated requests until release. These now execute through the thread pool; HTTP parsing/response/background-task behavior is retained.
- **Evidence:** docs/CORE-RELIABILITY-CHECKS-OCT09.md: real logging.flush stack/direct-file repair. tests/unit/test_youtube_sync_responsive.py: explicit sync barrier FAIL-before/PASS-after.
- **Tried / results:** Direct/final-chunk35s response regressions FAIL-before/PASS-after with bounded120s ingestion; ordinary8s reads unchanged. Installed native staged Retry waits35s for actual final fetch, receives real receipt, preserves counts/ACK and empties queue (docs/X-DELIVERY-INSTALLED-OCT21.json). Threaded HTTP/MCP and cached status installed. Rich X delivery6e7569 timed out at30s while Core committed7records (embedding25.159s/write3.270s); no crash/lock cause established. Automatic replay recovered one root/one batch ACK, outbox0 and unchanged3saved/4updated counts without manual Retry. Whether replay overlapped the initial request or contributed to latency remains UNESTABLISHED. Evidence: docs/X-RELOAD-RECEIVER-LIVE-OCT21.json. Earlier403571 receipt-read interruption recovered and finished; it is not held. Measured 2026-11-12 (read-only, Core healthy): fresh-query semantic search costs 36.4s/52.5s and a REPEATED identical query still 42.5s - no per-query cache; UI search timeout is30s (api.ts search) so UI semantic search cannot complete at current latencies; non-embedding filtered searches ~166ms (docs/X-SOURCE-PROJECTION-NOV12.json). Earlier installed slow operation (NOV12): GET /v1/search with fresh query token '{' completed in38.8s (earlier plain query fast; fresh-query embedding suspected, cause not sampled). Same query submitted twice from installed Library UI timed out with explicit "Could not load library items (TIMEOUT)" plus retry affordance; app request timeout is shorter than Core completion time, so first-time semantic queries reliably fail in the UI. Evidence session: app tab app.html#/library, 2026-11-12 ~19:0x-05.
- **Not yet tried:** NOTRUN: installed deliberately slow source/concurrent resource/busy-UI/long-soak scope. 2026-11-18 responsiveness measured live (Core PID 20904, healthy, drain running): during a **22.8 s** `/v1/search` `/health` stayed at n=76 min 2 ms median **11 ms** max 819 ms and `/v1/status` at median 3 ms max 438 ms, 0 errors; the repeated 26.4 s query was the same. So the transport and the status surfaces keep answering while a slow read runs - the latency is the read's own work (fixed for the word-count part in OF-050), not a stall.
- **Dependencies:** health ready differs from storage busy. Offline thread-boundary evidence: docs/REQUEST-WORK-BOUNDARIES-OCT16.json;92 affected tests PASS. Initial missing shared threadpool import was corrected before the passing run.
- **Related:** OF-001, OF-102
- **Next action:** Measure exact installed slow operation/health/control responsiveness; sample stack if it actually stalls. Open item: installed Library UI timeout (< Core 38.8s first-query completion) makes fresh semantic queries fail in the UI — verify app HTTP timeout vs Core search bounding and repair the boundary.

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


## OF-039 — Library remains OFFLINE after Core recovery

- **Status:** FIXED 2026-11-19 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** Library lacked reconnect refresh; Settings failed initial read remained a loading screen with no retry.
- **Evidence:** docs/SEMANTIC-LIVE-OCT11.json: Library recovery PASS; installed Settings remained loading after healthy Core. **Installed verification 2026-11-19** on the built extension, failing only `/v1/settings` (and later only `/v1/status`) through an in-page `fetch` override:
  - **Settings mount with Core unreachable:** an explicit error with a **Retry settings** button and **zero inputs** - never an endless loading screen.
  - **Retry with Core back:** the full form returns (21 inputs, 1 select, Save enabled), error gone.
  - **Unsaved draft across a connection transition:** a draft value typed into the X schedule field read back as the draft, survived the shell going `Core Offline` and coming back, and the header returned to **Core Connected** on its own - the "remains OFFLINE after Core recovery" defect is gone.
  - **A failed save reverts deliberately** to the last known-good state and says so (`Failed to save settings. Reverted to previous state.`). That is the designed behaviour for a write failure, not a lost draft: Core's stored schedule was unchanged (`x_time=07:00`) throughout the test. Do not "fix" this into a silent keep-the-draft.
- **Tried / results:** Connected transition refetch and explicit Settings Retry/recovery implemented; unsaved loaded draft preserved.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** X idle.
- **Related:** OF-098
- **Next action:** None.

## OF-040 — Queued delivery falsely counted saved / replay counter inflation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Held-request regression establishes concurrent replay posts/ACK callbacks twice for one batch; initial X sends also lack shared exclusion. This is not established as the cause of the live30s timeout. Queued deliveries/replay previously inflated saved counts. X_BATCH also awaits IndexedDB add outside its error handler: a quota/write rejection escapes before durable retention, while the content sender already holds its spliced batch. The current source/message must be held rather than called queued/saved.
- **Evidence:** docs/X-OUTBOX-WRITE-HOLD-LIVE-OCT15.json: actual collector capture with injected IndexedDB QuotaExceededError holds same run/source at zero ACK/empty queue; native Resume retries identical content, commits once, native Stop cleans collector. Settings/window state/focus unchanged. Earlier queue controls: docs/X-QUEUE-CONTROLS-LIVE-OCT15.json.
- **Tried / results:** Held replay/initial-send exclusion regression FAIL-before/PASS-after. Shared ownership now reserves before durable visibility, defers competing sends, releases on rejection/checkpoint failure and preserves explicit retry.145 affected tests/full build PASS; Installed native Retry/final staged35s delay/competing replay/unchanged checkpoint-counts/outbox0 PASS (docs/X-DELIVERY-INSTALLED-OCT21.json). Atomic receipts/ACK-first replay; actual four-chunk lost ACK/permanent rejection; structured-cause resolver. Quota regression failed before repair (no Pause); worker now holds pending content message until acknowledged Pause/explicit Resume, without false queued response. Both Resume/Stop cases plus worker/outbox regressions:84PASS (77worker/7outbox); production build PASS. Advisory quota check avoids a clearly impossible write; unavailable estimates defer to the real transaction. Installed preflight rejects before any IndexedDB add or Core post, removes hooks/preserves settings (docs/X-OUTBOX-CAPACITY-PREFLIGHT-OCT15.json).
- **Not yet tried:** NOTRUN: physical quota exhaustion, worker/browser restart during an unqueued write hold, production descendant-write interruption. Core disk threshold gate is OF-135; temporary actual-ingestion crash rollback/reopen/retry PASS (docs/X-COMPLETE-ENVELOPE-REPAIR-OCT15.json). Full-browser rejection restart is OF-104.
- **Dependencies:** immutable old outcomes/full source preserved.
- **Related:** OF-104, OF-106, OF-129
- **Next action:** Installed retained-replay exclusion passes; verify remaining capacity/restart and production mid-write gates. Verify capacity/restart retention and production descendant-write interruption; preserve completed quota-hold proof/no prefix replay.

## OF-042 — Background/minimized X rendering / debugger cancellation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Minimized new tabs had zero viewport; native metrics/focus corrected it. Intermittent hidden scheduled/recovery states remain incompletely attributed. Current scheduled failure reports canceled_by_user; whether this was human dismissal is unverified.
- **Evidence:** docs/X-MINIMIZED-NEW-TAB-PROBE-OCT09.json:0x0→native1000x800 renders. docs/X-SCHEDULED-RETEST-READBACK-OCT11.json: same failed source exact retest PASS.
- **Tried / results:** Owned metrics/focus only, clear on release; never restore user window or auto-bypass notice cancellation. Hidden guard now logs dimensions/state. Predeployment status reports a scheduled X attempt ended after debugger cancellation; exact run receipt and human attribution remain unverified (docs/TRANSFORMATION-INSTALLED-VERIFICATION-OCT18.json).
- **Not yet tried:** NOTRUN: scheduled hidden-state recurrence attribution and worker rendering transition.
- **Dependencies:** preserve minimized user window.
- **Related:** OF-129, OF-047
- **Next action:** Verify minimized recovery transition; retain intermittent scheduled-case evidence.

## OF-043 — Show more delayed settlement / stale identity

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Fixed-delay/stale-node expansion accepted unresolved controls; replaced by stable fuller own text/control disappearance/exact identity.
- **Evidence:** docs/X-SHOW-MORE-LIVE-OCT09.json: natural expansion/full seven-member readback PASS.
- **Tried / results:** Visible user-text matching, scoped controls, cancellation and replaced-ID regressions pass.
- **Not yet tried:** NOTRUN: live DOM replacement/recycling/locale/unusual expansion variants.
- **Dependencies:** Same requested root/quote scope.
- **Related:** OF-005
- **Next action:** Observe a new relevant expansion variant and verify full source/store.

## OF-047 — Fresh notifications entry / delayed source mount

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Two-second entry search/unrelated-cell fallback and misclassified Retry screen caused false logout/source-entry failure.
- **Evidence:** docs/X-PAUSE-RUN-123-RESULT-OCT10.json: repaired entry traversed123 roots. docs/X-REPEATED-OUTAGE-RETEST-OCT10.json: repeated offline same item/Stop PASS.
- **Tried / results:** Thirty online-second authentic notification/Posts entry/no Home fallback and bounded reload installed. Exact quote regression now stops before any post: notifications document mounts only its shell and reports unknown account state (docs/X-QUOTED-ARTICLE-THREAD-LIVE-OCT15.jsonl). Zero writes; owned tab cleaned. A separate owned-page probe loads scripts with HTTP200/no failed resources, remains empty beyond eight seconds, then renders the signed-in @OverTimeBharat interface (docs/X-EMPTY-BOOTSTRAP-PROBE-OCT15.json). The eight-online-second identity deadline was too short. The30-second online budget passes the18-second regression, finite empty-page failure, wrong-account/challenge guards, and the real source-to-capture path. Full restored-source suite166 PASS; logout/network loss were not established.
- **Not yet tried:** NOTRUN: natural repeated outage during full reload, source-error bootstrap and very long outage/watchdog.
- **Dependencies:** source existence cannot be inferred offline.
- **Related:** OF-025, OF-042
- **Next action:** Verify remaining real entry/reload/outage case; no speculative Wi-Fi diagnosis.

## OF-048 - Embedding failure logging raises NameError

- **Status:** FIXED (9d03cf3, 2026-11-18)
- **Classification:** product failure
- **Hypothesis / established cause:** Embedding error handler referenced undefined logger, masking original encode failure. The deeper cause was that the handler only logged: nothing durable ever named the item, and on the X batch path the exception aborted the whole batch before any record could be written.
- **Evidence:** tests/unit/test_repository.py (original error/NameError FAIL-before, source survives PASS-after); tests/unit/test_embedding_path_of048.py::test_encoder_outage_keeps_the_complete_source_and_stores_no_half_tuple and ::test_x_batch_survives_an_encoder_outage_and_names_the_item.
- **Tried / results:** `_auto_embed` now returns `unavailable` and stores one consistent empty tuple (vectors/spans/model all cleared); the X batch path catches a per-record encode failure, writes the source, and the existing `EMBEDDING_FAILED` channel names it. A live `/v1/x/batches` post during an encoder outage returns 200, keeps the full text, and the run's errors carry the item id.
- **Not yet tried:** installed (non-test) encoder outage on the production Core - same code path, still worth one live check when an outage happens naturally.
- **Dependencies:** full source retained.
- **Related:** OF-065, OF-081
- **Next action:** None. Observe the next natural encoder outage for the live error row.

## OF-049 - Empty source indexed as placeholder/metadata

- **Status:** FIXED (9d03cf3, 2026-11-18)
- **Classification:** product failure
- **Hypothesis / established cause:** Empty source used invented fallback metadata/placeholder vectors; degraded empty vector arrays were not backfill eligible. The generator was `if calc_embs or not str(text or "").strip():` - an `or` that wrote a tuple for an empty source, and it fired for every partial stub written by the missing-`final_sha256` and contiguous-ordinal failure paths.
- **Evidence:** docs/EMBEDDING-RETAINED-AUDIT-OCT11.json:13 empty-parent vector/span pairs removed with other source fields identical; tests/unit/test_embedding_path_of048.py::test_empty_source_never_carries_a_vector_or_a_placeholder_span; tests/unit/test_embedding_source_spans.py (empty source does not encode metadata or load the model; maintenance clears legacy rows only, idempotently).
- **Tried / results:** The empty-source rule is checked before anything else, so a source with no text can never keep a vector whatever the caller sent. Backfill accepts eligible missing tuples, cannot count an empty generation as success, and clears legacy empty-parent vectors.
- **Not yet tried:** installed model-loss/backfill recovery at this exact boundary.
- **Dependencies:** never rewrite original source.
- **Related:** OF-060, OF-065
- **Next action:** None for the generator. Run `backfill-embeddings` once on production to clear the legacy placeholder rows already stored.


## OF-050 — Library detail and large-search delivery

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Prior full-parent/paging issues are repaired. Installed supervisor stderr establishes DuckDB OutOfMemoryException in search.py transcript_rows IN-batch query (4MiB allocation at242.2/244.1MiB). Two concurrent requests later passed, so concurrency alone is not a sufficient explanation. Contrast query shape on the preserved archive before repair.
- **Evidence:** docs/LIBRARY-REFRESH-TRANSITIONS-OCT19.json owns actual500/200 timing; docs/NEW-TRANSCRIPT-SEMANTIC-RETRIEVAL-OCT18.json owns newly acquired full-parent native view.  docs/SEMANTIC-LIVE-OCT11.json: exact full parents/cues/thread members, timestamp link and paging PASS.
- **Tried / results:** Original projection fails on real500-track copy under disposable pressure; full-key reads retain every field. Final adaptive candidate preserves original full semantic response at normal/pressure budgets,8.7s/21.4s and one failed allocation only.83affected tests PASS, including close-only-failed-cursor and non-memory-error propagation.  Excerpt search/full exact-track fetch, namespaced keys, paging and threaded queries installed; measured cold search budget30s. 2026-11-18 latency measured live on the real archive (314 transcripts, 1.09 GiB): the keyword branch ran **one regex scan per query word over every transcript**, so `kind=youtube` took 7.4 s for 1 word, 16.5 s for 12 and **28.4 s for 30** against a 30 s extension abort - a longer query was answered by a timeout, not a result. One alternation over the same whole-word patterns (one pass, identical counts proven on 63 cases and pinned by `test_a_long_query_still_counts_every_word`) gives 3/12/30 words all **3.3-10.3 s**; tweets 0.4-1.0 s. The **first** search after a Core start was measured twice more: **5.0 s** when the OS file cache is warm (index build ~1.7 s of it) and 30.3 s once when the archive had to be read cold, which is the post-reboot case the startup warm exists for (`07f4659`, gated on free memory so it never takes RAM from an active drain).
- **Not yet tried:** Loaded-Core memory-fallback activation remains NOTRUN;83tests and real-archive actual-code pressure recovery PASS. Native normal search/full-source view and error/recovery PASS; broader degraded/accessibility branches remain. The startup warm itself is proven only as a guard (it waited at 0.81 GB free); it fires when the drain frees memory - verify then.
- **Dependencies:** full retained source read-only.
- **Related:** OF-060, OF-085, OF-169
- **Next action:** Confirm the startup warm fires and a post-warm first search is fast once the drain frees RAM. Verify remaining loaded-Core pressure/concurrency and degraded UI cases during required acceptance. Installed normal result is exactly unchanged at12.4s (now 3.3 s at 30 words); settings/780X/524transcripts preserved.

## OF-052 — Channel actions and retry hide rejected responses

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** App/popup ignored rejected action envelopes and hid Add error behind modal backdrop. Source review also establishes pending Retry has no parent guard: SourceCard.isRetrying is never supplied, and both handlers dispatch every click.
- **Evidence:** docs/SOURCE-RETRY-OWNERSHIP-OCT19.json: offline pending guard proof; installed pending/double-click gate NOTRUN. docs/CHANNEL-CONTROLS-OCT11.json: installed toggle/remove rejection preserves state. docs/POPUP-NAVIGATION-OCT11.json: in-dialog Confirm Add rejection/Close PASS.
- **Tried / results:** Response guards and retained dialog/inline alert installed. Pending source Retry now uses a parent-owned per-source ref/state guard in app/popup;6 regressions FAIL-before and52 affected tests/TypeScript/full disposable build PASS.
- **Not yet tried:** Native app/popup queued-Retry double-click pending/failed Retry source retention/control release and real recovery PASS (docs/X-ACK-CONTRACT-VERIFIED-OCT19.json). NOTRUN: fresh source-run/YouTube cooldown branches, pending route-return and toolbar geometry. Installed 2026-11-12: no Retry-eligible interaction exists naturally - X is paused with no errors, and every YouTube error is retryable:false with no collection-level Retry control (SourceCard collection-level Retry is X-only), so route-return pending guard and toolbar-geometry-with-Retry cannot be exercised without manufacturing state. Popup renders correctly at 1270px (owned popup.html tab) and Overview queue counter shows true outbox (0). Fresh source/YouTube branches remain deferred to Batch 5/6 per plan.
- **Dependencies:** Retain tracked channels/full archive.
- **Related:** OF-008
- **Next action:** Verify only remaining fresh source/YouTube Retry/route-return/toolbar branches; preserve queued-Retry proof.

## OF-053 — Backup pruning and error reporting

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Preserved mtime could prune just-created backup; corrupt newer copy displaced sole usable copy; failure names/path/reporting were wrong.
- **Evidence:** docs/BACKUP-SAFETY-OCT12.json: actual-backup copies reject corruption/protect sole valid copy, low-space preflight preserves originals. docs/DIAGNOSTICS-BACKUP-OCT11.json: installed manual snapshot/receipt PASS.
- **Tried / results:** Verified-final exclusion, read-only usable-copy protection and atomic receipt installed; fixtures pass.
- **Not yet tried:** NOTRUN: installed low-disk UI/failure/recovery and concurrent/natural daily boundary. **Natural daily boundary observed 2026-11-19:** the unattended run fired at **00:02:51** after local midnight (15-minute loop, one snapshot per local day), wrote `backup_20261119_050155_271207.duckdb`, and finished at **00:07:24** with the receipt byte-exact (`receipt_size=600322048 file_size=600322048 match=True`). Retention holds: **5** backups on disk under `max_backups=7`, nothing pruned early, and the new snapshot opens read-only with sane content (1,315 tweets, 31 articles, 840 transcripts, 915 videos, 145 threads, 125 boxed tracks, 572.5 MiB). The low-disk UI case cannot be produced on a 9.3 GB-free disk without endangering the archive, and the thresholds it would exercise are the planned ones in OF-135.
- **Dependencies:** protected copies/sole owner.
- **Related:** OF-101, OF-107, OF-135
- **Next action:** Only the low-disk UI case remains, and it is bounded by OF-135's planned thresholds; re-verify once those thresholds ship.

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

## OF-064 — Channel dialog keyboard focus escapes to underlying controls

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Channel dialogs omitted focus trapping and captured BODY after disabled input blur.
- **Evidence:** docs/CHANNEL-INPUT-LIVE-OCT11.json: installed preview/removal trap/Escape/polling/opener restore PASS.
- **Tried / results:** Capture opener before resolution; shared focus hook installed; nine tests pass.
- **Not yet tried:** NOTRUN: native pending-operation Escape guard.
- **Dependencies:** No redundant upstream preview calls.
- **Related:** OF-008
- **Next action:** Check pending-operation guard during the next necessary Add/remove test.

## OF-065 - Embedding tuple becomes inconsistent during model outage recapture

- **Status:** FIXED (9d03cf3, 2026-11-18)
- **Classification:** product failure
- **Hypothesis / established cause:** Recapture updated empty vectors while retaining old spans, or retained vectors after source/cues changed.
- **Evidence:** tests/unit/test_embedding_recap.py: source-aware tuple regression FAIL-before/PASS-after across tweet/article/transcript for changed, unchanged, cue-change and missing-vectors cases; tests/unit/test_embedding_path_of048.py::test_vectors_without_spans_are_dropped_and_recomputed_not_stored_half_consistent.
- **Tried / results:** A tuple is now written or cleared as a whole. `_auto_embed` refuses to keep vectors whose spans are missing - it drops and recomputes them rather than storing half a pair - and every failure path clears vectors, spans and model together. The three upsert `CASE` blocks already applied one identical condition to all three columns, so they cannot disagree inside a statement; the regression pins that across all three kinds so a future edit to one of them fails loudly.
- **Not yet tried:** installed encoder fault/recapture/recovery on production data.
- **Dependencies:** only Core writes archive.
- **Related:** OF-060
- **Next action:** None for the generator; the invariant is pinned by test.


## OF-066 — Successful X receipt hides missing semantic indexing

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** X receipt hid missing vectors; kind-colliding IDs merged errors; source Retry recollected instead of backfill. New controlled tweet/article tests establish that an empty prepared model result invokes embedding again under the commit lock through the global default engine (two calls rather than one). Prepared ingestion now disables the second attempt; ordinary repository retries remain unchanged.
- **Evidence:** docs/INDEXING-RECOVERY-LIVE-OCT11.json: installed partial/full source retained, Diagnostics recovery indexes/resolves without changing hashes.
- **Tried / results:** Per-kind EMBEDDING_FAILED/partial terminal guard and source-card indexing shortcut implemented. Prepared-model outage regression FAIL-before/PASS-after for tweet/article; existing outage recapture/recovery tests PASS.
- **Not yet tried:** NOTRUN: installed same-numeric-ID kind isolation and app/popup Retry shortcut.
- **Dependencies:** preserve full sources and existing model.
- **Related:** OF-065, OF-060
- **Next action:** Test installed indexing shortcut/isolation and unchanged source.

## OF-067 — Hidden Overview retains old status and queue count

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** Hidden-page polling left status stale; busy snapshots discarded newer lifecycle ACKs. Controlled response-order regressions establish older app/popup status replies undo Pause ACKs or report false offline; older Overview outbox counts also hide new queued work. Each app/popup request and Overview queue read now accepts only its latest response. Two controlled six-second status cases established shorter overlapping polls starved that guard; timer polls now skip a current pending read while explicit refresh/control remains available. Overview navigation also reused cached state until polling; it now explicitly requests fresh status.
- **Evidence:** docs/STORAGE-FAILURE-LIVE-OCT11.json: visibility_refresh_live restores actual queue/errors without reload and UI Retry succeeds. docs/X-OVERVIEW-RESPONSE-ORDER-NOV12.json: installed reversed-order and popup hidden-to-visible PASS.
- **Tried / results:** Six ordering cases and two slow-status cases FAIL-before/PASS-after;63 affected UI tests and TypeScript PASS (docs/UI-RESPONSE-OWNERSHIP-OCT16.json). Busy-ACK repair:17tests/build/native app+popup PASS (docs/X-BUSY-LIFECYCLE-CONTROLS-LIVE-OCT15.json). Overview navigation FAIL-before/PASS-after,17UI tests/build; app-only reload/native Resume completes the same held low-disk delivery (docs/X-LOW-DISK-WORKER-LIVE-OCT15.json). Installed 2026-11-12: (a) app tab, older status response delayed 7s vs newer immediate - newest owned state at +1.2s (TEST-NEWER-RESPONSE) and the older response resolving last did not overwrite it at +9.2s; (b) owned popup tab hidden 7.5s then re-shown - fresh fetch on reveal (marker POLL-6 -> POLL-11, displayed = latest issued) and Queued batches showed the true 0, not a stale number. State restored, wrappers removed, popup tab closed, paused run untouched.
- **Not yet tried:** Nothing within this entry's scope.
- **Dependencies:** Preserve selected user tab.
- **Related:** OF-040
- **Next action:** None for this entry. intentional Stop cleaned its collector; no held run remains.

## OF-070 — Runtime package/RAM targets and missing DuckDB bounds

- **Status:** DEFERRED
- **Classification:** product failure
- **Hypothesis / established cause:** Whole-service RAM limits remain unmet despite equivalent ONNX, bounded projections/BLAS and retention repairs; DuckDB cache is not total process memory.
- **Evidence:** docs/BLAS-RESOURCE-LIVE-OCT12.json: installed equivalent queries, whole resident503439360bytes exceeds targets. docs/ISOLATED-INFERENCE-WORKLOADS-OCT12.json: full751-span workload partial boundary357347328bytes excludes wrappers/storage/concurrency, not PASS.
- **Tried / results:** Package<500MiB PASS; same-model fp32/vector/span equivalence retained. Installed DuckDB256MB/2threads/256MBtemp, BLAS2,8-row scoring, selective transcript/list/detail reads, source-local release, verified compaction and pinned-cache fast path. No production inference proxy adopted.
- **Not yet tried:** NOTRUN: whole-family150MiB idle/350MiB active including launchers/storage/concurrency/fault behavior; natural acquisition retention. User requires RAM LAST.
- **Dependencies:** Functional/integration completion first. docs/CORE-MEMORY-ATTRIBUTION-OCT12.json separates cache/model contributions. Rejected paths: disable_prepacking no benefit;128MB DB real OOM; checkpoint/cache shrink insufficient; model unload residual exceeds idle; chunk-first/full-source isolation and concurrent two-worker bounds exceed active. Detail/equivalence proofs remain in topic JSON, not retested from scratch.
- **Next action:** After integration, measure complete process family using retained workloads; choose further change only from that evidence without altering fidelity.

## OF-071 — Installer upgrade violates ownership and configuration preservation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Packaging/uninstall duplicated obsolete identity/task/hive rules, removed unacknowledged staging and ignored failed Stop. Shared fixed identity now validates one owned action, pinned manifest key/native origin and Chromium host path. Stop deactivates the verified supervisor before inspecting its listener. Uninstall preflights targets and preserves every data/staging file. A local atomic archive selector now aligns custom installs with runtime paths; launcher readiness checks the selected archive identity.
- **Evidence:** docs/INSTALL-LIFECYCLE-CONTRACT-OCT16.json.
- **Tried / results:** Disposable uninstall staging-loss and listener-free supervisor cases FAIL-before/PASS-after; committed packager rejected the real pinned manifest before repair.15 lifecycle fixtures, eight existing process-identity checks, four assistant-config tests and all script parse checks PASS. Fresh/idempotent registration, foreign/extra-action/foreign-origin/wrong-key refusal, stop failure and exact source hash preservation covered with mocked system/build operations. Earlier installed upgrade preservation remains scoped in docs/UPGRADE-LIVE-OCT12.json.
- **Not yet tried:** Installed fresh/custom install/uninstall/startup/assistant roundtrip NOTRUN. Full production build passes in a disposable copy (docs/RELEASE-OFFLINE-PRESERVATION-OCT18.json). Custom paths pass33 affected Python tests and20 lifecycle fixtures, including copied-app seeded channel/settings readback and atomic pointer failure (docs/INSTALLATION-PATH-CONTRACT-OCT18.json).
- **Dependencies:** Preserve fixed origin, sole owner, all staged sources, assistant settings and unrelated tasks/registrations. No deployment/live operations during transformation.
- **Next action:** Finish remaining UI coverage, full offline/build gates, then installed lifecycle acceptance.

## OF-080 — Recovery ignores retained errors beyond the latest50runs

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Matching-error resolver examined only50 newest runs and missed old unresolved entries.
- **Evidence:** tests/unit/test_x_capture_errors.py:51-later-run/kind/code isolation FAIL-before/PASS-after.
- **Tried / results:** History cutoff removed; owner install healthy; normal backfill retry preservation passed.
- **Not yet tried:** NOTRUN: installed actual eligible historical recovery/source-card Retry.
- **Dependencies:** do not resolve unrelated errors.
- **Related:** OF-081
- **Next action:** Use next eligible retained old error to verify exact resolution, without manufacturing production rows.

## OF-081 - Complete transcript hides failed semantic indexing

- **Status:** FIXED (9d03cf3, 2026-11-18)
- **Classification:** product failure
- **Hypothesis / established cause:** Complete transcript without vectors claimed success and resolved indexing errors.
- **Evidence:** tests/unit/test_youtube_run_controls.py: missing-vector partial/error regression passes. docs/EMBEDDING-RECOVERY-OCT12.json: healthy native backfill/source preservation PASS, not outage. tests/unit/test_embedding_path_of048.py::test_x_batch_survives_an_encoder_outage_and_names_the_item pins the same rule on the X path.
- **Tried / results:** After the durable source ACK the stored vectors are read back; `EMBEDDING_FAILED` is retained (excluded from resolution) with the transcript kept complete, and full cues/hash are preserved. The X batch path now behaves the same way: an encoder exception writes the source and names the item instead of rejecting the batch.
- **Not yet tried:** installed transcript encoder outage/Retry on production.
- **Dependencies:** Recovery does not require refetch. Prepared transcript embedding skips repository auto-encode under the commit lock (OF-139); ordinary repository auto-recovery remains enabled.
- **Related:** OF-060, OF-065
- **Next action:** None for the generator; observe the next natural encoder outage.


## OF-084 — Transcript search mixes parent and vector tracks

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Video-only candidate key mixed semantic score/span from another caption track.
- **Evidence:** docs/TRANSCRIPT-TRACK-IDENTITY-OCT12.json: installed archive responses/exact SSE track selectors preserved; missing explicit track returns notice.
- **Tried / results:** Full video/language/generated identity owns parent/score/span; unique-video ranking; MCP optional selectors implemented; tests pass.
- **Not yet tried:** NOTRUN: naturally acquired live multi-track video (none in inspected archive). **Measured 2026-11-19:** enumerated all 19 channels and **915 videos** through `/v1/channels/{id}/videos`, reading each video's track list - **zero videos carry more than one transcript track**. The branch cannot be exercised on this archive; the fix stays covered by the disposable regressions, and no track was invented to test it.
- **Dependencies:** Never fabricate production tracks; chosen parent must own score/span.
- **Next action:** Verify natural multi-track search→full-parent association when available.

## OF-086 — Library omits planned author/date/status filters

- **Status:** FIXED 2026-11-19 (installed verification on a naturally ambiguous author)
- **Classification:** product failure
- **Hypothesis / established cause:** Library omitted planned author/date/status filters; applied criteria now precede ranking and remain distinct from unsent drafts.
- **Evidence:** docs/LIBRARY-FILTERS-LIVE-OCT12.json: combined filters, all statuses, paging/draft isolation, invalid days and unknown author verified against owner. **Installed verification 2026-11-19** on the built extension against the live archive, which contains naturally ambiguous authors:
  - Owner answers `chris` with `AMBIGUOUS_AUTHOR` and candidates `@chrislevan`, `@chrislevan24`; `christian` with `@cbwritescopy`, `@coldemailchris`; `alex`, `jordan`, `eric`, `sam` resolve to a single author.
  - Installed UI for `chris` renders the alert **"More than one author matches. Enter a specific handle: @chrislevan, @chrislevan24."** with no empty-archive message and no load-failure message.
  - **Copy defect fixed in this pass:** the same alert previously read "Could not load library items (AMBIGUOUS_AUTHOR). Try Search again." above the candidate line, which reports a user-input ambiguity as a load failure. The candidate branch now replaces that sentence instead of stacking under it (`LibraryView.tsx`).
  - **Accessibility gap closed in this pass:** the query field had only a placeholder and no accessible name; it now carries `aria-label="Search saved items"`, so all four Library filter controls expose names (`Search saved items`, `Author handle, name, or alias`, `Published within the last days`, `Capture status`).
  - Rebuilt bundle verified installed; `LibraryView.test.tsx` 8/8 and `DocumentDetailModal.test.tsx` 4/4 PASS.
- **Tried / results:** Owner/UI regressions and installed normal controls pass; original settings/source retained.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Full retained sources read-only; existing candidate-detail fixture passes.
- **Next action:** None.

## OF-089 — Stop or disable during YouTube embedding still commits

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Cancellation checked before embedding but not again before transcript/video commit.
- **Evidence:** docs/YOUTUBE-EMBEDDING-COMMIT-FENCE-OCT12.json: threaded temp-source Stop/disable/Pause fences and installed archive preservation PASS.
- **Tried / results:** Final owner-locked cancellation/disable check serializes writes with controls; never holds owner lock during encode/Resume wait.
- **Not yet tried:** NOTRUN: actual installed encoding-phase native Stop/disable/Pause/Resume.
- **Dependencies:** Full staged source retained until ACK; sole owner.
- **Next action:** Observe real model phase and verify native control fence/retained candidate.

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

## OF-093 — Full-app state changes have no polite live region

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Full-app connection/main status lacked live announcements.
- **Evidence:** docs/ACCESSIBILITY-STATUS-CONTRAST-OCT12.json: installed AX status/polite/atomic semantics and popup agreement PASS.
- **Tried / results:** Two small live regions installed without announcing whole changing subtree.
- **Not yet tried:** NOTRUN: actual spoken screen-reader output.
- **Dependencies:** Accessibility review after functional work; no inference from AX alone.
- **Next action:** Verify assistive-technology output during release accessibility gate.

## OF-094 - Compact controls violate minimum hit targets

- **Status:** FIXED 2026-11-18 (verified on the installed extension; no code change needed)
- **Classification:** product failure
- **Hypothesis / established cause:** Compact heights/checkbox labels violated specified desktop36px/responsive44px hit areas.
- **Evidence:** docs/ACCESSIBLE-HIT-TARGETS-OCT12.json: available installed target evidence requires scope review before closure. **Measured 2026-11-18 on the built stylesheet** (`dist/assets/styles-DMEfBnq1.css`): every `.app-container`/`.popup-root` button, input (except checkbox/radio), select and textarea declares `min-width:36px !important; min-height:36px !important`; the `@media (max-width: 640px)` block raises all of those plus `label:has(input[type=checkbox])` to `44px !important`; checkbox labels are flex-centred at 36x36 so the padded label itself is the target.
- **Tried / results:** Source minimum-control/padded-label dimensions added. **Rendered readback, 2026-11-18, installed extension `abcckjflghfoiodbijgppbkfbojalidk` on `#/settings` at viewport width 1430:** 40 visible controls, **0 below 36 px** in either dimension; the three checkbox labels each measure exactly 36 px tall, `display:flex`, `min-width/min-height:36px`, wrapping a 16x16 box - so the padded label, not the box, is the hit area. **Click branch:** a real `click_at_xy` at the padded label centre (not the 16 px box) toggled `Include Archived Live Streams` True -> False and back False -> True, each surviving a `Page.reload`. The earlier "toggled then reverted" reading was OF-181/OF-182 - the save never ran.
- **Not yet tried:** Nothing on the recorded finding. The 44 px responsive branch is a stylesheet rule verified by inspection, not by a rendered measurement at <=640 px.
- **Dependencies:** Leave aesthetics last; functional hit-target requirement remains.
- **Next action:** None. Re-measure only if the control palette changes.

## OF-095 - Form input boundaries fail control contrast

- **Status:** FIXED 2026-11-18 - measured, not asserted
- **Classification:** product failure
- **Hypothesis / established cause:** Decorative border palette failed3:1 required form-control contrast.
- **Evidence:** Current session input-borders-before-oct12.json: measured form borders below requirement. **After:** measured against the built stylesheet the extension actually loads (`dist/assets/styles-DMEfBnq1.css`, produced by `config/vite.config.ts`): `.form-input` resolves `border: 1px solid var(--text-secondary)` = `#9CA3AF` on `var(--bg-app)` = `#0B0F19`, **contrast 7.54:1** (requirement 3.00:1) PASS; `.form-input:focus` `var(--accent)` = `#3B82F6`, **5.21:1** PASS. Tool: `%TEMP%\opencode\ui_contrast_check.py`. `--border-strong` (#374151, 1.86:1) is used only for decorative cards and modal containers, never for a control boundary.
- **Tried / results:** Existing text-secondary control border/focus palette applied; decorative panels unchanged.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Functional/accessibility release review; no broad aesthetic work now.
- **Next action:** None. Re-measure only if the token palette changes.

## OF-097 — Missing local HTTP/MCP trust boundary

- **Status:** FIXED 2026-11-18 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** HTTP lacked Host/Origin validation; MCP wildcard trust bypassed local allowlist.
- **Evidence:** docs/MERGED-DEPLOYMENT-OCT13.json: actual current origin200/foreign and legacy403, installed preservation PASS. **Installed verification 2026-11-18**, six HTTP cases and the streaming transport: plain local with no Origin **200**; registered extension origin (`chrome-extension://abcckjflghfoiodbijgpk...`) **200**; foreign `https://evil.example` **403**; `http://127.0.0.1:9999` origin against host `127.0.0.1:3010` **403**; forged `Host: evil.example` **403**; foreign origin on a data route **403** - every rejection `FORBIDDEN_ORIGIN`. `GET /sse` with a foreign origin also returns **403** `FORBIDDEN_ORIGIN`, so the streaming transport sits inside the same boundary rather than beside it.
- **Tried / results:** Merged exact-origin pure ASGI validation; real SSE/host regressions pass; installed cases reproduce it.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Sole fixed origin; never wildcard trust.
- **Related:** OF-108
- **Next action:** None.

## OF-098 — Configuration loss on transient read failure

- **Status:** FIXED 2026-11-19 (installed verification, both branches)
- **Classification:** product failure
- **Hypothesis / established cause:** Broad read-error catch overwrote preferences with defaults; corruption recovery lacked quarantine.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: transient read/quarantine/failed-quarantine regressions PASS. **Installed verification 2026-11-19** on the built extension, with the failure injected live after any page reload so it is genuinely in force at mount:
  - **Transient read failure:** the Settings mount shows an error with **Retry settings** and renders **0 inputs** - there is nothing on screen to substitute a default into.
  - **Corrupt-config 500:** the server's own message is surfaced verbatim ("Settings file is corrupt and was quarantined.") with Retry and 0 inputs, rather than a form full of defaults.
  - **Recovery:** with Core back, one Retry restores the stored configuration exactly (`07:00`, `09:30`, `America/New_York`, `@OverTimeBharat`, `220`).
  - **No damage:** Core's stored settings JSON is byte-identical before and after both failure branches.
- **Tried / results:** Merged config errors propagate; corrupt bytes quarantined before recovery; consumed-date uncertainty disables automatic schedule.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Disposable copy/fault only; preserve original preferences.
- **Related:** OF-039
- **Next action:** None.

## OF-099 — Automatic preflight cannot start absent Core

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Automatic collection preflight never invoked absent-Core native Start.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: bounded native Start/recheck and healthy/offline/challenge guards PASS.
- **Tried / results:** Merged preflight145s budget uses existing native/managed startup.
- **Not yet tried:** BLOCKED: migrated manual cold Start; installed automatic cold Start NOTRUN.
- **Dependencies:** no duplicate daemon.
- **Related:** OF-108, OF-001
- **Next action:** Verify migrated native cold Start then scheduled absent-Core preflight.

## OF-100 — Article block style mismatch

- **Status:** FIXED 2026-11-19 (installed verification on a real archived article)
- **Classification:** product failure
- **Hypothesis / established cause:** Stored h1/h2/h3/blockquote types were not rendered as canonical headings/quotes.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: seven canonical/legacy render types regression PASS. **Installed verification 2026-11-19** on article `2122007143433761` ("How to research and publish content using Grok Bot"), which stores 263 blocks: 39 `h2`/`h1`, 13 `blockquote`, 211 `p`/`li`. The Library detail modal rendered exactly **39 bold 15px heading blocks**, **13 blocks with a 3px left accent border** (quotes), and body text at 13px/400 - the stored block types drive the rendering, and the counts match the stored mix one-for-one.
- **Tried / results:** Merged canonical types preserve legacy header/quote rendering.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Full parent/blocks read-only; no purely aesthetic work.
- **Next action:** None.

## OF-101 — Daily backup and cursor invalidation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Original shared-destination rollback invalidated the owner; an independent destination fixes that boundary. Pre-repair installed full archive exhausted256MB on the first eight-key transcript COPY. Each offending record copies individually under the same limit; grouped natural-key queries with UNION ALL now pass the complete archive comparison.
- **Evidence:** docs/BACKUP-POINT-LOOKUP-REPAIR-OCT18.json.
- **Tried / results:**34 owner/maintenance/reliability tests PASS for point transfers, including failed destination isolation, retained source/cursor, concurrent snapshot, exact table counts and protected backups. Grouped natural-key transfers PASS in163s with all eight tables/full-row fingerprints equal and source connection/cursor retained; ordinary OR transfer FAILS on the same archive copy. The prior installed failure retained usable backups and responsive source reads.
- **Not yet tried:** Low-disk, failed-candidate pruning and source-write concurrency at installed archive scale remain NOTRUN. Full archive fingerprints and installed automatic/manual success with recovery visibility PASS (docs/BACKUP-DEPLOYMENT-OCT18.json).
- **Dependencies:** Preserve current archive, live connection/cursors and prior verified backups; install only after complete archive comparison. Whole-family RAM remains deferred.
- **Related:** OF-053, OF-107, OF-142
- **Next action:** Verify remaining installed failure/concurrency/retention conditions without compromising source data or prior verified backups.


## OF-102 — MCP blocks async transport

- **Status:** FIXED (verified live 2026-11-18)
- **Classification:** product failure
- **Hypothesis / established cause:** Synchronous MCP tool execution blocked asynchronous transport loop.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: direct/SSE/concurrency regression PASS.
- **Tried / results:** Merged async dispatch runs sync implementation in threads; direct Python contract retained. Live 2026-11-18: one MCP `search` with six queries took **8.1 s** (19,194 chars) over SSE while `/health` and `/v1/status` were pinged continuously - `/health` n=37 min 2 ms median 3 ms max 200 ms, `/v1/status` n=37 median 3 ms p95 850 ms max 954 ms, **0 errors**. A yielding transport, not a blocked one. A 22.8 s REST search measured the same way kept `/health` at median 11 ms.
- **Not yet tried:** Nothing outstanding for this failure.
- **Dependencies:** Sole Core owner.
- **Related:** OF-033
- **Next action:** None.

## OF-103 — Working-directory-dependent archive

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** Default archive/config/staging/log/backup paths depended on working directory.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: changed-cwd regression makes no stray archive. 2026-11-18 live proof: `backend/tweet_intelligence/paths.py` derives `PROJECT_ROOT` from `__file__` (`parents[2]`) and selects the archive from `config/installation.json`; from `%TEMP%\opencode\cwd_probe` with only `PYTHONPATH=<repo>\backend`, `DATA_DIR` resolved to `C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\data`, `DB_EXISTS=True`, and no `data` directory was created in the probe cwd or its parent. `tests/unit/test_installation_paths.py`: 7/7 PASS in 6.8 s, including a subprocess from a different cwd, relative-pointer anchoring to the installation, invalid/unavailable pointer never falling back, and an app-runtime check that settings, staging, backups, errors log and DB path all derive from the selected `DATA_DIR`.
- **Tried / results:** Merged defaults anchored to installed source root; relative configured staging anchored there. Pointer selection is atomic (`os.replace`), validates that the configured archive exists, and never modifies archive settings.
- **Not yet tried:** None for this failure mode. The live install has no pointer file, so the default `root/data` (the real archive) is in use.
- **Dependencies:** Never open live archive from a second process; owner health/path inspection only.
- **Next action:** -

## OF-104 — Permanent rejected outbox replay

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Automatic replay retried permanent rejection indefinitely.
- **Evidence:** docs/CLAUDE-RELIABILITY-REVIEW.md: nonretryable/manual/transient/legacy503 regression PASS.
- **Tried / results:** Merged permanent rejected IDB stays blocked; manual Retry allowed, unrelated transient replay continues, thrown attempts persist. Actual eight-record collector rejection survives extension/worker replacement, an automatic alarm skips it, and native Retry commits once (docs/X-PERMANENT-REJECTION-VERIFIED-OCT15.json). Mixed restored real envelopes prove automatic transient replay while blocked source stays unchanged (docs/X-MIXED-QUEUE-RECOVERY-OCT15.json).
- **Not yet tried:** NOTRUN: full-browser restart. Installed rejection/worker replacement/automatic skip/native Retry/mixed queue and independent app/popup recovery PASS.
- **Dependencies:** retain complete original delivery.
- **Related:** OF-040
- **Next action:** Verify the retained rejection through a full-browser restart when that can preserve user work; do not repeat passed worker-replacement/native Retry checks.

## OF-105 — Dead service worker continuation missing

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Durable cursor was consumed only by explicit Resume; worker death had no automatic continuation.
- **Evidence:** docs/X-WORKER-NO-DEBUGGER-POSTACK-OCT14.jsonl: native thread/target replacement retains same run/ACK and succeeds in scoped test.
- **Tried / results:** Merged startup/status-alarm recovery/outbox ACK-first replay; other-profile/manual-pause guards implemented. 2026-11-18 (`a812d26`): a durable per-run journal is now written by the capture path (`run_started`, every batch transition, `stop_*`, `run_finished`/`run_lost`), and `reconcileLostXRuns` will not mark a run lost when the journal already holds its terminal event. Continuation itself still reads the checkpoint object, so the journal is not yet the resume source.
- **Not yet tried:** NOTRUN: remaining worker/Core/browser loss boundaries; minimized before-first-ACK recovery PASS, later boundaries NOTRUN (OF-129).
- **Dependencies:** respect manual pause/notice marker.
- **Related:** OF-127, OF-129
- **Next action:** Verify remaining interruption boundaries after the scoped handoff repair.

## OF-106 — Root checkpoint could precede descendant commit

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Root checkpoint previously preceded descendant commit. Whole-root delivery is installed, but Core still rejects any envelope over25 records; the worker31-record test did not exercise Core. A30-member root plus thread reproduces INVALID_BATCH_SIZE before any commit.
- **Evidence:** tests/unit/test_x_batch_atomic.py::test_complete_thirty_member_root_is_one_atomic_delivery FAILS before repair:31-record whole root returns400/nonretryable INVALID_BATCH_SIZE. Prior real eight-record atomic/replay proof remains valid.
- **Tried / results:** Removed conflicting Core25-record cap; nonempty validation/HTTP128KiB/chunk hash validation/atomic receipt retained.54focused API/chunk tests pass, including direct/staged31records. Abrupt temp-owner exit73 after all source SQL rolls back all parents/author/thread/receipt/counters; reopen Retry commits once (docs/X-COMPLETE-ENVELOPE-REPAIR-OCT15.json).
- **Not yet tried:** NOTRUN: >25-record real source bundle and interruption during descendant commit. Actual eight-record oversized collector lost-ACK preserves zero-root checkpoint until replay ACK; exact envelope/source/counters verified (docs/X-COLLECTOR-UNKNOWN-ACK-VERIFIED-OCT15.json).
- **Dependencies:** Complete the linked gates before retirement.
- **Related:** OF-040, OF-078, OF-121
- **Next action:** Core repair installed; browser access restored. Archived thread inventory largest18members (docs/X-THREAD-SIZE-INVENTORY-OCT15.json); a genuine >25-record source remains unencountered. Verify that source and production mid-write rollback without inventing/padding records or repeating passed eight-record replay.


## OF-108 — Folder migration changes extension identity

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Folder migration changed unpacked ID while Core/native trust stayed old.
- **Evidence:** docs/MERGED-DEPLOYMENT-OCT13.json: pinned current identity, origin validation, reload/IndexedDB/archive preservation PASS.
- **Tried / results:** Manifest key pins abcckjflghfoiodbijgppbkfbojalidk; installer/Core/host trust sole origin; jfif/foreign rejected.
- **Not yet tried:** BLOCKED: exact installed native cold Start click rejected before execution without reason; do not substitute launcher as UI proof.
- **Dependencies:** current archive/IDB preserved.
- **Related:** OF-009, OF-099
- **Next action:** Verify migrated-origin cold Start when permitted; remaining recovery/outbox/backups tracked separately.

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


## OF-116 — Explicit Resume retains earlier debugger cancellation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Explicit acknowledged Resume retained an earlier debugger-cancellation marker; its original creator was not recorded.
- **Evidence:** docs/X-WORKER-RECOVERY-LIVE-OCT14.jsonl: native resume/recovery cancellation with retained one-root/six-record checkpoint.
- **Tried / results:** Clear marker only after successful explicit Core Resume; automatic recovery respects it; failed/missing checkpoint never clears. Regression/build/executing install PASS. docs/X-EXPLICIT-CANCEL-MARKER-LIVE-OCT14.json: actual Pause/worker Stop preserves manual hold/marker; native same-run Resume clears after ACK and ends success.
- **Not yet tried:** NOTRUN: real notice-dismissal separation. Controlled prior marker is not evidence of actual notice dismissal.
- **Tried / results (ACK boundary):** docs/X-RESUME-ACK-FAILURE-LIVE-OCT15.json: native worker Stop preserves manual pause; controlled marker at explicit Resume boundary survives rejected Core ACK with identical checkpoint/zero collectors; successful next ACK clears it, native Stop cleans same run. Marker before startup correctly means Stop intent; cancellation and owned cleanup pass (docs/X-CANCELLED-ORPHAN-CLEANUP-LIVE-OCT15.json).
- **Dependencies:** Respect notice dismissal/manual pause.
- **Related:** OF-105
- **Next action:** Verify real debugger-notice cancellation versus explicit Resume; do not repeat passed acknowledgement guards.

## OF-120 — Resumed timeline dispatch loses its result / Retry ignores retained prefix

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Established new defect: explicit Retry copies only failed-run checkpoints, omitting partial/interrupted. Installed partial42a37d→a7c3d5 reopened its acknowledged root and omitted prior-root linkage. Historical natural injection failure remains unattributed; controlled dispatch failures are separately verified.
- **Evidence:** docs/X-RETRY-TERMINAL-PREFIX-OCT19.json: owned checkpoint/actual replay, two status regressions FAIL-before,145 affected tests/TypeScript/full build PASS. docs/X-STAGED-ACK-CONTRACT-LIVE-OCT19.jsonl: ordinary new root then prior acknowledged root reopened/updated, checkpoint roots reset. docs/X-RESUMED-CLOSED-CHANNEL-LIVE-OCT16.json: real same-run Resume ends failed/X_DISPATCH_INJECTION_FAILED before injected START hook; zero records/posts, settings/window preserved. Prior retained-prefix proof: docs/X-OBSERVED-ROOT-RECONCILIATION-OCT14.json.
- **Tried / results:** Proactive idempotent injection/safe stage metadata; legitimate successor retains root/seen/anchor and resets save counters. Fresh complete-source injection passed (docs/X-CONTENT-INJECTION-CAUSE-OCT16.json). Both actual Resume navigation sequences also injected at document_interactive while minimized, with owned cleanup and unchanged tabs/window (docs/X-RESUME-NAVIGATION-INJECTION-OCT16.json). Neither reproduces or establishes the historical injection cause.
- **Not yet tried:** Closed-channel Resume after native worker Stop PASS (docs/X-RESUMED-DISPATCH-CONTROLLED-OCT16.json); injected script failure and repeated missing receiver PASS (docs/X-RESUMED-DISPATCH-REMAINING-OCT16.json): durable visible errors, retained cursor, zero delivery and owned cleanup. NOTRUN: remaining interruption boundary; later minimized boundaries remain OF-129.
- **Dependencies:** No terminal revival; coalesced jobs not assigned foreign cursor.
- **Next action:** Native partial linked Retry now passes app and popup with1→2 and2→3 root prefixes, exact source/counters/old-terminal preservation and cleanup (docs/X-POPUP-PARTIAL-CONTINUATION-OCT21.json). Verify remaining interrupted successor/interruption boundary; preserve prior injection uncertainty, never revive old a7c3d5.

## OF-121 — Retained partial capture is incorrectly a completed checkpoint

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Every ACK advanced root cursor, including incomplete descendant/source bundles; saved-stop SQL accepted incomplete roots.
- **Evidence:** docs/X-COMPLETE-CHECKPOINTS-DEPLOYMENT-OCT14.json: deployed query/owner ready. docs/X-PRODUCTION-BOUNDARY-EXACT-OCT14.json: real complete saved-stop PASS.
- **Tried / results:** Partial ACK retains delivery/count only; complete roots advance once; SQL excludes incomplete linked records; failed-item IDs removed for Retry and excluded from overlap.
- **Not yet tried:** NOTRUN: installed actual partial-source Retry/stop exclusion and interruption edge.
- **Dependencies:** production configured cap/saved-stop restored.
- **Related:** OF-106
- **Next action:** Verify unfinished source cannot stop a real retry/run.

## OF-123 — Observer access loss and paused-run continuation

- **Status:** PARTIAL
- **Classification:** tool/sandbox-only verification blocker
- **Hypothesis / established cause:** Management target changed and renderer reads timed out; same-owned-target Page.navigate restored renderer access. Lifecycle active request did not restore reads; freezing is not established. Later browser context/window changed; cause unattributed. Earlier receipt-helper ordering allowed busy reads to skip emergency hold; that helper defect is repaired.
- **Evidence:** docs/X-MANAGEMENT-RENDERER-RECOVERY-OCT16.json: browser navigation history responded while renderer commands timed out; lifecycle active request failed to restore access, exact owned Page.navigate restored it. Core/manual pause was preserved during that restoration.
- **Tried / results:** First installed delivery probe watched direct HTTP only, but actual256379-byte envelope used staged chunks. Native Retry drained queue; hooks removed, latency/exclusion unproven. Correct verifier to observe final staged chunk (docs/X-DELIVERY-INSTALLED-ATTEMPT1-OCT21.json). Oct21 source DOM reads pass; subsequent combined app PING/storage/tabs Runtime probe timed out, process exited1. Same DOM expression succeeds in5.92s with pinned15s Runtime read, beyond helper5s; use explicit session/budget. Storage/GET_STATUS pass with no collectors/outbox; no browser restart required. No collector was started by the failed probe. ACK observer undefined-tab-ID mistake corrected; actual42a37d Pause/Resume preserves same run and zero-ACK checkpoint, then native replay yields one ACK/outbox0 (docs/X-ACK-CONTRACT-VERIFIED-OCT19.json). docs/MODAL-PAGER-OVERLAP-OCT19.json: modal pager coordinates were within viewport but clipped by the scrollable modal body; treating that as a CSS bug was incorrect. Native keyboard navigation scrolls body72.7px and exposes the actual Next hit target. Check clipping/hit targets before native clicks; no modal rewrite justified.  Watcher-backed task-named tweet18 connection now passes management/AX/manifest, IndexedDB and PONG reads; native Reload/Diagnostics work (docs/TRANSFORMATION-INSTALLED-VERIFICATION-OCT18.json). Default-session target disappearance/combined5s probe cause remains unestablished; do not infer renderer freezing. Earlier reconnect had a Runtime timeout. Nine dispatch regressions PASS, not live proof. Source-blocker Stop helper terminal race reconciled without replay (docs/X-SOURCE-BLOCKERS-LIVE-OCT15.json). Earlier sequential actual Pause/Resume retains the204-root cursor; receipt helpers hold before secondary reads and retry only explicit retryable STORAGE_BUSY. Current handshake timeout resolved by verified watcher17992 BEFORE named-daemon reload and fresh connection; existing app absent, one owned app tab opened successfully (138D4CE31F6ABD76BEE13ED8894602E9). No product failure or frozen-renderer cause established.
- **Not yet tried:** BLOCKED: post-ACK minimized capture/Pause/native worker termination/Resume launch rejected by automatic approval review, no reason supplied; never executed (docs/X-MINIMIZED-POSTACK-LAUNCH-BLOCKER-OCT16.json). Other observation-loss boundaries NOTRUN. Management access restored; injection failure is OF120.
- **Dependencies:** One browser stream; preserve current item/cursor/user window and actual Pause. Helpers: explicit pinned target/session;12k payload chunks; actual article field content_text; wait for mounted controls; never restore a missing hook or require Stop after a terminal receipt.
- **Related:** OF-003, OF-110, OF-111, OF-120
- **Next action:** Retain scoped navigation recovery/current target pinning; exact resumed injection failure now belongs to OF120. Do not repeat frozen-page diagnosis or revive terminal9e4d40.

## OF-127 — Induced preflight worker Stop / injection failure

- **Status:** PARTIAL
- **Classification:** tool/sandbox-only verification blocker
- **Hypothesis / established cause:** First native Stop click did not establish termination. Mounted-preflight/native after-ACK replacement succeeded; debugger-instrumented injection/channel failures have unknown cause.
- **Evidence:** docs/X-WORKER-NO-DEBUGGER-POSTACK-OCT14.jsonl:205755_7df3e8 thread/target changes, same root/receipt/save and success. docs/X-WORKER-PREFLIGHT-RECOVERY-OCT14.jsonl: mounted-preflight remount/success.
- **Tried / results:** Corrected shadow-host Stop locator and removed worker debugger instrumentation. Active Stop probe reached acknowledged Pause and a Stop marker, but released the network fault before observing the Stop reply; it does not prove failed cancellation. Owned inspector body was also not mounted when a scope-only evidence filter ran; helper stopped before native worker termination (docs/X-STOP-ACTIVE-CANCEL-LIVE-OCT15.jsonl). This is a helper readiness failure, not a collector restart failure. Minimized post-ACK test stopped at its initial window-state guard before any mutation. Fresh browser-use reset/reconnect restored access; current window is fullscreen, so minimized later boundaries remain NOTRUN without changing user state. Member Pause verifier failed its exact paused-state equality assertion after native Pause; collector remains paused, hooks removed (docs/X-MEMBER-PAUSE-RESUME-LIVE-OCT15.json). Paused counts/ACKs/URLs stayed fixed; detail scrolled once0→450, actor unestablished. Continuation resumed same run/member, then helper raced absent Pause UI before refresh; emergency Pause preserved state. Missing native Pause was independently reproduced and repaired as OF-067; same run resumed without prefix replay and completed its eight-record pending root/seven ACKs. First paused detail scroll shifted once with unchanged URL/counts/ACKs; actor remains unestablished. Native cleanup Stop leaves0collectors/outbox (docs/X-MEMBER-PAUSE-RESUME-LIVE-OCT15.json).
- **Not yet tried:** Latest ACK gate owned cleanup passes, but final whole-run window/tab guard remains unverified: two baseline IDs absent/maximized→fullscreen, actor unestablished (docs/X-ACK-CONTRACT-RETRY-OCT19.json). Verifier omitted-empty-ACK indexing corrected; ordinary Stop readback passes without replay (docs/X-NATIVE-ORDINARY-STOP-OCT15.json). Thread Stop has interrupted outcome/unchanged ACKs, but its window guard saw minimized→maximized/focused; attribution unknown, window preservation unproven (docs/X-NATIVE-THREAD-STOP-OCT15.json). Injection-pending/member/save/unknownACK and minimized later boundaries remain NOTRUN (OF-129).
- **Dependencies:** prove actual worker state, no debugger attached to worker for ordinary fault test.
- **Related:** OF-105, OF-128, OF-129
- **Next action:** After rendering repair, finish remaining scoped interruption gates.

## OF-129 — Native focus gap during worker recovery

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Established source defect: recovery detaches timeline rendering before stopping its retained content collector; ordering regression FAILS. Corrected handoff passes actual native worker replacement with source continuation in an unfocused maximized window; minimized before-first-ACK handoff also passes (docs/X-MINIMIZED-RECOVERY-OCT15.json); later boundaries remain unverified. Network/cancellation unproven.
- **Evidence:** docs/X-DETAIL-RECOVERY-CLEANUP-OCT14.jsonl: run_20261014_211108_43ff21 retains root2110478308861157853/oneACK/save; after actual worker replacement source hidden/unfocused1000x800/6cards, capture+dispatch failure, tabs/outbox0.
- **Tried / results:** Ordering regression FAIL-before/PASS-after;76focused tests/full build PASS, exact installed worker bytes match. docs/X-RECOVERY-RENDERING-HANDOFF-OCT14.json: actual f8ceff retains firstACK, adds second root, seven updated records/zero errors/tabs/outbox; normal limits restored and executing bytes verified. Durable detail locator repairs cleanup but not rendering. Latest native replacement also retains two roots/six updated records and settles owned tabs/outbox0 (docs/X-MINIMIZED-HANDOFF-OCT15.jsonl); every observed window state was maximized, so this does not pass minimized recovery. Production guard/cap restored and executing bytes verified in docs/X-STOP-FAILURE-REPAIR-OCT15.json.
- **Not yet tried:** NOTRUN: minimized after-ACK/member/save/unknown-ACK interruption boundaries. Max/background after-ACK and minimized detail-before-first-ACK recovery PASS.
- **Dependencies:** preserve manual Pause/notice cancel, immutable failed row and committed root.
- **Related:** OF-042, OF-105, OF-127, OF-128
- **Next action:** Verify remaining minimized after-ACK and member/save boundaries without replaying the retained prefix.

## OF-135 — Planned low-disk ingestion thresholds absent

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Ingestion omitted the planned512MiB stop/1GiB resume/5GiB warning. Shared guard now checks before X embedding/writes/staging and YouTube discovery/fetch/commit; persists hysteresis in atomic settings and exposes status warning.
- **Evidence:** docs/INGESTION-DISK-GUARD-OCT15.json.
- **Tried / results:** PASS:87backend regressions/five focused disk cases,91worker/UI tests/build. Installed worker injected503 pauses actual source; native same-run Resume commits exact four-record bundle/one ACK/queue0, original window/settings preserved (docs/X-LOW-DISK-WORKER-LIVE-OCT15.json). Automatic approval review blocked controlled Core maintenance/test launch without a stated reason; command did not run, production Core unchanged.
- **Not yet tried:** BLOCKED: installed Core threshold/hysteresis/visible warning and production transcript recovery; worker response injection does not prove these. Browser quota exhaustion remains separate.
- **Dependencies:** Keep Core sole owner; preserve complete parents/outbox/manual Stop; simulate measurement rather than fill disk.
- **Related:** OF-040, OF-053
- **Next action:** Resolve Core installation/test access, then measure installed512MiB/1GiB hysteresis and warning. Do not repeat passed worker-only hold/recovery.

## OF-136 — Account changes during detail extraction can cross delivery boundary

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Identity was checked before canonical extraction but not before delivery. A changed marker during extraction reproduced ok=true/saved1 after the account no longer matched. Existing bounded preflight now rechecks the owning timeline before delivery.
- **Evidence:** docs/X-ACCOUNT-DELIVERY-BOUNDARY-LIVE-OCT15.json: actual canonical response followed by owned timeline marker change yields durable mismatch/zero batch posts/zero processed records/owned cleanup; settings, detection cache, window state/focus and user tabs restored/preserved.
- **Tried / results:** Regression FAIL-before/PASS-after;64 focused account/content/error tests pass; content build passes and installed behavior verifies new fence. Real cookies/login were not altered. New Resume regressions confirm wrong account, signed-out, and unavailable receiver all previously released Pause (three FAIL-before cases); this late-wait gap is established. Resume now verifies the owned timeline account with a bounded response before Core/content release.81worker tests/full build PASS; installed native wrong-account Resume retains the same eight-record delivery/paused run/zero ACK, restored identity commits exactly once and native Stop cleans all owned targets (docs/X-RESUME-ACCOUNT-HOLD-LIVE-OCT15.json). Settings/window state/focus/user tabs unchanged.
- **Not yet tried:** NOTRUN: actual cookie/session logout/re-login. Controlled owned-page identity change during a retained storage hold is now verified; physical disk/quota scopes remain with OF-135/040.
- **Dependencies:** Preserve real login/preferences/archive; alter only owned test-page markers.
- **Related:** OF-058, OF-040
- **Next action:** Verify actual session-transition behavior without disturbing the user login; do not repeat passed post-detail/retained-delivery mismatch checks.

## OF-137 — Repository interprets literal source prose as JSON

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** repository._row_to_dict guessed JSON from any string prefix, changing literal source prose/names to dicts/lists and missing whitespace-prefixed structured metadata. Corrected by explicit schema JSON fields; no stored bytes changed.
- **Evidence:** tests/unit/test_repository_text_fidelity.py; docs/X-SOURCE-PROJECTION-NOV12.json.
- **Tried / results:** Two corrected regressions FAIL before/PASS after; all eight tables and four prose variants round-trip, structured fields stay structured. Twelve repository tests PASS, including vectors/non-downgrade/composite keys/aliases/run errors. Installed verification 2026-11-12: HTTP projections byte-exact (tweets 373/18042-braces/157 chars; article raw_text 17992; thread members exact); braces prose stays a string, hashtags/links/media stay arrays, no stored bytes changed. UI detail display shows the collector's clean_text derivative ('\n\n' -> single space; content otherwise byte-identical on all three parents and thread members) - display-derivative observation, exact text remains HTTP/MCP-retrievable; fix deferred (aesthetics deferred). Readback blocked en route by OF-165 (author-filter ambiguity) and OF-033 search latency; both recorded.
- **Not yet tried:** Nothing within this failure's scope; UI raw_text display preference deferred as a product decision, not a mis-decode.
- **Dependencies:** No migration; read-only verification only.
- **Next action:** None for this entry.

## OF-138 — Concurrent run-error updates can overwrite each other

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Controlled append/append and resolve/append tests lost the second error because the owner lock covered individual queries only. Owner.execute also uses an independent cursor outside a caller transaction. Both helpers now use the locked owner connection for the whole operation, without nested SQL BEGIN.
- **Evidence:** tests/unit/test_repository_error_concurrency.py.
- **Tried / results:** Three regressions FAIL before/PASS after: both competing writes retain errors; resolution preserves unrelated errors; rollback composes with an existing transaction. Fifteen repository tests and51 affected ingestion/YouTube/error regressions PASS.
- **Not yet tried:** Installed concurrent error visibility NOTRUN; live testing remains paused.
- **Dependencies:** Preserve normalized identity/deduplication, resolved history, item/kind/code filters and raw-connection fixtures.
- **Next action:** Verify installed concurrent error reporting with retained source/control acceptance after offline repairs.

## OF-139 — Transcript parent/video completion commits separately

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Mid-video-write injection proved the parent survived a failed completion because the owner lock did not start a SQL transaction and upserts used independent cursors. Both writes now use one explicit SQL transaction on the locked owner connection.
- **Evidence:** tests/unit/test_youtube_commit_atomicity.py.
- **Tried / results:** Two regressions FAIL before/PASS after: video failure rolls back parent, retains staging and retry commits one parent; empty prepared vectors encode only once and report indexing error.61 affected tests PASS, including Pause/Stop/disable, language changes, matching vectors and repository recovery. Initial repaired test used the wrong summary key; corrected to existing errors contract. Rollback now resets fetching to pending for immediate retained-source Retry.
- **Not yet tried:** Installed source commit/interruption/recovery NOTRUN; live testing paused.
- **Dependencies:** Preserve full parent/raw cues/vectors, cancellation fence, staging until ACK and language-change pending state; complete app-resource/shutdown transformation before installation.
- **Related:** OF-081, OF-089, OF-106
- **Next action:** Verify installed source commit/recovery after offline transformation.

## OF-140 — YouTube jobs read global app/config resources

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Two-app regression proved pipeline ignored create_app config and read global config; source also selected the module app engine and global staging. Scheduled/manual/Add/Retry/direct-sync now share an app-bound callback with explicit resources, read at dispatch time.
- **Evidence:** tests/unit/test_youtube_app_resources.py.
- **Tried / results:** Both isolated apps FAIL before/PASS after; opposite live-policy flags, exact engine, fetch/ACK staging verified.84 affected tests PASS. One existing exact-call assertion failed because it omitted the newly explicit resources; updated to assert them. Standalone defaults and manual wrapper fallback retained.
- **Not yet tried:** Installed policies/staging/restart NOTRUN; live testing paused.
- **Dependencies:** Preserve standalone CLI defaults, late app-state injection, channel overrides, coalescing and scheduled/retry behavior; producer shutdown remains a separate transformation.
- **Next action:** Verify installed policies/staging through shared app pipeline after transformation.

## OF-141 — Shutdown discards live producer handles before owner close

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Controlled regressions proved timed joins discarded live handles and lifespan closed the owner despite failed drain. Paused loops lacked a shutdown signal. Scheduler now retains alive handles/refuses duplicate restart; app signals cooperative shutdown and refuses owner close until scheduler and full manual/direct pipeline jobs drain.
- **Evidence:** tests/unit/test_producer_shutdown.py.
- **Tried / results:** Original two regressions FAIL before/PASS after. Six focused cases PASS: timeout retention/retry, owner-close refusal, paused-pipeline exit, post-pipeline paused coordinator exit, fetch cancellation with restart recovery, full manual finalization ownership/new-job rejection.102 affected tests PASS before the final added focused case; scopes overlap. Shutdown preserves durable status rather than inventing cancellation/success. Five-second scheduler join budget retains unfinished backup work and its owner instead of claiming it stopped.
- **Not yet tried:** Installed shutdown/restart/source staging boundaries NOTRUN; live testing paused. Archive-scale backup success remains OF-101.
- **Dependencies:** Preserve manual pause and pending identities; no staging ACK on shutdown. Complete remaining transformation/offline gates before installation.
- **Next action:** Verify installed shutdown/restart with retained source after transformation.

## OF-142 — Offline compaction compares logical snapshot physical bytes

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Two existing offline compaction tests fail after logical snapshots because equal rows do not imply equal file bytes. The pre-replacement guard now compares the full current source fingerprint with the verified candidate's source fingerprint.
- **Evidence:** tests/unit/test_archive_compaction.py.
- **Tried / results:** Two regressions FAIL before/PASS after.32 compaction/owner/maintenance tests PASS. Actual late source write is retained and prevents replacement; failed copy/atomic replace preserve original and recovery backup, composite keys and full nested sources remain equivalent.
- **Not yet tried:** Production compaction NOTRUN and deferred; this is correctness evidence on disposable databases, not a RAM pass.
- **Dependencies:** Keep original/recovery copies. Backup repair is OF-101; RAM remains last per user.
- **Related:** OF-101, OF-070
- **Next action:** Preserve repair; leave production compaction until the final RAM gate.

## OF-143 - MCP thread retrieval ignores stored membership/order

- **Status:** FIXED 2026-11-18 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** Established in disposable regressions: conversation/timestamp selection included unrelated replies and omitted detached stored members; empty cleaned text and coverage reasons were dropped. Retrieval now follows stored IDs/order, warns on missing/incomplete members and retains raw text.
- **Evidence:** docs/MCP-THREAD-RETRIEVAL-REPAIR-OCT16.json. **Installed verification 2026-11-18, live MCP over SSE:** `get_thread` called on two real threads - 5 members and 11 members - returned **exactly** the stored `members` order from `GET /v1/threads/{id}`, same set and same order in both (`same set=True same order=True`), with coverage `[complete]` and the stored coverage reason surfaced verbatim as a warning ("Authored prefix retained across viewport traversal, settled at source bottom, and each member verified on its canonical page."). The 19-tool surface was listed in the same session.
- **Tried / results:** Three regressions FAIL before/PASS after. Seventy-three affected MCP/config/repository/API/search tests PASS, including real disposable loopback SSE get_thread/root alias. Installed call now matches stored order exactly.
- **Not yet tried:** A thread whose stored membership is *incomplete* was not found in the live archive during this check; the missing-member warning path is covered by the disposable regressions, not by a live thread.
- **Dependencies:** Preserve root-ID lookup, full text/date/author/source/status/media notices and legacy thread association with honest unknown coverage.
- **Related:** OF-029, OF-037
- **Next action:** Verify installed thread retrieval against full stored source/order and partial/missing coverage after deployment.

## OF-144 — Legacy stdio bypasses Core retrieval/ownership contracts

- **Status:** FIXED 2026-11-18 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** Established by regression: duplicated stdio path attempted second ownership, omitted current tool arguments and overwrote invalid config. Replaced with transport-only Core SSE bridge and shared tool schemas/results; no archive/model creation.
- **Evidence:** docs/MCP-STDIO-BRIDGE-REPAIR-OCT16.json. **Installed verification 2026-11-18**, bridge launched as a real subprocess from an unrelated temp directory against the live Core: 19 tools advertised with **identical schemas** to the SSE path (`schemas differing: []`), `archive_status` and `search_tweets` results **byte-identical** to the same calls over SSE, and **no files created in the working directory** - no archive opened. Pointed at a dead port it still advertises all 19 schemas, returns `is_error: True` with "Core MCP is unavailable or the request failed. Start the local Core and retry; no alternate archive was opened.", and creates nothing.
- **Tried / results:** Three regressions FAIL before/PASS after. Thirty-one combined MCP/config tests PASS; real stdio subprocess from temp cwd matched all nine Core tool results, preserved provider errors, survived Core outage/restart and created no alternate archive. Installed run reproduces that against the live Core.
- **Not yet tried:** Nothing on the recorded finding. The bridge now advertises the full 19-tool surface rather than the original nine, so "nine schemas" in the older evidence is historical.
- **Dependencies:** Preserve tool schemas/full results, root-independent startup, no archive opens, explicit unavailable errors, unrelated assistant settings.
- **Next action:** None.

## OF-145 — Cross-kind search scores incompatible model vectors

- **Status:** FIXED 2026-11-18 (installed verification; weak-coverage line added 2026-11-19)
- **Classification:** product failure
- **Hypothesis / established cause:** Established in disposable tests: tweet/article/transcript vectors with foreign/unknown model names yielded semantic-only matches and invalid fused ranks. All source kinds now require matching model provenance for semantic scoring; literal text remains searchable.
- **Evidence:** docs/SEARCH-MODEL-COMPATIBILITY-OCT16.json. **Installed verification 2026-11-18/19 over live MCP:** one paraphrase query returned rows from **five** kinds in one manifest (YouTube segment 6, X post 4, YouTube topic 4, X article 4, X thread 2) with relevance strictly descending and all scores inside 0..1; a literal keyword query ("OpenSEO Treg DataForSEO self-host Docker") found its source. The negative case exposed a separate honesty gap: nonsense queries scored best sem 0.35-0.53 yet their top row still printed `rel 1.0`, so an agent saw a perfect match. Measured live, real queries score 0.64/0.66/0.71 against nonsense 0.35-0.53. `manifest.py` now prints `WEAK COVERAGE: best semantic similarity 0.37 is below 0.55 - rel is rank within this query, not match quality` for every query under the floor (`3b1e6d1`); strong queries are byte-identical to before.
- **Tried / results:** Two regressions FAIL-before/PASS-after;39 search tests PASS, including actual MiniLM paraphrase/rank fusion, streaming, track selection, filters and keyword/listing. Existing known-vector fixtures now name their generator instead of implicitly using unknown provenance. `tests/test_manifest.py` 21/21 with two new cases pinning the weak and covered query outputs.
- **Not yet tried:** A live semantic-model outage (the keyword-only branch) was not forced - degrading the model on the production Core mid-drain is not a safe test; the branch is covered by the suite and labelled `[semantic model unavailable: keyword only]` in the manifest.
- **Dependencies:** Preserve filters/track identity/fusion/paging, keyword fallback/listing and all stored sources.
- **Related:** OF-038
- **Next action:** Verify installed semantic/negative retrieval and literal fallback after deployment.

## OF-146 — Standalone backfill falls back to direct live-file access

- **Status:** FIXED 2026-11-18 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** Regression establishes automatic direct access after failed HTTP and unguarded online direct mode. CLI now uses HTTP by default, requires explicit guarded offline ownership, shares Core indexing and source-aware remaining counts; errors/unverified responses exit nonzero.
- **Evidence:** docs/SHARED-BACKFILL-CONTRACT-OCT16.json. **Installed verification 2026-11-18** while Core owned the live archive, three safe branches: (1) HTTP mode on a dead port (3999) exits **1** with "No implicit direct fallback is permitted" and opens nothing; (2) `--direct` with Core listening on 3010 exits **1** with "A loopback listener is active; direct archive access refused."; (3) the route the CLI posts to exists on live Core - `GET /v1/maintenance/backfill-embeddings` returns **405**, so the CLI targets a real Core endpoint rather than a private path.
- **Tried / results:** CLI regressions FAIL-before/PASS-after;26 combined preservation tests PASS, including closed disposable archive offline repair, HTTP-only failure/no-open and verified/error exit codes. Initial test reached old live read-only verifier; owner lock refused it. Corrected test forbids any database open on that path.
- **Not yet tried:** `--direct` against the live archive with the listener stopped was deliberately not run: that branch opens production data and belongs to planned maintenance, not verification. The successful HTTP backfill itself runs after the drain clears.
- **Dependencies:** Preserve CLI flags/custom paths/port, explicit offline repair, source/track tuples and truthful exit codes.
- **Next action:** None. Run the HTTP backfill once, after the drain, as planned work rather than as a test.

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

## OF-148 — Channel resolver borrows unrelated page identity

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Four regressions establish recommendation/body identity can resolve the wrong channel and replace explicit canonical input. Resolver now uses head metadata or typed channelMetadataRenderer only; conflicts and explicit ID mismatch fail before saving.
- **Evidence:** docs/CHANNEL-RESOLUTION-IDENTITY-OCT16.json.
- **Tried / results:** Four regressions FAIL-before/PASS-after;37 channel/RSS/discovery tests PASS. Attribute order/entities and genuine renderer metadata preserved; unit canonical-ID fallback no longer makes live network requests.
- **Not yet tried:** Installed channel resolution/Add source identity after transformation deployment.
- **Dependencies:** Preserve handles/channel/legacy URLs, names/entities, credential/video/host/length rejection, CRUD/source policies and offline canonical-ID input.
- **Next action:** Verify installed resolution/Add with exact source channel identity after deployment.

## OF-149 — Discovery/classification coupling loses valid feed or bypasses policy

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Established by five regressions: optional surface/date failures discarded verified feed/pages, unknown types bypassed restrictive policy, and direct sync omitted source errors. Discovery now retains independent proof and warnings; unknown types wait when needed to enforce policy.
- **Evidence:** docs/DISCOVERY-CLASSIFICATION-CONTRACT-OCT16.json.
- **Tried / results:** Five regressions FAIL-before/PASS-after;105 affected tests PASS. Verified surfaces survive another failure; source/date uncertainty stays explicit; known-type recovery resolves only corresponding errors without refetching complete source. Older intended-regular fixtures now state their source type; assertions retained.
- **Not yet tried:** Installed partial-discovery, policy/date/conditional recovery and Add/queue behavior after deployment.
- **Dependencies:** Preserve canonical source identity, cap/round-robin, bootstrap dates, pending metadata, saved policies, conditional feed recovery and truthful partial status.
- **Next action:** Verify installed partial-discovery/policy/date recovery after deployment; preserve uncertain candidates and existing sources.

## OF-150 — X runtime capture requests lack sender/run ownership

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Two further regressions establish content Start/Stop accepted unauthenticated senders; both now require the extension identity. Eighteen regressions establish active capture/error/detail branches accepted foreign or incomplete sender identity. Browser ingress now requires extension/main-frame/X origin/current owned window and tab; suspended batch delivery additionally requires the saved browser session. Worker-local recursion retains its existing contract.
- **Evidence:** docs/X-RUNTIME-OWNERSHIP-OCT16.json.
- **Tried / results:** Eighteen negative regressions FAIL-before/PASS-after.143 affected X tests and TypeScript PASS, including nested quote extraction/root attribution, durable ACK, owned late delivery, damaged-cursor retention and stale-session/reused-window rejection. Two legacy network fixtures required real frame/window metadata; assertions retained. All121 pre-change content tests PASS; two Start/Stop regressions FAIL-before/PASS-after,57 affected coordinator/control tests and TypeScript PASS. Reload recovery retains authenticated senders.
- **Not yet tried:** Authenticated real collector ingress and suspended delivery after deployment: NOTRUN. Four installed extension-page negative ingress requests reject UNTRUSTED_X_SOURCE with unchanged archive/settings/held job (docs/TRANSFORMATION-INSTALLED-VERIFICATION-OCT18.json).
- **Dependencies:** Preserve current-window cleanup, manual holds, source state, no postStop writes and durable recovery; no live reload during transformation.
- **Next action:** Verify installed owned/foreign ingress and suspended delivery after deployment.

## OF-151 — Channel-list read failures look like an empty archive

- **Status:** FIXED 2026-11-19 (installed verification)
- **Classification:** product failure
- **Hypothesis / established cause:** App/popup swallowed failed channel reads and accepted older responses after successful Add refresh. Latest-request ownership now preserves current rows; explicit load errors distinguish unknown from empty and expose Retry.
- **Evidence:** docs/UI-RESPONSE-OWNERSHIP-OCT16.json. **Installed verification 2026-11-19** on the built extension (`abcckjflghfoiodbijgppbkfbojalidk`), failing only the channel endpoint through an in-page `fetch` override so nothing else was disturbed:
  - **Initial load with Core unreachable:** `role="alert"` reads "Cannot reach Tweet Intelligence core at http://127.0.0.1:3010. Please verify the daemon is running. **Showing last loaded channels.**" with a **Retry channel list** button, and all **19** tracked channels stay on screen. No empty-archive state, no zero count.
  - **Retry after Core returns:** the alert and the Retry button disappear and `TRACKED CHANNELS (19)` is intact - recovery is one click, not a reload.
  - **Refresh failure with rows already loaded:** the 5 s channel poll fails and the alert appears while the 19 rows stay; the "Add the channels you learn from" empty state never renders.
  - **Overlapping reads, older one resolving last:** a first read was delayed 7 s and returned a single stale channel while a newer read returned the real 19; the stale row never appeared and the header stayed `TRACKED CHANNELS (19)`, so latest-request ownership holds in the installed app.
- **Tried / results:** Four initial-failure/stale-list regressions FAIL-before/PASS-after; two further retained-list failure/recovery cases PASS.43 affected UI tests and TypeScript PASS. Existing action rejection/modal/draft/focus/control behavior remains covered.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Preserve channels on failed reads; Add/toggle/delete/language persistence remain acknowledged actions.
- **Next action:** None.


## OF-153 — Channel manager and onboarding silently stop at the first page

- **Status:** FIXED 2026-11-19 (installed verification of the paging path)
- **Classification:** product failure
- **Hypothesis / established cause:** App/popup/onboarding treated a50-row page as the complete list/count. One shared reader now loads all pages, rejects partial/repeated/malformed results and preserves caller response ownership. Backend equal-name ties now use channel ID so physical row order cannot change paging order.
- **Evidence (installed, 2026-11-19):** the built extension's real `readAllChannels` path, fed a two-page response (`total 60`: 50 rows at `offset=0`, 10 at `offset=50`), renders **`TRACKED CHANNELS (60)`** with both the first and the sixtieth channel on screen - it does not stop at the first page. Fed `total 60` with an empty second page, it renders **"Tracked channel list is incomplete. Retry loading it. Showing last loaded channels."** with the Retry button and keeps the previously loaded rows. The live archive has only 19 channels, so the >50 case is exercised through the installed code path rather than through natural data; that limit is stated rather than implied.
- **Evidence:** docs/CHANNEL-COMPLETE-LIST-CONTRACT-OCT18.json.
- **Tried / results:** Three251-channel UI cases FAIL-before/PASS-after; both all/enabled database order cases FAIL-before/PASS-after across logically identical archives with reversed insertion.115 UI/API tests,25 affected backend tests and TypeScript PASS. Actual app/popup later-page failures retain complete prior rows; helper preserves disabled/legacy fields and rejects duplicate/no-progress pages. An initial backend command named nonexistent test_channels; corrected before the25-test gate.
- **Not yet tried:** Installed complete list/count, later-page failure/retry and channel mutation across pages: NOTRUN.
- **Dependencies:** Preserve paged HTTP contract, disabled channels, metadata, latest-request ownership and last verified list. No deployment during transformation.
- **Next action:** Verify installed channel-page/count/failure controls after release deployment.

## OF-154 — Failed status counts masquerade as a healthy empty archive

- **Status:** FIXED 2026-11-19 (installed verification, both branches)
- **Classification:** product failure
- **Hypothesis / established cause:** Four backend regressions establish swallowed table-count failures, fabricated zero metrics and degraded responses replacing the verified busy snapshot. Counts now propagate errors, unknown metrics are null, verified run/history reads precede aggregates, and only healthy reads enter the busy cache. App/popup render unavailable values safely and preserve real zeros on recovery.
- **Evidence:** docs/STATUS-COUNT-FAILURE-CONTRACT-OCT18.json. **Installed verification 2026-11-19** against the live Core mid-drain:
  - **Healthy branch:** 24 samples all `storage=ok` with real `items_count` (1,315 tweets, 840 transcripts) - never a fabricated zero.
  - **Degraded branch, actually reached:** 400 rapid samples during the drain produced **275 `storage_busy` responses and 125 healthy ones**. Every busy response carried `status_observed_at` (e.g. `2026-11-19T05:25:44`) and a non-empty archive - the cached verified snapshot, labelled, never fresh zeros. Latency p50 0.00 s / p95 0.12 s / max 0.88 s, so the degraded path is also fast.
- **Tried / results:** Four backend and two app/popup regressions FAIL-before/PASS-after. Nine backend tests,115 UI tests and TypeScript PASS. Known run controls and independent local queue counts remain available; a failed first read cannot become a verified snapshot.
- **Not yet tried:** Nothing on the recorded finding.
- **Dependencies:** Preserve real empty counts, verified source histories, independent IndexedDB source contents and installed archive.
- **Next action:** None.

## OF-157 — Failed scheduled X attempts hide explicit manual Retry

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** SourceCard makes a manual-only exception to retryable=false; SCHEDULED_X_RUN_FAILED has no explicit Retry even though the shared handler already dispatches an independent X retry. Current Overview has no X Retry while its latest scheduled failure is displayed and YouTube is paused.
- **Evidence:** docs/X-SCHEDULED-RETRY-AFFORDANCE-OCT18.json.
- **Tried / results:** Scheduled visibility regression FAIL-before/PASS-after;27 focused and502 full frontend tests PASS, full production build PASS. App/popup dispatch X-only Retry while preserving paused YouTube controls/state.
- **Not yet tried:** Native popup Retry condition; app native click/capture PASS.
- **Dependencies:** Preserve notice/manual holds until an explicit click, cooldown guards, permanent unrelated errors, linked immutable run history and paused YouTube work.
- **Next action:** Verify native popup Retry when its source error condition exists; app native four-root/nine-record exact capture, minimized same-window cleanup and held-YouTube/settings preservation PASS.







## OF-165 - Library search author filter stays ambiguous for the exact suggested candidate

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** FIXED. The author resolver matched more than one author row/alias for handle `coldemailchris` and did not prefer an exact handle match when returning candidates; resubmitting the exact single candidate reproduced the same AMBIGUOUS_AUTHOR error, so the UI hint ("Enter a specific handle: @coldemailchris") dead-ended and the author-filter path could never resolve.
- **Evidence:** Live read-only, 2026-11-12 ~21:15 -05:00, Core 127.0.0.1:3010 healthy (GET /health ok). HTTP POST /v1/search {kind:"tweet", author:"@coldemailchris"} -> ok:false AMBIGUOUS_AUTHOR "Multiple authors matched filter '@coldemailchris'." candidates=["@coldemailchris"] (single candidate). Same result in the installed app UI (author input + Search). The article parent tweet 2115151875163001199 has author_id author_coldemailchris (docs snapshot %TEMP%\opencode\of137-2115151875163001199.json).
- **Tried / results:** Author "@coldemailchris" (the exact returned candidate) in both HTTP and UI: same AMBIGUOUS_AUTHOR. Code diagnosis (2026-11-12): resolve_author_filter exact-match branch returned AMBIGUOUS whenever >1 author row shared the handle, even though the deduped candidates list showed a single handle - a dead-end. Fixed in backend/tweet_intelligence/search.py: exact matches that all share one handle now collapse to those author_ids (author_ids set) and all four search branches filter by membership; regression test test_resolve_author_filter_exact_duplicate_handle_collapses added. 19 search/alias unit tests PASS. LIVE-VERIFIED 2026-11-18 ~06:10 -05:00 after the sanctioned Core restart: POST /v1/search {"kind":"tweet","author":"@coldemailchris"} -> ok=true, 50 items, every item author=@coldemailchris; the bare form ("coldemailchris") and kind=all also return ok=true, 50 items. GET /v1/search?author=coldemailchris&kind=tweet&limit=5 -> ok=true, 5 items, author=@coldemailchris. The 4 repeated ids in the 50-item author listing are legitimate cross-kind rows (the same post saved as both tweet and article: 2110221370613281135 tweet+article, 2111322832617480571 thread+article, 2112691280203436445 tweet+article, 2115151875163001199 tweet+article), not duplicates of one kind.
- **Not yet tried:** Nothing required. The installed-app UI path uses the same endpoint and was the failing path; the endpoint now resolves.
- **Dependencies:** Read-only; no run active; no stored bytes changed by these searches (author-filtered no-query searches are non-embedding, ~166ms).
- **Related:** OF-086 (its NOTRUN branch was natural ambiguous-author candidate display; this is the distinct unresolvable-resolver defect beneath it).
- **Next action:** None - live-verified after the sanctioned restart. Retired to index.

## OF-166 - X temporary detail tab dispatch timeout during initial_send

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** Current best hypothesis (supersedes the "embed's own content response never completes" reading, disproved by byte-identical article_chars across all three occurrences): heavy quoted-post detail captures on x.com/coldemailchris fail and terminate the whole run. Three live occurrences: (1) resumed run 2026-11-12: temporary detail tab did not finish extraction within 40 online seconds (DETAIL_MESSAGE_FAILED, QUOTED_THREAD_INCOMPLETE, stage initial_send); (2) scheduled run 2026-11-13 20:43 -05:00 and (3) the OF-168 linked retry: canonical page did not settle before the source-loading deadline (QUOTED_POST_INCOMPLETE, stage content_response; DETAIL_EXTRACTION_FAILED, response_ok=false; stable_passes=0, text_chars=0, article_chars=34494 - a ~34k-char quoted article). article_chars=34494 being byte-identical in all three proves the article's content response DOES complete and the full body is present and stable; this is not an acquisition failure. The blocker is authored-end verification: the settle loop's geometric `atArticleEnd` gate (extension/src/content/x.ts ~L651: `win.scrollY + win.innerHeight >= article_bottom_document_y`) never becomes true for a very tall article body embedded in a quoted-post card, so `stablePasses` stays 0 until the budget exhausts. `extractArticle` (articles.ts ~L130) sets `content_state='complete'` on blocks>0 && chars>50 alone and does not verify authored end, so the geometric gate is the only end-verification and cannot simply be deleted (silent-truncation risk). ESTABLISHED CAUSE (2026-11-18): the blocker is only the scroll budget - not acquisition, not lazy rendering, not a nested scroll container, not a zero-height viewport. docs/X-QUOTE-ARTICLE-DOM-OCT14.json (real @coldemailchris inline-article DOM) shows the whole authored body already rendered in the DOM (222 data-blocks, ends in real authored text, zero placeholder/skeleton/loading/Show-more markers) and no nested scroll container (the single "overflow" occurrence is overflow-wrap). A visible zero-height page is already rejected upstream by canObserveXPage. The settle loop advanced only min(650, innerHeight*0.8) per pass (614px at a 768px viewport) for at most 36 passes = ~22,100px, which cannot reach the authored end of a ~34k-character body, so atArticleEnd never becomes true and stable_passes stays 0 until the budget exhausts. Single retryable X_CAPTURE_FAILED escalated to SCHEDULED_X_RUN_FAILED each time.
- **Evidence:** Live run run_20261030_011101_66447c (resumed 2026-11-12 ~21:11 -05:00, paused->running) terminated 2026-11-12T21:35:50 -05:00. GET /v1/runs/run_20261030_011101_66447c: status=failed, counts saved=106 failed=1 updated=4 queued_at_finish=0 timeline_items_examined=63 records_processed=110. errors[0]: X_CAPTURE_FAILED code, stage=capture, retryable=true, item_id=2120668945674100985; errors[1]: SCHEDULED_X_RUN_FAILED, retryable=false. stop_reason quotes the 40-online-second dispatch timeout. Disk at termination 10.06 GiB (healthy). Second occurrence: scheduled run run_20261114_014148_a98972 (created 2026-11-13T20:41:48 -05:00, trigger=scheduled, relevant_date=2026-11-13 — the 07:00 due attempt finally firing ~13.7h late) terminated 20:43:10 after only 6 timeline items examined: status=failed, counts saved=8 failed=1 updated=1 records_processed=9; errors[0] X_CAPTURE_FAILED retryable=true item_id=2121376828665606618, tweet 2121349111941337196, detail_code=QUOTED_POST_INCOMPLETE stage=content_response response_error_code=DETAIL_EXTRACTION_FAILED; stop_reason identical family. Third occurrence: the OF-168 fixed retry produced linked run run_20261114_021736_238ea8 (continued_from_run_id=run_20261114_014148_a98972, prior roots 5, retry_item_ids=[2121376828665606618]) which attempted exactly the failed member and failed identically at 21:18:26 -05:00: X_CAPTURE_FAILED retryable=true item=2121376828665606618, tweet 2121349111941337196, QUOTED_POST_INCOMPLETE stage=content_response, article_chars=34494, text_chars=0, stable_passes=0 — same article_chars as both prior occurrences, so the failure is deterministic for this @coldemailchris quoted-post embed, not transient. Fourth occurrence, and NOT evidence about the fix: scheduled run run_20261118_120125_bc91d9 (started 2026-11-18T07:01:25 -05:00, finished 07:15:50) saved 168 then failed on the same member 2121349111941337196 with the byte-identical pre-fix signature (QUOTED_THREAD_INCOMPLETE, stage=content_response, DETAIL_EXTRACTION_FAILED, stable_passes=0, text_chars=0, article_chars=34494). The installed unpacked extension still ran the pre-fix content bundle: dist/content_x.js was rebuilt with the scaled step at 05:42 that morning but the extension was never reloaded, and stable_passes=0 at 34,494 characters is geometrically impossible once the scaled step is live (the step covers the remaining distance by about pass 27 and leaves 8 passes to settle). This row must never be counted as post-fix recurrence.
- **Tried / results:** Run resumed and collected 106 saved (+105 over the pre-resume 1) with 0 failed for most of the run; the single failure occurred on a quoted-thread member's detail tab exceeding the 40s online budget. Run left terminal (failed). Second occurrence observed naturally during the 2026-11-13 scheduled run: a fresh scheduled run (not a manual retry) hit the same family on a different tweet within 80s and terminalized. Third occurrence via the OF-168 linked retry (now working): the member was re-attempted deliberately and failed with the identical content_response no-settle signature - the retry path itself is proven; the capture failure reproduces every attempt. Code fix (2026-11-18, extension/src/content/x.ts): the article scroll step now scales to the remaining distance only when the passes left could not cover it - `step = max(min(650, innerHeight*0.8), remaining / max(1, maxPasses - pass - 8))` (maxPasses extracted as a named constant; the base step still wins for anything the old budget already reached, so short/normal articles behave exactly as before). The 4/8-stable-pass, no-spinner and height-stability requirements are untouched: a body that is genuinely still growing never settles and still fails loudly, so the geometric gate remains the authored-end proof and nothing is silently truncated. Regression test "reaches the authored end of an article taller than the former per-pass scroll budget" (extension/src/content/articles.test.ts, 30,000px body) reproduces the production signature exactly with the step fix reverted - "canonical page did not settle ... stable_passes:0, spinner_visible:false, article_chars:10414, loading:[]" - and passes with it. Full extension suite 589/589 OK (588 + the new test); tsc --noEmit clean; content bundle rebuilt (content_x.js 50.19 kB, assert-content-scripts OK). LIVE-VERIFIED 2026-11-18: installed unpacked extension abcckjflghfoiodbijgppbkfbojalidk reloaded and confirmed serving the fixed bundle (FIXED-BUNDLE|len=50179, contains D/pe), then the linked retry ran as run_20261118_154114_a219b8 (10:41:14 -> 10:57:28). The previously failing member 2121349111941337196 was captured: GET /v1/articles/2121349111941337196 returns content_state=complete, raw_text 35,787 chars, 639 blocks, ending in the authored closing line "Join up @ gtmu.io" - the exact article that produced article_chars=34494 / text_chars=0 / stable_passes=0 in all four prior occurrences. No DETAIL_EXTRACTION_FAILED for that member in the run's error list.
- **Not yet tried:** Nothing. Retired on live evidence.
- **Dependencies:** None outstanding.
- **Related:** OF-042, OF-129 (rendering/minimized), OF-007 (run-now dispatch), OF-175 (the distinct detail-tab navigation timeout that the same live run exposed on a different member).
- **Next action:** None - live-verified 2026-11-18. Retired to index.

## OF-167 - Attention banner counts all historical unresolved errors (772 issues need review)

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** FIXED. The app Overview "Attention needed - N issues need review" banner (and counters.need_attention / unresolved_error_count) summed every error row with resolved=false regardless of age, resolution path, or expiry. Months-old transient conditions (NameResolutionError DNS failures, expired YOUTUBE_SOURCE_COOLDOWN, duplicate-key DB_COMMIT_FAILED from 2026-09-19) remained "unresolved" forever, so the alarm was permanently alarming and meaningless. A designed resolution path exists (Diagnostics recovery resolves errors without changing hashes - docs/INDEXING-RECOVERY-LIVE-OCT11.json), but the backlog predated/ignored it.
- **Evidence:** /v1/errors pagination 2026-11-13: total 1784 rows, unresolved 774; unresolved by code: 219x YOUTUBE_CLASSIFICATION_UNKNOWN, 215x FAILED (generic), 80x MANUAL_RUN_FAILED, 65x X_CAPTURE_FAILED, 31x CAPTIONS_DISABLED, 31x BLOCKED, 26x YOUTUBE_SOURCE_COOLDOWN, 24x DISCOVERY_PARTIAL, 22x NO_MATCHING_LANGUAGE, 22x RSS_SYNC_FAILED, 17x SCHEDULED_X_RUN_FAILED, 14x DB_COMMIT_FAILED, 4x NETWORK_UNAVAILABLE, 2x X_BATCH_QUEUED, 1x X_COLLECTOR_LOST, 1x UNAVAILABLE. Only 89 of 774 were first seen in the last 7 days; the oldest unresolved row is 2026-09-19. /v1/status counters.need_attention=772 (then 774 after the same evening's failed run) equals unresolved_error_count; Overview banner showed "772 issues need review" with ERROR status. App screenshot 2026-11-13 ~20:41 -05:00 confirms banner.
- **Tried / results:** Read-only HTTP diagnosis only. Code fix (2026-11-12/13): backend/tweet_intelligence/core.py /v1/status now computes counters.need_attention and unresolved_error_count from the actionable surface - unresolved errors attached to the active/latest run per source (the same errors the source cards display), deduplicated across sources - instead of summing every resolved=false row in the ledger. A failed error-table read still reports None (unknown), never fabricated 0 (test_failed_error_read_does_not_fabricate_no_attention preserved). Regression test test_need_attention_counts_current_run_errors_not_history added (772 stale rows injected via list_errors; current-run error counts 1). test_status_count_failure 5/5 OK. LIVE-VERIFIED 2026-11-18 ~06:15 -05:00 after the sanctioned Core restart: GET /v1/status -> unresolved_error_count=3, counters.need_attention=3, while GET /v1/errors total=1885 rows (unchanged, nothing deleted); the 3 are exactly the current actionable rows - latest youtube run run_20261117_225152_c94250 (2 unresolved: DISCOVERY_PARTIAL WinError 10054, CAPTIONS_DISABLED) and the last X run run_20261115_153634_dfc41e (1 unresolved: X_COLLECTOR_LOST). The Overview banner renders these two counters, so it now shows 3 instead of the historical backlog.
- **Not yet tried:** Nothing required for the counter fix. An optional Diagnostics review/resolution affordance for the historical backlog is separate follow-up, not part of this defect.
- **Dependencies:** Read-only; no stored bytes changed. Error rows are shared history - resolution must preserve the ledger discipline (OF-068 normalization, resolved history retention).
- **Related:** OF-011 (diagnostics staleness), OF-061 (retained error determines Partial/Idle), OF-166 (its two fresh unresolved rows are part of the legitimate recent tail).
- **Next action:** None - live-verified after the sanctioned Core restart (unresolved_error_count=3, need_attention=3, with 1885 historical rows still retrievable via /v1/errors). Retired to index.

## OF-168 - Error-card Retry is a silent no-op for failed scheduled runs

- **Status:** FIXED
- **Classification:** product failure
- **Hypothesis / established cause:** FIXED at code level. The error-card Retry path (ui/retry-source.ts → worker RUN_NOW retry:true) looked up only the latest MANUAL run via LATEST_MANUAL_RUNS_STORAGE_KEY to find the checkpoint for its committed-cursor linked retry. Failed SCHEDULED runs are never recorded there, so a retry started a completely fresh run: it examined ~1 timeline item, saved 0, and reported success — the failed member was never re-attempted. The failed scheduled run's real checkpoint (5 captured roots, after=2121331037569425656, owned=true) sat unused in chrome.storage.
- **Evidence:** Scheduled run run_20261114_014148_a98972 (trigger=scheduled) failed 2026-11-13 20:43:10 on X_CAPTURE_FAILED. Retry clicks/API retries produced runs run_20261114_014927_dc5b51, run_20261114_020205_9536a2, run_20261114_020217_3ed624 — all trigger=manual, status=success, counts saved=0 failed=0 timeline_items_examined=1, records_processed=0, no errors. Failed members 2121376828665606618 and 2121349111941337196 both 404 via /v1/tweets (absent from archive). chrome.storage direct read: latest_manual_source_runs.x pointed at the no-op retry run; x_resume_run_20261114_014148_a98972 held the real owned checkpoint (captured_root_ids=5, acknowledged_batch_ids=5, after_tweet_id=2121331037569425656). Same no-op-success signature on scheduled run run_20261113_023903_442f57 (saved 0, examined 1, success).
- **Tried / results:** Code fix (2026-11-13, commit 8d93ea3): collectXRun records every Core-persisted failed X run in new chrome.storage key last_failed_x_run (recordFailedXRun; called in the collection-failure catch after finishXRun ok, and on X_PROCESSING_INCOMPLETE when the core status is failed); RUN_NOW retry:true now prefers that recorded failed run's checkpoint (validated owned+cursor via getRun, same failedIds filtering/linked-retry semantics: new run id, continued_from_run_id, prior roots preserved) and falls back to the latest manual run when the record is absent or lacks a retryable checkpoint. Regression tests: worker.test.ts 'retries the recorded failed run even when it was scheduled, not the latest manual run' (priority over a valid manual checkpoint; getRun called with failed-sched, not old-manual), fallback test, and last_failed_x_run write assertion in the mid-collection detach test. Full extension suite 588 tests OK; tsc clean; full build OK. LIVE-VERIFIED 2026-11-13 ~21:17 -05:00: after extension reload (executing worker.js contains last_failed_x_run; the stale pre-build service worker silently ignored the new retry path until chrome.runtime.reload()), last_failed_x_run seeded with the failed scheduled run, Retry produced linked run run_20261114_021736_238ea8 with continued_from_run_id=run_20261114_014148_a98972, prior_root_count=5, after=2121331037569425656, retry_item_ids=[2121376828665606618]; its own subsequent failure auto-recorded last_failed_x_run=run_20261114_021736_238ea8 (failed_at=1794622706650). Both fix directions proven on the installed extension.
- **Not yet tried:** Installed live verification: reload the extension while idle, click the error-card Retry, confirm the linked run starts from after=2121331037569425656 with retry_item_ids=[2121376828665606618,2121349111941337196] and actually captures the failed member. Note: the Retry button carries no run id, so retry targets the most recent failed run recorded; retrying an older error card still targets the latest failure (pre-existing limitation).
- **Dependencies:** D-022 (terminal failed rows immutable; linked retry with committed cursor), D-034 (no reload during an active run), checkpoint ownership keys x_resume_*/x_owned_run_* unchanged.
- **Related:** OF-166 (the failed scheduled run whose retry exposed this), OF-164 (explicit X-only collection Retry semantics preserved).
- **Next action:** None - both fix directions live-verified on the installed extension (record-on-failure and linked-retry). Retired to index.


## OF-175 - One unverifiable thread member terminates the whole X run

- **Status:** FIXED 2026-11-18 at the run finalizer (`d40ba7a`); the member-level cause remains OPEN
- **Classification:** product failure
- **Fix:** The member loop's stop-at-first-failed-member is deliberate and was left alone. The defect was `if (failed > 0) throw` in the run finalizer, which terminalised a run that had already saved 71 items. A run with `saved > 0` now finishes `partial`, carrying the failed count and the error message; a run that saved nothing still fails. Bharat's stated preference - a marked partial over a failed run - is now what the system does.
- **Hypothesis / established cause:** Single live occurrence, cause not established. The reusable X detail tab did not finish navigating to a quoted-thread member within a fixed 10-second window. The content script's reply was `response_type: "undefined"` with empty `response_keys`, i.e. no response at all rather than a structured rejection - consistent with a slow or degraded tab, a dropped message channel, or a readiness signal that never fired. Which of those it is has not been proven.
- **Evidence:** Linked retry run_20261118_154114_a219b8 (2026-11-18T10:41:14 -> 10:57:28 -05:00, the post-OF-166-fix live run). Terminal `failed`. counts: saved=71, failed=1, updated=53, records_processed=124, timeline_items_examined=72. Sole error: `X_CAPTURE_FAILED` item_id 2122017591590076915, message "Thread 2121349111941337196 member 2122017591590076915 could not be verified: DETAIL_MESSAGE_FAILED: Temporary X detail dispatch failed during navigate_detail. [detail_code=QUOTED_THREAD_INCOMPLETE; detail_context={stage:navigate_detail, status_url:https://x.com/coldemailchris/status/2122017591590076915, expect_thread:false, response_type:undefined, response_keys:[], dispatch_error_name:Error, dispatch_error_message:The reusable X detail tab did not navigate within 10 seconds.}]". Note the root of the same thread (2121349111941337196) captured correctly in the same run, so this is not the OF-166 article-end gate.
- **Tried / results:** Observed only. No code change attempted; the 10s navigation deadline, its interaction with page readiness, and whether a failed navigation poisons the reusable tab for later members are all unexamined.
- **Not yet tried:** Whether the navigation deadline is a fixed wall-clock budget that ignores document readyState; whether the detail tab must be re-acquired after a failed navigation; whether the same member navigates successfully on a later run.
- **Dependencies:** Needs an idle extension (D-034) and the installed content bundle. No run is active.
- **Related:** OF-166 (the article-end gate in the same thread, now fixed), OF-042/OF-129 (rendering/minimized-window gates).
- **Next action:** Re-attempt this member in a linked retry and instrument the navigation window (tab URL + readyState sampled across the 10s) to establish whether the budget, the tab, or the readiness signal is at fault. **Product consequence to weigh separately:** a single unverifiable member terminalized an otherwise healthy run (71 saved). Bharat's stated preference is a marked partial over a failed run, so the run-fatal treatment of one member is itself a design question, not just this member's defect.

## OF-176 - Every memory-answer comes from YouTube; tweets and articles never rank

- **Status:** FIXED 2026-11-18 - mechanisms (1), (2) and (4) fixed in the ranker and in the manifest path; mechanism (3), the fusion weights, measured and shown not to be the defect it looked like
- **Classification:** product failure
- **Hypothesis / established cause:** The hybrid ranker in `search.py` is a monoculture, by four independent mechanisms. (1) `branch_ranks` caps each branch at 100 *sources* globally in score order, so a kind with many long documents consumes the whole branch and the other kinds get no rank at all. (2) The semantic score is a max over every chunk of a document, so a two-hour transcript with hundreds of chunks almost always beats a single-chunk tweet; length, not relevance, wins. (3) The fusion weights make a keyword hit worth more than the entire semantic branch: `0.3/(60+kw_rank)` at kw rank 10 is larger than `0.7/(60+1)`, the semantic branch's rank-1 score. (4) Identical content stored under different rows is not collapsed.
- **Evidence:** Live `POST /v1/search` on 2026-11-18, his own three questions. "what's working in cold email right now, with examples": 20 results = 11 youtube, 6 thread, 3 tweet, and the single best semantic match in the whole archive (a tweet at `semantic_rank=1`) came 7th, behind a video at `semantic_rank=5` that merely also had a keyword hit. "how are agencies pricing cold email retainers": 16 youtube, 2 article, 1 thread, 1 tweet. "what did they say about deliverability and inbox rotation": 20 youtube out of 20, zero tweets, though the archive holds 1,293 tweets and 31 articles. Six identical thread rows ("If you want to learn cold email for free you should watch my youtube:") occupied ranks 14-20 of the first query. The data itself is fine: `kind=tweet` returns four relevant tweets for the same query, so this is ranking, not capture or embedding.
- **Tried / results:** Read-only diagnosis only. The four mechanisms were each confirmed from `rank_components` on live results. A fix was designed (per-kind slots inside each branch, similarity-aware fusion rather than rank-only, rebalanced semantic/keyword weights, content-hash dedupe) and deliberately not implemented: `search.py` is a Claude-authored file, and D-051 puts it outside the transformation.
- **Fix (2026-11-18):** Mechanism (1) fixed at the source in both retrieval surfaces, because the archive being video-heavy made it *structural*: the other kinds were unreachable before ranking even started. `search.py`: `branch_ranks` is now a module-level `_branch_ranks` that gives every kind present a floor of `max(2, 100 // (kinds * 5))` slots before the rest fill in score order; alternate caption tracks still collapse into one slot. `manifest.py` (the surface his agents actually use): a new `_chunk_order` gives every family its own head beyond the global top 80, so a post can still be reached; `_select_balanced` reserves a floor of the row budget per family, guarded by `WEAK_FAMILY_REL = 0.35` so a far-below-top row is not padded in just to satisfy the quota; the score-ordered pool cap was removed, since it dropped every post before the balancer ran.
- **Verified:** Unit tests `test_branch_ranks_keeps_every_kind_visible`, `test_branch_ranks_collapses_alternate_caption_tracks`, `test_balanced_rows_keep_every_family_visible`, `test_weak_family_is_not_padded_in`, `test_chunk_order_reaches_kinds_beyond_the_global_head`. Full suite 554 tests, OK (skipped=2). **End to end on the running Core** (restarted 2026-11-18 while idle, `active_runs: []`): the live MCP `search` tool over SSE - the surface his agents actually use - returns 8 rows per query as {5 video segment, 2 X post, 1 X article}, {4 video, 1 post, 2 article, 1 thread} and {3 video, 2 topic box, 2 post, 1 article}. Live `POST /v1/search` returns 20 rows as {7 youtube, 4 article, 4 tweet, 5 thread}, {11, 4, 2, 3} and {12, 4, 2, 2}. Against a copy of the database the manifest tally is {13 video segment, 2 topic box, 5 X post, 3 X article, 1 X thread}. Zero video-only results remain on either surface.
- **Correction to the `31eb81b` commit message:** it reports the manifest tally as "4 articles". The accurate figure is 3. The message was written from a measurement taken before the last tuning edit, which moved the weak-row guard from per-family to per-row. Recorded here rather than amended, because the commit is already pushed.
- **`iter_rows`'s `result.close()` is not a defect - retracted.** It looked like it closed the whole connection. It does not: `DatabaseOwner.execute` returns `_LockedResult`, which wraps a `cursor`, so `close()` closes the cursor and leaves the connection open. The failure I hit came from my own measurement script passing a raw `duckdb.connect()` handle, which the product never does. No change made, none needed; the rule for anyone measuring is to use `DatabaseOwner`.
- **Honest limit of the fix:** every query is no longer single-kind, but every family is not guaranteed in every query. Q3 (deliverability) returns no article, because the best article scored 0.24 of the top video and `WEAK_FAMILY_REL` refuses to reserve a slot for it. That is the intended trade-off under D-059: coverage is worth a slot, junk is not. If a real question ever misses a family that genuinely has material, the guard is the first thing to lower.
- **Fix (mechanism 4, 2026-11-18):** One X post is one source however many rows it was captured under. A long post is archived both as `tweet:<id>` and as `article:<id>` with the same id, author, date and body (verified by pulling both: 13,954 vs 14,089 chars, identical text, only the URL differs), and a thread's root shares its id too. `manifest.py` gained `_x_identity` and `_collapse_duplicate_sources`, which run on the per-query candidate pool *before* balancing, keep the strongest row and, on a score tie, the richer capture (article > thread > post). Video segments and distinct posts are untouched, and the hidden count stays visible to the agent in the query header. The *other* half of mechanism (4) - the same author posting the identical line six times under six distinct ids (`@MitchellKeller_`, five thread rows plus one post, all similarity 0.689312) - was already hidden on the MCP surface by the existing cosine > 0.93 near-duplicate filter; it is only visible on `/v1/search`, which is the Library UI, not the product surface.
- **Verified (mechanism 4):** Six live MCP `search` calls over SSE, 8 rows each, before and after: **3 of 6 queries carried a cross-kind duplicate, 32,589 wasted tokens; after, 0 of 6 and 0 tokens**, with rows still 48 - the freed slots refill with distinct sources. The worst query ("cold email personalization that actually gets replies") had 4 of 8 rows on 2 sources; it now shows `4 duplicate rows hidden` and 8 distinct sources. Three regressions added: `test_post_and_article_with_the_same_id_collapse_to_one_row`, `test_richer_capture_wins_an_identity_tie`, `test_distinct_posts_and_video_segments_are_untouched`.
- **Mechanism (3) measured and closed - it is not the defect it looked like.** The arithmetic in the original diagnosis is correct (`0.3/(60+kw)` at kw rank 25 is 0.0035 against the semantic branch's rank-1 0.0115), but the inference was wrong: the keyword branch is the only *length-neutral* signal in the ranker, so it counterbalances the semantic branch's max-over-chunks length bias instead of amplifying it. Measured on the live MCP `search` over SSE, six real questions, 8 rows each, changing only the lexical weight in `research.py`/`manifest.py` (one constant, one restart per arm): **0.35 -> 6.33 to 5.83 distinct authors** (video dominance rose, Q3 lost its article and thread, Q4 lost an article), **1.0 -> 6.33**, **1.3 -> 6.50 with max self-repetition 2.33 -> 2.50** (within noise; it traded one article for another). Equal weights are the local optimum among the values tested, so the code was reverted to exactly the committed state and the baseline reproduced to the digit (6.33 / 2.33 / 0.760 / 0.697). Rejecting this change is the finding: the original "fix the weights" step would have made the product surface worse.
- **Measured but deliberately not applied - `search.py`'s weights.** Re-fusing the live ranker's own top-100 pool client-side (its `semantic_rank`/`keyword_rank` are in every response) showed `0.85/0.15` beating `0.7/0.3` on the REST pool: distinct authors in the head 4.33 -> 5.00, mean head similarity 0.614 -> 0.632, top-1 similarity unchanged at 0.693, and equal `0.5/0.5` worst on every metric. That is a real improvement to the Library surface, but `/v1/search` is the UI, not the product, and adding a third fusion constant would deepen the exact divergence Pattern 1 of `docs/TRANSFORMATION-MAP.md` exists to remove. Recorded as input to the one-scoring-core rebuild, not applied.
- **Dependencies:** D-051 (Claude-authored scope), D-053. No run needed; search is read-only.
- **Related:** Area E of `project intelligence.md`; the daily brief is unaffected (it reads tables directly, not this ranker).
- **Next action:** Run the agent loop end to end on a real GTM problem (`tools/agent_loop_check.py`) and judge whether the head of each family is now good enough. The fusion-weight question is answered and closed; the `/v1/search` 0.85/0.15 measurement is filed for the one-scoring-core rebuild rather than applied as a third constant.

## OF-178 - A NULL timestamp cutoff silently hid every row written after an empty index build

- **Status:** FIXED 2026-11-18 (`22f988a`)
- **Classification:** product failure / silent data loss in retrieval
- **Found by:** the concurrent-writer test Littlebird set as the gate on divergence 2 (`docs/MERGE-PROPOSAL-llm-index.md`), not by inspection.
- **Hypothesis / established cause:** `VectorIndex._refresh_table` chooses the incremental path unless a full rebuild is forced. The incremental filter is `WHERE <ts_col> >= old[-1]`, where `old[-1]` is `max(ts)` from the previous build. When the previous build ran against a table with no rows, that value is `NULL`, and `>= NULL` selects nothing - while the new signature is stored as seen anyway. Every row present at that moment is then invisible to search until the 30-minute `FULL_REBUILD_SECONDS` rebuild, with no error and no stale flag. The fresh-Core case is exactly this shape: the index is first built before capture has written anything.
- **Evidence:** A 25-trial concurrent-writer harness (20 writes racing repeated `snapshot()` calls) lost the first row in 19 of 25 trials; `snapshot()` returned 19 chunks against 20 rows. Instrumented trace: `sig=1/2026-11-18 15:00:02.269505-05:00 old=(0, None) dirty=True sources 0->0` - the signature advanced from `(0, None)` to a row count of 1 with a real timestamp, the load added nothing, and the stored signature then matched reality.
- **Tried / results:** First reading was a race (a write landing between the signature read and the load). Instrumenting `_refresh_table` disproved it: the loss is deterministic, not timing-dependent - `>= NULL` can never select rows, so the incremental path is invalid whenever the cutoff is NULL.
- **Fix:** `old[-1] is None` forces a full load. A NULL cutoff cannot select rows, so the incremental path is never valid there. The `sig == old` early return still short-circuits a genuinely empty table, so an empty archive does not re-scan on every call.
- **Verified:** `tests/unit/test_index_signature.py` - one deterministic test (build on an empty table, write one row, assert it is indexed) and the concurrent-writer test (0 losses in 25 runs). Full backend suite 561 tests, OK (skipped=2).
- **Dependencies:** none; read/write of the index only, no run needed.
- **Related:** OF-173 (the freshness signature), OF-176 (the ranker), and the empty-snapshot window (`docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`) - all three are the same failure class: the retrieval layer answering confidently from a state it has not actually checked.
- **Next action:** none. This is closed; the divergence-2 gate it unblocked now passes.

## OF-179 - A cold index build runs out of memory, so every query answers SEARCH UNAVAILABLE

- **Status:** FIXED 2026-11-18 (`455a625` ceiling, `a7ed8d5` permanent shape, Littlebird-endorsed)
- **Classification:** product failure / retrieval unavailable
- **Hypothesis / established cause:** `VectorIndex._refresh_table` computes a freshness signature before it loads a table. For transcripts the signature includes `count(*) FILTER (WHERE json_exists(chunk_spans, '$[0].method'))`, and that scan of 38,114,203 bytes of spans across 840 complete transcripts needs ~169 MiB of operator memory. On a live Core whose buffer pool already held cached blocks, the allocator reached 237.1 MiB of a 244.1 MiB ceiling and the next 16.0 MiB allocation failed. `snapshot()` evicts and retries once on OOM, but eviction frees buffer blocks, not operator memory, so the retry failed identically and `IndexUnavailable` was raised with no earlier snapshot to serve.
- **Evidence:** `docs/INDEX-OOM-EVIDENCE.txt` - the exact stderr, the `duckdb_memory()` tag breakdown (`pool=68.0 MiB/244.1 MiB; BASE_TABLE=66M ART_INDEX=2M` against a 237.3 MiB allocator total), the byte-identical-copy control build that succeeds (14.7 s, 62,589 chunks, 2,155 sources), and the post-fix `/v1/diagnostics` numbers.
- **Tried / results:** Evict-then-retry (already in `snapshot()`) does not help - the retry OOMs at the same statement. The archive is not the cause: the same build succeeds on a byte-identical copy in a fresh process with the old 256 MB config. Raising the ceiling to 512 MB makes the build complete and leaves the pool at 237.7 of 488.2 MiB, i.e. the old ceiling was below the build's steady-state footprint.
- **Fix (operational):** `db_owner.py` `memory_limit` 256MB -> 512MB, one constant, no protected file. `tests/unit/test_db_resources.py` now asserts against the configured ceiling instead of a literal.
- **Fix (permanent, `a7ed8d5`):** Littlebird endorsed all four candidates. The backstop is now `COALESCE(sum(length(CAST(chunk_spans AS VARCHAR))), 0)` - same intent, no JSON parse, and `COALESCE` keeps an all-NULL column at 0 instead of NULL. A freshness check now evicts the pool first when the pool holds >75% of the ceiling (`_EVICT_AT`); unconditional eviction would flush the cache under every search, since `snapshot()` re-checks as often as every 3 s. The warning keeps the exception type, the message and the `duckdb_memory()` tag breakdown - that is what distinguished operator memory from a pinned-block leak here.
- **Verified after the fix (Core restarted 16:32 EST, PID 676):** cold build completes with zero OOM warnings; pool settles at 238.2 of 488.2 MiB; `tools/agent_loop_check.py` PASS (8 refs / 4 kinds, ~4,993 tok); `tools/segment_retrieval_check.py` PASS (a moment at 42:35-43:20 for ~218 tok vs ~7,302 tok for the whole video); backend suite 574 tests OK (skipped=2).
- **Deliberate deviation, on record:** Littlebird said "evict before each table's freshness check"; shipped threshold-gated for the 3-second hot path (see `docs/INDEX-OOM-EVIDENCE.txt`).
- **Dependencies:** none; read-only over the archive.
- **Related:** OF-178 and the empty-snapshot window (`docs/EMPTY-INDEX-WINDOW-EVIDENCE.md`) - same failure class: the retrieval layer unable to serve and saying so only through an error string.
- **Next action:** after one clean backup-plus-build cycle, step the ceiling down 512 -> 384 -> 256 MB and keep the smallest that survives both (Littlebird's condition). One-line follow-up, not built: validate the `method` field on `chunk_spans` at ingest, where a malformed span belongs, instead of on a freshness check.

## OF-181 - No setting on the Settings page could ever be saved

- **Status:** FIXED 2026-11-18 (`6f48a34`)
- **Classification:** product failure / the whole settings surface was read-only in practice
- **Found by:** live verification. Toggling `Include Archived Live Streams` and pressing `Save Settings` then reloading reverted the value, twice. The first reading - "the toggle does not persist" - was wrong; the save never ran.
- **Hypothesis / established cause:** `LlmSettingsCard`'s `NUMBER_FIELDS` declared `short_tweet_batch: max 100`, while `llm.py` ships `short_tweet_batch = 150` and Core serves 150 to the page. The number input was out of range from first paint, so `document.querySelector('form').checkValidity()` was `false` for the entire life of the page. `SettingsView.handleSave` calls `reportValidity()` and returns when the form is invalid, so every Save click was swallowed before a single field was sent. The Save button itself was enabled, which is why the failure looked like a lost write rather than a blocked one.
- **Evidence:** Rendered readback on the installed extension at `#/settings`: `saveDisabled: false`, `saveType: submit`, `formValid: false`, and the failing input was `#llm-short_tweet_batch` with value `150`, `max` `100`, `validationMessage` "Value must be less than or equal to 100". After the fix, the same probe reports `batchValue 150`, `batchMax 500`, `formValid true`.
- **Tried / results:** Confirmed the API was innocent first - `PUT /v1/settings {"channels":{"include_live":false}}` followed by `GET` round-trips correctly, so the value was never reaching the backend. Ruled out the label/field pairing as a separate defect: the checkbox labelled "Include Archived Live Streams" binds `channels.include_live`, and `core.py:525` reads exactly that flag to gate `archived_live` at policy level, so the control does what its label says.
- **Fix:** `max` raised to 500 - above anything Core ships, so the field can never be pre-invalidated by a value the app itself wrote. `tests/.../LlmSettingsCard.test.tsx` gained `accepts the batch size Core ships without invalidating the form`, which renders the card at `short_tweet_batch: 150` and asserts `checkValidity()` is true.
- **Verified:** `LlmSettingsCard.test.tsx` 9/9. Live on the installed extension: form valid, Save enabled, toggle -> Save -> "Settings saved successfully." -> reload -> value persisted; toggled back, saved, reloaded, value restored.
- **Dependencies:** none. UI only plus its test.
- **Related:** OF-182 - the second defect this one was hiding, surfaced the moment Save started reaching the backend.
- **Next action:** none. Any future numeric field bound in `NUMBER_FIELDS` must be >= the value `llm.py` ships, or the whole page goes read-only again.

## OF-182 - PUT /v1/settings returned a different shape than GET, and the interface crashed rendering it

- **Status:** FIXED 2026-11-18 (`6f48a34`)
- **Classification:** product failure / interface crash on the settings page
- **Found by:** the OF-181 fix. As soon as Save could actually run, pressing it raised "Interface error. Open diagnostics - Cannot read properties of undefined (reading 'topic_boxes')".
- **Hypothesis / established cause:** `ConfigManager.load_settings` returns `DEFAULT_SETTINGS` deep-merged with the stored file, while `update_settings` returned the raw stored document. The stored `llm` block carries only the five keys someone once wrote to disk (`api_key`, `enabled`, `model`, `endpoint`, `provider`); every default-only key - all three `layers` prompts and their `request_json` - exists only in the defaults. `SettingsView.handleSave` writes the PUT response straight into `rawLlm`, so `llm.layers` became `undefined` and `LlmSettingsCard`'s `LAYERS.map` threw on `layers.topic_boxes`. The crash unmounted the page one render after a successful save.
- **Evidence:** Direct API proof: `GET /v1/settings` returned `llm` with 19 keys including `layers`; `PUT /v1/settings {"channels":{"include_live":true}}` returned `ok: true` with `llm` stripped to 5 keys and no `layers`. The extension's own `emergency_error` record carried the stack: `TypeError: Cannot read properties of undefined (reading 'topic_boxes')` at `LAYERS.map`, under `<form>`, in `app--HDwUe50.js`.
- **Tried / results:** Checked whether the stored file had simply lost the layers - it had not; `GET` still served them, so only the PUT path was wrong. Checked the lock before reusing `load_settings` inside `update_settings`: `ConfigManager._lock` is a plain `threading.Lock`, so calling `load_settings` there would deadlock. Extracted the merge into `_effective(data)` instead and used it from both.
- **Fix:** `ConfigManager._effective` is now the single definition of "what a client sees"; `load_settings` and `update_settings` both return it. `tests/unit/test_config.py` gained `test_update_returns_the_same_shape_as_load`, asserting `saved == loaded` and that `layers` is present with the same keys in both.
- **Verified:** `test_config` 7/7, plus `tests.unit.test_api_core` and `tests.test_llm_routes` - 49/49 OK. Live after `scripts/restart.ps1`: PUT and GET return **byte-identical** documents, 19 `llm` keys each, `shapes equal: True`. End-to-end on the installed extension: toggle -> Save -> "Settings saved successfully." -> reload -> persisted -> toggle back -> Save -> reload -> restored, with no error banner at any point.
- **Dependencies:** none. `config.py` only, which is not in the protected set.
- **Related:** OF-181 (the defect that hid this one). Both were invisible to the test suite because nothing exercised "save, then render what came back".
- **Next action:** none. The contract worth keeping: a PUT response must be renderable by the client that sent it.

## OF-183 - The Account Mismatch Policy setting changes nothing

- **Status:** OPEN
- **Classification:** product failure / a control that does not exist in behaviour
- **Found by:** the settings-consumer sweep of 2026-11-18. `accounts.background_policy` is saved by Settings, mirrored to `x.background_policy`, rendered as a three-option select - and read by no code.
- **Hypothesis / established cause:** established by exhaustion, not by inference. A repo-wide search (backend, extension source, scripts, excluding `node_modules`, `dist`, `.venv`) finds the key in exactly three places: `DEFAULT_SETTINGS` (`config.py:33`, `:51`), the alias mirror (`config.py:306`), and the interface (`SettingsView.tsx:349-362`, `api.ts:318`). No backend module and no content script reads it. The capture path blocks an account mismatch unconditionally, which the interface itself states in `OnboardingWizard.tsx:76` - "Collection always blocks an account mismatch" - and `worker.ts:1381` returns `X_ACCOUNT_MISMATCH` with no policy branch.
- **Evidence:** The select offers `strict_match` ("Block collection on mismatch"), `warn_only` ("Legacy warn-only setting (mismatches blocked)") and `visible_on_demand` ("Visible on demand (mismatches blocked)"). Two of the three labels say "mismatches blocked", and the third says the same thing in other words, so the control presents three choices that are one behaviour. `SettingsView.test.tsx:61` proves only that the value round-trips through save and reload.
- **Tried / results:** Nothing changed yet, deliberately. Making `warn_only` mean "continue on mismatch" is a capture-behaviour change in the highest-risk path (wrong-account collection) and needs a real run to verify; removing the control is a change to his interface. Both are product-direction calls, so this entry records the defect instead of guessing.
- **Options, cheapest first:** (1) replace the select with a one-line statement of the real behaviour and keep the stored key for compatibility; (2) keep the select but wire `strict_match`/`visible_on_demand` to the existing unconditional block and retire `warn_only`; (3) implement `warn_only` as warn-and-continue and verify it on a real mismatch run.
- **Dependencies:** none to record it. Whichever option is chosen, the key must keep round-tripping so no stored configuration is lost.
- **Related:** OF-026, OF-030 (same class: a saved setting with no consumer), OF-181/OF-182 (the same page's other lies).
- **Next action:** Ask Bharat which option he wants, or take option (1) as the honest minimum if he has no preference. Do not ship option (3) without a real mismatch run to verify it.
