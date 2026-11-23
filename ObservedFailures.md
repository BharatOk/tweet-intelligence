# Observed Failures

This ledger exists so failure observations survive context compaction. No app-related failure, however small, should ever need to be re-diagnosed from scratch. Git history and topic evidence files own the audit trail.

**Compression protocol (D-081, 2026-11-20):** Resolved failures are kept here as ONE line — OF id, title, FIXED status, and an evidence pointer (commit hash and/or `docs/*EVIDENCE*` file). Full diagnostic/verification detail for RESOLVED failures is intentionally NOT kept in this file; it is preserved in git history (pre-compression commit `80bf9a5` and earlier) and in the referenced evidence files. Full detail remains in this file ONLY for PARTIAL / OPEN / DEFERRED entries, per the governing rule: *"a resolved problem is recorded in one line; full detail is kept only while it is unresolved or its resolution is unverified."* A missing detail section on a FIXED row is therefore deliberate, not a hidden or deleted record. This restores the project's own validated Oct-15 convention (`FAILURE-LEDGER-PROTOCOL-OCT15.json`: `fixed_and_merged_details: 0`). Every FIXED row still carries its OF id + title + status + evidence, so no solved failure is forgotten. **Closed history:** the 121 verified FIXED/Merged one-line stubs are archived verbatim in `ObservedFailures_CLOSED.md`; this ledger now carries only active/open failures.

