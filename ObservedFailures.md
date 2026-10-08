# Observed Failures

Current-state ledger of app failures. Exists so failure observations survive context compaction; no app-related failure, however small, should ever need re-diagnosing from scratch. Git history is the audit trail; no history narratives in this file.

| ID | Failure (one line) | Status | Verified-to | Next action |
|---|---|---|---|---|
| OF-001 | Core availability unreliable | OPEN | Partial | Capture outage state |
| OF-002 | X stalls without terminal failure | OPEN | Partial | Verify deadline |
| OF-003 | Active progress/errors/Stop incomplete | OPEN | Partial | Diagnose Stop ACK |
| OF-004 | Unexpected manual/scheduled runs | OPEN | Partial | Verify due alarm |
| OF-005 | X capture completeness unverified | OPEN | Partial | Diagnose blank detail |
| OF-006 | Queued false-success → OF-040 | Merged | See OF-040 | See OF-040 |
| OF-007 | Run now dispatch unverified | OPEN | Partial | Verify Run now |
| OF-008 | YouTube pipeline incomplete | OPEN | Partial | Audit transcripts |
| OF-009 | Start backend fails | OPEN | Partial | Verify Start |
| OF-011 | Diagnostics state/errors inconsistent | OPEN | Partial | Observe recovery |
| OF-012 | Evidence gap → OF-005 | Merged | See OF-005 | See OF-005 |
| OF-016 | Counters disagree → OF-035 | Merged | See OF-035 | See OF-035 |
| OF-017 | YouTube partial → OF-008 | Merged | See OF-008 | See OF-008 |
| OF-018 | Thread expansion → OF-005 | Merged | See OF-005 | See OF-005 |
| OF-019 | Observer gap → OF-005 | Merged | See OF-005 | See OF-005 |
| OF-020 | BFCache closes message port | OPEN | Partial | Verify navigation |
| OF-021 | X receiver absent after reload | OPEN | Partial | Verify reload |
| OF-022 | Stop target/ACK → OF-003 | Merged | See OF-003 | See OF-003 |
| OF-023 | Channel Checked Never is stale | OPEN | Partial | Refresh channel |
| OF-025 | Thread/detail extraction fails | OPEN | Partial | Inspect blank detail |
| OF-026 | Policy selection mismatches API | FIXED (live-verified) | Live scoped | Verify policy |
| OF-027 | Handle alias mismatch → OF-030 | Merged | See OF-030 | See OF-030 |
| OF-028 | Library falsely empty/search races | FIXED (live-verified) | Live scoped | Test controls |
| OF-029 | Thread filter/detail incorrect | FIXED (test-verified) | Tests/source | Open thread |
| OF-030 | Settings aliases disagree | FIXED (test-verified) | Tests/source | Verify consumers |
| OF-031 | Schedule fields/validation diverge | FIXED (test-verified) | Tests/source | Verify schedules |
| OF-032 | Stop rejects venv redirector | FIXED (live-verified) | Live scoped | Test pythonw stop |
| OF-033 | Core work blocks health | OPEN | Partial | Measure timeout |
| OF-034 | Cap skips last post | FIXED (test-verified) | Tests/source | Verify checkpoint |
| OF-035 | Status times/counters incorrect | FIXED (test-verified) | Tests/source | Compare counters |
| OF-036 | Parent metadata misidentified | FIXED (test-verified) | Tests/source | Compare parent |
| OF-037 | Empty threads falsely complete | FIXED (test-verified) | Tests/source | Read repaired rows |
| OF-038 | Semantic thread negatives fail | OPEN | Partial | Expose similarity |
| OF-039 | Library remains offline on recovery | FIXED (test-verified) | Tests/source | Verify recovery |
| OF-040 | Queued saves/replays miscounted | OPEN | Partial | Correlate replay |
| OF-041 | Article body blank/preview complete | OPEN | Partial | Fix article body |
| OF-042 | Background rendering/cancel failure | OPEN | Partial | Verify background |
| OF-043 | Show more stale/recycled post | FIXED (test-verified) | Tests/source | Verify Show more |
| OF-044 | Video/source settlement confused | FIXED (test-verified) | Tests/source | Observe loader |
| OF-045 | Timeline exhausts prematurely | FIXED (test-verified) | Tests/source | Verify 200items |
| OF-046 | Thread bottom settlement expires | FIXED (live-verified) | Live scoped | Verify long thread |
| OF-047 | Minimized notifications entry fails | OPEN | Partial | Verify window entry |

## Mandatory update protocol

Purpose, kept in the file header: this ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch.

- Capture trigger: the moment you observe any app-related failure, however small, record it in this file before moving to anything else. This is mandatory.
- The file is EDIT-IN-PLACE. A new observation about an existing failure updates that failure's fields directly. Never append dated update subsections. Never create a second entry for a known failure.
- New failure = new entry with the next stable sequential ID (OF-0NN) and an Index row. Nothing else ever appends to the bottom of the file.
- Entry contract. Every entry always shows, each in its named field: (1) Status; (2) Hypothesis / established cause; (3) Evidence; (4) what has been tried, with results; (5) what has not yet been tried, if anything; (6) Dependencies; (7) the single smallest Next action. When a new observation changes none of these, it does not belong in this file.
- Hypothesis discipline: always state the current best hypothesis the evidence supports, never stronger. Revise it in place the moment new evidence arrives. Never promote a hypothesis to a confirmed cause without evidence. When a hypothesis is superseded, replace it with the new one and mention the superseded one in a single line (the full prior text is in git history).
- Preserve NOTRUN and BLOCKED wherever live evidence is absent. A passing code or fixture test never establishes live behavior.
- Every observation is classified exactly once: product failure, user-reported, or tool/sandbox-only verification blocker. State it in the right field; do not re-disclaim it elsewhere.
- Link related observations rather than multiplying root causes. One underlying failure keeps one entry; use the Related field and stable IDs to connect them.
- Include enough source paths, run IDs, and identifiers for a future session to resume without reconstructing prior diagnosis.
- Record results, not intentions. No "pre-retry" or "about to try" entries; update the entry after the result exists.
- Git history is the audit trail. Never preserve narration inside this file to prove what was done; commit messages do that.
- Keep the existing git commit discipline: update and commit the relevant entry as part of the same change as the code it describes.

