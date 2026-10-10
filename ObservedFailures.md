# Observed Failures

Current-state ledger of app failures. Exists so failure observations survive context compaction; no app-related failure, however small, should ever need re-diagnosing from scratch. Git history is the audit trail; no history narratives in this file.

| ID | Failure (one line) | Status | Verified-to | Next action |
|---|---|---|---|---|
| OF-001 | Core availability unreliable | OPEN | Start UI/crash recovery | Observe logon/delay |
| OF-002 | X stalls without terminal failure | OPEN | Partial | Verify deadline |
| OF-003 | Active progress/errors/Stop incomplete | OPEN | Partial | Diagnose Stop ACK |
| OF-004 | Unexpected manual/scheduled runs | OPEN | Partial | Verify due alarm |
| OF-005 | X capture completeness unverified | OPEN | Partial | Diagnose blank detail |
| OF-006 | Queued false-success → OF-040 | Merged | See OF-040 | See OF-040 |
| OF-007 | Run now dispatch unverified | OPEN | Partial | Verify Run now |
| OF-008 | YouTube pipeline incomplete | OPEN | Partial | Audit transcripts |
| OF-009 | Start backend fails | FIXED (live-verified) | Live scoped | Continue X |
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
| OF-025 | Thread boundary / blank detail | OPEN | Partial | Verify scoped repairs |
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
| OF-048 | Embedding failure logger crashes | OPEN | Reproduced | Define logger |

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
Status: OPEN (live crash recovery verified; remaining gates NOTRUN)
Hypothesis / established cause: Confirmed startup/configuration defects: old PT72H/no retries; independent short-launcher ownership; native20s versus launcher60s wait; full build deleting native host; null child exit code reported as success. Exact older unexplained disappearances remain unattributed. Windows configured retries did not fire in the observed >2-minute window; explicit managed child recovery replaces reliance on them.
Evidence: docs/CORE-RELIABILITY-CHECKS-OCT09.md/json. Verified idle1908 termination → logged exit=-1 →15s delay → child8852/ready listener21744, without manual task restart. HTTP391 X/74 YouTube and471/106/0 counters unchanged. Native framed START ready37.609s, invalid origin/action rejected; healthy Background/installer reruns preserve21744.
Tried: Windows-owned Managed task, unlimited duration/battery-safe settings, retained Process.Handle, explicit exit retry loop, persistent user-local lifecycle/stdout/stderr/.previous logs, prompt Background dispatch, native monotonic120s health check, full build host recreation. All edited scripts parse/native compilation PASS. Guarded stop now waits for verified process exit after one residual-socket false failure; next live stop PASS.
Verified current shape: actual absent-Core Start/header/receipt PASS64.384s; native-file cmd child crash recovery PASS (22876→6820, no manual start/count changes). CORE-START-UI-SERIAL-RETEST-OCT09.json and CORE-NATIVE-FILE-RECOVERY-OCT09.json.
Latest delay: deliberate idle maintenance restart launched cmd5948/Core23124 at02:35:38Z; readiness probe exceeded120s, later same PID healthy by02:38:54Z without intervention. Captured stack already idle in Uvicorn: docs/CORE-SLOW-RESTART-OCT10.txt; it does not prove startup cause. Available physical RAM471904KiB is a resource candidate, not a cause.
Unverified: Reboot/logon, battery transition,72h soak, killed supervisor/hung Core, startup delay cause and native failure UI. Persistent startup errors may retry; inspect lifecycle/logs instead of guessing. Direct-file hidden Python now replaces output-drain pipes.
Dependencies: Core is sole liveDB owner; never start a duplicate, inspect archive through HTTP. Stop task before deliberate maintenance stop so its recovery loop cannot race maintenance.
Next: Continue X on healthy23124; if startup delay recurs, sample its live stack during the delay. Do not restart an alive loading child or infer cause from a later idle stack.
## OF-002 - X stalls without terminal failure
Status: OPEN
Hypothesis / established cause: Orphaned rows lacked terminalization; deadline guard is not stall detection.
Evidence: run_20261007_004246_540453 stayed running zero counts; live Stop interrupted it without collector acknowledgement.; refs: 08:14:44.208956,08:36,08:36:12.573736,12:24:44,2026-09-24T08:35:51.499666+05:30,2026-09-24T08:36:03.982109+05:30,20:42:46,21:51,22:40:31,22:44:27,22:46:42,docs/LIVE-INTERACTION-CHECKS.md,docs/X-LIVE-FAILURE-CHECKS.md,run_20260923_064531_6cd6b8,run_20260923_171031_bb2854,run_20260924_024444_cb63e9.
Tried: 30sec watcher expires X after30min+5min allowance with X_COLLECTOR_LOST; two temp-DB tests PASS.
Unverified: Live deadline expiry, finer stall detection and offline terminal recovery NOTRUN.
Next: Verify actual deadline failure.
Dependencies: Bounded live stale-run case

