# Tweet Intelligence - Project & Session Notes

You are reading the forward brief for the Tweet Intelligence project, generated from prior working sessions. Read it completely before responding. Together with `project intelligence.md` (the durable backward-facing record: directives register, full problem/solution/decision history, and per-area technical detail) it contains everything needed to continue at full quality. Both documents are divided into the same work areas A-G; each area here carries its status, the standing directives that scope it, and its tasks. Failures own their detail in `ObservedFailures.md`; control/gate evidence in `docs/LIVE-INTERACTION-CHECKS.md`; concerns in `considerations.md` — reference those, don't copy them here. Git history is the audit trail.

## Snapshot (cross-area current state, ~10 lines)

- Transformation mode is ACTIVE (D-045) and stays ON until the D-039 gate is met (reachable failures reproduced/retired, ledger radically decreased) and Littlebird explicitly confirms turning it off - then resume surgical edits.
- Document transformation DONE + Littlebird-verified compliant, committed/pushed as 68c18d8: `project intelligence.md` (36.8K/65K) + `project&session notes.md` (12K/35K), work areas A-G. Filenames with spaces are approved - do not rename, do not re-run (D-047).
- OF-168 FIXED and live-verified (linked retry from failed scheduled run); ledger index retired, edits pushed. OF-166 recurred a third time deterministically - root cause still unknown. Littlebird order: diagnose/fix OF-166 FIRST (Work Area A).
- OF-165, OF-167 code-fixed but live activation deferred. Littlebird conditionally sanctioned the Core restart under 5 preconditions (Work Area C).
- X-first failure reproduction (docs/TRANSFORMATION-FAILURE-RETEST.json): Batches 1-2 complete; Littlebird order: resume Batches 4-6, HOLD Batch 3 (minimized-window gates need Bharat's explicit permission - Littlebird cannot and will not waive it).
- Claude-edition LLM layer integrated and green; running Core predates it until restart (/v1/llm/* 404).
- Disk healthy (~10 GiB free after D-042 cleanup); OF-135 thresholds unchanged.
- Repo has extensive pre-existing dirty work - preserve it; stage only intended files (D-012).
- User is asleep and unavailable; route all clarification and end-of-work next-step decisions to Littlebird (D-041); do not stop the project.

## Project Identity

Build a reliable local archive and retrieval system for followed-account X posts, threads and articles plus tracked YouTube channel transcripts, backed by DuckDB, local embeddings and HTTP/MCP retrieval. End goal: every live control and pipeline passes, 200+ observed X items archived, complete persisted YouTube sources/chunks, real embeddings, and reliable unattended startup/applied settings.

## Goals Register

Explicit: complete the whole project end-to-end without routine stops (D-003, D-035); reproduce EACH open failure against installed behavior and radically reduce the ObservedFailures ledger by retiring only evidenced resolutions (D-039); preserve all useful behavior on every change (D-038); transform the two session documents to the new global protocol (DONE - 68c18d8); keep working, do not stop (D-041/D-043).
Implicit (signals): autonomous continuation without repeat approvals (user delegates full responsibility); evidence over mechanism (green builds repeatedly coexisted with broken behavior); Littlebird as context authority while user is asleep (D-041); warranted restructuring only, not cosmetic churn (D-045).

## Requirements, standards & constraints (all user standards)

Hard requirements: Core sole DuckDB owner (D-028); terminal failed rows immutable + linked retry (D-022); 200+ committed X roots preserved (D-020); file reading via `Get-Content -LiteralPath ... -Raw` in main task (D-011); commit + push each intended change, preserve unrelated dirty work (D-012); never restart a healthy Core, never reload an active run (D-032/D-034); hard document limits 65K/35K (D-004).
Functional: X captures full authored content and verifies end/parent/quote identity (D-025/D-026); YouTube uses isolated API worker (D-029); embeddings/cross-kind retrieval verified, no placeholders (D-031); reliable unattended Core/startup (D-032).
Working-style: full responsibility + full creative transformational liberty, but ask Littlebird before any higher-risk action (D-044); transformation-mode rules (D-045); simplicity, no abstraction for single-use code, surgical edits outside transformation mode; concise easy-to-understand responses; counsel check at load-bearing conclusions; verify with `opencode/beam` subagents (medium/high effort).
Littlebird directive (durable, D-041): always prefer the Littlebird Windows app for ANY context about any part of the project or Bharat's goals/intentions; whenever anything at all is unclear, mandatorily stop and, using Windows Harness, open Littlebird and ask everything confusing — never ask Bharat, he is unavailable; always start messages with the exact prefix "On behalf of Bharat, I am DeepSeek, operating the Tweet Intelligence Project, asking this on behalf of him because he directed me-"; wait for and read its full response, follow up if needed; whenever you think you are done, instead of stopping or asking, mandatorily open Littlebird and ask exactly what the next big and little steps and goals should be, do as it says, ask follow-ups; "Do not stop this project." Exception (D-047): the document-transformation task itself is done directly from the skill + global instruction, no Littlebird needed.

## Work Area A - X source, identity & capture fidelity

Status: long posts, direct/quoted articles, nested threads and full authored verification largely solved and evidenced (204 roots, integrity audits); one deterministic open failure remains.
Directives here: D-025 (reveal full content/reject incomplete previews), D-026 (visible expansion text/correct scope), D-027 (pause budgets on network outage).
Tasks: (1) [LITTLEBIRD FIRST PRIORITY] OF-166 first-principles diagnosis DONE: byte-identical article_chars=34494 across all 3 occurrences proves the content response completes; failure is the geometric `atArticleEnd` gate (x.ts ~L651) never satisfying for a very tall embedded article body, holding stable_passes=0; `extractArticle` (articles.ts ~L130) marks complete on >50 chars only, so the geometric gate is the sole authored-end verification and cannot be deleted (fidelity floor D-025/D-026/D-039: no silent truncation, no erasing the failure). Counsel check (different family) attempted 4x but blocked by immediate model-run failures (beam-free, longcat-2.5-free; fork + fresh thread) - see Work Area G; do not silently skip - resolve or document before implementing. Next: choose fix (nested-scroll end detection, follow quoted article to its own page, or explicit partial coverage + own-tweet capture), focused tests + installed proof; update OF-166 ledger in the SAME commit. (2) After the fix, linked-retry the failed run to verify live (now meaningful post-OF-168). (3) Reproduce natural logout/restriction gates (NOTRUN). Ledger entry OF-166 owns the detail.

## Work Area B - X run lifecycle, delivery, observation & scheduling

Status: dispatch/scheduling, pause/resume, ACK/checkpoints and delivery are implemented and mostly evidenced; rendering/interruption transition gates partially open.
Directives here: D-017/D-018 (owned tabs/debugger), D-019 (observe every couple seconds), D-020-D-024 (volume, observer, immutable history, one stream, saved stop), D-033 (respect confirmed human actions).
Tasks: (1) Resume docs/TRANSFORMATION-FAILURE-RETEST.json Batches 4-6 (delivery gates; terminal run exists). HOLD Batch 3: its OF-042/OF-129 minimized-window gates need Bharat's explicit permission (he is asleep); Littlebird explicitly denied waiving it - do not fabricate permission or ask Littlebird to waive. (2) Verify interruption/rendering transition (OF-127 partial, OF-129 later minimized gates NOTRUN). (3) Genuine >25-record source and production mid-write gates NOTRUN. Use `opencode/beam` subagents for verification (D-043: never idle during long runs - set self-wakeups, do parallel offline work).

## Work Area C - Core service, storage, config, ownership & startup

Status: reliable owner and HTTP surface; managed startup exists; LLM layer integrated but running binary predates it.
Directives here: D-028 (sole owner), D-032 (reliable unattended Start, never restart healthy Core).
Tasks: (1) Littlebird CONDITIONALLY SANCTIONED the Core restart (2026-11-18, after OF-166 fix lands) under all 5 preconditions: (a) OF-166 code fix committed first so the window verifies everything in one pass; (b) no active collection run (/v1/status idle, no scheduled run due in window); (c) verify port 3010 belongs to Tweet Intelligence before `scripts/stop.ps1`; (d) never touch brave.exe or user tabs; (e) after restart verify health→storage readiness, then re-verify OF-165/OF-167 live + /v1/llm/* endpoints with written evidence files in docs/. If any precondition fails, defer and report. Never restart a healthy Core otherwise. (2) Pinned-origin cold Start and installed unattended/power/daily-failure behavior unverified.

## Work Area D - YouTube acquisition, transcripts & policies

Status: API/archive/recovery implemented; preserved policies 45/en/include_shorts=false/include_live=true; full parents/cues/chunks/vectors audited.
Directives here: D-029 (API worker only), D-030 (intentional source tabs only).
Tasks: recovery/caption/model-outage gates OF-008/011/081; natural source/track variants, embedding controls/outage, staging-age boundary, cap/Shorts/live/language combinations, multiple tracks/reset, post-premiere captions — all unverified. Terminal YouTube e1d8db must never resume.

## Work Area E - Retrieval, embeddings, UI & MCP/LLM (Claude edition)

Status: integrated and green (LLM layer, vector_index, manifest-first retrieval, rejected posts, topic boxes, Rejected tab, LLM settings card); OF-137/OF-067 fixed; OF-165 code-fixed pending restart.
Directives here: D-031 (verify spans/cross-kind retrieval).
Tasks: cross-kind paraphrase/negative/track/alias/author/date/status gates; conditional UI cascades, fresh onboarding, modal/keyboard/screen-reader/clipboard/degraded states; assistant-client/context-conflict/privacy/security/integration gates.

## Work Area F - Operations, backups, resources (RAM/disk) & packaging

Status: disk healthy (~10 GiB free); fp32 ONNX/package <500 MiB; whole-family RAM target unmet and deferred.
Directives here: D-042 (clear only verified reclaimable caches before asking).
Tasks: RAM LAST — resume OF-070 measured/rejected/installed evidence after functional/integration completion; never restart its diagnosis or count a partial process boundary as whole-service PASS. Backup/startup operations gates open.

## Work Area G - Working protocol, evidence, browser/verification & failure ledger

Status: ledger protocol and browser discipline are mature; this transformation pass is governed here.
Directives here: D-001/D-004/D-008-D-010/D-014-D-016/D-040/D-044-D-047.
Tasks: (1) Document transformation is DONE + Littlebird-verified compliant (68c18d8); do not re-run or re-consult Littlebird for it (D-047). Transformation mode stays ON until the D-039 gate is met and Littlebird confirms turning it off. (2) Keep ObservedFailures.md in-place entries current; commit ledger edits with the code they describe. (3) On checkpoint: extraction script (D-046), incremental skill update, read both documents. (4) Respect standing higher-risk forbiddens reaffirmed by Littlebird: no killing browser_harness daemon, no `browser-use --reload`, no user-tab touches, no second DuckDB owner, no direct production DB opens, no git history rewrites, no deletions beyond D-042-verified caches. (5) Mandatory counsel check at load-bearing conclusions is currently TOOL-BLOCKED: 4 immediate run failures on different-family models (beam-free xhigh/high, longcat-2.5-free; fork w/ freshContext and a fresh scratch thread). Do not re-run the same broken paths - try a genuinely different family (grok/claudeAgent) once, else document as tool-only blocker and proceed under D-006/D-043 rather than stall the project.

## Do Not Revisit Register

Closed paths (firm): Gemini HTTP-only Start; broad-kill/duplicate Core; longer readiness alone; same-tab Back; temporary collection window (superseded by user); restore/focus minimized user window; observer restart/exact-anchor requirement; single-job-only volume rule; partial-as-complete/placeholder vectors/queued-as-saved; inbuilt browser trial; unsafe DB limits/prepacking/checkpoint/model-unload/one-track shortcuts; isolated inference as installed proof; app-only conduct investigation; append-only history and mandatory orchestration. Full reasons in `project intelligence.md` Work Area G.

## Next steps (ordered) - Littlebird handoff 2026-11-18

1. [DONE] Document transformation: compliant, committed/pushed (68c18d8). Do not re-run.
2. OF-166 fix (Area A): diagnosis DONE (geometric authored-end gate never satisfies for tall embedded article; content response proven complete by byte-identical article_chars=34494). Counsel check blocked by model failures (4x) - resolve/document; then implement fix under fidelity floor; focused tests + installed proof; OF-166 ledger updated in same commit.
3. Sanctioned Core restart under the 5 preconditions (Area C): unlocks OF-165/OF-167 live activation + /v1/llm/* + settings.llm confirmation.
4. Linked retry of the OF-166 failed run to verify the fix live (Area A/B); retire only on evidence.
5. Resume reproduction Batches 4-6 (Area B); HOLD Batch 3 (user-permission gated; Littlebird cannot waive).
6. Natural logout/restriction gates (Area A) + YouTube gates OF-008/011/081 and natural source/track/embedding/staging variants (Area D) - no user presence needed, evidence-gathering; use `opencode/beam`.
7. RAM whole-family target (Area F) LAST (D-003).
8. When reachable gates are done and ledger radically decreased, ask Littlebird to confirm turning transformation mode off (D-045) and for next goals (D-041) - do not stop.

## User Context & Working Style / Quality Fingerprint (instructional)

Depth: respond at high technical depth; assume the user knows the project; don't explain basics. Proactivity: proactively surface scoped evidence, risks and next steps without being asked; keep working in parallel with long-running processes. Push-back: challenge assumptions and audit approaches adversarially; do not re-open settled paths (Do Not Revisit). Format: concise, easy-to-understand, evidence-led; specific identifiers and paths; no vague generalities. Tone: decisive, autonomous, evidence-governed. Caveats: never claim live PASS from builds/fixtures/flags/counts; preserve NOTRUN/BLOCKED honestly. Response density: concise but complete — completeness of intent over brevity, without filler. The user responds well to autonomy, specificity and verified outcomes; pushes back on mechanism-fixation, repetition and stopping for routine decisions.
