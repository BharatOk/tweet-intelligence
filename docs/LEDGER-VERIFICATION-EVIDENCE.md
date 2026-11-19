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

## Next

Continue HTTP-verifiable rows (MCP tool surface, ranking monoculture, manifest honesty) during the drain; then embedding-class rows after the one production backfill-embeddings; browser-bound rows in the soak window; calendar rows across the recurrence window. Aggregate into the exit-plan §1 condition-3 evidence pack before asking Littlebird (exit condition 8). Do not claim exit until Littlebird confirms.
