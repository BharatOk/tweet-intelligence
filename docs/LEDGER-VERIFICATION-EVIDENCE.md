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

## Not mutated

No ledger status changed. No `ObservedFailures.md` edit. No production DB handle opened by this sweep. Core health unchanged afterward: X 1323 / Y 843, drain boxes 196 done / 131 pending, gate open, worker alive.

## Next

Continue HTTP-verifiable rows (MCP tool surface, ranking monoculture, manifest honesty) during the drain; then embedding-class rows after the one production backfill-embeddings; browser-bound rows in the soak window; calendar rows across the recurrence window. Aggregate into the exit-plan §1 condition-3 evidence pack before asking Littlebird (exit condition 8).