## OF-003 - Run lifecycle, first-failure visibility and Stop
Status: OPEN
Hypothesis / established cause: Backend pause never pauses content; terminal rows can revive. Duplicate coalesced collectors and continued failed-member visits reproduced and guarded in source; installed behavior unverified.
Evidence: Fresh temp-DB audit paused/resumed success into running. worker.ts has no Pause content message. V22 ended interrupted/counts{} with member failure. Existing184 UI tests omit these cases.
Tried: First-member error returns immediately with ID/cause/context; quoted parent preserves it. Duplicate Run now reproduced by second window/dispatch, then collectXRun synchronous ownership guard added. Focused lifecycle regressions pass, including Stop ownership/cleanup; live NOTRUN. Code findings: docs/IMPLEMENTATION-AUDIT-2026-10-09.md.
Unverified: Full live Pause/Resume, duplicate Run now, child-error and stalled Stop NOTRUN.
Next: Verify first-member/duplicate cases through installed collector when correct browser context is available; then actual Pause/Resume boundaries.
Dependencies: Matching build/Profile5; OF-002,025,040,041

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
Hypothesis / established cause: Capture/lifecycle gaps; observer profile verified.
Evidence: F4 false PASS: entered_thread_status:false/thread delta0; expansion misses.
User-reported: Earlier report unverified.; refs: 00:10,08:38,08:38:16.735714,08:38:29.285216,08:40,08:40:19.875833,09:25:37.500Z,09:25:57.672Z,09:26,09:26:33.457Z,09:27,09:28,2102814245230416280,2102823504680812565,data/x_live_observation_evidence.json,run_20260924_030816_c04a58.
Tried: V9 interrupted123updates;≥200 NOTPASSED; docs/X-BACKGROUND-V9-RESULT.json; cap220/checkpoint bypass retained.
Unverified: ≥200 unique timelineitems in one observed run; all blocker classes and final checkpoint-stop behavior OPEN.
Latest entry failure: run_f545f3 stopped0items after Notifications never exposed a new-post source within the existing8s entry wait; visible account/shell/Who to follow, no notification cards. Terminal failed/owned-window cleanup verified; no Home fallback. Network or late source mount unproven. Bounded same-profile render probe found the authentic new-post notification by7.524s; no source click/collector acceptance claim. docs/X-NOTIFICATION-SOURCE-PROBE-OCT10.json. This establishes a working source, not the prior delay cause. Entry timeout unchanged; next exact collector/storage retest. docs/X-CAPTURE-OCT09.jsonl.
Tool-only: V13 timeout/V21 wrong profile; Oct09 premature404 corrected by durable receipt before readback. Run5d52e7 stopped after338polls/45verified roots when an ephemeral DOM Runtime.evaluate timed out8s; Stop acknowledged, active_runs empty, storage ok. Exact live target was not logged, so closure attribution is unproven. An owned temporary-tab closure probe independently reproduced the identical IPC timeout; observer now tolerates it only after Target.getTargets confirms absence, logs live-target failures and bounds DOM reads2s. docs/X-OBSERVER-TARGET-LIFECYCLE-PROBE-OCT09.json. Later9935d0 stopped at16verified roots on exact Session with given id not found.; Stop acknowledged/storage ok. Controlled detached-session/alive-target probe reproduces that exact message: it is not proof of tab closure. Observer now checks actual target absence for every recognized lifecycle variant and stops on live-target session loss; historical broad missing-session ignores removed. docs/X-OBSERVER-SESSION-LOSS-OCT09.json. No200PASS.
Cause: V14/V18 timeline-only quote control lost;2107985325238960530 saved without quote.
Tried: V20 quote→2 verified members→HTTP/vectors PASS: docs/X-V20-QUOTED-THREAD-STORAGE.json.
Evidence: Oct09 run_20261009_161637_1ab1c2 requested parent2108196725764825346 with both expect_thread and expect_quoted_thread=true. Committed HTTP parent had quote_tweet_id=null/quote_id=null; its authored thread saved, quoted Cole Gordon thread absent. Observer lacked a combined-thread quote assertion and did not stop at this loss.
Current cause: Authored-thread early return bypasses quoted resolver; worker canonical member requests drop root quoted-thread intent.
Tried: Combined authored/quoted-thread regression FAIL-before/PASS-after; canonical member request now retains root quote intent and per-member observed quote controls. Seven worker regressions/build PASS. Observer now requires quote identity plus complete related thread before accepting batch. Live repaired case pending.
Evidence: Repaired actual collector6780eb committed parent quote2088654122807603502 and complete2-member quoted thread, canonically verified text hashes; window remained minimized. docs/X-MINIMIZED-COMBINED-THREAD-READBACK.json. Scoped case PASS; ≥200/all variants remains OPEN.
Tool-only: Feature run887dab interrupted because detail target closed during observer detach; Core errors=[]/one committed parent. Observer now tolerates only No session/No target races and still checks subsequent native/Core failures; no app success claimed.
Latest tool-only: ebcee1 stopped18verified roots on targetBC4A4ED6ECF36EF0AC71305CA75E5D03, Mitchell member2108247417636475354, Runtime.evaluate timed out after2s; target presence was checked, so this is not treated as confirmed closure. Stop ACK and Core healthy. Current two-second deadline/DOM-query/render scheduling candidates need an exact-page timing comparison; no collector change or200PASS.
Tried: Exact member in owned same-profile native800px/focus-emulated tab: trivial read0.327s/full observer DOM0.137s/repeat0.048s. Static DOM cost does not explain active-run timeout; transient browser scheduling/navigation remains a hypothesis. Diagnostic observer now allows5s for target Runtime.evaluate and logs every returned read≥2s; all timeouts remain fatal unless target absence is confirmed. This is an experiment, not a verified product fix. docs/X-MITCHELL-OBSERVER-LATENCY-OCT09.json.
Latest: run_5b1df5 verified44 timeline roots/68 exact tweet readbacks, then5s Runtime.evaluate IPC timeout reading extant timeline at step325. Observer stopped run; independent Core health/status~0.1s, active_runs empty. No product capture error or rate limit recorded. Cause unknown; do not increase timeout or reset connection without evidence. docs/X-OBSERVER-TIMEOUT-OCT10.json.
Differential: existing same-profile Home trivial0.198s/full unchangedDOM0.029s; native scripting sameDOM0.031s. Static read cost not established as cause. Observer experiment keeps5s bound/DOM and pins reads through app native scripting, eliminating repeated per-page debugger attach/detach. No product change, permissions or browser-use bypass; cause still unknown. docs/X-TIMELINE-READ-DIFFERENTIAL-OCT10.json.
Native route run_7898ed stopped at22 roots/27 readbacks on No tab with id:1705403424 during an ephemeral detail close. Native Chrome missing-tab variant was not included in existing lifecycle guard. Added only that exact variant; still tolerate solely after raw target enumeration confirms absence, and fail live-target/timeout errors. docs/X-NATIVE-OBSERVER-TAB-CLOSURE-OCT10.json.
Controlled closed-tab probe reproduced exact missing-tab variant with confirmed target absence. Actual run_75f40f native observations remained responsive until real source429 at35roots; no observation timeout. Tool-route improvement scoped only; original timeout cause unproven. Article/200 OPEN.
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
Next: After X, fix fresh scheduled false-success; inspect cancel/disabled/preferences and parent persistence. See independent investigation.
Dependencies: OF-023

