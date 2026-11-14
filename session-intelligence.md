# Tweet Intelligence — Session Intelligence

Active Codex record; PROJECT_NOTES.md owns setup/plan.

## 1. Standing Directives/Standards

- D-001 [session-log] Before resuming after compaction, use conversation-to-project-claude incrementally on only the segment since the prior compaction; merge scoped directives and changed current outcomes/paths, verify prompt coverage, exclude AGENTS, never regenerate/create brief, then read PROJECT_NOTES.
- D-002 [cancellation] Leave wording unchanged for Codex's deliberate Stop; do not re-investigate that known action as unexplained user cancellation.
- D-003 [project] Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] Maintain this sole file in the project root with GitHub diff history; never mirror it. Keep≤25,000characters; supersede state, one home per fact, retain unresolved specifics/reasons.
- D-005 [authority] Apply later user decisions, amend conflicting plans, distinguish attached instructions from requests, and verify pasted model feedback independently.
- D-006 [approach] Serve user goals; avoid mechanism fixation/overcomplication; audit your approach/evidence adversarially; avoid speculative/repeated diagnosis.
- D-007 [scope] Exempt the current transformation from surgical-only limits; restructure/rewrite as justified by user goals while preserving every useful behavior and unrelated work/data; clean your own orphans.
- D-008 [evidence] Inventory/live-test every popup/app control and plausible cascade; require written PASS evidence beyond builds/fixtures/flags/counts.
- D-009 [failures] Apply ObservedFailures.md exact Mandatory update protocol: search root cause first, edit named fields in place, retire only fully verified fixes to index, merge IDs without detail, preserve NOTRUN/BLOCKED and re-evaluate repaired areas.
- D-010 [notes] Keep PROJECT_NOTES.md lean/current; move topic detail, replace stale lines, and read it plus this record after compaction.
- D-011 [reading] Read requested files in main via Get-Content -LiteralPath "path" -Raw; finish truncation without delegation/summaries.
- D-012 [git] Commit/push each intended change through Git CLI, stage named files and preserve unrelated dirty work and shallow history.
- D-013 [execution] Do not revive mandatory delegation/main-work prohibitions; execute appropriately and delegate requested side tasks.
- D-014 [browser] Use documented browser-use in the existing signed-in browser; preserve tabs/profiles, avoid native/IAB substitutes or fixed-profile barriers.
- D-015 [reconnect] Drop stale browser-use connections and connect fresh before diagnosis; preserve tabs, avoid repeat watcher questions, start a needed permitted watcher BEFORE connecting.
- D-016 [deployment] Match contexts/executing code; pin owned tabs/window, revalidate IDs, await commands before dependent work.
- D-017 [windows] Use owned background X tabs in the existing window; no new/user-window closure or focus/state changes; support minimized/inactive use.
- D-018 [debugger] Scope debugger to owned X focus/viewport; detach on terminal/Stop/failure, respect notice cancel, clear only on ACKed explicit Resume.
- D-019 [observation] Observe source/pipeline every couple seconds; hold/fix first missed expansion/thread/article/stall without user supervision.
- D-020 [volume] Preserve200+observed committed roots across continuation; exclude descendants/updates, never replay verified prefixes for narrow fixes.
- D-021 [observer] On observation loss, actually Pause/verify, retain item/tabs/counts/deadlines and Resume SAME run after recovery; expiry is not termination.
- D-022 [history] Keep terminal failed rows immutable; use explicit linked retry with committed cursor if a successor is necessary.
- D-023 [stream] Use one browser stream; read files/HTTP during observation, Pause before separate inspection, then Resume same run.
- D-024 [saved-stop] Temporarily bypass only necessary tests; preserve complete checkpoints and restore/verify production stopping/configured cap afterward.
- D-025 [X-source] Reveal full long posts/direct/quoted articles/authored threads; verify end/parent/quote identity, reject incomplete previews.
- D-026 [DOM] Use visible expansion text/correct scope, tolerate replaced/virtualized DOM; Show this thread belongs on timeline cards, not direct status pages.
- D-027 [network] Pause online budgets/retain state/recover brief/repeated/long outages; responsive Stop, no end/logout from outage/bootstrap.
- D-028 [database] Keep Core sole DuckDB owner; inspect HTTP/test temp DBs, prove restart identity, never infer lock from wrapped I/O error.
- D-029 [YouTube] Use API worker/no acquisition tabs; honor policies, persist channels, full parents/cues/chunks/vectors and valid staging until ACK.
- D-030 [source-links] Allow intentional source/timestamp tabs; close owned tests, never re-investigate confirmed personal YouTube browsing as an app fault.
- D-031 [embeddings] Verify parents/spans/pinned model/cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- D-032 [startup] Deliver reliable unattended Core/startup/extension Start; avoid repetitive status reports/attention; never restart a healthy owner.
- D-033 [attribution] Respect confirmed human Wi-Fi/minimization/notice/restoration actions unless new evidence proves an app fault.
- D-034 [iteration] Use focused tests/content builds, full worker/UI/release builds and installed proof; never reload an active run for convenience.
- D-035 [continuation] Separate unfinished features/gates, preserve all requirements, continue autonomously and avoid repeat approvals.
- D-036 [considerations] Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts, and mark ✓ only on verified completion.
- D-037 [reassessment] Pause live testing; reassess all subsystems from user goals, challenge assumptions, classify rewrite/transformation/minimal edits; complete justified changes before live acceptance.
- D-038 [preservation] Before EVERY code change preserve every useful behavior, however small; thinking from scratch is not blanket rewriting. Improve experience where it serves user goals.

