# Observed Failures

Current-state ledger of app failures. Exists so failure observations survive context compaction; no app-related failure, however small, should ever need re-diagnosing from scratch. Git history is the audit trail; no history narratives in this file.

| ID | Failure (one line) | Status | Verified-to | Next action |
|---|---|---|---|---|
| OF-129 | Native interruption produces hidden/unfocused timeline during recovery | OPEN | 43ff21 retained1ACK; hidden1000x800/6cards; cleanup empty | Gate old collector while recovery replaces rendering owner |
| OF-128 | Worker interruption loses owned detail tab locator | FIXED regression pending installed | Actual orphan and missing durable ID | Verify interruption cleanup after installing ownership write |
| OF-127 | Native worker Stop during preflight ends in injection failure | OPEN; induced test | c3514a failed/0writes; worker target unchanged | Verify actual termination before recovery fix |
| OF-121 | Partial source advances saved-stop/cursor | FIXED regression; Core query deployed | Partial-bundle ACK + real SQL matrix | Live failed-source Retry/source-stop validation |
| OF-120 | Resumed START dispatch fails; failed Retry discards durable prefix | FIXED regression; install pending | Actual44roots retained;77focused tests | Native linked-cursor Retry and source capture |
| OF-119 | Extra X windows/orphan paused tabs after extension reload | FIXED installed cleanup scope | One user window/Home retained after failure | Fresh-start/minimized same-window gates |
| OF-117 | Thread budget expires inside tall article | FIXED installed scoped | 52tests; actual2members/source-end | Broader200root gate |
| OF-118 | Article blocks lose authored media descriptions | FIXED installed scoped | Exact27124chars/216blocks/full parent;19tests | Broader exceptional media cases |
| OF-116 | Explicit Resume retains debugger-cancellation marker | FIXED source/installed | 67 worker tests; real interrupted run | Installed explicit Resume and recovery |
| OF-114 | App link navigation blocked; restored manager unreadable | FIXED testing method | Existing manager Page.navigate; app typed navigation PASS | Keep same-context reload/readiness checks |
| OF-115 | Whole-page load gate rejects interactive X document | FIXED installed scoped | Executing hash9ed1332c; six records committed | Broader source/recovery gates |
| OF-113 | Asynchronous detail message channel closes on article capture | FIXED source; exact capture PASS | 25955char article/30spans stored | Injected transport recovery remains unverified |
| OF-112 | Late network reply creates a false terminal error | FIXED source/deployed scope | Active failure retained; late failure suppressed | Installed delayed-reply gate open |
| OF-111 | Allocation failures overlap empty X response and observer loss | OPEN | Installed OOM + host resource readings | Response-contract regression; preserve pause/source evidence |
| OF-110 | Wrong-profile worker deployment | FIXED deployment | Both actual worker script hashes match built source | Recovery gate remains separate |
| OF-109 | X Retry creates a driverless job and prematurely clears errors | FIXED installed scoped | Native3roots/4records; no premature clear | Separate capture/restart gates |
| OF-108 | Migration changes unpacked ID; Core/native origin stays old | FIXED installed identity | SameID reload/storage; origin200/foreign403 | Native Start blocked by approval review |
| OF-096 | Blocking async API work | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-097 | Missing local HTTP/MCP trust boundary | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-098 | Configuration loss on transient read failure | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-099 | Automatic preflight cannot start absent Core | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-100 | Article block style mismatch | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-101 | Daily backup and cursor invalidation | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-102 | MCP blocks async transport | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-103 | Working-directory-dependent archive | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-104 | Permanent rejected outbox replay | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-105 | Dead service worker continuation missing | FIXED regression scope | Python/frontend/source contract | Installed verification in review doc |
| OF-106 | Root checkpoint precedes descendant commit | FIXED regression scope | One31record atomic bundle | Installed interruption gate |
| OF-094 | Controls shrink below specified36/44px hit areas | OPEN | Live16/32/30px targets | Installed desktop/compact native checks |
| OF-095 | Form boundaries fail3:1 UI contrast | OPEN | Live55,65,81 on11,15,25 | Installed border/focus contrast |
| OF-092 | Small labels/primary text fail required contrast | FIXED live scoped | Actual app/popup ratios5.17/5.78 | Remaining full contrast/state review |
| OF-093 | Full-app connection/main status lack live announcements | FIXED live semantics | Actual AX polite/atomic; popup retained | Spoken screen-reader review |
| OF-091 | Cleanup deletes complete unacknowledged transcripts after24h | FIXED installed source | Three-day reuse/18worker tests/preservation | Natural aged recovery gate |
| OF-090 | Transcript chunk timing rescans every cue per chunk | FIXED installed source | Exact751spans/preservation | Actual ingestion timing |
| OF-089 | Stop/disable during YouTube embedding still commits | FIXED installed source | Fixture fence/installed preservation | Native actual-embedding gate |
| OF-087 | Exact-video retry claims full-channel success | FIXED live scoped | Native Stop/exact recovery | Full-run exceptional gates |
| OF-086 | Library omits planned author/date/status filters | FIXED live scoped | Native controls/exact owner | Exceptional ambiguity/accessibility |
| OF-085 | Transcript modal renders all cues instead of200 per page | FIXED live scoped | All16668cues/84pages | Broader accessibility gates |
| OF-001 | Core availability unreliable | OPEN | Start UI/crash recovery | Observe logon/delay |
| OF-002 | X stalls without terminal failure | OPEN | Partial | Verify deadline |
| OF-003 | Active progress/errors/Stop incomplete | OPEN | Partial | Diagnose Stop ACK |
| OF-004 | Unexpected manual/scheduled runs | OPEN | Partial | Verify due alarm |
| OF-005 | X capture completeness unverified | OPEN | Partial | Diagnose blank detail |
| OF-006 | Queued false-success â†’ OF-040 | Merged | See OF-040 | See OF-040 |
| OF-007 | Run now dispatch unverified | OPEN | Partial | Verify Run now |
| OF-008 | YouTube pipeline incomplete | OPEN | Partial | Audit transcripts |
| OF-009 | Start backend fails | FIXED (live-verified) | Live scoped | Continue X |
| OF-011 | Diagnostics state/errors inconsistent | OPEN | Partial | Observe recovery |
| OF-012 | Evidence gap â†’ OF-005 | Merged | See OF-005 | See OF-005 |
| OF-016 | Counters disagree â†’ OF-035 | Merged | See OF-035 | See OF-035 |
| OF-017 | YouTube partial â†’ OF-008 | Merged | See OF-008 | See OF-008 |
| OF-018 | Thread expansion â†’ OF-005 | Merged | See OF-005 | See OF-005 |
| OF-019 | Observer gap â†’ OF-005 | Merged | See OF-005 | See OF-005 |
| OF-020 | BFCache closes message port | OPEN | Partial | Verify navigation |
| OF-021 | X receiver absent after reload | OPEN | Partial | Verify reload |
| OF-022 | Stop target/ACK â†’ OF-003 | Merged | See OF-003 | See OF-003 |
| OF-023 | Channel Checked Never is stale | OPEN | Partial | Refresh channel |
| OF-025 | Thread boundary / blank detail | OPEN | Partial | Verify scoped repairs |
| OF-026 | Policy selection mismatches API | FIXED (live-verified) | Live scoped | Verify policy |
| OF-027 | Handle alias mismatch â†’ OF-030 | Merged | See OF-030 | See OF-030 |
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
| OF-039 | Library/header remains offline on recovery | FIXED live scoped | Native Search/status recovery | Broader recovery gates |
| OF-040 | Queued saves/replays miscounted | OPEN | Partial | Correlate replay |
| OF-041 | Article body blank/preview complete | OPEN | Partial | Fix article body |
| OF-042 | Background rendering/cancel failure | OPEN | Partial | Verify background |
| OF-043 | Show more stale/recycled post | FIXED (test-verified) | Tests/source | Verify Show more |
| OF-044 | Video/source settlement confused | FIXED (test-verified) | Tests/source | Observe loader |
| OF-045 | Timeline exhausts prematurely | FIXED (test-verified) | Tests/source | Verify 200items |
| OF-046 | Thread bottom settlement expires | FIXED (live-verified) | Live scoped | Verify long thread |
| OF-047 | Minimized notifications entry fails | OPEN | Partial | Verify window entry |
| OF-048 | Embedding failure logger crashes | FIXED (test-verified) | Temp-DB error path | Verify live degraded state |

| OF-049 | Empty source placeholder vectors | FIXED (live scoped) |13source-preserving removals | Model outage gate |
| OF-050 | Library parents/cues/pagination/search delivery | FIXED (live scoped) | Installed parents/page51 | Release exceptional gates |
| OF-051 | Legacy unknown dates display Invalid date | FIXED (live scoped) | Actual legacy Video search | None |
| OF-052 | Channel/retry rejected responses hidden | OPEN | App/popup rejection+Cancel PASS | Source Retry gate |
| OF-053 | Backup pruning/failed-error reporting | FIXED (live scoped) | Installed backup/receipt | Exceptional release gates |

| OF-054 | Invalid timezone accepted by Settings/Core | FIXED (live scoped) | Actual rejection/unchanged store | None |

| OF-055 | MCP handles show duplicate @ prefix | FIXED (live scoped) | All9 actual tools | Remaining MCP gates |

| OF-056 | Settings fields lack accessible names | FIXED (live scoped) | Installed AX/read-only | None |
| OF-057 | Malformed search pagination returns500 | FIXED (live scoped) | Eight installed400cases | None |
| OF-058 | Invented account/match and stale blocker | FIXED (live scoped) | Real X/app/popup | Lifecycle gates |
| OF-059 | Initial batch read bypasses failure envelope | FIXED (test scoped) | Temp owner failure/retry | Installed failure gate |
| OF-060 | Runtime model encoding aborts keyword search | PARTIAL | Real Core/SSE recovery PASS | Browser/ingestion fault scope |
| OF-061 | Channel re-enable hides unresolved error status | FIXED | Installed four-channel retest PASS | During-fetch scope separate |
| OF-062 | Required author alias edit path absent | FIXED | Installed edits and MCP PASS | Broader release gates separate |
| OF-063 | Document dialog leaves keyboard focus behind | FIXED | Installed wrap/restore PASS | Broader accessibility separate |
| OF-064 | Channel dialogs leave keyboard focus behind | FIXED | Installed trap/restore PASS | Pending-operation scope separate |
| OF-065 | Model outage recapture loses vectors or retains stale spans | PARTIAL | Five focused tests PASS | Installed failure gate |
| OF-066 | X successful capture hides missing embedding vectors | PARTIAL | Installed partial + recovery PASS | Verify shared-ID/shortcut |

| OF-069 | Setup account read tries unloaded X tab | FIXED | Loaded account recovery | Separate exceptional gates |
| OF-070 | Package/RAM budgets and DuckDB limits unmet | DEFERRED (RAM last) | Package/DB bounds/search equivalence PASS | Resume retained evidence after functional/integration gates |
| OF-071 | Upgrade opens owned archive; invalid assistant config overwritten | FIXED scoped | Live preservation PASS | Fresh installation gate |
| OF-072 | Narrow navigation icons have no accessible name | FIXED live | Five native routes PASS | Broader accessibility gate |
| OF-073 | Acceptance command reports unexecuted tests as passed | FIXED local scope | 311backend/327frontend collected | Remaining live release gates |
| OF-074 | MCP channel all-history rejects days=null | FIXED live scope | Four-channel complete pagination | Separate assistant gate |
| OF-075 | 100-video channel page exceeds DuckDB256MB | FIXED live scope | All177summaries/warmed pages | Remaining RAM target OF070 |
| OF-076 | Search duplicates tweet/thread canonical IDs | FIXED live scope | Owner/SSE/native Library paging | Separate assistant gate |
| OF-077 | Thread search hides unread member media | FIXED live scope | Owner/SSE/native Thread filter | None |
| OF-078 | Oversized X batches have no worker transport path | FIXED live scoped | Interrupted automatic recovery | Native Retry/collector oversize separate |
| OF-079 | YouTube RSS feed-level ID omits UC prefix | FIXED live scoped | Four feeds + native coordinator | Other source exceptions separate |
| OF-080 | Recovery ignores errors older than50runs | FIXED test scoped | Old-run/kind/code isolation | Installed recovery |
| OF-081 | YouTube reports success despite missing embeddings | FIXED test scoped | Full parent/partial/no false outage | Installed outage/Retry |
| OF-082 | Retrieval confuses retained transcript with next fetch | FIXED live scoped | Library/owner/SSE full parent | None |
| OF-083 | Transcript search exceeds DuckDB256MB | FIXED live scoped | Native replay/3overlapping searches | Broader resource gates |

| OF-084 | Transcript score/span crosses saved track identity | FIXED scoped | Ranking tests/live MCP selectors | Natural multi-track case |

## OF-088 - Retrieval ties inherit physical archive order

- Status: FIXED installed tie scope; discovered during real archive compaction readback.
- Cause: semantic sorting uses stable insertion order for equal similarity; keyword sorting omits source key after equal phrase/count/date. Physical row layout therefore changes reciprocal fusion ranks. Historical queries exclude recency, so clock decay does not explain the failure.
- Fix/evidence: candidate key breaks branch ties; kind breaks final equal-score/date/canonical ties. Regression with two opposite insertion orders FAIL before/PASS after;16focused tests PASS. Installed compacted archive and fresh original-layout recovery copy under the SAME code return every field/order exactly equal for blank745/outbound127/workflow99 totals. docs/ARCHIVE-COMPACTION-LIVE-OCT12.json.
- Dependencies: full source/vector/model identity retained; compaction preserves all eight complete table hashes. Prior accidentally ordered tied ranks are intentionally replaced by deterministic ranks.
- Next: None for this defect; whole RAM/host/release gates remain separate.

## OF-091 - Complete staged transcripts expire before acknowledgement

- Status: FIXED installed source; natural aged recovery gate NOTRUN. Product failure.
- Established cause: cleanup_failed_staging unconditionally deletes every owned candidate older than24hours before fetch_video_transcript attempts recovery. This contradicts BUILD-PLAN's failed-staging retention and complete-candidate acknowledgement contract.
- Evidence: existing valid-parent reuse regression aged to three days FAILS at forbidden subprocess launch; the complete source was deleted before reuse. No production data or upstream request used.
- Tried/results: preserve old complete candidates only when nonempty video identity and existing full-payload validator succeed. Three-day complete source is reused without launching a child, retains exact raw cues, and is removed only after acknowledgement. Expired failed/truncated/missing-identity/array/malformed candidates are pruned; fresh and unrelated files remain.18 focused worker tests PASS, including cancellation/timeout/isolation.
- Installed preservation: managed idle restart ready; every field in18channel objects, settings SHA and two full transcript responses unchanged;205transcripts/577tweets retained, no active runs. docs/STAGING-RETENTION-INSTALL-OCT12.json.
- Not yet tried: installed coordinator recovery after a real long pause. The upstream subprocess test was excluded from this focused no-network run.
- Dependencies: preserve validated full cues/text/hash/identity; failed/corrupt candidates retain24hour cleanup; only Core owns archive.
- Next: verify naturally aged staged-source recovery; no synthetic content in production archive.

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

## OF-087 - Exact-video retry claims full-channel success
- Status: FIXED installed exact-video recovery scope.
- Observation: live Rick channel last_full_success_at advanced to the one-video tJBSRSxbfsU retry completion while its video listing still contains43pending/23failed acquisition states (some retain complete parents). Owner reports idle and no last_error. These counts alone do not establish what a normal capped full run should do.
- Confirmed cause: run_youtube_pipeline derives full_success only from selected pending_videos, including when video_ids restricts selection to one target. The targeted success then overwrites channel timestamp/error and resolves channel-wide failures.
- Simplest fix: successful explicit-video work updates its run/video/source-error evidence, but does not advance full-channel timestamp or clear unrelated channel warning. Keep full-run completion logic unchanged; preserve existing partial warning on a targeted success.
- Verification: two-video in-memory regression reproduced an incorrect full-success timestamp after targeted success. Repair preserves channel warning/status and full-success timestamp while the exact run reports its own success.48run-control/retry regressions PASS, including normal full-channel success.
- Installed FAIL: actual -HzgcbRXUK8 targeted run7ba259 succeeded1/0 and preserved full-success timestamp, but last_error was cleared and channel became idle. RSS refresh independently clears last_error before finalization; mocked discovery omitted this real side effect. Revised fix restores the pre-discovery channel warning on successful explicit-video scope, and regression now models that side effect.
- Installed retest: completed-video retry correctly returns already_complete/no job, so it was not used as positive-fetch evidence. Actual pending Lex SvKv7D4pBjE spawned isolated API worker; native Diagnostics Stop interrupted run_20261012_161119_157372, child gone, pending retained and real pending-work warning set. Exact same video recovery runa28730 succeeds1/0 while channel stayspartial and preserves last_full_success_at/last_error/policy. Complete242469char parent/3994raw+normalized cues/hash/end/311unit384vectors and source spans verified; unrelated PaulRosolie parent unchanged. Native Channels Partial, original window minimized, owned window closed/no YouTube tabs.
- Evidence: docs/YOUTUBE-TARGETED-SUCCESS-OCT12.json;48focused tests PASS. Initial child completed before a separate Stop probe: recorded NOTRUN, no Stop clicked. First run-detail503 was followed through the SAME active run to success; no restart. Exact network-request phase of cancelled child not instrumented; native source-wide Retry/whole capped-channel and natural exception gates remain separate.

## OF-086 - Library omits planned author/date/status filters
- Status: FIXED installed normal filter scope; original gap was in BUILD-PLAN Library requirements.
- Cause: Library submits only query/kind/limit/offset. Existing author/days consumers are not exposed; Core/search have no capture-status parameter. Actual installed Library inventory has only Search/text/kind/paging controls.
- Simplest fix: labelled author input, last-N-days input, capture-status select; commit criteria on Search, retain applied criteria through paging/kind changes, reset offset on new criteria. Existing author ambiguity must be visible; status filtering must happen before branch caps/ranking/paging and reject unknown values.
- Verification: failing owner/UI regressions reproduced the missing contract; surgical implementation now passes11 focused Python checks and8 Library UI checks, plus the full production build. Applied criteria stay separate from drafts; status filtering precedes scoring/caps/pagination.
- Live: LIBRARY-FILTERS-LIVE-OCT12.json records native combined author/7days/complete35matches; all five status choices; actual requests/cards/status/title/excerpt agree with owner. Paging retains applied criteria despite unsent author; new criteria reset offset.1day author/tweet/complete yields2; unknown author genuine0; fractional days sends no search. Seven GET/POST status comparisons agree, unknown/empty400. Baseline745restored, Corehealthy/idle182transcripts; owned window closed/original stays minimized/no YouTube tabs.
- Next: naturally ambiguous saved-author native candidate display and broader accessibility scopes remain NOTRUN; fixture candidate-detail rendering PASS. Zero unavailable/failed retained-parent matches are reported honestly.

## OF-085 - Transcript modal ignores the200cue rendering requirement
- Status: FIXED installed cue-pagination scope.
- Cause: DocumentDetailModal maps item.cues without a bound. BUILD-PLAN requires lazy200cue pages. Actual native Library/Scott Horton modal renders16668timestamp links for jdCKiEJpwf4.
- Simplest fix: Keep the complete parent/cues; render200at a time with Previous/Next and range/count. Reset page when source track changes; preserve timestamp links and modal keyboard focus.
- Evidence: docs/TRANSCRIPT-CUE-PAGING-LIVE-OCT12.json; before actual16668links. Installed native84pages verify all16668cue texts and timestamp URLs exactly against complete retained source,200maximum/68final, Previous returns exact prior page, final Next disabled, first Previous disabled. Native final timestamp opens correct video/t=37415s. Close/reopen resets first200; actual12cue source has exact text/links and no unnecessary page controls. Complete619582char parent unchanged; no collection run.
- Result: first regression FAIL401instead200; bounded slicing and accessible Previous/Next/range implemented. Eight modal/Library tests PASS including final cue, same-video track reset and focus. Full TypeScript/Vite/content/native-host build PASS. Initial parallel Node run aborted with allocation failure; closing the obsolete16668cue test window and using one test worker passed. No Core restart or browser connection reset.
- Tool boundaries: search/detail probes initially preceded async settlement; later settled reads passed. Owned window removal/target disappearance delayed; final Chrome window/tab inventory verifies both test tabs absent and original window still minimized. Timestamp navigation tested an explicit user link; transcript acquisition remained isolated/API-only.
- Next: None for200cue pagination. Natural multi-track change and broader accessibility scopes remain separate.

## OF-084 - Transcript search mixes parent and vector tracks
- Status: FIXED test scoped; product failure reproduced in temp owner, affected live multi-track case absent.
- Established cause: candidates and semantic_scores share youtube:video_id for multiple language/generated tracks. Later track overwrites parent/spans but a below-threshold vector does not remove the earlier score.
- Evidence: test_transcript_track_keeps_its_own_semantic_score_and_span returns hi/Unrelated Hindi parent using en semantic similarity1.0; fails expected en parent. Current owner channel summaries show no multiple-track videos; live affected case not established.
- Tried/results: Reproduced isolated two-track corruption without production mutation. Full video/language/generated keys preserve parent/score/span association through canonical selection. Alternate tracks share canonical branch ranks/top100slots; chosen transcript keeps its own completeness/unread state.27search/MCP regressions PASS, including102videos/204tracks, top100distinct sources and no false partial warning.
- Installed normal archive: historical Video/Demis31 and All/outbound127 responses unchanged exactly; workflow78 still passes. docs/TRANSCRIPT-TRACK-IDENTITY-OCT12.json.
- Related MCP boundary: search formatter omitted track identity and get_video_transcript accepted only video ID, so a full-parent expansion could select a different track. Optional language/generated selectors now filter exact saved track without fallback; search exposes both fields.13MCP tests PASS after correcting an incomplete fixture.
- Installed MCP result: Nine tools retained; get_video_transcript exposes optional language/is_generated. Real en/manual147846char parent exact, search identifies its track, explicit nonexistent track returns notice without English fallback. docs/TRANSCRIPT-TRACK-IDENTITY-OCT12.json.
- Not tried: Naturally acquired live multi-track retrieval (current summaries contain no multi-track video).
- Dependencies: one video result per canonical source, chosen language/generated track must own score/span/full-parent lookup; unchanged source data.
- Next: Naturally acquired multi-track live case when available; no manufactured production parent or fixture-only full PASS.

## OF-080 - Recovery ignores retained errors beyond the latest50runs
- Status: FIXED test scoped and installed; product failure, historical live recovery NOTRUN.
- Established cause: resolve_matching_errors reads only the50newest runs when no explicit run ID is supplied, although retained sources and errors persist across all history.
- Evidence: test_recovery_resolves_old_errors_without_crossing_kind_or_code uses51later runs; correct target remains unresolved (0instead1) before repair.
- Tried/results: Remove arbitrary history cutoff; preserve item/kind/code filters and idempotent resolution. Ten focused error/recapture/capture tests PASS, then44pipeline/recapture/error tests PASS. Installed through idle managed restart, Core ready. No source content or old run outcome changes.
- Not tried: Installed historical recovery and native source-card Retry.
- Dependencies: sole Core owner, idle backend install; preserve unrelated errors.
- Next: Verify an actual eligible historical recovery when available; current retained embedding errors are already resolved. Healthy native Retry/source preservation PASS: docs/EMBEDDING-RECOVERY-OCT12.json.

