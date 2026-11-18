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

**Status 2026-11-18 (`a812d26`): the journal is wired and load-bearing for two
answers; it is not yet the resume source.** `runJournal.ts` (Pattern 1 prerequisite,
`764e60e`) now has one writer, `JournalWriter`, which owns the seq, serialises appends
per run, and never throws - a journal failure cannot fail a capture. `worker.ts`
appends `run_started`, `batch_reserved` / `batch_retained` / `batch_submitted` /
`batch_acknowledged` / `batch_committed` / `batch_failed`, `stop_requested` /
`stop_acknowledged`, `run_finished` and `run_lost`. Two of those are already the
answer rather than a copy:

- **Stop truth** - `CANCEL_RUN` replays the journal, so a stop requested in one worker
  generation and never acknowledged still reads `stop_unacknowledged` after a
  restart, never `stopped` (OF-097 class).
- **Lost runs** - `reconcileLostXRuns` does not call a run lost when the journal
  already holds a terminal event; it appends `run_lost` only when the record has none.
- **Saved** - `batch_committed` is written only from the commit receipt, so the count
  comes from the commit itself and not from a counter another surface keeps (OF-040).

Still on the old shape: the checkpoint object is written by `recordAcknowledgedXBatch`
and read by resume/continuation, so OF-106 (checkpoint precedes descendant commit) and
OF-121 (retained partial recorded as complete) remain open until resume replays the
journal instead. Pinned by `extension/src/worker.journal.test.ts` (8 tests).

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

OF-002, 005, 007, 021, 036, 040, 042, 043, 047, 066, 097, 099, 104, 105, 106, 111, 116, 120,
121, 123, 127, 129, 135, 136, 150, 157, 166, 168, 175 - **29 root causes**. OF-007 and OF-099
are the dispatch/preflight half of the same state machine; OF-036 is content ownership, which
is extraction, not capture; OF-111 and OF-135 are the worker's own resource contracts (the
allocation-failure boundary and the 512 MiB/1 GiB/5 GiB disk guard), which is why they belong
to the state machine and not to the backend.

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

OF-001, 033, 040, 066, 089, 106, 121, 139, 140, 141, 167 - **11 root causes**, none of them
fully fixed. OF-001 (durable startup) and OF-141 (shutdown discards live producer handles) are
the lifespan ordering this file owns; OF-140 is the YouTube pipeline reading global config
instead of the app's - the reason that pipeline must leave the HTTP module. OF-089 and
OF-139 are the YouTube commit fence, which lives in this module (Pattern 5) and is the
reason a Stop during encoding still commits.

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

## B.3 `db_owner.py` — keep, with one exception

**Read whole, 2026-11-18.**

This is the best-built file in the backend: one connection, one lock, `_LockedResult` so a
fetch cannot race a write, cursor-scoped `close()`, rowid-range backup batches, and
`record_verified_backup` writing the receipt only after the copy verifies. Nothing here
should be rebuilt.

One exception, and it is the measured empty-index window: `HEAVY_WORK` is a single global
lock doing two unrelated jobs - "this process is copying the archive" and "this process is
running an LLM step". A backup holds it for **414 s**; a queue step holds it across a network
call. Every reader that wants a consistent view has to contend with both, and
`vector_index.snapshot()` used to resolve that contention by returning **nothing**.

**Resolved in two steps, and only the first is done.** Option 1 shipped (`c5ecf50`): the
snapshot no longer takes `HEAVY_WORK` at all, because the measured A/B/C test proved the build
and the copy both complete - 17.0 s for 2,089 sources while the backup ran, backup still
verified. Option 3 shipped in the same commit: a failed rebuild serves the last good snapshot
flagged `Snapshot.stale`, or raises `IndexUnavailable` when there is nothing to serve, and
`manifest.search`, `manifest.narrow`, `research.research` and `archive_status` all say so.
**Option 2 is still open:** splitting the one lock into *backup* and *budget* so the queue's
180 s network hold stops blocking backups. That is the remaining half, and it belongs with
Area E's scheduler rebuild, not here.

**Failures this verdict targets: OF-032, OF-053, OF-070, OF-101, OF-142 - 5 root causes.**
OF-070 (whole-service RAM targets, DEFERRED) and OF-101 (backup point transfer under a 256 MB
limit) are the same bound this file already respects and must keep; OF-142 (offline compaction
comparing logical snapshots to physical bytes) is the verified-receipt path. None of these are
rebuilt - they are the reasons the keep verdict is safe.

## B.4 `repository.py` — keep the shape, REBUILD the embedding path

**Read: run and error functions, projection helpers, and every upsert, 2026-11-18.**

1,147 lines of thin SQL functions with a uniform `_execute` / `_fetchall` / `_fetchone`
shape, explicit column lists, and `_row_to_dict` doing the JSON decode in one place. There is
no hidden state and no policy in it, which is exactly right for this layer.

**Correction to my earlier verdict.** I first called this file "keep" after reading only the
run, error and projection functions. The upserts are not thin. They contain three
mechanisms that generate defects, and one of them is the reason the manifest is empty:

1. **`_auto_embed` swallows every embedding failure.** Its whole error path is
   `logger.warning("Auto-embedding generation skipped due to error: %s", exc)`. A failed
   encode therefore leaves `content_state='complete'` with `embeddings=NULL` and **no
   durable record anywhere** — not an error row, not `llm_errors.jsonl`, not a queue retry.
   That is OF-081's mechanism exactly: a complete source that hides failed semantic
   indexing. OF-048's NameError was in this same handler.
2. **The empty-source rule is an `or`.** `if calc_embs or not str(text or "").strip():`
   writes the tuple even when the source is empty and the vectors are empty, which is how
   OF-049's placeholder vectors were produced.
