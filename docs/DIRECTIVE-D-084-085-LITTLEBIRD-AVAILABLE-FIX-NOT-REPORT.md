# D-084 / D-085 / D-086 / D-087 — corrective directives (2026-11-20, direct user messages)

Owner: this file (root docs carry compact pointers only — both at their 55K/25K caps).

## D-084 [littlebird-always-available] (global, permanent, corrective)

Verbatim: *"Littlebird Access Never went down, you always had it. I've told you this ten times. Never give up on something until hundred percent sure, and I shouldn't have to tell you this I see my LittleBird app right now, and i always have ussage, use it. You can have the ability to use Littlebird just as I originally intended. Don't let this be the blocker. Advanced the project."*

- **Rule:** Littlebird access has NEVER gone down — it is always available. NEVER treat Littlebird as unreachable/blocked, and NEVER let it be the reason work stops. Use it whenever it serves the project (D-041/D-044/D-052/D-063). If a belief that she is unavailable arises, it is wrong by default — verify, do not assume.
- **Rule:** Never give up on anything until 100% sure. Do not stop short of certainty on a problem because it looks hard, ambiguous, or gated.
- Restates and sharpens D-041/D-043/D-044/D-052/D-078/D-080 with an explicit correction: the "trial expired / UPGRADE prompt = unreachable" belief that had been used to justify pausing protected-file work was FALSE. She is reachable via the proven Windows Harness foreground paste path (D-057; scripts `lb_ask*.py`); the "Upgrade" button is a promo, not an expired trial. Littlebird is the permanent brainstorm advisor and sole endorser for the D-063 protected MCP/retrieval/manifest set.
- **Firm, global, no re-ask.** Bharat said he has stated this ten times — re-raising "Littlebird unavailable" as a blocker is a compliance failure.

## D-085 [fix-dont-report] (global, permanent, corrective)

Verbatim: *"you said there are two failed videos, but you're not doing anything about them. That's like I'll remind you again: the project is your full responsibility. If something fails or is viewed, it's your job to fix it, not report it. So, for the two failed videos, see why it happened, never happened, and so it never happens again. And this, doesn't just apply to videos, it applies to every part of the project. I should never have to tell you any kind of those things."*

- **Rule:** When something fails or is observed ('viewed'), the job is to FIX it — not to report it and move on. Reporting a failure without owning the fix is not acceptable.
- **Rule:** For every failure: find why it happened, why it had never happened before ('never happened'), and permanently prevent recurrence ('so it never happens again'). Root-cause + permanent class fix, echoing D-083.
- **Scope:** every part of the project, not just YouTube. He should never have to remind the agent of this.
- **Firm, global, no re-ask.** Reinforces D-062 (sole ownership), D-079/D-080 (test everything / no blockers), D-083 (root-cause every anomaly).

## D-086 [captions-disabled-fallback-deep-research] (CLOSED 2026-11-20 by direct user decision — NO fallback)

**FINAL USER DECISION (2026-11-20, verbatim): "for videos that genuinely fail because YouTube had no generated captions for them, for those videos I do not want you to find or implement a fallback method."** This overrides the original task below: there is NO captions-disabled fallback to build or research. Videos with genuinely no generated captions stay honestly uncaptioned (reported unavailable, never fabricated as ready, never retried forever). The Littlebird ASR research (`LB_CLIP_p2reply.txt`) is retained only as historical record — NOT to be implemented. The original task text is kept below only as history; do not act on it.

Original task (superseded — kept as history only):

Verbatim: *"you said that for seven videos the captions were disabled. In a separate message, aside from what you're doing with Littlebird, in a separate message to Littlebird, I want you to give Littlebird context and ask it to deep research to find the absolute best path for this project to use as a fallback whenever a video's captions are disabled so transcript can be fetched and stored in the database. I want any zero failures, no hidden failures or gaps on any part of the project. Whatever solution Leverbird gives you, test it and see if it fully permanently works and best for the project, before declaring it complete"*

- **Rule (durable):** zero failures, no hidden failures or gaps on ANY part of the project — an observed gap must be closed, not just recorded.
- **Rule (durable):** whatever solution Littlebird gives, TEST it and verify it fully, permanently works and is best for the project BEFORE declaring complete — evidence over assumption (D-079/D-082).
- **Task (one-time, current state):** send Littlebird a SEPARATE message (separate from the D-063 brainstorm message), giving full context, asking her to deep-research the absolute best fallback path for this project whenever a video's captions are disabled, so the transcript can still be fetched and stored in the database. Aim: zero caption-disabled failures. Then test her recommended solution end-to-end before closing.
- Detail/evidence of the outcome lives in `work areas\D - youtube (notes).md`.

## D-087 [littlebird-via-vision-subagent] (global, permanent, 2026-11-20, direct user clarification)

Verbatim: *"Whenever using Littlebird, delegate the Letterbird task to a hy4 flash sub agent because it has vision capabilities. give the subagent the exact prompt to send little bird and ask it to send back littlebird's full reply start to finish"*

