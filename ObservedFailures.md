# Observed Failures

This ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch. Git history and topic evidence files own the audit trail.

**Compression protocol (D-081, 2026-11-20):** Resolved failures are kept here as ONE line — OF id, title, FIXED status, and an evidence pointer (commit hash and/or `docs/*EVIDENCE*` file). Full diagnostic/verification detail for RESOLVED failures is intentionally NOT kept in this file; it is preserved in git history (pre-compression commit `80bf9a5` and earlier) and in the referenced evidence files. Full detail remains in this file ONLY for PARTIAL / OPEN / DEFERRED entries, per the governing rule: *"a resolved problem is recorded in one line; full detail is kept only while it is unresolved or its resolution is unverified."* A missing detail section on a FIXED row is therefore deliberate, not a hidden or deleted record. This restores the project's own validated Oct-15 convention (`FAILURE-LEDGER-PROTOCOL-OCT15.json`: `fixed_and_merged_details: 0`). Every FIXED row still carries its OF id + title + status + evidence, so no solved failure is forgotten. **Closed history:** the 145 verified FIXED/Merged one-line stubs are archived verbatim in `ObservedFailures_CLOSED.md`; this ledger now carries only active/open failures.

| Failure | Status | Next action |
|---|---|---|
| OF-001 — Core availability and durable startup | PARTIAL | Verify installed logon/recovery when functional work is complete. |
| OF-002 — X stalls without terminal failure | PARTIAL | Verify a real held/stalled collector reports its cause and allows acknowledged control. |
| OF-003 — Run lifecycle, first-failure visibility and Stop | PARTIAL | Finish remaining lifecycle boundaries after the recovery rendering repair. |
| OF-004 — Unexpected manual runs and scheduled overlap | PARTIAL | Observe one real due attempt and verify provenance/coalescing/date consumption. |
| OF-005 — X capture completeness and navigation reliability | PARTIAL | Continue exceptional cases only; no repeated200-root traversal for narrow patches. |
| Closed history (145 verified FIXED / Merged rows) — | CLOSED | Archived verbatim to `ObservedFailures_CLOSED.md`; full diagnostic detail in git history (`80bf9a5` and earlier) + linked `docs/*EVIDENCE*` files. Nothing deleted; this ledger now lists only active/open failures. |
| OF-008 — YouTube channel, transcript and persistence pipeline | PARTIAL | Resume remaining API-source/recovery gates after X; do not flood blocked sources or invent archive completion. |
| OF-009 — Extension Start backend fails | PARTIAL | Verify migrated absent-Core Start when the blocked live action is available. |
| OF-021 — X content receiver absent after reload | PARTIAL | Verify remaining owned-document receiver boundaries after rendering repair. |
| OF-032 — Stop guard rejects Windows venv redirector owner | PARTIAL | Exercise remaining stop shape only during required maintenance. |
| OF-036 — Parent identity/date and quoted text ownership | PARTIAL | Verify remaining concrete metadata/quote cases only. |
| OF-040 — Queued delivery falsely counted saved / replay counter inflation | PARTIAL | Verify mid-write/capacity boundaries; installed app/popup replay passed. |
| OF-042 — Background/minimized X rendering / debugger cancellation | PARTIAL | Verify minimized recovery transition; retain intermittent scheduled-case evidence. |
| OF-043 — Show more delayed settlement / stale identity | PARTIAL | Observe a new relevant expansion variant and verify full source/store. |
| OF-047 — Fresh notifications entry / delayed source mount | PARTIAL | Verify remaining real entry/reload/outage case; no speculative Wi-Fi diagnosis. |
| OF-052 — Channel actions and retry hide rejected responses | PARTIAL | Verify remaining source Retry branches when eligible without a retry flood. |
| OF-060 — Runtime model encoding aborts keyword retrieval | PARTIAL | Verify native browser outage/recovery during required model gate. |
| OF-066 — Successful X receipt hides missing semantic indexing | PARTIAL | Test installed indexing shortcut/isolation and unchanged source. |
| OF-070 — Runtime package/RAM targets and missing DuckDB bounds | DEFERRED | After integration, measure complete process family using retained workloads. |
| OF-071 — Installer upgrade violates ownership and configuration preservation | PARTIAL | Verify fresh-install path on disposable state after functional gates. |
| OF-084 — Transcript search mixes parent and vector tracks | FIXED | CLOSED 2026-11-20: fix installed + regression-covered; exhaustive 2026-11-19 sweep of all 19 channels / 915 videos found ZERO multi-track videos, so the branch cannot manifest on this archive and no track was fabricated. Re-open only if a natural multi-track video appears. Full detail in git history at this commit. |
| OF-089 — Stop or disable during YouTube embedding still commits | PARTIAL | Observe real model phase and verify native control fence/retained candidate. |
| OF-090 — Transcript chunk timing repeatedly rescans every cue | PARTIAL | Measure during required real acquisition/embedding gate, not extra restart. |
| OF-091 — Complete staged transcripts expire before acknowledgement | PARTIAL | Verify natural aged-source reuse/ACK deletion when available. |
| OF-093 — Full-app state changes have no polite live region | PARTIAL | Verify assistive-technology output during release accessibility gate. |
| OF-099 — Automatic preflight cannot start absent Core | PARTIAL | Verify migrated native cold Start then scheduled absent-Core preflight. |
| OF-104 — Permanent rejected outbox replay | PARTIAL | Full-browser restart remains; installed rejection/worker/alarm/Retry/mixed queue passed. |
| OF-105 — Dead service worker continuation missing | PARTIAL | Verify remaining interruption boundaries after the scoped handoff repair. |
| OF-108 — Folder migration changes extension identity | PARTIAL | Verify migrated-origin cold Start when permitted; remaining recovery/outbox/backups tracked separately. |
| OF-111 — Allocation failures during installed collection | DEFERRED | RAM last; installed malformed-reply validation is verified. |
| OF-116 — Explicit Resume retains earlier debugger cancellation | PARTIAL | Verify real notice-dismissal separation; failed/successful explicit ACK and automatic Stop-intent recovery pass. |
| OF-120 — Resumed timeline dispatch loses its result / Retry ignores retained prefix | PARTIAL | Verify exact resumed-dispatch failure cases after rendering repair. |
| OF-121 — Retained partial capture is incorrectly a completed checkpoint | PARTIAL | Verify unfinished source cannot stop a real retry/run. |
| OF-123 — Observer loss and Core collector deadline in linked existing-window run | PARTIAL | Use one stream; on another observer loss verify actual Pause and same-run resume. |
| OF-127 — Induced preflight worker Stop / injection failure | PARTIAL | After rendering repair, finish remaining scoped interruption gates. |
| OF-129 — Native focus gap during worker recovery | PARTIAL | Verify minimized handoff and remaining interruption boundaries. |
| OF-136 — Account changes during detail extraction can cross delivery boundary | PARTIAL | Actual session transition remains unverified; post-detail and retained-delivery Resume fences pass installed tests. |
| OF-147 — Backfill lacks source/model commit fence | PARTIAL | Installed concurrent indexing/source/track recovery after deployment. |
| OF-157 — Failed scheduled X attempts hide explicit manual Retry | PARTIAL | Verify native popup condition; app Retry/capture pipeline passed. |
| OF-185 - No unified cross-platform author filter/identity (@ENowoslawski X vs @ericnowoslawski YouTube) | PARTIAL | **STAGE 1 (display-only discoverability) LANDED + LIVE-VERIFIED 2026-11-20 ~23:xxZ against restarted Core PID 14024.** Gate fully met: Littlebird rider-(d) endorsement (`LB_CLIP_p1reply.txt`) + OF row filed + counsel hash-out 9.6/10 (>9.4) on the same thread (riders: curated-8-only, honest "separate rows" wording, strictly display-only). Landed: new `backend\tweet_intelligence\author_display.py` (live platform+count hints, curated alias notes); 5 AMBIGUOUS_AUTHOR messages (research + 4 mcp_server sites) now show `X @ENowoslawski (33 posts), YouTube @ericnowoslawski (45 transcripts). Re-run with a specific handle.`; `list_experts` shows curated "also on X/YouTube" notes. Live proof: all 8 curated aliases appear on BOTH platforms (16 notes), Harsh/Harshbir excluded, two Christians separate (Plascencia vs Bonnier), no false merge. Byte-identical proof: all non-target tool outputs drift only by inherent float/refresh nondeterminism (reproduced back-to-back on same Core); code edits are all inside `if ambiguous:` or display-only list lines. 28 tests pass (tests\test_of185_author_display.py + test_d082_fixes.py); compile clean. **STAGE 3 (canonical-author auto-merge in research(author=...)) STILL GATED** on disk healthy (~2 GiB, backup blocked) + backup restored + soak complete + Bharat ratifies default behavior (counsel 8.8 first verdict). Full detail: `docs\OF-185-CURATED-AUTHOR-MAP-2026-11-20.md`, area E notes. |
| OF-186 - No box enumeration / no fetch-by-timestamp for a video | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:3xZ against restarted Core PID 13272 (post-batch):** new MCP tool `list_boxes(video_id)` registered (20 tools, up from 19) and executes on real data - `list_boxes("o8KRssKXoXo")` returned 7 topic boxes with refs `youtube:...:en:True@box:bN` + exact ranges. Timestamp ref `pull("youtube:o8KRssKXoXo:en:True@0:30")` now returns `at 0:24-0:56` with verbatim text (pre-fix '(no saved transcript)'); Littlebird rider honored (containment against actual chunk_spans, whole box + enclosing range, dead zone -> containing chunk). Fix loci: `manifest.py` (`list_boxes`, `_timestamp_hit`, `_parse_ts`) + `mcp_research_tools.py` (`@mcp.tool() list_boxes`). 13 tests in `tests/test_d082_fixes.py` PASS. Prior repro docs/REPRO-OF-186-187-189-191-2026-11-20.md preserved as history. Related: OF-192/OF-193 (@box family, distinct loci). Detail: D-082 directive gap 2. |
| OF-187 - Manifest mixes extractive and abstractive rows without labeling | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** `search()` manifest now labels every row - `desc [AI-summary]:` for model-written summaries vs `desc [verbatim]:` for extractive rows (Q1.1 thread `[AI-summary]`, video box rows `[AI-summary]`). Fix locus `manifest.py::_provenance(kind, ai)` wired into all row-construction branches (thread/tweet/article/box/segment) + both render lines. Littlebird rider honored: provenance on every row. Salvaged-from-OF-188 evidence preserved (whole-video abstractive rows rank high and are citable via read_source). Detail: D-082 directive gaps 3 and 4. |
| OF-188 - Phantom/whole-video refs rank high with no citable content (MuLVnMXLAEo) | INVALID - NOT REPRODUCIBLE (false alarm, counsel 9.6/10, 2026-11-20) | Row preserved, NOT deleted/hidden and NOT marked FIXED (nothing was fixed). Decisive: the product's own research() output carried the CORRECT id `youtube:MuLVnMXLaEo:en:True#0` (index-8 char `a`=97, citable); the reporting model retyped it as `MuLVnMXLAEo` (`A`=65) in prose, then "proved" the gap by calling read_source/get_video_transcript on ITS OWN TYPO. Live: `get_video_transcript("MuLVnMXLAEo")` -> "not found" (CORRECT - that id does not exist); `get_video_transcript("MuLVnMXLaEo")` -> Status [complete], full transcript; `read_source("youtube:MuLVnMXLaEo:en:True#0")` -> citable [0:00] text. No phantom, no missing content, no uncitable ranking. Real adjacent issues preserved under OF-187 (whole-video abstractive ranking) / OF-189 (box coverage) / near-duplicate-id data-quality note. Detail: D-082 directive gap 4. |
| OF-189 - Box coverage gaps in long high-value interviews (nofbCndcUno) | OPEN | Live census 2026-11-20 (docs/REPRO-OF-186-187-189-191-2026-11-20.md): nofbCndcUno boxes #0/#1/#2/#3/#10 DO exist — 'no boxes' claim NOT reproducible. Real gap = videos with NO Topic Boxes (manifest: '(segment; Topic Boxes not built for this video)' on ww0umCkadco, O5ymq1UoPVk). Queue fix spec; distinct from OF-188/OF-187. Detail: D-082 directive gap 5. |
| OF-190 - Timestamp granularity differs by path (manifest start-only vs pull full range) | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** manifest now shows the FULL non-contiguous range - `search()` Q1.2 emitted `at 0:00-0:56, 13:09-13:48, 23:19-23:51, 24:21-25:08` (all box sub-ranges), matching `pull()`'s authoritative full range. Fix loci: `manifest.py::_range_label()` used in `narrow` full-range label + box render line + `list_boxes`. Littlebird rider honored: return whole box with enclosing range. Non-protected `pull()`-as-authoritative rule (docs/gtm-agent-playbook.md) + docs/REPRO-OF-186-OF-190-timestamp-paths.md retained. Related: OF-192/OF-193 (@box family, distinct tools). Detail: D-082 directive gap 6. |
| OF-191 - Platform/kind filter asymmetry (X-side kind= values error) | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** `research(kind="all")` now returns a full EVIDENCE PACK (3 passages/3 sources); `research(kind="boguskind")` is rejected; earlier `x`/`x_post` aliases confirmed working. Fix loci: `research.py::normalize_kind()` (aliases x/x_post/video/transcript + 'all') wired into `research()`; `KIND_VALUES` includes 'all'. This closes the residual that PARTIAL left open (`kind="all"` errored pre-fix). Note: an invalid kind still surfaces the MCP wrapper's generic "Error executing tool" text (wrapper behavior, not a filter defect - accepted values now listed in KIND_VALUES tool description). Counsel 9.6 / Littlebird-endorsed scope. Live repro docs/REPRO-OF-186-187-189-191-2026-11-20.md retained. Detail: D-082 directive gap 7. |
| OF-192 - read_source(@box:bN) silently ignores box span (whole transcript from [0:00]) | FIXED | **LIVE-VERIFIED 2026-11-20 ~21:1xZ against restarted Core PID 11100:** `read_source("youtube:M-fEEXAhorc:en:True@box:b5")` now begins at `[11:13]` (the box span; pre-fix `[0:00]`), no empty-timestamp flood, proper `more:` cursor. Also root-caused + fixed a defect the A/B harness missed: the `t1` box boundary must guard the OUTER cue loop too, else ~1022 empty `[7:30]` lines flood context. 6 permanent regression tests in `tests\test_d082_fixes.py` PASS; full venv suite 629 tests (628 pass, 1 Windows-tempfile flake reproduced clean 3x in isolation, unrelated). Live repro DONE 2026-11-20 (docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md): `read_source(youtube:...@box:b5)` returns the whole transcript from [0:00]; `pull()` on the SAME ref correctly returns [11:13-13:16]. Root cause `research.py:265-270` `_parse` handles only `#chunk`, never `@box`; `:320-354` falls back to cue 0. Modest severity: `pull()` (authoritative) unaffected, no data loss — context-flood/citation-scope risk. Next: D-063 brainstorm to >9.4 then implement — options in evidence file (1 teach `_parse`/`read_source` `@box`; 2 reject `@box` in read_source, point to pull; 3 non-protected doc/playbook rule, available NOW). NON-PROTECTED MITIGATION LANDED 2026-11-20 (counsel 9.5): playbook now tells agents to fetch `@box` spans with `pull()`, not `read_source()` — mitigation only, row stays OPEN for the D-063 protected fix. Related: OF-193 (related_content ignores @box — same ref family, DIFFERENT tool/locus/fix), OF-186, OF-190. Detail: D-082 directive gap 8. |
| OF-193 - related_content(@box:bN) -> 'No relevant passages' (dead end) | FIXED | **LIVE-VERIFIED 2026-11-20 ~21:1xZ against restarted Core PID 11100:** `related_content("youtube:M-fEEXAhorc:en:True@box:b5")` now returns 7 passages (pre-fix: `No relevant passages for []` dead end). `mcp_research_tools.py:82` fix (`src = ref.split("#")[0].split("@")[0]`) landed + live. 6 regression tests in `tests\test_d082_fixes.py` PASS; full venv suite 629 tests (628 pass, 1 Windows-tempfile flake reproduced clean 3x in isolation, unrelated). Live repro DONE 2026-11-20 (docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md § "related_content"): `related_content(youtube:VID:lang:gen@box:b5)` -> `No relevant passages for [] (index: 77620 chunks). Try different wording...` on TWO videos (M-fEEXAhorc, Bn88FvvflW8); controls WORK: tweet ref -> 4 passages, `youtube:...#118` -> 12 passages. Root cause `mcp_research_tools.py:82` does `src = ref.split('#')[0]` (strips only #chunk, NOT @box), passes `...@box:bN` to `research(seed_source=...)` which cannot resolve it -> empty queries. DISTINCT fix locus from OF-192 (which is all in `research.py`): implementing OF-192's fix does NOT fix this row — counsel 9.6/10 rejected folding. Modest severity: `pull()` unaffected, no data loss — dead-end for "find similar to a cited box". Next: D-063 brainstorm to >9.4 then implement (strip/resolve @box before seed_source, or point agents to strip box ref); non-protected doc/playbook option available. NON-PROTECTED MITIGATION LANDED 2026-11-20 (counsel 9.5): playbook now tells agents to strip `@box:bN` before `related_content()` — mitigation only, row stays OPEN for the D-063 protected fix. Related: OF-192, OF-186, OF-190 (@box ref family). Detail: D-082 directive gap 9. |
| OF-195 - narrow() rewrites @box:bN to a single best chunk (drops multi-range Topic Box) | FIXED | Live repro 2026-11-20 (main, read-only): `narrow()` on a held `youtube:M66YQuHFI6w:en:True@box:b13` emits `best ref: ai|youtube:M66YQuHFI6w:en:True#12` - it discards the box's non-contiguous ranges and re-scores at chunk level, so a downstream `pull()` of that ref cannot return the whole box. Root cause `manifest.py:622` `bref = f"{snap.chunks[best].source}#{snap.chunks[best].idx}" if best is not None and it["kind"] in ("box","segment") else r` applies the chunk-rewrite to boxes as well as segments. Fix (protected, counsel ~9.5 >9.4, Littlebird ENDORSED Prompt 1 gap 10): `bref = r if it["kind"] == "box" else f"..."` - box rows keep `@box:bN` (scored by best constituent chunk = max, which the existing `argmax` already does); segment rows unchanged. Micro-A/B (real manifest funcs, temp harness): old -> `_parse` -> ERROR Bad ref; new -> `{'kind':'youtube',...,'box':'b13'}` OK. File-first rider honored per Littlebird (row must exist before protected edit). Related: OF-186/190/192/193 (@box ref family, distinct loci). Detail: D-082 directive gap 11 / D-063 endorsement gap 10. |
| OF-196 - HTTP 429 quota hard-stop has no fallback key swap | DONE — Implemented by Claude (OpenCode, 2026-11-21, SPEC-1): `llm.py`: `call_llm` → `_call_llm_once` wrapper — on HTTP 429, swap `cfg["api_key"]` to `FALLBACK_API_KEY` (`[REDACTED - backup credential; rotate with user]`, SPEC-1) and retry once; subsequent calls use fallback. This bypasses the old dead-stop (`provider_gate.paused`) — the old behavior tripped the gate on 429; the swap never returns to the primary key this session. Live-verified: `call_llm(short_tweet)` → OK, cfg.api_key==fallback; pytest test_llm_agy_provider.py: 6/6 pass. NOTE: SPEC-1 backup key is a credential - never expose/commit; agent handles rotation/containment as needed without blocking on user decision (D-098). NOTE 2026-11-21: a key-leak gap was found and fixed in `llm.py` `_scrub_exc` - the SPEC-1 429 retry originally leaked the PRIMARY key into `llm_errors.jsonl`/`box_error` via the retry exception; `_scrub_exc` now scrubs the retry exception with BOTH keys. OF-177 call-count pin updated from 1 to 2 ('retry once' semantics). Fix loads on next Core restart. | |
| OF-197 - One global model for all LLM layers; no per-layer routing / model fallback | PARTIAL (D-092, 2026-11-21) | Stage 1 live via settings endpoints (classifier=3.1-flash-lite, description/topic_boxes=4-hydrogen). SPEC 2 description-writer 429 fallback implemented in `backend/tweet_intelligence/llm_queue.py` (`_call_description_writer` retries once on 429 with `gemini-3.8-flash` and baked fallback endpoint; scrubs primary+fallback key on fallback failure). Deterministic proof: working-tree pass `tests/test_llm_queue_description_fallback.py` (6, incl. AGY model-only) + `tests/test_llm_queue_of177.py` (8) = 14 pass; mock real-helper proof shows 429,429,200 primary->backup->fallback success and 429,429,429 scrubbed exhaustion. Live opportunistic 429 confirmation pending by policy; no forced 429. Counsel gate: 9.5/10 CONDITIONAL (2026-11-21, ses_dff4589e9ffe952NLQOwMc0dNe) - record OF/gate evidence, no key exposure, AGY provider edge case explicitly handled/noted (HTTP endpoint override irrelevant under agy path; model-only fallback semantics must be explicit). Protected-file change uncommitted; evidence-reconciled only after scoped commit/evidence. Spec: D-092 SPEC file. |
| OF-199 - API key provisioning timing / fallback configuration exposure | OPEN (D-092) | D-092: backup key is a credential - must never appear in errors/logs (existing `_scrub` scrubs only the active key); settings surface must carry fallback + per-layer models safely. Do not wire Gemini API calls into build/backlog phase. Protected `llm.py`/`config.py`. Spec: D-092 SPEC file. | UPDATE 2026-11-21: `_scrub_exc` now scrubs BOTH keys from the retry exception (key-leak fixed); settings surface for fallback/per-layer routing still OPEN. |
| OF-200 - Core responsiveness during storage and logging — G8 environmental flake (PermissionError WinError 32 on settings.json cleanup) | SURFACED, NOT FIXED | **A/B (2026-11-21, main, Tweet Intelligence `.venv`):** `tests/unit/test_core_responsiveness.py` + `tests/unit/test_x_retry_dispatch.py::test_core_rejects_driverless_retry_without_run_or_error_mutation` → 1 failed / 1 passed / 5 skipped; failure: `PermissionError [WinError 32]` deleting `settings.json` at tempdir cleanup (file "used by another process"); flaky — failing subtests vary per run; also fails in isolation. Pre-fix `llm.py` gives identical A/B results (independent of any diff). Standalone runs PASS; only full-suite load reproduces → environmental (AV/file-lock race). Pre-existing/unmodified test files. Later full suite: 650 passed / 2 skipped. |
| OF-202 - D-104 universal error capture/surfacing + zero-write stale marking | PARTIAL (mechanism live) | `c26a48e`/`08c1068`: sentinel ledger, `/v1/errors`, MCP `errors()`, `#/errors` UI all live; zero-write derived `stale` (unresolved + run not active/latest) verified on all 4 surfaces (REST stale_total 709, MCP `[stale]`, UI 195 amber/5 red, actionable=0). Residual verification methods (prod-DB synthetic injection, browser facet injection, sentinel-resolve contract) remain NOTRUN — not a missing capability. Detail below; legacy ID OF-195 COLLISION. |

## OF-001 - Core availability and durable startup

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
- **2026-12-13 Wave 3 (Tier 2 leg PASS, stays PARTIAL):** zero-DOM `device_follow` collector run `run_20261213_110002_13b31f` saved 369, failed 0, 0 tabs created, 0 debugger attaches; X count 2,352 -> 2,721. Remaining exceptional source/metadata/DOM/end cases in the acceptance matrix are still open; this run does not close the row.

- **Status:** PARTIAL
- **Classification:** user-reported
- **Hypothesis / established cause:** Expansion/article/quote and observation gaps had multiple repaired causes; remaining fidelity breadth must not be inferred from item counts. Offline regressions establish test-only traversal shortcuts hid production behavior and a stable empty viewport falsely returned successful source completion before any tweet mounted (docs/X-PRODUCTION-TRAVERSAL-OCT19.json).
- **Evidence:** docs/X-OBSERVED-ROOT-RECONCILIATION-OCT14.json:204 distinct committed/directly observed roots,0 gaps. docs/X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json:366 parents/33 threads pass structural audit.
- **Tried / results:** Combined/nested quotes, long posts and direct/quoted articles now have installed source/storage proofs; obsolete <200 claims removed. Controlled visible rate-limit/challenge banners yield durable Diagnostics errors/zero deliveries/ACK and owned cleanup; challenge auto-terminal failed, rate-limit deliberately stopped after error (docs/X-SOURCE-BLOCKERS-LIVE-OCT15.json). One prose-false-positive regression PASS.
- **Not yet tried:** NOTRUN: remaining exceptional source/metadata/DOM/end cases in docs/X-CONTENT-ACCEPTANCE.md.
- **Dependencies:** Preserve verified prefix and the paused collector. Offline source traversal now uses the production loop:102 focused tests PASS; both prior traversal cases and the empty-bottom regression FAIL-before/PASS-after. Installed empty-shell case remains NOTRUN; docs/X-PRODUCTION-TRAVERSAL-OCT19.json owns scope.
- **Related:** OF-025, OF-036, OF-043, OF-129
- **Next action:** Continue exceptional cases only; no repeated200-root traversal for narrow patches.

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

## OF-071 — Installer upgrade violates ownership and configuration preservation

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** Packaging/uninstall duplicated obsolete identity/task/hive rules, removed unacknowledged staging and ignored failed Stop. Shared fixed identity now validates one owned action, pinned manifest key/native origin and Chromium host path. Stop deactivates the verified supervisor before inspecting its listener. Uninstall preflights targets and preserves every data/staging file. A local atomic archive selector now aligns custom installs with runtime paths; launcher readiness checks the selected archive identity.
- **Evidence:** docs/INSTALL-LIFECYCLE-CONTRACT-OCT16.json.
- **Tried / results:** Disposable uninstall staging-loss and listener-free supervisor cases FAIL-before/PASS-after; committed packager rejected the real pinned manifest before repair.15 lifecycle fixtures, eight existing process-identity checks, four assistant-config tests and all script parse checks PASS. Fresh/idempotent registration, foreign/extra-action/foreign-origin/wrong-key refusal, stop failure and exact source hash preservation covered with mocked system/build operations. Earlier installed upgrade preservation remains scoped in docs/UPGRADE-LIVE-OCT12.json.
- **Not yet tried:** Installed fresh/custom install/uninstall/startup/assistant roundtrip NOTRUN. Full production build passes in a disposable copy (docs/RELEASE-OFFLINE-PRESERVATION-OCT18.json). Custom paths pass33 affected Python tests and20 lifecycle fixtures, including copied-app seeded channel/settings readback and atomic pointer failure (docs/INSTALLATION-PATH-CONTRACT-OCT18.json).
- **Dependencies:** Preserve fixed origin, sole owner, all staged sources, assistant settings and unrelated tasks/registrations. No deployment/live operations during transformation.
- **Next action:** Finish remaining UI coverage, full offline/build gates, then installed lifecycle acceptance.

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

## OF-157 — Failed scheduled X attempts hide explicit manual Retry

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** SourceCard makes a manual-only exception to retryable=false; SCHEDULED_X_RUN_FAILED has no explicit Retry even though the shared handler already dispatches an independent X retry. Current Overview has no X Retry while its latest scheduled failure is displayed and YouTube is paused.
- **Evidence:** docs/X-SCHEDULED-RETRY-AFFORDANCE-OCT18.json.
- **Tried / results:** Scheduled visibility regression FAIL-before/PASS-after;27 focused and502 full frontend tests PASS, full production build PASS. App/popup dispatch X-only Retry while preserving paused YouTube controls/state.
- **Not yet tried:** Native popup Retry condition; app native click/capture PASS.
- **Dependencies:** Preserve notice/manual holds until an explicit click, cooldown guards, permanent unrelated errors, linked immutable run history and paused YouTube work.
- **Next action:** Verify native popup Retry when its source error condition exists; app native four-root/nine-record exact capture, minimized same-window cleanup and held-YouTube/settings preservation PASS.







## OF-202 - D-104 universal error capture/surfacing + zero-write stale marking (mechanism LIVE VERIFIED 2026-11-23; legacy refs used OF-195, a colliding ID)
- **Status:** PARTIAL (mechanism live-verified 2026-11-23; compressed Wave 5-P4 - full historical detail archived at end of `ObservedFailures_CLOSED.md`).
- **Mechanism (live):** sentinel `system:<facet>` ledger, `/v1/errors`, MCP `errors()`, `#/errors` UI; zero-write derived `stale` on 4 surfaces (Wave 5 reconfirm: stale_total == ledger_stale).
- **Residuals (NOTRUN methods, not missing capability):** prod-DB synthetic injection, browser/X facet injection, sentinel-resolve API contract.
- **Next action:** exercise residual verification methods only when a safe allowed path exists; do not claim FIXED.