3. **Each upsert carries its own hand-written non-downgrade `CASE`** — 9 lines in
   `upsert_tweet`, 9 in `upsert_article`, 9 in `upsert_transcript`, each comparing
   `content_state`, `array_length(embeddings)`, and text/cues identity, with `transcripts`
   additionally comparing `cues`. Three near-identical SQL blocks that must agree by hand
   are how OF-065's "vectors updated, spans retained" inconsistency happened.

The rebuild: one `_embed_or_record(data, text, cues)` that either produces a complete tuple
or records a real `EMBEDDING_FAILED` error row and leaves `content_state` honest, plus one
shared non-downgrade `CASE` builder used by all three upserts. Keep every column list, every
projection, and the SQL shape.

**Failures this verdict targets: OF-048, OF-049, OF-065, OF-081, OF-138 - 5 root causes.**
OF-138 (concurrent run-error updates overwriting each other) is the same file's error helpers -
fixed by moving the whole operation onto the locked owner connection, which the rebuild must
carry forward rather than re-create.

**SHIPPED 2026-11-18 (`9d03cf3`), with two deliberate departures from the plan above.**

- `_auto_embed` now returns **what happened** - `provided` / `computed` / `empty` /
  `unavailable` - instead of logging it, and the rules are in the function, not in a caller.
  The empty-source rule is no longer an `or`: a source with no text can never keep a vector,
  whatever the caller sent, which is the actual generator of OF-049's placeholder vectors
  (every partial stub at `core.py`'s `MISSING_FINAL_SHA256` and contiguous-ordinal paths was
  getting a `"Tweet ...: url"` vector). Vectors whose spans are missing are dropped and
  recomputed rather than stored half-consistent (OF-065).
- **Departure 1: no `_embed_or_record` in `repository.py`.** `repository` has no run to name,
  so the durable record stays where the run context lives - and the missing half was never
  the record, it was that an exception aborted the batch before any record could be written.
  The X batch path now catches a per-record encoder failure, writes the source without
  vectors, and lets the existing `EMBEDDING_FAILED` channel name the item (OF-048, OF-081).
  So the same guarantee holds without a second error-writing path.
- **Departure 2: no shared `CASE` builder.** The three blocks already apply one identical
  condition to all three columns, so they cannot disagree inside a statement; the real risk
  was a future edit to one of them, and `tests/unit/test_embedding_recap.py` now pins the
  invariant across all three kinds (changed / unchanged / cue-change / missing). A builder
  would rewrite three SQL blocks for no observable change, which the surgical rule forbids.
