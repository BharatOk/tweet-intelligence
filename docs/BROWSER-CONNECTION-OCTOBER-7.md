# Browser access gate — current state

Status: PASS for X Home and extension Diagnostics page reads; production collection remains unverified.

The user-supplied C:\Scripts\AllowDebugWatcher.ps1 is running hidden under PID15248. Its original top-level exact-name filter `remote debugging` missed the actual nested Brave consent pane `Allow remote debugging?`. UIAutomation found that pane with its descendant Allow button. The surgical fix matches the exact consent title among descendants, retaining the browser-process check and InvokePattern. Original script preserved in the session outputs/AllowDebugWatcher.before.ps1.

The watcher was running before reconnection. Five old browser_harness.daemon processes were stopped (11588,12632,8816,22356,18676); the next connection created only PID19128. The consent prompt disappeared while the watcher ran, without asking the user to click. Explicitly selecting existing X Home then returned URL https://x.com/home and viewport976x707. Extension Diagnostics also returned its correct extension ID jfifbdkieikenoclifikagoibdekehpf and manifest permissions. Earlier default page_info selected LinkedIn and timed out; this does not establish the cause of every historical timeout.

Focused X continuation: docs/X-SECONDARY-DETAIL-V11.json records the previous failing post2107478707522941133 mounting in the owned normal window's secondary tab and successful installed EXTRACT_X_DETAIL response, with correct ID/full root text and owned-window cleanup. Blank-page cause remains unknown (ObservedFailures.md OF025). No200-item acceptance claim.

Next: observe actual X collection, stop immediately at first capture/expansion/stall failure, retain DOM and pipeline evidence. Never collect while observation is unavailable.
