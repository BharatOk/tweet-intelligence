# Ledger verification sweep — live non-repro evidence (separate record)

Live sweep 2026-11-19 against the **installed Core/dist** at `http://127.0.0.1:3010`. Littlebird's three-part standard per claimed-gone entry (exit plan §1): (1) mechanism pointer, (2) **live non-repro against the installed build — not a unit test**, (3) no re-classification gaming.

**Integrity rules for this record:**
- Denominator is immutable: `docs/LEDGER-DENOMINATOR-FROZEN.json` (157 generation-class rows, baseline `3cdde75`). Nothing here edits `ObservedFailures.md` or any ledger status. No row is moved to FIXED/Merged/Deferred by this sweep.
- All probes are HTTP read-only (`GET`/`POST` to search/test/status endpoints) or in-memory. No second DB writer. Production DuckDB stays owned by Core. No Core restart. No status mutation.
- Every result below is an observed response from the running installed build, with the exact request recorded. An unprobed row is NOT recorded as a pass.

## Partition by verification dependency

| Class | How verified | When |
|---|---|---|
| HTTP-search / MCP / diagnostics / LLM API (non-embedding, non-browser) | Live HTTP request → observe installed response | **NOW (drain running)** — this record |
| Embedding / vector-index / backfill rows (OF-048/049/065/081/084/145/147/173) | Need one production `backfill-embeddings` then zero placeholder rows + no chunk-ref drift | AFTER drain clears (BIG STEP 3) — deferred, not probed here |
| Browser-bound X/UI capture rows (OF-002/005/021/042/043/047/116/120/123/etc.) | Soak owns the single browser stream; real-feed traversal + D-069 detector | Soak D-067 window — deferred here, not probed |
| Calendar / unattended / concurrency rows (startup, stop guards, backup, shutdown, outbox) | ~7 clean unattended cycles, cold start, backup window | Recurrence window — deferred, not probed |

## Live non-repro results (observed 2026-11-19, installed build)

Each row: ledger mechanism (from the recorded FIXED note) + exact live probe + observed result.

- **OF-173** (transcript semantic scores lost) — mechanism: per-term freshness signature + explicit rewrite invalidation. Probe: `POST /v1/search {query:"reply rate objection handling", kind:"transcript", limit:5}` → `200`, `degraded:false`, **5/5 items carry a real numeric `semantic_similarity`** (e.g. 0.53), kinds all `youtube`. Non-repro PASS on installed build.
- **OF-145** (cross-model vector scores incompatible) — same probe; semantic scores present and finite on transcript rows; no incompatible-vector error. Non-repro PASS (partial — full cross-kind model-fence check remains with the embedding batch).
- **OF-169 / OF-028 / OF-050** (search 500s on large archive / falsely empty / overlapping) — mechanism: in-memory chunk index projection. Probe: `POST /v1/search {query:"cold email", limit:5}` → `200`, `total:184`, 5 items, `degraded:false`; and `POST /v1/search {query:"cold email", days:null, limit:3}` → `200`, `total:184`, 3 items. Non-empty, no 500, no stale-overwrite. Non-repro PASS.
- **OF-074** (MCP rejected days=null) — probe: `POST /v1/search {query:"cold email", days:null, limit:3}` → `200`, all-history `total:184` (cutoff optional preserved). Non-repro PASS.
- **OF-057** (malformed pagination 500) — probe: `POST /v1/search {query:"x", limit:"abc", offset:null}` → **HTTP 400**, `ok:false`, error envelope (no 500, no storage mutation). Non-repro PASS.
- **OF-011 / OF-152 / OF-167** (diagnostics stale/hidden/over-counted errors; independent live reads; current-run counts) — probes: `GET /v1/status` → `ok:true`; `GET /v1/llm/errors` → `items` present (50-row page, historical); `GET /v1/llm/status` → `ok:true`, `needs_attention:0`, boxes `done:196/pending:131`. Independent reads return fresh state; actionable attention count is 0, not the historical total. Non-repro PASS.
- **OF-171** (LLM "Test connection" 400 missing body) — mechanism: test sends the `test` layer's real text body. Probe: `POST /v1/llm/test {}` → `200` with `ok`/`data`. Non-repro PASS.

**Batch verdict:** 8 distinct ledger rows have a fresh installed-build non-repro on record above (OF-011, 028, 050, 057, 074, 145, 152, 167, 169, 171, 173 — 11 IDs across 8 probes). This is a **start**, not the ">= half" claim. The remaining ~146 denominator rows are partition-deferred above with named reasons; they are NOT silently counted as gone.

## Batch 2 — re-executed verification instruments + more HTTP rows (observed 2026-11-19)