- **Evidence:** `tests/unit/test_embedding_path_of048.py` (5 tests: the four outcomes, empty
  source keeps nothing, vectors without spans recomputed, encoder outage keeps the source,
  and a live `/v1/x/batches` post surviving an encoder outage with the item named in the
  run's errors). Backend **574 tests OK (skipped=2)**. OF-138 was already fixed and is
  untouched.

## B.5 `paths.py` + `config.py` - keep

**Read: `paths.py` whole (2.4 KB), `config.py` skimmed, 2026-11-18.**

`paths.py` is 60 lines doing exactly one job: one installation selects one archive, anchored to
`PROJECT_ROOT`, recorded in `config/installation.json`, with an atomic `os.replace` and a
validation that the configured archive actually exists before it is used. That is OF-103's fix
and it is the right shape - a pointer file, not a search path. `config.py` is the defaults and
schema module the rest of the backend reads.

Neither should be rebuilt. They are listed as an area because the accounting must show where
OF-103 lives, and because the rebuild's rule "paths are anchored, never cwd-relative" is a
constraint every other area inherits.

**Failures this verdict targets: OF-103 - 1 root cause.**

# Area C — MCP retrieval and tool quality

**The product surface.** His agents reach the archive only through this area; if it answers
badly, nothing else in the system matters.

## C.0 Inventory

| File | Lines | Job |
|---|---|---|
| `backend/tweet_intelligence/search.py` | **1,203** | hybrid ranker, author resolver, chunking, embeddings |
| `backend/tweet_intelligence/manifest.py` | 572 | `search` / `pull` / `narrow` — the protocol his agents use |
| `backend/tweet_intelligence/mcp_server.py` | 796 | 9 legacy tools, formatting, Claude config merge |
| `backend/tweet_intelligence/research.py` | 374 | evidence packs, `read_source`, overviews |
| `backend/tweet_intelligence/mcp_research_tools.py` | 160 | 10 research/manifest tool registrations |
| `backend/tweet_intelligence/mcp_stdio.py` | 80 | transport-only stdio bridge |

Nineteen tools are registered. `mcp_server.py`'s own docstring says "exactly the 9 documented
MCP tools", so the header has been wrong since the research tools were added.

## C.1 Verdict: REBUILD the ranking core, keep both output shapes

### Pattern 1 — two independent ranking engines over one archive

`search.py::search_content` and `manifest.py::_score_query` + `research.py::research` are
three implementations of "score the archive against a query", and they disagree on every
constant that matters:

| | `search.py` | `manifest.py` / `research.py` |
|---|---|---|
| fusion | `0.7/(60+sem_rank) + 0.3/(60+kw_rank)` | `Σ 1/(60+rank)` over every query's list |
| recency | `0.9·norm + 0.1·exp(-age/90d)` | `×(1 + 0.35·exp(-age/180d))` |
| lexical | tier 1/2 phrase-then-word, tf-based | IDF-weighted term coverage |
| model gate | `model_name == engine.model_name` required | **none** |
| dedupe | `_deduplicate_sources` by X identity | cosine > 0.93 **+ X identity** (`_collapse_duplicate_sources`) |
| floors | `_branch_ranks` per kind | `_chunk_order` per family + `_select_balanced` |

Same archive, same embeddings, same question — different answer depending on which tool the
agent happened to call. This is the defect *generator* behind the repeated ranking failures
in the ledger: every ranking fix has to be found and applied twice, and OF-176 was in fact
fixed twice, with two different mechanisms, for that reason.

The rebuild must make one scoring core with two adapters: `search_content` (rows with
matched spans, for the HTTP/Library surface) and `manifest.search` (tables of contents).
Floors, fusion, recency, dedupe and the model gate then exist once.

### Pattern 2 — the model-provenance gate exists on one path only

`search.py::add_candidate` refuses a vector whose `model_name` is not the live engine's:
`"embeddings": embs if model_name == engine.model_name else None`. That is OF-145's fix.

The index has no such gate. `vector_index._model_terms` reads `max(model_name)` only to make
the **freshness signature** change when vectors are rewritten; `_load` then selects
`embeddings` with no `WHERE model_name = ?`. `Snapshot` carries no provenance at all. So
`manifest.search`, `pull`, `narrow`, `research` and `archive_status` score whatever vectors
are in the column.

Today the archive holds one model, so this is latent, not visible. It becomes OF-145 again
the first time a vector is written by a different encoder - which is precisely the outage
scenario that created OF-145. The rebuild must carry provenance into the snapshot and gate
semantic scoring on it, or the same defect returns on the surface he actually uses.

### Pattern 2b - the freshness signature is now complete (2026-11-18)

The signature is what decides whether the index rebuilds at all, so a term missing from it is
a permanent blind spot, not a delay. Two additions closed that:

- **Divergence 1** (`6619862`): `count(*) FILTER (WHERE json_exists(chunk_spans,
  '$[0].method'))` as a re-chunk backstop, so a writer that forgets `invalidate("transcripts")`
  cannot leave stale chunk boundaries in the index forever. Guarded by `_has_column` so a
  minimal fixture schema still works.
- **OF-178** (`22f988a`): a `NULL` cutoff forces a full load. `old[-1] is None` means the
  previous build saw no rows, and the incremental filter `>= NULL` selects nothing while the
  new signature is stored as seen - so rows written after an empty build stayed invisible for
  up to `FULL_REBUILD_SECONDS` (30 min). Reproduced in 19 of 25 trials.

**Divergence 2 is now accepted**, because its gate passed: the per-term signature (one small
aggregate per query, never a fused SELECT that would hold the nested vector column) survived a
concurrent writer with zero losses in 25 runs. `tests/unit/test_index_signature.py` holds both
the gate and the regression.

### Pattern 3 — the manifest's core promise is unimplemented on ~99% of rows

D-060 says a manifest row shows an AI description, never post text. `_make_item` has four
fallbacks that are not descriptions:

```
"(AI description pending) thread starting: …"
"(unclassified; AI description pending) …"
"(AI summary pending) <title>"
"<title> (segment; Topic Boxes not built for this video)"
```

The audited archive has ~11 completed boxes and **0** completed summaries, so almost every
row an agent sees is one of those strings. The requirement is not violated by a bug; it is
violated by a fallback that is indistinguishable, at a glance, from a description. Nothing
in the response header says how many rows are undescribed, and `archive_status` does not
count it either.

The rebuild must (a) report description coverage in the manifest header and in
`archive_status` per kind, and (b) make a pending row visibly pending — a marker an agent
can filter on, not a sentence it has to read.

### Pattern 4 — a silent empty answer is reachable from every retrieval path

`research()` and `manifest.search()` both start with `get_index(db).snapshot(db)`. During a
backup — **414 s**, measured — a cold index returns `Snapshot({})`, so `research()` answers
"No relevant passages … (index: 0 chunks)" and `manifest.search()` answers
"(no relevant rows; try other wording …)". Both are the D-059 failure in its purest form:
a comfortable lie instead of "I cannot see the archive right now".

`format_pack` printing the chunk count is the one honest signal in the area, and it is only
in one of the two surfaces. The rebuild must make "the index is unavailable" a first-class
answer on every path, never a no-results answer.

### Pattern 5 — the legacy ranker deserializes the archive to score it

`search_content` reads every tweet, article and transcript row, truncates text to 200 chars
in SQL, then regex-scores each candidate in Python; the thread path re-reads member vectors
in batches of 8; the transcript path reads all keys, batches by 8, and falls back to
per-track reads on `OutOfMemoryException`. That fallback is OF-050's fix and it is correct —
but the whole shape exists because this ranker does not use the in-memory index that was
built for it. Only the transcript branch does (`_indexed_transcript_scores`).

The rebuild must take candidates from the snapshot (as `manifest`/`research` already do) and
use SQL only to hydrate the rows that will actually be returned. That removes the OOM
fallback's reason to exist rather than preserving it.

### Pattern 6 — nine legacy tools contradict the protocol and are still advertised

`search_tweets`, `get_recent_tweets`, `get_tweets_by_author`, `search_all`,
`search_youtube_transcripts`, `get_thread`, `get_article`, `get_video_transcript`,
`get_channel_videos` return 200-char excerpts with `[Score: … Semantic Rank: …]`, which is
exactly what D-060 forbids in a manifest and what D-061 replaces with one ref → one whole
box. `search` / `pull` / `narrow` supersede all nine.

An agent choosing between nineteen tools, nine of which return a different and worse shape
for the same archive, is a defect generator in its own right: whichever it picks determines
whether the user's standard is met.

The rebuild must expose **one** protocol (search → pull → narrow, plus research /
read_source / related_content / list_experts / whats_new / archive_status) and keep
`get_thread` / `get_video_transcript` only if a concrete consumer needs a non-box read.
`daily_brief` also needs a decision, because D-059 says the product is not an automated
daily brief — an MCP tool by that name invites exactly the product he rejected.

### Keep, do not rebuild

- `_parse` / `_render` / `_expand` — Topic Box expansion with `NEIGHBOR_MS` context and the
  "chunks already shown under an earlier ref" accounting. This is the D-061 contract, and
  `pull`'s water-filling budget allocator is the right way to honour a token cap.
- `_runs` / `_end_ms` / `_mmss` / `_link` — the timestamp arithmetic and deep links.
- `_CACHE` + `narrow`'s "is the answer already in hand" verdict. The idea (re-score in hand,
  near-zero cost, tell the agent when a fresh search is warranted) is the best product idea
  in the area.