## OF-081 - Complete transcript hides failed semantic indexing
- Status: FIXED test scoped and installed; product failure, installed outage NOTRUN.
- Established cause: transcript pipeline preserves source on encode failure but reports only transcript completion and resolves all matching errors, including embedding failures. No missing-vector error reaches coordinator or source card.
- Evidence: test_model_outage_preserves_parent_but_reports_partial_indexing reproduces success instead of partial while the full parent has no vectors. Unchanged-parent recapture already retains valid vectors correctly.
- Tried/results: Inspect durable stored vectors after source acknowledgment; keep capture complete, report retryable EMBEDDING_FAILED for video identity, retain prior indexing failures and return errors for explicit sync/coordinator. Channel completion ignores resolved historical errors.
- Result:44focused pipeline/recapture/error tests PASS (10.079s), including unchanged-source retained vectors without a false outage. New missing-vector case FAIL-before/PASS-after.
- Not tried: Installed outage/source-card Retry. Automatic approval review rejected launching the session-only encoder fault driver without a specific reason; no fault owner was launched. Normal idle managed install succeeded, no active run interrupted.
- Dependencies: full parent/cues/source hash preserved; no refetch required for indexing recovery.
- Next: Actual transcript encoder-outage/source-card Retry remains open. Healthy installed Diagnostics Retry reaches owner backfill, returns0/errors=[], creates no run/outbox, and preserves full19031char article/168112char transcript plus21/203vectors exactly: docs/EMBEDDING-RECOVERY-OCT12.json.

## OF-082 - Transcript retrieval status follows a different acquisition attempt
- Status: FIXED installed Library/owner/SSE scope. Product failure.
- Established cause: search and MCP full-parent retrieval reported videos.transcript_status instead of the retained track content_state. A pending/failed new fetch made a complete saved track appear incomplete; complete acquisition could hide partial retained content.
- Evidence: actual -HzgcbRXUK8 complete/147846chars versus pending fetch. Native Library now COMPLETE, full dialog opens, whole owner parent SHA unchanged. docs/TRANSCRIPT-SEARCH-STATE-OCT12.json.
- Tried/results: Retained-state badges/unread flags with separate truthful acquisition warning; no source/job/rank mutation.27search tests PASS; three MCP subcases FAIL-before/PASS-after and12MCP tests PASS.
- Installed result: Actual SSE search and get_video_transcript return complete saved state without false unread notice; separate pending fetch warning. Full147846char parent present, exact owner JSON SHA unchanged.12MCP tests PASS.
- Not tried: Other acquisition/retained-state combinations live; covered by focused regressions.
- Dependencies: owner HTTP/SSE only; retain full source/spans and genuine partial warnings.
- Next: None for this status defect; broader source exceptions remain in release matrix.

## OF-083 - Installed Library search exhausts bounded DuckDB memory
- Status: FIXED installed bounded-projection scope; product failure, broader RAM target remains OF070.
- Evidence: docs/LIBRARY-SEARCH-REPLAY-OCT12.json records native All/filter/Search interactions. One All search returns SEARCH_ERROR/OOM612KiB at243.7/244.1MiB; neighboring All requests200/32 and Video200/31. Core stays ready. Installed traceback locates search.py743 → iter_rows514 → transcript joined projection execute.
- Established cause: Actual transcript candidate query allocation exceeds the unchanged256MB DB bound. Multiple All requests overlapped; their causal contribution is not yet isolated. Prior resource-pressure hypothesis now has allocation evidence; original uncaptured500 cannot be proven identical.
- Tried/results: GET/POST now retain exception tracebacks; regression verifies error response/health and no query added to log label. Exact native replay captures real OOM; successful retry alone did not close failure.
- Tried/results: Restrict nested transcript projection before execution to8full track keys (video/language/generated), rather than merely fetchmany after execution.17search/MCP regressions PASS including34tracks across17videos and bounded-key enforcement; before-repair projection regression FAIL.
- Installed result: Exact All→Video→Search native replay returns200/32,31,31. Three overlapping All searches return identical200/32 responses. Successful baseline historical Video/Demis and All/outbound responses remain byte-equivalent as JSON (rank/span/source included); previously failing workflow now200/78. DB256MB unchanged. docs/LIBRARY-SEARCH-REPLAY-OCT12.json.
- Not tried: Larger-archive concurrency/resource stress; no blanket RAM compliance claim.
- Dependencies: sole Core owner, full parent/vector/span/rank preservation, specified256MB cap unchanged.
- Next: None for observed transcript projection allocation; broader memory requirements stay OF070.

## OF-001 - Core availability and durable startup
Status: OPEN (live crash recovery verified; remaining gates NOTRUN)
Hypothesis / established cause: Confirmed startup/configuration defects: old PT72H/no retries; independent short-launcher ownership; native20s versus launcher60s wait; full build deleting native host; null child exit code reported as success. Exact older unexplained disappearances remain unattributed. Windows configured retries did not fire in the observed >2-minute window; explicit managed child recovery replaces reliance on them.
Evidence: docs/CORE-RELIABILITY-CHECKS-OCT09.md/json. Verified idle1908 termination â†’ logged exit=-1 â†’15s delay â†’ child8852/ready listener21744, without manual task restart. HTTP391 X/74 YouTube and471/106/0 counters unchanged. Native framed START ready37.609s, invalid origin/action rejected; healthy Background/installer reruns preserve21744.
Tried: Windows-owned Managed task, unlimited duration/battery-safe settings, retained Process.Handle, explicit exit retry loop, persistent user-local lifecycle/stdout/stderr/.previous logs, prompt Background dispatch, native monotonic120s health check, full build host recreation. All edited scripts parse/native compilation PASS. Guarded stop now waits for verified process exit after one residual-socket false failure; next live stop PASS.
Verified current shape: actual absent-Core Start/header/receipt PASS64.384s; native-file cmd child crash recovery PASS (22876â†’6820, no manual start/count changes). CORE-START-UI-SERIAL-RETEST-OCT09.json and CORE-NATIVE-FILE-RECOVERY-OCT09.json.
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
Status: OPEN (observer-loss Pause/Resume and offline Stop scoped live PASS)
Hypothesis / established cause: Previously Core-only pause left collection running, terminal rows could revive, and observer failures cancelled traversal. Production content/worker/Core pause now preserves the actual run; terminal revival is rejected. Duplicate collectors and continued failed-member visits were reproduced and guarded in source.
Evidence: run_b7a4c1 deliberately lost observation, acknowledged collector pause/Core paused/content data-ti-paused=true, retained tabs/current traversal and resumed SAME run without another RUN_NOW. It reached123 distinct verified roots before a new nested-quote product failure. docs/X-OBSERVER-PAUSE-RESUME-OCT10.json; docs/X-PAUSE-RUN-123-RESULT-OCT10.json.
Tried: 43 worker/network regressions,3 temporary-DB pause/deadline/terminal checks, typecheck/full build PASS. Offline Stop source fix retains actual handshake; installed run_1a1c4e CANCEL/outstanding RUN_NOW both acknowledgetrue, terminal interrupted/errors=[]/owned cleanup. docs/X-OFFLINE-STOP-RETEST-OCT10.json.
Tool-only: Exact nested-quote diagnostic failed initial pre-START injection (no value) and later malformed DOM-observation JS. The first error was held/resumed; the second diagnostic incorrectly cancelled after successful extraction. Removed that custom harness. Production observer now attempts acknowledged actual pause for every exception, including API/analysis failures; cancels only if an active collector cannot be held. Exception-handler change syntax-verified; installed generic-exception preservation NOTRUN. Nested quote worker response was retained and delivered/read back without a broad replay. docs/X-NESTED-QUOTE-WORKER-OCT10.json; docs/X-NESTED-QUOTE-STORAGE-OCT10.json.
User-pause/refresh recovery: a5b0b6 retained186 observed roots plus root187 verified after observer gap. Our observer wrongly cancelled a paused row and retried stale targets; parent history remains terminal. Fixed target existence checks, bounded held retries, pause-time watchdog and rejected-startup handling. Retryable STORAGE_BUSY lookup now waitsâ‰¤8s. Smooth350ms anchor seeking exhausted its budget before the saved viewport; animation regression FAIL-before/PASS-after instant seek. Installed78798f found the same187-root anchor, added33 roots with0prefix re-extractions, ended naturally at220 retained roots/Core success/0errors and cleaned up.2 threads' ordered members match stored hashes; durable220-root checkpoint verified. Production saved-stop bypass restored;93tests/full build PASS. Installed0fbefe success/1examined/0writes/0detail/0batch/cleanup. Stop identity not exposed; All sources UI NOTRUN. Source evidence, failed attempts and observer gap: docs/X-RESUME-OBSERVER-DIAGNOSIS-OCT10.md; docs/X-CONTINUATION-RESULT-OCT10.json; docs/X-SAVED-CHECKPOINT-STOP-OCT10.json.
Actual generic exception: f5f63d browser-use ownership read timed out after8s before first commit; exception handler acknowledged actual collector pause and Core paused/errors=[]. Installed collector remains held, outbox0, owned window1705404408 preserved; zero-root observer seed resumed the SAME active collector/window/detail, content paused=false and subsequent committed exact readbacks verified. A second observer ownership read timed out after27 durable roots/51records; handler again held actual collector with errors=[] and persisted its cursor/observer state. This passes the real generic-exception handler before and after commits; no fresh RUN_NOW. Timeout cause remains unknown; compare individual browser calls while held before resuming. docs/X-GENERAL-OBSERVER-EXCEPTION-OCT10.json.
Installed concurrent RUN_NOW X during f5f63d returned same run/coalesced=true, one collector, unchanged windows; messaging duplicate boundary PASS (not UI click). docs/X-DUPLICATE-RUN-LIVE-OCT10.json.
Confirmed installed UI failure: Overview Pause click held actual f5f63d/Core paused, but Overview changed to Run now/READY with no Resume or View progress. Core status excludes paused rows, so UI loses the active paused identity. Source and subsequent DOM confirm app/popup handlers call only Core HTTP: content remained data-ti-paused=false and visited further member pages despite Core paused. Explicit installed PAUSE_RUN now acknowledged actual collector hold. App/popup controls now use PAUSE_RUN/RESUME_RUN with visible errors; Core includes paused runs in status/coalescing and reports paused source state. Four UI regressions FAIL-before/PASS-after; four temp-DB lifecycle tests PASS; full build PASS. Actual collector held at43 verified roots; checkpoint persisted before stopping only observer process. Controlled Core restart installed backend fix; paused state/Resume visible. Observer then wrongly cancelled held f5f63d before dispatch because optional window_id was missing. Established observer defect: rejection fallback cancelled an already-safe paused orphan. Corrected optional location handling, persist worker location, and never cancel an already-held/missing-collector row. Original remains interrupted with84records/43roots; no revival or fresh200 replay. Live status exposed seven legacy paused rows (Sept21â€“25) with no collector_pause checkpoint; they must remain historical without blocking fresh collection. Active discovery now includes paused records only with the current pause protocol marker; historical status/text retained. Installed UI continuation pending. docs/X-PAUSE-UI-LIVE-OCT10.json. Hold current run and repair paused status/UI before proceeding.
Browser-restart boundary: b1a4d6 Overview Resume dispatched but browser transport closed before commits. New browser context/target/tab IDs appeared; Core explicitly held paused, worker x_collectors=[] and durable43-root anchor retained. Restored app target initially timed out; navigating that SAME app URL mounted it and AX/DOM recovered without focus. Actual Resume then failed because chrome.tabs.get used vanished1705404412; terminal history retained (no revival). New regression FAIL-before; only exact "No tab with id:" now selects a replacement owned window while retaining seen IDs/anchor; other lookup errors still propagate. 94focused tests/build PASS. Installed actual Resume created a replacement window under83db09 and retained43-root cursor, but observer retained stale window ownership. Held actual collector acknowledged true/Core paused before new extracts. Observer now rejects absent checkpoint window IDs; interrupted UI instrumentation also recursively wrapped sendMessage, fixed by restoring previous wrapper and capturing native reference in a closure. These are tool-only failures; actual UI completion pending. docs/X-BROWSER-RESTART-STATE-OCT10.json; docs/X-UI-CONTINUATION-OCT10.jsonl.
Actual UI retest: Overview Pause/Resume and popup.html Resume/Pause now hold/release the SAME83db09 collector. Paused source DOM stays y55679/paused=true across three observations; UI retains Resume and worker paused=true. Popup rendered as an owned extension tab; toolbar opening NOTRUN. Diagnostics then exposed no Stop on paused runs: mergeDiagnosticRunRows treated only running as active. Regression FAIL-before/PASS-after including7UI tests; installed exact paused83db09 Stop click now PASS: UI acknowledged actual collector, Core interrupted/user_cancelled/errors=[],0collectors/outbox/active and owned4612 removed. Later polling removes terminal row. Diagnostics legacy-pause query corrected to current protocol;5temporary-DB tests PASS, installation live check pending. docs/X-OVERVIEW-PAUSE-RETEST-OCT10.json; docs/X-POPUP-LIFECYCLE-OCT10.json.
Final installed production stop:5efdec success/5new roots/6examined/7processed/5saved/2updated/errors=[],0outbox/active and owned cleanup. No fresh200 replay. Sixth observed card2109003599262962077 is a previously captured root and was not re-extracted. Fresh parent2109072003558948984 quoted article opened/readback9102chars161blocks/source-end/full text+blocks match. Diagnostics corrected historical-active query installed: API active=[] and actual Check Status shows no legacy active rows, header Connected. docs/X-FINAL-SAVED-STOP-OCT10.json/jsonl; docs/X-DIAGNOSTICS-ACTIVE-PAUSES-RETEST-OCT10.json.
Unverified: Process/extension restart boundary preservation, remaining Pause/Resume boundary coverage, first-member/stalled Stop live cases and all-source UI dispatch. Installed anchor recovery and retained220 traversal now scoped PASS; continuous observation of all220 remains unpassed;219 distinct live-observed roots meet the user checkpoint-continuation volume scope.
Dependencies: Matching build/Profile5; OF-002,025,040,041.
Next: Verify generic observer-exception preservation and remaining lifecycle/feature boundaries; preserve current checkpoints and do not replay prefix for diagnosis.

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
Tried: V9 interrupted123updates;â‰¥200 NOTPASSED; docs/X-BACKGROUND-V9-RESULT.json; cap220/checkpoint bypass retained.
Unverified: â‰¥200 unique timelineitems in one observed run; all blocker classes and final checkpoint-stop behavior OPEN.
Latest entry failure: run_f545f3 stopped0items after Notifications never exposed a new-post source within the existing8s entry wait; visible account/shell/Who to follow, no notification cards. Terminal failed/owned-window cleanup verified; no Home fallback. Network or late source mount unproven. Bounded same-profile render probe found the authentic new-post notification by7.524s; no source click/collector acceptance claim. docs/X-NOTIFICATION-SOURCE-PROBE-OCT10.json. This establishes a working source, not the prior delay cause. Entry timeout unchanged; next exact collector/storage retest. docs/X-CAPTURE-OCT09.jsonl.
Tool-only: V13 timeout/V21 wrong profile; Oct09 premature404 corrected by durable receipt before readback. Run5d52e7 stopped after338polls/45verified roots when an ephemeral DOM Runtime.evaluate timed out8s; Stop acknowledged, active_runs empty, storage ok. Exact live target was not logged, so closure attribution is unproven. An owned temporary-tab closure probe independently reproduced the identical IPC timeout; observer now tolerates it only after Target.getTargets confirms absence, logs live-target failures and bounds DOM reads2s. docs/X-OBSERVER-TARGET-LIFECYCLE-PROBE-OCT09.json. Later9935d0 stopped at16verified roots on exact Session with given id not found.; Stop acknowledged/storage ok. Controlled detached-session/alive-target probe reproduces that exact message: it is not proof of tab closure. Observer now checks actual target absence for every recognized lifecycle variant and stops on live-target session loss; historical broad missing-session ignores removed. docs/X-OBSERVER-SESSION-LOSS-OCT09.json. No200PASS.
Cause: V14/V18 timeline-only quote control lost;2107985325238960530 saved without quote.
Tried: V20 quoteâ†’2 verified membersâ†’HTTP/vectors PASS: docs/X-V20-QUOTED-THREAD-STORAGE.json.
Evidence: Oct09 run_20261009_161637_1ab1c2 requested parent2108196725764825346 with both expect_thread and expect_quoted_thread=true. Committed HTTP parent had quote_tweet_id=null/quote_id=null; its authored thread saved, quoted Cole Gordon thread absent. Observer lacked a combined-thread quote assertion and did not stop at this loss.
Current cause: Authored-thread early return bypasses quoted resolver; worker canonical member requests drop root quoted-thread intent.
Tried: Combined authored/quoted-thread regression FAIL-before/PASS-after; canonical member request now retains root quote intent and per-member observed quote controls. Seven worker regressions/build PASS. Observer now requires quote identity plus complete related thread before accepting batch. Live repaired case pending.
Evidence: Repaired actual collector6780eb committed parent quote2088654122807603502 and complete2-member quoted thread, canonically verified text hashes; window remained minimized. docs/X-MINIMIZED-COMBINED-THREAD-READBACK.json. Scoped case PASS; â‰¥200/all variants remains OPEN.
Tool-only: Feature run887dab interrupted because detail target closed during observer detach; Core errors=[]/one committed parent. Observer now tolerates only No session/No target races and still checks subsequent native/Core failures; no app success claimed.
Latest tool-only: ebcee1 stopped18verified roots on targetBC4A4ED6ECF36EF0AC71305CA75E5D03, Mitchell member2108247417636475354, Runtime.evaluate timed out after2s; target presence was checked, so this is not treated as confirmed closure. Stop ACK and Core healthy. Current two-second deadline/DOM-query/render scheduling candidates need an exact-page timing comparison; no collector change or200PASS.
Tried: Exact member in owned same-profile native800px/focus-emulated tab: trivial read0.327s/full observer DOM0.137s/repeat0.048s. Static DOM cost does not explain active-run timeout; transient browser scheduling/navigation remains a hypothesis. Diagnostic observer now allows5s for target Runtime.evaluate and logs every returned readâ‰¥2s; all timeouts remain fatal unless target absence is confirmed. This is an experiment, not a verified product fix. docs/X-MITCHELL-OBSERVER-LATENCY-OCT09.json.
Latest: run_5b1df5 verified44 timeline roots/68 exact tweet readbacks, then5s Runtime.evaluate IPC timeout reading extant timeline at step325. Observer stopped run; independent Core health/status~0.1s, active_runs empty. No product capture error or rate limit recorded. Cause unknown; do not increase timeout or reset connection without evidence. docs/X-OBSERVER-TIMEOUT-OCT10.json.
Differential: existing same-profile Home trivial0.198s/full unchangedDOM0.029s; native scripting sameDOM0.031s. Static read cost not established as cause. Observer experiment keeps5s bound/DOM and pins reads through app native scripting, eliminating repeated per-page debugger attach/detach. No product change, permissions or browser-use bypass; cause still unknown. docs/X-TIMELINE-READ-DIFFERENTIAL-OCT10.json.
Native route run_7898ed stopped at22 roots/27 readbacks on No tab with id:1705403424 during an ephemeral detail close. Native Chrome missing-tab variant was not included in existing lifecycle guard. Added only that exact variant; still tolerate solely after raw target enumeration confirms absence, and fail live-target/timeout errors. docs/X-NATIVE-OBSERVER-TAB-CLOSURE-OCT10.json.
Controlled closed-tab probe reproduced exact missing-tab variant with confirmed target absence. Actual run_75f40f native observations remained responsive until real source429 at35roots; no observation timeout. Tool-route improvement scoped only; original timeout cause unproven. Article/200 OPEN.
Dependencies: OF-020,OF-025,OF-040â€“OF-047

Current installed observation: Diagnostics retains run_20261013_224807_6de6ba failed with X_PAGE_NOT_MOUNTED at2110133984508231721 (examined1/saved0/failed1); empty detail page cannot establish account state. This historical run is not proof of a current selector/account cause. Reproduce exact installed path with active observation after deployment; do not repeat verified prefix. docs/MERGED-DEPLOYMENT-OCT13.json.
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

