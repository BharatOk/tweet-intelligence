# X background capture investigation — 2026-10-07

## Requirement

Collection must continue while Brave is covered, minimized, unfocused, or another tab is active. It must not interrupt the user's foreground work. This is a production requirement, superseding the earlier request to keep X partly visible during testing.

## Live evidence

Raw records: `docs/X-LIVE-OCTOBER-OBSERVATIONS.jsonl`, phases `background-focus-diagnostic` and `background-content-extraction`. Interaction used browser-use; production code was unchanged.

| Experiment | Observed result | Scope |
|---|---|---|
| Correct live timeline, covered Brave, no override | hidden, hasFocus=false; 0 animation frames and 3 timer ticks in approximately 3 seconds | Rendering pause measured directly |
| JavaScript overrides of visibilityState, hidden and hasFocus | Page reported visible/focused, but 0 animation frames and 3 timer ticks in approximately 3 seconds | Getter spoof does not solve browser scheduling |
| Native Emulation.setFocusEmulationEnabled | Visible/focused; animation frame counter 1→179 and timer counter 7→37 in approximately 3 seconds | Rendering resumed without foreground activation |
| Installed content script in inactive, covered Brave tab | Scrolled through newly mounted cards; ordered members 2107471444917809292, 2107476199949955312, 2107501666916319233; three bottom checks; source_end_observed=true | Actual extraction handler; per-member canonical verification/storage not exercised |
| Installed content script in fresh inactive tab, Brave minimized | Same three members; scroll advanced approximately 661→1311→2611→3179; newly mounted cards; three bottom checks; source_end_observed=true; viewport 826 | Actual extraction handler under minimization, not 200-item acceptance |
| Disable native emulation | visibility=hidden, hasFocus=false restored | Test overrides removed, task-created tabs closed, Brave restored to maximized |

The record's member_detail_verified=false is intentional: these probes called the installed detail handler, without the worker's member verification or ingestion path. They establish a rendering/extraction candidate, not complete thread or archive acceptance.

## Corrections and test limitations

- Wide-v3's immediate failure came from our visibility guard. It alone did not establish that X cannot load while hidden. The animation-frame comparison now independently establishes paused rendering in the measured covered-window state.
- First diagnostic tab created by browser-use was in another profile/window and absent from the extension's chrome.tabs inventory. Closed it; recreated through the extension in known window 1705395492 with active=false. No browser reconnect needed.
- One initial Runtime.evaluate omitted awaitPromise, so the async tab lookup was not complete. A subsequent awaited lookup exposed the profile mismatch. These are test setup failures, not product failures.
- Reusing the already-scrolled thread for the first minimized probe failed with root not mounted: virtualization had removed the root. Do not count this as a valid minimized-start comparison. The fresh minimized probe starts from the root and succeeds at the same scoped extraction.
- Restore from minimized to maximized requires a normal-state transition first. Initial cleanup rejected the direct transition; corrected it immediately, verified restoration, and closed the owned tab.

## Approved production approach — implementation pending

Use the extension's native chrome.debugger transport only for Emulation.setFocusEmulationEnabled on collection-owned X tabs during an active run. Existing DOM content scripts still perform extraction. No external automation process, remote-debugging port, browser restart, new profile, or global browser flags are needed.

The user explicitly approved this narrow exception to BUILD-PLAN.md's existing prohibition on production CDP/debugger on 2026-10-07. The browser may show its debugging notice; user cancellation/DevTools interference must produce a visible run failure rather than false completeness.

Implementation: attach before navigation/extraction, keep detail tabs inactive, verify positive viewport/render progress, detach on success/failure/Stop, handle unexpected detach, and prevent unrelated-tab attachment. Verify permission failure, cleanup, tab closure, no focus changes, and actual capture/storage. Keep the cap at 220 and overlap bypass for acceptance; restore the bypass before release.

## Gates still open

- Production chrome.debugger integration and permission path: NOTRUN.
- At least 200 unique timeline items in one observed background run: NOTRUN.
- Full member verification, atomic storage, counters and embeddings under background capture: NOTRUN.
- Long/complex threads, Show more, articles, interruption, sleep and recovery: OPEN.
- No focus theft, permission denial, user detach, Stop and cleanup in installed production path: NOTRUN.

## Primary sources