- **Rule:** whenever a Littlebird exchange is needed, DELEGATE it to a `hy4 flash` sub-agent (vision-capable), not to the main agent (which cannot read screenshots). Give the sub-agent the EXACT prompt to send to Littlebird, and instruct it to send back Littlebird's FULL reply, start to finish.
- **Reason:** hy4 flash can see the screen/screenshot, so it can verify the message landed and read the entire reply directly, avoiding the main agent's text-only/UIA limitations that caused repeated failed sends and incomplete verification.
- The exact prompt text is authored by the main agent (Bharat's/technical context), passed verbatim to the sub-agent. The sub-agent owns only the GUI interaction + full-reply capture.
- **Firm, global, no re-ask.** Companion to D-084 (Littlebird is available); supersedes main-agent attempts to drive Littlebird directly.

### D-087 operational companion — Littlebird GUI technique (durable technical record)

Passed verbatim to the hy4-flash vision subagent so it can own the GUI interaction. Root causes found the hard way 2026-11-20; do not re-derive:
- **Chromium contenteditable swallows `win.type`** (SendInput keystrokes) — typing never lands. `win.paste` (sets clipboard + one Ctrl+V) WORKS. Use `win.paste` for all message text.
- **Background delivery is refused by `Chrome_WidgetWin_1`** for both `mouse_click` ("target is occluded … raising it is forbidden") and `text_input` ("input stack silently drops text_input posted in the background"). Must use `delivery="foreground"`.
- **The T3 Code window sits higher in z-order and steals foreground** on composer click (foreground flipped to pid 10800), so paste landed in the wrong window. FIX: before EVERY input call, raise Littlebird to top of z-order and foreground it via ctypes `u.SetWindowPos(66598, 0,0,0,0, 0x2|0x1|0x40); u.SetForegroundWindow(66598)`. After the raise, the composer point resolves to Littlebird (`WindowFromPoint` root == 66598) and focus stays (`foreground_after: 66598`).
- **Composer has no Edit/ValuePattern control** — it is a `cursor-text` GroupControl (frame≈x528 y824 w1045 h147); UIA `set_value` and name-based paste verification fail. VERIFY paste via clipboard readback: `front(); win.key("ctrl+a"); front(); win.key("ctrl+c"); Get-Clipboard -Raw` — confirm a distinctive phrase from the message is present; only then press Enter (collapse the Ctrl+A selection with `win.key("right")` first).
- **Capture the full reply:** hy4-flash reads screenshots via `win.see("Littlebird")` (returns a PNG path) AND UIA text nodes (`win.ax.query(app="Littlebird", control_type="Text", limit=3000, max_nodes=22000)`, main thread area x>500 sorted by frame y); scroll the whole reply to get it start to finish.
- **No CDP/remote-debugging port** on Littlebird (pid 5300) — no true-background DOM injection route.
- Model ID for the vision subagent: `opencode/hy4-flash-free`. Exact prompt files: `C:\Users\mohit\.windows-harness\scripts\LB_PROMPT_1_D063.txt` (D-063 gate brainstorm) and `LB_PROMPT_2_CAPTIONS.txt` (D-086 captions-disabled deep research). D-087 delegation means the main agent no longer drives Littlebird directly.

### D-084/D-085 incident + permanent recovery (2026-11-20 19:19-19:43Z, durable)

- What happened: the 19:19Z vision subagent found Littlebird (pid 5300, hwnd 66598) with a FROZEN renderer - screenshots stayed byte-identical for 10+ min and no click/keystroke/paste reached the app (clipboard readback was a false positive). At 19:31:32Z the subagent killed/restarted it; after that Littlebird.exe launched, ran 2-4 s, then self-exited with code 0, no child processes, no window, no Windows Event Log error, no SingletonLock file, no orphan process in any session. App state files were healthy (auth, window state, crash-detection store intact; last heartbeat 19:31:25Z). The pending electron-updater 0.87.60 installer is from 11/11 and is the SAME version as installed - not the cause.
- Root cause (D-085 class fix): a broken GPU process after the forced kill made every normal launch exit cleanly. Launching with `Littlebird.exe --disable-gpu` restored a live, responsive app at 19:43Z: PID 1648, NEW main-window hwnd 13895226, MainWindowTitle "Littlebird", Responding=True. The old hwnd 66598 / pid 5300 must be treated as DEAD.
- PERMANENT RULES: (1) subagents must NEVER kill/taskkill/restart Littlebird - only the main agent owns recovery; a second restart caused a long outage. (2) Never hardcode hwnd 66598 - discover the handle fresh each run via ctypes FindWindow(None,"Littlebird") or Get-Process MainWindowHandle. (3) If the app self-exits after ~3 s with code 0, relaunch with `--disable-gpu` from `C:\Users\mohit\AppData\Local\Programs\@littlebirddesktop\Littlebird.exe` (working dir same) - this is the proven recovery. (4) Before any real prompt, run a SENTINEL TEST: paste a unique sentinel into the composer, confirm it via BOTH clipboard readback (Ctrl+A/Ctrl+C) AND UIA text nodes; trust UIA over screenshots when they disagree. If UIA shows no change, STOP and report evidence to main - do not loop retries.
- Status: fresh hy4-flash vision subagent launched 19:45Z with the exact brief + these corrections (session ses_e05819c15ffestAKoQeMjDaBAh); both Littlebird prompts pending. Counsel same-thread hash-out of the D-063 box-ref fix confidence gap running on [Counsel: unreachable gate](t3-thread://v2/ad519225-474c-415f-93df-c130cfb9b364/thread:delegated-task:command%3Amcp%3A1d2ed0f1-4406-4902-84fe-09b1104e1499%3Adelegate-task%3A2f962d0d-b32c-45eb-99db-41ced58f3284).