Windows coordinator scope: actual controlled60s-sleep children prove distinct venv launcher/worker PIDs both exit after cancellation0.517s and configured2s timeout2.027s. Cancel removes its candidate; timeout retains one valid timeout candidate. No orphan leak in this tested boundary; no process-tree patch justified. No network/native UI/full120s wall-clock claim. docs/WINDOWS-WORKER-LIFECYCLE-OCT12.json.
Status: OPEN (scoped repairs and live controls verified; source-blocked ingestion/release incomplete)
Current persistence/UI scope: natural reboot retains original four channel objects/settings/full parents; native postboot Channels now verifies all18current handles/tracking/languages/card-scoped statuses against sole-owner HTTP. Video205/full17cue track text+timestamp URLs exact; owned window closed/original remains minimized and unfocused. Extra14 acquisition provenance remains unverified. docs/CHANNELS-POSTBOOT-UI-OCT12.json. Current isolated acquisition reported actual IpBlocked for Bv778_NK0d0, visible partial/cooldown; no retry flood or cause assumption beyond this explicit library response.
Premiere scope Oct12: CVQm9a_RMT4 remains genuinely unreleased (fresh isolated worker: "Premieres in 21 hours", unavailable/empty cues/text). It is still in the actual45-video channel grid. Existing discovery requeues unavailable records;25 discovery/retry regressions PASS including that transition, complete-record preservation and pending-broadcast replay classification. Permanent exclusion hypothesis rejected; no product patch or retry flood. Actual Diagnostics shows UNAVAILABLE/source reason. Production record unchanged, Core healthy, no active runs; owned probe closed/original window remains minimized. Window-removal self-context timeout is a harness limitation, separately verified cleanup. Post-release acquisition remains NOTRUN. docs/YOUTUBE-PREMIERE-RECOVERY-OCT12.json.
Exact source recovery Oct12: existing failed tJBSRSxbfsU now returns authentic298chars/12cues. Sole-owner exact-URL retry b5906e succeeds1/0; parent/raw/normalized cues/hash/count/end all equal the independent fresh worker, one finite unit384vector and exact span PASS. Owner reports181→182transcripts; no active runs/outbox afterward. Native UI Retry and other caption exceptions remain separate. docs/YOUTUBE-EXACT-RECOVERY-OCT12.json.
Hypothesis / established cause: Product defects reproduced and repaired: false discovery success/identity mixing/fabricated metadata; missing fallback pagination/bootstrap dates; missing production scheduler dispatch; obsolete result/progress keys; Add/Retry orphan jobs; cancellation/disabled boundaries; empty transcripts; slow nested vector binding; non-halting blocked batches; hidden terminal source errors; hardcoded new-channel languages; stranded restart fetching/paused jobs; checkbox Idle while disabled. Current source BLOCKED and Rick RSS identity-mismatch causes remain unproven. Classification: product failures above; upstream source failures are verification blockers.
Evidence: Actual Add resolved approved Mitchell canonical ID and retained4 channels. Installed13c7e9 recovered8 transcripts without refetching22complete. All30 full parent/raw/normalized cues/hash/end/chunk/vector audits pass;29 match fresh sources, one Sep24 generated snapshot differs from current captions (cause unknown; archive retained). Longest187592chars/4911cues/228vectors. docs/YOUTUBE-ADD-LIVE-OCT10.jsonl, YOUTUBE-PARENT-READBACK-OCT10.json, YOUTUBE-CHANNEL-SOURCE-AUDIT-OCT10.json. Discovery yields45distinct source cards; archive45-complete NOTRUN.
Tried, with results: Exact regressions FAIL-before/PASS-after;41 focused tests passed plus new checkbox regression (latest14 run-control tests PASS). Transcript binding30x384 changed11.631sâ†’0.013s with exact float32/full-parent roundtrip. Scheduler418329 exposed15BLOCKED requests and was safely interrupted; installed e9b889 halts after1BLOCKED/0completed, retaining remaining queue. Reporting/Retry installed: actual Retryâ†’2ff084, Pause holds same counts across3 samples, Resume continues, terminal failed/0completed/1BLOCKED plus Rick RSS identity error. Source card now visibly retains terminal error instead of Ready. docs/YOUTUBE-SCHEDULE-LIVE-OCT10.jsonl and YOUTUBE-UI-LIFECYCLE-OCT10.json.
Source diagnostics: One direct and one real isolated coordinator fetch of previously blocked s_tkMm5U9aY returned5047cues with correct1.2.4 library/worker path; instrumented watch/player/timedtext HTTP200. This does not explain earlier Core-triggered block responses. Rick RSS probe later404; prior mismatch payload was not retained. No proxy/auth/dependency changes or retry flood. docs/YOUTUBE-BLOCKED-SOURCE-OCT10.json, YOUTUBE-ISOLATED-SOURCE-DIAGNOSTIC-OCT10.json, YOUTUBE-COORDINATOR-SOURCE-DIAGNOSTIC-OCT10.json.
Unverified / unfinished features: Different-channel Add now retains a deduplicated run queue; installed concurrent Add gate remains NOTRUN. Shorts/stream grids and policy consumers implemented at source, with nullable proven kind and pending-live retention; installed policy/discovery evidence remains NOTRUN. Staged-data validation now rejects mismatched identity/cues/text/hash/count/end before any parent commit (corrupt payload reproduced two invalid parent commits before repair, zero afterward). Twenty-six focused run-control/worker tests PASS. Child cancellation now polls terminal/disabled state every0.5s and kills/drains the isolated child; temporary-process regression PASS, installed Stop-during-fetch gate pending. New-language/restart-during-fetching source fixes require installed gate evidence. Installed toggle retest: all4 channels disabledâ†’Paused/re-enabledâ†’Idle with exact HTTP values, originals restored; Mitchell Remove/Cancel preserves tracking. docs/YOUTUBE-CHANNEL-CONTROLS-OCT10.json.
Gates not yet passed: Full45 archive under configured cap; new-channel seven-day live bootstrap; other caption/language/live cases; Stop during fetching; restart during paused/fetching; complete semantic positives/negatives; actual machine reboot/logon. Service-idle persistence PASS: exact4 channels,45 Mitchell video/artifact summaries and settings compare equal across service restart; docs/YOUTUBE-PERSISTENCE-OCT10.json. This is not machine reboot proof. Build/test success never closes these live gates.
Dependencies: Sole production DB owner/Core HTTP; OF-023; approved @MitchellKeller_ UCCGG9j6abrpdKNgKlMBh6Ag. Preserve existing full archive; do not silently replace older generated-caption snapshots.
Queue repair: Different-channel Add during an active job reproduced missing coverage; the active job now retains deduplicated requested/processed channel IDs, drains new requests before an owner-locked terminal transition, and retains queued IDs after source block/restart. Seventeen focused run-control tests PASS; installed concurrent Add/restart queue evidence NOTRUN.
Observed queue transition: installed b9c744 retained Mitchell/Lex requested IDs, paused/resumed via UI and advanced to Lex, but intermediate counts reset from14+ to0 for the second batch. Source now carries aggregate prior progress into the next batch; installed retest pending.
Current live queue/storage scope: b9c744 actual Add Mitchellâ†’Pauseâ†’Add Lexâ†’Resume used one ID, processed both requested channels, terminal partial/19 complete/1 IpBlocked at fetch_cues; no blind retries. Mitchell45/45 complete, all45 full parent/cue/hash/count/end validators and384 finite unit-norm vector audits PASS. Source progress aggregation repaired after observed intermediate reset; installed retest NOTRUN.
Retry eligibility defect reproduced: explicit Retry returned200 but left blocked video skipped; now requeues failed enabled work while preserving complete/fetching rows. Actual source blocks persist one-hour cooldown; third budgeted local-day block defers to next midnight. Early Retry rejects with exact deadline, avoiding source hammering. Installed budget/retry/cancel gates pending.
Live policy: actual settings false/true and cap2 alias readbacks PASS; e252b6 false-policy partial2complete/RSS identity failure; 75bde3 true-policy same feed error. Later standalone feed probe404 does not explain earlier response. Source now logs observed identity, discards mismatched RSS completely and uses separately identity-verified canonical grids; network failures still do not trigger fallback. Wrong-source fixture proves no foreign video commit.
Live fallback/cancel: f3846b actual source Retry synced4 channels with no discovery errors. Actual Diagnostics Stop while HsLgZzgpz9Y child was active interrupted the run, removed both venv worker processes, reset the video to pending and retained3 completed parents. docs/YOUTUBE-POLICY-LIVE-OCT10.json. All channel timestamps nevertheless claimed full success after discovery before fetching: confirmed product reporting defect; two regressions FAIL-before. Completion now belongs to the settled selected transcript batch, never RSS alone.
Caption integrity: source audit found worker and payload utilities use bankers rounding, discard blank normalized cues and reject source nonmonotonic order; two focused regressions FAIL-before. Shared conversion now preserves all source cues/order/duplicates, uses Decimal half-up, rejects nonfinite/negative timing and warns for nonmonotonic starts. Language availability uses public TranscriptList iteration rather than private exception data. Archived source is not rewritten.
Live scope: 07ef59 cap4 completed4/failed0, new Short1WrrOJJ8-5g2592chars/68cues/3finite normalized384vectors/full matching source spans. Channel remained running with old success timestamp until final batch commit, then idle/new timestamp. Settings recovered automatically after Core restart. docs/YOUTUBE-SHORT-PARENT-OCT11.json and YOUTUBE-POLICY-LIVE-OCT10.json.
Live exclusion: b97b9c false Shorts/archived-live policies committed4 regular parents,0errors. Largest619582chars/16668cues/751normalized384vectors; all4 full parents/hash/cue/end/spans PASS. Production45/bothtrue restored through actual Settings.
Retry source repair: persisted per-video/per-channel retry counts and deadlines use existing scheduler, transient1/10/60min, captions6/24/72h, RSS1/5/15min, max3. Temp archive reopen preserves claims without consuming daily date or another retry; disabled/active/cooldown guards PASS. Exact video scope filters before cap. Manual URL aliases and durable queued active Retry implemented; installed gates remain NOTRUN.
Staging source repair: isolated candidates now live under configured data/staging/youtube; failed/uncommitted candidates retain24h, cancellation removes only owned temp output. Core compares full parent/hash/raw+normalized cues/count/end after storage before acknowledgement removes candidate. 56 focused Python tests plus2 malformed-stage/launcher-error regressions PASS; installed recovery gate pending.
Language repair: Add no longer overrides saved defaults with English. Per-channel ordered language controls validate codes; changing preferences retains full old parents and queues the new preference, including an in-flight fetch race.5 API/component tests PASS; installed controls pending.
Live language scope: All4 Save languages controls preserve en with confirmation/no automatic run. Rick changed to zz;825fa1 fetch requested zz and failed1 NO_MATCHING_LANGUAGE/no automatic retry. English restore/re-add8e0bf5 completed the same PXC_PYeB6F8,2102chars/114cues/3normalized384vectors and resolved old error.4channels/123tracks survived source install. docs/YOUTUBE-LANGUAGES-LIVE-OCT11.json.
Live staged recovery: Actual Add30088f paused after real worker stage creation; valid169961char/2858cue s7d2d8FhevU retained before commit. Controlled Core restart preserved interrupted/system_restart history; scheduler12c385 reused full matching candidate, committed197vectors/success1/0 and removed candidate after readback. Production cap45 restored.
Established discovery defects: RSS lacked conditional validators/timeouts/redirect restrictions. Global false flags were persisted into channel rows, making exclusions sticky. Both source defects repaired; Lex test-leaked flags restored through API.
Tried discovery repair: canonical feed requests now use conditional validators,5s connect/20s read andâ‰¤3same-host HTTPS redirects;404 validators are discarded and valid empty/304 checks preserve archive. Global false policies remain run-only and no longer rewrite channel flags.91 existing combined Python tests PASS;3 new RSS methods and expanded language validation separately PASS after correcting test placement/fixtures. Installed request/policy evidence pending.
Public API repair: installed1.2.4 fetch implementation/signature verified directly. Acquisition now uses public fetch(languages=ordered preferences); list is used only after NoTranscriptFound for public availability evidence. Exceptions import through public exports. New fetch-path regression FAIL-before/PASS-after;17 worker regressions PASS. RSS/policy repair installed; only Lex test-leaked false flags restored via Core API.
Installed public acquisition PASS:89d5a8 actual Confirm Add completed2/0. Manual Z-FRe5AKmCU175543chars/2806cues/230vectors and generated Short SHlrUAkkWI01283chars/49cues/2vectors have matching parent hashes/counts and finite unit-norm384vectors. Actual Settings cap45 restored; policy flags retained. Natural304/redirect and archived-live/new-caption failure examples remain NOTRUN; all197 videos across4approved channels contain no identified stream or new caption-failure target.
Natural live block: be338f partial26completed/1failed, archive124â†’134tracks; blocked o3gbXDjNWyI preserved pending remainder, video retry_after10:43:35EDT/retry_attempts1. Core/receipt show partial, not success. Run error retry_after=null/retryable=false hid the actual one-hour deadline. Source status now overlays persisted run cooldown for BLOCKED; Overview shows deadline/disabled Retry until eligible, Diagnostics shows run deadline. 30temp-DB run-control tests/7UI tests PASS. Actual early Retry HTTP409 returns exact10:43:35deadline and all video fields unchanged; no fetch. Installed deadline UI gate pending.
Next: await an available source feed before another transcript request; validate recovery then remaining exceptional caption/live gates.

Current scoped evidence: already-active144345 retry observed8â†’28completed/1new IpBlocked(7OLVwZeMCfY), terminalpartial; current Overview correctly disables Retry until11:53AM. Launch provenance not retained in this artifact, so no new launch-click PASS. docs/YOUTUBE-RETRY-ACTIVE-OCT11.json.27new tracks plus3new X parents pass exact SHA/cues/span/model384-normalized vector audits,0failures: docs/EMBEDDING-RETRY-DELTA-OCT11.json.

Current upstream evidence: earlier Oct12 DNS/feed404 and one-hour block preserved161tracks. Natural deadline03:12:15EDT expired; automatic_retry ec4eaf completed16/0 at03:13:05, archive177. All16 parent SHA/raw-normalized cues/count/end/spans/model384vectors PASS; installed View progress matches terminal run/counts. docs/YOUTUBE-NATURAL-RECOVERY-OCT12.json. This closes natural cooldown recovery only; injected transport outage and other exceptional gates remain open.

Confirmed network handling gap: run_20261012_050042_29adfa completed1/failed29 while many failures were the same DNS outage. Worker classified transport exceptions as generic FAILED and Core continued through the queue. Fix distinguishes requests ConnectionError/Timeout as NETWORK_UNAVAILABLE, stops after first such failure, retains untouched pending videos and persists existing retry deadline. Automatic retry dispatcher uses the manual helper to avoid consuming the daily date; coverage now records launch_origin=automatic_retry so future provenance is explicit. No historical launch cause is asserted from this source pattern alone. 62 focused worker/coordinator/retry tests PASS, including one-fetch pending preservation and no next-channel dispatch. First regression assertion wrongly assumed video ordering; corrected to assert failed/pending statuses irrespective of order. Follow-up44 coordinator/retry regressions PASS; deadline-recovery test PASS with both pending videos committed, existing complete parent unchanged, queue forwarded once and daily date unchanged. Installed source-block Retry is disabled through03:12EDT; native click creates no job,161tracks retained. Untouched pending channel scopes now use existing durable retry_pending queue. Installed transport-failure recovery remains NOTRUN; no forced source calls. docs/YOUTUBE-NETWORK-OCT12.json.

## OF-009 - Extension Start backend fails
Status: FIXED (live-verified for absent-Core start and UI recovery)
Established cause: Launcher ownership/time budget and missing shared refresh; parallel receipt reads collided on sole DB lock. Fixed Managed task launch, explicit shared refresh, serialized receipt reads.
Evidence: Actual installed offline Start click 2026-10-10T02:00Z â†’ Starting â†’ sole task-owned Core â†’ header/Diagnostics Connected/current X receipt interrupted matching HTTP after64.384s. docs/CORE-START-UI-SERIAL-RETEST-OCT09.json preserves80 two-second DOM samples and corrects an observer wording predicate; DOM evidence, no video claim. Prior partial clicks retained in CORE-START-UI-OCT09.json and CORE-START-UI-RETEST-OCT09.json.
Tried: Two UI regressions FAIL-before/PASS-after; full production build PASS; real absent-Core click PASS. Historical paused rows remain correctly paused, not rewritten.
Not tried: Reboot/logon and other native failure UI cases remain separate gates.
Next: Continue X; verify startup again only if new evidence contradicts this result.
Dependencies: Exact fixed per-user native origin/task; Related OF-001/033.

## OF-011 - Diagnostics stale connection and errors display
Status: OPEN
Hypothesis / established cause: Wrong items mapping/missing-time fallback fixed. Confirmed latest-run gap: Diagnostics merges active rows with old extension-tracked IDs; completed Add/retry jobs are absent, and polling stops once old tracked rows are terminal.
Evidence: 56 unresolved errors/5 API items versus empty UI; live retest after735258a displayed5 matching rows;27ae86d showed Time unavailable.; refs: 00:50,00:51,01:10,01:14,08:26,08:30,09:56:07,1790311823115,2026-09-24T08:24:16.612306+05:30,2026-09-25T04:50:23.115Z,CAPTIONS_DISABLED,MANUAL_RUN_FAILED,NO_MATCHING_LANGUAGE,src/api.test.ts. Exact: /v1/errors; ApiClient.getErrors; db.status=error.
Tried: Mapping and honest timestamp fallback FIXED(live-verified); export5813bytes parsed with same5 errors.
Unverified: Occurrence times unavailable; lifecycle polling NOTRUN.
Evidence current: Installed825fa1 failed1/0completed for requested zz on PXC_PYeB6F8; Overview exposes the actual error, but Diagnostics displays old282bca success0. docs/YOUTUBE-LANGUAGES-LIVE-OCT11.json.
Tried current: Core diagnostics now exposes latest attempts per source; UI prefers those over stale tracked IDs, polls until unmounted, and Check Status refreshes receipts. Regression FAIL-before/PASS-after;4 UI/6 Python tests and production build PASS. Installed retest recorded below.
Installed latest receipts PASS: Check Status displays8e0bf5 success1/0; automatic queue12c385 displayed running/progress then terminal, replacing older tracked rows. Restart exposed a separate stale metric: header Connected while Diagnostics Core Offline/Storage Unknown until Check Status. Its initial metrics fetch has no connection recovery consumer.
Tried recovery: new recovery-transition regression FAIL-before/PASS-after;5 UI tests/full build PASS. Installed transition retest pending.
Live recovery PASS: held mounted view showed offline during managed install, then header/Core metric/Storage and latest receipts recovered without Check Status/remount. docs/YOUTUBE-LANGUAGES-LIVE-OCT11.json metrics_recovery_settled.
Installed metrics/export PASS: actual Backup/read-only verified copy/receipt, disk5.07GB, exact verification timestamp; actual exported JSON parsed from browser download history; target-only offline Check Status shows DB/disk/backup Unavailable and unblock recovers while Core ready. docs/DIAGNOSTICS-BACKUP-OCT11.json.
Next: remaining exceptional logging/UI fallback gates; keep legacy unknown occurrence dates explicit.
Dependencies: X must be idle

Current metrics cause: Diagnostics reads status.storage fields absent from Core response, so free disk is N/A and backup falsely Never. It also retains DB Connected while Core offline and announces download success before observing completion. Source confirmed.
Tried: Metrics use sanitized diagnostics disk_space; offline DB/disk/backup show Unavailable; absent verification says No verification recorded. Export uses Core sanitized report and says Download requested; zero queue says No queued batches. 6UI regressions/full build PASS. Verified-backup receipt implemented;19temp-DB maintenance/diagnostics tests PASS. Installed gates pending.

New confirmed reporting defect: Oct12 /v1/errors sorts last_seen_at ascending, placing old/undated records before recent failures; Diagnostics reads only timestamp, ignoring actual first_seen_at/last_seen_at. Existing midnight RSS failures are persisted with real dates, but recent-error UI shows old Time unavailable rows. Fix uses newest unresolved occurrence first with timezone-aware dates/unknowns last and uses stored occurrence fields in UI; no fabricated legacy timestamps. Three focused error tests/full production build PASS; actual installed Diagnostics shows newest00:03 failures with stored last_seen_at and exact Oct12 01:03AM, matching first five owner API rows. docs/ERROR-ORDER-LIVE-OCT12.json.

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
Evidence: @MitchellKeller_ Add grew channels3â†’4; GET last_checked_at/last_full_success_at2026-09-25T01:04:11.320131+05:30 versus UI Checked: Never.; refs: 01:02,01:05,2026-09-25T01:04:18.923044+05:30,2026-09-25T01:04:57.038484+05:30,ASCII,scripts/{id}.
Tried: Resolution/persistence live verified; aggregate videos60â†’63/transcripts46â†’49 not item attribution.
Unverified: Row refresh/channel transcripts NOTRUN.
Next: Refresh row against channel API.
Dependencies: OF-008

## OF-025 - Thread conversation boundary and detail completeness
Status: OPEN
Established causes/fixes: Late Discover more headings previously retained recommendations; semantic-boundary pruning and complete-thread association reconciliation are live-verified, preserving raw text and partial non-downgrade. docs/X-LATE-RECOMMENDATION-BOUNDARY-OCT09.json. Single canonical text wrongly depended on unrelated cell/media/reply spinners; requested-parent settlement/cell scope is live-verified for both failed short/video posts. docs/X-CANONICAL-CELL-LOADING-OCT10.json; docs/X-THREAD-ROUTE-STATE-FAILURE-OCT10.json.
Latest failure/cause: Minimized actual run_3475ae passed Dean recovery and65 roots/98 tweet readbacks, then failed quoted thread2069287891617075215 in parent2108231696613245132. DOM showed three initial Aryan posts followed by MicroLaunch/other reply trees; collector kept scrolling hundreds of third-party replies until26s, although member builder already excludes those trees. CONTRACTS27/BUILD-PLAN201 require authored-chain exhaustion, not all replies. No200PASS.
Tried/current fix: Explicit X_THREAD_LOADING_STALLED only for one observed requested root, persistent loader and no unresolved continuation control. Worker uses existing same-owned-tab reload once, validates URL/cancellation/native session and propagates repeated failure. Other partial captures, unknown completeness failures and rate limits retain prior behavior. Regression FAIL-before; all four focused test files passed across combined/isolated invocations (combined article source-end test timed out once; unchanged isolated file16PASS). Full build PASS. Installed minimized run_3475ae used exactly one same-tab document reload, mounted both Dean posts, verified canonical members and committed complete/source_end/member_detail flags plus exact text hashes. Scoped recovery PASS;200 still in progress.
Verified article scope: run_e0cca7 opened/traversed/stored unquoted article2108794970085744940: exact9102 characters/161 blocks match delivery, source-end observed, durable batch receipt. Observer initially checked absent API content_text; corrected to API raw_text/text/blocks. No production storage defect established. Quoted/lazy-end corpus and200 remain OPEN.
Other retained repairs: Exact visible blank/reload-screen classification, one bounded same-owned-tab recovery; screen-specific live recovery remains unverified. ViewerHTTP429 MAIN boolean guard/cooldown/reload persistence live-verified, expiry fixture-verified. docs/X-RATE-LIMIT-COOLDOWN-LIVE-OCT10.json. One detail tab per owned run minimizes bootstrap requests; every root/member retains canonical verification. Precise X request budget unknown.
Evidence: docs/X-CAPTURE-OCT09.jsonl; docs/X-THREAD-SOURCE-REQUEST-PROBE-OCT10.json; docs/X-NATIVE-HISTORY-STATE-OCT10.json; docs/X-THREAD-LOADING-RECOVERY-OCT10.json.
Current correction: End authored traversal at observed first third-party context boundary, with three settled prefix checks, verified ordering/root, and no loader/continuation before that boundary. Retain bounded observed context; no infinite third-party scrolling. Delayed author insertion included; author-scope loader/unresolved control remains partial. Two FAIL-before regressions; all41 x checks passed across full39 and focused4 invocations; content build PASS. Installed content-only minimized probe settled authored end with three prefix checks, context boundary2069351876923908420 and no infinite scroll. Actual run_9a630d passed the exact viral quote through canonical member verification and durable storage; docs/X-QUOTE-OWNERSHIP-LIVE-OCT10.json.200 still OPEN.
Latest observation: Actual run_87bed0 stopped97 verified roots when reusable detail route2107868190533726282 stayed blank with primary Loading timeline for8s. NAVIGATE_X_DETAIL failed before extraction, bypassing the existing one-reload recovery. X stall cause remains unknown; missing navigation-phase recovery is established from source/trace. No200PASS.
Tried current correction: NAVIGATE classifies only zero-card requested-route timeout X_PAGE_NOT_MOUNTED. Worker routes this exact error through existing single reload, checks requested URL and propagates a second failure. Two FAIL-before recovery tests;96 navigation/worker/content/extraction tests PASS. Source stall cause not inferred. docs/X-NAVIGATION-BLANK-RECOVERY-OCT10.json. Production build PASS; installed correction NOTRUN.
Latest network evidence: User confirms a brief Wi-Fi outage caused run_20261010_135149_be8f48 reload error at2108684079751368800 after7 roots. This does not establish the cause of run_87bed0. Current source uses wall-clock deadlines and immediate reload-screen failure; no offline pause/recovery.
Unverified: Brief/long offline pause, reconnection to same item, Stop during outage, no false source end or lost committed data.
Tried network durability: Content polling/account/navigation/Show more and worker deadlines pause while offline; semantic source Retry in place on reconnect; owned-tab sender-validated network state, serialized15s Core heartbeat and server-timed offline intervals prevent35min watchdog false expiry without exempting dead workers. Diagnostics labels network waiting.100 then102 focused checks,6 outage checks and5 temporary-DB HTTP/watchdog checks PASS; full production build PASS. Installed behavior not yet verified.
Installed probe: run_0a7d5f survived5.9s owned-tab offline interval, resumed and committed4 roots plus full9102-character article/161blocks with exact hashes. Long fault began but observer mistakenly treated expected STORAGE_BUSY on its new network receipt read as fatal; run interrupted/Stop acknowledged, errors=[]/Core healthy. This is a tool-only incomplete probe; no long-outage PASS. Network receipt now uses existing explicit retryable-busy handling, and fault starts only with an uncommitted detail target.
Live network scoped PASS: run_f88a39 retained same uncommitted2108905605167477157 through60.05s offline then stored exact440chars/hash, resumed after second5.97s outage;36 offline observations/30 waiting UI observations, renewed Core interval. Offline Stop ACK0.439s, terminal interrupted/errors=[],owned-window cleanup. docs/X-NETWORK-LIVE-OCT10.json. Retry screen/bootstrap/>35min actual outage remain NOTRUN; whole X/200 OPEN. Stop callback reporting inconsistency tracked OF-003.
Latest repeated-outage failure: run_77a7e8 stopped77 distinct roots/138readback keys at2107915360708210908. Detailed trace contradicts the initial "all online" summary: step369â€“370 explicitly offline/lost-connection+Retry, step371 online/error-cleared/loading after actual Retry, later same-tab reload, step379 offline again with X account settings HTTP-0 and source reload error. Core recorded89.9s offline before second interval. No diagnostic fault injection configured. Initial online-only hypothesis withdrawn. docs/X-ONLINE-RELOAD-FAILURE-OCT10.json.
User confirms another ten-minute Wi-Fi outage; no speculative environment diagnosis. Current repair: NAV/EXTRACT handlers returned a mount failure as terminal even when a new offline interval overlapped their recovery. A newly loaded document also did not publish initial online state, leaving stale per-tab offline state possible. Current correction retries the same mount operation only after a newly observed offline interval, keeps normal source failure bounded, and publishes initial document state. 95 focused checks PASS; repeated ten-minute fixture and online-failure negative checks PASS; full build PASS. Installed minimized run_cddac3 held/saved the same post through60s offline, resumed after a second outage, and acknowledged offline Stop with no Core errors and owned-window cleanup. Evidence: docs/X-REPEATED-OUTAGE-RETEST-OCT10.json. Natural repeated outage during full document reload remains unverified.
Latest entry failure: run_06e62f reached late new-post notification but expired the8s entry budget before Posts; observer page read also timed out. Core healthy/terminal failed/no active run. Increase only entry settling budget to30online seconds; retain correct-source and no-Home guards. Focused slow-card/destination regression PASS; installed run_b7a4c1 successfully entered and collected123 distinct roots.
Latest: run_b7a4c1 preserved/resumed after observer loss, reached123 verified roots, then failed on parent2107567651065389484/quote2107527209598722502 with QUOTED_THREAD_INCOMPLETE. Exact canonical DOM shows Dean -> Khushi -> Claude nested quote chain. Khushi has one own authored post before third-party replies, but the inherited thread requirement forced Khushi itself to be a thread. Repair follows a nested quote only after verified own-prefix end, then requires the nested canonical thread to be complete with member verification and matching quote identity. 89 focused tests/full build PASS. Installed minimized worker recursively verified Dean/Khushi and both Claude canonical members; retained response delivered through installed X_BATCH/outbox/Core after diagnostic interruption. Durable receipt and exact HTTP raw/clean/quote IDs plus full thread members/order/coverage PASS. Focused dispatch is not timeline/UI/200 proof. Observer quote check now follows the identity-linked quote chain, rejects mismatched/cyclic chains. docs/X-NESTED-QUOTE-WORKER-RESPONSE-OCT10.json; docs/X-NESTED-QUOTE-STORAGE-OCT10.json. No replay123 roots for diagnosis. docs/X-PAUSE-RUN-123-RESULT-OCT10.json.200 remains NOTPASSED.