## OF-001 - Core availability and durable startup
Status: OPEN
Hypothesis / established cause: Intermittent exits unexplained; battery policy was a separate proven gap.
Evidence: Repeated absent port3010; one task start needed78sec; later wrapper4104→8956→20196 proved task ancestry despite earlier no-listener snapshot. Exact: Access is denied; DatabaseLockError (not proof of a second owner).
User-reported: Earlier report unverified.; refs: 00:03:52,00:07:55,00:43,00:43:04,00:43:59,00:44:03,00:46,01:39:16,01:44:05,04:00,05:30,08:04:49,08:16,08:16:08,0ac80e4,15ccbb7,16:16,16:16:44,16:16:55,16:18,16:20,16:50:33,16:51:44,16:54:22,17:29:15,17:34:35,2026-09-20,2026-09-23,2026-09-24,2026-09-24T01:42:27+05:30,2026-09-24T16:16:44-04:00,2026-09-25,2026-09-25T00:41:32.073222+05:30,2147943467,21:11:27,22:10,22:10:28,22:10:40,22:10:51,22:11:02,22:11:13,22:11:24,22:11:35,22:11:46,22:12,22:12:19,22:12:42,23:39:13,23:41,23:41:11,23:41:25,23:54:05,23:54:08,2dec7a1,d2492c8,data/errors.log,docs/LIVE-CORE-RESTART-EVIDENCE.md,e004827,run_20260923_195943_5ff3d3,run_20260924_181302_1f68fb,scripts/install-startup.ps1,scripts/start.ps1,scripts/stop.ps1.
Tried: Battery flags false in task and installer; safe stop identity guards added; sole task-start recovery observed.
Unverified: Reboot/logon, battery transition, unexpected-exit recovery and PT72H behavior NOTRUN.
Next: Capture next outage process/task state.
Dependencies: None

## OF-002 - X stalls without terminal failure
Status: OPEN
Hypothesis / established cause: Orphaned rows lacked terminalization; deadline guard is not stall detection.
Evidence: run_20261007_004246_540453 stayed running zero counts; live Stop interrupted it without collector acknowledgement.; refs: 08:14:44.208956,08:36,08:36:12.573736,12:24:44,2026-09-24T08:35:51.499666+05:30,2026-09-24T08:36:03.982109+05:30,20:42:46,21:51,22:40:31,22:44:27,22:46:42,docs/LIVE-INTERACTION-CHECKS.md,docs/X-LIVE-FAILURE-CHECKS.md,run_20260923_064531_6cd6b8,run_20260923_171031_bb2854,run_20260924_024444_cb63e9.
Tried: 30sec watcher expires X after30min+5min allowance with X_COLLECTOR_LOST; two temp-DB tests PASS.
Unverified: Live deadline expiry, finer stall detection and offline terminal recovery NOTRUN.
Next: Verify actual deadline failure.
Dependencies: Bounded live stale-run case

## OF-003 - Active progress, failure visibility and collector Stop
Status: OPEN
Hypothesis / established cause: Capture errors reported but traversal continued;5468003 stops on first.
Evidence: V9 run_20261007_090849_714612 four X_CAPTURE_FAILED errors visible HTTP/UI before actual Stop05:26:27; interrupted123updates, collector_stop_acknowledged:false. Prior V7 partialthread2106847718639632443 committed while errors=[] at steps445-530, processed85→101; later queued cause masked.; refs: 00:18,00:21,00:21:17,00:22,00:24:49,00:25,00:39,00:39:58,00:41:18,00:41:47,00:42:58,00:44:19,00:45:21,00:46:04,00:46:06,01:24,01:25,01:27,108426d,12:41,1511c6f,2026-09-24T00:34:57.670569+05:30,2026-09-24T01:23:43,2026-09-24T01:24:10,2026-09-24T23:43:02.5241+05:30,51ef401,590c679,93d48c3,CANCEL_RUN,ERR_BLOCKED_BY_CLIENT,START_X_COLLECTION,STOP_X_COLLECTION,be142e7,c5e50a1,d184569,data/settings.json,extension/src/content/x.ts,extension/src/messages.ts,extension/src/ui/components/DiagnosticsView.tsx,extension/src/worker.ts,run_20260923_190457_b00f40,run_20260924_181246_08595d,run_20260924_181246_bdd092. Exact: Recent Error Logs: No recent errors logged in runs.errors. (historical, mapped in OF-011).
Tried: 95970de exact-run STOP; b53a40b X_CAPTURE_ERROR→worker→/v1/runs/{run_id}/capture-errors, deduplication, partial-root resolution guard; Fixtures PASS.
Unverified: V9 ACKfalse; v10 CANCEL_RUN ACKtrue/stop_acknowledged and owned window removed; parent callback ACKfalse. Broader Stop/stall gates OPEN.
Fix: 5468003 stops first error;4 FAIL-before/PASS-after cases;48tests PASS. Live run_20261007_102814_74a426 failed1/examined1/saved0; owned window closed (docs/X-FIRST-FAILURE-LIVE.json).
Next: Verify natural blank failure and stalled-scroll Stop.
Dependencies: Matching installed worker/Core; Related OF-002, OF-040, OF-041