## OF-009 - Extension Start backend fails
Status: FIXED (live-verified for absent-Core start and UI recovery)
Established cause: Launcher ownership/time budget and missing shared refresh; parallel receipt reads collided on sole DB lock. Fixed Managed task launch, explicit shared refresh, serialized receipt reads.
Evidence: Actual installed offline Start click 2026-10-10T02:00Z → Starting → sole task-owned Core → header/Diagnostics Connected/current X receipt interrupted matching HTTP after64.384s. docs/CORE-START-UI-SERIAL-RETEST-OCT09.json preserves80 two-second DOM samples and corrects an observer wording predicate; DOM evidence, no video claim. Prior partial clicks retained in CORE-START-UI-OCT09.json and CORE-START-UI-RETEST-OCT09.json.
Tried: Two UI regressions FAIL-before/PASS-after; full production build PASS; real absent-Core click PASS. Historical paused rows remain correctly paused, not rewritten.
Not tried: Reboot/logon and other native failure UI cases remain separate gates.
Next: Continue X; verify startup again only if new evidence contradicts this result.
Dependencies: Exact fixed per-user native origin/task; Related OF-001/033.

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

## OF-025 - Thread conversation boundary and detail completeness
Status: OPEN
Hypothesis / established cause: Verified traversal crossed the semantic Discover more boundary and retained same-author recommendations. An unavailable quoted post in that recommendation then falsely prevented source-end proof.
Evidence: Actual minimized collector run_20261009_165708_afd1a4 stopped after13roots. Thread2108241580364644575 contained authored continuation2108245379980345762 plus unrelated recommended2108302161671008620. DOM heading/cards and quoted tombstone: docs/X-YASSIN-THREAD-BOUNDARY-DOM.json; run observations: docs/X-CAPTURE-OCT09.jsonl.
Tried: Two regressions FAIL-before/PASS-after. Restrict cards and unresolved controls/text to conversation before normalized semantic recommendation heading; require settled source-end observation. Genuine unavailable gap before boundary remains partial. Six focused regressions and production build PASS.
Evidence: Installed minimized run_20261009_171306_1a23bf committed exactly root2108241580364644575/continuation2108245379980345762, complete/source_end_observed/member_detail_verified=true and3settlement checks. Recommended2108302161671008620 excluded. docs/X-YASSIN-BOUNDARY-READBACK-OCT09.json. Scoped boundary PASS; full corpus OPEN.
Evidence: Next actual run42380e stopped before Yassin on2108565524225405242: readyState complete, visible/focused,800px but no text/cards/account for8s; login conclusion was false. Fresh same minimized-page probe mounted account/posts by4s,6cards by8s: docs/X-BLANK-DETAIL-PROBE-OCT09.json. Transient mount cause remains unknown; no rate-limit/login evidence observed.
Tried: Empty shell now reports X_PAGE_NOT_MOUNTED. Worker permits exactly one reload of that same owned URL/tab, keeps native rendering, checks cancellation/route, then propagates repeated failure. Ten focused regressions/build PASS including recovery/repeated failure and first-member fail-stop. Live recovery NOTRUN.
Evidence: 1a23bf stopped at16unique roots/36processed/zero queued when member2108305053131976812 showed X's own Something went wrong. Try reloading. Retry screen; its shell/account mounted but no post. This is a distinct visible mount-error case, not a deleted-post diagnosis. Observer stopped and Core persisted failure.
Tried: Semantic reload-screen detection now returns X_PAGE_NOT_MOUNTED promptly from preflight/detail, applying existing same-tab one-reload limit. Post prose is excluded. Five focused regressions PASS; live screen recovery pending.
Evidence: Minimized run_20261009_184058_e8e6a4 stopped at48verified timeline roots on2108243839601475692: complete document/800px viewport/visible+focused, but body innerText/headings/cards empty across steps355–358. Returned legacy No active X account detected / DETAIL_EXTRACTION_FAILED instead of X_PAGE_NOT_MOUNTED, so the one-reload guard was not used. Stop/terminal observed. Blank detection uses body.textContent, which may contain invisible bootstrap text; this is a candidate, not yet the established live cause.
Confirmed: Fresh exact-page probe had visibleText empty but textContent274890chars at2s, then mounted signed-in post by6s. Invisible bootstrap/noscript text defeated the previous empty-body guard. Bootstrap fixture FAIL-before with the identical login error; rendered-text check plus stripped-script/style/noscript test fallback PASS-after.24focused preflight/worker tests PASS. docs/X-BLANK-PREFLIGHT-PROBE-OCT09.json.
Latest observed: run_20261010_020445_a15cbc failed after11 verified roots/16 exact tweet readbacks on RetentionAdam2108587290528469468. Native minimized viewport remained visible/focused; X rendered Looks like you lost your connection. Please check it and try again. Retry. Existing reload classifier recognizes Something went wrong only; no same-tab recovery occurred. Core stayed healthy and terminal failure/owned-window cleanup completed. Evidence: docs/X-CAPTURE-OCT09.jsonl.
Tried: Exact lost-connection fixture FAIL-before (generic did not mount tweet), semantic paired Retry/error classification PASS-after; seven focused tests PASS4.11s including post-prose exclusions, content build PASS251ms. No new retry policy; existing single same-owned-tab reload remains bounded.
Latest boundary failure: run_de39b8 included fourth thread member2108672599601676407 under root2108705318800871677 despite live Discover more before that older unrelated post. HTTP complete thread includes it; actual Stop ACK/terminal interrupted and owned windows closed. docs/X-LATE-RECOMMENDATION-BOUNDARY-OCT09.json. Established: observed map retains cards first seen before a later heading; exact delayed-heading fixture FAIL-before included103. Remove current out-of-conversation IDs from both map/order once heading arrives; five focused tests PASS4.09s. Observer independently tracks recommendation IDs and stops if any appear in delivered thread membership.
Installed scoped result: run_c4f16a captured exact three real thread members and RetentionAdam,17 exact tweet readbacks/12roots, no Core timeout, then intentional Stop/cleanup. Lost-connection screen did not recur: recovery still fixture-only.
Remaining cascading failure: HTTP thread list now excludes recommendation2108672599601676407, but its tweet row still has thread_id=2108705318800871677. Standalone upsert intentionally preserves known thread links; complete thread replacement must reconcile removed membership without deleting text or affecting partial non-downgrade.
Tried: TempDB complete replacement FAIL-before (removed tweet kept old thread ID), partial non-downgrade PASS. Surgical complete-thread UPDATE clears only rows attached to that thread but absent from its nonempty new ID list. Three tests PASS2.171s, preserving text, retained members, unrelated thread and partial semantics.
Installed proof: run_20261010_024712_190f2a committed three authentic members with complete/source_end/member_detail verification; HTTP removed recommendation now thread_id=null/is_thread_root=false, raw text identical to retained prior response. Actual intentional Stop/terminal and owned-window cleanup observed. Scoped reconciliation PASS; broad200 remains OPEN. docs/X-LATE-RECOMMENDATION-BOUNDARY-OCT09.json.
Latest: run_b991f7 stopped at29 verified timeline roots/41 exact tweet readbacks on2108557531811643725; readyState complete/native800px/visible+focused, no body/cards/headings for15s. Navigation timings changed during blankness, evidence of same-page reload; observer Stop preceded exhausted second8s preflight. No backend timeout. Cause unknown; do not label logout, rate limit or focus failure. docs/X-BLANK-RELOAD-OBSERVATION-OCT10.json.
Independent exact-page probe: a fresh minimized native800px/focus-emulated page remained empty for20s and emitted unhandled ApiError from X Viewer HTTP-429 codes:[1003] at2s. Established cause for this probe is account-bootstrap rate limiting; prior run shares the symptom but did not record network errors, so direct attribution there remains inferential. docs/X-BLANK-RENDER-PROBE-OCT10.json.
Tried: MAIN/document_start listener relays only exact X Viewer HTTP429 to a boolean DOM signal, no payload retention, network interception, new permissions or requests. Existing guard consumes signal, returns actionable RATE_LIMITED before blank retry. Exact guard fixture FAIL-before timeout,9 scoped tests PASS-after incl origin/error exclusions. Production build PASS incl two standalone scripts. Installed run_324c0f stopped in~6s at source entry with explicit RATE_LIMITED/X account HTTP429, persisted failed terminal and closed owned window; no blank reload. docs/X-RATE-LIMIT-LIVE-OCT10.json.
Additional verified defect: existing one-hour RATE_LIMITED guard lived only in the content coordinator and vanished when its owned tab closed. Persistence regression FAIL-before(until=0),21worker tests PASS-after. Worker stores only expiry for the observed Viewer429; later collection requests fail before opening X, and expiry restores ordinary dispatch. Full build PASS. Actual run_75f40f hit Viewer429 at Yassin member after35 timeline roots/53 readbacks; persisted error/failed terminal, owned windows closed. Subsequent run blocked0.585s/no window, after extension reload blocked0.627s/same stored expiry; expiry regression permits ordinary collection again. docs/X-RATE-LIMIT-COOLDOWN-LIVE-OCT10.json. No200PASS.
Tried: One minimized owned document navigated to two canonical posts through ordinary history/popstate; requested identities mounted and performance.timeOrigin stayed unchanged. docs/X-DETAIL-SPA-NAVIGATION-PROBE-OCT10.json. Worker now retains one owned detail tab/focus session, navigates and verifies the exact requested card before extraction, releases on terminal/Stop, preserves recursive canonical member checks.29 focused tests/full production build PASS; installed collector/storage verification NOTRUN pending stored cooldown expiry. This reduces fresh documents; precise X429 request budget/cause frequency is not established.
Latest: Installed run_dd605c retained one minimized detail document across21 verified timeline roots/26 exact readbacks, then requested2108613564487565550 failed navigation identity within8s. Explicit capture error/failed terminal and owned-window cleanup observed; no200PASS. docs/X-DETAIL-REUSE-LIVE-FAILURE-OCT10.json. Cause under investigation; a changed URL alone was correctly refused.
Tried: Failed-run snapshots show exact requested33-character video post already mounted throughout the8s wait. New NAV helper unnecessarily required all page progressbars to disappear; visible incidental-loading regression FAIL-before/PASS-after.33 navigation/worker tests and content build PASS. Separate exact-page probe found tweetPhoto/media and offscreen-reply spinners outside videoComponent/videoPlayer; its NAV recovered, so the failed run's exact spinner is not conclusively identified. NAV now establishes card identity only; extractor retains canonical text/thread/article settlement.
Latest: Installed run_ca512b stopped after5 roots/7 readbacks on mounted short post2108683623679353221: canonical extraction did not settle by source-loading deadline. NAV no longer blocked this page, but exact prior video2108613564487565550 was not reached. Failed terminal/owned cleanup observed. docs/X-CANONICAL-SETTLEMENT-FAILURE-OCT10.json. Global spinner/count settlement is a candidate; no timeout increase or source claim.
Tried: Exact-page minimized diagnostic saw tweetPhoto and inline_reply_offscreen loading; short-post extraction succeeded on that diagnostic, so historical spinner identity remains unproven. The predecessor comparison lacked a completed extraction and is inconclusive. Regression with visible media/reply spinners failed before the fix. Canonical settlement now tracks requested parent text rather than changing reply counts, excludes identified ancillary loaders, and retains unknown source-loader/thread/article guards.59 focused content tests and content build PASS.
Latest: Installed run_c84166 reproduced the same short-post deadline after5 roots/7 readbacks; fix is not live-verified. Capture error, failed terminal and owned cleanup observed. No200PASS.
Cause: Actual installed run_029fdd failure response showed stable_passes0, spinner_visibletrue, text_chars12 and one visible loader inside cellInnerDiv/primaryColumn outside requested post. A separate-cell regression reproduces the deadline (FAIL-before). Single-post readiness now excludes loaders in other cells; parent-cell/unscoped source and thread continuation checks remain.
Verified: Actual run_234de4 stored failed short post2108683623679353221 with exact delivered-text readback while minimized.60 focused tests/content build PASS. At17 roots/22 readbacks, next post2108623273676452064 showed only keyboard-shortcut/See new posts shell and failed NAV8s. Its fresh minimized predecessor-to-target diagnostic mounted within1s, so persistent source failure is not established. Exact previous video still unreached.
Latest: Actual run_f23634 stored both previously failed posts, then stopped on DeanFiacco2108320639744606331 partial thread after44 complete roots/68 readbacks. Root present, continuation loader persisted; no captured source429, only account/settings404. Fresh minimized direct-page diagnostic mounted both authored posts and confirmed source end, but member canonical verification was not part of that diagnostic; resource timing gave no API entries, so network cause remains unknown.
Verified deviation: Real native post-link click carries {key,state:{contextTweetId,fromApp,previousPath}}; helper pushed empty state and null popstate. docs/X-NATIVE-HISTORY-STATE-OCT10.json. Regression FAIL-before. Scoped correction matches observed route state; hypothesis that it contributes to SPA stalls still requires actual collector evidence.
Latest: Installed native-history run_02717f opened new first-timeline article2108794970085744940, scrolled full body and committed complete article/parent. Observer stopped on alleged article text mismatch. Cause verified: observer read absent API content_text; API returns raw_text/text (both9102 chars, SHA256fcd0bb46351dc6321458aa9f43a5121c907415a7acee9dc4a5fd37108690e994), equal to structured blocks joined. Delivered length also9102; original delivered hash not recorded, so exact original equality not retroactively asserted. Observer corrected to compare actual API raw_text/text/blocks against delivered values and record both hashes; no production storage edit.
Next: Actual minimized collector/article exact readback, stalled thread and200; no deadline change.
Dependencies: Matching extension build/Profile5; OF-005,042.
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