- D-039 [transformation-acceptance] After completing transformation, reproduce EACH open ObservedFailures entry against installed behavior; judge transformation quality by whether the vast majority of those failures are gone and the ledger is radically decreased; repair survivors and retire only evidenced resolutions under its protocol, never omit/erase untested failures to meet that standard.
- D-040 [compaction-ack] At every `<conversation-checkpoint>` block visible in context: acknowledge at most ONCE per checkpoint block (e.g., "Acknowledged once: `<conversation-checkpoint>` visible"), then continue the work silently; never re-announce after that segment is honored. If the identifier is absent, stop and tell the user how to fix it. The OpenCode global instructions file (C:\Users\mohit\.config\opencode\AGENTS.md) carries the matching rule (added 2026-11-12 at user request) and is followed.
- D-041 [user-mandate-20261112] User delegated full end-to-end responsibility: work and complete the whole project without stopping for routine decisions; creative liberty granted in pursuit of all user goals. Little Bird app (Littlebird.exe, continuous screen-context capture ~every 2s; drive via Windows MCP/windows-harness): ask it whenever there is ANY question about past context or any low confidence about what was done/before; use it freely for past-context reconstruction. Stop and ask the USER only when something requires them (explicit stop-and-ask gate) or before major irreversible actions.
- D-042 [disk-20261112] When disk space is needed, first clear only verified reclaimable caches with no data loss (e.g., ~/.cache tool runtimes, pip/npm caches, browser Cache/Code Cache, temp dirs) instead of asking the user to find deletions; then proceed without stopping.
- D-043 [continuity-20261112] Never idle or stop while waiting on a long-running process; set timer/self-wakeup mechanisms to monitor progress and keep productive work (fixes, ledger, reproduction batches) going in parallel. Act in the user's best interest; keep brainstorming and setting things right; use the session and Little Bird rather than stopping.

## 2. Session Overview

Section7 owns current state.

## 3. Problem Landscape

U=user,C=Codex,B=both. Mechanisms prove tested scope only; breadth: Section7.

### X source/identity

| Specific failure | Resolution / mechanism | Origin |
|---|---|---|
| Same-tab BFCache/pagehide closed response port | Mounted timeline plus reusable owned detail tab. | C |
| Bootstrap/child loading misread as account failure | Main-document readiness and mounted identity preflight. | C |
| Reload singleton omitted receiver/listener | Idempotent refresh for verified missing receiver. | C |
| Worker sender had no tab URL; prefix-ID collision | Canonical payload binding/exact status identity. | C |
| Show more replaced DOM or grew while control remained | Stable own text, identity and authored-control disappearance. | B |
| Virtualization lost ordered thread members | Retain ordered candidates and verify canonically. | B |
| Third-party replies/late Discover more polluted thread | Remove proven recommendations; authored end excludes viral replies. | C |
| Temporary stability became false completeness | Explicit partial coverage until authored end. | B |
| Tall article exhausted thread scrolling budget | Step beyond mounted body to authored continuation. | C |
| Quote-only parent copied quote text/same-author metadata | Separate own parent from quoted descendants. | C |
| Direct/quoted intent lost across handoffs | Carry identity/intent through detail/member verification. | B |
| Dean→Khushi→Claude nested thread required false intermediate thread | Verify actual nested identity without that invented requirement. | C |
| Direct/quoted article previews without anchors/tweetText skipped | Open semantic preview, verify body/blocks/end/binding. | U |
| Article settlement waited for page/reply bottom | Settle authored body/end instead. | C |
| Code/image/GIF widgets replaced authored text | Code/author spans and semantic image/video descriptions. | C |

