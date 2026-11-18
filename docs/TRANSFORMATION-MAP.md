# Transformation map

The whole-codebase plan Bharat asked for: per file, **rebuild / keep / delete**, with
the reason and the failures the decision removes. Ordered by his directive — **A X
capture, B run lifecycle, the `research.py` answer path, the brief surface, D YouTube,
F last**.

Written 2026-11-18. Living document: verdicts are added area by area as each file is
read whole, and the accounting at the end is updated with them.

## The bar

The ledger holds **176 root causes under 87 headings**. 75 of the 87 headings are
`PARTIAL`, 7 `FIXED`, 3 `OPEN`, 2 `DEFERRED`. Bharat's bar for this map: **at least
half of them — 88 root causes — disappear because the code stopped generating them**,
not because a ticket was closed. So every verdict below names the failure class it
removes, and §7 keeps the running count. A verdict that removes nothing is a verdict
that should have been "keep".

## The method

1. Read the file whole. Not a grep, not a summary.
2. Name the **pattern** in it that generates failures, not the individual bugs. A bug
   is fixed once; a pattern regenerates.
3. Decide: **rebuild** (the pattern is structural and the file's contract changes),
   **keep** (the file's contract is right; defects are local), **delete** (nothing
   depends on it, or a duplicate owns the job).
4. Say what the rebuild must do differently, in one paragraph a reviewer can reject.

The rule I am holding myself to: **no verdict may rest on a file I have not read
whole in this session.** Where I have not read it yet, the entry says so instead of
guessing.

---

# Area A — X capture

## A.0 Inventory

| File | Lines (KB) | Job |
|---|---|---|
| `extension/src/worker.ts` | 1,720 (94) | service worker: preflight, alarms, message dispatch, the X collection state machine, detail-extraction orchestration, recovery |
| `extension/src/content/x.ts` | 1,397 (71) | DOM: account/challenge detection, timeline collection, detail navigation and extraction |
| `extension/src/api.ts` | 24 KB | typed Core client |
| `extension/src/outbox.ts` | 9 KB | IndexedDB batch outbox + replay |
| `extension/src/detailResponse.ts` | 5 KB | detail response normalisation and failure shaping |
| `extension/src/content/{extract,threads,articles,network,selectors}.ts` | 11/6/6/5/5 KB | extraction primitives |
| `extension/src/ui/*` | ~250 KB | React app (Library, Settings, Brief, Diagnostics, Overview) |

Ledger coverage: **51 of 87 headings** name X-capture concerns, 44 of them not fully
fixed. This is the largest cluster in the project and the reason it is first.

## A.1 `worker.ts` — REBUILD (the collection state machine only)

**Read whole, 2026-11-18.**

What it is: one 1,720-line module that owns six unrelated jobs — the preflight/15-minute
retry engine, the native-host launcher, the outbox loopback, alarm dispatch, the
`handleMessage` switch (13 message types, ~700 lines), and the X collection state
machine `collectXRun` with its pause/resume/cancel protocol and the six-stage detail
dispatch recovery.

### Pattern 1 — four persistence surfaces, no single source of truth

The run's progress lives simultaneously in **`chrome.storage.local` checkpoints**
(`x_resume_<run>`, `x_owned_run_<run>`, `x_focus_cancelled_<run>`), **IndexedDB**
(the outbox), **Core's run row** (status, counts, errors) and **the content script's
in-memory DOM state**. Nothing joins them transactionally, and the worker is
responsible for keeping them agreeing by hand — in `recordAcknowledgedXBatch`,
`validXCheckpoint`, `recoverInterruptedXCollectors`, and the `X_BATCH` handler.

Every ledger entry in this cluster is a divergence between two of those surfaces:

- OF-040 *queued delivery falsely counted saved / replay counter inflation* — the
  outbox and the run counts disagree.
- OF-106 *root checkpoint could precede descendant commit* — the checkpoint is written
  before the commit it describes.
- OF-121 *retained partial capture is incorrectly a completed checkpoint* — the
  checkpoint records completeness the batch did not have.
- OF-104 *permanent rejected outbox replay* — IndexedDB retains what Core rejected.
- OF-105 *dead service worker continuation missing* — the only continuation state is
  in a surface that a worker restart can lose.
- OF-066 *successful X receipt hides missing semantic indexing* — Core's row says
  saved; the index says otherwise; nobody reconciles.

The rebuild must make **one durable journal per run** the only source of truth, with
each batch transition (reserved → retained → submitted → acknowledged → committed)
appended as an event carrying the ids it covers, and every other surface derived from
it. Resume then replays the journal, not a hand-maintained checkpoint object.

### Pattern 2 — the dispatch path identifies stages, not causes

`EXTRACT_X_DETAIL` walks `create_tab → verify_collection_window →
enable_background_rendering → wait_for_load → navigate_detail → read_loaded_tab →
initial_send → wait_for_replacement_document → inject_content_script → retry_send →
reload_source_loading → inject_after_source_reload → send_after_source_reload →
response_validation`, carrying the stage name in a string and throwing `Error`s whose
message embeds the code. OF-166 (*dispatch timeout during `initial_send`*) is a whole
failure class created by this shape: the reader learns where it died and nothing about
why.

The rebuild must make dispatch return a **typed outcome** `{ok | {code, stage, cause,
retryable, evidence}}` and drop the string protocol, so an operator sees
`detail_tab_never_mounted` rather than `initial_send`.

### Pattern 3 — "no acknowledgement" is treated as success

Cleanup, `STOP_X_COLLECTION`, `setCollectorPaused` and the tab-removal paths swallow
failures (`catch { /* Already closed. */ }`), and the `finally` block deletes the
collector from `activeXCollectors` regardless of whether the content script ever
acknowledged the stop. OF-129 (*native focus gap during worker recovery*), OF-123
(*observer access loss and paused-run continuation*) and OF-116 (*explicit Resume
retains earlier debugger cancellation*) are this pattern.

The rebuild must distinguish **stopped**, **stopped-unacknowledged** and **lost**, and
never report the third as the first.

### Pattern 4 — a god switch

`handleMessage` is ~700 lines of 13 cases with per-case trust checks duplicated at the
top. The trust boundary (OF-097, OF-150: *X runtime capture requests lack sender/run
ownership*) is re-implemented per message type and was wrong in at least one of them.

The rebuild must put the sender/run/ownership check in **one gate** in front of the
switch, so a new message type cannot be added without passing it.

### Delete: the dead dispatch branch

Lines **1,220–1,304** (`if (source === 'all' || source === 'x') { ... chrome.tabs.query ...
sendCollection ... }`) are unreachable: `source === 'all'` returns at 1,170 and
`source === 'x'` returns at 1,217. It is a second, older collection-dispatch path that
nothing calls — and it is the only place that still `chrome.tabs.update(..., {active:
true})`, i.e. the exact "steal the user's window" behaviour OF-042 exists to prevent.
Deleting it removes a class of future regression and ~85 lines of confusion.

### Keep, do not rebuild

- `runPreflightCheck` (15-minute retry engine) — small, pure-ish, driven by explicit
  statuses; its failures (OF-099, OF-127) are environmental, not structural.
- `startBackendThroughNativeHost` — a thin native-messaging call with typed errors.
- `withTimeout` with pause-aware budget — correct idea, tested.
- `recordAcknowledgedXBatch`'s *rules* (only a complete bundle advances the cursor) —
  the rules are right even though the surface is wrong; carry them into the journal.

### Failures this verdict targets

OF-002, 005, 021, 040, 042, 043, 047, 066, 097, 104, 105, 106, 116, 120, 121, 123,
127, 129, 136, 150, 157, 166, 168, 175 — 24 root causes, 21 of them not fully fixed.

---

# Area B — run lifecycle

## B.0 Inventory

| File | Lines | Job |
|---|---|---|
| `backend/tweet_intelligence/core.py` | **3,167** | app factory, all HTTP routes as closures, the YouTube pipeline, the status payload |
| `backend/tweet_intelligence/scheduler.py` | 752 | schedule eligibility, run state machine, background runner, recovery |
| `backend/tweet_intelligence/repository.py` | 1,147 | every SQL read/write, run rows, error rows, receipts |
| `backend/tweet_intelligence/db_owner.py` | 506 | the sole connection, transactions, `HEAVY_WORK`, backup |

(The 2,915 figure in my earlier inventory was stale; the file is 3,167 lines.)

## B.1 `core.py` — REBUILD the structure, keep the contracts

**Read whole, 2026-11-18.**

What it is: one module that creates the FastAPI app and then defines **every route as a
closure inside `create_app`** — runs, ingestion, content chunks, channels, transcripts,
errors, settings, backups, diagnostics, search — plus the entire 450-line YouTube
pipeline and the 180-line status payload. Nothing is importable without building the app.

### Pattern 1 — routes as closures in a 3,000-line factory

Every handler reaches state through `app.state.*`, and every handler is only reachable by
constructing the whole application. That is why `test_api_core.py` is 1,337 lines: the
only way to test one route is to boot everything. The cost is not style, it is defect
turnover — a route bug cannot be reproduced without the full harness, so route bugs
accumulate faster than they can be pinned.

The rebuild must split handlers into routers by domain (runs, ingestion, channels,
settings, diagnostics, search), each taking its dependencies explicitly, and keep
`create_app` as assembly only.

### Pattern 2 — the status payload asserts things it does not know

`read_status` does six jobs in one function (disk, DB, per-source state, attention count,
schedule, assembly) and then returns **hardcoded** `"pending": 0` and
`"pending_outbox_count": 0`. Those are not measurements; they are constants that will read
zero while a real outbox drains. This is the exact lie surface Bharat named, sitting on the
most-read endpoint in the app.

The rebuild must compute every counter from one query or report it as unknown, and must
never emit a zero it did not read. OF-167 was a miscount in this function; the constant
zeros are the same class waiting to be noticed.

### Pattern 3 — two independent "what happened" computations that must agree by hand

`read_status` derives per-source state from `active_runs` + `latest` (a 20-line cascade of
`if "running" … elif "paused" … elif "partial" …`). `run_youtube_pipeline` separately
derives each channel's status from `scope_success` / `full_success` / `previous_warning`
across a 25-line block with five boolean clauses. Neither reads the other. Every delivery
defect in the ledger is a disagreement between two surfaces like these: OF-040 (queued
counted as saved), OF-121 (partial recorded as a complete checkpoint), OF-066 (Core says
saved while the index says otherwise).

The rebuild must have **one** state derivation per run, computed from the run row plus its
receipts, consumed by both the channel record and the status payload.

### Pattern 4 — the atomicity core is 270 lines with two receipt checks and a nested transaction

`commit_x_envelope` is the single point where capture becomes durable. It looks up the
batch receipt twice — once before embedding and again inside the transaction — calls
`BEGIN TRANSACTION` inside `db.transaction()`, and issues manual `ROLLBACK` in three
places. The double check is *correct* (it is what makes replay safe) but the structure is
what makes it fragile: a future edit that adds one early return can acknowledge without
committing.

The rebuild must express the whole thing as one transaction function with a single
receipt check, so "acknowledge only after commit" is structural rather than remembered.

### Pattern 5 — the YouTube pipeline lives in the HTTP module

450 lines of discovery, per-video subprocess, embedding, a transaction retry loop, cooldown
arithmetic and a five-branch error taxonomy sit inside `core.py`. It is the largest
untestable unit in the backend and it is not an HTTP concern.

The rebuild must move it to its own module with the pipeline's inputs as arguments, leaving
`core.py` with a thin route that calls it.

### Keep, do not rebuild

- The response envelope (`success_response` / `error_response`) — one shape, used everywhere.
- `_LocalOnlyMiddleware` — the trust boundary is right, including the pinned extension origin.
- `verify_bounded_body` and the 128 KiB limit.
- `log_error`'s two-tier fallback (run row, then `data/errors.log`).
- `commit_x_envelope`'s **contract**: CPU work before the lock, one commit, acknowledgement
  only after it. Carry the rules into the rebuild.
- The lifespan ordering — schema, thread repair, index warm, derived columns, scheduler,
  then serve. That ordering is a product feature and was fixed on purpose.

### Failures this verdict targets

OF-019, 040, 066, 106, 121, 167 — 6 root causes, none of them fully fixed. Smaller count
than Area A because most Area B failures live in the extension's state machine, not here;
this file's job is to stop *lying* about what the extension delivered.

### B.2 `scheduler.py` — REBUILD the run finalizer, keep the schedule arithmetic

**Read whole, 2026-11-18.**

What it is: DST-aware schedule eligibility (`is_schedule_due`, `get_next_scheduled_time`),
pre-attempt date persistence, pause/resume/cancel, X deadline expiry, and
`complete_youtube_run` — the loop that drives a YouTube run to a terminal state.

### Pattern 1 — terminal truth is computed from counters, not from item state

`complete_youtube_run` ends with:

```
has_errors = bool(errors or summary.get('errors') or summary['transcripts_failed'] or summary['gaps_detected'])
status = ('partial' if summary['transcripts_completed'] else 'failed') if has_errors else 'success'
```

A run where every video was skipped as `live_pending`, or where the channel list was empty,
satisfies none of those and reports **success**. Terminal status is inferred from four
aggregated integers instead of read from what actually happened to each item. This is the
same lie class as OF-121 (partial recorded as complete) and it is one line away from
producing it again.

The rebuild must derive terminal status from the item ledger — completed / failed /
skipped-with-reason — and refuse to emit `success` when nothing was completed.

### Pattern 2 — three nested loops, a `continue` that re-enters a transaction

```
while True:                      # re-run the pipeline for newly queued channels
  result = pipeline(...)
  while True:                    # settle the queue
    while paused: sleep(0.25)
    with db.transaction():
      if paused: continue        # re-enters the transaction
      ...
      if pending: break          # back to the outer loop
```

The control flow that decides "done", "run again", and "still paused" is spread across
three loop levels and one `continue` that re-acquires the transaction. Every interruption
defect in this area has to be reasoned about against this shape.

The rebuild must make the run a single loop over an explicit queue with one exit per
condition, so "did this run finish, and why" is answerable by reading ten lines.

### Pattern 3 — recovery does three jobs in one pass

`recover_interrupted_runs` marks X runs paused, marks YouTube runs `worker_lost`, then runs
a global `UPDATE videos SET transcript_status='pending' WHERE transcript_status='fetching'`.
The last one is right but it is a whole-table side effect inside a function whose name
promises run recovery.

The rebuild must separate "reclassify runs" from "re-eligible orphaned items", so each can
be tested and reasoned about alone.

### Keep, do not rebuild

- `is_schedule_due` / `get_next_scheduled_time` / `get_today_date_in_tz` — the DST handling
  is correct and hard-won; do not touch it.
- Pre-attempt date persistence **before** the run row (the guarantee that a crash keeps the
  date consumed) — correct and load-bearing.
- `pause_run` / `resume_run`'s pause-time accounting (`paused_ms`) and the
  `recovery_required` rule that a user pause is never auto-resumed — correct, and OF-116's
  fix lives here.
- `expire_overdue_x_runs`'s 90-second renewal window — correct; it stops a lost worker from
  inheriting an offline exemption forever.
- `stop_background_runner`'s drain-then-close ordering — correct and load-bearing for the
  owner's exclusivity.

### Failures this verdict targets

OF-105, OF-116, OF-121, OF-066 — 4 root causes. OF-105 (dead worker continuation) and
OF-116 (resume retaining cancellation) are *partly* fixed already; the rebuild is what makes
them stay fixed.

*Not started. Protected under D-063 until the brainstorm clears.*

# The brief surface

*Not started. `brief.py` (360), `brief_routes.py` (44), `/v1/brief`.*

# Area D — YouTube

*Not started. `rss.py` (521), `youtube_worker.py` (397), `channels.py` (344),
`transcripts.py` (107), `indexing.py` (75).*

# Area F — UI

*Not started.*

---

# 7. Accounting

| Area | Verdicts | Root causes targeted | Not fully fixed among them |
|---|---|---|---|
| A.1 `worker.ts` | rebuild (state machine only) | 24 | 21 |
| B.1 `core.py` | rebuild (structure) | 6 | 6 |

Target: **88 of 176**. Running total: **30**.
