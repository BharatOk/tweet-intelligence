# Repeated network outage recovery

User confirms Wi-Fi went out again for ten minutes. This is a known network interruption.

Actual run_77a7e8 stopped at77 distinct roots; >=200 remains NOTPASSED. The trace contains offline/lost-connection+Retry, reconnection with Retry clearing the error, and a second offline interval during document recovery. Evidence: X-ONLINE-RELOAD-FAILURE-OCT10.json and X-CAPTURE-OCT09.jsonl. The initial assistant online-only interpretation was wrong and is withdrawn.

Repair scope: wait through a newly observed outage and retry the same canonical mount operation; an unchanged online failure still propagates. Publish current network state when a new document binds to the run. Do not restart healthy Core or change browser connections.

Validation: existing fixture mocks incorrectly treated the new network notification as a capture batch/callback message (8 failures). Correct only that mock contract; retain all capture/failure assertions. 95 focused checks and full build PASS. Installed60s/repeated outage and offline Stop scoped PASS: X-REPEATED-OUTAGE-RETEST-OCT10.json. This does not prove the natural full-reload overlapping-outage case or the200gate.