### X lifecycle/delivery

| Specific failure | Resolution / mechanism | Origin |
|---|---|---|
| Driverless/manual-labelled scheduled rows | Source due/trigger dispatch and active coordination; old unexplained origin unproven. | B |
| All-source Run now omitted YouTube | Explicit separate-source jobs/errors/cooldown. | B |
| Blank progress before delivery | Run-bound local stage/current-post snapshot; native View progress shows activity before counts. Exceptions open. | U |
| Records/updates inflated root counts | Separate roots/examined/processed/new/updated/archive. | B |
| Pause only changed Core or revived terminal rows | Worker/content ACK, retained deadlines/tabs, explicit Resume. | B |
| Observer cancellation repeated prefixes | Actual Pause/same-run resume; confirmed closed-target tolerance. | B |
| Refresh lost anchor/scroll | Durable seen-ID dedup; unseen/reordered cards remain eligible. | B |
| Partial bundle advanced complete checkpoints | Complete-only cursor plus atomic root/descendant receipt. | C |
| Queue called saved; replay recounted | Persist ACK before outbox delete; idempotency/manual permanent rejection. | B |
| Resume retained native cancellation marker | Clear only on acknowledged explicit Resume. | C |
| JS visibility did not render/new tab viewport zero | Native focus with virtual viewport. | B |
| Extra windows/orphans | Current-window tabs; durable owned locators. | U |
| Wrong-profile/stale reload | Context match and executing bytes, not resource fetch. | C |

**OF-127 — Interruption (C), partial:** click/unchanged target≠termination proof. Mounted-preflight passed; debugger-instrumented after-ACK failed without native cause. No-worker-debugger recovery changed thread/target and retained same-run ACK. Other boundaries/root cause open.

**OF-129 — Rendering, PARTIAL (C):** old content remained active during recovery detach. Stop its coordinator first; regression and actual background restart/second commit/cleanup pass. Minimized before-first-ACK passes; later boundaries remain NOTRUN; no network/cancel attribution.

### Core/storage/configuration

- “Offline” causes: exit/startup/access denial/contention/log stall; health≠storage readiness (B).
- pythonw missing streams broke Uvicorn → hidden python/explicit logs (C).
- Battery/runtime limit/crash restart/installer/child-exit faults → managed task/child recovery (C).
- Redirected stdout blocked flush → direct log-file handles (C).
- Missing host → approved per-user Chromium registration/installer; migrated cold Start open (B).
- Migrated ID/trust split → manifest pin/sole origin preserve IndexedDB (C).
- Blocking HTTP/MCP storage/channel/export → threads, verified-cache status/busy receipts (C).
- Nested vector write stall → equivalent JSON cast; ingestion deadline separate from health (C).
- Handle/cap/Shorts/live/language/schedule alias split → synced validation/independent times (B).
- Transient read erased settings → quarantine corruption/preserve preferences (C).

### YouTube

- Cap/Add/dropped channels/driverless or skipped Retry → saved settings/tracked durable work (B).
- RSS/404 invented date/omitted feed/foreign channel → proven identity/date/classification/bounded redirects (C).
- IP/transport block → queue/cooldown; wrong language unavailable, no translation/endless retry (C).
- Blank/rounded/mismatched cues → chosen track/raw cues/parent/hash/end/spans validation (C).
- Stranded restart → staged source/ACK-before-delete (B).
- Valid staging expired → retain until ACK, prune aged failed/corrupt results (C).
- Embedding Stop/disable still committed → commit fences; live phase open (C).
- Premiere → honest unavailability; after-release captions open (C).

