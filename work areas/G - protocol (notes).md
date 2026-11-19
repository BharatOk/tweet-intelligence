# Work Area G - Working protocol, evidence, browser/verification & failure ledger (Project & Session Notes)

Owning file for Area G's live state and next actions. Definition: `work areas/G - protocol (intelligence).md`.
Mechanics: `docs/WORKING-PROTOCOL.md`. Root: `project&session notes.md`.

## 1. Project identity (area)

How the work is governed and verified: the failure ledger, the evidence bar, browser discipline, the advisor protocol and the two project documents. Its own success criterion is its disappearance - a near-empty ledger and a session that never asks him a settled question.

## 2. Goals register (area)

**Explicit:** the ledger collapses because failures stop happening (D-048/D-049); installed behaviour is the only proof (D-008/D-039); documents goal-level with both required subsections per area (D-004); named-file commits (D-012); one batched advisor prompt, Littlebird only, default mode (D-050/D-056/D-063); his word outranks the advisor (D-064); operational decisions are the agent's (D-062).
**Implicit:** he evaluates whether the project moves, not whether the process is tidy; "evidence" must be something he could check himself; a hedged success erodes trust more than an honest NOTRUN; the record must survive him being away for days.

## 3. Current state

- **PASS - protocol, ledger mechanics, browser discipline and the two-document structure** are in force; both documents now carry per-area owning files with the two required subsections (this restructure, 2026-11-18).
- **PASS - verification instrument per claim:** live HTTP, live MCP over SSE, real-feed capture sweep, and quota-free rehearsals on backup copies.
- **PARTIAL - ledger:** 174 entries - 108 FIXED, 53 PARTIAL, 10 Merged, 2 DEFERRED, 1 OPEN (OF-094). Recounted 2026-11-19 from the authoritative status column; the old 90/70/2-OPEN figures were stale. It has not collapsed for the right reason yet (FIXED status alone is not "gone because code") - that needs the verification sweep below; the newest roots (OF-177/178/179/180) are fixed and live.
- **IN PROGRESS - the ledger verification sweep (separate record, zero status mutation).** `docs\LEDGER-VERIFICATION-EVIDENCE.md` (commit `ff53b7f`): live HTTP non-repro probes against the **installed Core/dist** now spans **9 batches / 31 frozen-denominator rows** with fresh installed-build non-repro (OF-011, 023, 028, 037, 041, 050, 054, 055, 057, 062, 068, 073, 074, 075, 076*, 077, 079, 083, 085, 087, 088, 137, 145, 152, 165, 167, 169, 171, 172, 173, 174; *OF-076 = MCP-surface PASS with a named REST cross-kind-duplicate residual) plus 2 re-execution instruments PASS (`agent_loop_check.py`, `segment_retrieval_check.py` — their named rows OF-176/179 are added-since-baseline, NOT in the frozen 157, so recorded as behavioural evidence only, never counted toward "half") and the **counsel rider RESULT** (backup window 342.1 s under queue load vs 414.2 s baseline, −17.4%, exit 0, 8 tables/1315 tweets verified — closes Littlebird's 414s verification). Honest residuals: OF-051 NOT PROVEN (REST tweet shape has no date field), OF-038 NOT PROVEN (no live per-member semantic scores), OF-107 DEFERRED (browser-bound Diagnostics UI). Exact requests/responses in that file; partition by dependency (HTTP/MCP/diagnostics/LLM rows NOW during drain; embedding/vector rows after the one production `backfill-embeddings`; browser-bound X/UI rows in the soak window; calendar/unattended rows across the ~7-cycle window). **This is a start, not the ">= half collapsed" claim** — no ledger status was changed, no `ObservedFailures.md` edit, no second DB writer, Core health unchanged afterward.
- **NOTRUN - the absence-of-noise test itself.** The standing risk remains a green build being read as a fix.
- **Live advisor state:** Littlebird only, default mode, one batched prompt per exchange, new chat when long. Claude removed permanently; the prompt at `%TEMP%\opencode\claude_msg.txt` is cancelled and never sent.

## 4. Requirements, standards & constraints

**Hard requirements:** written reproducible evidence for every PASS; NOTRUN/BLOCKED preserved; in-place ledger edits with stable IDs; documents inside 65,000 / 35,000 chars with per-area sections; explicit-path commits.
**All user standards**
- Ledger read for patterns, never worked row by row (D-049).
- A fix is real only when installed behaviour changes and the failure stops accruing (D-008/D-039).
- Never claim live PASS from builds, fixtures, flags or counts.
- Read a requested file whole in the main session (D-011).
- Stage named files only; never mass-stage CRLF noise (D-012).
- Browser: one command stream; his `x.com/home` tab untouched; owned tabs only; one "Allow remote debugging?" per workday (auto-clicked, never manual); timeouts >= 900000 ms; never kill Brave or `browser_harness`; never two concurrent browser-use invocations; never retry a timed-out Allow wait.
- Advisor: Littlebird only, default mode, one batched prompt, new chat when long; Claude never consulted.
- Counsel check at load-bearing conclusions before implementing; `opencode/beam` for verification.
- Both documents divided by work area, two required subsections detailed, one home per fact.
**Functional:** ledger fields per entry; a verification instrument per claim; compaction recovery; daemon-preserving browser operation.
**Non-functional:** no noise, no repeat approvals, no repeated diagnosis; his time outranks ceremony.
**Non-negotiables:** no green build as a fix; no unproven PASS; no erasing an untested failure; no settled question to him; no cancelled Claude prompt.
**Soft preferences:** measured trade-off over unmeasured constant; named residual risk over polished claim.

## 5. Decisions log (area)

- **Ledger is a symptom list, not a plan.** 174 rows is evidence about code quality. Firm (D-049).
- **Installed behaviour is the only proof.** Green builds coexisted with broken capture. Firm (D-008/D-039).
- **Bharat outranks Littlebird.** He is the principal; she holds context only where he has not spoken. Firm (D-064).
- **One advisor, one batched prompt, default mode.** Quota and coherence. Firm (D-050/D-056/D-058).
- **Documents goal-level; detail in owning files.** Both were at their ceilings and he asked for no whackamole. Firm (D-004/D-049).
- **Operations belong to the agent.** He refused them explicitly. Firm (D-062).

## 6. Do not revisit register

- Working the ledger row by row. Hard no.
- Build/fixture/flag/count presented as live proof. Hard no.
- Erasing or omitting an untested failure. Hard no.
- Mandatory orchestration / delegation-only execution. Hard no.
- Claude as advisor or endorser; the cancelled prompt. Hard no.
- Asking him a question the documents or Littlebird already answer. Hard no.
- Killing Brave or `browser_harness`; `browser-use --reload`; touching his tabs. Hard no.
- Mass-staging the tree; rewriting pushed history. Hard no.

## 7. Open questions & next steps

1. **Drive the ledger toward emptiness for the right reason** - generators removed, not rows retired.
2. **Keep residual NOTRUN classes visible** (minimized-window rendering, interruption mid-write, >25-record source, production mid-write, packaging) and exercise them only when it costs him nothing.
3. **Keep the document split honest** - root registers plus seven per-area owning files, all inside budget.
4. **Compaction protocol** on every checkpoint: extraction script (D-046), incremental skill update, then read both documents.
5. **Advisor hygiene** - one batched prompt, default mode, new chat when long, never technical questions (his 2026-11-18 directive: technical decisions are the agent's).
6. **Transformation-mode exit** - when the ledger has collapsed for the right reason, ask Littlebird to confirm turning it off (D-045) and for next goals (D-041). Do not stop.
7. **Test commands that work here:** backend `.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"` redirected to a file (never piped through `Select-Object -Last N`); extension `.\node_modules\.bin\vitest.cmd run --config config/vite.config.ts` from the repo root. Concurrent-writer test (D-063 gate): `PYTHONIOENCODING=utf-8 .venv\Scripts\python.exe -m pytest tests/unit/test_index_signature.py -v` -> `3 passed in 1.57s` (in-memory DB, production DuckDB never opened; pytest installed to `.venv` as environment-only).
8. **Ledger-sweep sequencing counsel — FINAL (2026-11-19): 8.8/10 as written, 9.6/10 with the correction applied (cleared to implement) + denominator freeze.** Counsel agreed the denominator freeze is necessary but NOT the whole next action; its applied bundle: (a) freeze the denominator quickly from the committed baseline as an integrity prerequisite; (b) deliver the 5c refs-judgment packet + refresh the quota/agy-vs-hydrogen packet — the only exit gate with unbounded human latency; (c) partition the ledger by drain dependency and start live non-repro NOW on non-embedding-class entries (X/lifecycle/Core/YouTube/startup/UI/RAM), deferring ONLY embedding-class rows to after the production `backfill-embeddings` (BIG STEP 3); (d) do NOT substitute retrieval "little steps" (queue-staleness audit, memory-answer baseline) as the main action — they are read-only measurements on an already PASS-evidenced surface. **The correction (what lifts 8.8 to 9.6):** reframe the provider ask as hydrogen-steady-state vs agy-for-bulk, include a 10-vs-10 description-quality comparison + an embeddings-untouched check, and state the choice applies to daily runs AFTER the drain; asks #1 (quota/spend) and #6 (daily provider) have effectively merged — ask once, never twice. **Counsel's uncertainty resolved then discharged:** at counsel time the 7 Bharat-only asks existed ONLY on the wakeup list (root task 7 / exit-plan §6), so the unbounded-latency condition held. Since then they were written up ONCE in `docs\BHARAT-ASKS-PACKET.md` (commit `cb9a700`, 5c refs-judgment primary, quota #1 closed by events, provider #3 the final small decision). The packet is committed as the "surfaced once" record; **CONFIRMATION (2026-11-19): it WAS surfaced to Bharat in chat — verified from the session DB, assistant message seq 66338 at ~08:07Z, containing the verbatim "I've been deferring the one thing only you can do... One thing I need your judgment on (this is the only exit condition I can't satisfy)" + the 5c refs-judgment question.** The gate is DELIVERED; do NOT re-ask (ask-once rule) — only await his answer. The earlier "still to confirm" flag was stale and is retired. **Denominator baseline pinned (no ledger status changed — no re-classification gaming):** `3cdde75` (D-048-era, 2026-11-18 11:29) = 169 rows / 79 FIXED; `95e3542` (2026-10-16) = 133 / 57; `11d6906` = 171. **Frozen artifact committed `15acaac`: `docs\LEDGER-DENOMINATOR-FROZEN.json` — 157 generation-class rows (Merged/DEFERRED excluded; uppercase-MERGED casing bug fixed).** 5 IDs added since baseline (OF-175/177/178/179/180, all FIXED); OF-181/182/183 are detail-section entries, not summary rows; live ledger 174 (108 FIXED/53 PARTIAL/1 OPEN OF-094). Freeze EXCLUDES quota stalls, permission gates and pre-fix runs. Detail in `docs\TRANSFORMATION-EXIT-PLAN.md`.
9. **Quota/spend resolved by events; one-pager refreshed and re-presented.** The stale pre-AGY `docs\QUOTA-ONE-PAGER.md` (314 boxes pending / 11 done, "40-day wait", paid-key ask) was rewritten 2026-11-19 (commit `cb9a700`): drain is **FREE via `agy`** (no paid key; all text done, ~130 boxes pending / ~197 done at refresh, gate open, `needs_attention` 0), so ask #1 (spend) is closed by events and never re-asked. Packet now frames hydrogen-steady-state vs agy-for-bulk daily runs AFTER the drain (recommendation: agy for spikes, hydrogen steady-state) in `docs\BHARAT-ASKS-PACKET.md` #3. **Embeddings-untouched check VERIFIED FROM CODE (counsel correction):** every vector comes from `engine.embed_chunks` with local `all-MiniLM-L6-v2` (`FLOAT[384]`); the LLM provider only writes text `description`/`facets` via `call_llm`/`parse_detailed`, then embedded locally (`backend\tweet_intelligence\llm_queue.py` `_embed_lines`, `_store_ai`, `embed_catchup`) — provider swaps never touch the vector space. **10-vs-10 description-quality comparison NOT done** (flagged honestly in the packet); reversible default, not a gate.
10. **Continue the ledger verification sweep** from `docs\LEDGER-VERIFICATION-EVIDENCE.md`: HTTP-verifiable rows (MCP tool surface, ranking, manifest honesty) during the drain; embedding-class rows after the one production `backfill-embeddings`; browser-bound rows in the soak window; calendar/concurrency rows across the ~7-cycle window. Re-execute each row's ORIGINAL failure condition against the installed build (instruments: `agent_loop_check.py`, `drain_dry_run.py`, `empty_index_window_check.py`, `queue_load_backup_window_check.py`, `segment_retrieval_check.py`) — never fabricate passes. **Counsel rider DONE 2026-11-19:** `queue_load_backup_window_check.py` on a scratch copy of the verified backup (stub model, never production) re-measured the backup window under queue load at **342.1 s vs 414.2 s baseline (−17.4%, no stretch)**, backup verified 8 tables / 1315 tweets, exit 0 (`calls_during_window:1` — light load, recorded honestly). Closes Littlebird's 414s verification; holds no gate. **Sweep progress:** 31 frozen rows now have a fresh installed-build non-repro in `docs\LEDGER-VERIFICATION-EVIDENCE.md` (Batches 1-9), incl. OF-073 acceptance-CLI default-NOTRUN PASS, OF-172 retry-delay parser PASS (2m→120s, 1h30m→5400s, "retry in 3m20s"→200s), OF-054 IANA rejection PASS, OF-037 backed-coverage PASS, OF-068 per-run error dedup PASS (0 duplicate identities across 7 multi-error runs), OF-087 scoped-warning PASS (8/8 channels with retained errors keep full-success time), OF-174 0 stale spill dirs, OF-076 MCP-surface PASS with a named REST cross-kind-duplicate residual, OF-085 228/228 cues, OF-055 no `@` artifact (19 tools), OF-062 exact-handle resolution (0 cross-leak); OF-107 deferred (browser-bound), OF-051 NOT proven, OF-038 NOT proven (no live per-member semantic scores). Still well short of half of 157; do not claim exit. Then aggregate into the exit-plan §1 condition-3 evidence pack before asking Littlebird (condition 8).

## 8. User context & working style (area)

He speaks in standards ("does this replace me opening X?", "this one visible bug implies many more similar uncaught mistakes") and expects them translated into invariants. Feedback challenges a claim rather than specifying a feature. He accepts a plainly stated NOTRUN and rejects a hedged PASS. He has no patience for process theatre or repeated questions.

## 9. Quality fingerprint (area)

- Judged by whether the record matches reality, not by how complete it looks.
- Depth: ledger mechanics, evidence scope, CDP/browser behaviour, compaction recovery, git hygiene.
- Proactivity: name the lie class before it is asked about; state residual risk unprompted.
- Push-back: no ceremony, no repetition, no green-as-proof.
- Format: exact ids, paths, counts, run ids.
- Tone: blunt, specific, low ceremony.

## 10. What "Done" looks like to him & how things are supposed to work

He never watches this work; he only sees its absence of noise. The ledger is near-empty and what remains is an honest NOTRUN with a named reason. Failures stop accruing because the code stopped generating them, not because rows were closed. Nothing tells him a comfortable lie and nothing asks him to re-approve settled work. No session stops to ask him a question Littlebird can answer, and none spends his time re-deriving what the documents hold. When he looks, the record of what was tried, proven and left open is short enough to read and specific enough to trust. Failures to him: a green build presented as a fix, a test suite presented as live proof, a ledger ground row by row for months while the underlying code stays the same.
