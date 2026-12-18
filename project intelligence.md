# Tweet Intelligence - Project Intelligence

Orientation: durable record of what Bharat wants and rules that must never regress. Root carries global registers + work-area index; per-area detail in `work areas\`. Failures: `ObservedFailures.md`; protocol: `docs\WORKING-PROTOCOL.md`.

**Reading rule (D-049):** keep the bird's-eye view. A paragraph that only makes sense staring at one ledger row belongs in the ledger. The failure ledger is a symptom list, never a work plan.

**Document map.** Root = global registers + work-area index (`<= 35,000` / `<= 15,000` CRLF chars). Per area: ONE unified file `work areas\<X> - <name>.md` (`A`–`J`, per D-112/D-113/D-129) with `What "Done" looks like` + `All user standards`. Over-budget topics get a topic-owning file.

## Global cross-area record

### Standing Directives & User-standards (stable IDs)

Every durable user instruction restated once as an imperative (full historical verbatim archive in `work areas/G - protocol.md` Part 3 and each owning work area `work areas/A..J`; `(→G)` denotes full verbatim text in `G - protocol.md`).

- D-001 [session-log] (G) Before resuming after compaction, run conversation-to-project-claude incrementally on the new segment only (→G).
- D-002 [cancellation] (B) Leave wording unchanged for Codex's deliberate Stop; do not re-investigate as unexplained user cancellation.
- D-003 [project] (global) Complete full scope: X, other subsystems, integration, then RAM/aesthetics; never redefine done around existing passes.
- D-004 [documents] (G) Maintain the two project documents in root with GitHub diff history; never mirror them (→G).
- D-005 [authority] (global) Apply later user decisions, amend conflicting plans, distinguish attached instructions from requests (→G).
- D-006 [approach] (global) Serve user goals; avoid mechanism fixation/overcomplication; audit approach/evidence adversarially (→G).
- D-007 [scope] (global) Exempt transformation work from surgical-only limits; restructure/rewrite as justified while preserving useful behavior (→G).
- D-008 [evidence] (G) Inventory/live-test every popup/app control and plausible cascade; require runtime proof beyond green builds (→G).
- D-009 [failures] (G) Apply ObservedFailures.md Mandatory update protocol: root-cause first, edit named fields in place (→G).
- D-010 [notes] (G) Keep `project&session notes.md` lean/current; move topic detail, replace stale lines, read both root docs after compaction.
- D-011 [reading] (global) Read requested files in main via `Get-Content -LiteralPath "path" -Raw`; finish truncation without delegation/summaries.
- D-012 [git] (global) Commit/push each intended change through Git CLI, stage named files, preserve unrelated dirty work and shallow history.
- D-013 [execution] (global) Do not revive mandatory delegation/main-work prohibitions; execute appropriately and delegate requested side tasks.
- D-014 [browser] (G) Use documented browser-use in the existing signed-in browser; preserve tabs/profiles (→G).
- D-015 [reconnect] (G) Drop stale browser-use connections and connect fresh before diagnosis; preserve tabs (→G).
- D-016 [deployment] (G) Match contexts/executing code; pin owned tabs/window, revalidate IDs, await commands before dependent work.
- D-017 [windows] (B/G) Use owned background X tabs in the existing window; no new/user-window closure or focus/state changes (→G).
- D-018 [debugger] (B/G) Scope debugger to owned X focus/viewport; detach on terminal/Stop/failure, respect notice cancel (→G).
- D-019 [observation] (B) Observe source/pipeline every couple seconds; hold/fix first missed expansion/thread/article/stall without user supervision.
- D-020 [volume] (A/B) Preserve 200+ observed committed roots across continuation; exclude descendants/updates, never replay verified prefixes (→G).
- D-021 [observer] (B) On observation loss, actually Pause/verify, retain item/tabs/counts/deadlines and Resume SAME run after recovery (→G).
- D-022 [history] (B) Keep terminal failed rows immutable; use explicit linked retry with committed cursor if a successor is necessary.
- D-023 [stream] (B/G) Use one browser stream; read files/HTTP during observation, Pause before separate inspection, then Resume same run.
- D-024 [saved-stop] (B) Temporarily bypass only necessary tests; preserve complete checkpoints and restore/verify production stopping/configured cap (→G).
- D-025 [X-source] (A) Reveal full long posts/direct/quoted articles/authored threads; verify end/parent/quote identity, reject incomplete previews.
- D-026 [DOM] (A) Use visible expansion text/correct scope, tolerate replaced/virtualized DOM (→G).
- D-027 [network] (A/B) Pause online budgets/retain state/recover brief/repeated/long outages; responsive Stop, no end/logout from outage/bootstrap.
- D-028 [database] (C) Keep Core sole DB owner (Go/SQLite default, Wave 9+); inspect HTTP/temp copies, prove restart identity, never infer lock from wrapped I/O error.
- D-029 [YouTube] (D) Use API worker/no acquisition tabs; honor policies, persist channels, full parents/cues/chunks/vectors and valid staging until ACK.
- D-030 [source-links] (D) Allow intentional source/timestamp tabs; close owned tests, never re-investigate personal YouTube browsing as a fault (→G).
- D-031 [embeddings] (E) Verify parents/spans/pinned model/cross-kind semantic retrieval; reject placeholders and shared-token coincidence as proof.
- D-032 [startup] (C) Deliver reliable unattended Core/startup/extension Start; avoid repetitive status reports/attention; never restart a healthy owner.
- D-033 [attribution] (B) Respect confirmed human Wi-Fi/minimization/notice/restoration actions unless new evidence proves an app fault.
- D-034 [iteration] (A/G) Use focused tests/content builds, full worker/UI/release builds and installed proof; never reload an active run for convenience.
- D-035 [continuation] (global) Separate unfinished features/gates, preserve all requirements, continue autonomously and avoid repeat approvals.
- D-036 [considerations] (G) Keep proposed concerns distinct from decisions in considerations.md, append useful new thoughts (→G).
- D-037 [reassessment] (global) Pause live testing; reassess all subsystems from user goals, challenge assumptions (→G).
- D-038 [preservation] (global) Before EVERY code change preserve every useful behavior, however small (→G).
- D-039 [transformation-acceptance] (global/G) After transformation, reproduce EACH open ObservedFailures entry against installed behavior (→G).
- D-040 [compaction-ack] (G) At every `<conversation-checkpoint>` block: acknowledge at most ONCE per block then continue silently (→G).
- D-041 [littlebird-context] (global) Prefer Littlebird for context when genuinely unclear (→G).
- D-042 [disk] (F) When disk space is needed, first clear only verified reclaimable caches with no data loss (→G).
- D-043 [continuity] (global) Never idle or stop while waiting on a long-running process; keep productive work going in parallel (→G).
- D-044 [higher-risk-ask] (global) Always ask Littlebird before taking any higher-risk action (→G).
- D-045 [transformation-mode] (global) While in transformation mode, continue transforming/surgical edits until codebase meets standards (→G).
- D-046 [checkpoint-path] (G) Transcript-extraction script is `C:\Users\mohit\.config\opencode\extract_session_transcript.py` (→G).
- D-047 [littlebird-exception] (G) Document-transformation task itself needs no Littlebird consultation (→G).
- D-048 [transformation-v2] (global) 2026-11-18, direct user directive: full transformation, not failure-by-failure patching (→G).
- D-049 [no-whackamole-documents] (global) 2026-11-18: both primary project docs stay at the bird's-eye view, never OF-ledger weeds (→G).
- D-050 [littlebird-mode] (global) 2026-11-18: always use Littlebird in default mode - never switch to max.
- D-051 [claude-scope] (global) 2026-11-18: Claude-authored files outside transformation; surgical defect fixes only (→G).
- D-052 [littlebird-clarity] (global) 2026-11-18: consult Littlebird whenever user intent is slightly unclear (→G).
- D-053 [claude-brainstorm] (global) 2026-11-18 - RETIRED: Claude permanently removed; D-054a supersedes.
- D-054 [mcp-layer] (E, global) 2026-11-18, "supremely durable": MCP/retrieval/manifest/LLM files are never blindly transformed (→G).
- D-054a [mcp-layer-amendment] (E, global) 2026-11-18: Claude removed permanently (→G).
- D-055 [claude-change-verdict] (global) 2026-11-18, amended by D-063: pre-D-051 changes to Claude files require endorsement (→G).
- D-056 [advisor-one-prompt] (G) 2026-11-18: every advisor exchange is one complete batched prompt (→G).
- D-057 [screen-off-input] (G) 2026-11-18: screen-off is not a blocker (→G).
- D-058 [littlebird-new-chat] (G) 2026-11-18: when a Littlebird chat gets long, start a **new** chat.
- D-059 [product-is-mcp] (global) 2026-11-18: the product is the local MCP server as his desktop agents' intelligence layer; an automated daily brief is explicitly **not** wanted (parked, not deleted) (→G).
- D-060 [manifest-content-rules] (E) 2026-10-15, binding: manifest shows AI descriptions, never exact post text (→G).
- D-061 [one-ref-per-box] (E) 2026-10-15: one ref returns one whole Topic Box as text in a single MCP response (→G).
- D-062 [agent-owns-operations] (global) 2026-11-18: restarts, deploys, tuning, defect order belong to the agent, not Bharat (→G).
- D-063 [mcp-brainstorm-gate] (E, global) 2026-11-18, amends D-054a: protected MCP/retrieval/manifest files gate (→G).
- D-064 [user-over-littlebird] (global) 2026-11-18: Bharat's explicit words always supersede Littlebird (→G).
- D-065 [captures-no-wait] (A/B) 2026-11-19: never wait for a scheduled time to run a capture during build/verification (→G).
- D-066 [backfill-agy-monitored] (E, global) 2026-11-19: monitor AGY drain actively so it never fails silently (→G).
- D-067 [x-durability-soak] (A/B) 2026-11-19: 1000-item X durability soak contract (→`A - X capture.md`).
- D-068 [no-artificial-constraints] (global) 2026-11-19: do heavy work; do not feel constrained (→G).
- D-069 [no-silent-affordance-skip] (A/B) 2026-11-19: deterministically detect missed Show more/thread/article expansions (→`A - X capture.md`).
- D-070 [deterministic-carrier] (A, E, global) 2026-11-19: durable unattended carriers = Windows Task Scheduler only, never T3 tasks (→G).
- D-071 [no-time-bound-dependencies] (global) 2026-11-19, permanent: never set or wait on time-bound dependencies hours/days away (→G).
- D-072 [disable-dedup-scroll-older] (A) 2026-11-19: temporary soak dedup disable; partially superseded by D-072a (→G).
- D-072a [x-capture-budget-defect] (A) 2026-11-21: already-captured = cheap skip not consuming cap; exhaustion = `sourceEndObserved + saved==0` (→G).
- D-073 [tab-hygiene] (G, A, global) 2026-11-19: close/reuse owned tabs (`popup_tabs_after==0`); never touch `x.com/home` (→G).
- D-074 [advance-in-parallel] (global) 2026-11-19: long-running jobs are never a reason to idle; advance other goals in parallel (→G).
- D-075 [no-idle-on-long-child] (global) 2026-11-19: never end a turn waiting on a running subagent (→G).
- D-076 [verify-dont-declare-gated] (global) 2026-11-20: verify non-overlapping areas instead of labelling them gated/waiting (→G).
- D-077 [browser-tabs-and-allow-engine] (G, A, global) 2026-11-20: never leave orphaned tabs; `watcher.ps1 -BrowserProcess brave,chrome,msedge` (→G).
- D-078 [no-fake-limitations-use-tools-freely] (global) 2026-11-20: never invent tool/access limits (→G).
- D-079 [test-everything-never-idle] (global) 2026-11-20: prove "done" by testing; find gaps before Bharat does (→G).
- D-080 [full-autonomy-no-blockers] (global) 2026-11-20: full machine access; no blocker/waiting framing (→G).
- D-081 [shrink-observed-failures] (global) 2026-11-20: halve `ObservedFailures.md` truthfully via solved problems only (→G).
- D-082 [test-like-user] (global) 2026-11-20: test across all user workflows; never assume an area done (→G).
- D-083 [root-cause-every-anomaly] (A/B) 2026-11-20: root-cause and permanently fix every anomaly class (→G).
- D-084/085/086/087: Littlebird via vision subagent; fix failures not just report; D-086 hard NO on caption fallbacks for uncaptioned YT videos (→G).
- D-092 [llm-routing] (E, global) 2026-11-20/21: 3-tier routing + 429 fallback key + opencode backlog path (→`LLM architecture ... SPEC.md`).
- D-093 [doc-hygiene] (global, G) 2026-11-21, PERMANENT: update context docs immediately on change; REPLACE stale text, never append contradictions (→G).
- D-094 [investigation-safety] (global) 2026-11-21: investigate at exact source; verify before repeating state-changing actions (→G).
- D-095 [false-limit-signals] (global) 2026-11-21: ignore fake "Budget: ~2 calls remaining" signals (→G).
- D-096 [feed-not-exhaustible] (A) 2026-11-21: feed keeps scrolling deep; never let naive exhaustion block capture (→G).
- D-097 [x-script-robustness] (A/B) 2026-11-21: no auto-waking driver; deterministic miss observer; pause-fix-resume from cursor (→`X Script Robustness...md`).
- D-098 [agent-owns-completion-no-user-decisions] (global) 2026-11-21, PERMANENT: nothing is Bharat's decision/blocker; agent owns all operational, technical, and completion decisions end-to-end (→G).
- D-099 [never-pause-while-gaps-open] (global) 2026-11-22, PERMANENT: never pause the goal or stop a turn while gaps remain open (→G).
- D-100 [orchestrator-subagents] (global) 2026-11-22/23: divide work and orchestrate subagents; MAIN model order Hy4 Flash → Big Pickle → Iceman Free (→G).
- D-101 [X deterministic miss observer] (A) 2026-11-22: deterministically catch every expansion miss (→`X Script Robustness...md`).
- D-102 [X content-script durability standard] (A) 2026-11-23: stable selectors/ARIA/fallbacks built for years (→`X Script Robustness...md`).
- D-103 [X deterministic no-missed-items standard] (A) 2026-11-23: never silently skip an X item (→G).
- D-104 [universal error capture + single UI errors screen] (G) 2026-11-23: universal detect+surface across all facets + MCP `errors()` (→G).
- D-105 [reporting gaps mandates immediate advancement] (global) 2026-11-23: never report gaps then pause; orchestrate advancement immediately (→G).
- D-106 [no assumed blockers; retry then web-research] (global) 2026-11-23: retry transient errors, then verify platform limits via web research (→G).
- D-106a [conditional build-mode backfill pivot if X deliberate block PROVEN] (A) 2026-11-23: only on proven deliberate block, notifications-ON profiles 6m backfill (→G).
- D-107 [build mode = active driving, no schedule-waiting, no blocker framing] (global) 2026-11-23: drive actively, never wait on schedules in build mode (→G).
- D-108 [never idle / never wait on few subagents; reveal gaps + orchestrate wide] (global) 2026-11-23: fresh gap sweep + multi-area orchestration (→G).
- D-109 [command-watchdog-timer] (global) 2026-11-23: arm bounded watchdog for every waited-on command (`AGENTS.md` §9, →G).
- D-110 [24-7-zero-idle-go-sqlite] (global, 2026-12-13/14, PERMANENT): Native Go `ti-core.exe` + orphan-free `ti-mcp.exe` (0 `net/http`, 0 `crypto/*`, `.data < 1 MiB`) over SQLite WAL + FTS5 + `extra_vecs`. Hard 8 GB budget: **IDLE `0.0 MiB / 0.0%`** (quiet windows without active scheduled X runs/native-host wakes), **ACTIVE `< 50 MiB`** (`ti-core.exe` `.data 149,504 B / 0.1426 MiB`; `ti-mcp.exe` `< 24 MiB` Priv; `ti-bridge.exe` `1.36–5.52 MiB` IDLE WS, `HWND=0`, `.data 0.0732 MiB`, passive `/health` + `POST /v1/wake`; `D-122` `POST /mcp` primary). 24/7 X capture via Cloudflare Worker → GH Actions (`scripts/x_cloud_collector.py` → `cloud-x-feed`) strictly for `device_follow` authors; `\TweetIntelCloudSync` syncs in `< 10s`.
- D-111 [x-media-vision-intelligence] (I, E, 2026-12-14, PERMANENT): Every attached X image is recorded in `tweet_media`, downloaded locally to `data/media/x/` (`sync-media`), processed with Vision LLM ONLY (OCR fallback permanently removed per D-114) (`drain-media`, indexed into `tweet_media_fts` + FTS5 + `extra_vecs`), served via `/v1/media/x/{filename}`, and delivered automatically (text + native MCP `image` blocks) on `pull`, `read_source`, `get_tweet`, and `read_media`.
- D-112 [unified-docs-and-github-mcp-ownership] (G, global, 2026-12-14, amended 2026-12-18, PERMANENT): Gemini owns context docs & primary codebase (VM + GitHub MCP). T3 routing (2026-12-18): **Provider-Before-Model Fallback Rule** — when quota runs out on the current provider, exhaust other providers offering the **same model** first (`opencode/subq-savant-1.4-free` → `subq/subq-savant-1.4` → `freeai/subq-savant-1.4`) before stepping down to another model. **Fast:** `Muse Ember 1.1` (`max`) -> `SubQ Savant 1.4` (`high`); **Reasoning/audits (Loop 16+):** `SubQ Savant 1.4` (`max`) -> `Gemini 4 Hydrogen` (`high`) -> `DeepSeek 4.1 Flash` (`max`). One file per area (`A`–`J`); caps: `<= 35,000` / `<= 15,000` CRLF chars.
- D-113 [unified-living-context] (G, 2026-12-15): Consolidate living plans, brainstorms, disqualifications, RAM/CPU plan, X listening plan, and verbatim user prompts in repo `context/`; supersede in place, retire legacy split/scratchpad files.
- D-114 [vision-llm-only] (I, E, 2026-12-15, PERMANENT): Permanently removed OCR fallback (`runWindowsOCR`); image analysis uses Vision LLM ONLY for complex graphs, charts, dashboards, and chat screenshots.
- D-115 [zero-confirm-vm-sync] (G, 2026-12-15): Never run `git reset --hard`, `git clean -fd`, `git push --force`, or `rm -rf` in VM bash (triggers Allow popup); sync via zero-prompt `git stash` + `git fetch` + `git checkout -B master FETCH_HEAD`.
- D-116 [parallel-orchestration] (global, 2026-12-15, PERMANENT): Never idle waiting on one subagent polling one T3 thread; run parallel subagents and author VM code/tests/docs simultaneously until every facet is empirically proven 10× better.
- D-117 [single-master-branch] (global, 2026-12-16): `soak/detail-tab-load-budget-180s` consolidated into `master` & retired; `master` is the sole active branch (`cloud-x-feed` rolling feed + `watchlist.json` orphan).
- D-118 [10-loop-deepseek-audit-gate] (global, 2026-12-16, amended 2026-12-18, PERMANENT): Independent T3 `max` audit threads (`DeepSeek 4.1 Flash max` Loops 1–15 -> `SubQ Savant 1.4 max` Loop 16+; A/D/I, B/C/F/H, E) with 100% verbatim reads + Gemini self-audit, min 10 loops before 10× proof (upgraded by D-126/D-127).
- D-119 & D-120 [sync-and-full-context-audit-lock] (`docs/T3-SYNC-AND-AUDIT-PROTOCOL.md`, 2026-12-17, PERMANENT): NEVER launch/steer ANY T3 thread until VM == `origin/master` == Laptop share the exact same SHA with latest context docs on disk; mandate full read of all context docs & SHA check (`D-119`) + zero-prompt three-way auto-sync (`D-120`).
- **D-122 (MCP Streamable HTTP Primary Transport, 2026-12-17):** Stateless Streamable HTTP (`POST http://127.0.0.1:3011/mcp` via `ti-bridge.exe` + Bearer token, `MCP-Protocol-Version: 2025-03-26` + `2024-11-05`, `DELETE -> 200`, `GET -> 405` so idle SSE never pins `ti-core.exe`). `ti-bridge.exe` stays ~2–8 MiB IDLE and auto-wakes `ti-core.exe` (`0.0 MiB` after 60s idle); `/sse` + `ti-mcp.exe` stdio remain fallbacks.
- **D-121 [silent-account-x-bell-sync] (A, C, F, 2026-12-17, PERMANENT):** Silent account-level X bell-ON/OFF & unfollow sync across Brave/Chrome/phone with **zero screen interruption** (no tabs/focus/debugger/popups). `xWatchlistSync.ts` paginates `1.1/friends/list.json` on Brave startup + 6h alarm, reconciles `POST /v1/x/watchlist` (`complete_pagination`, zero-wipe/≥30m prune guardrails, fail-closed `expectedAccount`, archive preserved), surfaces `WATCHLIST_SYNC_DEGRADED` (`ti_watchlist_sync_status` → `OverviewTab`) & SQLite `WATCHLIST_CLOUD_SYNC_FAILED`, and publishes `cloud-x-feed:watchlist.json` via windowless `sync_watchlist_cloud.ps1` (explicit refspec `+refs/heads/...` + `origin/$Branch`, NOT `FETCH_HEAD`; `context/x-listening-initial-plan.md`).
- **D-123 [zero-window-scheduled-tasks] (F, C, global, 2026-12-17, PERMANENT):** NEVER invoke `powershell.exe`/console binaries directly in Windows 11 Interactive Scheduled Tasks. `\TweetIntelBridge` runs native `-H=windowsgui` `bin\ti-bridge.exe` directly AtLogOn (`RestartOnFailure=999`, NO `powershell.exe`, NO `PT1M` repeating trigger — retains `<RestartOnFailure>PT1M`, `State -eq 'Running'`). Other 7 tasks run via `ti-bridge.exe --exec-hidden` (`CREATE_NO_WINDOW` + Win32 Job Object `KILL_ON_JOB_CLOSE` + timeout); `drain.go`/`media_vision.go` use `exec_job_windows.go` Win32 Job Objects; `opencode_cli_adapter.py` uses `timeout=450`.
- **D-124 [gemini-independent-empirical-audit] (G, global, 2026-12-17, PERMANENT):** At every audit round, Gemini itself performs its own independent empirical adversarial audit comparing living context docs vs. the live product — never depending only on T3 Code auditors and never doing code-only checks.
- **D-125 [8gb-cli-concurrency-cap] (C, F, I, 2026-12-18, PERMANENT):** Triggered by Bharat's `268.6 MB` Task Manager screenshot: `drainShortConcurrency` (`drain.go`) & `visionMaxWorkers` (`media_vision.go`) cap CLI subprocess concurrency (`agy`/`opencode`) to **`1`** (from `3`), eliminating 3× parallel `opencode.exe` RAM/CPU spikes on 8 GB laptops while preserving `3` workers for pure HTTP.
<!-- WAVE72_DIRECTIVES_START -->
- **D-126 [hardcoded-audit-loop-protocol] (G, global, 2026-12-18, PERMANENT):** Mandatory 4-rule Audit Loop Protocol invoked before EVERY audit round (`context/AUDIT_LOOP_PROTOCOL.md`): (1) latest working product + latest global & work-area docs to every T3 auditor; (2) Gemini independent adversarial empirical audit every round; (3) empirical live proof ONLY (never code-only); (4) 100% full A-to-Z T3 final response reads (zero truncation, no workarounds, no excuses).
- **D-127 [double-9.9-release-gate] (G, global, 2026-12-18 20:24 IST, PERMANENT):** Single mandatory stop condition: **ALL auditors (both Neon independent adversarial self-audit AND SubQ Savant 1.4 `max` third-party audits) must honestly give `>= 9.9 / 10` to EVERY SINGLE work area TWO CONSECUTIVE ROUNDS in a row** (not once). Every self-audit loop MUST explicitly hunt: *"Are there any gaps that would disappoint Bharat?"* Continue autonomously through build → deploy → audit loops until met; track in overwrite-in-place `context/AUDIT_LOOP_LOG.md`.
- **D-128 [x-bookmarks-cloud-sync] (A, E, I, 2026-12-18, ACTIVE — Brave REJECTED/Do-Not-Revisit):** 100% remote GitHub Actions worker (`x-bookmarks-collector.yml`/`x-cloud-collector.yml`) storing encrypted `X_AUTH_TOKEN`+`X_CT0` GitHub Secrets, `curl_cffi` Chrome TLS/HTTP2 impersonation, gentle 2–4h incremental single-page watermark polling, self-healing `queryId` discovery, honest `BOOKMARKS_AUTH_EXPIRED` alerting, writes `cloud-x-feed:bookmarks_feed.json` -> `ti-core sync-cloud` (`is_bookmarked=1`, media/Vision/FTS5/vectors; `X_BOOKMARKS_INITIAL_PLAN.md`). **LIVE-PROVEN W90:** `BookmarkTimeline` `rghRTHwjOcm9lSMWjHmpBg` + 14 providedVariables; SQLite bookmarks 20/20 (0 blank text/posted_at, 20 FTS).
- **D-129 [linkedin-cloud-experts] (J, E, H, I, 2026-12-18, ACTIVE):** 100% cloud LinkedIn scraping (Apify Free `$5/mo`, `harvestapi/linkedin-profile-posts`, GH Actions `linkedin-cloud-collector.yml` -> `cloud-x-feed:linkedin_feed.json`, no login; seeds `nick-abraham`, `outboundphd`; `work areas/J - linkedin.md`). **LIVE-PROVEN W80:** 50 posts, 0 blank handles (25/25), 30 media, `/v1/linkedin/status` 200.
- **D-130 [retire-browser-extension-localhost-ui] (A, B, H, global, 2026-12-19 00:24 IST, PERMANENT):** Retire unpacked Brave extension completely (nothing runs locally in Brave). Move X bell-enabled (`notifications === true`) experts tracking into GitHub Actions (`scripts/x_notifications_watchlist.py` inside `x-cloud-collector.yml` using `X_AUTH_TOKEN`+`X_CT0`), and serve the full React Dashboard UI directly on loopback `http://127.0.0.1:3011/` (`ti-bridge`) + `:3010/` (`ti-core`) with zero `chrome.*` requirement so Bharat never reloads an extension.
<!-- WAVE72_DIRECTIVES_END -->

### Product Definition & Done Standard (Littlebird-verified, 2026-11-18)

**The archive is not the product.** In Bharat's words: "I'm never going to use the library... The whole point of this app is so that I never have to look at any library." The Library view exists so he can verify storage; polishing it is not progress.

**The product is one experience: the local MCP server as his agents' intelligence layer.** Corrected 2026-11-18, verbatim: *"I do not want an automated daily brief. That's wrong. The goal of this project is that my desktop agents with access to this local MCP server should be able to intelligently search from and autonomously work on for me through this database, through the local MCP tools, as the information intelligence layer."*

Done means: any MCP-capable desktop agent points at the local server to (a) get trustworthy, sourced niche answers and (b) do real GTM work from them. Every MCP tool is a product surface: manifest-first, budget-aware, iterative, minimal context pollution, sources expandable on demand.

**GTM purpose:** "A database with semantic search and appropriate embeddings ... for just GTM related use ... so that autonomous agents like Claude Code ... can do my GTM delegated work for me based on the latest ideas from the experts that I follow on YouTube and X." (Full intent/rules: `docs/PRODUCT-INTENT-MCP.md`.)

**Daily brief is not a goal** (2026-11-18): `/v1/brief` and `daily_brief` work, but nothing is owed to them. **"I don't want the harness. I want the app."**

**One-sentence test:** **"The test of everything you build is: does this replace me opening X?"** **His time is the currency:** "Using Codex is literally costing me revenue."

**Part-by-part done:** **MCP (FIRST):** truthful, sourced answers across X/YT/media/LinkedIn. **X:** full authored content or marked gap; silent `D-121` bell sync. **Runs:** unattended, truthful, immutable terminal rows. **Core:** invisible (`0.0 MiB` quiet idle, `< 50 MiB` active). **YT:** segment retrieval inside long transcripts. **UI:** quiet correctness. **Ops:** verified backups, 8 hidden tasks, 8 GB RAM cap. **Ledger:** near-empty; survivors honest NOTRUN.

**Non-tradeables:** capture fidelity with no silent loss; unattended truthfulness; evidence over green ("green builds repeatedly coexisted with broken behavior"; "never redefine done around existing passes").

### Priority Order (Littlebird)

MCP retrieval and tool quality > X capture > unattended runs > Core > YouTube > UI honesty > RAM. When two tasks compete, the higher one wins even if the lower one is easier.

### Project Overview / Landscape

Local-first GTM intelligence system: captures notifications-ON (`device_follow`) X accounts (+ Vision LLM-only images), YouTube transcripts, Cloud X Bookmarks (`D-128`), and Cloud LinkedIn Experts (`D-129`) into SQLite WAL + FTS5 + IVF16 + `extra_vecs` + `tweet_media_fts`, served via `D-122` Streamable HTTP MCP (`:3011/mcp`), stdio `ti-mcp.exe`, and `ti-core.exe`.

**Verified State (2026-12-18 — Mega-Wave 92A/B Deployed @ `feb142fa`, source `cebb6dab` · X cloud 33/33 ok · Bookmarks 20/20 visible · Loop 19 audited `479e224a` -> Audit Loop 20 Ready):**
- **Mega-Wave 92A/B Deployed (`feb142fa`, source `cebb6dab`):** X cloud collector **`33/33 ok`** (Run `50358274495`; `curl_cffi` Chrome impersonation, 3 workers, jitter); bookmarks authoritative in every `bookmarked_only` surface (**20/20 visible** in MCP, `/v1/status` `bookmarks_count:20 ok false`, `OverviewTab` count + `BOOKMARKS_AUTH_EXPIRED` banner); YT author-cache leak fixed (`engine_sync.go`); MCP **23** clean default tools (`TI_SHOW_LEGACY_TOOLS=1` -> 32), no double `@`, 95/95 descriptions; **9/9** Go, **20/20** Py, **70/70** (`803/803`) Vitest; `reconcile-db=0`, `backfill-vectors=0`; Bridge `HWND=0` WS `4.93 MiB`; **34.78 GiB** free C:.
- **ALL 5 Former External Blockers CLOSED & LIVE-PROVEN (2026-12-18):** (1) **X Bookmarks (`D-128`):** `X_AUTH_TOKEN` & `X_CT0` set via Brave CDP (0 secrets logged); `x-bookmarks-collector.yml` **Run `50316562052`** **`success`**; **W90 20/20 SQLite+FTS live** (Run #12 `50350079280`); (2) **LinkedIn (`D-129`):** Apify Free `bharat.yadav.10feb` (`$5/mo`) + `APIFY_TOKEN` (`t3-tweet-intelligence-ci`) set; `linkedin-cloud-collector.yml` **Run `50318656647`** **`success`** (`linkedin_feed.json` + `linkedin_watchlist.json` on `cloud-x-feed`); **W80 50/50 live (0 blank handles)**; (3) **Extension Retired (`D-130`):** localhost UI on `:3011/`; (4) **UAC `install-all-tasks.ps1`:** `\TweetIntelMediaSync --log` live (`481->962 B`, 8/8 `D-123` hidden); (5) **Retired DuckDB Deleted:** `638.30 MiB` reclaimed (`C:` `42.025 GiB`).

### Shared Language & Concepts

Root = timeline item. ACK = durable checkpoint. Outbox = IndexedDB queue. Linked Retry = successor keeping immutable history. Evidence pack = budgeted sourced material. Manifest = agent TOC. Ref = `tweet:`/`thread:`/`article:`/`youtube:...#IDX`/`@box:bN`. Pull = budgeted fetch. Narrow = re-rank held items. Topic Box = video topic range (one ref = whole box). Placeholder = undescribed row (always labelled). Park = per-row `retry_after` backstop. Terminal = exhausted attempts.

### Decision Log (durable reasoning; why the system is shaped this way)

- **Authority/evidence (global).** Later words govern. Green builds coexisted with broken capture/settings, requiring live runtime proof. Model feedback is hypothesis, not authority (D-005/D-008).
- **Startup/ownership (C).** Core alone owns SQLite (Go default Wave 9+, DuckDB retired); HTTP/temp inspection avoids a second owner. Never restart a healthy owner (D-028/D-032).
- **Navigation/fidelity (A).** 24/7 cloud collector (`cloud-x-feed`) + Tier-2 zero-DOM API (`device_follow.json`) + `D-121` silent `friends/list.json` bell sync replace brittle DOM scraping; legacy detail-tab canonical identity/quote/end checks remain firm fallback invariants (D-025/D-026/D-121).
- **Rendering/windows (B).** Background tabs/workers must never steal focus or disturb user windows; notice dismissal is cancellation; explicit Resume clears only after ACK (D-017/D-018).
- **Continuation/delivery (B).** Pause preserves source/deadlines; durable seen IDs permit unseen/reordered capture; root/descendants/receipt commit atomically; ACK before outbox deletion; terminal rows immutable (`409`) (D-020–D-024).
- **Network/availability (A/B).** Exclude offline intervals from budgets; distinguish rate-limit cooldown from outage; unavailability is explicit (D-027/D-033).
- **Transcripts (D).** Isolated API worker, full parent/raw cues/hash/track/end/spans/vectors, staging until ACK, no translation substitution, no caption fallback for genuinely uncaptioned videos (D-029–D-031/D-086).
- **Settings/retrieval/resources (E/F).** Fail-closed atomic settings RMW; loopback Host/Origin CORS guard; filters precede ranking; 0 `net/http` / 0 `crypto/*` / `.data < 1 MiB` Go binaries; verified `VACUUM INTO` backups (D-110).
- **Records/conduct (G).** Replace stale lines immediately (D-093); root caps `<= 35K`/`<= 15K` CRLF; 4-rule Audit Loop Protocol + 2× consecutive >= 9.9/10 release gate (D-118/D-124/D-126/D-127); single-SHA pre-flight + full-context read (D-119/D-120).
- **Littlebird authority (global).** Bharat's explicit words always outrank Littlebird (D-064); technical & operational decisions belong to the agent (D-062/D-098).

## Work Area Index

Each area's durable record, live state, and next actions live in its single unified owning file (`work areas/`). Read the owning file for detail; this index is the map.

- **A - X source, identity & capture fidelity.** `work areas\A - X capture.md`. Notifications-ON (`device_follow`) accounts arrive whole (long posts, threads, articles, quotes) or as explicit marked gaps; `D-121` silent account-level bell sync (`context/x-listening-initial-plan.md`).
- **X Script Robustness and Reliability (D-097).** `work areas\X Script Robustness and Reliability.md`. No auto-waking driver; deterministic miss observer; pause-fix-resume from cursor.
- **B - X run lifecycle, delivery, observation & scheduling.** `work areas\B - run lifecycle.md`. Unattended truthful runs, immutable terminal rows (`409`), linked cursor retries, honest `collector_status`, `media_vision` + `enrich-incomplete` run telemetry (Wave 68–69).
- **C - Core, storage & startup.** `work areas\C - core.md`. Go `ti-core.exe` (`0.0 MiB` quiet idle, `< 50 MiB` active), `-H=windowsgui` `ti-bridge.exe` (`0.39–6.15 MiB`), `exec_job_windows.go`, `reconcile-db` Pass A–Q.
- **D - YouTube acquisition, transcripts & policies.** `work areas\D - youtube.md`. 4-worker RSS + 3-worker transcripts, deduped `RSS_SYNC_FAILED`, 18/18 channels, 0 orphan videos, 0 missing YT vectors, `LIVE_STREAM_OFFLINE` +6h retry, W79 proxy + `yt-dlp` IP-block fallback (`D-125` cap=1).
- **E - Retrieval, embeddings, UI & MCP/LLM (the product).** `work areas\E - retrieval-mcp.md`. `D-122` Streamable HTTP `POST /mcp` primary + `ti-mcp.exe` stdio fallback (`< 24 MiB` target), `extra_vecs` YT+X+article recall, clickable YT deep links, zero-pollution evidence packs.
- **F - Operations, backups, resources (RAM/disk) & packaging.** `work areas\F - operations.md`. Verified `VACUUM INTO` backups, 8 zero-window native `D-123` tasks (`ti-bridge.exe` direct AtLogOn + `--exec-hidden` Job Object), legacy task cleanup, `.bridge_token` gitignore.
- **G - Working protocol, evidence, browser/verification & failure ledger.** `work areas\G - protocol.md`. `D-126`/`D-127` 4-rule Audit Loop Protocol & 2× >= 9.9/10 gate (`AUDIT_LOOP_PROTOCOL.md`/`LOG.md`), `D-119`/`D-120` sync lock, `D-123`, CRLF caps, D-001–D-109 archive.
- **H - YT errors, Channels & LinkedIn UI.** `work areas\H - YouTube error surfacing & Channels UI.md`. Error filters, status↔diagnostics parity, `retry_after` UI, `ti_watchlist_sync_status` banner, `D-129` LinkedIn tab.
- **I - X Media & Vision Intelligence.** `work areas/I - X Media & Vision Intelligence.md`. Local image cache (`data/media/x/`), Vision LLM-only smart queue (`D-114`, zero OCR, persistent 15m→120m 429 cooldown + deduped `VISION_RATE_LIMITED`), `tweet_media_fts`, native MCP `image` blocks.
<!-- WAVE72_PI_AREA_J_START -->
- **J - LinkedIn Cloud Intelligence.** `work areas/J - linkedin.md`. `D-129` free cloud LinkedIn posts + carousels (Apify `harvestapi/linkedin-profile-posts` via GH Actions → `linkedin_feed.json`, no login), seeds `nick-abraham` & `outboundphd`, Extension LinkedIn tab, Vision/FTS5/MCP (`LINKEDIN_INITIAL_PLAN.md` v1.0).
<!-- WAVE72_PI_AREA_J_END -->