### Retrieval/UI/backups/resources

- Library race/envelope/Thread404/empty members → latest-request/stored-thread guards (B).
- Aliases/post-ranking filters → originals/ambiguity, draft criteria/pre-ranking author/date/status (C).
- Empty-parent placeholders → retain parent/remove vectors; encoder outage → labelled keyword fallback/model retry (C).
- English score/Hindi parent → video/language/generated identity/exact-track selection (C).
- Tweet/thread duplicates/unread media/truncated parent/null-days → dedup/full delivery/paging (C).
- Missing onboarding → Core/account/channels/schedule/write-read-rollback/Finish; fresh/denial open (C).
- Focus/labels/popup geometry/dialog rejection/export/error/status → scoped accessibility, full states open (C).
- Backup replaced connection/cursors/waited for YouTube → independent snapshots; live exceptions open (C).
- Package/RAM → equivalent ONNX/bounds/selective projections; whole-family target unmet (C).
- Fragmentation/compaction tie order → preserved rows/stable source-key ranking (C).

## 4. Solutions Archive

Accepted reasoning: Section5; findings/untested scopes: Section7. Closed paths:

- Gemini HTTP-only Start: abandoned; cannot launch absent Core from sandbox.
- Broad-kill/duplicate Core: rejected; uncertain identity/one owner.
- Longer readiness alone: insufficient for logger/process faults.
- Same-tab Back: abandoned after BFCache port loss.
- Empty SPA history state: not a complete mounting explanation; bounded reload remains recovery.
- Stable cards/whole viral reply bottom: rejected as authored-end proof.
- JS visibility spoof: failed to render.
- Temporary collection window: superseded by user; extra windows waste RAM.
- Restore/focus minimized user window: rejected workflow violation.
- Observer restart/exact-anchor requirement: abandoned for prefix replay/missing anchor.
- Single-job-only volume rule: rejected invented restriction.
- Partial-as-complete/placeholder vectors/queued-as-saved: rejected fidelity violations.
- Inbuilt browser: agent-access constraint blocked trial; browser-use resumed.
- Unsafe DB limits/prepacking/checkpoint/model-unload/one-track shortcuts: rejected failures or altered semantics.
- Isolated inference: experimental, not installed proof; excludes wrappers/storage/concurrency.
- App-only conduct investigation: task substitution, rejected by user.
- Append-only history and mandatory orchestration: retired as restrictive/context-bloating.

## 5. Decision Log — Operative Reasoning

**A. Authority/evidence — user, firm.** Conflicting specs misdirect; later words govern. Green builds coexisted with broken Thread/settings/capture, requiring independent runtime proof. Model feedback is hypothesis, not authority. Old-plan/fixture-only release closed (D-005/D-008).

**B. Startup/ownership — collaborative, firm for current architecture.** A sandbox cannot execute a launcher or wake an absent HTTP listener. Task handles logon; fixed-action native host supplies explicit Start. Host discovery, console streams, process lifetime and pipe flush are separate measured layers, not one speculative cause. Core alone owns DuckDB; HTTP/temp inspection avoids a second owner. Wrapped I/O error cannot establish lock. Revisit bridge only if a simpler method meets both startup behaviors (D-028/D-032).

**C. Navigation/fidelity — Codex applying user requirements, firm.** Same-tab navigation destroyed the source document; retain it and reuse owned detail. Canonical identity/author/quote/end checks prevent previews/stable counts from losing real content. Replies/recommendations/media loaders differ from authored text; articles need body/block/parent proof. Removing canonical checks to reduce requests sacrifices completeness (D-025/D-026).

**D. Rendering/windows — user/collaborative, firm in approved scope.** JS visibility produced no frames; native focus did, but new minimized pages also need viewport dimensions. Temporary collection windows were later superseded for memory/workflow reasons. Current-window tabs must preserve user state. Notice dismissal is cancellation; automatic reattach overrides intent. Explicit Resume clears only after ACK. Positive rendering probes cannot conceal the transition failure (D-017/D-018).