## OF-004 - Unexpected manual runs and scheduled overlap
Status: OPEN
Hypothesis / established cause: Alarm defaulted to manual; specific historical event origin unknown.
Evidence: User ruled out Run now clicks for run_20260923_171031_bb2854 and subsequent distinct rows; old build remained loaded.
User-reported: Earlier report unverified.; refs: 00:34:57,01:23:43,01:24:10,01:31,08:06:11,08:14:44,2026-09-24T01:27:03.063931+05:30,2026-09-24T01:27:07.711916+05:30,2026-09-24T01:29:43.952223+05:30,2026-09-24T01:31:52.659185+05:30,ALARM_PREFLIGHT_RETRY,ALARM_SCHEDULE_CHECK,backend/tweet_intelligence/core.py,backend/tweet_intelligence/mcp_server.py:get_sse_app,config/package.json,config/vite.config.ts,docs/AGENTS.md,extension/src/api.ts,extension/src/api.ts:240-246,extension/src/worker.ts:329-336,tests/unit/test_api_core.py::test_manual_x_run_finish_failed_persists_error_and_rejects_unsupported_runs.
Tried: 0ac80e4,712818c,751a384,f3588cb scheduled collector/finish; active-X guard SCHEDULED_X_ACTIVE_RUN preserves date; Tests/build PASS.
Unverified: Actual alarm provenance, scheduled/manual race and strict15-minute/five-check/same-attempt date behavior NOTRUN.
Next: Verify due alarm/no overlap.
Dependencies: X-first order

## OF-005 - X capture completeness and navigation reliability
Status: OPEN
Hypothesis / established cause: Multiple capture/lifecycle gaps; aggregate PASS claims inadequate.
Evidence: F4 PASS conflicts with entered_thread_status:false/thread delta0. User reports detail/expansion misses.
User-reported: Earlier report unverified.; refs: 00:10,08:38,08:38:16.735714,08:38:29.285216,08:40,08:40:19.875833,09:25:37.500Z,09:25:57.672Z,09:26,09:26:33.457Z,09:27,09:28,2102814245230416280,2102823504680812565,data/x_live_observation_evidence.json,run_20260924_030816_c04a58.
Tried: V9 interrupted123updates;≥200 NOTPASSED; docs/X-BACKGROUND-V9-RESULT.json; cap220/checkpoint bypass retained.
Unverified: ≥200 unique timelineitems in one observed run; all blocker classes and final checkpoint-stop behavior OPEN.
Tool-only: V13 read timeout/stopped2updates: docs/X-LIVE-V13.jsonl.
Cause: V14 quoted Show this thread ignored (no-href role=link); root2107985325238960530 saved without quote.
Fix: Quote control + member verification;57tests/build PASS.
Next: Live verify quote, then articles/200items.
Dependencies: OF-020,OF-025,OF-040–OF-047

## OF-006 - See OF-040

## OF-007 - Run now inert report / dispatch acceptance
Status: OPEN
Hypothesis / established cause: Inert report unverified; later clicks dispatch actual runs.
Evidence: Initial inert behavior was inherited report without concrete click; later real clicks created X and YouTube run IDs.
User-reported: Earlier report unverified.; refs: 136254e,4ec0bbc,61a49d8,76cb00b,9c4148f,dacc399.
Tried: Real extension runs exercised; receiver failures separately tracked OF-021.
Unverified: All Run now paths NOTRUN.
Next: Verify popup/app Run now.
Dependencies: OF-021; X-first order

## OF-008 - YouTube channel, transcript and persistence pipeline
Status: OPEN
Hypothesis / established cause: Aggregate activity lacks complete item-level persistence proof.
Evidence: run_20260924_030816_c04a58 partial:12 complete/8 BLOCKED; @MitchellKeller_ channel UCCGG9j6abrpdKNgKlMBh6Ag persisted.
User-reported: Earlier report unverified.; refs: 08:44:19.637366,08:47,08:47:06.323591,09:25:00.621395,09:25:11.893467,09:25:14.801221,2d9166a,ee2322e,run_20260924_035500_ca80d2.
Tried: 172342b,25eb406,aee920c,e8d16ec backend fixes; later four-channel run reported four complete transcripts; limited parent/cues/chunk/vector readback recorded.
Unverified: All videos/parents/chunks/embeddings/reboot/retrieval negatives NOTRUN.
Next: Audit channel parent/chunks.
Dependencies: OF-023

## OF-009 - Extension Start backend fails
Status: OPEN
Hypothesis / established cause: Host missing, then launch timed out; second cause unknown.
Evidence: Start backend: Specified native messaging host not found; later The bundled launcher did not finish within20seconds; health refused.; refs: 03:48:23.
Tried: Approved per-user registration made host discoverable; later click still timed out.
Unverified: Absent-Core Start roundtrip and durable startup NOTRUN.
Next: Verify absent-Core Start contract.
Dependencies: X idle; no duplicate daemon; Related OF-001

## OF-011 - Diagnostics stale connection and errors display
Status: OPEN
Hypothesis / established cause: Wrong items mapping/missing-time fallback fixed; stale-state lifecycle open.
Evidence: 56 unresolved errors/5 API items versus empty UI; live retest after735258a displayed5 matching rows;27ae86d showed Time unavailable.; refs: 00:50,00:51,01:10,01:14,08:26,08:30,09:56:07,1790311823115,2026-09-24T08:24:16.612306+05:30,2026-09-25T04:50:23.115Z,CAPTIONS_DISABLED,MANUAL_RUN_FAILED,NO_MATCHING_LANGUAGE,src/api.test.ts. Exact: /v1/errors; ApiClient.getErrors; db.status=error.
Tried: Mapping and honest timestamp fallback FIXED(live-verified); export5813bytes parsed with same5 errors.
Unverified: Occurrence times unavailable; lifecycle polling NOTRUN.
Next: Observe natural connection recovery.
Dependencies: X must be idle

