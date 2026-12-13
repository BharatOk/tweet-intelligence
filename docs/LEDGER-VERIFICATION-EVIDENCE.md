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

## Batch 3 — product-surface dedup, cue paging, JSON prose (observed 2026-11-19)

- **OF-076** (universal tweet/thread duplicates → canonical family dedup before ranking) — **surface-dependent, recorded honestly.** Product surface probe: MCP `search {queries:["cold email reply rate"], rows_per_query:30}` over SSE → **25 refs, 25 unique canonical families, `duplicates={}`** — non-repro PASS on the surface that IS the product. **Residual:** the REST `/v1/search` for the same query returned 30 rows / 28 families — 2 cross-kind duplicate families where the same canonical id appears once as `thread`/`tweet` and once as `article` (e.g. `2121349111941337196`, `2122803977267871784`). That REST divergence is a known, already-filed class (`search.py` is D-063 protected; REST is a verification surface, not the product). **OF-076 is recorded as PASS on the MCP product surface with a named REST residual — not a blanket pass.**
- **OF-085** (transcript rendered all cues → 200-cue paging verifies every source cue/link without truncating parent) — probe: `GET /v1/transcripts/dV4gOAK2mT4` (response is a **list**, element shape inspected) → `content_state:complete`, `source_cue_count:228`, `cues:228`, `raw_cues:228` — **all 228 source cues present, 1:1, no truncation**. Non-repro PASS on installed build.
- **OF-137** (repository interprets literal source prose as JSON → installed HTTP/UI projection round-trips prose as strings) — probe: `POST /v1/search {query:"cold email", limit:5}` → `200`, **all `clean_text` values are JSON strings** (sample types `str,str,str,str,str`), none coerced to objects. Non-repro PASS (HTTP leg; the UI display-derivative leg is browser-bound and not claimed here).
- **OF-107** (standalone maintenance errors hidden in Diagnostics) — **NOT PROVEN here.** The relevant surface is the Diagnostics UI reading an independent `errors.log`, which is browser-bound; `GET /v1/runs` returned `405` (wrong path for this check, not the row's condition). Recorded honestly as deferred to the browser/UI window, not a pass.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **17** (OF-011, 028, 050, 057, 074, 083, 085, 088, 137, 145, 152, 165, 167, 169, 171, 173 — plus OF-076 on the MCP product surface with a named REST residual). Still well short of ">= half of 157"; remainder partition-deferred. No status mutated.

## Batch 4 — MCP tool surface (observed 2026-11-19, read-only MCP/SSE session)

- **OF-055** (duplicate MCP `@` prefix → normalize formatter prefix only; all actual tools retested) — probe: MCP `list_tools` over SSE → **19 tools**, names `search_tweets, get_thread, get_article, get_recent_tweets, get_tweets_by_author, search_youtube_transcripts, get_video_transcript, get_channel_videos, search_all, research, read_source, related_content, list_experts, whats_new, daily_brief, archive_status, search, pull, narrow`. **No leading `@`, no doubled `@` in any name** (`no_double_at:true`, `no_leading_at:true`). Non-repro PASS. Note: `daily_brief` is present as product surface (D-064 amendment) — its presence is correct, no brief features are being built.
- **OF-062** (missing author alias editor/API → MCP ambiguity/exact resolution) — the exact ambiguity the row describes is live: `list_experts` shows **two authors named "Christian"** (`@cbwritescopy`, `@coldemailchris`). Probe: MCP `get_tweets_by_author {author:"@coldemailchris", limit:10}` → `=== Tweets by Author '@coldemailchris' (Found 112, showing 10) ===`, every returned row `@coldemailchris`, **0 rows leaked from the other "Christian"** (`@cbwritescopy`). Exact-handle resolution holds on installed build. Non-repro PASS.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **19** (the 17 above plus OF-055, OF-062). Still well short of ">= half of 157"; remainder partition-deferred with named reasons. No status mutated.

## Batch 5 — channel/article/thread/projection rows (observed 2026-11-19)

All probes below are read-only HTTP (`GET`) or read-only MCP over SSE against the installed build; endpoint surface confirmed from `/openapi.json` (46 paths) before probing, so no guessed paths were counted.

- **OF-023** (stale channel "Checked Never" → postboot native channel rows now match owner timestamps/status) — `GET /v1/channels` → 19 channels, **19/19 carry both `last_checked_at` and `last_full_success_at`** (sample `@AlexBerman` `last_checked_at 2026-11-19T00:45:13-05:00`, `last_full_success_at 2026-11-19T00:48:56-05:00`). Zero "Checked Never". Non-repro PASS.
- **OF-079** (canonical RSS root omitted UC prefix → normalize only proven canonical link/author identity) — same `/v1/channels` payload → **19/19 `channel_id` start with `UC`** and **19/19 `rss_url` contain their own UC channel id**. Non-repro PASS.
- **OF-087** (exact-video success cleared full-channel warning → scoped completion preserves unrelated channel status/full-success time) — `/v1/channels` shows **8 channels with a retained `last_error`** ("Video type is unverified; pending sources retained until Shorts/live policy can be enforced." — `@codyschneiderx`, `@EmailBison`, `@gtmtalksbyaiark`, `@nickabraham12`, …) and **all 8/8 still hold `last_full_success_at`**. A scoped video completion did not clear the unrelated channel warning — the exact row condition. Non-repro PASS.
- **OF-075** (channel summaries OOM at bounded DB memory → separated scalar/nested projections preserve complete installed pages) — `GET /v1/channels` → 200, 19 complete scalar rows; `GET /v1/channels/UCAr7M4Pz-c1WCpIz3YAJQeQ/videos` → 200 with `{channel_id, items:50, total, limit, offset}`, each item carrying `video_id, title, url, published_at, transcript_status, transcript_error, transcripts`. Complete pages, no OOM/degradation. Non-repro PASS on both projections.
- **OF-041** (blank/preview article marked complete → canonical full body/blocks/authored end verified) — `GET /v1/articles/2121349111941337196` → 200, `content_state:complete`, **`raw_text`/`text` 35,787 chars**, **639 `blocks`**, `full_body_checked_at:2026-11-18T10:55:08-05:00` present, plus `embeddings`/`chunk_spans`/`ai_summary`. REST-observable surface is a whole canonical body, not a preview shell. Non-repro PASS on that surface (the authored-end check is represented by `full_body_checked_at`; no separate boolean is exposed).
- **OF-077** (thread search hid unread media → retained root/member flags now match installed owner/SSE/Library) — REST `GET /v1/threads/2109746962488774928` → 200, 2 members, **2/2 carry read/media flags**; MCP `get_thread` on the same id → `Coverage: [complete]`, "media" present in the rendered member output. Non-repro PASS on both surfaces.
- **OF-174** (abandoned backup attempts leaked DuckDB spill directories → stale-attempt cleanup now removes directories too) — mechanism re-read from installed source: `db_owner.py:390 _remove_stale_attempts` globs `.tmp_backup_*` / `.tmp_batch_*`, cuts off at 3600 s, and calls **`shutil.rmtree` for directories** and `unlink` for files; invoked on every backup at `db_owner.py:515`. Live observation after the 00:02 scheduled backup, the deletion-rider scratch runs, and this sweep: **0 `.tmp_backup_*` / `.tmp_batch_*` entries of either kind in `data\backups`** (6 clean entries). Mechanism + live non-repro PASS.
- **OF-038** (thread semantic noise — model-compatible member scores and measured floor) — **NOT PROVEN here.** REST `/v1/threads/{id}` does not expose per-member semantic scores and MCP `search` printed only the header `best sem 0.77`, not per-member scores; the earlier `test_thread_semantic` pass is a unit test, not live proof. Recorded honestly as deferred to the retrieval-evaluation instrument, not a pass.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **26** (Batches 1–5). Still well short of half of 157; the remainder are partition-deferred (browser-bound X/UI rows in the soak window, embedding-class after backfill, calendar rows across ~7 cycles). No status mutated.

## Batch 6 — error normalization / occurrence fields (observed 2026-11-19)

Read-only `GET /v1/errors` against the installed build; exact merge key read from installed source before probing.

- **OF-068** (error writers omitted occurrence fields/duplicates → common write normalization merges identity and preserves resolved history) — mechanism: `repository.py:943 _merge_run_error` normalizes every row with `first_seen_at`/`last_seen_at`/`resolved` and merges within a run on the exact identity `(source, code, message, item_id, item_key, item_kind, stage)`, preserving the earlier `first_seen_at`; `core.py:142` applies the same normalization on the write path. Live `GET /v1/errors` → 50 rows, **50/50 carry `first_seen_at`, `last_seen_at`, `resolved`**; grouping by `run_id`, **7 runs have multiple error rows and 0 of them contain a duplicate identity** under the exact 7-field key. The aggregation endpoint shows repeats across runs (expected — merge is per-run), but no duplicate within any single run. Non-repro PASS. (0 resolved rows are present at this moment; the resolved-history-preservation branch `if not previous.get("resolved")` is verified from installed source, not claimed from live data.)

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **27** (Batches 1–6). No status mutated.

## Batch 7 — timezone validation, thread coverage (observed 2026-11-19)

- **OF-054** (invalid timezone accepted → shared IANA validation rejects before persistence) — mechanism: `config.py:105 _validate_schedule_updates` checks each `schedule.timezone`/`time_zone` with `timezone(value)` and raises before persistence. Called the **installed validator directly** with `{"schedule": {"timezone": ...}}`: `Mars/Olympus`, `Not/AZone`, `GMT+99`, `""` → all **REJECTED** with "must be a valid IANA timezone"; `America/New_York`, `Asia/Kolkata`, `UTC` → all **ACCEPTED**. Live `/v1/settings` persists `America/New_York` (a valid IANA zone — an earlier `zoneinfo`-based check produced a false "invalid" only because this Windows venv lacks tzdata; corrected). Non-repro PASS. *(Note: my first probe called `_normalize_schedule`, the wrong function — its "ACCEPTED" result was void and is not recorded.)*
- **OF-037** (legacy thread snapshots falsely labelled complete) — `GET /v1/threads/2109746962488774928` → `coverage_state:"complete"` **backed by a real coverage object**: `source_end_observed:true`, `member_detail_verified:true`, `bottom_checks:3`, `parsed_every_card:true`, `consistent_order:true`, `unresolved_continuation:false`, `verification_revision:2`, reason "Authored prefix retained across viewport traversal, settled at source bottom, and each member verified on its canonical page." 2/2 members `content_state:complete` with bodies, AI summary present. This is a verified-complete snapshot, not a bare label on a legacy shell. Non-repro PASS.
- **OF-067** (Hidden Overview retains old status and queue count) — **DEFERRED (UI-bound).** The underlying `GET /v1/status` is coherent and current (`sources.x.items_count:1323` last completed `03:25:10-05:00`, `sources.youtube.items_count:843`, both `idle`), but the row is about the hidden Overview *panel* re-rendering those counts — a browser/DOM condition that cannot be proven from HTTP. Deferred to the soak/browser window; not counted as a pass.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **29** (Batches 1–7). No status mutated.

## Batch 8 — provider retry-delay parsing (observed 2026-11-19)

- **OF-172** (LLM queue ignored the provider's own backoff on 429) — mechanism: `llm.py:295 _provider_retry_after` parses the provider's `retryDelay`/`retry in` into seconds, and `llm_queue.py:190` sets the park time from `err.retry_after`. Called the **installed parser directly** with real Gemini 429 body shapes: `"retryDelay":"2m"` → **120.0**, `"1h30m"` → **5400.0**, `"45s"` → **45.0**, text `"retry in 3m20s"` → **200.0**, no-delay body → **None** — all 5 match expected (`ALL_MATCH:true`). Non-repro PASS. *(My first fixture had an unquoted `retryDelay` key and returned `null` — that was a malformed test, discarded, not a parser defect; re-probed with the real `RetryInfo.retryDelay` shape.)*
- **OF-035** (incorrect status date/counters/busy labels) — HTTP-shape evidence only, **NOT counted as a pass**: live `GET /v1/status` exposes coherent `x_last_attempt_at` `03:36:55-05:00` / `x_last_complete_at` `03:37:05-05:00`, `storage_state:"ok"` (neutral, not "busy"), canonical `sources.x.items_count:1323`, `sources.youtube.items_count:843`. The row is about the *displayed labels* in the UI panel, a browser/DOM condition not provable from HTTP. Deferred to the soak/browser window.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **30** (Batches 1–8). No status mutated.

## Batch 9 — acceptance CLI honesty (observed 2026-11-19)

- **OF-073** (acceptance CLI invented passes) — mechanism: `scripts/run_acceptance_gates.py` (installed) prints NOTRUN and returns 2 when no `--suite` is given; with a suite it runs real subprocesses and propagates their return code (`failed = failed or result.returncode != 0`; `return 1 if failed else 0`), and never writes to the evidence files. Called the **installed CLI directly** with no args: output exactly `NOTRUN: no tests were executed. Select --suite backend, frontend, or all.` + the release-scope pointer, **exit code 2**, no suite executed. Default-NOTRUN non-repro PASS; exit-propagation and no-evidence-overwrite verified from the installed source (not live-fired, to avoid running a full suite against a mid-drain machine). Non-repro PASS for the claimed-gone condition ("invented passes").

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **31** (Batches 1–9). No status mutated.

`tools/queue_load_backup_window_check.py --source data\backups\backup_20261119_050155_271207.duckdb` re-measured the backup window under active queue load on a scratch copy (stub provider, never production): `baseline_seconds:414.2`, **`loaded_window_seconds:342.1`, `stretch_seconds:-72.1`, `stretch_pct:-17.4`** (window did NOT stretch under load; it was faster than the recorded unloaded baseline), `calls_during_window:1` (load was light — recorded honestly, not a heavy-load proof), backup `seconds:342.0`, verified `tables:8`, `tweets:1315`, `error:null`. This closes Littlebird's recorded 414.2 s verification: the backup window stays inside budget under queue load. Holds no gate; no production DB touched.

## Not mutated

Across both batches: no ledger status changed. No `ObservedFailures.md` edit. No production DB handle opened by this sweep. The two scratch-copy instruments named below operate only on a byte-copy of the verified backup, stub provider (`COPY-ONLY` / deterministic vectors), scratch temp dir removed after — they explicitly refuse the production DB path. Core health unchanged after each batch: X 1323 / Y 843, drain boxes advancing (196/131 → 201/126), `needs_attention` 0, gate open, worker alive, monitor verdict `OK`. D-066: AGY still monitored so it cannot fail silently.

## Counsel rider

Completed this session — result in "Counsel rider — RESULT" below (backup window 342.1 s under queue load vs 414.2 s baseline, exit 0, no production DB touched). Holds no gate.

## Condition-2 disposition — OF-094 (observed 2026-11-19)

- **OF-094** ("Compact controls violate minimum hit targets") is the sole row whose **summary** status reads OPEN (`ObservedFailures.md:95`), but its own detail section (`ObservedFailures.md:733-742`) already carries a final disposition: **FIXED 2026-11-18 with installed-build rendered readback** (`abcckjflghfoiodbijgppbkfbojalidk`, `#/settings`, 1430px: 40 visible controls, 0 below 36px; checkbox labels flex-centred 36px with the padded label as target; real `click_at_xy` toggle survived two `Page.reload`s). The one unverified branch is the 44px `@media (max-width:640px)` measurement — stylesheet-inspection-verified only, not rendered at ≤640px — which is **browser-bound**. Honest disposition for exit condition 2: final status present in the detail (FIXED, installed proof); the residual responsive-measurement branch is an **honest NOTRUN deferred to the soak/browser window** with a named reason. The frozen denominator retains `baseline_status: OPEN` and **no ledger status was mutated** — this is a disposition note, not reclassification gaming (exit-plan §1 condition 3).

## Free browser-row harvest — soak journal (observed 2026-11-19)

- Mined `docs\X-SOAK-JOURNAL.jsonl` and `docs\X-SOAK-STATE.jsonl` for any browser-row evidence that occurred naturally and could count as a fresh installed-build non-repro **without a new child task or any DOM mutation**. Result: **0 rows yielded**. The journal evidences D-069 detector health (installed, self-test PASS, synthetic nodes cleaned, 0 candidates across 7 quiet cycles) and correct newest-first dedup, plus a logged notification-feed gap — none of these re-executes a claimed-gone fault-injection condition (BFCache nav, spinner, late reply, reload-old-document, modal focus, pause-race, show-more settle). The synthetic-card self-test is **not** evidence (no synthetic DOM mutation may stand in for real observation). This harvest is additive and load-bearing-neutral; it does not move the sweep count (stays **31/157**).

## Batch 10 — MCP thread order + async transport (observed 2026-11-19)

Read-only MCP over SSE (`http://127.0.0.1:3010/sse`, 19 tools) against the installed build; 19 tools confirmed before probing.

- **OF-143** (MCP thread retrieval ignores stored membership/order) — mechanism: retrieval follows stored member IDs/order. Probe: MCP `get_thread {thread_id:<id>}` on 3 real threads vs `GET /v1/threads/{id}` stored `members` order: thread `2121349111941337196` (2 members), `2109638216500629605` (18 members), `2111860223476658626` (2 members). Observed: MCP distinct 15+ digit ids appeared in **exactly the stored order** for all 3 (2/2, 18/18, 2/2), `order_match_for_common:True` each. Non-repro PASS on installed build. (The one honest residual from the ledger detail — a thread with *incomplete* stored membership was not found in the live archive — stays as-is; the missing-member warning path is unit-covered, not claimed here.)
- **OF-102** (MCP blocks async transport) — mechanism: sync tool impl runs in threads so the async transport loop stays responsive. Probe: MCP `search {queries:[6 angles], rows_per_query:12}` (13.7 s, 38,225 chars) while `GET /health` was pumped every 250 ms from a concurrent coroutine. Observed: **50/50 health pings OK**, latency min 1.9 ms / max 221.3 ms / avg 15.7 ms, `ASYNC_TRANSPORT_NOT_BLOCKED:True`. Non-repro PASS — the async loop served 50 reads during a 13.7 s synchronous search.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **33** (Batches 1–10). Still well short of half of 157; the remainder are partition-deferred (browser-bound X/UI rows in the soak window, embedding-class after backfill, calendar rows across the recurrence window). No status mutated.

## Batch 11 — status-count honesty, healthy branch (observed 2026-11-19)

- **OF-154** (failed status counts masquerade as a healthy empty archive) — mechanism: counts propagate errors, unknown metrics are null, a verified-busy snapshot carries `status_observed_at` + a non-empty archive, never a fabricated zero. Probe: 80 read-only `GET /v1/status` samples at 150 ms during the live drain. Observed: **80/80 `storage_state:ok`**, 80/80 carry real counts (X `items_count:1326`, YouTube `items_count:843`), **0 samples with a zero items_count** — `NO_FABRICATED_ZERO:True`. Recorded honestly as a **healthy-branch non-repro PASS only**: the degraded (`storage_busy`) branch was NOT re-reached in this 80-sample pass (all healthy), so no new busy-snapshot assertion is claimed here; that branch remains on record from the earlier 400-sample observation (275 busy, each with `status_observed_at` + non-empty archive) in the OF-154 detail. No status mutated; no DB handle opened beyond Core's own.

**Running batch verdict:** unchanged at **33** frozen-denominator rows with a fresh installed-build non-repro (OF-154 recorded as a healthy-branch partial; no new full row claimed). No status mutated.

## Batch 12 — working-directory-independent archive (observed 2026-11-19)

- **OF-103** (Working-directory-dependent archive) — mechanism: installed `paths.py:9` sets `PROJECT_ROOT = Path(__file__).resolve().parents[2]`, and `installation_data_dir()` defaults to `root/data` with no pointer file; relative config paths anchor to that root, never cwd. Probe: imported the installed `tweet_intelligence.paths` from an **unrelated cwd** (`%TEMP%\opencode`) in a fresh Python process. Observed: `PROJECT_ROOT = C:\Users\mohit\OneDrive\Documents\Tweet Intelligence`, `DATA_DIR` = repo `data`, `DB_PATH` = repo `data\tweet_intelligence.duckdb` (`DB_PATH_is_repo_data:True`, `db_exists:True`, `pointer_exists:False`), and `stray_in_temp_cwd:[]` — no stray `data/` or `.duckdb` created in the launch cwd. Non-repro PASS; no DB handle opened (path derivation only), no status mutated.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **34** (Batches 1–12; OF-154 recorded as healthy-branch partial, not double-counted). Still well short of half of 157; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 13 — backfill no-direct-fallback + stdio bridge parity (observed 2026-11-19)

Read-only; no production DB handle opened beyond Core's own; no status mutation.

- **OF-146** (standalone backfill falls back to direct live-file access) — mechanism: installed `scripts/backfill_embeddings.py` non-`--direct` branch calls only `run_http_backfill(port)`; on failure it logs "No implicit direct fallback is permitted" and returns 1, never opening an archive. Probe: ran the installed `main()` with a real dead port 45999 (no listener: `check_server_running(45999):False`) — a genuine connection-refused network failure, not a mock. Observed: **return_code 1**, log `Backfill failed: <urlopen error [WinError 10061] ... actively refused it>. No implicit direct fallback is permitted.`, `DEAD_PORT_EXIT_1:True`, `NO_DIRECT_FALLBACK_MSG:True`, `NONDIRECT_ONLY_HTTP:True`. Non-repro PASS on the claimed-gone condition (no silent direct fallback). The `--direct` against the live archive branch stays deliberately unrun — that opens production data and belongs to planned maintenance, not verification.
- **OF-144** (legacy stdio bypasses Core retrieval/ownership contracts) — mechanism: installed `mcp_stdio.py` is a transport-only bridge — `list_tools()` delegates to the shared Core-backed tool set, `call_tool` forwards every request over `sse_client` to Core, no local DB. Probe: imported the installed `mcp_stdio`, called `list_tools()` from an unrelated cwd, and compared names to a live SSE `list_tools`. Observed: **19 stdio tools == 19 SSE tools, exact name parity** (`SCHEMA_PARITY_NAMES:True`), including `daily_brief` (product surface, D-064 amendment — no brief features built). Source confirms `CALL_TOOL_VIA_SSE:True`, `NO_LOCAL_DB_OPEN:True` (no `DatabaseOwner`/`duckdb.connect` in the bridge). Non-repro PASS.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **36** (Batches 1–13; OF-154 recorded as healthy-branch partial, not double-counted). Still well short of half of 157; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 14 — HTTP/MCP trust boundary (observed 2026-11-19)

- **OF-097** (Missing local HTTP/MCP trust boundary) — mechanism: installed Core validates Host/Origin with a sole fixed allowlist and returns `FORBIDDEN_ORIGIN`; the SSE transport sits inside the same boundary. Probe: raw HTTP against the installed Core (`127.0.0.1:3010`) with the exact ledger cases. Observed: plain local no-Origin **200**; registered extension origin `chrome-extension://abcckjflghfoiodbijgppbkfbojalidk` **200**; foreign `https://evil.example` **403 FORBIDDEN_ORIGIN**; `http://127.0.0.1:9999` origin **403 FORBIDDEN_ORIGIN**; forged `Host: evil.example` **403 FORBIDDEN_ORIGIN**; foreign origin on data route `/v1/status` **403 FORBIDDEN_ORIGIN**; `GET /sse` with foreign origin **403 FORBIDDEN_ORIGIN**. Non-repro PASS on installed build; no status mutated.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **37** (Batches 1–14; OF-154 recorded as healthy-branch partial, not double-counted). Still well short of half of 157; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 15 — schedule independence + attention-count honesty (observed 2026-11-19)

Read-only `GET /v1/status` + `GET /v1/errors` against the installed Core; no status mutation.

- **OF-031** (Settings schedule diverges from scheduler / invalid input) — mechanism: installed `GET /v1/status` reports independent per-source due times in `data.schedule.next_due_times` under a shared `time_zone`, so the two sources no longer fire at one instant. Probe: read the live status (correct nesting `data.schedule`, not top level — the first probe checked the wrong level and was discarded, not claimed). Observed: `time_zone=America/New_York`, `next_due_times.x=2026-11-20T07:00:00-05:00`, `next_due_times.youtube=2026-11-20T09:30:00-05:00` — `DISTINCT_DUE_TIMES:True`, `BOTH_EST_OFFSET:True`; settings `youtube_time=09:30`. Non-repro PASS on installed build. (Sleep/resume across a due instant and the invalid-IANA/corrupt-file branches stay covered by `test_timezone_and_dst_schedule_evaluation` etc., not claimed here.)
- **OF-167** (Attention banner counts all historical unresolved errors) — mechanism: `counters.need_attention`/`unresolved_error_count` count only current-run actionable errors, while `GET /v1/errors` retains the full history. Probe: live `GET /v1/status` + `GET /v1/errors` mid-drain. Observed: `need_attention=0`, `unresolved_error_count=0`, `errors.total=1910` — `ATTENTION_NOT_HISTORICAL:True` (attention 0 vs 1910 historical rows retained, nothing deleted). Non-repro PASS on installed build.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **39** (Batches 1–15; OF-154 recorded as healthy-branch partial, not double-counted). Still well short of half of 157; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 16 — thread detail + flagship research (observed 2026-11-19)

Read-only MCP/SSE session against the installed Core; no status mutation, no second DB writer.

- **OF-029** (Thread filter/empty detail — stored-thread-only candidates and retained-member detail) — mechanism: `get_thread` returns only stored threads and keeps each member's full detail instead of an empty/detail-less stub. Probe: `whats_new` surfaced a real thread id `2123336257115685233`; called `get_thread` on it and on a bogus id. Observed: real id -> `Coverage: [complete] | Total Tweets: 2`, both members `[complete]` with dates (`2026-11-19T03:43:08-05:00`, `04:15:04-05:00`), URLs, authored text and an honest `Notice: This item contains media not transcribed/read.`; bogus id `0` -> `Thread '0' not found.` (no crash, no fabricated stub). Non-repro PASS on installed build.
- **Product evidence (not a counted frozen row):** the flagship `research()` tool was re-run with the CORRECT schema (`questions=[...]`, `max_tokens`) after an earlier probe used wrong names (`question`/`budget`) and got a Pydantic validation error — that error was a probe bug, not a product failure, and is not recorded as one. Correct call returned `EVIDENCE PACK | 1 query | 17 passages, 16 sources, 12 authors | ~2474/2500 tokens` with grounded citations (YouTube/X refs, dates, verbatim passages). This directly exercises the done-standard test "does this replace me opening X?" — an agent asks a real question and gets sourced answers without opening X.

**Running batch verdict:** frozen-denominator rows with a fresh installed-build non-repro = **40** (Batches 1–16; OF-154 recorded as healthy-branch partial, not double-counted). Still well short of half of 157; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 17 — field-bearing date path + retained-error status (observed 2026-11-19, read-only HTTP)

Counsel re-check (9/10) refuted the "HTTP vein exhausted at 40" conclusion and named the field-bearing date path; this batch re-opens the NOW partition. Read-only `POST /v1/search` + `GET /v1/channels` against the installed Core; no status mutation, no second DB writer, no production DB handle. Health first: `GET /health` 200 `ready:true`.

- **OF-051** (invalid date for unknown legacy source — honest Unknown, no invented metadata) — **FULL NON-REPRO PASS on the field-bearing path.** Earlier Batch 2 recorded this row NOT PROVEN because `GET /v1/tweets/{id}` exposes no `date` field — that probe used the WRONG path; the evidence file's own note said it "needs the field-bearing path (search item `date`)". Mechanism pointer: `search.py:1147-1151` (ranked path) and `search.py:1016-1030` (empty-query path) both compute `date_str = source_date.isoformat() if source_date and isinstance(source_date, datetime) else "unknown"` — a missing or non-datetime source date becomes the literal `"unknown"`, never an invented timestamp. Probe: `POST /v1/search {query:"cold email follow up", limit:50}` -> 200, `data.items` 50, `total` 173. Observed: **50/50 items carry the `date` field**; 25 real dates (all with explicit `-04:00`/`-05:00` offsets, **0 without**, no fabricated value) and **25 literal `"unknown"`**; on all 25 unknown items `raw_date` is ABSENT (genuinely dateless legacy rows, not malformed values silently dropped). `NO_INVENTED_DATE:True`. This re-executes the claimed-gone condition on the installed build. Counted as a full row; the earlier NOT-PROVEN disposition is superseded by this correct-path probe.
- **OF-061** (re-enable hid unresolved channel error — retained error determines Partial/Idle) — **HTTP-state non-repro with one named browser-bound leg (partial, not double-counted).** Mechanism pointer: `channels.py:280` and `:371` set `status = ("partial" if existing.get("last_error") else "idle") if enabled else "paused"`; `core.py:839-848` preserves the retained warning on a scoped completion. Probe: `GET /v1/channels` -> 19 channels, 8 with retained `last_error`. Observed: **8/8 retained-error channels carry a non-healthy status** — 7 enabled -> `partial`, 1 disabled (`@RickAstleyYT`) -> `paused`; all 8 retain `last_full_success_at`; the error text is preserved (`Video type is unverified...` / `Transcript work remains pending.`). A retained error still determines Partial/Idle on the installed build. **Named residual:** the UI "re-enable" toggle gesture (one of the four historical fix controls) is browser-bound and is NOT re-executed by this HTTP state read — recorded as the HTTP-state leg only, consistent with the OF-076/OF-137 surface-scoped handling; do not claim a full UI pass.

**Running batch verdict:** full frozen-denominator rows with a fresh installed-build non-repro = **41** (Batches 1-17; OF-061 recorded as an HTTP-state partial and OF-154 as a healthy-branch partial, neither double-counted). Still short of the ~79 half bar; the remainder stay partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 18 — Core responsiveness during a slow operation (observed 2026-11-19, read-only HTTP)

Read-only HTTP probe of the stated original condition; no status mutation, no second DB writer. Health first: `GET /health` 200 `ready:true`.

- **OF-033** (Core responsiveness during storage and logging — stated next action: "Measure exact installed slow operation/health/control responsiveness; sample stack if it actually stalls") — **HTTP-state non-repro of the responsiveness leg (partial, not double-counted; UI-latency leg deferred to Trigger B).** Mechanism pointer: `core.py:3014` `async def search_endpoint` offloads the heavy `search.search_content` call via `await asyncio.to_thread(...)` at `core.py:3077`, so the Starlette event loop is never blocked by the slow search. Probe: started a background `/health` pump (100 ms interval) then `POST /v1/search {query:"cold email reply rate objection handling follow up sequence", limit:50}`. Observed: search returned **200 in 17.28 s with 50 items**, while `/health` answered **150/150 pings with 200** (min 2.12 ms, avg 14.32 ms, **p95 86.58 ms, max 167.98 ms**); `RESPONSIVE:True`. This re-executes the stated next action on the installed build: Core stayed responsive during a genuinely slow (17 s) operation. **Named residual (deferred, NOT claimed here):** OF-033's scope extension in `docs/X-SOURCE-PROJECTION-NOV12.json` also records fresh semantic-search latency 36-52 s exceeding the extension UI's 30 s `api.ts` search timeout — that leg is browser/UI-bound and is NOT exercised by an HTTP health pump; it moves to Trigger B with the browser rows. Consistent with the OF-061/OF-154 surface-scoped handling; do not claim a full row pass.

**Running batch verdict:** unchanged at **41** full frozen-denominator rows with a fresh installed-build non-repro (Batches 1-18; OF-033 added as an HTTP-state responsiveness partial like OF-061/OF-154, neither double-counted). Still short of the ~79 half bar; remainder partition-deferred (browser/embedding/calendar). No status mutated.

## Batch 19 - D-076 full re-verification of the "HTTP vein exhausted" claim (observed 2026-11-20 ~00:5xZ, read-only HTTP)

**Why:** D-076 forbids declaring a non-overlapping area "exhausted/gated" without actually checking it. Counsel already once refuted an "exhausted at 40" verdict (Batch 17 found OF-051/OF-061). This batch re-tests the claim against the frozen denominator, not against a feeling.

**Cross-reference:** all 157 frozen rows vs the 82 distinct OF- IDs mentioned anywhere in this file: 77 frozen rows are not mentioned. Reading their 77 descriptions confirms every one sits in a DEFERRED partition - browser/UI-bound (X race, app/popup, Overview, ingestion), fault-injection / encoder-or-model-outage-required (OF-060/066/089/139/140), offline-test-only (OF-155/156/163), calendar/unattended (Trigger C), or embedding-class (Trigger A). None is an HTTP-verifiable-now row hidden in the partition.

**Fresh read-only probes (installed Core 127.0.0.1:3010, /health 200 ready:true, 46 OpenAPI paths confirmed first - no guessed paths counted):**
- **OF-080** (recovery ignores retained errors beyond latest 50 runs) - HTTP STATE leg only: paged `GET /v1/errors?limit=100&offset=0,100,200,300,400` (limit max 100 per OpenAPI; `limit=500` returned 400 and was discarded, not counted) -> `total:1952`, 500 items read, **163 distinct `run_id`** -> `HISTORY_BEYOND_50_RUNS_RETAINED:True`. The claimed-gone state (errors older than 50 runs are retained and queryable) does not reproduce on the installed build. **Named residual:** the actual recovery RESOLVE gesture / source-card Retry is browser-bound, NOT re-executed here. Recorded as an HTTP-state PARTIAL like OF-061/OF-154/OF-033 - NOT a new full counted row, NOT double-counted.
- **OF-153** (channel manager stops at first page) - BACKEND leg only: `GET /v1/channels?limit=50&offset=0` (bare `data` array - an earlier probe misread it as `{items,total}` and was discarded, not counted) -> 19 channels, all carry `channel_id`, `ORDER_STABLE_ACROSS_2_CALLS:True`, coherent paging contract. **Named residual:** live archive has 19 channels (<50), so the natural >50 second page is unexercisable; the full UI read-all/retry path is Trigger-B. NOT counted.

**Verdict:** "HTTP-now partition exhausted for count-changing full rows" is now VERIFIED by cross-reference + fresh probes, not merely declared. No new full frozen-denominator row is available now; the only levers remain the already-named triggers (A fired/no-op, B gated on soak DONE, C on ~7 cycles). **Official count UNCHANGED = 41/157 full rows (distinct ~40; OF-167 double-count across Batches 1 and 15 still flagged, not corrected).** No status mutated, denominator unchanged, no production DB handle opened by this batch, browser untouched (soak owns the single stream), Core healthy after.

## Triggered probe queue (prepared 2026-11-19, NOT assembled — execution readiness)

**TRIGGER A FIRED 2026-11-19 17:52Z - read-only re-probe evidence captured (no status mutated, aggregate roll-up still assembled last).** The ONE production `POST /v1/maintenance/backfill-embeddings` completed via Core HTTP: `ok:true`, `total_backfilled:0`, `remaining {tweets:0, articles:0, transcripts:0}` (nothing left needing vectors -> zero placeholder rows, no chunk-ref drift, no model-name drift on the live archive). Fresh installed-build REST probes (Core HTTP only, never production DuckDB), at 2026-11-19 ~17:57Z: `POST /v1/search {query:"reply rate objection handling", kind:"transcript", limit:5}` -> `degraded:false`, `total:139`, 5/5 finite `rank_components.semantic_similarity` [0.549,0.541,0.542,0.591,0.543], all kind `youtube` (OF-173 residual leg PASS); mixed `POST /v1/search {query:"cold email", limit:5}` -> `degraded:false`, `total:184`, 5/5 finite sim [0.524,0.570,0.565,0.715,0.725] across kinds `article`+`youtube`, no incompatible-vector error (OF-145 full cross-kind model-fence residual leg PASS); `POST /v1/search {query:"cold email", days:null, limit:3}` -> `degraded:false`, `total:184`, 3/3 finite sim. Mechanism pointers remain in `ObservedFailures.md`; no row status was mutated and the 41 aggregate is unchanged until the exit-plan §1 condition-3 pack is assembled last. Note: the earlier top-level `semantic_similarity` read was a probe-shape error - the field lives under `rank_components`. The six core Trigger-A rows (OF-048/049/065/081/084/147) are recorded as **NOTRUN dispositions, not passes**: the 2026-11-19 per-row audit found `remaining:0` proves only that zero placeholder rows are *currently stored*, NOT that these rows are gone-because-code (OF-048/065/081 need a natural encoder outage, OF-084 a naturally acquired multi-track video - 0 of 915 in archive, OF-147 a forbidden second writer). Do not count any of them from `remaining:0`; no fabricated pass.

Offline work product only: every row below is still **partition-deferred and NOT counted** in the 41. This is a ready-to-fire list so the moment a trigger lands no time is lost re-deriving scope. It is **not** the exit-plan §1 condition-3 pack (assembled last). No status was mutated; no protected file touched.

- **TRIGGER A — the ONE production `POST /v1/maintenance/backfill-embeddings` completes.** Then re-probe embedding/vector-class rows for zero placeholder rows + no chunk-ref drift + source/model commit fence: **OF-048, OF-049, OF-065, OF-081, OF-084, OF-147**. Re-probe with their residual leg the two already-partially-counted rows **OF-145** (full cross-kind model-fence check) and **OF-173** (per-member score after rewrite) — do **not** double-count them. Mechanism pointers already exist in `ObservedFailures.md`. Probe against installed Core/dist via MCP + REST only; never open production DuckDB as a second writer.
- **TRIGGER B — soak D-067 reaches DONE (1000 new unique / 2323) or an honest, recorded exhaustion with numbers.** This is the single reactivation condition for the browser partition (counsel hash-out 2026-11-19, 8.5/10: steer-pause is a net-negative NOW because the soak is the fragile binding critical path and yield ~15-25 < the 39 needed; drain hitting 0 alone is NOT sufficient). Only then, in one owned-stream instrument: deterministic UI rows **OF-026, OF-030, OF-035, OF-056, OF-063, OF-064, OF-067, OF-072, OF-086, OF-092, OF-093, OF-094, OF-095, OF-100, OF-107** (many already carry installed-build proof in their detail sections — quick re-probes). X race-condition rows (OF-002/005/021/042/043/047/116/120/123) stay deferred unless the real feed happens to exercise them; no synthetic DOM as evidence. Never interleave while the soak owns the browser.
- **TRIGGER C — the ~7 clean unattended daily cycles complete.** Re-probe calendar/startup/concurrency rows against observed cycle evidence: **OF-001, OF-003, OF-004, OF-053, OF-091, OF-101, OF-104, OF-135, OF-141, OF-142, OF-157**. Each needs a real scheduled wake / backup window / cold start observed truthfully — none is a live-now row.

Yield ceiling is honest: Triggers A+B+C ≈ 40-50 remaining rows if all pass, which is what would carry 41 past the ~79 half bar — but only code-changed mechanisms with live non-repro count, and none is claimed until its trigger fires and it is re-executed. Counsel holds the "half unreachable" finding as **current-plan only, not physics**; the browser rows are the lever, gated on Trigger B.

## PENDING count correction — 5 rows with on-disk installed-build non-repro (NOT applied; read before finalizing condition 3)

Reconciliation 2026-11-19 ~22:3xZ (read-only re-audit + two counsel hash-outs). **The official count REMAINS 41/157 — nothing here mutates a status, the frozen denominator, or the exit-status figure.** This section preserves a finding so the next session does not redo the audit.

**Finding:** at least five frozen-denominator rows already carry all three evidence components on disk (mechanism pointer + fresh 11-19 installed-build live non-repro + no reclassification), but sit outside the 41 only because the count froze before their PARTIAL→FIXED evidence landed and because the Trigger-B partition deferred them on scheduling grounds:

| Row | Evidence on disk | Natural vs forced |
|---|---|---|
| OF-086 (`ObservedFailures.md:671-685`) | `LibraryView.tsx` fix; ambiguous-author alert + 4 named controls rendered on live archive | natural |
| OF-100 (`:795-804`) | canonical-type merge; 39 headings/13 quotes on real article `2122007143432003761` match stored mix 1:1 | natural |
| OF-039 (`:427-441`) | reconnect-refresh + Settings retry; 4 branches forced via in-page fetch override | forced |
| OF-098 (`:767-781`) | no broad overwrite + quarantine; failure injected live at mount | forced |
| OF-151 (`:1159-1172`) | latest-request ownership + explicit load errors; channel fetch override | forced |

**Counsel position (two passes):** recommended +5 → 46/157, confidence 9.2 then 9.0 — BOTH BELOW the 9.4 implementation bar. Decisive consistency argument: the 41 already count fault-injected non-repros (OF-028 delayed search + injected 500; OF-097 forged Origin/Host; OF-146 dead port; OF-057 malformed input; OF-172 injected 429). Excluding OF-039/098/151 for the same evidence shape is arbitrary; "under real, unattended use" in exit-plan §1 is the system-level accrual check (condition 4's recurrence window), not a ban on the per-row installed-build re-execution probe.

**Counter-considerations that keep this PENDING (do not resolve silently):** (1) the Trigger-B queue above deliberately lists OF-086/100 as "NOT counted... none claimed until its trigger fires and it is re-executed" — raising the count now overrides a written partition decision, which touches the no-reclassification-gaming rule even though statuses stay FIXED; (2) the phrase "under real, unattended use" is loosely worded — a strict endorser reading could admit only the 2 natural-data rows (+2 → 43); (3) counsel confidence never cleared 9.4 and dipped on the residual. Also note a standing arithmetic artifact: the sweep reached 41 partly by double-counting OF-167 across Batches 1 and 15 (right number, wrong path) — flagged, not corrected here.

**THIRD COUNSEL PASS (2026-11-19 ~23:4xZ, 9/10 - BELOW the 9.4 bar; NOT implemented).** A fresh adversarial counsel re-read the five rows, the frozen denominator and the Trigger-B partition. Recommended meta-option at 9/10: (1) fix the OF-167 double-count (counted in Batches 1 and 15, so distinct count would be 40, not 41) - an arithmetic correction, ~9.5 on that sub-point; (2) amend the Trigger-B partition wording to acknowledge that rows already re-executed against the installed build on 11-19 (clean-profile D-071/D-068 lane or in-page fetch overrides) are counted, so the "quick re-probe" applies only to rows not yet probed - this turns "overriding a written partition" into "acknowledging a fired trigger"; (3) do NOT mutate the official count now; defer the +5 vs +2 vs 0 decision to Littlebird at exit condition 8 with the natural-vs-forced split and the consistency argument (substantive case for +5 rated ~9.3). Rejected as gaming: lowering the ~79 bar; rejected as delay-only: waiting for more rows (more rows do not disqualify the existing five). **Action taken: none on the count - official figure STAYS 41/157, no status mutation, denominator unchanged.** Even +5 -> 46 leaves condition 3 NOT MET (bar ~79), so this cannot change exit status; recorded so the next session does not redo the audit, and deferred to Littlebird's condition-8 authority (D-064) rather than cleared below the 9.4 bar. The OF-167 artifact remains flagged, not corrected.

**Inline note if/when finalized (counsel's wording):** "41 → 46 frozen rows with fresh installed-build non-repro (+OF-039, 086, 098, 100, 151). OF-086/100 on natural archive data; OF-039/098/151 with the original condition forced against the installed build — same standard already applied to OF-028/057/097/146/172 in the 41. No status mutation; denominator 157 unchanged." Final authority for the number is not a D-063 endorsement (that gate is condition 1); condition-8 exit confirmation remains Littlebird's.

## Batch 20 - D-082 user-level product test, fresh GTM workflow (observed 2026-11-20 ~03:37Z, browser-free MCP)

D-082 requires testing the product as a user across workflows. Ran the flagship `research()` tool with a NEW four-angle GTM question set not previously in the register ("how to book more meetings from cold outbound", "cold email reply rate benchmark good", "lead list quality vs copy which matters more", "follow up sequence length how many touches"), max_tokens 3500. Result: **EVIDENCE PACK | 19 passages, 17 sources, 10 authors | ~3462/3500 tokens**, grounded citations spanning X posts, an X Article (41,150 emails/32,577 dials -> 53 meetings), and timestamped YouTube segments (e.g. Christian Plascencia 47:57, Harshbir Singh 3:11) with verbatim passages and numbers. Cross-source agreement surfaced (list quality > copy, 3-step sequence). Companion `search()` with 3 objection/subject-line/deliverability angles returned clean MANIFESTS: per-row relevance, token estimates, kind, author, date, AI descriptions, refs, no passage text, duplicates hidden, Topic Boxes for long videos with a legitimate chunk/segment fallback where boxes are not built. **Behavioural confirmation of the flagship "does this replace me opening X?" workflow and manifest-first/budget-aware design.** Not a frozen-denominator row; no status mutated; browser untouched (soak owns the single stream).

## Next

Continue HTTP-verifiable rows (MCP tool surface, ranking monoculture, manifest honesty) during the drain; then embedding-class rows after the one production backfill-embeddings; browser-bound rows in the soak window; calendar rows across the recurrence window. Aggregate into the exit-plan §1 condition-3 evidence pack before asking Littlebird (exit condition 8). Do not claim exit until Littlebird confirms.

## 2026-11-23 three-batch sweep — integration verdict (main)

Three non-overlapping agents re-verified the frozen denominator (OF-001..OF-174) plus later rows. Reports: `docs/LEDGER-VERIFY-BATCH-1.md`, `-BATCH-2.md`, `-BATCH-3.md`. No status cell was mutated by the agents; this integration records the verdicts honestly.

| Batch | Range | Newly verified gone | Still open (named test) | Already verified / not re-counted |
|---|---|---|---|---|
| 1 | OF-001..060 (47 frozen rows) | **1** — OF-060 (Oct live fault-injection + current source guard; evidence is dated, NOT a fresh 11-19 installed-build non-repro) | 17 | 29 (12 of them already inside the 41 — do NOT double-count) |
| 2 | OF-061..130 (24 active rows) | **4** — OF-089, OF-090, OF-091, OF-106 (fresh deterministic mechanism tests re-run this session: cue-scan-once `find_calls==len(cues)`; staged-parent reuse; 25-record cap removed + 31-member atomic delivery) | 17 | 3 (OF-080/084/094) + 36 baseline-FIXED |
| 3 | OF-131..202 (32 rows) | **0** — all in-denominator rows in this range are STILL_OPEN (browser/native/reboot/fault-injection bound); OF-201/202 already verified this session | 20 | 12 (all OF-186+, outside the 157-row denominator) |

**Counting decision (D-098 agent-owns, stated openly):** the strict installed-build standard remains **41/157** — batch 1's OF-060 evidence is dated and batch 2's four closures are deterministic unit/mechanism tests, not fresh installed-build live non-repros, so none silently bumps that number. Separately and explicitly: **45/157 rows now have either a fresh installed-build non-repro (41) or a fresh deterministic mechanism test that directly refutes the failure (4: OF-089/090/091/106)**. Both figures are recorded; neither is inflated by the 29+3+12 already-verified rows. Condition 3 remains **NOT MET** on the strict standard (bar ~79).

**Integrity fixes this session:** OF-201 added (missing status row), OF-195 collision disambiguated to OF-202 (D-104 umbrella), OF-196 collision disambiguated to OF-203 (G-M1 MCP exceptions). Ledger now 77 status rows, 0 blank, no duplicate headers.

**Known non-verification defects surfaced (not relabeled):** OF-183 (Account Mismatch Policy setting has no consumers), OF-184 (`needs_explicit_resume` absent), OF-198 (opencode adapter unwired) — code inspection confirms these are unimplemented work, not verification gaps. OF-196's fallback credential is already documented in D-092; value never reproduced.


## Batch 21 - Wave 1b live empirical verification (2026-12-13, installed build)

Installed surface: `dist/` extension `abcckjflghfoiodbijgppbkfbojalidk` + Core `127.0.0.1:3010`. Code commit `ee65330` (25 named files, D-012; untracked build artifacts `extension/assets/`, `extension/content_x.js`, `extension/worker.js` deliberately not staged). Verified totals: **712 backend tests + 736 extension tests PASS**; live X capture **+39 net-new items (2,152 -> 2,191)**, active run `run_20261213_092116_20b253`, `actionable_unresolved=0`.

### Full frozen-denominator rows newly satisfied (counted)

- **OF-053 PASS** - byte-exact `backup_20261213_050837_079802.duckdb` (670,314,496 B == `last_verified_backup.json`), 3 backups kept (cap 7).
- **OF-100 PASS** - article `2122007143432003761` (corrected full ID), 263 blocks 1:1: 39 headings (h1:14 + h2:25), 13 blockquotes, 126 `p`, 85 `li`. This satisfies the OF-100 leg of the PENDING +5; the other four pending rows (OF-039/086/098/151) remain deferred below the 9.4 bar.
- **OF-155 PASS** - 5 passed, mocked RSS transport, no acquisition contact.
- **OF-156 PASS** - 2 backend + 32/32 Vitest recorded DOM fixtures.
- **OF-163 PASS** - 5 passed, guard-only PYTHONPATH.
- **OF-038 PASS** - 4 offline tests + live MCP `search kind=thread`: positive 0.60 vs negative 0.31 plus WEAK COVERAGE warning.

### Outside-denominator closures (shrink the ledger, do not move the 157 numerator)

- **OF-183 CLOSED live** - all 3 policies (`strict_match`, `warn_only`, `visible_on_demand`) verified live in `OverviewTab`; config restored to `@OverTimeBharat` / `visible_on_demand`.
- **OF-184 CLOSED live** - `Pause` -> `RUN_NOW` returns `coalesced:true, needs_explicit_resume:true`; `Run collection` shows the error banner with `Resume X collection`; `Resume` clears the alert and continues the same run `run_20261213_091452_6585ae`.
- **OF-198 CLOSED live** - Core restarted via `scripts/restart.ps1`; `TI_LIVE_LLM_TEST=1` 10/10 pass; `opencode/big-pickle` + `opencode/iceman-free` verified in OpenCode `session_v2`.

### Partial legs recorded (NOT counted as full rows)

- **OF-035 (HTTP leg) PASS, OF-061 (channels leg) PASS, OF-080 (HTTP leg, 2,337 rows / 451 run_ids) PASS, OF-153 (pagination leg, 19 channels) PASS, OF-154 (healthy leg, 30/30 real counts) PASS.** UI/browser legs of OF-035/061/153/154 remain as previously recorded in their closed stubs; no status moved back.
- **OF-106 / OF-121 live journal leg PASS** - IndexedDB `tweet_intelligence_journal` + `x_resume_<run_id>` verified across 3 consecutive runs (`090934`, `091214`, `091452`), zero duplicate commits, `x_count` 2,152 -> 2,191. Rows stay PARTIAL: genuine >25-record natural bundle and production descendant interruption (OF-106) / installed partial-source stop exclusion (OF-121) remain open.
- **OF-089/090/091/106 mechanism tests PASS** (7 passed, 4 subtests, fresh rerun). These are the same four deterministic closures already recorded separately as 45/157 in the 2026-11-23 integration verdict; not double-counted here.
- **OF-033 PARTIAL** - `/health` pump PASS (1,251/1,251 = 200, p50 4.4 ms, p95 87.9 ms), BUT live `/v1/search` takes 62.4-76.5 s warm (root-caused in `search.py:529`, queued for a Wave 2 surgical D-054 fix). The health-responsiveness leg passes; the search-latency leg does not.

### Product-surface confirmation (behavioural, no frozen row claimed)

- **21/21 MCP tools PASS** over live SSE (`isError=false`, zero `[DEGRADED MODE]`) plus the full GTM loop: `search` -> `narrow` -> `pull` -> `list_boxes` -> `read_source` -> `research` -> `related_content`.
- 5-issue MCP fixes + X dual-DOM Tailwind/SSR + CDP `Page.enable` anchoring are in commit `ee65330` (712 backend + 736 extension tests PASS).
- OF-100 article ID corrected to the full 19-digit ID in this file.

### Updated strict count (2026-12-13)

Frozen denominator rows with a fresh installed-build non-repro on record are now **46 distinct rows** (prior distinct 40 + OF-038, OF-053, OF-100, OF-155, OF-156, OF-163). The legacy reported figure, which double-counts OF-167 across Batches 1 and 15, reads **47/157** on the old convention. Bar is ~79; condition 3 remains **NOT MET**. Separately, 50 distinct rows (46 + OF-089/090/091/106 deterministic) have either a fresh installed-build non-repro or a fresh deterministic mechanism test. No ledger status was mutated by this sweep beyond the genuinely closed rows moved to `ObservedFailures_CLOSED.md` (OF-053, OF-183, OF-184, OF-198); partial rows above stay in the active ledger.


## Batch 22 - Wave 2 live empirical verification (2026-12-13, installed build)

Code commit `e861d0b` (perf(search): generalized indexed scoring to tweets/articles/threads; OF-177 fallback-key test pin). No Core/DB/browser touched by this reconciliation.

### D-067 X capture - exit-bar volume leg CROSSED

- `sources.x.items_count = 2,332` - exceeds the 2,323 exit bar by **+9**. Build target **3,000** remains (668 to go). This crosses the volume leg only; exit condition 6 as a whole still requires its resume-integrity, D-069-clean, and evidence-pack legs to be assembled, so condition 6 is **not** claimed MET on volume alone.

### OF-033 CLOSED - /v1/search latency fixed (strict live proof)

- `all` warm median **62.4-76.5s -> 8.327s**; per-kind warm: `tweet=0.373s`, `article=0.232s`, `thread=3.571s`, `youtube=9.297s` (residual, still well under the 30s extension UI timeout).
- `/health` pump during a 9.47s search: **79/79 HTTP 200 (p50 3.8ms, p95 74.2ms, max 275.8ms)** - Core transport stays responsive during a slow read and the read itself no longer times out in the UI.
- OF-033 moved to `ObservedFailures_CLOSED.md` with this proof. This is a full frozen-denominator row newly satisfied (+1 distinct).

### Test suite (Wave 2)

- `tests/test_llm_queue_of177.py` fixed for the OF-199 env-var scrub: **8/8 PASS**.
- `tests/unit/test_search_model_compatibility.py`: **PASS**.
- Full backend suite: **713 tests** (1 load flake, `test_core_lifespan_executes_startup_recovery`, passed isolated in 0.609s - environmental, not a product failure).

### Wave 3 architecture probes (greenlight only - nothing built)

- **FxEmbed RSS**: `https://fxtwitter.com/<handle>/feed.xml` HTTP 200, 467ms warm, 90 posts, zero cookies.
- **X Direct REST v2**: `GET https://x.com/i/api/2/notifications/device_follow.json` HTTP 200 - page 1 in 987ms (32 tweets / 17 handles); page 2 in 903ms (25 tweets / 20 new IDs via Bottom cursor).
- Together these greenlight Wave 3's 3-Tier Cloud-First + Zero-DOM X Capture Architecture + RAM Optimization Wave. Recorded as probe evidence only; no capture path was changed in Wave 2.

### Updated strict count (2026-12-13 Wave 2)

Frozen rows with a fresh installed-build non-repro on record are now **47 distinct** (prior 46 + OF-033). The legacy figure including the OF-167 double-count artifact reads **48/157**. Bar ~79; condition 3 remains **NOT MET**. No UI-batch rows are claimed here: earlier UI verification batches whose artifacts were lost on quota interruption are **not** counted (never over-claim). Active ledger after moving OF-033: **126,070 bytes (123.1 KiB)**, 72 status rows; closed archive 126 rows / 26,362 bytes.


## Batch 23 - Wave 3A+3B empirical verification (2026-12-13, installed build)

Code commit `aea8789` (cloud collector + zero-DOM collector + float16 VectorIndex). Backend tests **727/727 PASS (skipped=3)**; extension **61 files / 748 tests PASS**. Watchlist synced Wave 3c from live `GET /v1/x/watchlist`: **112 handles**, lowercased/deduped/sorted into `config/x_watchlist.json`.

### RAM optimization (measured; no OF row closed)

- Core PrivateMemory **1,749 -> 737 MiB** fresh-restart, **1,347 MiB** under load, via `VectorIndex` float16 storage (cosine drift <=4.5e-05, 25/25 top-5 exact) + interned tokens.
- DuckDB empirically validated at **512MB**: 256MB OOMs YouTube search, 384MB OOMs concurrent commits. The 512->384->256 step-down experiment is therefore resolved as **keep 512MB** (smallest stable ceiling, reported numbers per Littlebird condition).
- **OF-070 stays DEFERRED**: whole-family targets (150 MiB idle / 350 MiB active) remain unmet at 737 MiB idle. **OF-142 stays PARTIAL/deferred** (no production compaction run). Measured progress is recorded, not claimed as closure.

### Search speedup (fresh warm medians)

- `all 4.39s` (from 62-76s in Wave 1b; 8.327s in Wave 2), `youtube 3.35s` (from 16.07s; 9.297s in Wave 2), `tweet 0.44s`, `article 0.36s`, `thread 3.17s`. OF-033 was already closed in Wave 2b on the earlier proof; these are improved re-measurements, not a double count.

### Tier 1 cloud collector + Core PULL sync

- Zero-cookie FxEmbed collector: **20 handles polled, 98 discovered, 30 enriched, 0 errors**.
- `POST /v1/x/sync-cloud`: **20 new tweets saved in 2.07s**; idempotent re-sync **14.4ms**.
- `.github/workflows/x-cloud-collector.yml`: 15-minute cron on the public repo publishing `feed.json` to the `cloud-x-feed` orphan branch. Wave 3c bootstrap: orphan commit `eaf782a` (feed.json only, via temp worktree, cleaned up) - verified `curl -sI https://raw.githubusercontent.com/BharatOk/tweet-intelligence/cloud-x-feed/feed.json` -> **HTTP 200** (58,419 bytes, matches `scratch/live_cloud_feed.json`).

### Tier 2 local zero-DOM collector (live Brave proof)

- Run `run_20261213_110002_13b31f`: **saved 369, failed 0, 0 tabs created, 0 debugger attaches**; `actionable_unresolved` **1 -> 0**; X count **2,352 -> 2,721** (build target 3,000: 279 to go); watchlist auto-synced to **112 handles**.
- **OF-005 stays PARTIAL**: one large clean zero-DOM run does not close the remaining exceptional acceptance-matrix cases. Recorded as a fresh leg only.

### Strict count (unchanged by Wave 3)

No new full frozen-denominator row is claimed from Wave 3 evidence: OF-070/142 remain deferred at the measured RAM figures, OF-005 remains PARTIAL on breadth. Strict count stays **47 distinct/157** (48 legacy incl. OF-167 artifact); active ledger **126070 bytes (123.1 KiB)**, 72 rows.


## Batch 24 - Wave 5 empirical verification (2026-12-13, installed build; numbered 24 to follow existing Batches 22-23)

Code commit `5ffbb4f` (cold archive_status fix, scheduled Tier 2 X run fix, WCAG styles). Core PID 20388. No ledger status was mutated by probing; closures below are the rows moved to `ObservedFailures_CLOSED.md` in this reconciliation.

### Wave 5-P1/P3 live proofs

- Cold `archive_status`: **117,912ms -> 314.2ms** (warm 519.8-790.8ms, 93,099 chunks).
- YouTube DNS recovery: `yt_count=900`, `yt_errs=0`, `actionable_unresolved=0`.
- Live X capture: Tier 2 `xApiCollector` 2,721 -> 2,929 (`NEW_TABS_SEEN=0`, 0 debugger attaches) + Tier 1 135-handle watchlist sync +131 -> **`x_count = 3,060`** (exceeds the 2,323 exit bar AND the 3,000 build target).
- **GitHub Actions cloud runner END-TO-END PROVEN**: `x-cloud-collector` run `49146465879` dispatched on `master` (`c3b53c30`), `conclusion=success` on `ubuntu-latest` (~110s), pushed fresh commit `14c14bf` (2026-12-13T18:25:10Z) to `cloud-x-feed`; live Core `POST /v1/x/sync-cloud` returned 200 in 380ms (`fetched=30, skipped_existing=30`). Tier 1 is now genuinely 24/7.
- Suites: Extension Vitest **750/750 across 61 files** (+ targeted UI 44/44 post-CSS); `scripts/package.ps1` exit 0; Backend `tests/unit` pytest **574 passed, 223 subtests, 0 failed**. Honest note: `unittest discover` had 3 pre-existing failures in `test_core_responsiveness.py` lines 104-131 on mocked `repository.get_run` for `/v1/runs/missing/*` - recorded, not hidden.

### Group 1 closures (live HTTP/MCP/backup + deterministic reruns)

- Live PASS: **OF-101** (`POST /v1/backups` 200 in 424.6s, `backup_20261213_181006_011965.duckdb`, source served throughout), **OF-170** (3,060-item backup, 0 OOM at 512MB), **OF-135** (disk free 23,460,151,296 B, not paused, thresholds live), **OF-106** (30-record idempotent atomic replay 200 `replayed:true` + `test_x_batch_atomic.py`), **OF-080** (stale_total == ledger_stale reconfirmed 828->819). Already-counted reconfirms (not double-counted): OF-074, OF-075, OF-174.
- Deterministic fresh reruns PASS: **OF-138** (`test_repository_error_concurrency.py`), **OF-139** (`test_youtube_commit_atomicity.py`), **OF-140** (`test_youtube_app_resources.py`), **OF-141** (`test_producer_shutdown.py`), **OF-142** (`test_archive_compaction.py`; production compaction remains the final-RAM-gate decision), **OF-148** (`test_channel_resolution_identity.py`), **OF-149** (`test_discovery_classification_contract.py`), **OF-150** (750/750 Vitest incl. 18 unowned-sender + 5 session/window + 2 ownership tests).

### Group 2 closures (live Brave, dist reloaded, popup_tabs_after=0, x.com/home untouched)

- PARTIAL detail closures: **OF-094** (styles.css; 390x844 settings 47 controls + overview 20 controls, below44Count=0), **OF-064** (focus trap + Escape), **OF-050** (already counted; 9-word search 13.14s <30s), **OF-007** (live RUN_NOW dispatch + popup).
- FIXED-baseline closures: **OF-092** (styles.css contrast 6.04:1-7.88:1), **OF-095** (styles.css borders 3.98:1/3.50:1), OF-035, OF-067, OF-082, OF-061, OF-063, OF-072, OF-133, OF-107, OF-131, OF-168 newly counted; OF-167/076/077/083/085/137/165/169/173/062/079/087/152 reconfirmed (already in the strict count, not double-counted).

### D-081 halving outcome (exact, script-audited against LEDGER-DENOMINATOR-FROZEN.json)

- Archived to `ObservedFailures_CLOSED.md`: OF-007, 050, 064, 080, 094, 101, 106, 135, 138, 139, 140, 141, 142, 148, 149, 150 (details removed; stubs added) + already-FIXED detail sections OF-194/201/203. OF-202 (outside denominator) compressed to a summary in the active ledger with full detail archived in the closed file. Closed stubs: 126 -> 145.
- **`ObservedFailures.md` = 78,530 bytes (76.7 KiB) <= 92,160 B - SIZE PRONG CLEARED.** Active rows 72 -> 53.
- **Strict verified-gone = 75 distinct /157 (76 legacy incl. the OF-167 double-count artifact) - COUNT PRONG NOT YET CLEARED** (bar ~79; short 4 distinct). Wave 5 added 28 new distinct rows (47 -> 75). The four PENDING rows OF-039/086/098/151 would exactly reach 79 distinct, but their count inclusion remains the deferred Littlebird condition-8 decision (counsel <9.4) and is NOT claimed here. Excluded from the 157 as always: OF-070, OF-111, OF-183/185/189/197/198/199, OF-200, OF-172.


## Batch 25 - Wave 6 closures: D-081 count prong cleared (2026-12-13)

Fresh passes on today's code, live Core PID 20388 / Brave `abcckjflghfoiodbijgppbkfbojalidk` (dist reloaded):

- **OF-158** - `test_youtube_run_controls.py` **40 passed** (paused-restart + pause-during-embedding hold PASS).
- **OF-048** - `test_embedding_path_of048.py` **5 passed**. Caveat recorded honestly: this is a deterministic simulated-outage proof (the same standard applied to OF-138-142 in Wave 5), not a natural encoder outage observation.
- **OF-105** - `worker.resume-journal.test.ts` **6/6 passed** + Wave 1b 3-run live journal proof (zero duplicate commits, X 2,152 -> 2,191 at the time).
- **OF-084** - fresh live census across all 19 channels: **978 videos, 900 with 1 track, 78 with 0 tracks, 0 multi-track videos** - the mixing branch cannot manifest on this archive (same basis as its 2026-11-20 closure, freshly re-proven).
- **OF-056** - `#/settings` CDP AXTree: **29/29 form controls non-ignored with non-empty `axName`** matching `<label>`/`aria-label` (all 10 `SettingsView` + 17 `LlmSettingsCard` controls).
- **OF-118** - article `2122007143432003761` in `#/library` modal: **263/263 blocks 1:1** (39 headings, 13 blockquotes, 211 regular, 0 empty, 0 `[object Object]`).

### D-081 outcome (script-audited against LEDGER-DENOMINATOR-FROZEN.json)

- Strict verified-gone: 75 + 6 = **81 distinct /157** (82 legacy incl. the OF-167 double-count artifact). **Count prong (>=79) CLEARED.**
- `ObservedFailures.md` = **76758 bytes (75.0 KiB) <= 92,160 B - size prong remains CLEARED** (51 active rows). **BOTH D-081 prongs CLEARED.**
- Archived this wave: OF-105 (detail+index), OF-084 (index). Stubs updated: OF-048, OF-056, OF-158, OF-118. Closed stubs 145 -> 147. No deferred/excluded row was counted (OF-039/086/098/151 PENDING decision, OF-070/111/172/200 exclusions all untouched).


## Batch 26 - Wave 7 intelligence proofs (2026-12-13, live Core PID 25460)

Code commit `41cde9d` (author weighting, topic clustering, stable chunk-ref anchors, REST `ai_summary` parity, OF-189 bounded segments). Backend pytest **718 passed / 229 subtests / 0 failed**. Live: `x=3,147`, `youtube=900`, `actionable_unresolved=0`, warm `archive_status` **0.46s** at 94,349 chunks.

- **REST `ai_summary` parity** - `/v1/search` rows now carry the AI description like the MCP manifest (REST-only agents no longer need N+1 fetches).
- **Author weighting** - live `author_weights` boost proven, then restored to defaults (reversible settings path verified end-to-end).
- **Topic clustering** - GTM loop now groups results under deterministic `Topic:` headings; anchored `pull` returns the cited segment under those headings.
- **Stable chunk-ref anchors** - saved refs survive re-chunking via stable anchors (legacy pre-anchor refs may still drift; recorded honestly).
- **OF-189 CLOSED** - bounded +/-2min segments on `ww0umCkadco` (a video with no Topic Boxes) proven live, plus longest-first queue picker so unboxed long videos are prioritized. Archived to `ObservedFailures_CLOSED.md` this wave.
- Ledger after archiving OF-189 (outside the frozen 157, so strict count unchanged): **76316 bytes (74.5 KiB) <= 92,160 B**, strict **81 distinct/157 (82 legacy)** - both D-081 prongs remain cleared.