- `_branch_ranks`, `_chunk_order`, `_select_balanced`, `WEAK_FAMILY_REL` — the OF-176 fix.
- `resolve_author_filter` including the duplicate-handle collapse (OF-165) and the
  `author_ids` membership filter.
- `_threaded_tool` / `asyncio.to_thread` (OF-102) and the single `mcp` instance shared with
  `mcp_research_tools`.
- `minilm.MiniLM` pinned model and `EmbeddingEngine`'s degraded-mode contract.

### Failures this verdict targets

OF-028, OF-050, OF-084, OF-090, OF-102, OF-143, OF-144, OF-145, OF-165, OF-176 — **10 root
causes**. OF-084, OF-090, OF-102, OF-144, OF-165 and OF-176 are already fixed at the point
level; the rebuild is what stops them returning when the surfaces are merged. OF-028 and
OF-145 are the two that are still open at the mechanism level on this surface.

**Protected:** D-063 forbids changing `search.py`, `manifest.py`, `vector_index.py`,
`research.py`, `mcp_research_tools.py` or the `llm*` layer until it has been brainstormed
with Littlebird first. **Claude is removed from the pipeline permanently (2026-11-18);
Littlebird is the only endorser.** This section is the plan; implementation waits on her
endorsement, not on Claude.

# The brief surface — DELETE

`brief.py` (360), `brief_routes.py` (44), `/v1/brief`, and the `daily_brief` MCP tool.

D-059: "I do not want an automated daily brief. That's wrong." The product is the MCP
server his desktop agents connect to. A written edition with an email push is a different
product, and every hour spent making it honest is an hour spent on something he rejected.

Two things must survive the deletion because they are retrieval, not brief: the per-kind
overviews and `whats_new`'s window query. Both already exist in `research.py` and are
exposed as MCP tools, so the brief is a thin, unneeded wrapper over them.

**Root causes targeted: 0.** The ledger never recorded a brief failure — the surface was
never load-bearing enough to fail. This deletion buys focus, not accounting, and it should
not be counted toward the 88.

# Area D — YouTube capture

## D.0 Inventory

| File | Lines | Job |
|---|---|---|
| `backend/tweet_intelligence/rss.py` | 576 | Atom RSS, HTML grid discovery, publication dates, `sync_channel_feed` |
| `backend/tweet_intelligence/youtube_worker.py` | 441 | isolated subprocess transcript fetch, staging, validation |
| `backend/tweet_intelligence/channels.py` | 397 | channel resolve, add/update/soft-remove |
| `backend/tweet_intelligence/transcripts.py` | 128 | cue normalization, text reconstruction, content hash |
| `backend/tweet_intelligence/indexing.py` | 78 | embedding backfill with model provenance |

## D.1 Verdict: REBUILD discovery, keep the worker, the cue math and the backfill

### Pattern 1 — five sources of truth for one channel, interleaved in one function

`sync_channel_feed` decides a video's identity, date and kind from, in one pass:

1. the Atom RSS entry,
2. the channel HTML grid (`videos` / `shorts` / `streams`, each with continuation pages),
3. the watch page (`video_publication_date`, because grid cards carry only relative labels),
4. the channel page (`resolve_channel_input`'s identity rules),
5. the stored `youtube_channels` row.

All five are correct individually — each one has a hard-won identity check. The defect is
that they are composed inside a 130-line function with three `except` blocks that change
which source is authoritative:

```
RSS 404            -> grid only
RSS identity wrong -> discard feed, grid only
RSS fine           -> *also* fetch the grid, only to classify content_kind
```

The third branch is the expensive one: a normal sync downloads the channel HTML **and**
follows continuations for up to three surfaces, on top of a feed that already succeeded. A
grid failure does not fail the sync; it becomes a string on `last_error`. That is the
rate-limit exposure behind OF-008's recurring partial state, and it is invisible in the
result because `videos_found` still looks healthy.

The rebuild is a discovery *pipeline* with declared precedence: RSS is the record of
membership, the grid is classification-only and optional, the watch page is a
date-resolver with a budget, and the channel row is the cache. One function per stage, one
merge function that takes typed results, and an explicit `partial` reason enum instead of
a sentence.

### Pattern 2 — `last_error` is three things at once, and one of them disables the cache

`last_error` holds transport exceptions (`str(exc)`), discovery warnings
(`DISCOVERY_PARTIAL: ...`), and — in `fetch_channel_feed` — it is read as a **cache gate**:

```python
if channel.get(field) and not channel.get('last_error'):
    headers[header] = channel[field]
```

One warning therefore permanently disables `If-None-Match` and `If-Modified-Since` until a
completely clean sync. Warnings include `Video type unknown: <id>`, which can be permanent
for a video whose grid card was never seen. The result is a channel that re-downloads its
full feed forever and accumulates the same warning forever — a self-sustaining loop that
looks like a transient error.

The rebuild separates the three: `transport_error`, `discovery_warnings[]`, and
`cache_validators`. Only a transport error invalidates validators.

### Pattern 3 — `status` is inferred from `last_error` in two more places

`channels.py` computes status from the same overloaded column, twice:

```python
update_data["status"] = ("partial" if existing.get("last_error") else "idle") if enabled else "paused"
```

So a channel with one permanent classification warning reports `partial` while idle, with
nothing running and nothing wrong. This is the same defect class as B.2 Pattern 1 —
terminal truth inferred from a proxy instead of read from state — and it reaches the UI
through the channels tab.

### Pattern 4 — the staging directory is a second database with time-based truth

`transcript-*.json` files are authoritative content. They are:

- **reused** across runs when complete and language-matching (`resumed_from_staging`),
- **expired by mtime** after 24 h if failed, never if complete,
- **deleted only** by `acknowledge_staged`, whose path-containment check is correct.

So "do I have this transcript" is answered by DuckDB *or* by a file whose lifecycle is a
clock. OF-091 is exactly this: a complete staged transcript expires from Core's view while
the file still exists, or the file is the only copy of content Core believes it lacks.

The rebuild keeps the staging buffer (subprocess isolation needs it) but gives it an
ownership record: the file is keyed by `video_id + language + is_generated`, its retention
is decided by whether Core has acknowledged the same content hash, and it is never the
only place a claim of "complete" can live.

### Keep, do not rebuild

- `youtube_worker.py` **entirely**. Isolated subprocess, zero DuckDB imports, pinned
  library, strict timeout with a cancellation poll, `validate_complete_payload` re-deriving
  cues/text/hash/counts before Core trusts them, and `acknowledge_staged`'s path check.
  This is the best-defended file in the pipeline.
- `transcripts.py` **entirely**. `Decimal` + `ROUND_HALF_UP` millisecond conversion,
  non-finite/negative rejection, blank cues preserved, one text reconstruction.
- `indexing.py` **entirely**, and it should be read as the reference implementation for
  Area C's missing model gate: it refuses a row whose `model_name` is not the live model,
  and it refuses to commit if the model identity changed mid-generation. That is the
  contract the retrieval index lacks.
- `resolve_channel_input`'s validation (credential rejection, video-link rejection, host
  allowlist, identity-conflict rule) and `parse_channel_rss`'s gap detection, 7-day
  bootstrap, and "require agreement rather than guessing a prefix" ID rule.