## OF-033 - Core responsiveness during storage and logging
Status: OPEN
Established: Blocking synchronous work in async endpoints; status/receipt storage waits; managed output-pipe latency. Neither every historical timeout nor host-pressure contribution is fully attributed.
Evidence: Temp-owner barriers FAIL-before/PASS-after for ingestion, finish, X reads/controls, Channels/Errors and Diagnostics/export. Five responsiveness methods PASS6.055s after current backend fixes. Idle20 paired reads max status1.235s/health0.028s. Collector status8s timeouts persisted on Normal PID21164 before ingestion and during writes; do not label those daemon exit.
Latest decisive evidence: run099ca3 live slow-read stack MainThread logging.flush/Uvicorn access log while inference is on a worker. Second sample at DuckDB cursor creation. Paired40k-line probe: native files2.178s/exit7/all lines; PowerShell output pipes still running10.084s/partial stdout. Native-file Managed launch installed through actual Start backend click. Host601–626MB available/8GB and153–2010pages/sec: pressure remains a candidate, not a proven root cause.
Tried: Synchronous routes execute in worker pool; nonblocking status has explicitly dated verified snapshot or retryable503, receipts503 preserve observer pending batches; task priorityNormal; Managed output directly to native file handles; no duplicate Core/repeated healthy-listener restart. All other retained fixes and detailed measurements: docs/CORE-RELIABILITY-CHECKS-OCT09.md, docs/X-RECEIPT-BUSY-CHECKS-OCT09.md and docs/X-CAPTURE-OCT09.jsonl.
Latest UI: Serialized receipt reads verified through actual offline Start click: shared header and current X receipt agree with HTTP after64.384s; docs/CORE-START-UI-SERIAL-RETEST-OCT09.json. Two UI tests PASS15.28s and final production build PASS.
Next: Verify serialized UI receipts and direct-file collector latency with slow-call stacks, then≥200 traversal. Do not extend timeout or attribute cause from an idle post-failure stack.
Unverified: Categorical responsiveness under all resource states, full busy UI/long soak, every other subsystem's blocking routes. Exact earlier exits remain separate OF-001.
Dependencies: Sole liveDB HTTP owner, task/current child identity, matching installed UI. Related OF-001/009/011/005.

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
Hypothesis / established cause: Quote/media parent/date bugs; quote-root flag omitted.
Evidence: 2107471444917809292 quote March27 preceded parent October6; suffix/query URLs persisted..
Tried: Author-owned canonical parent anchors; unknown date retained; posted_at/flat metrics/quote contract; two regressions/build PASS.
Unverified: General metadata coverage NOTRUN; scoped cap1 run_20261007_024811_c6796e verified parent2107471444917809292 instant2026-10-06T14:02:02Z and3canonicalURLs (archived PROJECT_NOTES.md d807055).
Next: Verify quote root flag; V20 false→regression FAIL-before.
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
Hypothesis / established cause: False saved/receipt gaps; nested-vector binding slow.
Evidence: run_20261007_032015_cd0074 success/saved7 but seven IDB records queued; eventual replay49processed/48updated/saved8 for seven records.; refs: batch_1791343298605_1pic8n4,e459545.
Tried: Atomic originalrecords SHA receipt in runs.coverage, all writes/counts/receipt transaction, embeddings outside lock; queued/committed separate; pre-send outbox durability; rollback/idempotency fixtures PASS.
Unverified: run_20261007_094829_7bff3b queued2 despite committed12773.6659ms; embedding2032.6057ms/lock0.369ms/commit16.2464ms. V7cause/replay gates OPEN.
Fix: 4b82588 separate30s/health8s; live run_20261007_095657_309920 accepted2updates in11804ms/64711bytes.
Cause: Nested-vector binding7529ms/import probes; JSON33ms. Repair preserves FLOAT[384][]: docs/X-V20-VECTOR-BINDING-REPAIR.json.
Next: Live collector batch; independent binding5587.6ms list/11.27ms JSON, exact floats retained. Transcript equivalent pending.
Dependencies: OF-003,OF-033

