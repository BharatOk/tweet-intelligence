# Observer recovery diagnosis — October 10

## Outcome and scope
Tool-only defects in our observer: stale targets were retried by error wording, and its no-progress watchdog counted an externally acknowledged collector pause. The journal proves our observer sent CANCEL_RUN after45seconds while the collector was held. Original run run_20261010_171829_a5b0b6 is interrupted/user_cancelled,378 records; it must remain terminal. User requested checkpoint continuation, not replay.187 committed roots/anchor2106596937667375510 are retained. Root187 has exact storage verification following an observation gap; it is not claimed continuously observed.

## Four literal occurrences and actions
Each action used the pinned app Runtime.evaluate / chrome.scripting.executeScript, MAIN world, tab1705404283, full observer DOM, awaitPromise/returnByValue=true,10s response timeout. First failure held the collector with PAUSE_RUN; subsequent identical reads ran every2seconds while held. Expected: current owned-page DOM. Actual: identical exception on the stale detail reference.

Occurrence1:
```text
{'exceptionId': 1, 'text': 'Uncaught (in promise) Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'lineNumber': 0, 'columnNumber': 0, 'exception': {'type': 'object', 'subtype': 'error', 'className': 'Error', 'description': 'Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'objectId': '7418302122777219738.1.1'}}
```

Occurrence2:
```text
{'exceptionId': 2, 'text': 'Uncaught (in promise) Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'lineNumber': 0, 'columnNumber': 0, 'exception': {'type': 'object', 'subtype': 'error', 'className': 'Error', 'description': 'Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'objectId': '7418302122777219738.1.2'}}
```

Occurrence3:
```text
{'exceptionId': 3, 'text': 'Uncaught (in promise) Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'lineNumber': 0, 'columnNumber': 0, 'exception': {'type': 'object', 'subtype': 'error', 'className': 'Error', 'description': 'Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'objectId': '7418302122777219738.1.3'}}
```

Occurrence4:
```text
{'exceptionId': 4, 'text': 'Uncaught (in promise) Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'lineNumber': 0, 'columnNumber': 0, 'exception': {'type': 'object', 'subtype': 'error', 'className': 'Error', 'description': 'Error: Cannot access contents of the page. Extension manifest must request permission to access the respective host.', 'objectId': '7418302122777219738.1.4'}}
```

## Self-audit and differential
Browser-use skill allows raw CDP and targeted DOM inspection. Pinned session and timeout are documented; our defect was target lifecycle handling and unbounded retry, not undocumented CLI usage. Working reference: native scripting on current X Home returned URL https://x.com/home,6 cards,online=true. Atomic inventory confirms old target E5F55F871612D014522C24428C1ABEFB absent. Granted x.com host access remains present.

| Variable | Failing reference | Working reference |
|---|---|---|
| Command/flags | native scripting, MAIN,10s | same |
| Browser/profile/auth | signed-in Brave Profile5 | same |
| Target lifecycle | old detail target absent | Home target exists |
| Sequence/timing | repeatedly retained old identity | fresh inventory/read |
| OS/environment/version | same process environment | same |
| Permissions | x.com granted | x.com read succeeds |

Verified: old target absent/current page accessible; manual collector pause was acknowledged. Unverified: why that detail target disappeared; no network, OS, or permission cause is asserted. Prediction: if identity lifecycle is responsible, inventory will lack the old target and a current x.com tab read will succeed. Both observed. No broader internals/source investigation needed because a concrete differential is established.

## Surgical fix and verification
Every failed page read now checks actual target absence regardless of error wording. The held retry loop rechecks disappearance and stops after4 failed reads. Core paused rows reset the observer progress clock; faults/deadlines reach acknowledged PAUSE rather than CANCEL. Terminal detection checks actual Core status. Existing events are preserved when binding a replacement observer. Python compile PASS. Actual current-page read PASS; full recovery live proof remains pending. Existing production resume code/build/87tests remain retained; no new extension reload is needed for observer-only edits.

## Recovery
Use existing Core create/pause API and installed RESUME_RUN checkpoint path for a fresh continuation record. Preserve the terminal parent and archive; no DuckDB direct access, fake status rewrite, or RUN_NOW prefix replay. Combined traversal count and single-Core-run gate are distinct. Continuation checkpoint: X-CONTINUATION-CHECKPOINT-OCT10.json.

## Installed recovery progress
The new error propagation exposed retryable STORAGE_BUSY rather than a checkpoint defect. Worker waits at most8s for that specific lookup;41 worker tests and full build PASS. Initial continuation2ea8ad stored0records and was cancelled by our exception fallback after a rejected request; rejected initial requests now skip that fallback. Reload navigation was initially attempted before extension readiness; verified enabled/ready runtime before startup. Current continuation run_20261010_194805_e10a46 entered notifications→timeline and seeks the187-root anchor under2s observation. No verified-prefix extraction so far; full continuation pending.

## Final installed result
Smooth350ms seek failed at66069px before prior101282px checkpoint. An animation-reset regression failed before instant seeking, passed after;49content tests PASS. Installed instant seek found the anchor; run78798f added33 roots without re-extracting187, ended naturally at220 retained roots,Core success/0errors,full cleanup. Two delivered threads' ordered members match exact stored hashes. One prior root187 retains an observation gap; no single-row220 claim. Restored production saved stopping:93tests/full build PASS; first fresh observer had an unbound run_id startup error (guarded), focused retest0fbefe success/1examined/0detail/0batch/cleanup. See X-CONTINUATION-RESULT-OCT10.json and X-SAVED-CHECKPOINT-STOP-OCT10.json.
