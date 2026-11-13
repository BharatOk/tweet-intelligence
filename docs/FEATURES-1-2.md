# Features 1 + 2: wiring and agent briefs

## A. Wiring into existing files (all small)

1. **search.py** - `generate_content_embeddings`: apply `existing-files.patch` (`patch -p1 --fuzz=3`), or replace the single line
   `chunks = engine.chunk_text(embed_text, cues=cues)` with: try `semantic_chunk_transcript(embed_text, cues, engine)` (import from
   `semantic_chunking`, same try/except-ImportError pattern as the file), and if it returns nothing keep the old `engine.chunk_text(...)` line.
   This one edit covers all three transcript call sites (YouTube pipeline, `repository._auto_embed`, backfill-embeddings endpoint).
2. **config.py** - add `from .llm import DEFAULT_LLM_SETTINGS` next to the other imports, and `"llm": DEFAULT_LLM_SETTINGS,` as the last key of `DEFAULT_SETTINGS`.
   (The config.py I could see was an older version than yours, so I did not ship a patch for it.)
3. **core.py** - in `create_app`, just before the `# MCP Server SSE Mount` block, add:
   ```python
   try:
       from backend.tweet_intelligence import llm_routes
   except ImportError:
       from tweet_intelligence import llm_routes
   llm_routes.register(app)
   ```
   This wraps Core's existing lifespan: the queue worker starts after Core's startup and stops on shutdown. No other core.py edit.
4. **mcp_server.py** - the import of `mcp_research_tools` from the earlier step already registers the new `search`, `pull`, `narrow` tools
   (18 tools total now; update the README "9 tools" text and any test asserting a count).
5. No schema/db_owner/repository edits: the derived columns (`topic_boxes`, `box_*`, `ai_*`) are added lazily with `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`,
   so the "exactly 8 tables" rule is preserved. Run `python -m unittest tests/test_research.py tests/test_topics.py tests/test_manifest.py tests/test_llm_routes.py` (28 tests).

## B. Brief for the UI agent (Settings tab; do not change backend)

All LLM settings live under `settings.llm` via the existing `GET/PUT /v1/settings` (PUT deep-merges). Fields:
`enabled` (bool), `api_key` (string), `model`, `endpoint` (URL; supports `{model}` and `{api_key}`), `headers_json` (JSON **string**; supports `{api_key}`),
`response_text_path` (dot path, e.g. `candidates.0.content.parts.0.text`), `retry_minutes` (number; delay before retrying a failed call),
`seconds_between_calls`, `box_min_minutes` (videos shorter than this get no Topic Boxes), `max_input_chars`.
Per layer, `llm.layers.<topic_boxes|short_tweet|detailed_description>` has `prompt` (text; variables below) and `request_json` (JSON **string**: the exact API body;
`{prompt}` is where the filled prompt goes). Store/PUT these as strings (a deep merge cannot delete keys of objects). Validate that the JSON strings parse before saving.
- Prompt variables: topic_boxes `{video_title} {channel} {chunks}`; short_tweet `{posts}` (a batch of standalone posts <= 380 chars, one JSON object per line);
  detailed_description `{kind} {title} {content}` (long posts > 380 chars, whole threads, X articles). These prompts require exact JSON replies; if the user edits them,
  they must keep the JSON shape (see the defaults). Extra setting: `short_tweet_batch` (posts per call, default 10).
- Show the API key masked; the key is returned in plain text by GET /v1/settings (local only).
Endpoints for the UI: `GET /v1/llm/status` (enabled, api_key_set, configured, worker_alive, queue counts per layer for pending/done/failed, transcripts awaiting semantic re-chunk, last_error);
`GET /v1/llm/errors?limit=50` (tail log of failed LLM calls, newest first: at, layer, ref, status, message) - show it under the retry-minutes setting;
`POST /v1/llm/test` (one real call with saved settings; returns `{success, reply|status, message}`) for a "Test connection" button;
`POST /v1/topic-boxes/rebuild` (wipes all boxes; the queue rebuilds them; transcripts untouched) behind a confirm dialog;
`GET /v1/videos/{video_id}/topic-boxes` (boxes with description, chunk_ids, est_tokens, ranges_ms) for an optional viewer in the Library modal.
**Rejected tab:** `GET /v1/rejected-posts?verdict=all|ad|story&limit=50&offset=0` -> `{total, items:[{tweet_id,url,author_handle,author_name,posted_at,verdict,reason,text}]}`
(posts the AI judged pure ads or story/joke posts; hidden from agent manifests); `POST /v1/rejected-posts/{tweet_id}/restore` (button: 'show to agents again').
`/v1/llm/status` queue now has `short_posts`, `long_posts`, `threads`, `articles`, `boxes` (each pending/done/failed) and `rejected_posts` {ad, story}.
Responses use the usual `{ok, data|error}` envelope.

## C. Brief for the desktop agent: tests that need live data/services (I could not run these)

1. **Real MiniLM chunking quality (Feature 2 criteria 1, 4):** on 3 real long transcripts, run `semantic_chunk_transcript(text, cues, engine)` with the real
   `EmbeddingEngine`. Print chunks (start time, word count, first 12 words). Check: boundaries fall at topic changes, no chunk starts mid-thought, sizes mostly 40-150 words.
   If chunks are too many/small or too few/large, tune only `WINDOW_UNITS`, `MIN/MAX_CHUNK_WORDS` and the `0.5*std` cutoff in `semantic_chunking.py`. Also time one 2-hour transcript
   (unit embedding is the cost; report seconds) and confirm YouTube ingest stays acceptable.
2. **Real Gemini box pass (criteria 1-3, 5):** in Settings (or settings.json) set `llm.enabled=true` and a Gemini key, then call `POST /v1/llm/test`. Let the worker process one
   ~2-hour video; inspect `GET /v1/videos/{id}/topic-boxes`: accurate one-line descriptions, a recurring topic has disjoint ranges, a shade chunk appears in two boxes, nothing missing.
   Then `POST /v1/topic-boxes/rebuild`, wait, and compare the rebuilt boxes (equivalent, not necessarily identical text).
3. **Failure paths (criterion 6):** use a wrong key and a rate-limited key; confirm `/v1/llm/errors` shows entries, retries happen after `retry_minutes`, X capture and new YouTube ingest are not delayed,
   and the video stays searchable by chunks. Confirm the API key never appears in the error log.
4. **Backfill:** with old transcripts present, confirm `queue.transcripts_awaiting_semantic_rechunk` drains in the background while a manual X run proceeds at normal speed and Core's `/v1/status` stays responsive.
   After backfill, confirm `research`/`search` return results (the in-memory index refreshes on re-chunk).
5. **Post classification (real Gemini):** on ~50 real saved posts, check the verdicts: no useful tactic/number/tool post is rejected (false rejects are the costly error), and ads/jokes are.
   Read 10 descriptions: each should name the specific tactics, numbers and tools. Then run `search` with the *problem* phrased differently from the post wording and confirm the post surfaces.
   Also time the first backlog pass (short posts go 10 per call) and check Gemini cost for the whole existing archive before enabling it broadly.
6. **Protocol (Feature 1 criteria 1-5):** from Claude Code, run `search` with 3 queries, then one `pull` with ~10 refs, then `narrow`; measure tokens for the narrow sub-question
   (e.g. "domain spam management") end to end; target under ~10K. Report anything where a row's `~tok` estimate is far from the real pulled size.