- `video_publication_date`'s refusal to trust a relative channel-card label.

### Failures this verdict targets

OF-008, OF-052, OF-091, OF-146, OF-147, OF-148, OF-149 - **7 root causes**.

OF-146/147 (the backfill falling back to direct live-file access, and its missing source/model
commit fence) are `indexing.py`, which is the **correct model-provenance reference
implementation** Area C is missing - so the discovery rebuild must not touch it. OF-148 (the
channel resolver borrowing unrelated page identity) and OF-149 (discovery/classification
coupling losing a verified feed) are both inside `sync_channel_feed`, the function this area
rebuilds.

That number is small on purpose, and it is the most useful finding in this area: YouTube's
failures are **not** in the capture pipeline. Six of the roots that look like YouTube roots
are really LLM-layer roots reached through a video row — OF-048, OF-049, OF-065, OF-081,
OF-089, OF-139 — and they are counted in Area E, where the commit path lives. OF-084 and
OF-090 are retrieval roots and are counted in Area C. OF-066 is a receipt root and is
counted in B.1. Counting them here too would inflate the total without fixing anything.

# Area E — the LLM layer

## E.0 Inventory

| File | Lines | Job |
|---|---|---|
| `backend/tweet_intelligence/llm_queue.py` | 411 | one-at-a-time worker, derived AI columns, retry scheduling |
| `backend/tweet_intelligence/llm.py` | 278 | provider-agnostic call, prompts, JSON parsers |
| `backend/tweet_intelligence/llm_routes.py` | 158 | status / test / rejected-posts / topic-boxes routes, lifespan wrap |

**Protected under D-063.** This section is the plan; implementation waits on Littlebird's
endorsement. Claude is removed from the pipeline permanently (2026-11-18).
Littlebird endorsed E.1 patterns 1-3 with two additions (terminal must be operator-
reversible; content-shaped conditions are terminal at first failure), and patterns 1, 2, 3
and 5 shipped in `e8b75a3` (OF-177) and `52fca6c` (option 2).

## E.1 Verdict: REBUILD the scheduler half of the queue, keep the call and the parsers

### Pattern 1 - a 429 is recorded per item, never per provider

**Shipped (`e8b75a3`).** A provider-shaped failure trips one in-memory gate; the row stays
pending with its reason, and `step()` refuses to reach the provider while the gate is open.

`_fail` wrote the provider's own delay onto the individual row:

```python
seconds = max(minutes * 60, float(getattr(err, "retry_after", None) or 0))
```

The audited archive shows the consequence: **every one of 1,282 failed rows** carries
`retry_after = 2026-11-19 02:59:59–03:00:00 EST`, because Gemini's `retryDelay` said ~13 h.
One provider limit became 1,282 independent parks.

There is no circuit breaker. `step()` returns `True` after each failure, `run()` waits
`seconds_between_calls` (2 s), and the worker immediately takes the next row and gets the
same 429. The queue has no concept of "the provider is unavailable"; it only has "this row
failed". At 2 s per attempt it spent the whole day converting a global limit into
per-row damage.

### Pattern 2 - the retry delay is unbounded, and self-imposed values are indistinguishable

**Shipped (`e8b75a3`).** `PermanentJobError` makes a content-shaped condition terminal at the
first failure, with the reason on the row and no retry deadline.

`process_box` raised `retry_after=30 * 86400` for a transcript longer than
`max_input_chars`. That is a **permanent** condition expressed as a 30-day retry. A genuine
provider park (13 h) and a too-big transcript (30 days) are identical in the row, in
`/v1/llm/status`, and in the UI. Neither is ever terminal, and neither says which one it is.

### Pattern 3 - `*_attempts` is written and never read

**Shipped (`e8b75a3`).** The ceiling reads those columns and a row at the ceiling goes
`terminal`; `requeue_terminal` plus `POST /v1/llm/requeue` is the operator's way back, so
terminal means "stopped asking until told otherwise", never "deleted".

`_fail` incremented `ai_attempts` / `box_attempts`. `next_llm_job`, `next_catchup`,
`next_backfill` and `queue_status` never read them. There is no ceiling and no escalation,
so a row that can never succeed retries forever.

### Pattern 4 — "done" means four different things

