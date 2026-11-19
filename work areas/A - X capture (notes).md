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