**E. Continuation/delivery — user/collaborative, firm.** Observer cancellation replayed verified work, so Pause must preserve source/deadlines. X can omit an anchor after refresh; durable seen IDs, not recovered scroll position, permit unseen/reordered capture. Root/descendants/receipt commit atomically; partial source cannot advance complete cursor. Persist ACK before outbox deletion, prevent replay recounting, retain permanent rejection, and link successors without old save totals or terminal mutation (D-020–D-024).

**F. Network/availability — user, firm.** Confirmed brief/long Wi-Fi loss invalidates assuming every reload error is scraper failure/logout/end. Exclude offline intervals from budgets and retain/restore work with responsive Stop. Rate/IP block differs from outage and needs cooldown. Unavailability is explicit (D-027/D-029/D-033).

**G. Transcripts — user/collaborative, firm.** Channel metadata is not transcript completion. API worker must retain full parent/raw cues/hash/chosen track/end/spans/vectors. Valid unacknowledged staging may outlive a day; targeted success cannot erase full-channel warnings. Translation cannot replace requested language; track identity must survive ranking. Tabs are intentional source-link actions only (D-029–D-031).

**H. Settings/retrieval/resources — collaborative, firm except measured optimizations.** Alias divergence made UI saves ineffective; sync/independent times/shared timezone/bad-null validation protect intent. Failed reads cannot erase preferences. Filters precede ranking; draft criteria stay separate. Model replacement needs source/vector/span equivalence; RAM cannot change retrieval/concurrency. Runtime/gates: Section7.

**I. Records/conduct — user, firm.** Compaction erased failures, requiring durable instructions/hypotheses. Bloated history/orchestration then degraded work and were retired. Preserve future-relevant facts, reject speculation/task substitution, supersede state (D-001/D-004/D-006/D-009/D-010).

## 6. What Was Understood But Not Said

Prevent user supervision; apply D006/D019/D033.

## 7. Open Loops and Current Continuation

Evidence paths below are in repository `docs`.

### Verified scopes / stopped state

| Scope | Evidence and limitation |
|---|---|
| X volume | X-OBSERVED-ROOT-RECONCILIATION-OCT14.json:204 committed/directly observed roots,0 gaps; deliberate cleanup Stop. No fresh volume replay for each patch. |
| Archive structure | X-CHECKPOINT-PARENT-INTEGRITY-OCT14.json:366 parents/33 root threads,0 model/span/vector/completeness failures; not unseen source-end proof. |
| Long ordinary | X-LONG-SOURCE-READBACK-OCT14.json: installed full raw/clean parents exact; earlier article failure remains historical. |
| GIF article | X-ARTICLE-GIF-DESCRIPTIONS-LIVE-OCT14.json: full structured parent/video descriptions exact; archive unchanged. |
| Quote/article | X-QUOTE-ARTICLE-COMMITTED-OCT14.json: exact parent/quoted article, packet-proven source end. |
| Saved stop | X-PRODUCTION-BOUNDARY-EXACT-OCT14.json:actual overlap2110464519776727491 from prior checkpoints,1examined/0writes/failures; probe removed. |
| Recovery | X-WORKER-NO-DEBUGGER-POSTACK-OCT14.jsonl:205755_7df3e8 thread/target changed, same run/root/receipt/save preserved and completed; not all boundaries. |
| Latest lifecycle | X-EXPLICIT-CANCEL-MARKER-LIVE-OCT14.json: Pause/worker Stop retains hold; explicit ACKed Resume clears marker and succeeds. Terminal YouTube e1d8db must never resume. |
| Deployment/activity | X-MINIMIZED-RECOVERY-OCT15.json: before-first-ACK handoff/cleanup PASS. X-QUOTED-ARTICLE-THREAD-REPAIR-OCT15.json: nested source commit PASS. Identity waits30online seconds; revalidate current target. |
| Configured cap | X-CONFIGURED-CAP-VERIFIED-OCT15.json: cap/atomic commit/cleanup PASS; NUMERIC-SETTINGS-LIVE-OCT15.json: invalid Saves blocked. Original preferences/guards restored; OF034/133 retired. |
| Collector delivery | X-COLLECTOR-UNKNOWN-ACK-VERIFIED-OCT15.json: retained source/lostACK/native Retry/readback/spans/vectors/no recount PASS; OF078 retired, other commit boundaries open. |
| YouTube baseline | @MitchellKeller_ Add scoped; full parent/cues/chunks/vectors and staged restart audited. Policies: PROJECT_NOTES; current outcome: YOUTUBE-PAUSED-RESTART-OCT18.json; source/track gates open. |
| Model/resources |fp32 all-MiniLM-L6-v2 ONNX/equivalent spans/unit384vectors/package<500MiB; DuckDB256MB/2threads/256MBtemp, BLAS2/small batches. RAM150MiB idle/350MiB active whole family unmet; OF-070 owns measurements/rejected probes. |