Dependencies: Matching extension/Profile5; OF-005,042.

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
Evidence: UI0 versus Core166/50 at01:32; latest-build live retest at01:48â€“01:49 showed50cards/166items and matching first IDs.; refs: LIBRARY_REQUEST_FAILED,LIBRARY_RESPONSE_INVALID,SEARCH_FAILED,UNCONFIRMED.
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
Latest decisive evidence: run099ca3 live slow-read stack MainThread logging.flush/Uvicorn access log while inference is on a worker. Second sample at DuckDB cursor creation. Paired40k-line probe: native files2.178s/exit7/all lines; PowerShell output pipes still running10.084s/partial stdout. Native-file Managed launch installed through actual Start backend click. Host601â€“626MB available/8GB and153â€“2010pages/sec: pressure remains a candidate, not a proven root cause.
Tried: Synchronous routes execute in worker pool; nonblocking status has explicitly dated verified snapshot or retryable503, receipts503 preserve observer pending batches; task priorityNormal; Managed output directly to native file handles; no duplicate Core/repeated healthy-listener restart. All other retained fixes and detailed measurements: docs/CORE-RELIABILITY-CHECKS-OCT09.md, docs/X-RECEIPT-BUSY-CHECKS-OCT09.md and docs/X-CAPTURE-OCT09.jsonl.
Latest UI: Serialized receipt reads verified through actual offline Start click: shared header and current X receipt agree with HTTP after64.384s; docs/CORE-START-UI-SERIAL-RETEST-OCT09.json. Two UI tests PASS15.28s and final production build PASS.
Latest observed: During25fade RSS discovery, Diagnostics/run GET twice503; cached status/health remained available. Observer paused same X018dd9 with actual collector ACK, then Resume completed1root. No daemon exit or network/lock cause inferred. MODEL-INGEST-LIVE-OCT11.json.
Explicit sync gap: `/v1/youtube/sync` still called blocking coordinator inside async endpoint. A source barrier reproduced health waiting over1s (FAIL); await asyncio.to_thread fixes it (PASS), preserving source arguments/response and sole owner. Three responsiveness/staged/atomic regressions PASS. Installed slow source check pending; this does not explain every historical timeout.
Next: Verify serialized UI receipts and direct-file collector latency with slow-call stacks, thenâ‰¥200 traversal. Do not extend timeout or attribute cause from an idle post-failure stack.
Unverified: Categorical responsiveness under all resource states, full busy UI/long soak, every other subsystem's blocking routes. Exact earlier exits remain separate OF-001.
Dependencies: Sole liveDB HTTP owner, task/current child identity, matching installed UI. Related OF-001/009/011/005.

## OF-034 - Capture cap skips last allowed post / false overlap
Status: FIXED (test-verified)
Hypothesis / established cause: >=max after increment skipped final post and fabricated overlap.
Evidence: One-post fixture saved0/falseoverlap; fixed source checks before another acceptance then flushes allowed count.; refs: 18:30,19:51,run_20261007_021830_8cbaeb.
Tried: Cap/account fixtures/build PASS; cap3 live reached third ordinary tweet after two thread attempts.
Unverified: Full cap/checkpoint behavior at release andâ‰¥200 gate NOTRUN.
Next: Restore/verify checkpoint after wide gate.
Dependencies: cap220/checkpoint bypass

## OF-035 - Status uses wrong states/times/counters
- Status: FIXED live scoped date/archive-label/busy wording; broader reporting gates separate.
- Established cause: Last attempted formerly preferred X regardless of later YouTube attempt; archive count formerly labeled New saved. Current storage_busy text claims Saving content even though the busy flag can mean a concurrent read.
- Evidence: OVERVIEW-REPORTING-LIVE-OCT12.json corrected timestamp and679Saved items; STATUS-LABELS-LIVE-OCT11.json issue count/Unknown coverage. POPUP-MISMATCH-OPEN-X-OCT12.json actual popup Saving content while no active run.
- Tried/results: Select latest source attempt, label archive total Saved items; two regressions/build/native check PASS. Historical unresolved issues remain issue counts, not lost-parent counts.
- Tried/results: Generic Storage is busy wording replaces unproven write claim; known account/DB blockers retain headline priority. Three focused tests/full production build PASS.
- Installed result: Actual420x600toolbar popup during3concurrent read-only owner searches displays Storage is busy, never Saving content; all searches succeed and Core remains ready. Original window remains minimized. docs/STORAGE-BUSY-WORDING-OCT12.json.
- Not tried: Broader reporting/clock exceptions in release matrix.
- Dependencies: Do not infer a write or Core outage from owner read contention; preserve cached-snapshot disclosure. Related OF040.
- Current observation: installed Overview794 versus unfiltered Library798. Status sums raw tweet/article/transcript rows, omits thread-only sources and overcounts alternate caption tracks/orphans. API kind totals577tweets/56threads/12articles/205videos confirm differing rules.
- Current fix: scalar canonical-family union uses the same tweet/thread and transcript joins as Library; raw source-row counters stay unchanged. Regression includes shared tweet/thread root, thread-only source, article sharing its numeric identity, three caption tracks and an orphan transcript; FAIL-before status7 versus Library5. 51focused API/reporting/responsiveness tests PASS. Installed owner Saved items798 equals unfiltered Library798; channels/settings SHA/two full parents/source counts unchanged and no active runs. Native Overview798 and Library798 PASS; owned window closed and original windows exactly unchanged. docs/SAVED-SOURCE-COUNTER-OCT12.json.
- Next: broader reporting exceptions only; canonical saved-total mismatch fixed and live verified.


## OF-036 - Parent identity/date and quoted text ownership
Status: OPEN
Established cause: extractTweet selects the first descendant tweetText even when it belongs only to a nested quote. Ordinary quotes lack canonical detail capture; quote-only outer posts can therefore store clipped quoted prose as their own complete text.
Evidence: docs/X-AUTHORED-END-LIVE-PROBE-OCT10.json: installed minimized viral thread settles source end at MicroLaunch2069351876923908420 after three prefix checks. Members2069416930281426977 and2069830600664768876 contain only nested quote text (85/280 chars), but returned members copy it into outer raw_text. Content-only probe is not worker/storage proof.
Tried: Two regressions FAILED before fix. Parent text/permalink excludes nested quotes; ordinary quoted posts now opened and recursively verified, thread intent retained. Worker flattens complete quote/article/related records and rejects partial quoted posts.83 extraction/content/worker tests PASS; production build PASS. Installed run_9a630d passed viral quote through worker/member verification/durable receipt/exact HTTP readbacks. Two outer quote-only records are empty own prose and reference canonical quote records. docs/X-QUOTE-OWNERSHIP-LIVE-OCT10.json.
Unverified: Broader metadata and quote corpus coverage;200/lifecycle gates remain OPEN.
Latest failure: Actual minimized run_9a630d stopped107 verified roots/190 readback keys at2107664952248992183. Timeline request expect_article=true/expect_quoted_thread=true; canonical content reports no quote opening control. Direct installed DOM confirms quoted article control has User-Name/article-cover-image but no tweetText. The quote opening selector wrongly requires tweetText; quoted article must require full body instead of a multi-post thread. docs/X-ARTICLE-QUOTE-CONTROL-OCT10.json. Run terminal failed with one capture failure and owned windows closed. No200PASS.
Tried current correction: Accept quote controls with author plus article preview even without tweetText; require canonical full article body. Article previews no longer set quoted-thread intent.84 extraction/content/worker tests and content build PASS. Installed minimized exact-parent probe opened quote2106847718639632443; canonical full article10729chars with source-end proof PASS. docs/X-QUOTED-ARTICLE-INSTALLED-PROBE-OCT10.json. Worker/storage and200 still OPEN.
Next: Verify exact2107664952248992183 full quoted article through installed collector/durable storage before200 restart.
Dependencies: Matching build/Profile5; OF-025,041. Core HTTP only.

## OF-037 - Legacy structurally empty threads show COMPLETE
Status: FIXED (test-verified)
Hypothesis / established cause: Complete rows structurally empty.
Evidence: Five IDs2102536313010520125,2102814245230416280,2102415689307041933,2102833386947793355,2102107618005426459; four lacked Library text/author..
Tried: Targeted empty-completeâ†’partial repair preserves text/rows; UI missing-capture feedback; seven Python regressions PASS.
Unverified: All five current API/UI repair readbacks NOTRUN.
Next: Read five repaired rows over Core.
Dependencies: Core HTTP only

## OF-038 - Thread semantic ranking ignores vectors / noise negatives
Status: OPEN
Hypothesis / established cause: Thread vectors omitted; rank-only fusion still admits weak negatives.
Evidence: Actual paraphrase rank1 keyword_rank=null degraded=false; Antarctic glacial sediment stratigraphy returned same2threads/identical RRF scores..
Tried: Same-model member vectors/matched offsets/incompatible-model guards; isolated positive/orthogonal negative PASS.
Evidence current: Installed full archive X negative query returned100 tweets/6articles/21threads, maximum cosine0.1478/0.146526/0.114098 despite no keyword match. Returned snippets are unrelated cold-email material. YouTube corpus contains biology/geology-related captions, so the same query is not a valid whole-corpus absence assertion. docs/SEMANTIC-LIVE-OCT11.json.
Tried current: Conservative cosine floor0.20 excludes measured X noise while retaining observed paraphrasesâ‰¥0.27; lexical fallback remains independent. All now includes stored threads; unknown source dates are excluded by explicit date filters rather than using archive update times. Whole-word phrase matching no longer matches cat inside category.20 focused source/search/degraded/backfill tests plus3 boundary tests PASS; installed gate pending.
Installed scoped PASS: actual Tweet/Thread/Article filters+Search show zero matches for Antarctic query. Actual4kind positive filters show pure semantic visible results with keyword_rank=null/degraded=false. docs/SEMANTIC-LIVE-OCT11.json installed_checks. All includes47stored threads. Remaining full detail/performance gates are OF-050; natural YouTube negatives are corpus-sensitive, not assumed empty.
Dependencies: X-first order; no guessed threshold

## OF-039 - Library remains OFFLINE after Core recovery
Status: FIXED installed Library/header recovery scope.
Hypothesis / established cause: Library never received Core recovery transition.
Evidence: After controlled restart header Core Connected while Library OFFLINE/0 without user Search..
Tried: Connected transition refetch preserving query/filter/latest owner; four Library tests/build PASS.
Settings recovery: Actual installed Settings remained "Loading configuration..." with Core Connected after managed restart. Established cause: failed initial fetch leaves settings=NULL and null renders loading indefinitely; no reconnect consumer. Two regressions FAIL-before. Source now exposes Retry settings and reloads absent configuration on Core recovery while preserving already-loaded unsaved edits.
Unverified: Live recovery retest NOTRUN.
Next: Verify offlineâ†’online Library recovery.
Dependencies: X inactive

## OF-040 - Queued delivery falsely counted saved / replay counter inflation
Latest installed failure: dbda4d storage-read fault returns PARTIAL/saved0/queued1 and IDB retains full parent; Overview hardcodes0Pending and source-card Retry calls recollection. UI now reads actual queued batches and routes DB_COMMIT_FAILED/X_BATCH_QUEUED to existing REPLAY_OUTBOX;8focused UI tests PASS, installed retest next. docs/STORAGE-FAILURE-LIVE-OCT11.json.
Status: OPEN
Hypothesis / established cause: False saved/receipt gaps; nested-vector binding slow.
Evidence: run_20261007_032015_cd0074 success/saved7 but seven IDB records queued; eventual replay49processed/48updated/saved8 for seven records.; refs: batch_1791343298605_1pic8n4,e459545.
Tried: Atomic originalrecords SHA receipt in runs.coverage, all writes/counts/receipt transaction, embeddings outside lock; queued/committed separate; pre-send outbox durability; rollback/idempotency fixtures PASS.
Unverified: run_20261007_094829_7bff3b queued2 despite committed12773.6659ms; embedding2032.6057ms/lock0.369ms/commit16.2464ms. V7cause/replay gates OPEN.
Fix: 4b82588 separate30s/health8s; live run_20261007_095657_309920 accepted2updates in11804ms/64711bytes.
Cause: Nested-vector binding7529ms/import probes; JSON33ms. Repair preserves FLOAT[384][]: docs/X-V20-VECTOR-BINDING-REPAIR.json.
Next: Live collector batch; independent binding5587.6ms list/11.27ms JSON, exact floats retained. Transcript equivalent pending.
Dependencies: OF-003,OF-033

Current live recovery: dbda4d app/popup Retry retains IDB1 on controlled storage failure; removing fault and actual popup Retry commits once, IDB0, saved0/updated1/records_processed1, source fields unchanged. Original partial/queued_at_finish1 remains. Successful replay leaves seven delivery errors unresolved (new confirmed defect). Fix: track distinct committed replay receipt keys under batch transaction; resolve delivery-coded errors only when accepted counts cover queued records, retain unrelated errors and historical outcome. Eight focused Python regressions PASS; installed repair retest next. docs/STORAGE-FAILURE-LIVE-OCT11.json.

Installed managed repair PASS: same actual captured batch sent twice through installed X_BATCH returns replayed:true; run counts unchanged, IDB0, all seven delivery errors resolved, historical partial/queued1 retained. Diagnostics labels all seven Resolved. Remaining discovered UI defect: app's failed Retry banner persists after popup recovery; clear only a tracked delivery Retry error when fresh Core status no longer reports delivery errors. Eight app/popup regressions and production build PASS. Clear requires fresh Core no delivery errors AND actual IDB0; IDB failure cannot falsely clear. Installed exact same-view failure remains across poll; popup Retry commits once and mounted app banner clears. Managed Core remains healthy; network fault removed.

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
Fix: Canonical article scrolls in bounded viewport steps and requires4stable bottom/body/height observations without loading. Full-body presence getsâ‰¤30s, missing body retains18s deadline; body length alone cannot close capture.
Unverified: Live installed lazy article source end/storage and broad article corpus OPEN.
Tried: Lazy-end regression FAIL-before/PASS-after; missing marker/deleted body/quoted/direct article cases17PASS, stalled-above-bottom rejection PASS with sufficiently long one-paragraph input isolating failed scrolling (large-DOM fixture had hit real5s timeout).18focused cases collectively PASS; production build PASS. Live pending.
Next: Actual collector article case and HTTP full-body proof.
Dependencies: OF-003,OF-046; docs/X-ARTICLE-PREVIEW-DOM.json.

## OF-042 - Background/minimized X rendering / debugger cancellation
Status: OPEN
Hypothesis / established cause: Historical popup placement/notice dismissal proved for their cases. Oct09 normal viewport708px stayed blank, then native focus detached; current cause unknown because handler discarded reason. No claim of user dismissal for this run.
Evidence: Native focus1â†’179 frames/7â†’37ticks versus0frames/3ticks; user confirmed notice dismissal in run_20261007_044751_262b8f canceled both native sessions.; refs: 2107501666916319233,d3d48fe,docs/X-BACKGROUND-CAPTURE.md,run_20261007_044247_649866,src/+/refs/heads/main/chrome/browser/extensions/api/debugger/debugger_api.cc. tests/build.
Tried: V9 original1705396376 preserved; nativefocus tests PASS; minimized thread3members/source-endtrue.
Unverified: v10 run_20261007_100207_8b3f5d firstdetail2107664952248992183 hidden/zero viewport at10:02:16.948726Z; stopped0items. â‰¥200 NOTPASSED; no auto-reattach.
Fix: Normal owned window plus misplaced-tab guard;44tests/build PASS. Probe normal1705397079 retained detail1705397081, viewport650/cards1; popup1705397072 returned original1705396376; docs/X-DETAIL-WINDOW-PLACEMENT.json.
Evidence: Repaired-build run_20261009_162500_bc54c0 failed first Mitchell thread with hidden/no-viewport at28s; working window final state=minimized (prior successful probe=maximized). Observer omitted visibility/window-state at failure, so minimized owned window versus lost focus emulation remains unconfirmed.
Self-audit: actual collector/profile/Core/source unchanged; browser observer only attaches/reads/detaches, no window commands. Prior1ab1c2 working reference. Native detach not reported on this run, unlike ab33c1.
Prediction: If window minimization caused the hidden guard, next bounded same-case observation will show owned state=minimized at or before hidden; if normal and visibility hidden, that candidate is disproved. Record visibility/viewport/focus/window state; no speculative rendering fix.
Confirmed: Diagnostic run_20261009_162637_892061 owned1705401014 changed normalâ†’minimized atstep8; observer stopped immediately. Original1705400923 remained minimized. Native visibility emulation alone does not maintain an unminimized window. User confirmed manual minimization; production must support it.
Superseded fix: Run-owned window auto-restoration tested24cases/build but conflicts with Oct09 user clarified minimized requirement; removed. Never restore user-minimized windows.
Working reference: run_20261009_162951_24cc05 exact combined parent/quoted thread committed: parent2108196725764825346 quote2088654122807603502; complete quote members2088654122807603502/2088654475619934278. Window normal; not minimized acceptance.
Confirmed: Actual minimized run90b6c9 showed timeline visibility=visible/focus=true/height650 but newly created detail visibility=visible/focus=true/height0; guard failed. Atomic new-tab probe reproduced0x0, then native device metrics produced1000x800 and1â†’3cards/585â†’1211chars while window stayed minimized. docs/X-MINIMIZED-NEW-TAB-PROBE-OCT09.json.
Fix: Native metrics on run-owned X tabs, clear on release; no restore/focus changes or auto-reattach. Official ChromeDevTools protocol Emulation.setDeviceMetricsOverride specifies inner dimensions.
Evidence: 22focused tests/build PASS. Actual collector6780eb kept owned1705401068 minimized, all observed detail viewports800px, committed3roots plus related verified members; zero errors and owned cleanup. docs/X-MINIMIZED-COMBINED-THREAD-READBACK.json. Scoped minimized case PASS; longer200run pending.
Latest observation: Scheduled run_20261011_133812_b3e7f2 failed exact2109238589360058576 at09:39:05EDT with DETAIL_EXTRACTION_FAILED and hidden/viewport guard. No observer was attached before failure; actual dimensions/visibility at failure were not persisted. Core storage/health available; collector cleaned up its owned tabs. User reports automatic scheduled start; Core scheduled error agrees. Existing unrelated X tabs preserved.
Exact installed probe: same2109238589360058576 complete extraction while owned window remained minimized, native focus true, visibility visible,1000x800 throughout six samples. docs/X-EXACT-MINIMIZED-DETAIL-OCT11.json. This disproves a content-specific/minimized-always failure; scheduled failure cause remains unknown. Hidden guard now persists visibility/dimensions/focus/path/ready/cards.3focused viewport regressions/content build PASS; no speculative recovery/focus change.
Installed production retest605549: observed notificationsâ†’timelineâ†’failed root2109238589360058576â†’second root2109104520295039383; all measured pages visible/height651or800. Success2saved/0failed/3examined at saved checkpoint; owned cleanup. Failed root raw/clean text exactly matches minimized probe782clean chars. docs/X-SCHEDULED-RETEST-OCT11.jsonl and X-SCHEDULED-RETEST-READBACK-OCT11.json. No behavior recovery patch or broad prefix replay; intermittent scheduled cause remains unconfirmed.
Next: Preserve new viewport error context if scheduled failure recurs; continue remaining controls on healthy runtime. run_20261009_161022_ab33c1 failed at48s/background rendering disconnected; zero stored/owned cleanup. Compare d02e20 working entry/detail versus blank ab33c1; same context/Core, native permission, load/renderer and network states remain candidates. No blind broad retry.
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
Unverified: Fullâ‰¥200/source-end acceptance OPEN; historical source_end stop_reason null.
Next: Verify â‰¥200 actual timeline items.
Dependencies: Checkpoint bypass/cap220; Related OF-005

## OF-046 - Thread budget expires during bottom settlement
Status: FIXED (live-verified)
Hypothesis / established cause: 26passes left only one of three bottom checks.
Evidence: V7 root2106847718639632443 source_end=false/bottom_checks1 though two members canonically verified; live retake04b8907 source_endtrue/bottom_checks3.; refs: 2107154102635401664,X_PROGRESS.
Tried: Boundedâ‰¤3extra passes only when bottom settlement began; v9 HTTP two-member thread complete/member_detail_verified/source_endtrue/bottom_checks3.
Unverified: Article root blank completeness FAIL separately OF-041; traversal success is limited to exact target.
Next: Verify longer late-bottom thread.
Dependencies: OF-041

## OF-047 - Fresh notifications entry / delayed source mount
Status: OPEN
Hypothesis / established cause: Earlier minimized rendering failure remains distinct. Fresh650px viewport failed after5s; next run mounted notification cells after2s and entered timeline around6s. Two-second source search plus unrelated-cell fallback reproduced as defects; historical failure not fully attributed.
Evidence: run_20261007_085628_73ad77 zero records: Posts heading missing or timeline not reached. Refusing Home fallback.; refs: X_COLLECTION_FAILED,b53a40b,docs/X-COLLECTION-WINDOW-SPEC-AMENDMENT.json.. docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl.
Tried: Owned normal window/native focus; bounded8s source/heading settlement with cancellation/challenge guards; removed unrelated/loading-cell fallback. Delayed3s notification and unrelated-cell regressions FAIL-before/PASS-after; no-Home deadline test PASS with fake timers; production build PASS.
Unverified: V9 interrupted123updates; â‰¥200 NOTPASSED, unique parent count unavailable; no article-body PASS.
Latest: run_20261009_215624_0bc95f failed on Mitchell2108573726971478122 after4 verified timeline roots/6 tweet readbacks. Native800px page was mounted but showed h2 "Something went wrong, but donâ€™t fret â€” itâ€™s not your fault." and Refresh, with zero posts. Collector falsely reported logout; terminal failed receipt and owned-tab cleanup preserved in docs/X-CAPTURE-OCT09.jsonl.
Tried: Exact live-heading fixture FAIL-before (reported logout), PASS-after text-based Retry/Refresh + heading detection;25 focused preflight/worker tests PASS, including existing one-reload/persistent-failure cases. Existing bounded owned-tab reload reused, no new retry loop.
Next: Install content build, verify actual recovery if X error recurs, then resume minimized traversal. â‰¥200 and article-end gates remain OPEN.
Dependencies: Run-owned native viewport/focus emulation; minimized collection remains required. Related OF-042