- [Chrome focus emulation documentation](https://developer.chrome.com/docs/devtools/rendering/apply-effects): visibility is reported as visible while focus emulation is active.
- [Chrome extension debugger API](https://developer.chrome.com/docs/extensions/reference/api/debugger): debugger permission, Emulation domain and attachment/detachment contracts.
- [Chromium implementation](https://chromium.googlesource.com/chromium/src/+/main/content/browser/devtools/protocol/emulation_handler.cc): native focus emulation also acquires a WebContents capture handle with stay_hidden=false. This explains why the native mechanism can affect rendering whereas JavaScript getters cannot.

## Installed integration update

Commit d3d48fe implements the approved scope;42 focused tests and full build pass. Extension Reload verified native permission/API. Two actual worker runs failed promptly on unexpected native detach; second records both X sessions receiving canceled_by_user within3ms. The warning-destruction cause is under investigation, with user manual-dismissal question pending. Simple direct CDP attachment, app-session turnover and minimization were tested individually without triggering detach. Production background collection is not verified;200gate remains open. All probe/observer callbacks finished.


### Confirmed native cancellation cause — October 7

The user confirmed manually dismissing the debugging notice. This resolves the pending cause question for the observed simultaneous canceled_by_user detach events in run_20261007_044751_262b8f. Dismissing this notice cancels the extension debugger sessions, rather than merely hiding the notice. The installed worker promptly failed the run and cleaned its owned detail tab; no data/200-item success was claimed. No source change, browser reconnect or Core restart is required for this event. Do not suppress the notice or automatically reattach after cancellation. Next: leave the notice open and reuse the existing bounded browser-use observer for one X-only cap220 background run, with overlap bypass still active. Full background storage/200-item acceptance remains OPEN.


### OF-045 — Premature timeline exhaustion after four seen-card viewports

Observed run_20261007_045509_27fdde completed after24 unique timelineitems while minimized/unfocused; no native detach events. Last live DOM y25956.666+viewport826 <scrollHeight32090,11 mountedcards. This is not a source-end proof. Source executeTimelineScrape stops after four iterations containing only already-seen cards, without requiring bottom position or source-loading settlement. Long cards/virtualization can therefore end traversal before all timeline content is reached. Current hypothesis is this exact stopping branch; confirm with controlled long-card fixture before repair. Next smallest fix: continue scrolling seen cards until actual settled source bottom, report exhausted traversal budget as failure rather than complete. No200PASS. Core terminal/readback and every~2sec DOM sample persisted in JSONL background-production-v6. Quotedvideo post2107137264488722717 now complete664rawcharacters/detail_checked_at00:56:34.212 EDT;384dim finitevector norm1.0000000228. Run committed34records=25new/9updates (verify terminal Core counts below); counts.saved callback25 is newrecords, not totalprocessed.


V7 terminalFAIL at~26minutes:119 unique timelineitems;153committedrecords=85new+68updates, receipt accepted/saved/updated sums reconcile. Native detacheventszero. Timeline y64800+viewport769 <height70186; no sourceend/200PASS. Source haltedon queuedbatch10records while earlierpartialthreadremained firsterror; Corehistory queued_at_finish10,failed1 and MANUAL_RUN_FAILED(partialthread), hiding queuecause. Thisis OF-040 recurrence +OF-003 lossoflatererror. Need exactoutbox last_error/IDs and whether Core latercommittedthose10; inspectHTTP andIDB, neverliveDB. Do notrestarthealthyCore. Immediate actions: repairlatebottomsettlement, visibleper-itemfailures, underlyingingestiontimeout andqueuederrorreporting; fresh≥200 retest afterward. Cleanup browserAPIread pendingunifiedsession76451; no new browsercalluntilreturns. No activeXrun according to terminalsnapshot.


## October 7 fresh minimized-window diagnosis (OF-047)
Primary collection paused after failed entry; no third collection retry.

### Raw facts / exact actions
1. Actual installed b53a40b RUN_NOW(source=x), cap220/checkpoint bypass, source notifications in fresh minimized Brave window1705396376: `X_COLLECTION_FAILED: Posts heading missing or timeline not reached. Refusing Home fallback.` Run run_20261007_085628_73ad77 saved0/failed0/processed0; error visible in Diagnostics. Observer phase background-production-v8.
2. Extension-native `chrome.debugger.attach({tabId:1705396768},'1.3')`, then `Emulation.setFocusEmulationEnabled({enabled:true})`; eight samples2sec apart: `visibility=visible, focus=true, innerHeight=0, notificationCells=0`.
3. Same attach/focus plus `Emulation.setDeviceMetricsOverride({width:834,height:620,deviceScaleFactor:0,mobile:false})`; six samples2sec apart: `visibility=visible, focus=true, innerHeight=620, cells=0`. Both overrides cleared and native debugger detached in finally. The viewport-only repair did NOT restore cards.
Expected: notification cards mount without restoring/focusing Brave. Actual: empty virtualized notifications container (min-height2400), signed-in own-profile link/online=true but no cards. No login wall shown; authentication expiry not categorically ruled out.

### Self-audit
Current browser-use skill reread; supported cdp/session_id calls via installed CLI, no alternative browser driver. Official protocol command/required params confirmed from https://raw.githubusercontent.com/ChromeDevTools/devtools-protocol/master/json/browser_protocol.json. No command syntax deviation established. Previous assumption native focus alone works for every minimized lifecycle is disproven for this state. User did not provide a current manual-method claim for this failure.

### Differential comparison with actual working reference
| Variable | Failing current | Working v6/v7 earlier |
|---|---|---|
| Input | Notifications to followed timeline | Same flow/source x/cap220 |
| Context | Fresh Brave window1705396376 | Earlier window1705395492 |
| Sequence | Fresh minimized navigation | Previously rendered window then minimized |
| Parameters | Nativefocus enabled | Same nativefocus enabled |
| Execution | Actual extension worker | Actual extension worker |
| Process lifecycle | New targets after reconnect | Original targets |
| OS/window | Minimized, viewport0 | Minimized, viewport826/769 |
| Auth/session | Ownprofile OverTimeBharat, no wall; validity candidate | Captured canonical posts |

### Hidden variables and falsifiable hypotheses
| Variable | Status and evidence |
|---|---|
| Process/window lifecycle | CANDIDATE: fresh window vs previously rendered |
| OS/compositor | CANDIDATE: viewport0; metrics alone did not mount cells |
| Environment | CANDIDATE: no evidence of relevant config changes; original source targets replaced |
| Authentication | CANDIDATE: profilehref exists but no cards; no wall is insufficient proof |
| Network | CANDIDATE: online=true only; earlier network_unavailable emergency cached at08:40Z |
| Resources | CANDIDATE: Core healthy; browser rendering resources not measured |
| Versions | CANDIDATE: same native implementation; Brave build difference not measured |
| Permissions | Native attach/focus command success RULES OUT missing debugger permission for these probes |
| Data specificity | Correct notifications/source profile confirmed; existence of new-post card still CANDIDATE |

Highest-confidence test: if initial minimized compositor state blocks virtualization, restoring the same window with focused:false (keeping same page/nativefocus), then returning to minimized, should mount cards; before/after animation-frame count and viewport distinguish this from timeout guessing. Network/auth remain alternatives if restoration fails. This is one reversible diagnostic test, not a production change. Do not implement a further override or new window architecture without confirming the cause.


### Minimal diagnostic results and production proposal
- Viewport override: dimensions changed0→620 but no cards; rejected as a sufficient fix. Official set/clear command definitions checked in ChromeDevTools/devtools-protocol browser_protocol.json.
- Restoring window focusedfalse while X remainedinactive: RAF0/cards0, window returnedminimized. Original minimized-lifecycle-only hypothesis is insufficient.
- Selecting X in minimizedwindow: RAF0→22→28, cardsstill0; prioractive tab restored. Active-tab-only hypothesis is insufficient.
- Fresh task-owned unfocused normal popup: readycomplete, nativefocusvisible, viewport820x627, authentic notificationcard and15cells bythird2sec sample; originalwindow remainedminimized. Task-created window1705396769/tab1705396770 closed in finally/nativefocusdetached.
This establishes a working reference for a dedicated renderingwindow, not exact Chromiuminternals. Proposed collectionwindow staysnormal/unfocused and owns its timeline/detailtabs; closewholewindowoncompletion/Stop/failure. It would be visible behind the user's foreground app and must not be minimized. Await userapprovalbeforeproductionimplementation, as requested by diagnosing-repeated-errors Phase6. Full200-item gate remainsOPEN.