## OF-012 - See OF-005

## OF-016 - See OF-035

## OF-017 - See OF-008

## OF-018 - See OF-005

## OF-019 - See OF-005

## OF-020 - Same-page navigation closes X message port via BFCache
Status: OPEN
Hypothesis / established cause: Navigation correlated with persisted pagehide/message-port closure.
Evidence: run_20260924_052128_27df03 failed MANUAL_RUN_FAILED: The page keeping the extension port is moved into back/forward cache, so the message channel is closed.; refs: 04:23:01.936Z,09:33:59.093232,09:36:12.309Z,09:36:12.885297,09:36:15.295892,09:37:50.648,09:39,09:39:20.057,09:52:50.785995,09:53,09:53:01.852387,09:53:03.580809,09:53:08.006099,09:54,10:30:49,10:30:49.323864,10:34,10:34:01.234,10:34:07.382,10:34:07.444,10:34:07.464,10:34:07.937107,10:34:07.961,10:34:08.199,10:34:08.203,10:34:43.283,10:35:09.516261,10:35:47.453,10:35:49.464,10:36,10:36:09.468,10:36:17.220518,10:51,10:51:27.999,10:51:28.062,10:51:28.702564,10:51:29.121,10:52:19.665,10:52:19.844,10:52:20.512,10:52:21.292413,10:54:58.424,10:55,10:55:42.433,1549333,2026-09-24T04:23:01.899Z,2102059173425086626,2102823501597974845,2102833386947793355,2102847299432993107,2102853990257979535,a49707ae4432717324d5e0ef8835c1ed0a33e062,d29cd73,docs/X-BFCACHE-CLICK-TRACE-2026-09-24.json,docs/X-BFCACHE-PROBE-2026-09-24.json,docs/X-LIVE-OBSERVATION-2026-09-24.jsonl,run_20260924_040612_40e546,run_20260924_040612_4b94c6,run_20260924_042301_052a86,run_20260924_043557_6384c1,run_20260924_050407_6b8a0d,run_20260924_050407_defbab,run_20260924_052128_885bfb. Exact: No active X account detected. Please log in.
Tried: Separate canonical detail tabs keep timeline mounted; lifecycle trace79events/27samples maxgap2.211sec; later successful thread flow scoped.
Unverified: Full traversal/recovery OPEN.
Next: Verify wide navigation/cleanup.
Dependencies: OF-005,OF-025

## OF-021 - X content receiver absent after reload
Status: OPEN
Hypothesis / established cause: Reloaded document receiver/retry dispatch failed; historic cause unknown.
Evidence: run_20260925_025243_64fd07 failed X_DISPATCH_RETRY_SEND_FAILED; earlier Could not establish connection. Receiving end does not exist.; refs: 10:03:54,10:04:37.341,10:05,10:05:57.622557,10:05:57.929697,10:06:34.190,10:06:54.205,10:07,10:07:12.279,10:18,10:18:12.727,10:18:25.530,10:18:27.671,10:18:29.552,10:18:54.879Z,10:19:03.875,10:20,2026-09-24T22:35:43.992949-04:00,2026-09-24T22:36:23.708155-04:00,2026-09-24T22:36:24.284653-04:00,2026-09-24T22:36:27.331295-04:00,2026-09-24T22:36:36.092311-04:00,2026-09-24T22:36:37.532557-04:00,2026-09-24T22:50:58.041146-04:00,2026-09-24T22:52:19.113843-04:00,2026-09-24T22:52:43.020237-04:00,2026-09-24T22:52:43.390235-04:00,2026-09-24T22:52:43.443839-04:00,2026-09-24T22:52:47.824048-04:00,2026-09-24T22:53:31.719497-04:00,2026-09-25T02:52:43.532Z,22:35,22:37,22:50,22:53,5cbbc4d,docs/X-POSTFIX-LIVE-OBSERVATION-2026-09-24-RUN2.jsonl.,docs/X-POSTFIX-LIVE-OBSERVATION-2026-09-24.jsonl.,run_20260924_043557_481de3,run_20260925_023623_10f2f1,run_20260925_023624_9b390a. Exact: X collection dispatch failed at retry_send (X_DISPATCH_RETRY_SEND_FAILED).
Tried: Standalone classic content bundle and recovery build implemented; current injected collector runs.
Unverified: All reload/reinjection/stale-coordinator boundaries NOTRUN.
Next: Verify reload dispatch after idle.
Dependencies: X idle

## OF-022 - See OF-003

## OF-023 - Channel Checked Never after successful Add
Status: OPEN
Hypothesis / established cause: Channel UI row stale against successful-check API timestamps.
Evidence: @MitchellKeller_ Add grew channels3→4; GET last_checked_at/last_full_success_at2026-09-25T01:04:11.320131+05:30 versus UI Checked: Never.; refs: 01:02,01:05,2026-09-25T01:04:18.923044+05:30,2026-09-25T01:04:57.038484+05:30,ASCII,scripts/{id}.
Tried: Resolution/persistence live verified; aggregate videos60→63/transcripts46→49 not item attribution.
Unverified: Row refresh/channel transcripts NOTRUN.
Next: Refresh row against channel API.
Dependencies: OF-008