## OF-041 - X article preview/blank canonical root falsely complete
Status: OPEN
Hypothesis / established cause: Canonical bypass; body uses longformRichTextComponent, not tweetText.
Evidence: v9 root2106847718639632443 raw_text=""/clean_text=""/complete at2026-10-07T05:19:18.288880-04:00; five article-media links, full member2107154102635401664; errors[].; refs: 2106847552993689600,23:46,RUN_FINISH_FAILED,run_20261007_034623_3d2743.
Tried: Canonical/standalone DOM: docs/X-ARTICLE-DOM-V9.json; docs/X-UNQUOTED-ARTICLE-PREVIEW-DOM.json.
User-reported: V12 article skipped.
Cause: Quoted article-cover-image/div[role=link] missed;2107924196764586474 stored intro/quote_id:null/article_links:[].
Unverified: Broad article gate; two roots PASS: docs/X-V12-ARTICLE-PIPELINE.json.
Fix: 61d2004 rich-body/Draft/linked records;43tests/build PASS; live10729body/10785parentchars/160blocks,13normalized384vectors each.
Fix: fbc51bf53tests/quote11368chars: docs/X-QUOTED-ARTICLE-REPAIR-LIVE.json.
Confirmed: Lazy-tail regression returned only initial95char paragraph complete, missing final source paragraph.
Fix: Canonical article scrolls in bounded viewport steps and requires4stable bottom/body/height observations without loading. Full-body presence gets≤30s, missing body retains18s deadline; body length alone cannot close capture.
Unverified: Live installed lazy article source end/storage and broad article corpus OPEN.
Tried: Lazy-end regression FAIL-before/PASS-after; missing marker/deleted body/quoted/direct article cases17PASS, stalled-above-bottom rejection PASS with sufficiently long one-paragraph input isolating failed scrolling (large-DOM fixture had hit real5s timeout).18focused cases collectively PASS; production build PASS. Live pending.
Next: Actual collector article case and HTTP full-body proof.
Dependencies: OF-003,OF-046; docs/X-ARTICLE-PREVIEW-DOM.json.