## OF-048 - Embedding failure logging raises NameError
Status: FIXED (test-verified; installed degraded-model path NOTRUN)
Established cause: repository._auto_embed referenced undefined logger when model generation failed.
Evidence: New temp-DB test reproduced original RuntimeError followed by NameError; after defining the module logger the same test passes, original error is logged, full source survives and vectors remain NULL.
Tried: Added logging.getLogger(__name__) only; test_repository.test_embedding_error_preserves_source_and_logs_original_failure PASS. No live Core restart for this dependency-only source repair.
Unverified: Installed unavailable-model/degraded UI and backfill recovery; do not claim vectors complete from graceful persistence.
Next: Verify live model failure visibility during embedding phase after X.
Dependencies: OF-033,038; production Core HTTP only.

## OF-049 - Empty source indexed as placeholder/metadata
Status: FIXED (installed empty-parent cleanup; degraded recovery source-tested)
Established cause: generate_content_embeddings stripped source and substituted fallback metadata or [empty content]. Source offsets then refer to invented text.
Evidence: Core HTTP audit492tweets/11articles/124transcript tracks found12empty tweets and legacy test_art_123 with non-parent spans. All nonempty rows passed hash/span/vector checks. docs/EMBEDDING-RETAINED-AUDIT-OCT11.json.
Tried: Empty source now returns no text vectors/spans without model load; nonempty source preserves original character offsets. Existing Core maintenance endpoint removes historical vectors from empty parents, excludes them from backfill, retains every archive row and source field.14 focused source/repository/thread regressions PASS.
Installed evidence: Existing owner maintenance cleared13 pairs,0new embeddings/0errors; all13 preimages compare equal for every non-vector field and retained rows are present. No archive deletion/source rewrite.
Additional repair: Nonempty [] vectors after degraded generation are now backfill-eligible; empty generation cannot be counted as success. Test retains source, reports failure, then repairs after model recovery.
Unverified: Actual model-loss/recovery gate; semantic negatives remain OF-038.
Next: Continue installed retrieval gates; do not re-run broad storage audit without a new risk.
Dependencies: Sole Core owner; no direct live database access.

## OF-050 - Library detail and large-search delivery
Status: FIXED (installed parent/cue/pagination scope; model-outage and broader release performance gates remain open)
Established cause: Non-thread View full reused search data without fetching the stored parent, so transcript cues and article blocks never reached the modal. Search returned full parents and performed blocking model/DB work in async HTTP handlers. Library had no controls beyond first50; same-ID different kinds shared React keys.
Evidence: Live Library stayed Loading/Core Stale during video search; Core remained healthy/listening and its health request took5.55s. Source inspection proves synchronous search inside async endpoint and missing transcript-detail call. Direct parent/49cue artifact is retained for SHlrUAkkWI0. Whole-project shutdown was not attempted.
Tried: Search excerpts only; full parent detail fetched on click with exact language/generated metadata. Transcript UI requests omit vector payload but retain full text/raw/normalized cues; timestamps use source milliseconds. Namespaced kind/ID keys and dedup preserve distinct sources. Previous/Next50 controls and explicit degraded keyword warning added. Search uses worker thread; video/transcript/list reads and backfill use sync routes.23 API/search/responsiveness tests plus expanded15-route wait check PASS;3 Library regressions PASS after correcting fixture timestamp suffix. First build exposed missing degraded DTO type, corrected; final full TypeScript/Vite/content/native-host build PASS.
Installed: SHlrUAkkWI0 actual card click displays all49cue texts in source order and all49timestamp URLs match source milliseconds. Actual last2:53 link opens owned YouTube target at173s; closed only that target; modal footer Close succeeds. Search delivery46264bytes/280char excerpts; cold GET10.89s/POST7.08s while health stays ready(max1.50s/1.05s).30s search budget replaces8s after measured cold query; ordinary API timeout unchanged; Search/filter disabled while loading. Full build assets app-CGzgQpX5/api-BFpiJqaP installed. Evidence: docs/SEMANTIC-LIVE-OCT11.json.
Installed additional PASS: all161article blocks/9102char parent in order; full tweet text; all3thread members and complete coverage match Core getters. Next51â€“100 disjoint from first50, Previous restores same50; header/Escape/footer close verified. Evidence: docs/SEMANTIC-LIVE-OCT11.json.
Unverified: Natural model outage and broader release performance gate.
Next: Verify remaining Library parent/close/page controls, then remaining app controls.
Dependencies: No active run; retained archive must remain unchanged.

## OF-051 - Legacy Library results display Invalid date
Status: FIXED (live scoped)
Observed: Actual Video search Lex trains shows Invalid date for several stored records, including DHH podcast474 and Sundar Pichai471.
Evidence: Installed browser DOM captured during Library test; formatFriendlyDate returns Invalid date for values Date cannot parse.
Established cause: Core search returns date=unknown with no published_at for both records. No known date exists in the response; formatter exposes Invalid date instead of an honest unknown state.
Tried: Surgical formatter change returns Unknown date for unparseable values; no source date invention/data mutation. Actual same legacy Video/Lex trains search shows Unknown date and no Invalid date; docs/SEMANTIC-LIVE-OCT11.json.
Next: None for this display defect; original unknown source dates remain preserved.
Dependencies: Library detail/pagination gate first.

## OF-052 - Channel actions and retry hide rejected responses
Status: OPEN (source-confirmed product failure; live rejection gate pending)
Established cause: app.tsx and popup.tsx toggle/delete/retry await ApiResponse but ignore ok=false. ChannelsTab closes remove modal after any resolved response and toggle has no rejection handling.
Evidence: Direct source inspection of both entry points and ChannelsTab handlers.
Tried: Both app/popup response.ok guards and visible retry errors; ChannelsTab catches toggle/removal errors, disables overlapping toggle requests and preserves removal dialog on failure.5focused UI tests/full build PASS. Installed app Andrew Huberman exact-channel network block: toggle error visible/enabled unchanged; Stop Tracking error visible/dialog retained; unblock+same confirmation accepted/disabled; actual toggle restores enabled. docs/CHANNEL-CONTROLS-OCT11.json.
Installed popup.html owned-tab rejection PASS: toggle does not change state; remove dialog retained on rejection; Cancel closes; all four channel fields unchanged. Toolbar opening NOTRUN.
Installed additional failure: Popup Confirm Add with exact channel POST blocked retains preview, but its only alert is outside the active dialog behind the backdrop. Core/channel state unchanged; docs/POPUP-NAVIGATION-OCT11.json.
Unverified: Actual source Retry rejection/cooldown; in-dialog add failure retest PASS in popup.html. ChannelsTab catches failed/throwing add and retains dialog with its own alert; app/popup propagate API message; Close is disabled during an outstanding write. Six focused tests/full build PASS. Exact installed rejected Confirm Add has alert inside dialog and unchanged channel state; Close dismisses. Wrapped source-link box center missed text (tool geometry); first inline content quad click opened exact canonical URL, closed only owned target.
Next: Verify actual source Retry error feedback after cooldown; installed app/popup channel rejection complete.
Dependencies: Existing four channels/data must be preserved; use browser-local network fault for live rejection.

## OF-053 - Backup pruning and error reporting
Status: FIXED (installed normal backup/receipt scope; exceptional release gates pending)
Established cause: copy2 preserves source mtime; newly verified copy could sort older than retained backups and be pruned. Core exception tuple names nonexistent maintenance.DiskSpaceError, masking actual failure. Settings expects path while Core returns backup_file.
Evidence: Source inspection and new future-mtime retained-backup regression; explicit simulated InsufficientDiskSpaceError endpoint test.
Tried: Exclude just-verified final copy from pruning; persist atomic last_verified_backup.json only after verified finalize; Diagnostics reports retained matching-size receipt; correct typed API/path and catch MaintenanceError.19temp-DB tests PASS,6UI regressions/full build PASS; final receipt-OSError guard compile PASS.
Installed scope PASS: actual Create Backup Nowâ†’returned exact backup path; retained receipt matches Diagnostics; independent readonly COPY verification all8tables/runs query; X494/YouTube134counts unchanged. docs/DIAGNOSTICS-BACKUP-OCT11.json.
Confirmed standalone pruning defect: a newer corrupt file displaced the sole valid backup at max_backups=1; temporary-file regression FAIL-before. Pruning now verifies candidates read-only and protects a usable copy. 12 maintenance regressions PASS. Copies of the actual verified backup reject corruption and retain the sole usable copy during max_backups=1 pruning; retained/original SHA256 unchanged. Actual-space preflight with required free bytes above availability rejects before creating a backup/temp file; Core ready/no active runs. docs/BACKUP-SAFETY-OCT12.json. Probe originally tried full read_bytes and hit MemoryError; streaming SHA256 completed, no archive bytes changed.
Unverified: Installed low-disk UI/recovery and broader release gates; corruption/sole-usable pruning on copied real backup PASS.
Next: Remaining release backup exceptional gates; preserve current verified copy.
Dependencies: Sole live DB owner; tests never open production archive; protected backups retained.

## OF-054 - Invalid timezone accepted
Status: FIXED (installed rejection and restored production settings)
Established cause: Core validated schedule times but accepted invalid zone names; scheduler fallback could silently reinterpret them. Actual Settings Save persisted Invalid/Zone and displayed success.
Evidence: docs/SETTINGS-LIVE-OCT11.json retains failed live preimage and exact rejection retest.
Tried: Validate both zone aliases against existing pytz IANA database before persistence. Regression fails before/passes after; six config tests PASS. Windows has no tzdata package, so initial zoneinfo-only validation wrongly rejected UTC; corrected to the same installed pytz database used by scheduler.
Installed: Exact invalid-zone UI Save now shows rejection, rolls draft back and leaves persisted bytes/values unchanged. All edited schedule/limit/language/policy/checkbox aliases saved and survived app reload; originals restored through UI. Target-local settings transport rejection also rolls back without changing Core settings.
Unverified: Scheduled execution boundary remains its separate release gate.
Dependencies: Sole Core owner, managed idle install; current production values preserved.
Next: None for invalid-zone persistence defect.

## OF-055 - MCP duplicate handle prefix
Status: FIXED (installed nine-tool output retest)
Established cause: MCP formatters add @ to stored handles that already include it. All nine actual SSE outputs showed @@ despite intact source text.
Evidence: docs/MCP-LIVE-OCT11.json; real thread/article/transcript full text and order readback match.
Tried: Strip existing prefix only in output formatters, preserving stored metadata. Seven formatter regressions FAIL-before/PASS-after; pagination/config-preservation tests PASS. All nine installed tools retested with no duplicate prefix/errors. Actual disjoint recent-tweet pages and canonical article URL/ID lookup PASS; Core healthy.
Unverified: Remaining ambiguity/date/degraded and host-assistant gates.
Dependencies: Sole Core DB owner, real SSE client never opens archive.
Next: Remaining retrieval and release gates.

## OF-056 - Settings labels missing accessible field names
Status: FIXED (installed named-field/read-only scope)
Established cause: separate visible label and input/select lack htmlFor/id association. Actual installed AX tree shows blank names for editable timezone/handle/policy/limits/languages and readonly data directory.
Evidence: docs/SETTINGS-ACCESSIBILITY-LIVE-OCT11.json before.
Fix: link ten existing labels to their controls with stable IDs; same values and persistence path. Full build PASS; installed AX labels and native readonly edit rejection PASS, persisted settings unchanged.
Next: None for field-label association; full accessibility release review remains separate.

## OF-057 - Malformed search pagination reported as server failure
Status: FIXED (installed invalid pagination scope)
Established cause: POST search converts limit/offset with int outside validation guard. Actual limit=nope returned500 INTERNAL_SERVER_ERROR/retryable=true; unchanged retained source.
Fix: catch malformed numeric pagination before search; return400 INVALID_PAGINATION. Existing numeric normalization/clamping remains.
Evidence: Eight invalid limit/offset inputs fail before/pass after in one focused temp-DB regression. Idle managed install, actual8HTTPcases400 INVALID_PAGINATION plus valid query1result PASS; Core ready. docs/SEARCH-PAGINATION-LIVE-OCT11.json.
Next: None for malformed pagination.

## OF-058 - Core invents detected X account and always reports match
Status: FIXED (installed account reporting and app/popup mismatch scope)
Established cause: Core hardcodes detected fallback and true match; hidden app polling also leaves status stale after Settings save.
Fix: retain unknown until real X preflight reports identity; authenticate/coalesce worker reports; compare handles case-insensitively. Settings save refreshes app status immediately.
Evidence: docs/ACCOUNT-MISMATCH-LIVE-OCT11.json before; docs/ACCOUNT-REPORTING-RETEST-OCT11.json after. Real hidden signed-in X page reported @OverTimeBharat. Actual Settings changed expected handle: Core false, app/popup warning and disabled Run now, app Open X correct URL. Originals restored, app warning removed. Python regression, 94 existing X/worker tests, 3 reporting tests and full build PASS.
Unverified: Account switching/sign-out during an ongoing collector remains a separate lifecycle gate.
Test limitation: ACCOUNT-RUN-LIVE/HOLD/OBSERVATION artifacts used an older extension in another context; observer missed a reused tab. That run was interrupted and is not evidence for the latest fix. Never select a worker by URL alone or assume collector tabs are newly created.
Next: Observe remaining exact X failure/lifecycle cases with target/context and installed version pinned.

## OF-059 - Batch initial storage failure bypasses outbox failure envelope
Status: FIXED (installed initial storage failure and app/popup recovery scope; broader unknown-ACK gate open)
Established cause: ingest_batch initial get_run executes outside the existing exception handler; FailingDB raises to TestClient instead of structured500 DB_COMMIT_FAILED.
Evidence: backend-regression-oct11.log in Codex session; test_outbox_failure_does_not_acknowledge errors before repair. Initial suite12failures/2errors; corrected stale contracts/import environment. Full256 PASS; docs/BACKEND-REGRESSIONS-OCT11.json.
Tried: extend existing batch failure boundary to run read and preparation. Existing failure regression ERROR-before/PASS-after; structured500/retryable/outbox action and fallback errors.log preserved. No new retry mechanism.
Installed: dbda4d actual collector cap1/checkpoint bypass, controlled IOException before any archive operation. Core DB_COMMIT_FAILED, partial/saved0/queued1; real IDB full tweet retained. docs/STORAGE-FAILURE-LIVE-OCT11.json. Actual app/popup UI recovery/replay PASS: retained full parent, queue1→0, counts updated once, original partial preserved. Managed Core duplicate-receipt retest twice leaves counts unchanged and resolves all seven delivery errors. Cross-view mounted app banner recovery PASS on app-B_ImWvbp. Driver-created5a09c4 transport-fault probe is worker/UI integration, not a new collector or deliberately lost ACK. Seven fault-suite cases remain supporting tests.
Dependencies: Core sole owner; controlled fault raises before archive I/O, never damages bytes. Restore cap220/managed task and remove acceptance flag after recovery.
Next: No further work for observed initial storage envelope; deliberately lost response/process-boundary gate remains OF-040.

## OF-060 - Runtime model encoding aborts keyword retrieval
Status: PARTIAL (query/content/MCP regression PASS; installed fault gate open)
Established cause: embed_query calls model.encode without a failure boundary; search_content also skips a degraded engine permanently.
Evidence: test_runtime_encode_failure_falls_back_and_next_query_recovers raises temporary model failure before keyword results. First two fixture attempts omitted required source fields; corrected before the actual reproduction.
Tried: catch encode failures, preserve source without vectors, mark degraded, and try the retained model on the next request. No model download/reload or background retry mechanism.
Verified: query failure falls back and next request recovers; content failure preserves spans and next call returns384vectors. Empty-result MCP searches previously hid degradation (three reproduced failures); surgical warning added.
Evidence: docs/MODEL-FAILURE-REGRESSIONS-OCT11.json; search14/content1/MCP11 PASS.
Unverified: installed HTTP/MCP/app deliberate outage/recovery.
Dependencies: Core-only live storage; controlled runtime faults must not alter model cache or archive contents.
Next: focused search suite, then install safely and verify exact failure/recovery path.

Current live fault evidence: docs/MODEL-OUTAGE-LIVE-OCT11.json. Temporary session-only encode exception on real SentenceTransformer; actual HTTP keyword results/degraded=true and all three real SSE search tools disclose outage. Remove flag: SAME loaded model returns semantic ranks/degraded=false, SSE warning clears. No archive writes/cache moves/debug endpoint. Managed task restored; browser target disappeared before UI test, so that scope remains NOTRUN.

## OF-061 - Channel re-enable and re-add hide unresolved errors behind Idle
Status: FIXED (installed all four-channel controls retested)
Established cause: channels.update_channel and add_channel force idle on enabled=true despite retained last_error.
Evidence: live popup Andrew disable/restore/remove/restore shows Idle; original status partial and exact last_error remains. Tracking restored true. Earlier helper's whole-row assertion correctly stopped; no new source or archive deletion.
Hypothesis/fix: derive enabled status partial when last_error remains, else idle; disabled stays paused. Do not clear error except actual successful work.
Evidence: new regression FAIL-before/PASS-after; current installed four-channel toggle/Remove/Cancel/Stop Tracking/restore preserves errors and all nonstatus fields, saved video artifacts unchanged. docs/POPUP-CHANNEL-CONTROLS-OCT11.json error_status_retest. Previous Idle badge scope was insufficient for error-state channels.
Unverified: disabling a channel during an in-flight fetch remains a separate gate.
Dependencies: source cooldown, no new fetch needed to validate status; production rows inspected only HTTP.
Next: preserve error and verify current UI/API + saved parents after every control.

## OF-062 - Author alias editing required by plan is absent
Status: FIXED (installed save/cancel/rejected-save/removal and MCP alias scopes)
Established gap: API-CONTRACTS specifies PATCH /v1/authors/{author_id}/aliases and full-app author detail editing; neither route nor UI existed. Repository aliases/search resolution already existed.
Fix: expose current author GET and bounded validated alias replacement PATCH in existing row; return author identity with search results; Library full detail adds inline alias editor with load/retry/save/cancel/error states. No new table or MCP mutation tool.
Evidence:41 focused API tests PASS (identity/timestamps unchanged, Unicode/dedup/removal, invalid payload rollback, unknown404); full production build PASS.
Evidence: docs/AUTHOR-ALIASES-LIVE-OCT11.json. Installed two existing author edits: target-only save rejection preserves aliases/input; retry persists; unsaved Cancel and modal reload preserve state; HTTP ambiguity400 and real SSE candidate/exact/unique-alias retrieval PASS. Both full original author rows restored. Load Retry/overlength validation follow-up is recorded in same artifact.
Unverified: host-assistant synthesis remains a separate release gate.
Next: live edit two existing authors, verify exact/candidate behavior, restore originals.

## OF-063 - Library document dialog leaves keyboard focus on background cards
Status: FIXED (installed keyboard focus regression retested)
Established cause: modal Escape listener exists but opening never focuses the dialog and Tab is unrestricted.
Evidence: docs/LIBRARY-FOCUS-LIVE-OCT11.json before_fix: focused alexh459 underlying card on open; actual Tab moves to theoutboundhero underlying card, both inDialog=false.
Fix: focus Close on open, wrap Tab/ShiftTab across enabled dialog controls, Escape closes, cleanup returns focus to opener. Stabilize Library close callback so status polling cannot reset dialog focus.
Evidence:4 Library regressions/full build PASS; installed app-tUeHxlGl focuses header Close, ShiftTabâ†’footer, Tabâ†’header, seven dynamic alias-editor Tabs stay within dialog,5.5s status poll preserves focus, Escape returns to exact opener. docs/LIBRARY-FOCUS-LIVE-OCT11.json.
Unverified: broad contrast/screen-reader/mobile popup accessibility review remains separate.
Next: focused keyboard regression, build/reload without active runs, exact live before/after.

## OF-064 - Channel dialog keyboard focus escapes to underlying controls
- Status: FIXED for installed preview/removal focus scope; product failure.
- Hypothesis / established cause: Channel dialogs omitted focus trapping/Escape. Native disabling blurs the channel input before async preview mounts; reading activeElement at mount captured BODY. Capture opener before resolution; shared hook traps navigation and restores it.
- Evidence: docs/CHANNEL-INPUT-LIVE-OCT11.json records initial outside focus, first repair trapping PASS but return-focus FAIL, final installed app-DxLth7mt initial/trap/polling/Escape/input restore PASS. Removal Cancel/Confirm wrapping/Escape/exact opener restore PASS. Original four channel rows unchanged.
- Tried / results: Nine component tests and full build PASS. Installed native tests passed; no source mutation/fetch. Canonical link opens exact channel after clicking a real inline fragment; rectangle center hit wrapped-link whitespace. Repeated resolution later failed visibly; cause unconfirmed, original data preserved.
- Not yet tried: Native pending-operation Escape guard (fixture PASS); broader screen-reader review.
- Dependencies: YouTube availability for repeated preview resolution; no automatic source retry added.
- Next action: Close pending-operation scope during a required future add/remove test, without redundant source calls.
- Related: OF-063 (document dialog fixed separately), OF-008 (source availability).

## OF-065 - Embedding tuple becomes inconsistent during model outage recapture
- Status: PARTIAL; source repair verified in isolated DuckDB, installed case NOTRUN.
- Hypothesis / established cause: Upsert SQL treats empty vectors as a replacement but retains old spans. Missing vectors coalesce to old vectors even when source changes. Tweet/article/transcript tuple updates do not track source identity.
- Evidence: tests/unit/test_embedding_recap.py: four tests/eight subtest failures before fix; unchanged source loses vectors, changed source/timing keeps old chunk spans. No production archive writes.
- Tried / results: SQL now updates embeddings/spans/model as one source-aware tuple. Unchanged parent retains matching tuple; changed text/transcript cues clears stale tuple. Existing complete-source non-downgrade remains. Four new plus ten existing repository tests PASS (49.264s); expanded five-test suite including NULL/empty vectors PASS (1.446s). Recovery output normalized from DuckDB tuples for comparison.
- Not yet tried: Installed encoder fault/recovery through real Core/browser; no production archive mutation during source tests.
- Dependencies: Protect complete-source non-downgrade rule; retain vectors only for matching source and transcript timing.
- Next action: Install during idle, verify real query encoder outage/recovery, then ingestion scope.
- Related: OF-060.

## OF-066 - Successful X receipt hides missing semantic indexing
- Status: PARTIAL; installed partial/error/recovery PASS; historical Resolved label installed PASS; shared-ID error isolation/source-card shortcut test-verified, installed retest pending.
- Hypothesis / established cause: Batch ingest omitted missing-vector errors; finish accepted success. Tweet/article ID collision also deduplicated errors across kinds. Source-card Retry originally launched recollection instead of indexing recovery.
- Evidence: docs/MODEL-INGEST-LIVE-OCT11.json original018dd9 falsely success; docs/INDEXING-RECOVERY-LIVE-OCT11.json installed b2a3d4 partial,3newrecords/1root, two full tweets8018/569chars and full article retained without vectors. Overview PARTIAL/error visible; failed Diagnostics retry names missing items, recovery indexes3, resolves errors, source hashes unchanged,384dims/norms recorded.
- Tried / results: Core per-item EMBEDDING_FAILED, terminal partial guard, worker respects receipt, Diagnostics existing backfill control.52UI/worker+6Python PASS; shared-kind resolution2Python PASS; source-card shortcut6UI PASS. Observer503 held SAME b2a3d4/actual collector ACK before Resume; no restart. max posts220 restored; fault removed; managed Core restarted.
- Not yet tried: Installed new shared-kind resolution/Overview and popup Retry shortcut; broader article/transcript outage gates remain OF-060/065.
- Dependencies: Sole Core owner; real model recovered, no fault flag; YouTube cooldown remains until Oct12midnightNY.
- Next action: Build/reload idle extension; verify indexing shortcut and final managed readiness, then close this scoped failure.
- Related: OF-060/065/033.