### Features incomplete or not fully verified

- **X recovery:** OF113/OF111 reply guards PASS; allocation deferred. OF116 failed Resume ACK PASS/real notice open. OF119 orphan cleanup/OF122 replacement Pause live PASS. OF129 later minimized gates open.
- **X fidelity:** OF136 fences/DOM restriction errors PASS; logout/natural restrictions open (X-SOURCE-BLOCKERS-LIVE-OCT15.json).
- **X delivery:** queue recovery/blocked alarm pass; X-COMPLETE-ENVELOPE-REPAIR-OCT15.json owns installed25-record-cap removal/direct+staged31record/temp-crash rollback. Genuine >25-record source and production mid-write remain NOTRUN; archive max18members.
- **YouTube:** API/archive/recovery exists; natural source/track variants, embedding controls/outage and staging-age boundary remain unverified.
- **Startup/backups:** managed/manual paths exist; migrated cold Start and installed unattended/power/daily-failure behavior unverified.
- **UI:** Active/late report pair PASS (X-NETWORK-LATE-REPLY-LIVE-OCT15.json); offline/backup/client gates open.
- **RAM:** whole-family compliance unmet; experiment uninstalled; deferred.

### Tests and gates still to pass

Original23+L01–L20: RELEASE-GATES.md, LIVE-INTERACTION-CHECKS.md, X-CONTENT-ACCEPTANCE.md, PROJECT-ACCEPTANCE-REQUIREMENTS.md; current rows outrank old counts.

- **X:** preterminal interruption cleanup/rendering transition; preflight/member/save/unknownACK; Pause/notice cancel/detach/permission/signout/route/rate/challenge; no-growth/deleted/reordered continuity; broken controls/metadata; oversize/disk/outbox; no postStop writes/social actions.
- **YouTube:** natural304/redirect/feed identity/transport/unavailable/post-premiere, multiple tracks/reset, exact embedding controls/outage, real restart/valid aged staging, cap/Shorts/live/language combinations, no acquisition tabs.
- **Operations:** pinned-origin cold Start/preflight, logon/reboot/sleep/DST/clock/battery/soak, sole-owner occupied-port/power loss, daily concurrent/failing/corrupt/pruned/low-disk backup recovery.
- **UI/retrieval/integration:** all conditional cascades; fresh onboarding/modal/keyboard/screen-reader/clipboard/degraded; cross-kind paraphrase/negative/track/alias/author/date/status; assistant-client/context-conflict/privacy/security/integration.
- **RAM last:** measured ledger, all Core/inference/launcher processes and concurrency, both limits without altered fidelity.

### Immediate sequence