## OF-042 - Background/minimized X rendering / debugger cancellation
Status: OPEN
Hypothesis / established cause: Historical popup placement/notice dismissal proved for their cases. Oct09 normal viewport708px stayed blank, then native focus detached; current cause unknown because handler discarded reason. No claim of user dismissal for this run.
Evidence: Native focus1→179 frames/7→37ticks versus0frames/3ticks; user confirmed notice dismissal in run_20261007_044751_262b8f canceled both native sessions.; refs: 2107501666916319233,d3d48fe,docs/X-BACKGROUND-CAPTURE.md,run_20261007_044247_649866,src/+/refs/heads/main/chrome/browser/extensions/api/debugger/debugger_api.cc. tests/build.
Tried: V9 original1705396376 preserved; nativefocus tests PASS; minimized thread3members/source-endtrue.
Unverified: v10 run_20261007_100207_8b3f5d firstdetail2107664952248992183 hidden/zero viewport at10:02:16.948726Z; stopped0items. ≥200 NOTPASSED; no auto-reattach.
Fix: Normal owned window plus misplaced-tab guard;44tests/build PASS. Probe normal1705397079 retained detail1705397081, viewport650/cards1; popup1705397072 returned original1705396376; docs/X-DETAIL-WINDOW-PLACEMENT.json.
Evidence: Repaired-build run_20261009_162500_bc54c0 failed first Mitchell thread with hidden/no-viewport at28s; working window final state=minimized (prior successful probe=maximized). Observer omitted visibility/window-state at failure, so minimized owned window versus lost focus emulation remains unconfirmed.
Self-audit: actual collector/profile/Core/source unchanged; browser observer only attaches/reads/detaches, no window commands. Prior1ab1c2 working reference. Native detach not reported on this run, unlike ab33c1.
Prediction: If window minimization caused the hidden guard, next bounded same-case observation will show owned state=minimized at or before hidden; if normal and visibility hidden, that candidate is disproved. Record visibility/viewport/focus/window state; no speculative rendering fix.
Confirmed: Diagnostic run_20261009_162637_892061 owned1705401014 changed normal→minimized atstep8; observer stopped immediately. Original1705400923 remained minimized. Native visibility emulation alone does not maintain an unminimized window. User confirmed manual minimization; production must support it.
Superseded fix: Run-owned window auto-restoration tested24cases/build but conflicts with Oct09 user clarified minimized requirement; removed. Never restore user-minimized windows.
Working reference: run_20261009_162951_24cc05 exact combined parent/quoted thread committed: parent2108196725764825346 quote2088654122807603502; complete quote members2088654122807603502/2088654475619934278. Window normal; not minimized acceptance.
Confirmed: Actual minimized run90b6c9 showed timeline visibility=visible/focus=true/height650 but newly created detail visibility=visible/focus=true/height0; guard failed. Atomic new-tab probe reproduced0x0, then native device metrics produced1000x800 and1→3cards/585→1211chars while window stayed minimized. docs/X-MINIMIZED-NEW-TAB-PROBE-OCT09.json.
Fix: Native metrics on run-owned X tabs, clear on release; no restore/focus changes or auto-reattach. Official ChromeDevTools protocol Emulation.setDeviceMetricsOverride specifies inner dimensions.
Evidence: 22focused tests/build PASS. Actual collector6780eb kept owned1705401068 minimized, all observed detail viewports800px, committed3roots plus related verified members; zero errors and owned cleanup. docs/X-MINIMIZED-COMBINED-THREAD-READBACK.json. Scoped minimized case PASS; longer200run pending.
Next: User-facing expansion text durability; broad minimized run after known feature cases. run_20261009_161022_ab33c1 failed at48s/background rendering disconnected; zero stored/owned cleanup. Compare d02e20 working entry/detail versus blank ab33c1; same context/Core, native permission, load/renderer and network states remain candidates. No blind broad retry.
Dependencies: Run-owned native1000x800 viewport/focus emulation; keep minimized windows minimized as the user requires. Related OF-047