## OF-067 - Hidden Overview retains old status and queue count
- Status: FIXED for installed app return-to-visible scope; popup supporting regression PASS.
- Evidence: docs/STORAGE-FAILURE-LIVE-OCT11.json unknown_ack_live shows pre-fix hidden app old run/queue0 while actual IDB1/Core errors2; page reload exposes correct state. visibility_refresh_live on app-Z4lS3tvJ uses native browser activation: fresh Core errors2/queue1 displayed without page reload, same actual UI Retry recovers, previous selected tab restored.
- Established cause: UI relied solely on timers for refresh; hidden-page timer throttling explains delayed refresh, with no evidence of archive or Core loss. Standard visibilitychange/window focus now refresh status and actual outbox; polling retained.
- Tried/results: Ten app/popup regressions and full build PASS. Real prior source retained, network fault removed, managed Core healthy. Driver-created worker/UI test run is not collector traversal evidence.
- Remaining: Popup hidden-to-visible branch not separately live-tested; normal popup fresh mount covered earlier.

OF-040 current lost-ACK evidence: docs/STORAGE-FAILURE-LIVE-OCT11.json unknown_ack_live. Response200 paused only after Core committed records_processed1; ConnectionReset discards that response, actual worker returns queued=true and keeps full IDB1. Page reload required for stale hidden UI (OF067 now fixed); real Source Retry reaches duplicate receipt/phase replayed, counts unchanged/queue0/errors resolved. This is installed worker/Core/UI proof using a driver-created run and original collected source; process-loss/restart and oversized upload interruption remain separate gates.

OF-040 process-loss scope PASS: worker_loss_after_commit_live in docs/STORAGE-FAILURE-LIVE-OCT11.json. Pause actual200response after Core commit, exact installed Reload destroys old worker target, replacement worker retains identical full IDB batch. Real UI Retry reaches duplicate receipt, IDB0/counts unchanged. Driver-created run/original captured source, not whole collector restart. No archive duplication, active runs empty, managed Core ready. Oversized/chunk transport interruption remains separate.

## OF-068 - Durable error fields and repeated occurrences vary by writer
- Status: FIXED for new capture/terminal writes and duplicate occurrences; historic rows retained.
- Evidence: actual dbda4d/d7d36f capture and terminal errors lack first_seen_at/last_seen_at; repeated storage Retry adds DB_COMMIT_FAILED duplicates. tests/unit/test_durable_error_contract.py reproduces missing fields in both writers (2FAIL).
- Established cause: log_error normalizes but repository append/manual terminal writers bypass that normalization; capture duplicate guard drops new occurrence time.
- Fix: existing repository write boundary fills required fields and merges matching unresolved identities, preserves first occurrence/item kind/stage, updates last occurrence. Terminal X/YouTube writers use same merge; resolved history remains distinct. Capture API always records occurrence and retains duplicate receipt flag.
- Result: 11focused regressions PASS; managed install healthy. Actual installed worker transport error recorded twice: one capture error, duplicate=true, first occurrence unchanged/last advances; terminal error also contains all required fields. Actual UI Retry resolves both matching delivery errors. docs/STORAGE-FAILURE-LIVE-OCT11.json durable_error_contract_live.
- Next: None for these writers; fallback/emergency and source-specific exceptional gates remain separate.
- Dependencies: sole Core owner; no historic error migration or unrelated capture failure resolution.

## OF-069 - Setup account read tries an unloaded X tab
- Status: FIXED for installed unloaded-tab/read-recovery scope; product failure.
- Established cause: worker queries an X Home tab whose chrome.tabs status is unloaded. GET_X_ACCOUNT has no receiver; script injection reports misleading host-permission denial although permissions.getAll includes x.com. Browser page read also times out; no loaded document exists to inspect.
- Evidence: actual tab1705406340/status unloaded/discarded false, granted https://x.com/*; session onboarding-live-work.json retains original native Step3 failure.
- Fix: read only complete, nondiscarded X documents. No usable document returns the existing signed-in-tab instruction. Setup now has Open X for setup, which opens a normal X tab through user click; no automatic restoration/navigation of working tabs.
- Tried: focused setup/Settings/worker tests and full build PASS. Actual Open X creates complete tab1705406910; Check detects @OverTimeBharat while original unloaded tab stays untouched. docs/ONBOARDING-LIVE-OCT11.json.
- Not tried: live multiple-account/sign-out exceptional scopes; native time pickers.
- Dependencies: own extension profile, fresh identity only; no added permissions.
- Next: None for unloaded document read; preserve separate setup exceptional coverage.

## OF-070 - Runtime package/RAM targets and missing DuckDB bounds

- Latest measured scope: source/chunk worker exits before fresh model-only worker. Complete619582char source/16668cues/raw cues regenerates751exact span maps; vectors differ at most2.384e-7. Sampled parent+actual worker+worker launcher peak357347328bytes,3148samples/65.58s. This fits the measured boundary only; main launcher/PowerShell/subsequent storage/concurrency excluded. Copy uses diagnostic8MB cache during inference, restored256MB before readback; no production adoption or whole-service PASS. All owned worker/probe processes absent after terminal exit0. docs/ISOLATED-INFERENCE-WORKLOADS-OCT12.json.
- Status: DEFERRED by user2026-10-12 until the end of the project. Package cap PASS; RAM targets remain open.
- Resume plan: after functional work/integration gates, use the evidence below rather than rediagnosing. Installed coordinator retention and source/search fixes stay in place. Isolation experiments remain uninstalled; first establish whole-service wrappers/storage/concurrency/idle accounting and source fidelity before choosing any further change. Earlier next-action suggestions below are deferred research candidates, not current execution instructions.
- Coordinator retention fixed and installed: first item's cues/raw cues/vectors/spans previously survived into second fetch; ignored upsert return plus verification readback materialized full vectors twice. Two regressions FAIL-before/PASS-after;47focused lifecycle/responsiveness tests PASS. Upsert may skip unused return (default unchanged), full source verified without vectors, one scalar checks stored vector presence, successful/disabled item locals released before next fetch. Backup-copy two longest-source pipeline preserves exact source/vectors; second-fetch resident238.7->193.3MB, full-vector reads4->0. Overall peak328.8->327.1MB barely changed; whole RAM remains open. Managed idle installation ready:18channel objects/settings SHA/two full parents all fields unchanged;205transcripts/577tweets/no active runs. Natural acquisition gate pending; no source request/model inference in copied benchmark. docs/YOUTUBE-COORDINATOR-RETENTION-OCT12.json.
- Chunk-first isolation remains rejected: dropping parsed metadata before model load preserves751spans/vectors but sampled385814528bytes still exceeds350MiB. This is a measured failure within the stated partial process boundary, not a whole-service PASS. docs/ISOLATED-INFERENCE-WORKLOADS-OCT12.json.

- Broader isolation scope: concurrent exact outbound/workflow responses need BOTH model workers counted; family conservative bound552046592bytes cannot certify350MiB (not a measured simultaneous peak). Longest stored751chunks alone fits364093440, but full619582char parent+16668cues/raw cues+regenerated751exact spans has408309760conservative bound. All unit vectors match within2.384e-7, idle132042752fits150MiB. No prototype adopted. Main diagnostic launcher/PowerShell excluded from these bounds and must be addressed in production service scope; no hidden-process RAM PASS. Next: complete heavy-operation coordination before DB locks, status/Stop/cleanup/fault proof. docs/ISOLATED-INFERENCE-WORKLOADS-OCT12.json.

- Pinned-cache fast path installed: defer Hub download imports on existing exact snapshot, honor HF_HUB_CACHE, preserve library fallback. Fresh-import regression FAIL-before/PASS-after;19focused tests. Installed blank745/outbound127/workflow99/full242469char parent3994cues every field exact. Startup262656000/query peak411906048still over targets. Updated copied-archive isolation experiment preserves responses; actual child+launcher+parent conservative337911808/354758656below350MiB, idle141168640/145735680below150MiB for TWO SEQUENTIAL QUERIES ONLY. Cache-release/inference proxy NOT installed; concurrent/content/fault cases remain. docs/PINNED-CACHE-FASTPATH-LIVE-OCT12.json.

- Whole-parent retrieval retention fixed: previous8scored rows keep16full parent strings; weak-reference regression FAIL-before/PASS-after proves zero retained at next batch, late keyword/source preserved. Keyword scoring/excerpt selection now occur per loaded parent before release;37focused tests PASS. Copied complete responses exact/peak445640704->413728768; installed blank745/outbound127/workflow99/full242469char parent every field exact, startup274006016/query peak418787328still exceeds targets. Native All99/Video78/50cards each and full view200exact cues PASS; owned cleanup/original minimized/no YouTube tabs. docs/STREAMED-KEYWORD-RETENTION-LIVE-OCT12.json.

- Nonwinning spans released after scoring: weak-reference retention regression FAIL before/PASS after plus21focused tests. Two copied real searches preserve complete response hashes; peak470286336->445640704. Installed blank745/outbound127/workflow99 exact; native workflow99/50card titles/winning snippets PASS, owned window closed/original minimized preserved/no YouTube tabs. CorePID11400 startup275841024/query peak449400832still over targets. Single-track batching gives no material benefit; compacted128MB succeeds these two reads but peak465MB remains high, so neither change shipped. docs/WINNING-SPAN-RETENTION-LIVE-OCT12.json.

- Model lifecycle rejected: current compacted-copy unload leaves164646912resident after one encode and199348224after search/cache release, above150MiB. Isolated inference preserves both full response hashes but corrected actual-worker accounting gives conservative combined bounds357134336/440020992bytes; cache-release idle159166464still above150MiB. First child samples measured the venv launcher and are INVALID; self-reported actual inference peaks232595456/232357888replace them. No production lifecycle/IPC/cache-eviction mechanism adopted; simultaneous tree peaks/concurrent/content cases NOTRUN. docs/MODEL-LIFECYCLE-PROBES-OCT12.json.

- Installed bounded compaction:256MB/8-key copy plus full-row hashes, fresh owner checkpoint/verified recovery backup, unchanged-source guard and atomic replacement.21safety tests PASS (active owner, copy verification, replacement failure, disk/full source/constraints). Fresh live archive388771840→224145408bytes; all8full table hashes retained182transcripts/547tweets. Native Video/view200of628cues/Close/owned cleanup PASS/no YouTube tabs. Startup275484672resident; query peak477888512 still exceeds RAM targets. docs/ARCHIVE-COMPACTION-LIVE-OCT12.json. Ranking tie defect found/fixed as OF088; model lifecycle/active peaks remain next.
- Layout contribution verified: startup run-ID/status read alone loads86MB;263runs have170physical row groups. Official compaction on backup copy preserves all8complete table hashes and8API responses, reduces ready383225856→278728704resident and peak592031744→469692416. Live archive unchanged; stale177track copy must never replace current182track archive. Copy256MB OOM/512MB offline success; bulk verification OOM corrected with8-key hashing256MB. Next: safe fresh-owner maintenance/recovery, then measured model lifecycle/active peaks. docs/ARCHIVE-LAYOUT-RESOURCE-OCT12.md. No RAM PASS.
- Established cause: obsolete PyTorch/Transformers/SciPy stack occupied over800MB of the venv; DuckDB opens/reopens lacked specified bounds. Search retained archive-wide Python vectors. Whole Core memory has multiple contributors; their individual costs are not established.
- Evidence: docs/MINILM-ONNX-LIVE-OCT11.json. Venv387,785,906bytes; pip check PASS. Same-revision fp32 vectors differ at most1.72e-7 across nine real parents. Actual DuckDB256MB memory/temp,2threads,data/tmp confirmed via owner HTTP. Pre-streaming query peak719,273,984bytes; post-query resident378,019,840/private573,792,256 still exceeds RAM targets.
- Tried: same-model ONNX, bounded batches/threads/cache-first;278backend tests PASS. DuckDB bounds survive backup reconnect. Eight actual queries/three SSE tools/installed Library positive+negative PASS. Disabled prepacking brought no material benefit and was not adopted. Search now scores/releases vectors in eight-row batches;31focused regressions PASS, including later-batch best-span and empty/degraded all-kind projections. Nine installed owner responses exactly equal by SHA256; native Library151items. Fresh Core peak563,429,376bytes versus719,273,984before, still above350MiB.
- Current measured attribution: default NumPy import private119,513,088bytes versus52,355,072 with BLAS2; same eight vectors exactly equal, encode14.4/14.6ms. Per-process default before imports saves about65MiB in isolated model probe.20focused model/search tests PASS; installed eight real queries preserve every non-clock field/order; expected recency/final-score clock decay checked separately. Settings/saved count unchanged; Core ready. docs/BLAS-RESOURCE-LIVE-OCT12.json. Whole process after queries503,439,360resident/556,257,280private still exceeds targets; no RAM PASS.
- Dependencies: same384vectors and full source/cue/span preservation, sole owner. DuckDB buffer cap does not cap total process memory.
- Additional source gap fixed: thread branch read all threaded vectors; now reads only canonical current-thread members in8-row batches.24focused tests PASS; four installed query responses exactly equal. Thread customer acquisition now includes one stored NULL-thread_id member previously excluded; all prior source fields/similarities unchanged. docs/THREAD-VECTOR-STREAMING-OCT12.json. Private/peak memory did not materially improve; RAM remains open.
- Attribution: docs/CORE-MEMORY-ATTRIBUTION-OCT12.json isolated actual Core/lifespan/search:152305664bytes DuckDB base cache; DB close releases169MB resident, model release105MB. Residual185233408resident still exceeds150MiB. Model unload alone cannot meet idle target; no speculative lifecycle change adopted.
- Attribution refinement: isolated lazy-model import probe measures110002176resident/124264448private without model,252948480resident/253980672private with one model (peak297308160). No Torch/Pandas/PyArrow/SciPy loaded. docs/FRAMEWORK-MEMORY-ATTRIBUTION-OCT12.json.
- Listing waste repaired at source: blank listings deserialize full parent text and unused full chunk-span JSON.300019char parent reproduced unbounded materialization for a200char result. SQL now projects only listing excerpts and omits spans without a semantic vector.19focused regressions PASS, including late keyword still searchable and complete parent unchanged. Installed12blank listing responses (all five kinds/second pages/author-days-status) exactly equal on every field. Native Video/Search renders50cards/182total with exact titles/status/excerpts; test window closed/original minimized/no YouTube tabs. docs/BOUNDED-LISTING-LIVE-OCT12.json. Whole resident507604992bytes after12queries still exceeds150MiB; no RAM PASS.
- Rejected hypotheses: ONNX disable_prepacking has no meaningful RAM reduction (188.7/189.7MB loaded). Verified-backup128MB cap causes actual semantic/channel/full-parent OOM;256MB succeeds. Checkpoint does not resolve allocation;8MB cache shrink cannot free enough memory. Production bounds unchanged; no eviction loop. docs/TRANSCRIPT-PROJECTION-LIVE-OCT12.json.
- Transcript detail waste fixed: include_embeddings=false previously loaded then discarded vectors/spans. SQL now excludes them across all four selectors; default full retrieval unchanged. Four failing-before cases/28focused tests PASS; four installed242469char/3994cue responses exactly equal. Native628cue source first/second200cue pages exact; Close/owned cleanup PASS/no YouTube tabs/original minimized. RAM remains open; next investigate persisted pinned buffers/model lifecycle only with a measured workload and unchanged semantic/source fidelity.

## OF-071 - Installer upgrade violates ownership and configuration preservation
- Status: FIXED (live upgrade scope); fresh offline installation remains a separate gate.
- Established cause: install.ps1 unconditionally invokes init-db even after doctor accepts an already running Core; MCP merge replaced malformed/non-object existing configuration with a new object, and installer reported completion after merge failure.
- Evidence: scripts/install.ps1 and backend/tweet_intelligence/mcp_server.py original branches. No second production database open attempted for reproduction.
- Tried: verify ready product/path/eight tables and no active runs before build; reuse owner HTTP during upgrade; anchor DataDir to repository; pass assistant path as argv; reject malformed configuration without writes and stop installer on merge failure.
- Not tried: fresh offline install and actual assistant-client scenario.
- Result: two preservation tests PASS; actual full installer exit0 with apostrophe-path disposable config; archive counts/settings response/settings file hash/manifest/native origins unchanged, YourMemory preserved, same CorePID18148. Different DataDir rejected before build/directory creation. Installed native Check Status shows connected/storage connected/outbox0. docs/UPGRADE-LIVE-OCT12.json.
- Dependencies: preserve sole owner, no active collector, fixed extension ID and owned startup registration; actual user assistant config untouched during test.
- Next: fresh offline installation gate; do not reopen production DB while Core owns it.

## OF-072 - Icon-only responsive navigation lacks accessible names
- Status: FIXED (live scoped); broader accessibility gate remains separate.
- Established cause: responsive CSS hides navigation spans; missing aria-label/title left five AX button names empty.
- Evidence: docs/NAV-ACCESSIBILITY-LIVE-OCT12.json; actual installed app at812px, span labels hidden. Before: five unnamed AX buttons. After: Overview/Channels/Library/Settings/Diagnostics each named and native-clicked to correct hash/content.
- Tried: five explicit aria-label/title pairs; full TypeScript/Vite/native-host build exit0; reload only idle app page; all five installed route checks PASS.
- Not tried: complete screen-reader/contrast/reduced-motion gate; unrelated to this label fix.
- Dependencies: same extension origin, preserve working tabs and idle collector.
- Next: remaining accessibility gate in release matrix.

## OF-073 - Acceptance command reports unexecuted tests as passed
- Status: FIXED command; broad audit remains open.
- Established cause: old script returned hardcoded PASSED strings for six test families and synthesized a fixed 20-pass summary without executing those suites.
- Change: explicit --suite backend/frontend/all runs actual tests and propagates failure; default NOTRUN/exit2, historical ACCEPTANCE_REPORT.md hash preserved. Local results never certify installed release gates.
- Results: first real325-test audit exposed6failures/2errors. Verified stale public-fetch mocks, duplicate package imports, fake transcript hash, timeout polling and original replay-receipt expectations;16focused cases pass/2explicit live probes skipped. UI60PASS after current error wording/offset and jsdom environment corrections.
- Resource evidence: broad retry ended backend native0xC00000FD (cause unproven), frontend explicit Node Zone Allocation out-of-memory/channel closed. Windows8GB/free virtual648640KiB; no unrelated process stopped. CLI now runs unit/stress/root in separate processes and Vitest one worker. Bounded backend audit PASS:289unit +14stress +8root collected,2explicit upstream skips. Final frontend34files/327tests PASS, no unhandled error. Failed mocks corrected without reducing full-body/safety requirements; no production collector changes.
- Evidence: current-session backend-audit-oct12.log, local-audit-oct12.log, repaired-regressions-oct12.log, ui-regressions-oct12.log; docs/LOCAL-REGRESSION-AUDIT-OCT12.json. Gate23 remains partial until actual release coverage closes.

## OF-074 - MCP channel all-history rejects documented null days
- Status: FIXED installed contract scope; product failure.
- Established cause: integer schema and unconditional cutoff rejected the documented null for all saved dates.
- Fix: nullable days omits date predicate; default30 retained; stable dated/unknown ordering and pagination.
- Evidence: docs/MCP-HISTORY-PAGINATION-OCT12.json. Real SSE all-history totals67/56/45/68 equal owner HTTP exact order without gaps/duplicates, including unknown dates. Search pagination66/76/136 exact, complete175543char parent, foreignHost421/Origin403.67focused tests PASS including null-date fixture.
- Not tried: Actual host-assistant synthesis remains gate21; separate from server contract.
- Dependencies: Sole Core owner; retained settings/archive.
- Next: None for null-days contract; release matrix owns remaining MCP/assistant coverage.

## OF-075 - Channel page transcript summaries exhaust bounded DuckDB memory
- Status: FIXED live summary scope; product failure. Broader RAM target remains OF070.
- Established observation: Actual100-video request failed at236.3/244.1MiB,12MiB allocation. Direct-ID replacement failed8MiB at241.8MiB;8-video batching alone also failed12MiB at240.3MiB. First8video subset passed; it did not prove the complete page.
- Cause / limits: Combined nested-vector and JSON summary projection has higher peak than separated projections. Exact cause of live/copy peak difference remains unknown; join-only and page-size-only theories were disproved by current-backup TestClient passes.
- Tried/results: Current verified backup copied in isolation at128MB: combined projection OOM16MiB at118.1/122.0MiB; JSON-only and vector-count-only each PASS65tracks. Final8-video direct-ID reads separate projections and join scalar counts by full track key. Original256MB cap retained.
- Evidence: docs/CHANNEL-SUMMARY-MEMORY-OCT12.json. Installed all4channel100-video pages exactly equal8-video paginated summaries, all177tracks after semantic/MCP searches; memory tags record193724416byte base cache.67focused regressions PASS, including11video/22track full-page counts/order and beyond-end page. No archive mutation; original695saved/177tracks preserved.
- Not tried: Future larger archives/concurrent memory stress; no whole-process RAM target claim.
- Dependencies: Sole production owner; source/cues/spans/vector counts retained. Diagnostics now exposes owner memory-by-tag for evidence-based diagnosis.
- Next: Remaining process resource attribution in OF070; no further summary repair indicated.

## OF-076 - Universal search duplicates root tweet and thread
- Status: FIXED installed canonical dedup scope; product failure.
- Established cause: Final kind+ID key treated tweet and thread representations of one X root as separate canonical sources; empty listing omitted deduplication.
- Fix: Group tweet/thread in one X family; retain other kind namespaces, greatest final score, richer thread on ties, union unread-media state. Deduplicate before sorting/pagination in search and listing.
- Evidence: docs/CANONICAL-SEARCH-LIVE-OCT12.json. Two tests FAIL-before(3instead2),37focused tests PASS. Real142-item all-history search pages50/50/42/0 have no source-family duplicates; both previously repeated roots appear once. Actual9-tool SSE audit PASS; outbound universal total127. Native Library settled root card once, unread-media label retained, native Next shows51–100of142 and Previous invoked.
- Not tried: Full host synthesis and complete release matrix remain separate. An initial2-second UI read occurred during loading; later settled results were checked, no product failure inferred.
- Dependencies: Preserve article/tweet sharing numeric IDs, source fields and kind-specific filters; original archive retained.
- Next: None for canonical dedup; assistant scenario review and broader gates remain.

## OF-077 - Thread search omits unread-media notice
- Status: FIXED installed flag scope; product failure.
- Established cause: Thread candidate hardcodes unread_media=false; root/member media ignored when thread-only filter bypasses canonical merge.
- Fix: Derive flag from retained member media or joined root media; no visual-content inference or ranking change.
- Evidence: docs/THREAD-MEDIA-LIVE-OCT12.json. Before:2108231200359719048 flagfalse with2media members. Focused fixture FAIL-before;38focused plus4final cases PASS. Installed owner true; real SSE all9member texts retained with unread-media notices. Native Thread/customer acquisition search30items displays corrected card notice.
- Tool-only: Initial native test checked draft while preceding filter search rendered; later enabled Search and settled actual card verified. A diagnostic JS-string quoting error did not reach page. No product search failure inferred.
- Not tried: Broader exceptional source and host-assistant cases remain in release matrix.
- Dependencies: Full retained source text and source-date metadata unchanged; archive untouched.
- Next: None for thread media flag.