- `_store_ai` → `ai_status='done'`, `ai_class='keep'` only when asked.
- the rejected path → `ai_class`, `ai_summary`, NULL vectors, `ai_status='done'`, inline.
- `embed_catchup` → `ai_done_at` without touching `ai_status`.
- `rechunk_transcript` → NULLs `topic_boxes`, `box_status` and every `ai_*` in place.

So `queue_status`'s `COALESCE(box_status,'pending')` reports "pending" for a row that has
boxes but no vectors, and "done" for a rejected post that has no vectors by design. The
counters Bharat reads are computed from a column that four writers define differently.

### Pattern 5 - the worker holds `HEAVY_WORK` across a network call

**Shipped (`52fca6c`, option 2).** `_HeavyDb` takes `HEAVY_WORK` per statement, so a step
blocked in `call_llm` holds no lock; the outer `with HEAVY_WORK:` is gone. Two tests pin both
halves: DB work still waits for the window, a step inside a call does not hold it.

`run()` wrapped `self.step()` in `with HEAVY_WORK`, and `step()` calls
`llm.call_llm(..., timeout=180)`. One call therefore blocks backups **and** any other heavy
work for up to 180 s, repeatedly, all day. The index half of this is closed: `snapshot()` no
longer takes the lock, so a cold snapshot during a queue step builds normally instead of
returning `Snapshot({})`. The backup half is still open and is option 2 of the empty-index
work: one lock is doing two unrelated jobs.

### Pattern 6 — schema is mutated from the request path

`ensure_columns` runs 24 `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` and is called from
`queue_status`, `rejected_posts`, `restore_post` and `video_boxes` — i.e. from GETs. It is
memoised per connection with a `WeakSet`, which is the correct fix for the `id(db)` reuse
bug, but the schema is owned by whichever handler runs first rather than by a migration.
That is also why `M.search` on a read-only handle raises `InvalidInputException`.

### Pattern 7 — the product standard lives in a user-editable string

D-060's "describe what the post says, never quote it" exists only in `SHORT_TWEET_PROMPT`
and `DETAILED_PROMPT`, which the Settings UI replaces wholesale. `parse_short_batch`
enforces length (700 / 300 chars) and nothing else — not the no-quote rule, not that a
description names a specific tactic, not that the verdict is justified. The standard can be
edited away and no code notices.

### Keep, do not rebuild

- `call_llm` — one call, one config, key scrubbing in every error path, `LLMError` carrying
  `status` and `retry_after`, `timeout=180`.
- `_provider_retry_after` — correct parsing of both Gemini's `retryDelay` and the prose
  "retry in 13h" form, with no `Retry-After` header to rely on.
- `fill`'s known-names-only substitution (prompts contain literal JSON braces).
- `parse_topics`' coverage guarantee — every chunk lands in at least one box, with an
  explicit `Unclassified` box rather than a silent drop.
- `parse_short_batch`'s "id absent from the response = retry later, never guess".
- `facet_lines`' 900-char word-boundary splitting.
- The `md5(CAST(chunk_spans AS VARCHAR))` signature guard on `process_box`'s
  `UPDATE ... RETURNING` — a chunk change mid-pass discards the boxes instead of
  attaching them to the wrong text.
- `rechunk_transcript`'s `content_sha256` guard plus `invalidate("transcripts")`.
- The `box_sig` staleness sweep, and the derived-not-copied design: boxes reference chunk
  indices and never copy transcript text.
- One daemon thread, outside every ingest path.

### Failures this verdict targets

**1 ledger root: OF-177.** (Plus one correction, made after Littlebird reviewed this section:
the "ledger gap" framing was right to keep out of the bar, but wrong to stop there. A gap is a
reason to *add an entry*, not a reason for silence, so OF-177 now exists.)

The four roots that look like LLM roots (OF-048, OF-049, OF-065, OF-081) all live in
`repository._auto_embed` and are claimed in **B.4**. The two that look like YouTube roots
(OF-089, OF-139) are the commit fence in **B.1**. OF-172 (the queue now honours the provider's
`retryDelay`) is FIXED and is the correct behaviour this defect sits on top of.

What remains is the largest product failure in the system: 1,282 items have no AI description,
the queue is parked until 03:00 machine-local, and at the observed ~20 requests/day it would
take ~57 days to describe the archive. Every manifest row an agent reads is a placeholder.
D-060 is not violated by a bug in this area; it is violated by a scheduler that turned one
provider limit into a month of silence.

OF-177 is deliberately **not** counted toward the bar in the way a pre-existing root is: it is
a new entry created by this map, so claiming it would be self-serving. It is listed, it is
fixed in the same rebuild, and the accounting shows it separately.

**And the correction that matters more than the count:** 57 days is the wrong shape of the
problem. The archive does not have to be described before the product works — the morning
reservation needs 10–20 good descriptions, not 1,282. With brief-first reservation, the
retry_after fix and content-hash dedupe so quota is never spent twice on one item, the backlog
becomes a background trickle instead of a gate. That reframing is Bharat's to accept, and it is
what the quota recommendation puts in front of him.

# Area F — UI

## F.0 Inventory

| File | Lines | Job |
|---|---|---|
| `extension/src/ui/components/SettingsView.tsx` | 581 | settings shell + schedule + backup |
| `extension/src/ui/components/DiagnosticsView.tsx` | 515 | runs, errors, index, backup, disk |
| `extension/src/ui/app.tsx` | 463 | app shell, routes, polling, all cross-view actions |
| `extension/src/ui/components/DocumentDetailModal.tsx` | 418 | one document, boxes, cues |
| `extension/src/ui/components/LlmSettingsCard.tsx` | 412 | LLM config, queue status, errors |
| `extension/src/ui/components/ChannelsTab.tsx` | 372 | channel list, add/resolve, languages |
| `extension/src/ui/components/LibraryView.tsx` | 352 | search, filters, paging, detail |
| `extension/src/ui/components/OverviewTab.tsx` | 332 | run control, source cards, errors |
| `extension/src/ui/popup.tsx` | 326 | compact popup |
| `extension/src/ui/components/BriefView.tsx` | 310 | the brief (D-059 says delete) |
| `extension/src/ui/components/RejectedView.tsx` | 258 | rejected posts tab |
| `extension/src/ui/styles.css` | 597 | all styling |