## OF-025 - Canonical thread/detail extraction and identity
Status: OPEN
Hypothesis / established cause: ExpectThread rejected; snapshot insertion order was wrong.
Evidence: V9 nine failures before Stop: No active X account detected. Please log in.; DETAIL_EXTRACTION_FAILED/content_response/response_ok:false, while originalnotifications retains Bharat/@OverTimeBharat; current detail blank/cards0, logout during the earlier blank shell unproven; later signed-in probe confirmed. run_20261007_024206_b8c5f0 falselycomplete root2107471444917809292 with anytime2107549415603130609 instead of2107501666916319233.; refs: 00:01,00:04,00:05,00:05:04.024,00:05:16.794,00:05:17.370,00:05:23.424,00:05:45,00:05:45.427,00:05:56.642660,00:06,00:06:12.866667,00:06:12.867,00:06:20.305,00:12,00:13:10.568922,00:13:29.917,00:13:47.112,00:13:47.538,00:14,00:14:00.817,00:14:15.572,00:14:25.650381,00:14:27.507,00:14:27.507112,00:34,02:16:21.632Z,02:16:25.755Z,02:16:26.462Z,02:17:38.676Z,03:49:38.630Z,03:49:40.640Z,03:49:43.633Z,03:49:45.641Z,03:49:46.625Z,03:50:04.190Z,04:04:55.069Z,04:04:57.629Z,04:04:59.909Z,04:13:20.652Z,04:13:23.632Z,04:13:25.330Z,2026-09-24T22:16:25.509Z,2026-09-24T22:16:25.600682-04:00,2026-09-24T22:17:15.886160-04:00,2026-09-24T22:18:26.639824-04:00,2026-09-24T23:14:38.279786-04:00,2026-09-24T23:15:57.327239-04:00,2026-09-24T23:15:57.854931-04:00,2026-09-24T23:15:58.087335-04:00,2026-09-24T23:16:48.275405-04:00,2026-09-24T23:17:12.479710-04:00,2026-09-24T23:49:25.491725-04:00,2026-09-24T23:49:46.421356-04:00,2026-09-24T23:50:40.647018-04:00,2026-09-24T23:50:47.3052513-04:00,2026-09-25T00:04:43.552714-04:00,2026-09-25T00:04:59.747755-04:00,2026-09-25T00:12:17.389725-04:00,2026-09-25T00:13:25.191320-04:00,2026-09-25T03:15:58.268Z,2103195524778356827,2107476199949955312,22:16,22:18,22:18:26,23:14,23:15:58.087335,23:15:58.268,23:17,23:17:12.6177397,23:22,23:30:17,23:31:04,23:36:58,23:37:59,23:49,23:49:45,23:50,23:50:04.190Z,23:50:47.3052513,23:50:54,23:57:13,23:59,38:58,43:05,ACCOUNT_MOUNT_TIMEOUT_MS,DETAIL_EXTRACTION_EXCEPTION,DETAIL_EXTRACTION_FAILED,DETAIL_MESSAGE_FAILED,DETAIL_SENDER_URL_MISMATCH,EXTRACT_X_DETAIL,TWEET_NOT_FOUND,docs/extensions/reference/runtime#type-MessageSender,extension/src/content/x.test.ts,extension/src/detailResponse.test.ts,extension/src/worker.test.ts,run_20260925_021625_07d62a,run_20260925_021625_7bf455,run_20260925_031557_fb918d,run_20260925_034946_54732e,run_20260925_040459_cc9fc2,run_20260925_041325_dad4ae,run_20260925_041325_e2c1bc,run_20261007_023833_8cbe42,scripts/assert-content-scripts.mjs. Exact: Thread 2103195524778356827 has 1 mounted posts, but no verified end-of-thread signal; marking it partial and not saving it.; dispatch_error_message=The temp X detail tab did not finish extraction within 30 seconds.; detail_code=DETAIL_SENDER_URL_MISMATCH; dispatch_error_name=Error.
Tried: Exact IDs/authenticated sender; explicit rejection privacy;40sec deadline; neighbor-order merge and targeted revision1 invalidation. Fifth scoped run correct3members/direct pages/vectors.
Unverified: V11 run_20261007_101510_4cd786 stopped32updates on blank2107478707522941133 at10:19:05.354465Z; viewport650/body128/cards0, detachnone; docs/X-BACKGROUND-V11-RESULT.json. V9 same failedURL2106107972846063850 later loaded4cards/signed-in; transient mount/network/resource cause UNKNOWN.
Next: Observe page lifecycle; do not raise8s preflight. Secondary-tab extraction PASS: docs/X-SECONDARY-DETAIL-V11.json.
Dependencies: docs/X-BACKGROUND-V9-RESULT.json; docs/X-BLANK-DETAIL-DIAGNOSIS-V9.json; failing IDs2106107972846063850@2026-10-07T09:24:59.979714+00:00,2106103174117347630@09:25:08.965867,2106039963846578340@09:25:19.633060,2106061667935334753@09:25:28.306990; Related OF-036,OF-037,OF-042,OF-046

## OF-026 - Settings policy shows wrong persisted selection
Status: FIXED (live-verified)
Hypothesis / established cause: Select lacked persisted visible_on_demand option.
Evidence: 5209ebd live Settings displayed Visible on demand; unchanged Save preserved both policy aliases.; refs: 01:04,01:25:30. Exact: Strict Match (Block collection on mismatch).
Tried: Matching option/type/test; live unchanged save/readback PASS.
Unverified: Alternate-policy behavior and downstream mismatch enforcement NOTRUN.
Next: Verify alternate-policy consumer.
Dependencies: X-first order