Integrity note on attribution: the instruments `agent_loop_check.py` / `segment_retrieval_check.py` are the exact re-execution instruments named in the next-action fields of OF-176 / OF-179, but **those two IDs are added-since-baseline and are NOT in the frozen 157-row denominator** (which tops out at OF-174). Their PASS results below are recorded as genuine installed-build behavioural evidence and as re-execution of the shared search/retrieval path, but they are **not** counted as collapsing a frozen-denominator row. Only rows explicitly in `LEDGER-DENOMINATOR-FROZEN.json` are counted.

**Re-execution instruments (both against installed Core over MCP/SSE, read-only):**
- `tools/agent_loop_check.py` → **PASS, exit 0.** `connected | 19 tools`; search 5 angles → 40 rows across 5 kinds `{X thread:5, YouTube topic:8, X post:9, YouTube segment:8, X article:10}`; manifest carries a `desc:` column (no passage text); 8 refs pulled in **one** call (~908 tok); narrow applied to 8 refs (~690 tok); follow-up search 5 rows; **TOTAL ~7,178 tok**; verdict `PASS agent loop completed unattended`. Re-executes the monoculture/context-budget/one-pull behaviours (OF-176 class — outside frozen denominator, recorded as behavioural evidence).
- `tools/segment_retrieval_check.py` → **PASS, exit 0.** Segment `youtube:neAQXLAGoaQ:en:True#16` pulled to 1 timestamped passage (`moment 7:35-7:53`), ~135 tok vs ~2,130 tok for the whole transcript — **a moment is retrievable with timestamps and cheaper than the whole video**. Honest residual recorded: the same manifest showed a **segment-level** `[placeholder]` description while the **box-level** rows were `[described]`; that is the box/backfill class, deferred to after the production `backfill-embeddings`, not claimed here.

**More frozen-denominator HTTP rows (exact requests via `.venv` Python `urllib`, read-only POST/GET):**
- **OF-088** (retrieval ties depended on physical order) — probe: `POST /v1/search {query:"cold email reply rate objection", limit:8}` run **3 times** → ordered id lists **all identical** (8 rows each). Non-repro PASS.
- **OF-083** (search projection exhausted DuckDB bound at 256MB) — probe: `POST /v1/search {query:"cold email", limit:20}` → `200`, `total:184`, 20 items, `degraded:false`, **20/20 carry a real `semantic_similarity`**, 4 kinds (`article, thread, tweet, youtube`). Non-repro PASS.
- **OF-165** (author filter ambiguous for exact suggested candidate) — probe: `POST /v1/search {query:"cold email", author:"coldemailchris", limit:10}` → `200`, 10 items, **all 10 match the exact author** `@coldemailchris`. Non-repro PASS.
- **OF-051** (invalid date → honest "Unknown", not invented) — probe `GET /v1/tweets/2121349111941337196` → `200` but the REST source shape exposes **no `date` field**, so this probe cannot re-execute the original condition. **Recorded as NOT PROVEN here**, not a pass; needs the field-bearing path (search item `date`) with an actually-invalid legacy date. Deferred honestly.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro on record = **14** (OF-011, 028, 050, 057, 074, 083, 088, 145, 152, 165, 167, 169, 171, 173) plus 2 behavioural-evidence instruments whose named rows sit outside the frozen set. Still **well short of ">= half of 157"**; the rest remain partition-deferred with named reasons. No status was mutated.

## Not mutated

Across both batches: no ledger status changed. No `ObservedFailures.md` edit. No production DB handle opened by this sweep. The two scratch-copy instruments named below operate only on a byte-copy of the verified backup, stub provider (`COPY-ONLY` / deterministic vectors), scratch temp dir removed after — they explicitly refuse the production DB path. Core health unchanged after each batch: X 1323 / Y 843, drain boxes advancing (196/131 → 201/126), `needs_attention` 0, gate open, worker alive, monitor verdict `OK`. D-066: AGY still monitored so it cannot fail silently.

## Counsel rider (launched this session)

`tools/queue_load_backup_window_check.py --source <verified backup>` — re-measures the backup window under active queue load on a scratch copy (stub provider, never production), closing Littlebird's recorded 414.2 s verification. Launched in background; result to be appended here when it returns. Holds no gate.

## Next

Continue HTTP-verifiable rows (MCP tool surface, ranking monoculture, manifest honesty) during the drain; then embedding-class rows after the one production backfill-embeddings; browser-bound rows in the soak window; calendar rows across the recurrence window. Aggregate into the exit-plan §1 condition-3 evidence pack before asking Littlebird (exit condition 8). Do not claim exit until Littlebird confirms.