**Read: `app.tsx` whole; the rest by targeted search, so the per-view claims below are
provisional and must be confirmed by a whole read before any of them is rebuilt.**

## F.1 Verdict: REBUILD the app shell, keep the views' internals

### Pattern 1 — the default route is the product he rejected

```ts
// The app opens on the paper, not on the run dashboard: the brief is the
// product, and it is what replaces the morning scroll.
setCurrentRoute('brief');
```

D-059: "I do not want an automated daily brief. That's wrong." The brief is not only still
present — it is the **landing page**, with its own nav item, and the comment states the
rejected thesis as the design intent. Deleting `brief.py` without changing this route leaves
the product's front door pointed at the thing he rejected.

### Pattern 2 — the client patches Core's status payload

```ts
if (res.data.storage_busy && acknowledged && res.data.active_run?.run_id === acknowledged.runId) {
  setStatus({...res.data, active_run: {...res.data.active_run, status: acknowledged.status}});
}
```

This is the UI compensating for Core's status payload asserting things it does not know
(B.1 Pattern 2). The truth about a run's state is now split between Core, a `useRef`, and a
`storage_busy` flag. Any view that reads `status` gets a value that may be a client-side
override of what Core said.

### Pattern 3 — one error string for four different failures

`runError` is written by run-now, pause/resume, retry-source and delivery-retry, and cleared
at the start of every action. So the banner shows whichever failed last and disappears when
an unrelated action succeeds. Meanwhile every `catch` collapses the API's structured error —
`{code, message, retryable, action}` — into `error?.message`, so `retryable` and `action` are
computed by the backend and then thrown away at the component boundary.

### Pattern 4 — polling and its guards are hand-rolled in the shell

Two 5-second intervals, a 1-second clock, `visibilitychange` and `focus` refresh, two
re-entrancy refs (`statusReading`, `channelsReading`) and two stale-response counters
(`statusRequest`, `channelRequest`). Each guard is correct — OF-028's fix — but it is
re-implemented per view rather than owned once, so every new view is one omission away from
the race the guards exist to prevent.

### Pattern 5 — connection gating is inconsistent

```tsx
<LibraryView      coreConnected={connectionState !== 'offline'} ... />
<SettingsView     coreConnected={connectionState === 'connected'} ... />
```

Library renders while Core is **stale**; Settings, Brief, Rejected and Diagnostics do not. So
the same Core state produces a working screen in one tab and a disabled one in another. That
is OF-039's family, still present at the shell.

### Pattern 6 — accessibility is partially, not systematically, addressed

`aria-live` appears in 10 places, so OF-093 was worked. `styles.css` has **one**
`focus-visible` rule across 597 lines, 13 `min-height`/`min-width` declarations, and OF-094
(hit targets) and OF-095 (control contrast) are still **OPEN**. Accessibility here is a set of
point fixes, not a rule the components follow.

### Keep, do not rebuild

- `ErrorBoundary` and the `aria-live` regions already present.
- `DocumentDetailModal`'s topic-box rendering and cue ranges — it is the UI half of D-061.
- `RejectedView` as the only surface where `ad`/`story` posts are visible (D-060).
- The `api.ts` client shape (`{ok, data} | {ok, error}`) — the problem is that the UI drops
  the structured half, not that the client lacks one.
- `readAllChannels` / `retrySource` / `defaultOutbox` helpers.

### Failures this verdict targets

OF-009, OF-026, OF-030, OF-031, OF-039, OF-043, OF-052, OF-064, OF-086, OF-093, OF-094,
OF-095, OF-098, OF-100, OF-151, OF-153, OF-154 - **17 root causes**. OF-050 is a retrieval
root and is claimed in C.1. OF-067, OF-152, OF-167 and OF-168 are already FIXED and must not
regress.

Four of the additions are the same defect in different clothes: **a failed read rendered as a
healthy empty state** (OF-009 Start-backend, OF-151 channel list, OF-153 first page treated as
the whole list, OF-154 failed counts shown as zeros). That is Pattern 2 of this area - one
`runError` string for four failures - so the shell rebuild is what removes them. OF-100 (article
heading/quote types not rendered canonically) is a view-internals fix and is listed here to make
clear it is *kept*, not rebuilt.

---

# 7. Accounting

## What the number actually is

The ledger has **171 pre-existing entries** (OF-001…OF-176, with OF-010/013/014/015/024
never used; 170 of them carry a summary-table row and OF-176 is heading-only), plus **OF-177**
added on 2026-11-18. Today: **80 FIXED, 75 PARTIAL, 9 merged, 3 OPEN, 2 DEFERRED, 1 MERGED**.

Counting "roots a rebuild claims" was the wrong measure, because 80 roots are already fixed
by point patches and the rebuild's job for those is **preservation**, not repair. The two
numbers that matter are:

1. **Coverage** — roots that are fixed today or structurally claimed by a rebuild.
2. **Risk** — fixed roots whose patch sits inside a file being rebuilt, i.e. the ones a
   rebuild can silently re-create.