## OF-027 - See OF-030

## OF-028 - Library search falsely empty / overlapping responses
Status: FIXED (live-verified)
Hypothesis / established cause: Silent errors became empty results; overlapping requests lacked ownership.
Evidence: UI0 versus Core166/50 at01:32; latest-build live retest at01:48–01:49 showed50cards/166items and matching first IDs.; refs: LIBRARY_REQUEST_FAILED,LIBRARY_RESPONSE_INVALID,SEARCH_FAILED,UNCONFIRMED.
Tried: Explicit safe load errors and latest-request identity; regressions PASS; Arthur Brooks Search/Enter/All/Tweet scoped live checks.
Unverified: Other queries and error/race live cases NOTRUN.
Next: Complete remaining Library controls.
Dependencies: OF-029,OF-039

## OF-029 - Thread filter returned Tweet results / empty detail
Status: FIXED (test-verified)
Hypothesis / established cause: No thread-table search; empty members erased detail fallback.
Evidence: Arthur Brooks thread and tweet exact same50 IDs; first2102847704296509842 kind=tweet, thread GET404.; refs: 01:50,src/library.test.tsx.
Tried: Stored thread-only candidates; b2350e6 detail fallback when members[]; in-memory search/detail tests and build PASS.
Unverified: Updated stored-thread filter/detail sequence live retest NOTRUN.
Next: Open real stored thread.
Dependencies: OF-037,OF-038

## OF-030 - Settings account/channel aliases disagree
Status: FIXED (test-verified)
Hypothesis / established cause: Deep merge retained stale legacy copies.
Evidence: Expected handle save changed only accounts; Shorts false changed only channels; user baseline restored..
Tried: ConfigManager UI-side precedence mirrors handle,policy,max-posts,languages,Shorts,live,max-videos; three API tests PASS.
Unverified: Live alias retests and runtime Shorts/live/language/policy filtering NOTRUN; consumers previously absent.
Next: Verify runtime preference consumers.
Dependencies: OF-027; X-first order

## OF-031 - Settings schedule diverges from scheduler / invalid input
Status: FIXED (test-verified)
Hypothesis / established cause: UI fields missed scheduler; invalid/null values silently reset defaults.
Evidence: Scheduler reads separate x_time/youtube_time; UI formerly saved local_hour/local_minute/time_zone; null schedule erased prior values.; refs: 00:00,08:20,09:30,24:00,backend/tweet_intelligence/scheduler.py.
Tried: Separate HH:MM controls/shared timezone; legacy X-only mapping; INVALID_SCHEDULE rejects invalid/nonobject before persistence; Python/UI tests PASS.
Unverified: Live Settings save/scheduled firing NOTRUN; preexisting malformed stored file still falls back09:00.
Next: Verify live independent due gates.
Dependencies: OF-004; X-first order

## OF-032 - Stop guard rejects Windows venv redirector owner
Status: FIXED (live-verified)
Hypothesis / established cause: Exact venv command used base interpreter image; task stop left child.
Evidence: PID17844 imagebase/commandvenv; Stop-ScheduledTask Ready/267014 while listener persisted; October PID6352 same.; refs: 02:40,19:38:56,2026-10-06,2107458932851524089,21:54,21:54:51,21:59,22:00:10,22:02:51,X_COLLECTOR_LOST,docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl.,run_20261007_020251_3e800b.
Tried: Exact command/port + corresponding venv/base python/pythonw accepted; eight identity fixtures; live stop6352 then sole task-start listener16676 PASS.
Unverified: Background pythonw live stop, reboot durability NOTRUN.
Next: Test pythonw stop when restart needed.
Dependencies: No active X run

## OF-033 - Synchronous Core work blocks health/status
Status: OPEN
Hypothesis / established cause: Sync embeddings/storage blocked async loop; local search import shadowed module.
Evidence: Blocked embedding fixture prevented /health until release; live3sec timeouts while listener16676 stayed alive; earlier10sec HttpClient timeout08:43 recovered08:47, not proof of offline.; refs: 2107471444917809292,2107632449325043955,2107633756609868277,2107634862844686587,22:07:41,TIMEOUT. Exact: The request was canceled due to the configured HttpClient.Timeout of 10 seconds elapsing.
Tried: Sync/threadpool ingestion,status,finish; search import removal; Two regressions PASS.
Unverified: Intermittent2sec status timeouts persist in v7/v9; categorical responsiveness and exact latency cause OPEN.
Next: Localize timeout using batch phases.
Dependencies: OF-040; no healthy-Core restart

## OF-034 - Capture cap skips last allowed post / false overlap
Status: FIXED (test-verified)
Hypothesis / established cause: >=max after increment skipped final post and fabricated overlap.
Evidence: One-post fixture saved0/falseoverlap; fixed source checks before another acceptance then flushes allowed count.; refs: 18:30,19:51,run_20261007_021830_8cbaeb.
Tried: Cap/account fixtures/build PASS; cap3 live reached third ordinary tweet after two thread attempts.
Unverified: Full cap/checkpoint behavior at release and≥200 gate NOTRUN.
Next: Restore/verify checkpoint after wide gate.
Dependencies: cap220/checkpoint bypass