## OF-078 - Oversized captures cannot reach Core
- Status: FIXED installed worker interruption/automatic-replay scope; collector oversize and native Retry remain separate.
- Cause: worker X_BATCH and outbox replay only call postBatches; client submits one JSON request regardless of size. Core rejects above128KiB. Existing postChunk has no caller.
- Fix: stage the complete oversized envelope in64KiB UTF8 pieces, verify SHA256, then use existing atomic batch upsert/receipt. Preserve text, metadata and relationships; retain IDB until final commit receipt.
- Live result: driver-created a21c39 uses retained real article2102077622444494910; interruption at ordinal1 retains first87612byte staging file and IDB, commits0, exact parent unchanged. Installed automatic replay recovers updated1/saved0/processed1, resolves delivery errors, staging/queue0, full parent exactly equal including vectors/metadata. docs/OVERSIZED-BATCH-LIVE-OCT12.json.
- Local result: temp owner preserves Unicode/full metadata, duplicate/out-of-order chunks, missing-piece failure and atomic rollback; final unknown-ACK replay leaves counts unchanged. Two Python/five client tests PASS. Initial attempts failed from Windows memory exhaustion before validation; idle Core stop freed memory and the same checks passed. Full build exit0. docs/OVERSIZED-BATCH-TRANSPORT.md.
- Dependencies: sole Core owner, idle installation, no fabricated live source content.
- Next: Native Retry and collector-produced oversized envelope remain NOTRUN; automatic replay occurred before a Retry click. Unknown-ACK/order/rollback covered by temp-owner regression only.

## OF-079 - Canonical YouTube feed rejected for its shortened root ID
- Status: FIXED public-source and installed coordinator scope.
- Evidence: canonical Mitchell feed HTTP200 has yt:channelId CGG9j6abrpdKNgKlMBh6Ag, Atom id yt:channel:CGG9j6abrpdKNgKlMBh6Ag; alternate link/author URI and all entry IDs use UCCGG9j6abrpdKNgKlMBh6Ag. Core logs every entry foreign and falls back to grids.
- Cause: parser compares shortened feed-level ID with complete entry IDs without validating canonical link/author identity.
- Fix: normalize only when canonical channel URL and author URI agree and root/Atom IDs equal that canonical ID without UC. Other mismatches rejected unchanged.
- Result:20RSS/identity tests PASS. All four actual tracked feeds HTTP200 show shortened root IDs; all60entries retained with exact canonical channel IDs, no foreign rows. docs/RSS-CANONICAL-FEEDS-OCT12.json. No production DB opened or transcript refetched for this source check.
- Installed result: native Lex Confirm Add invokes74696a, feed synced1/4complete/0errors; paired health max0.0903s. All four full parents/hash/9393cues/738 finite384unit vectors verified; source/model intact. docs/RSS-COORDINATOR-LIVE-OCT12.json. Active tracking disable checkpoint preserves prior complete parent, finishes current already-captured item, restore true. Network cancellation not inferred from fetching label; docs/YOUTUBE-DISABLE-FETCH-OCT12.json.
- Next: Remaining RSS/YouTube source exceptions in release matrix; no further canonical-feed repair indicated.

## OF-089 - Stop or disable during YouTube embedding still commits

- Status: FIXED installed source; actual installed embedding-phase native controls NOTRUN.
- Established cause: run_youtube_pipeline checked cancellation after source fetching, but not again between embedding generation and transcript/video writes.
- Evidence: valid staged-source regression cancels or disables inside generate_content_embeddings; both cases called acknowledge_staged once before repair. First test fixture had a mismatched video identity due to pending order; corrected before attributing the failure.
- Tried/results: final owner-locked state check and transcript/video writes now serialize with Stop/disable. Both regression cases preserve pending state, existing parent and staged candidate, with zero completed/failed increments. A real thread pauses during embedding; DB reads and Resume remain available, acknowledgement waits for same-run Resume and exactly one source fetch commits once.50 focused lifecycle/retry/responsiveness tests and both new boundary methods PASS.
- Not yet tried: installed native Stop/disable during actual model encoding, installed Pause/Resume at this phase.
- Dependencies: preserve full archived parents and validated staged candidates; only Core owns live DuckDB; owner lock is never held while embedding or waiting for Resume. No browser-tab acquisition path introduced.
- Installed preservation: Core ready/idle after managed restart; all channel objects/settings SHA unchanged,200transcripts/547tweets retained. Both known full parents/cues/SHA/vector-span counts valid. Preinstall explicit false selector failed for the generated longest track, so no fresh before-after parent equality claim from that missing baseline.
- Next: obtain actual embedding-phase UI evidence; no further restart merely for test scope.
- Evidence artifact: docs/YOUTUBE-EMBEDDING-COMMIT-FENCE-OCT12.json.

## OF-090 - Transcript chunk timing repeatedly rescans every cue

- Status: FIXED installed source and copied-source equivalence; actual installed ingestion timing NOTRUN.
- Established cause: chunk_text and fallback chunking located all cue strings again for every chunk. Longest stored source751chunks/16668cues implied12.5million scans.
- Evidence: counted-source regression FAIL-before6400/38400find calls for400cues; PASS-after400 in both paths. Blank/repeated/missing/Unicode cue positions and exact overlap timing match an independent slow replay.
- Tried/results: one local ordered starts/ends index with binary overlap bounds; no global parent cache.20 focused search/span/index tests PASS. Verified backup copy's complete619582char source/16668cues regenerates751span dictionaries EXACTLY, every field/timestamp included, in0.7696s without loading model.
- Not yet tried: installed acquisition with native Stop while encoding; whole RAM gate remains OF-070.
- Dependencies: only Core opens live archive; source/model/vectors are unchanged; preserve fallback cursor semantics and blank cue timing inclusion.
- Installed preservation: managed idle restart ready; all18channel objects/settings SHA/two complete full-parent responses unchanged.205transcripts/577tweets retained; no active runs. Archive grew before our installation baseline; no attribution or acquisition PASS from counts alone.
- Next: actual acquisition timing/native embedding-phase controls. docs/CUE-INDEX-EQUIVALENCE-OCT12.json.

## OF-092 - Small labels and white primary text fail contrast
- Status: FIXED installed selected text scope; full contrast/state review remains separate.
- Cause/evidence: actual Overview11px counter text rgb107,114,128 on31,41,55 gives3.036:1;13px white Run now/TI on59,130,246 gives3.678:1. BUILD-PLAN requires normal text4.5:1. Current-session accessibility-before-oct12.json retains computed colors/font sizes/weights.
- Current fix: brighten shared muted text to existing secondary shade; darken primary button/logo backgrounds using existing accent-hover shade, darker button hover. Preserve light accent used for text/focus/navigation.
- Result: TypeScript/Vite/native build exit0; actual new app-MqT1Yo7I bundle uses primary/logo5.169:1 and muted labels5.782:1, nav6.98:1. Installed popup.html colors agree. Reduced-motion styles limit every rendered transition to0.00001s through native Channels/Library/Settings/Diagnostics clicks; owned window closed/original windows exactly equal. docs/ACCESSIBILITY-STATUS-CONTRAST-OCT12.json.
- Next: remaining contrast/state review; no blanket accessibility PASS.

## OF-093 - Full-app state changes have no polite live region
- Status: FIXED installed browser semantics; actual spoken screen-reader output NOTRUN. Before repair Overview contained no role=status/aria-live regions. Popup Header already had polite connection status; mismatch/run errors already assertive.
- Cause: full-app connection pill and shared Overview status sentence omit live-region semantics.
- Current fix: role=status, polite live, atomic text on those two small regions. Do not announce the entire changing error/counter/card subtree on every poll.
- Result: installed full-app AX exposes two status nodes with live=polite, atomic=true; DOM associates connection text and main sentence with those regions. Popup existing Header and new sentence both polite. All native navigation/reduced-motion checks and owned cleanup PASS. docs/ACCESSIBILITY-STATUS-CONTRAST-OCT12.json.
- Next: actual assistive-technology spoken output remains a separate review scope; do not infer spoken announcements from AX alone.

## OF-094 - Compact controls violate minimum hit targets
- Status: OPEN; measured installed Channels checkbox label16x16/remove32x32 and Library five kind filters30px high. Plan requires36px desktop/44px responsive targets.
- Cause: compact inline heights override normal button minimum; checkbox labels have no separate hit area.
- Current fix: UI-scoped minimum dimensions for buttons/form controls; checkbox labels provide36px clickable area around16px glyph; compact full app uses44px. Fixed420x600 desktop popup retains36px controls. No collector/browser window behavior changed.
- Next: installed desktop/compact measurements and actual padded-label click with owner persistence/restore; preserve user windows.

## OF-095 - Form input boundaries fail control contrast
- Status: OPEN; installed Library four form borders rgb55,65,81 against11,15,25 are below3:1 UI requirement. Current-session input-borders-before-oct12.json.
- Cause: decorative border-strong palette reused for required control boundaries.
- Current fix: use existing text-secondary border on form inputs; focus accent retained. Decorative card/panel borders unchanged.
- Next: actual installed form border/focus contrast; no blanket whole-UI contrast claim.

## OF-096 - Blocking async API work
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Four async handlers lack awaits; resolver performs blocking network I/O.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-097 - Missing local HTTP/MCP trust boundary
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: HTTP origin is not checked and SSE wildcard trust overrides local allowlists.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-098 - Configuration loss on transient read failure
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Broad catch treats permission/I/O failure as corruption and writes defaults.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-099 - Automatic preflight cannot start absent Core
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Native Start is only invoked from manual message.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-100 - Article block style mismatch
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Extractor stores h1/h2/h3/blockquote; UI only recognized header/quote.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-101 - Daily backup and cursor invalidation
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Backup has no scheduler caller and closes shared owner connection.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-102 - MCP blocks async transport
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Sync registered tool implementations run on the transport loop.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-103 - Working-directory-dependent archive
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Default Core and configuration paths are relative data paths.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-104 - Permanent rejected outbox replay
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Automatic replay ignores error retryability.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-105 - Dead service worker continuation missing
- Classification: product defect confirmed by source; live failure not claimed.
- Cause: Durable cursor is consumed only by explicit RESUME_RUN.
- Status: FIXED in isolated branch; installed verification NOTRUN.
- Evidence/tried/results: source fix and 149 backend/127 frontend regressions; exact per-defect scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Not tried/dependencies/next: integrate branch without losing active edits, then run its named installed gates; preserve the sole live owner/archive.

## OF-106 - Root checkpoint could precede descendant commit
- Classification: confirmed source/behavioral regression defect; installed failure not claimed.
- Cause: content coordinator splits each canonical root bundle into25record deliveries while checkpoint advances at the first root-bearing ACK.
- Fix/results: one31record/30member atomic bundle through existing bounded transport, explicit root identity retained in outbox. New regression and all127focused frontend tests PASS; latest build/installed verification scope in docs/CLAUDE-RELIABILITY-REVIEW.md.
- Dependencies/next: preserve archive and parent main checkout; installed kill/unknown-ACK regression remains unrun.

## OF-107 - Standalone maintenance errors absent from Diagnostics UI
- Status: FIXED isolated source/render regression; installed verification NOTRUN.
- Cause: daily backup errors have no run_id, so errors.log receives them; UI only rendered runs.errors despite diagnostics already returning fallback lines.
- Evidence/tried/results: display existing recent_errors.from_errors_log while Core is online. New regression proves DAILY_BACKUP_FAILED and its action are visible without a run. All9 Diagnostics tests and final production build PASS.
- Not tried/dependencies/next: installed daily backup failure/recovery gate in docs/CLAUDE-RELIABILITY-REVIEW.md; preserve archive and main checkout.

## OF-108 - Folder migration changes extension identity
- Status: FIXED installed identity/origin scope; native cold Start NOTRUN because automatic approval review blocked its live click.
- Cause/evidence: new folder unpacked extension ID abcckjflghfoiodbijgppbkfbojalidk; source/dist manifests lack a key. Core exact-origin middleware, installer and native host still require jfifbdkieikenoclifikagoibdekehpf. Installed new-ID requests cannot pass the new exact-origin boundary; Start is not authorized.
- Current fix: pin current abcc identity with the existing Windows path-hash bytes as manifest identity seed; official Chromium key decoding/GenerateId hashes those bytes independent of installed location. Same actual browser ID, no local-storage migration. Update Core/host/installer to that one origin; old jfif is rejected. Native Reload keeps abcc enabled with zero manifest errors/warnings. Stable local keys preserved; only cached status/time change. Existing IDBv1 remains available, queue0; nonempty rejection/retry gate separate. Actual current-origin HTTP200, old jfif/foreign403. No wildcard or second allowed origin.
- Primary sources: https://raw.githubusercontent.com/chromium/chromium/main/components/crx_file/id_util.cc and https://raw.githubusercontent.com/chromium/chromium/main/extensions/common/extension.cc; documented key field https://developer.chrome.com/docs/extensions/reference/manifest/key. Seed reproduces actual installed abcc ID exactly; unpacked identity only, not a package-signing key.
- Deployment completed so far: merged checkout03c6735 plus notesbc38bd4;27focused reliability/scheduler/settings tests and full build PASS. Managed Core deployed ready; settings/channels/full2parents/counts exact. Paused YouTube run becomes interrupted/system_restart with counts/errors retained per existing contract. docs/MERGED-DEPLOYMENT-OCT13.json. Current-origin extension reload/storage and actual newly generated8table snapshot/full2parents+cues+vectors+spans PASS scoped. Native cold Start, nonempty rejected outbox, worker interruption and natural daily boundary remain unverified.
- Blocked action: live Diagnostics Start backend click rejected before execution with "blocked by policy"; no specific reason supplied. Core restored via existing managed launcher; not claimed as native UI success.
- Next: installed worker interruption/root-bundle recovery, rejected IndexedDB and natural backup boundary. Native Start awaits permission-review resolution; no alternate click/launcher substituted as proof. No aesthetics or RAM work.

## OF-109 - X source Retry bypasses the collector
- Status: FIXED installed retry-dispatch scope; full capture/restart gates remain open.
- Established cause: shared app/popup retrySource sends normal X failures to POST /v1/errors/retry. Core creates/coalesces a running metadata job without dispatching a browser collector, and resolves matching source errors before recapture.
- Evidence: inactive/active temp-owner regressions both return200instead409 before repair; UI regressions3FAIL/1PASS prove no worker dispatch and false fallback. No fake source injected into production.
- Current fix: normal X Retry goes through existing worker RUN_NOW(source=x), retaining its ownership/account/collector/coalescing guards. Core refuses driverless X Retry with actionable409 and no error/run mutation. YouTube exact retries, embedding maintenance and queued-delivery Retry retain their paths.
- Results:40backend/10frontend tests and full build PASS. Installed Core-only X Retry409 preserves source/errors/run state. Native X Retry creates owned run_20261014_002148_094f76, Notifications→timeline→three roots,4complete records, one2record root+quote receipt. All4parents detail-checked/full hashes and384unit vectors retained; durable3root/3batch cursor before owned cleanup. Twelve live observations, no observer failure; production saved stopping retained. Old failed source was not in this run and stays unresolved. docs/X-RETRY-DISPATCH-OCT13.json + X-RETRY-LIVE-OCT13.jsonl.
- Next: worker/Core interruption, unknown ACK/permanent outbox and original failing source scope; do not infer full200capture/recovery PASS from this retry case.

## OF-110 - Wrong browser context received deployment reload
- Status: FIXED deployment/observer context scope; installed continuation gate remains open. This was an orchestration error, not missing checkpoint support.
- Evidence: test app1EE5... and its executing worker777D... are context7EB9C0BDFA6401678374AA054222650C. Reload managerD996... and worker inspectorF2DC... were context0119BFC8E75FAC0A0710572FB7080775. Native reload therefore updated a different profile. Fetching current worker.js from disk showed new marker code but did not prove the executing worker was updated.
- Observed effects: own X run_20261014_043857_87e823 stayed running with empty counts; its timeline/detail window1750 existed but local ownership/checkpoint keys were absent, so observer recorded no page snapshots. Worker Pause returned COLLECTOR_PAUSE_FAILED/receiving end absent. No acknowledged records; no durable cursor to retain.
- Action/results: exact run backend pause200 then cancel200; only owned all-X window1750 closed. Observer handle35476 reached terminal. Existing YouTube job untouched. No verified prefix was restarted/lost.
- Current simplest fix: create manager/inspector tabs from existing app via chrome.tabs.create with its actual windowId, active=false; verify every target context matches app before native Reload or worker Stop. Manager546D... now matches7EB9.... Add executing-generation proof before collection, not only fetched-file hashes.
- Results: app/manager/worker contexts pinned; Profiler scriptId + Debugger.getScriptSource proves executing bytes exactly match disk, rather than merely fetching new files. New run creates owned checkpoint keys and scoped pages. Following OF111, restored normal saved stopping and native-reloaded BOTH loaded profiles; both executing SHA25614d6baa3b4fc6a132dca344063ac2bff93bb9b9ad6cb03bc7bb48d876409a2f0 match production build. docs/X-WORKER-RECOVERY-LIVE-OCT14.jsonl.
- Next: native worker-stop/continuation on acknowledged progress after immediate resource/observation prerequisite is satisfied. No worker Stop happened yet; recovery gate NOTRUN.

## OF-111 - Allocation failures during installed collection
- Status: OPEN; no causal attribution of the X failure to memory without an observed collector response. Resource availability is an immediate testing prerequisite, not closure or reprioritization of the deferred RAM gate OF070.
- Observed: native Overview Run now started X run_20261014_045416_0cf587 and YouTube run_20261014_045415_03baf1. X failed in14seconds with0saved/0processed and generic “X content script reported collection failure.” Observer saw a blank notifications page, then Runtime.evaluate2s timeout; emergency worker Pause returned receiving-end absent after X was already terminal. No acknowledged prefix lost.
- Independent facts: YouTube feed sync reported “Out of Memory Error: Allocation failure”; PowerShell CoreCLR initialization failed. Windows free virtual memory measured760600KiB/total20749624KiB, free physical549748KiB. Largest private consumers: unrelated yourmemory.exe Python2431MiB and wlanext1803MiB; production Core432MiB. These are measurements, not permission to terminate unrelated processes.
- Action/results: native YouTube Pause settled as paused,14channels/3transcripts retained. Six malformed-response regressions FAIL before fix,51worker+6reliability tests PASS after, full production build PASS. Dispatch now rejects absent/wrong-shaped replies with initial/retry stage and safe type metadata, without a second collection; structured failures preserve their message. Installed executing script hashes match build in both profiles. This fixes diagnostic loss only; the original unobserved response remains unknown. Restored production saved-stop guard in source and both loaded profiles. No new200-item/recovery PASS claimed.
- Next: verify response-contract fix, build/reload only when Xidle in the proven matching context; resume owned recovery test when resources support live observation. Source API RSS500/discovery errors are separately observed and not all explained by OOM. RAM target work stayslast.

- OF111 continuation: exact-source worker-only probe run_20261014_051034_f2ba76 reached Notifications and Posts timeline with live Show this thread card visible. Native Retry was absent while YouTube paused; no click claimed. Observations failed on app Runtime.evaluate5s, then Pause acknowledgement also timed out. Core run lookup returns retryable STORAGE_BUSY; free virtual memory245176KiB and another PowerShell allocation failure. Browser-use daemon then missing. Core later confirms SAME run paused with collector_pause timestamp05:11:58UTC, counts unchanged, no errors. Preserve its window/cursor; no replacement. Earlier “Watcher running” check was false: its wildcard matched the checking shell itself. A later anchored -File/path regex finds no current Watcher process; the Oct13PID14100 log is historical. One reconnection without a valid running-watcher prerequisite timed out. No live worker Stop occurred.

- Current prerequisite/results: user authorized all browser-use sessions closed and fresh retry; documented --reload stopped default/tweet-review/clay26. Watcher started and verified PID15232/engine log before attach; fresh signed-in Brave page DOM and AX reads PASS. New contextC985... app/manager/worker agree and executing source hash f3b4aa... matches build. Native Resume targeted original X active_run, not YouTube. SAME run reached Notifications with durable empty checkpoint preserved; no worker Stop/ACK gate achieved.
- Latest failure/prerequisite: observer Runtime.evaluate2s timeout, then Pause reply5s timeout; independent shell failed with OutOfMemoryException. Doctor now verifies daemon PID8148 alive but0active browser connections. Core confirms SAME run paused with no errors/unchanged counts; actual content pause still unverified. Latest OS snapshot:491616KiB free commit of20749624KiB,469992KiB free physical. Largest private users: unrelated Python yourmemory PID9612=2516MiB; Windows wlanext PID7344=1856MiB; Core PID17140=456MiB. A later-free-memory snapshot cannot prove causes of all earlier timeouts.
- Next: restore stable CDP observation when the host supports it, then resume the SAME run. Do not repeatedly reconnect/replay, terminate unrelated processes, or infer browser/tool defect from a timeout. Whole-service RAM-budget work remains OF070/last; immediate allocation failures are a live testing prerequisite. No worker Stop/recovery or new capture PASS.

## OF-112 - Late X network reply emits stale emergency error
- Observed: after run_20261014_045416_0cf587 was terminal, chrome.storage.local.emergency_error reported “Could not persist network waiting ... Network state requires a running X collector.” This masks the actual dispatch failure.
- Cause verified: network reporting is queued independently of finishXRun; a pending reply is cached even after terminal cleanup. Reproduced by delaying network reply until after collection completion; terminal case FAIL, active-case PASS before fix. Initial test incorrectly waited for15second heartbeat within1second; corrected to explicit trusted X_NETWORK_STATE trigger. No unexplained retry.
- Surgical fix: close network reporting before terminal receipt/error handling and in cleanup; skip queued posts and stale reply alerts after closure. Keep failures for active collectors. Reject late network events from closing collectors.
- Results:53worker+6reliability tests PASS; full direct-output production build exit0. First redirected build shell was orphaned with no npm/compiler child; stopped only that identified shell and reran with direct output. Actual matching-profile worker source SHA256f3b4aa88214ef8c41ba8404bc31927cec731aa015e6c2eb3f06969a21cc7f4c1 matches disk. Installed delayed-reply gate remains unverified until actual observation.

## OF-113 - Closed asynchronous detail message is immediately terminal
- Installed evidence: original run_20261014_051034_f2ba76 resumed natively; timeline2110123888147599832 has article/Show this thread. Owned detail opened the article reader and displayed body text; complete source end/storage was not verified. At01:50:13NY, X_CAPTURE_FAILED/DETAIL_MESSAGE_FAILED initial_send recorded exact Chromium error: “A listener indicated an asynchronous response by returning true, but the message channel closed before a response was received”. Run then failed with0saved/1failed/1examined, not because the observer requested Stop. Observer timeout afterward correctly recognized terminal state.
- Cause scope: response-channel loss directly verified; navigation versus renderer/resource failure NOT established. Existing recovery only recognizes missing receiver, so this recoverable transport category is immediately terminal. No claim that the whole article/thread pipeline is fixed.
- Surgical fix: one wait for a loaded detail document on SAME owned tab, honor Pause/Stop/focus failure, verify identical collection window/requested URL, reinject idempotent listener then retry exactlyonce. Different source/window or repeated closed channel fails explicitly; no broad replay or unbounded retry.
- Evidence/results: focused initial3scenarios FAIL before; final4cases (success, repeated failure, foreign post, cancellation) and all63worker/reliability tests PASS. Production build exit0. Tests file EOL churn removed; diff28testlines/12workerlines only. Actual article persisted completion/root-atomicity, installed channel recovery, and worker-interruption gates remain NOTRUN.
- Next: browser access stable → idle reload in matching app context → verify executing source hash → exact2110123888147599832 article/thread/storage before broad traversal. Original run is irreversibly failed with0committed progress; do not claim it is paused/resumable. Existing older220/219 proof and43-root checkpoint untouched. Core not restarted and archive not edited for fixtures.