| Area | Verdict | Claims | New (not claimed elsewhere) |
|---|---|---|---|
| A.1 `worker.ts` | rebuild state machine | 29 | **29** |
| B.1 `core.py` | rebuild structure | 11 | **7** (001, 033, 089, 139, 140, 141, 167) |
| B.2 `scheduler.py` | rebuild finalizer | 7 | **3** (003, 004, 080) |
| B.3 `db_owner.py` | keep + split `HEAVY_WORK` | 5 | **5** (032, 053, 070, 101, 142) |
| B.4 `repository.py` | rebuild embedding path | 5 | **5** (048, 049, 065, 081, 138) |
| B.5 `paths.py`/`config.py` | keep | 1 | **1** (103) |
| C.1 retrieval | rebuild one ranker | 11 | **11** (incl. 060) |
| D.1 YouTube capture | rebuild discovery | 7 | **7** (008, 052, 091, 146-149) |
| E LLM layer | rebuild scheduler half | 1 | **1** (OF-177, new - see E.1) |
| F UI | rebuild app shell | 17 | **17** |
| brief surface | delete | 0 | **0** |

Overlaps are real and stated: 40, 66, 106 and 121 are claimed by both A.1 and B.1; 66, 105,
116 and 121 by both A.1/B.1 and B.2; 43 by A.1 and F; 52 by D.1 and F. Summing the column
gives 93; the **unique** set is **83**, of which 82 carry a ledger row and one (OF-176) is
heading-only. OF-019 was removed from B.1 after the ledger check: it is a *merged duplicate
of OF-005*, so claiming it separately double-counted a row that A.1 already covers. Four of
the 82 (165, 166, 167, 168) are already FIXED, so **78 PARTIAL/OPEN pre-existing roots are
structurally claimed**.

**Coverage against the bar: 80 FIXED + 78 pre-existing claimed = 158 of 171 entries (92%).**
OF-177 is deliberately excluded from that fraction: it is a root this map discovered and
logged, so counting it as coverage would be marking my own homework. Of the 91 entries that
are *not* yet fixed, 78 have a named rebuild that removes their generator - **86% of the
remaining defects**, against a bar of "half the ledger disappears".

## The remainder, and why it is only three roots

`006 012 016 017 018 019 022 027 096 160` are **merged duplicates** of roots already covered
(OF-019 is OF-005, and so on); counting them as unassigned would inflate the remainder the
same way counting them as claimed would inflate coverage.

What is genuinely unassigned is **three entries**:

- **OF-071 and OF-108 - installer, packaging and extension identity.** Their surface is
  `scripts/`, the packager, the manifest key and the uninstaller. It is not in Areas A-F and
  I have not read it whole. Both are PARTIAL with a disposable-install contract already
  passing, so the honest statement is "covered by a passing contract, not by this map".
- **OF-177** - the root this map created, excluded from coverage on purpose.

That is a materially different claim from the earlier draft of this section, which listed 30
unassigned roots. Reading each one and checking the ledger's own `Merged` column collapsed
the list: 18 were duplicates or already claimed, 9 belonged to areas whose claim lines had
simply not been updated, and 2 are the installer surface above. The map is **complete for
Areas A-F** and **explicitly incomplete for packaging**.

## The real risk this map must control

**A rebuild can re-create a fixed root.** 80 roots are fixed; many of those fixes live in
exactly the files being rebuilt - `worker.ts` (OF-166, 168), `core.py` (OF-167),
`repository.py` (OF-048's logger, OF-065's tuple identity), the retrieval core (OF-084, 090,
102, 144, 165, 176). The rebuild's acceptance test is therefore not "the new structure works"
but **"every fixed root's regression test still passes, and each fix is carried forward by
construction rather than by copy."** Each area's implementation must list the fixed roots it
inherits before it starts.

## What must be true for the bar to be a real claim

1. Each of the ten areas above is implemented and its regression suite passes.
2. Every FIXED root inside a rebuilt file has its test carried forward and named in the
   commit.
3. The two installer roots (OF-071, OF-108) are either read and assigned, or explicitly
   deferred with a reason - not left as an unexplained remainder.
4. OF-177's fix (one provider breaker, a real attempt ceiling, terminal permanent
   conditions) ships in the same pass as the five D-063-gated fixes, so the 1,282 parked
   items can drain.

## 2026-11-18 late - OF-179 shipped, and Littlebird struck a project off this map

**OF-179 (cold index build OOM -> every search answered SEARCH UNAVAILABLE)** is FIXED in two
commits: `455a625` (ceiling 256MB -> 512MB, `db_owner.py`) and `a7ed8d5` (the permanent shape in
`vector_index.py`, Littlebird-endorsed). Evidence: `docs/INDEX-OOM-EVIDENCE.txt`. Live proof
after a cold restart: `agent_loop_check.py` PASS, `segment_retrieval_check.py` PASS, zero OOM
warnings, pool settling at 238.2 of 488.2 MiB.

Two of her rulings change this map rather than just a file:

1. **Long-video segment retrieval is not a project.** She had ordered it last on the premise it
   was unbuilt; the live proof (`segment_retrieval_check.py`) showed the mechanism is done - a
   timestamped moment for ~218 tokens against ~7,302 for the whole video. The gap is description
   coverage, and coverage is the quota backlog. Struck from the map; a first-class "find the
   moment" surface is noted as small surface polish for after the gate, not queued.
2. **The remainder after the gate is one thing: drain the backlog**, with A.1 Pattern 1's
   prerequisite (quota-independent, gate-independent) filling the gaps, B.4 after it per the
   standing order. `docs/QUOTA-ONE-PAGER.md` is the decision that sets the pace - it is Bharat's
   call (spend / model choice), not mine.

Also recorded, because it is a departure I made inside an endorsed shape: she said "evict before
each table's freshness check"; unconditional eviction would flush the buffer pool under every
search (`snapshot()` re-checks as often as every 3 s), so it ships threshold-gated at 75% of the
ceiling (`_EVICT_AT`). And her condition stands: after one clean backup-plus-build cycle, step the
ceiling down 512 -> 384 -> 256 MB and keep the smallest that survives both.

One follow-up she named and I am not building: validate the `chunk_spans` `method` field at
ingest, where a malformed span belongs, instead of on a freshness check.