## OF-035 - Status uses wrong states/times/counters
Status: FIXED (test-verified)
Hypothesis / established cause: Wrong success state/schedule/date and worker-ack counters.
Evidence: Overview Last complete Never after successful4 transcripts; Next due02:00 versus X07:00/YT09:30; recapture saved1 with unchanged archive.; refs: 09:25:00.264Z,09:25:01.058421,09:25:50.814807,09:27:14.987698,20:00,run_20260924_035501_9a7540. Exact: Historical discrepancies: saved=22 versus New saved=114; records_processed=10/updated=10; records_processed=12, saved=0, updated=12; items_total/saved/updated/failed=0; records_processed=4/saved=4/updated=4/failed=1. Exact numeric discrepancies: ACLineStatus=1,LastTaskResult=0,LastTaskResult=2147943467,LastTaskResult=267009,TaskState=2,channels_synced=4,items_count=60,items_count=73,items_count=74,items_count=76,items_count=79,items_count=86,items_count=90,items_failed=0,items_saved=0,items_total=4,items_updated=4,need_attention=25,need_attention=30,need_attention=41,need_attention=42,need_attention=44,need_attention=47,need_attention=50,need_attention=52,need_attention=56,new_saved=103,new_saved=113,new_saved=116,new_saved=119,new_saved=138,new_saved=152,new_saved=163,new_saved=166,new_saved=88,pending=0,pending_outbox_count=0,saved=7,scrollY=0,showMore=1,total=166,transcripts_completed=0,transcripts_completed=10,transcripts_failed=0,transcripts_failed=2,unresolved_error_count=0.
Tried: Success lookup, both active runs, actual timestamps/canonical timezone due and committed finish counters; six isolated tests PASS.
Unverified: Reporting/schedule runtime/UI NOTRUN.
Next: Compare terminal counters/UI.
Dependencies: OF-016,OF-040

## OF-036 - Parent identity/date and metadata wrong
Status: FIXED (test-verified)
Hypothesis / established cause: Quote/media anchors used as parent; fabricated dates; missing posted_at.
Evidence: 2107471444917809292 quote March27 preceded parent October6; suffix/query URLs persisted..
Tried: Author-owned canonical parent anchors; unknown date retained; posted_at/flat metrics/quote contract; two regressions/build PASS.
Unverified: General metadata coverage NOTRUN; scoped cap1 run_20261007_024811_c6796e verified parent2107471444917809292 instant2026-10-06T14:02:02Z and3canonicalURLs (archived PROJECT_NOTES.md d807055).
Next: Compare quoted parent date/URL.
Dependencies: Canonical DOM snapshot

## OF-037 - Legacy structurally empty threads show COMPLETE
Status: FIXED (test-verified)
Hypothesis / established cause: Complete rows structurally empty.
Evidence: Five IDs2102536313010520125,2102814245230416280,2102415689307041933,2102833386947793355,2102107618005426459; four lacked Library text/author..
Tried: Targeted empty-complete→partial repair preserves text/rows; UI missing-capture feedback; seven Python regressions PASS.
Unverified: All five current API/UI repair readbacks NOTRUN.
Next: Read five repaired rows over Core.
Dependencies: Core HTTP only

## OF-038 - Thread semantic ranking ignores vectors / noise negatives
Status: OPEN
Hypothesis / established cause: Thread vectors omitted; rank-only fusion still admits weak negatives.
Evidence: Actual paraphrase rank1 keyword_rank=null degraded=false; Antarctic glacial sediment stratigraphy returned same2threads/identical RRF scores..
Tried: Same-model member vectors/matched offsets/incompatible-model guards; isolated positive/orthogonal negative PASS.
Unverified: Actual semantic negative reliability FAIL; positivecosine0.271923/negative0.114098 measured; threshold unchanged; semantic_similarity API field reload NOTRUN; All-filter expansion unfinished (notes d807055).
Next: Expose actual semantic_similarity.
Dependencies: X-first order; no guessed threshold

## OF-039 - Library remains OFFLINE after Core recovery
Status: FIXED (test-verified)
Hypothesis / established cause: Library never received Core recovery transition.
Evidence: After controlled restart header Core Connected while Library OFFLINE/0 without user Search..
Tried: Connected transition refetch preserving query/filter/latest owner; four Library tests/build PASS.
Unverified: Live recovery retest NOTRUN.
Next: Verify offline→online Library recovery.
Dependencies: X inactive

## OF-040 - Queued delivery falsely counted saved / replay counter inflation
Status: OPEN
Hypothesis / established cause: X_BATCH queued counted saved; retries lacked atomic receipts.
Evidence: run_20261007_032015_cd0074 success/saved7 but seven IDB records queued; eventual replay49processed/48updated/saved8 for seven records.; refs: batch_1791343298605_1pic8n4,e459545.
Tried: Atomic originalrecords SHA receipt in runs.coverage, all writes/counts/receipt transaction, embeddings outside lock; queued/committed separate; pre-send outbox durability; rollback/idempotency fixtures PASS.
Unverified: run_20261007_094829_7bff3b queued2 despite committed12773.6659ms; embedding2032.6057ms/lock0.369ms/commit16.2464ms. V7cause/replay gates OPEN.
Fix: 4b82588 separate30s/health8s; live run_20261007_095657_309920 accepted2updates in11804ms/64711bytes.
Next: Verify actualcollector receipts/replay; scopedackPASS.
Dependencies: OF-003,OF-033