## OF-043 - Show more delayed settlement / stale identity
Status: FIXED (test-verified)
Hypothesis / established cause: Fixed500ms/immediate checks missed delayed expansion; text growth with unresolved Show more was falsely complete. Prior stale-node/recycling checks retained.
Evidence: Delayed800ms text/1000ms control removal fixture FAIL-before; text growth with persistent control falsely expanded=true. Both PASS-after.
Tried: Shared bounded3s polling requires stable fuller text/control removal/same ID/connected node; cancellation prevents new click and interrupts wait. All call sites use it;10focused tests and production build PASS.
Evidence: Actual minimized run_20261009_182508_5d52e7 observed Show more click on coldemailchris member2108513571944665189; truncated276char card/control became canonical285char card without control. Delivered normalized281chars matched HTTP storage after receipt30abfe83b2e00014cc8e6f5b2e76bde67ac6365fedac601bed80e82424573b66. Seven-member authored thread complete/source-end/member-detail verified. docs/X-SHOW-MORE-LIVE-OCT09.json. Scoped natural expansion PASS.
Unverified: Live replacement/recycling and broader DOM changes NOTRUN; no all-cases durability or200PASS.
Tried: User-facing label matching now replaces production test-ID detection, rejects hidden/prose/nested-quote controls, normalizes thread label whitespace. Changed-identifier and formatted-thread regressions FAIL-before/PASS-after;17focused tests/build PASS. Existing fixture selector retained for fixture setup only.
Evidence: Installed b9063ac run_d25489 committed3roots and related quote members while minimized; complete quote state maintained. No natural Show more encounter recorded explicitly, so full inline expansion live gate remains OPEN. Durable failure reporting after other DOM changes remains OPEN.
Next: Observe article/lazy source end and remaining lifecycle cases; keep broader DOM durability open.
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