Claude edition integrated and green (1a298ab: research layer, 18-tool MCP wiring, vector_index positional cutoffs; earlier test_topics BinderException resolved — 39 edition + 31 MCP tests OK). X reproduction Batches 1–2 complete (OF-137/OF-067 FIXED, OF-021 PASS, OF-004 observed; paused run resumed; commits 36777e2..a8eaf2e). Disk freed ~9.6 GB of reclaimable caches per D-042 (0.91→10.1 GiB); run run_20261030_011101_66447c resumed via app Resume and advanced 14→106 saved (x_count 1047) then TERMINAL failed: OF-166 detail-tab 40s online dispatch timeout on quoted-thread member 2120268768215511283 (X_CAPTURE_FAILED retryable=true; ledger + commit 8c425cb). OF-137's deferred display preference implemented raw_text-first in LibraryView.tsx (openItem + thread member text; 484 vitest PASS, tsc clean; commit 07483a4). OF-165 root cause fixed in search.py: duplicate-handle exact matches collapse with author_ids set, membership filter applied in all four search branches; regression test added; 19 search/alias unit tests OK; full-suite failures/errors confirmed pre-existing (identical with fix stashed); commit 9d1dc2d — live activation pending sanctioned Core restart. OF-166 recurred live: scheduled run run_20261114_014148_a98972 (07:00 due, fired ~13.7h late at 20:41) failed 20:43:10 after only 6 examined on @coldemailchris quoted post 2121349111941337196 - QUOTED_POST_INCOMPLETE/DETAIL_EXTRACTION_FAILED at stage content_response; article_chars=34494 in BOTH occurrences (text_chars=0, stable_passes=0); single retryable X_CAPTURE_FAILED escalated to SCHEDULED_X_RUN_FAILED and terminated the run (ledger commit 16c5ff2). Natural YouTube sync run_20261113_170749_bbfba8 exercised OF-008 cases live (2x DISCOVERY_PARTIAL, 7x YOUTUBE_CLASSIFICATION_UNKNOWN, CAPTIONS_DISABLED, NO_MATCHING_LANGUAGE; 831 stored). OF-167 diagnosed + code-fixed: /v1/status need_attention/unresolved_error_count now count only unresolved errors attached to the active/latest run per source (the same surface the source cards display), deduplicated; failed error read stays None, never fabricated 0; regression test test_need_attention_counts_current_run_errors_not_history (772 stale rows injected via list_errors; current-run error counts 1); test_status_count_failure 5/5 OK; test_health_responds flake stash-verified pre-existing; commit e4beb40 - live activation pending sanctioned Core restart. OF-168 established: app error-card Retry is a silent no-op for failed scheduled runs - RUN_NOW retry:true looks up only the latest MANUAL run (LATEST_MANUAL_RUNS_STORAGE_KEY, worker.ts L1161-1167), so the failed scheduled run's real checkpoint (5 roots, after=2121331037569425656, owned=true) was never used; three retry runs (run_20261114_014927_dc5b51/020205_9536a2/020217_3ed624) all reported success with saved 0/examined 1/0 roots, and failed members 2121376828665606618 + 2121349111941337196 remain 404 in archive. Same no-op-success signature on scheduled run_20261113_023903_442f57 - verify whether fresh-run examine-1/save-0 is correct dedup or a defect. Browser-use reconnected (infobar confirmed; app tab 7FCA77D3D7970210F9CFD067425D148A); user actively browsing - use js(expr,target_id=)/switch_tab(activate=False), never steal focus. Next: implement OF-168 fix (record the failed X run id in chrome.storage at collectXRun failure; RUN_NOW retry:true reads that failed run's checkpoint regardless of trigger, keeping D-022 linked-retry semantics - new run id, continued_from_run_id, prior roots preserved), worker.test.ts regression, commit+push, ledger entry; then resume reproduction Batches 3-6 (B3 minimized-window gates still need user permission; OF-166 retry meaningful only after OF-168 fix); re-verify OF-165/OF-167 live after the sanctioned Core restart (never restart a healthy Core - defer to maintenance window).

Latest X90f384 succeeded: native popup Retry retained2 roots, added1 exact392char parent without recount (X-POPUP-PARTIAL-CONTINUATION-OCT21.json); app variant also passes. Staged malformed ACK preserves prefix; real ACK advances it. Native popup rejection retains all7 real records byte-exact, valid replay recovers without recount (X-STAGED-ACK-CONTRACT-VERIFIED-OCT21.json); OF162/164 retired. Old a7c3d5 terminal/42ACKs immutable, cursor absent here. Offers101 receiver reaches authored end, not storage proof. Interruption/minimized/network gates remain; preserve204roots.

Retry only explicit retryable STORAGE_BUSY; hold before secondary reads. Native interruption proof excludes worker debugger. Remove test bypasses.

## 8. Shared Language

Root=timeline candidate, not descendants/updates; ACK=durable receipt/checkpoint; outbox=retained IndexedDB delivery; source end=authored boundary; linked Retry=successor/immutable old history; saved stop=complete overlap, not continuation dedup; Core/dist=live owner/build; PASS/PARTIAL/FAIL/NOTRUN=scope; OF/UI/L=failure/control/gate IDs.

## 9. Quality Fingerprint — Observed

Observed failures made scoped evidence, retained nuance and autonomous supervision essential; operative standards remain in Section1 and PROJECT_NOTES.

## 10. Tone and Relationship

User-led; evidence governs.