## OF-114 - Extension view navigation and restored manager access
- Observed: restored chrome://extensions AX read timed out; loading that SAME owned manager with Page.navigate made native Reload work. Extension app Target.createTarget/default link and native page Reload showed ERR_BLOCKED_BY_CLIENT even though card state ENABLED, correct migrated path, no manifest/runtime errors and actual worker hash matched build.
- Atomic successful action: Page.navigate on SAME owned app target with transitionType='typed' loaded real management UI and native Retry controls. No manifest/security setting changed. Documented Page.navigate parameter used; observed success, not a claim about every underlying browser policy.
- Policy block: automatic approval review rejected native serviceworker-internals Start before execution, with no specific reason. No alternative worker-Start command executed. Normal app navigation works and activates its usual worker messages.
- Standing method: fresh browser-use connection with watcher running first; load restored own manager; native exact-ID Reload; open own extension view with typed transition; verify same context and executing source bytes before capture.

## OF-115 - Waiting for all X resources before collection
- Exact installed failure: native X Retry run_20261014_070444_522a6f stayed document.readyState=interactive, visibility=visible, focus=true at03:04:46 and03:05:18NY. Notifications UI/header rendered but browser loading never finished by60online seconds; failed at03:05:46 with0saved. Article transport recovery was never reached. Capture failure cause is this overstrict whole-page gate; reasons for individual pending resources remain unverified.
- Minimal fix: existing owned X tab load wait also accepts a main-frame document-idle readiness probe returning interactive/complete. Original completion events, online-time budget, Pause/Stop, tab-close guard and cleanup retained. Account, Posts, source settling, truncation/thread/article and identity checks remain downstream and mandatory. Loading documents and child-frame-only readiness do not advance.
- Results:3new regression cases FAIL before; all66worker/reliability tests PASS after. First build flagged an implicit-any annotation; typed frame result fixed; full build then exit0. Source change7lines, tests18lines. Installed proof pending.
- Next: idle reload+executing hash, real X Retry/notifications/timeline, exact article and real persistence/vector checks, then recovery/200-item gates. No new source success claimed.

## OF-116 - Explicit Resume retains earlier debugger cancellation
- Observed: native Resume preserved run_20261014_072453_4ae0ce and its one-root/six-record checkpoint after browser restart. Native worker Stop then removed the worker; a new worker appeared, but recovery cancelled the run as user_cancelled. x_focus_cancelled_<run> is true. The marker creation time was not recorded, so this does not prove whether it came from browser shutdown, notice dismissal or worker Stop. Terminal state is interrupted; do not fake-resume it.
- Verified source defect: explicit Resume acknowledges Core then starts the new collector without resetting an earlier cancellation marker; automatic recovery can subsequently cancel it. One-line fix clears the marker after successful explicit Core Resume. Automatic recovery still respects cancellation; failed/missing-checkpoint Resume never clears it. Regression fails before; 67 worker/reliability tests PASS afterward. Full build PASS; native exact-ID Reload installed executing SHA25616eacbf784e7cbf435639248576f9a8e0bb018ca0e68f99d76174de4320e1368. Installed behavioral gate remains pending.
- Test harness: Brave Stop AX node is inside nested shadow roots. Its parentElement was null, yielding zero controls. Confirmed DOM host traversal fixed the test locator; exactly the extension registration Stop was clicked. Original missed test safely held actual collector; no worker Stop claimed then.
- Storage evidence: docs/X-ATOMIC-PARENT-STORAGE-OCT14.json verifies four tweets+thread+article in one six-record receipt, five parents with exact full-coverage spans and finite unit384 vectors. Article25955chars/216blocks/30vectors. Independent live source-ending comparison remains open. Evidence of recovery failure: docs/X-WORKER-RECOVERY-LIVE-OCT14.jsonl.
- Next: install exact worker revision; test explicit Resume with a cancelled checkpoint marker and automatic worker recovery separately, observe owned source every2s. Preserve original six-record delivery/older220root evidence. Fresh default connection works; Profile6 lacked checkpoint, reopening Profile5 restored it without storage transfer.

## OF-117 - Thread traversal expires inside a tall article
- Live failure: run_20261014_095054_ecc1f2 fails at first root2110123888147599832 with partial thread: one member, source_end_observed=false, bottom_checks0, no unresolved controls, consistent order and all cards parsed. Article/source parents saved in one3record receipt; no false success. Saved-stop was temporarily lifted and remains lifted for testing only.
- Exact source measurement: root article23345.99px, fullpage25932px, viewport651px. Existing26passes advance520.8px (~13541px), insufficient to reach the replies. This is a measured traversal-budget mismatch, not a Wi-Fi assumption.
- Fix under verification: after retaining the current mounted root, article-bearing roots advance to near that root's bottom; normal viewport step, downstream member/source-end/loader checks and bounded26passes stay intact. Tall-article regression fails before (bottom_checks0/source_endfalse); 52content tests PASS; content-only build PASS; nativeReload installed. Native X Retry same paused/resumed run100021 reaches original article root and verifies actual continuation2110154122192212172 plus3bottomchecks/contextboundary2110130810242089134. docs/X-TALL-ARTICLE-THREAD-OCT14.json. Owned source probe3CDCE2133DF896FDCA0A8B936DFB1BA4 remains open for verification, close afterward.
- Next: installed same exact article/thread proof before a new broad run; preserve prior stored receipt and older220/219 evidence. Do not mutate terminal run into running.

## OF-118 - Stored article blocks include presentation labels
- Observation: independent live DOM comparison of216 stored blocks finds4 mismatches: image widget 'read image descriptionALT', and three code samples with concatenated language label 'textWe...'. Remaining212blocks and final source paragraph match. docs/X-ARTICLE-SOURCE-COMPARISON-OCT14.json.
- Hypothesis/source: parseArticleBlocks currently uses textContent for entire draft block, including UI/widget descendants. Need actual corresponding DOM/code block verification before a surgical filter; do not classify substantive prose as missing solely because of language-label spacing. Actual DOM confirms code is inside semantic pre/code, header is separate; image has authored alt text, with separate tooltip/ALT button. Minimal parser fix prefers code body, authored Draft text, and image alt description over entire-widget text. New regression fails before and passes after. Combined suite68PASS/1existing5s timeout; serial default runner timed out a different existing test. Explicit15s runner budget passes all17article tests; longest fake-clock exhaustion test takes5486ms wall time while simulated31s deadline remains unchanged. Content52tests also PASS. Content-only build PASS; paused same-run checkpoint equality verified across nativeReload, explicit Resume retains four roots and progresses to8roots/35processed records. Installed content hash0b29c108fe2d6ad3b3b37f65c22d4f85c043ad9311a870892af8fa4a118a477b. Full new parent/vector consistency still unverified; old211012 parent intentionally remains old until natural recapture rather than forcing prefix replay.
- Current readback: fresh installed canonical probe passes extraction but differs from retained article: 27124 stored characters versus26247 fresh, both216blocks. Five stored authored image descriptions become generic GIF labels in fresh output; two ordinary long posts match all3319/3469raw characters and clean text exactly. docs/X-LONG-SOURCE-READBACK-OCT14.json. Archive remains untouched. Actual current DOM proves all five authored descriptions remain on video[aria-label]; the parser read only img[alt] and fell back to player GIF text. Both exact-five-block and generic-poster regressions FAIL before the surgical semantic-video-description fix; all19article tests PASS afterward. Installed source now matches retained27124body characters/all216blocks/27196raw parent and clean parent exactly; source end observed, content bytes match built source, worker executing bytes match. docs/X-ARTICLE-GIF-DESCRIPTIONS-LIVE-OCT14.json. No archive rewrite was necessary. This closes the exact source/store defect, not all future media layouts.
- Next: retain this scoped source/store proof and cover any new exceptional media layout only when observed. Production saved-stop and other X lifecycle gates remain separate; no broad-prefix replay or overwriting richer source with generic labels.

- Observer prerequisite correction (OF117 testing):2s Core status read timed out; exception handler then requested another Core run lookup, which503ed before calling Pause. Actual worker Pause was subsequently acknowledged; same run native Resume retained state. Harness now pauses collector before any secondary receipt request and uses8s HTTP timeout. Source verification is still DOM+receipt based; transient Core busy is not proof of broken storage/network. Observer handle17777 deliberately ended only after native Pause/receipt confirmed; do not restart the run.

## OF-119 - Extra collection windows and paused-window orphan after reload
- User2026-10-14 overrides temporary-window design: runs must use the current existing browser window. Observed profile5 had working window3737, old paused owned window3984 (twoXtabs plus our app), and current owned window3990 (twoXtabs). Old/current both same run. Extension reload clears storage.session; browser_session_id guard discarded live tab/window IDs and created another window, leaving old paused tabs. No false claim that working windows are safe to close.
- Immediate action: actual Pause ACK at44roots/44ACKs, anchor2110039349832372640. Move exact known-owned tabs3991/3992 and task app3989 into existing working window3737; update only checkpoint window/detail locator. Remove old3984 only after exact owned IDs3985/3986 and X URLs checked. One window remains; existing user Home tab3995 preserved. Initial migration guard rejected because detail ID was absent from persisted checkpoint; no first-attempt mutation. Corrected using actual recorded owned detail ID. Chrome tabs.move changed destination state; subsequent observed fullscreen/user Home state left untouched. No current-state override.
- Source fix: use chrome.windows.getLastFocused normal existing window + active=false owned timeline/detail tabs. Terminal/Stop/failure removes only owned tabs; never windows.remove/create. If no existing window, explicit failure rather than creating one. A same-run DOM marker allows reusing the actual existing timeline when extension session resets; wrong marker/missing tab resets only stale locators, preserving counts/seen IDs and unrelated tabs.
- Regression: old window-creation behavior FAIL before. Updated current-window cleanup/detail/coalescing tests plus marker true/foreign and no-window tests:69PASS. One production saved-stop regression intentionally excluded during user-authorized temporary bypass; full test must pass on restoration. No weakened source/window safety assertion. Full build/install/live minimized/cleanup scopes pending.
- Dependencies/next: keep active run paused, mark known-owned legacy timeline once for migration with written provenance, install source, resume SAME44-root checkpoint while observing. Verify exactly two owned tabs in existing window and working user Home/focus/state preserved; terminal cleanup and minimized cases. Restore production saved stopping before release. docs/X-WORKER-RECOVERY-LIVE-OCT14.jsonl records migration. API-only parent verifier earlier26roots/57records/6threads found0failures in X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json.

## OF-120 - Resumed timeline dispatch loses its result / Retry ignores retained prefix
- Actual: existing-window code installed/executing hash verified. Explicit same-run Resume preserved44root checkpoint; START_X_COLLECTION failed at initial_send, generic X_DISPATCH_INITIAL_SEND_FAILED. Core100021 terminal failed/125records processed/51new/74updated/0new capture failures; owned timeline/detail removed. No new window; user window and user Home retained. The original native exception was sanitized away, so closed channel versus invalid context is NOT established. No source replay or capture after44 claimed.
- Fix1: on resumed documents, proactively inject the idempotent listener before START. Known native failure categories append only closed_response_channel/extension_context_invalidated/source_tab_closed; arbitrary native text/URLs remain hidden. Setup failure has explicit safe stage. Source dispatch errors also enter existing retryable capture-error path, rather than only generic non-retryable manual failure.
- Fix2: explicit X Retry marks retry:true. Before new attempt creation, validate latest LOCAL-owned failed X checkpoint against Core. Create a legitimate manual successor (existing manual route preserves timezone/coalescing semantics), copy seen/root/anchor only, clear old tab IDs/ACK IDs and new-run saved count; record continued_from_run_id/prior_root_count. Keep old failed attempt immutable. Coalesced jobs never receive copied cursor; manual normal Run now remains fresh. Final new-run examined/saved counts exclude old progress. Native X card permits manual Retry for MANUAL_RUN_FAILED without reclassifying permanent unrelated errors.
- Evidence: worker regression verifies savedCount0/capturedCount2/anchor102 and new-run counts1, no prefix requests; render regression FAIL before/PASS after exposes only manual X recovery button, not permanent rejection.77focused tests PASS; one known production saved-stop test intentionally excluded while bypass enabled. 78focused frontend tests PASS (partial ACK included); full production build PASS. Core checkpoint query deployed (OF121). Worker/UI installation and native linked continuation pending.
- Next: no fake terminal-to-paused mutation. Install while X idle; actual native Retry should retain44 logical roots and start only after2110039349832372640. Verify source/receipt/window/user-tab preservation, new parser parents, then finish broad gate and restore saved stopping.

## OF-121 - Retained partial capture is incorrectly a completed checkpoint
- Verified observation/source: the failed095054article/thread run ACKed a3record partial thread delivery and advanced root211012 even with source_end=false. recordAcknowledgedXBatch treated every ACK as complete capture; repository.get_recent_tweet_ids returned every stored tweet regardless of source/descendant completeness. That can skip an unfinished root during Retry or normal saved-stop.
- Fix: a partial bundle still acknowledges its retained delivery/saved-record count, but adds no root/seen IDs or anchor advancement. Replayed ACK remains idempotent. Legacy failed item IDs are removed from inherited retry root/seen sets; retry_item_ids retained for overlap filtering when saved-stop is restored. Complete checkpoint query excludes partial/preview/unavailable tweets and incomplete linked threads/articles.
- Evidence: partial ACK regression passes without advancing103; complete ACK/idempotency retained. Real in-memory8table SQL regression initially returns6incorrect candidates, then passes exact4complete candidates and limit2. Fixture initially missed required raw text/timestamps; corrected from full schema, no production fixture writes.12backend tests PASS;78focused frontend tests PASS/1production-stop regression intentionally excluded during broad validation.
- Deployment: no active runs before Core process13488 stopped with verified identity; managed Core already healthy by start request. No direct live DuckDB open. Query endpoint100IDs/ready/0active PASS; docs/X-COMPLETE-CHECKPOINTS-DEPLOYMENT-OCT14.json. Automatic restart initiator NOT established, not a blanket startup gate PASS.
- Next: latest combined worker/UI build done; install and native linked44-root Retry. Restore production checkpoint assignment with retry-item exclusion before release; prove unfinished sources cannot stop a real run.

## OF-122 - Pause races content injection on a loading owned document
- Actual: linked manual Retry120136_53223b retained44roots/anchor2110039349832372640, prior_root_count44/saved0/ACK0; one existing window. Emergency Pause returned COLLECTOR_PAUSE_FAILED/Receiving end does not exist while the new detail document loaded. Worker hold was set; after both owned listeners mounted, actual worker/Core Pause acknowledged. No new delivery or prefix replay claimed.
- Fix: only the exact missing-listener error injects idempotent content_x.js into the already-owned tab and retries pause once; other failures remain explicit. Focused regression/full build PASS; installed executing worker bytes verified1d775fe. Native linked Retry143509_84dc3f retains64roots/saved0/ACK0. Actual Pause/Resume acknowledged; loading-race reproduction remains separate.
- Test input: minimized app viewport0x0 made first native Retry coordinates negative; no run created. Temporarily restoring existing window made native Retry create the linked run. This is not proof of minimized collection.

## OF-123 - Observer loss and Core collector deadline in linked existing-window run
- Actual: same run120136_53223b advanced44→64retained roots/20new ACKs/37records/27new/10updated in one user window. Logged minimized/background progress; parent integrity at49roots/102text records/9threads had0failures. Page/ownership reads timed out; emergency Pause timed out, so no hold confirmation then. Core later terminal FAILED/X_COLLECTOR_LOST/deadline; old row remains immutable. Latest actual Pause reached owned listeners but Core returned RUN_NOT_ACTIVE. Gap is NOT verified breadth. No cause inferred for timeout.
- Recovery: fresh browser-use daemon reached same browser/app/64-root cursor; stale inspector target guard removed from observer (only app context needed when fault injection disabled). Native manager page read currently timed out; re-navigate same owned manager before one read. Pause repair full build PASS, not yet installed. Continue only from64-root cursor, no prefix replay; retain200gate.

- OF-123 update: during150812 observation, concurrent paused-code verification was attempted before collector pause and Debugger.enable/observer reads both timed out. Cause unproven. Fresh daemon→actual Pause acknowledged for same run, retained75roots/11ACKs. Sequential paused inspection succeeded and matched content bytes. Enforce one browser command stream; pause before separate browser inspection, then same-run Resume. No replay or terminal mutation.

## OF-124 - Readable quoted article fails canonical extraction
- Actual: native linked143509 stopped on first new root2109797263732273621, quote2101014272021008735/QUOTED_POST_INCOMPLETE;0writes/retained64roots/cleanup. Direct owned source tab displays full article How To Master GTM Engineering (FULL COURSE). Exact executing content_x.js matches disk. Standalone installed extraction reproduced did-not-mount after19s; captured DOM parser binds exact tweet/article successfully. Identity failure root cause still open; no unavailable/deleted claim.
- Evidence: X-QUOTE-ARTICLE-FAILURE-OCT14.json, X-QUOTE-ARTICLE-DOM-OCT14.json, X-QUOTE-ARTICLE-GEOMETRY-OCT14.json. At y19430, article body bottom=-2204 while page bottom20625/viewport855; unrelated replies follow article.
- Independently reproduced boundary defect: canonical settlement required whole-page end including unrelated replies. Minimal regression FAIL before/PASS after using authored-body end/stable height instead. Existing fixture layouts now model article body bounds explicitly. 19focused article regressions PASS; build:content PASS. Exact quoted article hot-injection source extraction PASS2.25s/14074chars versus original19s failure; source-only packet X-QUOTE-ARTICLE-POSTFIX-OCT14.json. Native idle Reload completed. Same live150812 acknowledged formerly failing parent2109797263732273621 plus quote/article2101014272021008735. HTTP stored quote raw text/article text/blocks match exact live extraction; parent quote binding correct; all three model IDs all-MiniLM-L6-v2. Scoped capture/storage repair PASS: X-QUOTE-ARTICLE-COMMITTED-OCT14.json. Original missing-root cause not independently isolated; no all-article blanket claim. Preserve64anchor2109808336288014666, failed root retry_item handling and saved-stop bypass until broad test complete.

## OF-125 - Native X Retry aborts on transient run-receipt contention
- Actual: first native Retry after both idle reloads visibly returned STORAGE_BUSY and created no run; a later click after HTTP receipt readiness started correctly. Core get_run_by_id uses nonblocking owner-lock acquisition and marks503retryable; no corrupted database/permissions hypothesis.
- Fix: retry only explicit retryable STORAGE_BUSY run lookup for8seconds/500ms, matching existing Resume policy; preserve all other read failures and validate cursor before job creation. Focused linked-cursor regression PASS with first lookup busy then success. Full build PASS; executing worker04b12a8 verified. Native Retry150812 started a linked64-root continuation on its first click; observed end-to-end contention retry scope PASS.

## OF-126 - Restored timeline cannot depend on a still-visible exact anchor
- Actual: installed native Retry145503 retained64root cursor but failed after80observed samples/457distinct displayed status paths; exact2109808336288014666 anchor never appeared in observer samples.0writes/0new examined; no cause asserted for anchor absence.
- Fix: restored-document capture uses the complete committed seen-ID set already supplied by the durable checkpoint, skips all previously verified IDs, retains prior_root_count, and captures eligible unseen cards. Removes exact-position seeking and missing-anchor failure; live Pause/Resume position behavior unchanged. All52source tests/build:content PASS. Executing timeline bytes verified while actually paused. Native linked150812 continued64→75roots/11new ACKs, never reopened committed root prefix; one user window fullscreen. Broader200/failure breadth remains open. This permits newly arrived/reordered unseen posts; it never re-extracts/recounts the committed prefix.

## OF-127 - Induced preflight worker Stop / injection failure
- Fact: native Overview Run now created run_20261014_204010_c3514a. At0roots/0ACKs the uniquely scoped serviceworker-internals Stop button for the pinned extension received a coordinate click. Core then failed at inject_content_script,0writes; prior archive/checkpoints preserved. Observer retained the same worker target before/after; actual worker termination was NOT established. This does not prove automatic worker recovery failed after confirmed termination.
- Evidence: docs/X-WORKER-PREFLIGHT-RECOVERY-OCT14.jsonl. Owned background inspector tab closed; no source change or terminal-row mutation.
- Current conclusion: injection exception real, but cause/effect of native Stop unknown. Next verify actual running/target state after Stop before selecting a repair; no200root replay or inferred user cancellation.
- Follow-up: an idle scoped native Stop observed STOPPED/thread-1/worker target absent at0.1/0.5/1seconds. Two failed diagnostic bindings were my own omitted shadow-host fallback, confirmed by LEO-BUTTON host with no parentElement; not an app defect. Corrected helper only.
- Installed same-run listener/preflight test run204428_2cdcfb: native Stop effect STARTING/thread-1/newDevTools route25; collector marker disappears and remounts on SAME timeline and run. Core success/1examined/0writes/0errors. This passes that mounted-preflight scope, not after-ACK/injection-pending boundaries. Terminal observer503 recovered same-run success; receipt observer now retries only explicit retryable STORAGE_BUSY,8s/.5s, retaining busy evidence. Post-ACK test not dispatched because native AX Run now was temporarily unavailable; no run restart or source mutation. Owned inspector closed. No after-ACK recovery PASS yet.
- Post-ACK controlled runs204839_8ef61a and205033_46c5e9 each retained one committed update/receipt/root, then terminal initial_send failure; native Stop effect reported RUNNING. Worker-debugger logpoint enabled only initial test bypass; resumed dispatch retained normal checkpoints. The catch diagnostic produced no native exception, so root cause remains UNKNOWN. No product fix based on that empty probe. Debugger probes and temporary storage key removed in finally; owned inspector closed. Before another fault test, remove worker-debugger instrumentation as an experimental variable and record before/after actual worker state. Current full build remains production saved-stop, proven by0f0cdf7; test bypass was memory-only. No current collector left running.

## OF-128 - Owned detail tab locator lost on worker interruption
- Actual native no-worker-debugger run205755_7df3e8: one new root2110429485543662032/one receipt/one save survived worker thread2-to3 and target replacement; SAME run success/2examined/0errors. Source checkpoint did not contain detail_tab_id, and canonical detail tabs remained after recovery/terminal cleanup. Existing recovery can safely close a persisted owned detail ID, but creation assigned only collector.detailTabId in memory.
- Fix: persist verified detail_tab_id into existing checkpoint immediately after creating/validating owned window, before debugger attach or navigation. No new windows, selectors, retry architecture or user-tab closure. Regression directly shows missing ownership at attach (false before fix); installed cleanup pending.
- OF127 update: normal mounted-preflight and after-ACK recovery now have scoped success without worker-debugger instrumentation. Prior instrumented injection/channel failures remain historical, cause unproven; do not claim a product root cause from empty diagnostic. Native Stop worker thread/route change, receipt and counts are in X-WORKER-NO-DEBUGGER-POSTACK-OCT14.jsonl. Restore production saved-stop/settings cap before release (source restored).

## OF-129 - Native focus gap during worker recovery
- Actual installed ownership check211108_43ff21: one root2110478308861157853/receipt/save preserved; after native Stop timeline reported hidden/unfocused despite1000x800 viewport/6cards, then X_CAPTURE_FAILED plus initial_send failure. Same checkpoint retained; no X tabs/outbox after terminal; original window stayed minimized. Network cause NOT established. Exact source: X-DETAIL-RECOVERY-CLEANUP-OCT14.jsonl (prior0714be was terminal before Stop, not interruption proof).
- Current hypothesis: old collector can observe the temporary loss of native rendering while restarted worker is replacing its owner. Verify timing and old/new collector ownership before any fix; do not infer user cancellation or increase timeouts blindly. Next gate that old document during recovery while preserving manual-pause/debugger-cancel semantics. Ownership persistence fixes tab cleanup (65tests; actual detail ID4699 recorded); it does not close recovery rendering. Production checkpoint/cap restored in source.
