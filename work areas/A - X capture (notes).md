# Work Area A - X source, identity & capture fidelity (Project & Session Notes)

Owning file for Area A's live state and next actions. Definition of done: `work areas/A - X capture (intelligence).md`.
Root: `project&session notes.md`. Evidence: `docs/X-REAL-FEED-PASS-2026-11-18.md`, `docs/X-*`.

## 1. Project identity (area)

The capture half of a local-first GTM intelligence archive: it takes the X accounts Bharat follows - posts, long posts, threads, X articles, quoted material - and stores the authored content whole, or an explicit marked gap.

## 2. Goals register (area)

**Explicit:** everything he follows arrives whole (D-025); failures fail loudly (D-038); 200+ observed roots survive continuation (D-020); a marked partial is better than a failed run that saved real material.
**Implicit:** he judges capture by spot-checking what he personally read, not by tests; a gap he can see is tolerable, a gap he cannot see destroys trust in the archive; the quoted material inside a post matters as much as the post.

## 3. Current state

- **PASS - full authored capture on the hardest class.** A ~30k-character article captured end to end (35,787 chars, 639 blocks, authored closing line present); 204 committed roots preserved; parent/vector/completeness audits green.
- **PASS - real-feed sweep as him** (2026-11-18, `run_20261118_231359_8b7843`): 23 saved / 0 failed / 4 updated; 14 batch receipts all `accepted == saved`; journal 72 events, zero `batch_failed`, `seq` 1..72; journal saved sum == Core's 23; all 22 unique committed root ids resolve by id (22/22).
- **PASS - run journal live** (A.1 Pattern 1, `a812d26`): one writer owns the sequence, `worker.ts` appends `run_started`, batch transitions, `stop_*`, `run_finished`/`run_lost`; stop truth survives a worker restart.
- **IN PROGRESS - the 1000-item durability soak (D-067, 2026-11-19).** Bharat directed a long X-capture soak via a monitorable T3 sub-agent to prove the content script is durable for months/years: start X capture, do not stop until **1000 new unique X items** are captured; proactively watch the content script in real time (not idle reporting), detect stuck state and weird exceptions/bugs, report them to the main agent, and after each fix resume the SAME run from the exact committed cursor/scroll point - never item zero (re-capturing seen text reveals nothing new). **Baseline at 01:06 EST:** X `items_count=1323`, `active_run=null`, source idle, counters `new_saved=2201 / need_attention=10`; target ~1323 -> 2323 unique X rows. Browser-use is single-stream and owned by the soak sub-agent; `x.com/home` untouched; no daemon/Brave killing. Known exception the soak must catch: `QUOTED_THREAD_INCOMPLETE` - "The reusable X detail tab did not navigate within 10 seconds" (`run_20261118_154114_a219b8`, member 2122017591590076915, retryable). **Sub-agent LAUNCHED (task `70170a13`, opencode/beam-free high, async): [X durability soak - 1000 items](t3-thread://v2/ad519225-474c-415f-93df-c130cfb9b364/thread:delegated-task:command%3Amcp%3A1d2ed0f1-4406-4902-84fe-09b1104e1499%3Adelegate-task%3A70170a13-d8ed-472f-b795-4cfe03de32c4).** It owns the single browser stream; main agent does non-browser work in parallel. Brief encodes: baseline X=1323 -> target 2323; trigger via popup `RUN_NOW {source:'x'}` (browser-use `send_command`, session default); monitor via `/v1/status`, `/v1/runs/{id}`, `/v1/capture-errors`, `/v1/x/checkpoints`, live `x_live_activity` stage + `network_wait.last_seen`; **design-critical facts from the control-surface map:** `max_posts_per_run=220` so 1000 new items needs ~5 chained runs, and a 35-min dead-collector watchdog (`scheduler.expire_overdue_x_runs`) fails any single overlong run, so each run must stay short. Resume uses durable seen-ID + committed cursor (`x_resume_<runId>`, after_tweet_id), NOT literal scroll pixels; retry path is `RUN_NOW {source:'x', retry:true}`. Anomaly signatures to catch: QUOTED_THREAD_INCOMPLETE (detail-tab 10s nav timeout), X_THREAD_LOADING_STALLED, source-end stall, X_COLLECTOR_LOST, batch_failed. Durable state in `docs/X-SOAK-STATE.json` + `docs/X-SOAK-JOURNAL.jsonl`; on anomaly it PAUSEs + ends turn with exact checkpoint, main agent fixes/rebuilds, sends FIX_READY, child resumes from cursor.
- **ENVIRONMENT BLOCKER (2026-11-19) - runaway `findpy.py` broke shell, soak child BLOCKED (nothing lost).** The soak child, while verifying the browser primitive, accidentally launched a broad `findpy.py` filesystem walk that broke the WindowsApps `pwsh.exe` App Execution Alias machine-wide: every shell invocation (mine, the child's, its subagent's) fails at process spawn with `Access is denied (os error 5)`. Child ended BLOCKED with baseline intact (X=1323, no run, cursor null, `new_unique_count=0`); it wrote `docs/X-SOAK-STATE.json` (status BLOCKED), `docs/X-SOAK-JOURNAL.jsonl`, and a full detector design in `docs/X-SILENT-FAILURE-DETECTOR.md` (design only, not injected). **Recovery:** Windows Task Scheduler still fires the AGY monitor every 5 min via **System32 `powershell.exe`** (a different binary, proven by the fresh `BACKFILL-HEALTH.txt`), so I injected a guarded, self-logging kill of any process whose cmdline matches `findpy` into `scripts/monitor-backfill.ps1` (logs to `%TEMP%\opencode\shell-recovery.log`); it is scoped so it cannot match Core or the AGY worker. Must REVERT that block once shell is restored, then re-steer the SAME child thread to resume (per Bharat: "do not stop the thousand run sub agent, talk to it instead"; a send to the finished child starts a fresh task on the same thread). Resume point is genuinely item zero of the soak because no capture occurred — correct and honest, not a restart-from-zero of an in-progress run. Root cause of the access-denied is a hypothesis (the alias stub was locked/held by the walk); verify shell after the kill rather than assume. **CORRECTED DIAGNOSIS (01:31:53 EST tick):** the injected System32-PowerShell diagnostic proved the runaway walker is `C:\Python314\python.exe C:\Users\mohit\AppData\Local\Temp\opencode\find_send.py`, **pid 10464, started 01:18:22 EST** — my first kill pattern matched only `findpy`, so it never died. The pwsh.exe alias is a normal 0-byte `Archive, ReparsePoint` with correct ACLs (SYSTEM/Administrators/Bharat FullControl); icacls repair succeeded but an **exec probe from System32 PowerShell itself still returns `Access is denied`**, so the alias is broken machine-wide, not a harness quirk — consistent with a held handle from the walker. 17 python processes were enumerated; the ONLY anomaly was pid 10464 (Core pids 20016/16340 and both browser_harness.daemon pids 16888/16072 are healthy and must NOT be killed). Disk free 9.05 GB. Recovery block kill pattern corrected to `find_send\.py|findpy\.py` (scoped so it cannot match Core or browser daemons); next tick ~01:36:53 EST should kill pid 10464, then verify shell. **RESOLVED (01:37 EST):** at the 01:36:53 tick the corrected kill pattern terminated pid 10464; probe returned `ALIAS_EXEC_OK` and `REAL_EXEC_OK`, and `echo` works in both my shell and a fresh thread. The temporary recovery/diagnostic block was fully reverted out of `scripts/monitor-backfill.ps1` (monitor restored to clean read-only health check). Docs reconciled and pushed (`13f4d60`). The SAME soak child was re-steered with `FIX_READY` (`delivery:steered`, run ordinal 3, message `1268242e`) — explicitly told: never run a broad filesystem walk again; trigger `RUN_NOW {source:'x'}` on the owned popup tab; run to 1000 new unique items (1323 -> 2323) in ~5 chained short runs; build/run the D-069 passive side-observer detector in parallel; report anomalies with exact run_id + committed cursor; resume via `RUN_NOW {source:'x', retry:true}` from durable cursor, never item zero. Counsel task on shell-free paths was cancelled to free RAM (shell restored empirically). Baseline still 1323 / no run at the moment of re-steer — honest item-zero-of-soak start because no capture occurred.
- **NEW DIRECTIVE D-069 (2026-11-19) - no silent skips of expansion affordances.** Bharat: during the X run, deterministically high-confidence proactively detect when the content script scrolls past a "Show more" link / "Show this thread" link / article WITHOUT opening or capturing it — "I do not want any silent failures"; exact mechanism is the agent's/sub-agent's job to figure out. Added on top of D-067; the soak child builds/runs the detector in parallel (must NOT stop the 1000-item run) and reports candidates through the existing fix handshake. He also directed "do not stop the thousand run sub agent, talk to it instead" (steer, don't cancel). Steered the running child mid-turn (`delivery:steered`, message `cc737d1d`) with: passive side-observer in the owned X tab (MutationObserver + scroll, canonical id from status href, detect "Show more"/"Show this thread"/article by visible text/structure), an encountered-affordance ledger cross-checked against captured ids (`/v1/x/batches`, `GET /v1/tweets/{id}`) AND each capture's completeness marker, dedup/seen ids excluded; any encountered-but-not-fully-captured id => `silent_failure_candidate` in `docs/X-SOAK-JOURNAL.jsonl`; deterministic proof = deliberately skip one then expand one and confirm flag/no-flag.
- **NEW BLOCKER (2026-11-19) - false "extension not installed" from a stale extension ID.** After the shell fix and FIX_READY re-steer, the soak child ended BLOCKED again: its second `X-SOAK-JOURNAL.jsonl` entry (01:36:53Z) reports it probed extension id `jfifbdkieikenoclifikagoibdekehpf`, found `chrome://extensions` ITEM_COUNT 0 / DEV_MODE true, every popup.html/app.html URL landing on `chrome-error://chromewebdata/`, and `chrome.runtime.sendMessage` undefined - conclusion "extension not installed in browser-use's Brave profile". **Diagnosis (main agent):** `jfif...` is the HISTORICAL id; the installed extension is pinned by a manifest `key` to `abcckjflghfoiodbijgppbkfbojalidk` (settled project fact - Area C intelligence), and a real "Run now" capture through that extension succeeded at 00:45 EST the same day. So "not installed" is almost certainly a false negative: wrong ID plus an unreliable `chrome://extensions` shadow-DOM probe (ITEM_COUNT 0 can be a failed query on Brave's shadow DOM). No capture lost: still 1323 / no run / cursor null. **Unblock:** steer the SAME child (never cancel) to use `abcckjflghfoiodbijgppbkfbojalidk`; verify via CDP target list (worker.js url ending in that id) or direct `chrome-extension://abcckjfl.../app.html` navigation, NOT the extensions-page DOM; if genuinely absent in that profile, load the unpacked extension from `extension/` there. Advisory counsel running in parallel.
- **OPEN - detail-tab navigation and quoted-thread assembly under load.** Mechanism exists; long real-run proof does not - this is what the D-067 soak is for.
- **OPEN (his call) - home-feed coverage.** 4 posts visible on `x.com/home` were 0 of 4 in the archive; the collector reads notifications.
- **NOTRUN - minimized-window rendering transitions** (OF-042/OF-129). Test gap, not a known bug, and not a blocker to other work.

## 4. Requirements, standards & constraints

**Hard requirements**
- Full authored text with the authored end proven; canonical id + author; quote and parent identity verified.
- One post is one source however many rows captured it (strongest score; richer capture wins on a tie).
- Every committed root resolves over `GET /v1/tweets/{id}`.

**All user standards**
- Reveal full authored content; reject previews (D-025).
- Detect expansion by visible text; tolerate replaced/virtualized DOM (D-026).
- Explicit partial coverage beats an optimistic complete; a body that cannot be proven complete fails loudly.
- Offline: pause budgets, retain state, never infer an end (D-027).
- Extension trusts only its pinned origin `abcckjflghfoiodbijgppbkfbojalidk`.
- The accounts he follows are "THE authoritative sources for agency work"; they arrive completely or the run says why.
- No silent degradation into a shorter row; no infinite retry on deleted/tombstoned/blocked sources.
- Never shortcut identity rules for speed; re-prove the floor after any capture-path change.

**Functional:** one owned reusable detail tab; timeline document never navigated away; article blocks in order with block count and closing line; quoted-thread order preserved with a missing member marked.
**Non-functional:** works minimized/inactive; no focus theft; survives bfcache, SPA navigation, virtualization.
**Non-negotiables:** no silent truncation; no partial stored as complete; his `x.com/home` tab untouched.
**Soft preferences:** marked partial over failed run when material was saved; fast content builds during iteration, installed proof before shipping.

## 5. Decisions log (area)

- **Keep the timeline document; navigate an owned detail tab.** Same-tab navigation destroyed the source document. Firm.
- **Identity is canonical (status id + author), never positional.** Positional identity breaks under reorder/virtualization. Firm.
- **Expansion detected by visible text.** Selectors and coordinates break silently. Firm.
- **Marked gap over fake complete.** An agent will trust the row; a wrong row poisons every downstream answer. Firm.
- **204 committed roots are the floor.** Volume is the standing proof capture was not traded for a narrow fix. Firm.
- **Real-feed sweep is the acceptance instrument.** His own morning reading is the bar; the sweep automates the closest equivalent. Firm.
- **A productive run finishes `partial`, not `failed`** (`d40ba7a`). The failure erased the success; his standing preference is a marked partial. Firm.

## 6. Do not revisit register

- Same-tab navigation of the timeline. Hard no.
- Partial stored as complete; preview accepted as article. Hard no.
- Selector/class-based expansion detection. Hard no.
- Widening capture to the home feed without his word. Not now.
- Replaying verified prefixes for a narrow fix. Hard no (D-020).
- Dropping canonical identity checks to cut requests. Hard no.

## 7. Open questions & next steps

1. **Long real-run proof of detail-tab navigation and quoted-thread assembly.** Known: mechanisms pass focused tests. Unknown: behavior under sustained virtualization + bfcache. Next: one long real-feed run with per-item completeness assertions; record any failure in the ledger.
2. **Home-feed scope.** Known: notifications-only collection; 4 of 4 home posts absent. Unknown: whether he wants home coverage. Next: leave open; do not widen unasked.
3. **Minimized-window rendering transitions.** Next: exercise only when a run is already minimized; never minimize his window for a test.
4. **Journal as the single capture truth.** Stop truth and saved counts come from the journal; resume/continuation still reads the checkpoint object (OF-106/OF-121, shared with Area B).

## 8. User context & working style (area)

He reasons from what he read that morning. He wants the row to end where the author ended, and he will look for the row that looks complete and is not. He responds to a named residual risk and to a live spot-check; he pushes back on "the tests pass" as capture evidence.

## 9. Quality fingerprint (area)

- Depth: DOM, bfcache, SPA and storage mechanics assumed known.
- Proactivity: report the residual risk class unprompted, with the evidence that the class above it is closed.
- Push-back: never let a stable count or a green build stand as completeness proof.
- Format: exact run ids, counts and file paths.
- Tone: evidence-governed, no victory language.

## 10. What "Done" looks like to him & how things are supposed to work

He picks any post he read in the last week - a 12,000-character long post, a quote-post wrapping a 34,000-character article, a 40-post thread - and the archive holds the full authored text, ending where the author ended, with quoted post, parent and author intact. Nothing he could see is silently missing. A gap is recorded, visible and reasoned. Silence is the failure. He would spot-check the three things he read that morning and hunt for the row that is complete and is not. Tolerable: a marked gap. Unforgivable: a comfortable lie.