## OF-041 - X article preview/blank canonical root falsely complete
Status: OPEN
Hypothesis / established cause: Canonical bypass/absent rich-text extraction: no tweetText; twitterArticleReadView/twitterArticleRichTextView/longformRichTextComponent has body.
Evidence: v9 root2106847718639632443 raw_text=""/clean_text=""/complete at2026-10-07T05:19:18.288880-04:00; five article-media links, full member2107154102635401664; errors[].; refs: 2106847552993689600,23:46,RUN_FINISH_FAILED,run_20261007_034623_3d2743.
Tried: Canonical/standalone DOM: docs/X-ARTICLE-DOM-V9.json; docs/X-UNQUOTED-ARTICLE-PREVIEW-DOM.json.
User-reported: V12 article not opened.
Cause: Quoted article-cover-image/div[role=link] missed;2107924196764586474 stored intro/quote_id:null/article_links:[].
Unverified: Broad article gate; two roots PASS: docs/X-V12-ARTICLE-PIPELINE.json.
Fix: 61d2004 rich-body/Draft/linked records;43tests/build PASS; live10729body/10785parentchars/160blocks,13normalized384vectors each.
Fix: fbc51bf:53tests PASS; live quote11368chars: docs/X-QUOTED-ARTICLE-REPAIR-LIVE.json.
Next: Verify collector→Core articles.
Dependencies: OF-003,OF-046; docs/X-ARTICLE-PREVIEW-DOM.json.

## OF-042 - Background/minimized X rendering / debugger cancellation
Status: OPEN
Hypothesis / established cause: Popup detail tabs land in original minimized window (viewport0); normal window retains them. JS spoof failed; notice dismissal cancels native focus.
Evidence: Native focus1→179 frames/7→37ticks versus0frames/3ticks; user confirmed notice dismissal in run_20261007_044751_262b8f canceled both native sessions.; refs: 2107501666916319233,d3d48fe,docs/X-BACKGROUND-CAPTURE.md,run_20261007_044247_649866,src/+/refs/heads/main/chrome/browser/extensions/api/debugger/debugger_api.cc. tests/build.
Tried: V9 cleanup left original1705396376; nativefocus lifecycle tests PASS; minimized thread3members/source-endtrue.
Unverified: v10 run_20261007_100207_8b3f5d firstdetail2107664952248992183 hidden/zero viewport at10:02:16.948726Z; stopped0items. ≥200 NOTPASSED; no auto-reattach.
Fix: Normal owned window plus misplaced-tab guard;44tests/build PASS. Probe normal1705397079 retained detail1705397081, viewport650/cards1; popup1705397072 returned original1705396376; docs/X-DETAIL-WINDOW-PLACEMENT.json.
Next: Verify installed detail placement then observed200run.
Dependencies: Keep owned collection window unminimized; Related OF-047

## OF-043 - Show more stale node / recycled identity
Status: FIXED (test-verified)
Hypothesis / established cause: Stale text node/recycled post identity accepted.
Evidence: Two fixtures failed: replacement expanded=false; recycling expanded=true incorrectly..
Tried: 9508e78 requery settled current text and compare canonical ID;27 Tests/build PASS.
Unverified: Live replacement/recycling NOTRUN.
Next: Verify actual Show more/storage.
Dependencies: Current run real Show more encounter

## OF-044 - Video spinner and missed settlement false decisions
Status: FIXED (test-verified)
Hypothesis / established cause: Media buffering counted as source loading; settlement deadline ignored.
Evidence: 2107137264488722717 full664chars/noShow more with60x60 videoComponent progressbar; source-loader fixture complete after18sec incorrectly..
Tried: 5d04dc4 ignores only videoComponent/videoPlayer progressbars; requires four stable checks; stronger3sec fixture/27tests/build PASS.
Unverified: Sustained wide-case acceptance remains OPEN.
Next: Observe media versus source loader.
Dependencies: Scoped live exact post recapture664chars/vector384 norm1.0000000228 already observed

## OF-045 - Four seen-card viewports falsely exhaust timeline
Status: FIXED (test-verified)
Hypothesis / established cause: Four seen-only passes ended above real bottom.
Evidence: run_20261007_045509_27fdde ended24unique items at y25956.666+826<32090 with11cards.; refs: 0000000228,56:34,run_20261007_050523_a2fb44.
Tried: b3521c4 requires4unchanged-height bottom observations/no loader; tall-card/stuck-scroll regressions FAIL-before/PASS-after; v7 reached y32000/74records.
Unverified: Full≥200/source-end acceptance OPEN; historical source_end stop_reason null.
Next: Verify ≥200 actual timeline items.
Dependencies: Checkpoint bypass/cap220; Related OF-005

## OF-046 - Thread budget expires during bottom settlement
Status: FIXED (live-verified)
Hypothesis / established cause: 26passes left only one of three bottom checks.
Evidence: V7 root2106847718639632443 source_end=false/bottom_checks1 though two members canonically verified; live retake04b8907 source_endtrue/bottom_checks3.; refs: 2107154102635401664,X_PROGRESS.
Tried: Bounded≤3extra passes only when bottom settlement began; v9 HTTP two-member thread complete/member_detail_verified/source_endtrue/bottom_checks3.
Unverified: Article root blank completeness FAIL separately OF-041; traversal success is limited to exact target.
Next: Verify longer late-bottom thread.
Dependencies: OF-041

## OF-047 - Fresh notifications cannot enter timeline when minimized
Status: OPEN
Hypothesis / established cause: Minimized notifications zero viewport/cards; internal renderer cause unknown.
Evidence: run_20261007_085628_73ad77 zero records: Posts heading missing or timeline not reached. Refusing Home fallback.; refs: X_COLLECTION_FAILED,b53a40b,docs/X-COLLECTION-WINDOW-SPEC-AMENDMENT.json.. docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl.
Tried: Viewport override834x620, restoreunfocused, activewhileminimized failed; fresh focusedfalse popup834x720 mounted15cards/~6sec;590ec5a approved owned popup1000x800+cleanup;47tests/build PASS.
Unverified: V9 interrupted123updates; ≥200 NOTPASSED, unique parent count unavailable; no article-body PASS.
Next: Verify fresh owned-window entry.
Dependencies: Owned window unminimized; Related OF-042