| Failure | Status | Next action |
|---|---|---|
| OF-001 — Core availability and durable startup | PARTIAL | Verify installed logon/recovery when functional work is complete. |
| OF-002 — X stalls without terminal failure | PARTIAL | Verify a real held/stalled collector reports its cause and allows acknowledged control. |
| OF-003 — Run lifecycle, first-failure visibility and Stop | PARTIAL | Finish remaining lifecycle boundaries after the recovery rendering repair. |
| OF-004 — Unexpected manual runs and scheduled overlap | PARTIAL | Observe one real due attempt and verify provenance/coalescing/date consumption. |
| OF-005 — X capture completeness and navigation reliability | PARTIAL | Continue exceptional cases only; no repeated200-root traversal for narrow patches. |
| Closed history (121 verified FIXED / Merged rows) — | CLOSED | Archived verbatim to `ObservedFailures_CLOSED.md`; full diagnostic detail in git history (`80bf9a5` and earlier) + linked `docs/*EVIDENCE*` files. Nothing deleted; this ledger now lists only active/open failures. |
| OF-007 — Run now inert report / dispatch acceptance | PARTIAL | Complete unpassed Run now control branches after X recovery. |
| OF-008 — YouTube channel, transcript and persistence pipeline | PARTIAL | Resume remaining API-source/recovery gates after X; do not flood blocked sources or invent archive completion. |
| OF-009 — Extension Start backend fails | PARTIAL | Verify migrated absent-Core Start when the blocked live action is available. |
| OF-021 — X content receiver absent after reload | PARTIAL | Verify remaining owned-document receiver boundaries after rendering repair. |
| OF-032 — Stop guard rejects Windows venv redirector owner | PARTIAL | Exercise remaining stop shape only during required maintenance. |
| OF-033 — Core responsiveness during storage and logging | PARTIAL | Measure exact installed slow operation/health/control responsiveness; sample stack if it actually stalls. |
| OF-036 — Parent identity/date and quoted text ownership | PARTIAL | Verify remaining concrete metadata/quote cases only. |
| OF-040 — Queued delivery falsely counted saved / replay counter inflation | PARTIAL | Verify mid-write/capacity boundaries; installed app/popup replay passed. |
| OF-042 — Background/minimized X rendering / debugger cancellation | PARTIAL | Verify minimized recovery transition; retain intermittent scheduled-case evidence. |
| OF-043 — Show more delayed settlement / stale identity | PARTIAL | Observe a new relevant expansion variant and verify full source/store. |
| OF-047 — Fresh notifications entry / delayed source mount | PARTIAL | Verify remaining real entry/reload/outage case; no speculative Wi-Fi diagnosis. |
| OF-050 — Library detail and large-search delivery | PARTIAL | Finish only unpassed Library error/performance controls. |
| OF-052 — Channel actions and retry hide rejected responses | PARTIAL | Verify remaining source Retry branches when eligible without a retry flood. |
| OF-053 — Backup pruning and error reporting | FIXED | CLOSED 2026-11-20: own scope verifiably fixed — natural daily boundary PASSED 2026-11-19 (byte-exact receipt size=600322048, 5 backups retained under max_backups=7, snapshot opens read-only). Residual low-disk UI case is owned by OF-135's planned thresholds (OF-135.Related already lists OF-053). Full detail in git history at this commit. |
| OF-060 — Runtime model encoding aborts keyword retrieval | PARTIAL | Verify native browser outage/recovery during required model gate. |
| OF-064 — Channel dialog keyboard focus escapes to underlying controls | PARTIAL | Check pending-operation guard during the next necessary Add/remove test. |
| OF-066 — Successful X receipt hides missing semantic indexing | PARTIAL | Test installed indexing shortcut/isolation and unchanged source. |
| OF-070 — Runtime package/RAM targets and missing DuckDB bounds | DEFERRED | After integration, measure complete process family using retained workloads. |
| OF-071 — Installer upgrade violates ownership and configuration preservation | PARTIAL | Verify fresh-install path on disposable state after functional gates. |
| OF-080 — Recovery ignores retained errors beyond the latest50runs | PARTIAL | Use next eligible retained old error to verify exact resolution, without manufacturing production rows. |
| OF-084 — Transcript search mixes parent and vector tracks | FIXED | CLOSED 2026-11-20: fix installed + regression-covered; exhaustive 2026-11-19 sweep of all 19 channels / 915 videos found ZERO multi-track videos, so the branch cannot manifest on this archive and no track was fabricated. Re-open only if a natural multi-track video appears. Full detail in git history at this commit. |
| OF-089 — Stop or disable during YouTube embedding still commits | PARTIAL | Observe real model phase and verify native control fence/retained candidate. |
| OF-090 — Transcript chunk timing repeatedly rescans every cue | PARTIAL | Measure during required real acquisition/embedding gate, not extra restart. |
| OF-091 — Complete staged transcripts expire before acknowledgement | PARTIAL | Verify natural aged-source reuse/ACK deletion when available. |
| OF-093 — Full-app state changes have no polite live region | PARTIAL | Verify assistive-technology output during release accessibility gate. |
| OF-094 — Compact controls violate minimum hit targets | PARTIAL | Desktop 36px branch FIXED + installed rendered/click proof; 44px responsive branch inspection-only, NOTRUN rendered at <=640px — re-measure there only if the control palette changes. |
| OF-099 — Automatic preflight cannot start absent Core | PARTIAL | Verify migrated native cold Start then scheduled absent-Core preflight. |
| OF-101 — Daily backup invalidates storage after rollback OOM | PARTIAL | Isolate backup writes; verify failure containment and installed recovery. |
| OF-104 — Permanent rejected outbox replay | PARTIAL | Full-browser restart remains; installed rejection/worker/alarm/Retry/mixed queue passed. |
| OF-105 — Dead service worker continuation missing | PARTIAL | Verify remaining interruption boundaries after the scoped handoff repair. |
| OF-106 — Root checkpoint could precede descendant commit | PARTIAL | Verify atomic collector interruption at descendant/ACK boundary. |
| OF-108 — Folder migration changes extension identity | PARTIAL | Verify migrated-origin cold Start when permitted; remaining recovery/outbox/backups tracked separately. |
| OF-111 — Allocation failures during installed collection | DEFERRED | RAM last; installed malformed-reply validation is verified. |
| OF-116 — Explicit Resume retains earlier debugger cancellation | PARTIAL | Verify real notice-dismissal separation; failed/successful explicit ACK and automatic Stop-intent recovery pass. |
| OF-120 — Resumed timeline dispatch loses its result / Retry ignores retained prefix | PARTIAL | Verify exact resumed-dispatch failure cases after rendering repair. |
| OF-121 — Retained partial capture is incorrectly a completed checkpoint | PARTIAL | Verify unfinished source cannot stop a real retry/run. |
| OF-123 — Observer loss and Core collector deadline in linked existing-window run | PARTIAL | Use one stream; on another observer loss verify actual Pause and same-run resume. |
| OF-127 — Induced preflight worker Stop / injection failure | PARTIAL | After rendering repair, finish remaining scoped interruption gates. |
| OF-129 — Native focus gap during worker recovery | PARTIAL | Verify minimized handoff and remaining interruption boundaries. |
| OF-135 — Planned low-disk ingestion thresholds absent | PARTIAL | Verify installed retained X delivery/native Retry and visible thresholds. |
| OF-136 — Account changes during detail extraction can cross delivery boundary | PARTIAL | Actual session transition remains unverified; post-detail and retained-delivery Resume fences pass installed tests. |
| OF-138 — Concurrent run-error updates can overwrite each other | PARTIAL | Verify installed concurrent error visibility after reassessment repairs. |
| OF-139 — Transcript parent/video completion commits separately | PARTIAL | Verify installed source commit/recovery after offline transformation. |
| OF-140 — YouTube jobs read global app/config resources | PARTIAL | Verify installed policies/staging through shared app pipeline after transformation. |
| OF-141 — Shutdown discards live producer handles before owner close | PARTIAL | Verify installed shutdown/restart with retained source after transformation. |
| OF-142 — Offline compaction compares logical snapshot physical bytes | PARTIAL | Preserve repair; leave production compaction until the final RAM gate. |
| OF-147 — Backfill lacks source/model commit fence | PARTIAL | Installed concurrent indexing/source/track recovery after deployment. |
| OF-148 — Channel resolver borrows unrelated page identity | PARTIAL | Installed resolution/Add identity after deployment. |
| OF-149 — Discovery/classification coupling loses valid feed or bypasses policy | PARTIAL | Installed discovery/policy/date recovery after deployment. |
| OF-150 — X runtime capture requests lack sender/run ownership | PARTIAL | Verify installed owned/rejected ingress and suspended delivery. |
| OF-157 — Failed scheduled X attempts hide explicit manual Retry | PARTIAL | Verify native popup condition; app Retry/capture pipeline passed. |
| OF-183 — The Account Mismatch Policy setting changes nothing | OPEN | Full detail below; capture-behaviour change in highest-risk path, not yet taken. |
| OF-184 — A self-paused X run silently blocks every later "Run now" with no user-visible Resume path | OPEN | Verified ords 72-73: PAUSE writes collector_pause{since} w/o recovery_required (scheduler.py:562-567); get_active_run counts it active (repository.py:1161); execute_manual_run coalesces (scheduler.py:437-440); collectXRun returns {paused,coalesced:true} and captures 0 (worker.ts:790). A user clicking Run now gets no capture and no clear Resume affordance. Next action (visible, not auto-resume — auto-resume would break Pause stickiness, counsel 9.5): surface coalesced-paused as {status:paused,needs_explicit_resume:true} and expose a Resume control in the installed UI; verify against installed dist. NOT gated - active work. |
| OF-185 - No unified cross-platform author filter/identity (@ENowoslawski X vs @ericnowoslawski YouTube) | PARTIAL | **STAGE 1 (display-only discoverability) LANDED + LIVE-VERIFIED 2026-11-20 ~23:xxZ against restarted Core PID 14024.** Gate fully met: Littlebird rider-(d) endorsement (`LB_CLIP_p1reply.txt`) + OF row filed + counsel hash-out 9.6/10 (>9.4) on the same thread (riders: curated-8-only, honest "separate rows" wording, strictly display-only). Landed: new `backend\tweet_intelligence\author_display.py` (live platform+count hints, curated alias notes); 5 AMBIGUOUS_AUTHOR messages (research + 4 mcp_server sites) now show `X @ENowoslawski (33 posts), YouTube @ericnowoslawski (45 transcripts). Re-run with a specific handle.`; `list_experts` shows curated "also on X/YouTube" notes. Live proof: all 8 curated aliases appear on BOTH platforms (16 notes), Harsh/Harshbir excluded, two Christians separate (Plascencia vs Bonnier), no false merge. Byte-identical proof: all non-target tool outputs drift only by inherent float/refresh nondeterminism (reproduced back-to-back on same Core); code edits are all inside `if ambiguous:` or display-only list lines. 28 tests pass (tests\test_of185_author_display.py + test_d082_fixes.py); compile clean. **STAGE 3 (canonical-author auto-merge in research(author=...)) STILL GATED** on disk healthy (~2 GiB, backup blocked) + backup restored + soak complete + Bharat ratifies default behavior (counsel 8.8 first verdict). Full detail: `docs\OF-185-CURATED-AUTHOR-MAP-2026-11-20.md`, area E notes. |
| OF-186 - No box enumeration / no fetch-by-timestamp for a video | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:3xZ against restarted Core PID 13272 (post-batch):** new MCP tool `list_boxes(video_id)` registered (20 tools, up from 19) and executes on real data - `list_boxes("o8KRssKXoXo")` returned 7 topic boxes with refs `youtube:...:en:True@box:bN` + exact ranges. Timestamp ref `pull("youtube:o8KRssKXoXo:en:True@0:30")` now returns `at 0:24-0:56` with verbatim text (pre-fix '(no saved transcript)'); Littlebird rider honored (containment against actual chunk_spans, whole box + enclosing range, dead zone -> containing chunk). Fix loci: `manifest.py` (`list_boxes`, `_timestamp_hit`, `_parse_ts`) + `mcp_research_tools.py` (`@mcp.tool() list_boxes`). 13 tests in `tests/test_d082_fixes.py` PASS. Prior repro docs/REPRO-OF-186-187-189-191-2026-11-20.md preserved as history. Related: OF-192/OF-193 (@box family, distinct loci). Detail: D-082 directive gap 2. |
| OF-187 - Manifest mixes extractive and abstractive rows without labeling | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** `search()` manifest now labels every row - `desc [AI-summary]:` for model-written summaries vs `desc [verbatim]:` for extractive rows (Q1.1 thread `[AI-summary]`, video box rows `[AI-summary]`). Fix locus `manifest.py::_provenance(kind, ai)` wired into all row-construction branches (thread/tweet/article/box/segment) + both render lines. Littlebird rider honored: provenance on every row. Salvaged-from-OF-188 evidence preserved (whole-video abstractive rows rank high and are citable via read_source). Detail: D-082 directive gaps 3 and 4. |
| OF-188 - Phantom/whole-video refs rank high with no citable content (MuLVnMXLAEo) | INVALID - NOT REPRODUCIBLE (false alarm, counsel 9.6/10, 2026-11-20) | Row preserved, NOT deleted/hidden and NOT marked FIXED (nothing was fixed). Decisive: the product's own research() output carried the CORRECT id `youtube:MuLVnMXLaEo:en:True#0` (index-8 char `a`=97, citable); the reporting model retyped it as `MuLVnMXLAEo` (`A`=65) in prose, then "proved" the gap by calling read_source/get_video_transcript on ITS OWN TYPO. Live: `get_video_transcript("MuLVnMXLAEo")` -> "not found" (CORRECT - that id does not exist); `get_video_transcript("MuLVnMXLaEo")` -> Status [complete], full transcript; `read_source("youtube:MuLVnMXLaEo:en:True#0")` -> citable [0:00] text. No phantom, no missing content, no uncitable ranking. Real adjacent issues preserved under OF-187 (whole-video abstractive ranking) / OF-189 (box coverage) / near-duplicate-id data-quality note. Detail: D-082 directive gap 4. |
| OF-189 - Box coverage gaps in long high-value interviews (nofbCndcUno) | OPEN | Live census 2026-11-20 (docs/REPRO-OF-186-187-189-191-2026-11-20.md): nofbCndcUno boxes #0/#1/#2/#3/#10 DO exist — 'no boxes' claim NOT reproducible. Real gap = videos with NO Topic Boxes (manifest: '(segment; Topic Boxes not built for this video)' on ww0umCkadco, O5ymq1UoPVk). Queue fix spec; distinct from OF-188/OF-187. Detail: D-082 directive gap 5. |
| OF-190 - Timestamp granularity differs by path (manifest start-only vs pull full range) | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** manifest now shows the FULL non-contiguous range - `search()` Q1.2 emitted `at 0:00-0:56, 13:09-13:48, 23:19-23:51, 24:21-25:08` (all box sub-ranges), matching `pull()`'s authoritative full range. Fix loci: `manifest.py::_range_label()` used in `narrow` full-range label + box render line + `list_boxes`. Littlebird rider honored: return whole box with enclosing range. Non-protected `pull()`-as-authoritative rule (docs/gtm-agent-playbook.md) + docs/REPRO-OF-186-OF-190-timestamp-paths.md retained. Related: OF-192/OF-193 (@box family, distinct tools). Detail: D-082 directive gap 6. |
| OF-191 - Platform/kind filter asymmetry (X-side kind= values error) | FIXED | **LIVE-VERIFIED 2026-11-20 ~22:2xZ against restarted Core PID 13272:** `research(kind="all")` now returns a full EVIDENCE PACK (3 passages/3 sources); `research(kind="boguskind")` is rejected; earlier `x`/`x_post` aliases confirmed working. Fix loci: `research.py::normalize_kind()` (aliases x/x_post/video/transcript + 'all') wired into `research()`; `KIND_VALUES` includes 'all'. This closes the residual that PARTIAL left open (`kind="all"` errored pre-fix). Note: an invalid kind still surfaces the MCP wrapper's generic "Error executing tool" text (wrapper behavior, not a filter defect - accepted values now listed in KIND_VALUES tool description). Counsel 9.6 / Littlebird-endorsed scope. Live repro docs/REPRO-OF-186-187-189-191-2026-11-20.md retained. Detail: D-082 directive gap 7. |
| OF-192 - read_source(@box:bN) silently ignores box span (whole transcript from [0:00]) | FIXED | **LIVE-VERIFIED 2026-11-20 ~21:1xZ against restarted Core PID 11100:** `read_source("youtube:M-fEEXAhorc:en:True@box:b5")` now begins at `[11:13]` (the box span; pre-fix `[0:00]`), no empty-timestamp flood, proper `more:` cursor. Also root-caused + fixed a defect the A/B harness missed: the `t1` box boundary must guard the OUTER cue loop too, else ~1022 empty `[7:30]` lines flood context. 6 permanent regression tests in `tests\test_d082_fixes.py` PASS; full venv suite 629 tests (628 pass, 1 Windows-tempfile flake reproduced clean 3x in isolation, unrelated). Live repro DONE 2026-11-20 (docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md): `read_source(youtube:...@box:b5)` returns the whole transcript from [0:00]; `pull()` on the SAME ref correctly returns [11:13-13:16]. Root cause `research.py:265-270` `_parse` handles only `#chunk`, never `@box`; `:320-354` falls back to cue 0. Modest severity: `pull()` (authoritative) unaffected, no data loss — context-flood/citation-scope risk. Next: D-063 brainstorm to >9.4 then implement — options in evidence file (1 teach `_parse`/`read_source` `@box`; 2 reject `@box` in read_source, point to pull; 3 non-protected doc/playbook rule, available NOW). NON-PROTECTED MITIGATION LANDED 2026-11-20 (counsel 9.5): playbook now tells agents to fetch `@box` spans with `pull()`, not `read_source()` — mitigation only, row stays OPEN for the D-063 protected fix. Related: OF-193 (related_content ignores @box — same ref family, DIFFERENT tool/locus/fix), OF-186, OF-190. Detail: D-082 directive gap 8. |
| OF-193 - related_content(@box:bN) -> 'No relevant passages' (dead end) | FIXED | **LIVE-VERIFIED 2026-11-20 ~21:1xZ against restarted Core PID 11100:** `related_content("youtube:M-fEEXAhorc:en:True@box:b5")` now returns 7 passages (pre-fix: `No relevant passages for []` dead end). `mcp_research_tools.py:82` fix (`src = ref.split("#")[0].split("@")[0]`) landed + live. 6 regression tests in `tests\test_d082_fixes.py` PASS; full venv suite 629 tests (628 pass, 1 Windows-tempfile flake reproduced clean 3x in isolation, unrelated). Live repro DONE 2026-11-20 (docs/D-082-READ-SOURCE-BOX-REF-GAP-2026-11-20.md § "related_content"): `related_content(youtube:VID:lang:gen@box:b5)` -> `No relevant passages for [] (index: 77620 chunks). Try different wording...` on TWO videos (M-fEEXAhorc, Bn88FvvflW8); controls WORK: tweet ref -> 4 passages, `youtube:...#118` -> 12 passages. Root cause `mcp_research_tools.py:82` does `src = ref.split('#')[0]` (strips only #chunk, NOT @box), passes `...@box:bN` to `research(seed_source=...)` which cannot resolve it -> empty queries. DISTINCT fix locus from OF-192 (which is all in `research.py`): implementing OF-192's fix does NOT fix this row — counsel 9.6/10 rejected folding. Modest severity: `pull()` unaffected, no data loss — dead-end for "find similar to a cited box". Next: D-063 brainstorm to >9.4 then implement (strip/resolve @box before seed_source, or point agents to strip box ref); non-protected doc/playbook option available. NON-PROTECTED MITIGATION LANDED 2026-11-20 (counsel 9.5): playbook now tells agents to strip `@box:bN` before `related_content()` — mitigation only, row stays OPEN for the D-063 protected fix. Related: OF-192, OF-186, OF-190 (@box ref family). Detail: D-082 directive gap 9. |
| OF-194 - research() evidence packs show rel 1.0 on nonsense/off-domain queries with no weak-coverage caveat | FIXED | **LIVE-VERIFIED 2026-11-20 ~21:1xZ against restarted Core PID 11100:** `research(questions="qzxwv potato umbrella quantum banana")` now opens with `WEAK COVERAGE: best semantic similarity 0.41 is below 0.55 - rel is rank within query, not match quality; reword before trusting these passages.` (pre-fix: no caveat, confident rel 1.0). Local `WEAK_COVERAGE_SIM=0.55` constant in `research.py` (counsel ordinal-3; NOT a manifest import - circular-import safe). 6 regression tests in `tests\test_d082_fixes.py` PASS; full venv suite 629 tests (628 pass, 1 environmental Windows-tempfile flake reproduced clean 3x in isolation, unrelated). Live repro DONE 2026-11-20 (counsel 9.5/10): `research(questions="qzxwv potato umbrella quantum banana", max_tokens=500)` -> confident `EVIDENCE PACK ... 3 passages, 2 sources ... rel 1.0` on sweet-potato / Taiwan snippets with ZERO caveat; identical `search()` -> `best sem 0.41` + `WEAK COVERAGE: ... below 0.55 - rel is rank within this query, not match quality; reword before trusting these rows.` Root cause: `research.py:195/223` `score = fused[i]/top` (best always 1.0 by design); `format_pack()` (:229-258) prints `rel` with NO weak-coverage line, unlike `manifest.py:36-39/418` which states the caveat in words. Commit `3b1e6d1` added the caveat to the SEARCH/manifest side only (manifest.py + tests) — research.py was never fixed. OF-145 (CLOSED) covers search only — not reopened/folded. Honesty/trust asymmetry, not data loss: passages are real but weakly matched; research()'s MCP description says 'START HERE for any GTM question' so agents hit the misleading pack FIRST. Next: D-063 brainstorm to >9.4 then implement (make format_pack print best_sem + the same WEAK COVERAGE line; option in `docs/D-082-GAP-FIX-SPECS-2026-11-20.md`); protected `research.py`, queued LAST. NON-PROTECTED MITIGATION LANDED 2026-11-20 (counsel 9.5): playbook tells agents `rel` is rank-within-query, confirm with `search()` `best sem`/WEAK COVERAGE before trusting — mitigation only, row stays OPEN. Distinct from the @box family OF-192/193 and from OF-187/145. Detail: D-082 directive gap 10. **SECOND DEFECT (false caveat) FIXED + LIVE-VERIFIED 2026-11-20 ~21:4xZ against restarted Core PID 13464:** no-query `related_content` seed packs and degraded keyword-only packs emitted `WEAK COVERAGE: best semantic similarity 0.00 is below 0.55 ... reword before trusting these passages` with `queries: []` — a confidently-wrong statement. Root cause: `best_sem=0.0` init unconditionally, seed path never updates it, `format_pack` fired caveat whenever `<0.55`. Fix = guard `research.py:257 if res.get("queries") and not res.get("degraded") and bs is not None and bs < WEAK_COVERAGE_SIM:` (correctness completion of already-endorsed OF-194; counsel 9.6 cleared pure-code restarts; no new protected decision). LIVE A/B on PID 13464 ALL PASS: (a) `related_content({ref:"youtube:C4cecMK0a8c:en:True#1"})` -> `EVIDENCE PACK | queries: [] ...` with NO false caveat (pre-flip: false 0.00 caveat); (b) weak query "quantum chromodynamics lattice gauge theory gluon confinement" -> caveat STILL fires at 0.35 (legitimate signal preserved); (c) strong query "how to book meetings from cold email replies" -> silent. 2 regression tests added (`test_of194_no_query_seed_pack_has_no_false_caveat`, `test_of194_degraded_pack_has_no_false_caveat`); `test_d082_fixes.py` = 8/8 pass. `restart.ps1` clean, `/health ok/ready`, cursor preserved `2123881757665882481`. Full-suite 20 failures (and 16 in unit isolation) classified ENVIRONMENTAL (0.83GB free RAM -> DuckDB OOM + `STATUS_COMMITMENT_LIMIT`; Windows tempfile `PermissionError WinError 32`; wrong-CWD `tests/fixtures/x` + `ModuleNotFoundError: backend` in subprocess) — `test_cli.py` passes 11/11 from project root; none touch `format_pack`. |
| OF-195 - narrow() rewrites @box:bN to a single best chunk (drops multi-range Topic Box) | FIXED | Live repro 2026-11-20 (main, read-only): `narrow()` on a held `youtube:M66YQuHFI6w:en:True@box:b13` emits `best ref: ai|youtube:M66YQuHFI6w:en:True#12` - it discards the box's non-contiguous ranges and re-scores at chunk level, so a downstream `pull()` of that ref cannot return the whole box. Root cause `manifest.py:622` `bref = f"{snap.chunks[best].source}#{snap.chunks[best].idx}" if best is not None and it["kind"] in ("box","segment") else r` applies the chunk-rewrite to boxes as well as segments. Fix (protected, counsel ~9.5 >9.4, Littlebird ENDORSED Prompt 1 gap 10): `bref = r if it["kind"] == "box" else f"..."` - box rows keep `@box:bN` (scored by best constituent chunk = max, which the existing `argmax` already does); segment rows unchanged. Micro-A/B (real manifest funcs, temp harness): old -> `_parse` -> ERROR Bad ref; new -> `{'kind':'youtube',...,'box':'b13'}` OK. File-first rider honored per Littlebird (row must exist before protected edit). Related: OF-186/190/192/193 (@box ref family, distinct loci). Detail: D-082 directive gap 11 / D-063 endorsement gap 10. |
| OF-196 - HTTP 429 quota hard-stop has no fallback key swap | DONE — Implemented by Claude (OpenCode, 2026-11-21, SPEC-1): `llm.py`: `call_llm` → `_call_llm_once` wrapper — on HTTP 429, swap `cfg["api_key"]` to `FALLBACK_API_KEY` (`[REDACTED - backup credential; rotate with user]`, SPEC-1) and retry once; subsequent calls use fallback. This bypasses the old dead-stop (`provider_gate.paused`) — the old behavior tripped the gate on 429; the swap never returns to the primary key this session. Live-verified: `call_llm(short_tweet)` → OK, cfg.api_key==fallback; pytest test_llm_agy_provider.py: 6/6 pass. NOTE: SPEC-1 backup key is a credential - never expose/commit; agent handles rotation/containment as needed without blocking on user decision (D-098). NOTE 2026-11-21: a key-leak gap was found and fixed in `llm.py` `_scrub_exc` - the SPEC-1 429 retry originally leaked the PRIMARY key into `llm_errors.jsonl`/`box_error` via the retry exception; `_scrub_exc` now scrubs the retry exception with BOTH keys. OF-177 call-count pin updated from 1 to 2 ('retry once' semantics). Fix loads on next Core restart. | |
| OF-197 - One global model for all LLM layers; no per-layer routing / model fallback | PARTIAL (D-092, 2026-11-21) | Stage 1 live via settings endpoints (classifier=3.1-flash-lite, description/topic_boxes=4-hydrogen). SPEC 2 description-writer 429 fallback implemented in `backend/tweet_intelligence/llm_queue.py` (`_call_description_writer` retries once on 429 with `gemini-3.8-flash` and baked fallback endpoint; scrubs primary+fallback key on fallback failure). Deterministic proof: working-tree pass `tests/test_llm_queue_description_fallback.py` (6, incl. AGY model-only) + `tests/test_llm_queue_of177.py` (8) = 14 pass; mock real-helper proof shows 429,429,200 primary->backup->fallback success and 429,429,429 scrubbed exhaustion. Live opportunistic 429 confirmation pending by policy; no forced 429. Counsel gate: 9.5/10 CONDITIONAL (2026-11-21, ses_dff4589e9ffe952NLQOwMc0dNe) - record OF/gate evidence, no key exposure, AGY provider edge case explicitly handled/noted (HTTP endpoint override irrelevant under agy path; model-only fallback semantics must be explicit). Protected-file change uncommitted; evidence-reconciled only after scoped commit/evidence. Spec: D-092 SPEC file. |
| OF-198 - No dedicated third LLM layer / opencode-CLI backlog path | OPEN (D-092) | D-092: topic boxes are YouTube-only, non-short videos, one transcript per request (structure already exists in `process_box`); description layer must not mention topic boxes. Build/backlog LLM must route via local opencode CLI (classifier=Iceman free, hydrogen-class=Big Pickle); Gemini API path reserved until project complete + backlog cleared. Protected `llm.py`. Verified transport: `opencode.cmd run --format json --model <id> <prompt>` -> JSONL `type:"text"` parts. Spec: D-092 SPEC file. |
| OF-199 - API key provisioning timing / fallback configuration exposure | OPEN (D-092) | D-092: backup key is a credential - must never appear in errors/logs (existing `_scrub` scrubs only the active key); settings surface must carry fallback + per-layer models safely. Do not wire Gemini API calls into build/backlog phase. Protected `llm.py`/`config.py`. Spec: D-092 SPEC file. | UPDATE 2026-11-21: `_scrub_exc` now scrubs BOTH keys from the retry exception (key-leak fixed); settings surface for fallback/per-layer routing still OPEN. |
| OF-200 - Core responsiveness during storage and logging — G8 environmental flake (PermissionError WinError 32 on settings.json cleanup) | SURFACED, NOT FIXED | **A/B (2026-11-21, main, Tweet Intelligence `.venv`):** `tests/unit/test_core_responsiveness.py` + `tests/unit/test_x_retry_dispatch.py::test_core_rejects_driverless_retry_without_run_or_error_mutation` → 1 failed / 1 passed / 5 skipped; failure: `PermissionError [WinError 32]` deleting `settings.json` at tempdir cleanup (file "used by another process"); flaky — failing subtests vary per run; also fails in isolation. Pre-fix `llm.py` gives identical A/B results (independent of any diff). Standalone runs PASS; only full-suite load reproduces → environmental (AV/file-lock race). Pre-existing/unmodified test files. Later full suite: 650 passed / 2 skipped. |
| OF-201 - Honest terminal transcript statuses flipped back to pending on RSS re-discovery (LIVE VERIFIED 2026-11-23) | FIXED | `c26a48e`/`08c1068`: upsert_video preserves only `(complete,no_matching_language)` on both status+error CASEs (counsel 9.4/10 after premiere-requeue regression). 43 tests+10 subtests green; 2 live syncs left NO_MATCHING_LANGUAGE 30/45 unchanged, both videos terminal with last_attempt_at 12:07. Detail below. |
| OF-202 - D-104 universal error capture/surfacing + zero-write stale marking | PARTIAL (mechanism live) | `c26a48e`/`08c1068`: sentinel ledger, `/v1/errors`, MCP `errors()`, `#/errors` UI all live; zero-write derived `stale` (unresolved + run not active/latest) verified on all 4 surfaces (REST stale_total 709, MCP `[stale]`, UI 195 amber/5 red, actionable=0). Residual verification methods (prod-DB synthetic injection, browser facet injection, sentinel-resolve contract) remain NOTRUN — not a missing capability. Detail below; legacy ID OF-195 COLLISION. |
| OF-203 - MCP tool exceptions bypassed the universal ledger (G-M1) | FIXED | Universal MCP tool exception ledger (G-M1) landed and live-verified; see D-104/OF-202 zero-write stale + G notes §11. Header renumbered from colliding OF-196 (429 fallback row). |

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

- **Status:** PARTIAL (reconciled 2026-11-20: table said OPEN, detail said FIXED. Desktop 36px branch is FIXED with installed rendered+click proof 2026-11-18; the 44px responsive branch was stylesheet-inspection-only, never rendered at <=640px, so the entry cannot be fully closed.)
- **Classification:** product failure
- **Hypothesis / established cause:** Compact heights/checkbox labels violated specified desktop36px/responsive44px hit areas.
- **Evidence:** docs/ACCESSIBLE-HIT-TARGETS-OCT12.json: available installed target evidence requires scope review before closure. **Measured 2026-11-18 on the built stylesheet** (`dist/assets/styles-DMEfBnq1.css`): every `.app-container`/`.popup-root` button, input (except checkbox/radio), select and textarea declares `min-width:36px !important; min-height:36px !important`; the `@media (max-width: 640px)` block raises all of those plus `label:has(input[type=checkbox])` to `44px !important`; checkbox labels are flex-centred at 36x36 so the padded label itself is the target.
- **Tried / results:** Source minimum-control/padded-label dimensions added. **Rendered readback, 2026-11-18, installed extension `abcckjflghfoiodbijgppbkfbojalidk` on `#/settings` at viewport width 1430:** 40 visible controls, **0 below 36 px** in either dimension; the three checkbox labels each measure exactly 36 px tall, `display:flex`, `min-width/min-height:36px`, wrapping a 16x16 box - so the padded label, not the box, is the hit area. **Click branch:** a real `click_at_xy` at the padded label centre (not the 16 px box) toggled `Include Archived Live Streams` True -> False and back False -> True, each surviving a `Page.reload`. The earlier "toggled then reverted" reading was OF-181/OF-182 - the save never ran.
- **Not yet tried:** Nothing on the recorded finding. The 44 px responsive branch is a stylesheet rule verified by inspection, not by a rendered measurement at <=640 px.
- **Dependencies:** Leave aesthetics last; functional hit-target requirement remains.
- **Next action:** None. Re-measure only if the control palette changes.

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

## OF-157 — Failed scheduled X attempts hide explicit manual Retry

- **Status:** PARTIAL
- **Classification:** product failure
- **Hypothesis / established cause:** SourceCard makes a manual-only exception to retryable=false; SCHEDULED_X_RUN_FAILED has no explicit Retry even though the shared handler already dispatches an independent X retry. Current Overview has no X Retry while its latest scheduled failure is displayed and YouTube is paused.
- **Evidence:** docs/X-SCHEDULED-RETRY-AFFORDANCE-OCT18.json.
- **Tried / results:** Scheduled visibility regression FAIL-before/PASS-after;27 focused and502 full frontend tests PASS, full production build PASS. App/popup dispatch X-only Retry while preserving paused YouTube controls/state.
- **Not yet tried:** Native popup Retry condition; app native click/capture PASS.
- **Dependencies:** Preserve notice/manual holds until an explicit click, cooldown guards, permanent unrelated errors, linked immutable run history and paused YouTube work.
- **Next action:** Verify native popup Retry when its source error condition exists; app native four-root/nine-record exact capture, minimized same-window cleanup and held-YouTube/settings preservation PASS.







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

## OF-194 — research() evidence packs show rel 1.0 on off-domain queries with no weak-coverage caveat

- **Status:** OPEN
- **Classification:** product honesty / trust asymmetry in the MCP intelligence layer (D-059, Area E) — not data loss; the passages are real, just weakly matched.
- **Found by:** main's bounded D-082 user-level tool sweep on 2026-11-20; filed per counsel 9.5/10 (a third real gap from the same sweep, after OF-192/OF-193).
- **Evidence (fresh dual-probe, 2026-11-20):** `research(questions="qzxwv potato umbrella quantum banana", max_tokens=500)` -> `EVIDENCE PACK | queries: [...] | 3 passages, 2 sources, 2 authors | ~473/500 tokens`, top row `[1] YouTube | Lex Fridman | 2026-10-13 @ 25:01 | rel 1.0` with a sweet-potato / Taiwan-transcript snippet, and NO caveat that coverage is weak. The identical `search(queries=["qzxwv potato umbrella quantum banana"])` -> `best sem 0.41` + `WEAK COVERAGE: best semantic similarity 0.41 is below 0.55 - rel is rank within this query, not match quality; reword before trusting these rows.` An agent following research()'s own MCP description ('START HERE for any GTM question') sees the confident rel 1.0 pack first.
- **Established cause (installed source, read-only):** `research.py:195` `top = fused[order[0]]`; `:223` `"score": round(fused[i]/top, 3)` — `rel` is normalized to the query's own top row, so the best is ALWAYS 1.0 regardless of absolute match. `format_pack()` (`:229-258`) prints `rel {p['score']}` and the 'Archived != endorsed' footer, but no weak-coverage warning. By contrast `manifest.py:36-39` documents the exact design ('a nonsense question still shows rel 1.0 for its best row ... the manifest states it in words rather than leaving the agent to infer it') and `:418` prints the WEAK COVERAGE line. The words exist precisely because the number is misleading.
- **Why it is distinct / not already covered:** commit `3b1e6d1` added the weak-coverage caveat to the SEARCH path only (`backend/tweet_intelligence/manifest.py` + `tests/test_manifest.py`); `research.py` was never touched. OF-145 (CLOSED) is the search-side row. No OPEN row covers research(). Reopening OF-145 or folding into OF-187 would relabel a closed/distinct row — forbidden by D-081 (never relabel/hide) and by this directive's anti-drift invariant. Not the OF-192/193 @box family (different tool, no refs involved).
- **Tried / results:** non-protected mitigation landed 2026-11-20 — `docs/gtm-agent-playbook.md` now tells agents to treat research() `rel` as rank-within-query and confirm with search() `best sem`/WEAK COVERAGE before trusting a research pack. Verified against fresh raw dual-probe output first (OF-188 lesson: never document an unverified workaround). Row stays OPEN — mitigation is not closure.
- **Options for Littlebird (protected, prepared NOT committed):** (1) add a `best_sem` absolute score to research result + have `format_pack()` print the same `WEAK COVERAGE ... reword before trusting these rows.` line as manifest.py (preferred — honest, mirrors the proven search behavior); (2) document-only (already shipped as the mitigation), accept the asymmetry. Option in `docs/D-082-GAP-FIX-SPECS-2026-11-20.md`.
- **Dependencies:** D-063 protected-set gate (`research.py`); counsel >9.4 at implement time; Littlebird is LAST-only (exit conditions 1-7 unmet) so this is prepared work, never 'waiting/gated'.
- **Related:** OF-145 (CLOSED, search-side weak coverage — same honesty theme, different tool), OF-187 (extractive/abstractive labeling, distinct locus), OF-192/OF-193 (@box ref family, distinct). Detail: D-082 directive gap 10.
- **Next action:** D-063 brainstorm to >9.4 on the batched question (option 1), then implement + verify research() emits the caveat on the nonsense-probe; mitigation already live keeps agents safe meanwhile.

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

## OF-203 - MCP tool exceptions bypassed the universal ledger (G-M1) - CLOSED (protected change)
- **ID mapping (2026-11-23):** this row was historically labelled OF-196, but table row OF-196 belongs to a different issue (HTTP 429 fallback key swap, DONE). Renumbered to OF-203 so every header has its own status row; older refs saying "OF-196 (G-M1)" mean OF-203. No history rewritten — only disambiguated.

- **Status:** CLOSED for this defect. D-104 as a whole remains PARTIAL (see OF-195).
- **Classification:** D-104 #1 (every error detectable + surfaced in `/v1/errors`, UI and MCP `errors()`); protected-file change under D-054/D-063 (`mcp_server.py`, `mcp_research_tools.py`).
- **Found by:** 2026-11-23 code-aware gap sweep, `work areas/G - protocol (notes).md` §11 NEW-GAP G-M1 (read-only at filing). Closed by subagent `ses_df8b88275ffeWFp3wkrFceRfKo`.
- **Established cause:** 3 legacy tools returned `"Error executing …"` strings without recording anything; 6 more had no try/except; 12 async research tools had no try/except. None wrote `facet='mcp'`, so a failure was visible only to the immediate caller and absent from `system:mcp`, `/v1/errors`, the `#/errors` screen and MCP `errors()`.
- **Fix / evidence:** one shared recorder `record_mcp_tool_exception()` (`mcp_server.py:154`) writes `facet='mcp'`, `source='system:mcp'`, `code='MCP_TOOL_FAILED'`, stable per-tool message (dedup via `repository.record_error`) and full detail in `technical_context`. Applied at the tool boundary only: `_threaded_tool()` (`:200`) for the 9 legacy tools, explicit calls before the 3 error-string returns (`:243/:581/:785`), and `mcp_tool_with_error_ledger()` (`:180`) on all 12 async tools in `mcp_research_tools.py` (DB write offloaded at `:191`). No successful return shape, tool name/count or exception contract changed. Tests: `tests/unit/test_d104_universal_errors.py:129/:156/:181` (error string -> `system:mcp` row with dedup; async guard records + re-raises; threaded guard records + re-raises) -> `9 passed`; with `test_claude_reliability.py` + `test_model_failure_reporting.py` -> `21 passed`. Pre-existing, unrelated: `test_mcp_server.py` (2) and `test_mcp_stdio.py` (1) assert 20 registered tools while HEAD already registers 21 (the `errors` tool) - unchanged by this fix.
- **Adversarial self-review (counsel unavailable, quota; protected gate):** challenged (a) coverage - all 21 tools cross-checked (9 threaded + 12 async; the 3 swallowed exceptions explicitly recorded), (b) contract - string returns, registrations and re-raised exceptions verified unchanged by tests, (c) dedup - stable message verified with occurrences >= 2, (d) Core safety - the async guard offloads the ledger write so a busy archive cannot stall the event loop, and ledger failure never masks the tool error, (e) residual - `_ACTIVE_DB` must be set by Core (helper no-ops without it, since it must never call `get_db()` and risk masking the tool error). Live SSE loopback probe added: 21 tools listed, legacy `get_recent_tweets` + async `list_experts` returned normally, and a patched `search_content` failure returned the unchanged error string while writing exactly one `system:mcp / MCP_TOOL_FAILED` row. **Confidence 9.7/10.** No commit/push by this subagent.
- **Not yet tried:** reading the failure back through the MCP `errors()` tool itself over live SSE (verified instead via `repository.list_errors` on the same in-memory DB); updating the stale 20-tool count assertions (owned elsewhere).
- **Dependencies:** D-054/D-063 protected-file gate honored via this review and row; no schema change; no 8-table invariant change.
- **Related:** OF-195 (D-104 umbrella), NEW-GAP G-M1 (area G §11), NEW-GAP A2 (area A §13, closed in the same pass).

## OF-201 - Honest terminal transcript statuses flipped back to pending on RSS re-discovery (LIVE VERIFIED 2026-11-23)
- **LIVE VERIFIED 2026-11-23 (post-Core-restart):** two targeted `POST /v1/youtube/sync` runs (first partial with feed errors; second clean `channels_synced=2`, 0 errors) left NO_MATCHING_LANGUAGE count unchanged (30 targeted / 45 total) and both `blFyqYF1LSI` / `F-p5Mlq6pMI` at `no_matching_language` with `last_attempt_at` still 12:07 EST — no re-fetch. Set narrowed to `(complete, no_matching_language)` on both CASEs (counsel re-confirmed 9.4/10 after the empirical premiere-requeue regression). Committed `c26a48e`; 43 targeted tests + 10 subtests green. Premiere/caption requeue restored.

- **Status:** PARTIAL — fix implemented + unit-verified; NOT live-verified (no Core restart, no live proof yet).
- **Classification:** product failure / protected-file change (D-054/D-063 gate; counsel obtained before change).
- **Found by:** 2026-11-23 Area-D read-only subagent, RECURRING NO_MATCHING_LANGUAGE RE-SELECTION finding (`work areas/D - youtube (notes).md` §3). Two videos: `blFyqYF1LSI` (@Woodpeckerco) and `F-p5Mlq6pMI` (@ReplyappIopage).
- **Established cause:** `rss.py:619` stamps re-discovered feed entries `transcript_status='pending'`; `repository.py:694` upsert CASE preserved only `complete`, so honest terminal statuses (`no_matching_language` / `unavailable` / `captions_disabled`) were flipped back to `pending` on every full sync → permanent re-fetch → duplicate unresolved error rows (7 rows for 2 IDs). Broke the standing "never retried forever" standard (D-086).
- **Counsel:** Big Pickle 9.4/10 (`ses_df667499...`). Two mandatory refinements applied: (a) extend BOTH parallel CASEs — status AND `transcript_error` — so the diagnostic error is not wiped to NULL; (b) deliberate status set: must-have `no_matching_language`, include `unavailable` + `captions_disabled` (defensible; respects their retry budgets, which full sync bypasses). `no_captions` is retryable but intentionally omitted — minor inconsistency recorded in D notes.
- **Fix / evidence:** `backend/tweet_intelligence/repository.py:694-695` — both CASEs now preserve when `videos.transcript_status IN ('complete','no_matching_language','unavailable','captions_disabled') AND EXCLUDED.transcript_status != 'complete'`; real completion (incoming `complete`) still overwrites status and clears error. Explicit requeue (`youtube_retries.py:97/99`) and language-change reset (`core.py:2798`) use direct `UPDATE ... SET pending`, unaffected by the CASE (verified by read + test). Tests: `tests/unit/test_repository.py::TestUpsertVideoTerminalStatus` — 7 new cases / 2 subtests green (no_matching_language + error preserved; unavailable + captions_disabled preserved; complete overwrites pending; complete overwrites preserved terminal; prior complete still preserved; no_captions not preserved; direct requeue still flips to pending). Full repository suite (`test_repository.py`, `test_repository_text_fidelity.py`, `test_repository_error_concurrency.py`): **22 passed, 8 subtests** via `PYTHONIOENCODING=utf-8 .venv\Scripts\python.exe -m pytest ... -q`.
- **Not yet tried:** Installed/live proof NOTRUN — Core restart pending (main restarts only when no active run); after restart, full-sync x2 and confirm NO_MATCHING_LANGUAGE error-row count does not grow and both videos stay terminal. No commit/push by subagent.
- **Dependencies:** No schema change; no 8-table invariant change. Protected-file gate honored by counsel 9.4 + this row. D-086 (no fallback for genuinely uncaptioned videos) stands unchanged.
- **Related:** D-086 (no fallback), D-022 (immutability / explicit retry paths), D-054/D-063 (protected-file gate).
- **Next action:** Main: restart Core only when no run is active, then live-verify (full sync x2, error count stable, both statuses terminal). Do not claim CLOSED until live proof.