## OF-047 - Fresh notifications entry / delayed source mount
Status: OPEN
Hypothesis / established cause: Earlier minimized rendering failure remains distinct. Fresh650px viewport failed after5s; next run mounted notification cells after2s and entered timeline around6s. Two-second source search plus unrelated-cell fallback reproduced as defects; historical failure not fully attributed.
Evidence: run_20261007_085628_73ad77 zero records: Posts heading missing or timeline not reached. Refusing Home fallback.; refs: X_COLLECTION_FAILED,b53a40b,docs/X-COLLECTION-WINDOW-SPEC-AMENDMENT.json.. docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl.
Tried: Owned normal window/native focus; bounded8s source/heading settlement with cancellation/challenge guards; removed unrelated/loading-cell fallback. Delayed3s notification and unrelated-cell regressions FAIL-before/PASS-after; no-Home deadline test PASS with fake timers; production build PASS.
Unverified: V9 interrupted123updates; ≥200 NOTPASSED, unique parent count unavailable; no article-body PASS.
Latest: run_20261009_215624_0bc95f failed on Mitchell2108573726971478122 after4 verified timeline roots/6 tweet readbacks. Native800px page was mounted but showed h2 "Something went wrong, but don’t fret — it’s not your fault." and Refresh, with zero posts. Collector falsely reported logout; terminal failed receipt and owned-tab cleanup preserved in docs/X-CAPTURE-OCT09.jsonl.
Tried: Exact live-heading fixture FAIL-before (reported logout), PASS-after text-based Retry/Refresh + heading detection;25 focused preflight/worker tests PASS, including existing one-reload/persistent-failure cases. Existing bounded owned-tab reload reused, no new retry loop.
Next: Install content build, verify actual recovery if X error recurs, then resume minimized traversal. ≥200 and article-end gates remain OPEN.
Dependencies: Run-owned native viewport/focus emulation; minimized collection remains required. Related OF-042


## OF-048 - Embedding failure logging raises NameError
Status: OPEN
Hypothesis / established cause: repository._auto_embed calls undefined logger when model errors.
Evidence: Temp-DB mocked model error: NameError/logger is not defined; session outputs/independent-probes.json.
Tried: Independent reproduction only. Python baseline157tests:7failures/1error; stale contracts/mocks described in audit.
Unverified: Model unavailable/backfill/degraded behavior NOTRUN.
Next: Define logger/verify model-error path as X dependency; full embedding gate later.
Dependencies: OF-033,038; do not claim vectors complete from error suppression
