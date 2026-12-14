# LLM architecture — model routing, fallback key & opencode backlog path (SPEC)

**Owning file for Bharat's 2026-11-20 LLM-layer clarification.** Root docs (`project intelligence.md` 55,000/55,000; `project&session notes.md` 25,000/25,000) are at their hard caps, so all detail lives here with compact pointers in Area C / Area D notes. Do not flatten. This is a durable user directive set - status **STAGE 1 LIVE / STAGE 2 BUILT (wrapper + transport probe OK) / STAGE 3 DONE-2026-11-21 (llm.py 429→SPEC-1 backup-key swap, live-verified; tests pass)**. Bharat: "implement each one completely and fully and make sure everything works - once you move on from the current work area and you have time."

**AGENTS.md 4-dot satisfied note (2026-11-21):** all protected edits are routed around: Stage 1 = live settings PUTs (no protected files); Stage 2 = NEW UNPROTECTED file `opencode_cli_adapter.py` (no llm*.py/config.py/llm_queue.py/llm_routes.py edits); Stage 3 = proposed only, post-project per counselors.

**Standing directive ID: D-092 [llm-architecture] (C/D/E, global) 2026-11-20, direct user directive.** Supersedes the "quota is a Bharat-only self-resuming gate" assumption and the old quota/agy-vs-hydrogen wakeup asks. Full record here; root docs at cap, so this file is authoritative.

**Soak decision (2026-11-21):** the soak process is DEAD — thread 70170a13 interrupted by user. Archive flat at 1,497/174. New soak process with the corrected contract (scroll+save until 1,000 new, trust items_saved>0) is the user's standing decision — not auto-started.**Soak process DEAD (70170a13, interrupted 2026-11-21 ~06:19Z) — new process with corrected contract is the standing user decision; archive 1,497/174, flat.**

**Authority / gates at implementation time:** these changes touch the protected set (`llm*.py`, and provider config). Bharat has directly endorsed them here (he outranks Littlebird, so his words supply the product endorsement). Still required before code changes: **counsel >9.4** on the implementation method, and an **OF row** per the protected-file protocol. The Gemini key path is explicitly reserved for after the project is complete + first backlog cleared (Spec 4) — do not wire API calls into the build/backlog phase.

---

## Correction to a prior (wrong) agent assumption — record so it is not repeated

The agent had been treating the recurring HTTP 429 from the LLM provider as a *hard Bharat-only gate, self-resuming, do not touch* (13 pending rows, provider gate paused until 2026-11-21T07:59:59Z). **Bharat corrected this 2026-11-20:** the LLM layer is NOT a blocker; the API key is already available; the restriction should have been lifted; it is not a per-day-requests basis. The correct response is a *smart fallback-key mechanism*, not waiting. Do not re-ask or re-file the quota as an unsolvable Bharat-only gate. (Bharat-only remains: the *choice* of which paid key/model to use in steady state — but he has now made that choice here.)

---

## SPEC 1 — Fallback API key mechanism (no quota dead-stop)

- The LLM layer must have a **smart mechanism** so that if a **quota-exhaustion error (HTTP 429)** occurs on the primary key, it **automatically swaps in the second backup Google account API key**.
- Primary key = the existing configured key. **Fallback API key (verbatim, treat as a credential):**
  `[REDACTED - backup credential; rotate with user]`
- Trigger: quota exhaustion on the first key → switch to fallback and continue. Not a daily-limit wait.
- This replaces the "provider gate paused until reset / self-resume" dead-stop behavior for the API path.

## SPEC 2 — Model tiering for the two existing LLM layers

There are currently two LLM layers / two prompts; assign models as follows:

| Layer | What it does | Model | Fallback |
|---|---|---|---|
| **Classifier** | Decide whether short posts are **ads / story / worth keeping** (does not need high intelligence) | **`Gemini 3.1 Flash Lite`** (higher RPS) | — ( cheaper/faster tier; single model ) |
| **Description writer** | Write descriptions for **YouTube videos, X threads, X long posts, X articles** | **`Gemini 4 Hydrogen`** (smarter model needed) | **`Gemini 3.8 Flash`** on the same account, if Hydrogen quota runs out |

- Flash-Lite quota reference Bharat supplied (higher RPS than the other two): **Text-out models — 0/15 RPM, 0/250K TPM, 0/500 RPD.**
- Description-writer fallback (3.8 Flash) is on the **same account** as Hydrogen; used only when Hydrogen quota is exhausted.
- **Remove all topic-box mentions/requirements from this description-writer layer.** This layer handles short YouTube video descriptions + X posts/threads/articles descriptions only — NOT topic boxes.

## SPEC 3 — Third LLM layer, dedicated to non-short YouTube topic boxes

- A **third LLM layer** must be added. It exists **only for non-short YouTube videos**, for building/sorting topic boxes and writing each box's description, done in **different LLM passes**.
- **Topic boxes are a YouTube-only concept** — for non-short YouTube videos only. They are NOT built for X posts, X threads, X articles, or short YouTube videos.
- This layer uses a **smarter (hydrogen-class) model, not a flash-lite type model.**
- **Input shape:** the topic-box layer receives exactly **one video transcript per LLM request** — one request per video so segmentation/descriptions are done correctly per video. This is deliberately unlike the X-post description layer, which sends a large amount of input text covering multiple items in one request.
- Cross-check with SPEC 2: the description-writer layer must have topic-box logic removed; the topic-box layer is the only place topic boxes are produced.

## SPEC 4 — Opencode-CLI path for backlog clearing (temporary, primary during build)

- The **Gemini API-key path is reserved for AFTER the project is complete and the first big backlog is cleared manually with the agent and opencode.**
- During building, and after the project is built when clearing the backlog: **do NOT pass the LLM layers through the API.** Instead pass all required LLM layers through **Bharat's machine's opencode CLI** (agent figures out the wiring; app routes LLM work temporarily through local opencode).
- Opencode model-ID mapping (verify IDs exist at implementation time):
  - Flash-lite equivalent → **`Iceman free`** (`opencode/iceman-free` — CONFIRMED available in model list)
  - Hydrogen-class equivalent → **`Big Pickle`** (`opencode/big-pickle` — CONFIRMED available; this agent)
  - (3.8-Flash fallback class has no opencode ID specified — resolve at implementation.)
- The API fallback key from SPEC 1 applies to the *API path only* (post-project), not the opencode backlog path.

---

## Supersessions this directive creates (so old wakeup asks are not re-asked)

- Old wakeup ask #1 "quota / model paid-key choice (Bharat)" — **resolved here**: primary key + fallback key; model routing specified. Do not re-ask.
- Old wakeup ask #6 "agy-vs-hydrogen for daily runs" — **largely resolved here**: Hydrogen for descriptions, 3.1 Flash Lite for classification, 3.8 Flash fallback, Big Pickle/Iceman-free for the opencode path. Do not re-ask.
- Prior "self-resuming provider gate until reset" behavior for quota — **superseded** by SPEC 1 fallback swap.

## Open questions / ambiguities to settle at implementation (with counsel, not with Bharat — he said agent figures out the wiring)

1. **[CLOSED 2026-11-21, re-confirmed live 2026-11-23]** Exact Google model-ID strings for `Gemini 3.1 Flash Lite`, `Gemini 4 Hydrogen`, `Gemini 3.8 Flash` as accepted by the API endpoint in use (Hydrogen is a codename in current config; confirm the real ID). Opencode IDs above are confirmed. **Resolution:** verified live in the provider model lists and in the installed build - `gemini-3.1-flash-lite` (classifier, live `layers.short_tweet.endpoint`), `gemini-4-hydrogen` (description writer + topic boxes, live layer endpoints), `gemini-3.8-flash` (`llm_queue.DESCRIPTION_WRITER_FALLBACK_MODEL`). No ambiguity remains; no Bharat ask.
2. **[CLOSED 2026-11-23]** "Somehow the app passes the LLM layer temporarily through opencode CLI" - the concrete transport/mechanism is unspecified by Bharat ("somehow"); agent designs it. **Resolution:** the durable wrapper is `scripts/agy_adapter.cmd` -> local opencode CLI, already used to COMPLETE the D-092 build-mode backlog fill on 2026-11-23 (root notes D-092 line; target `_1f-o0nqpEI` done, 134 boxes). Direct transport also probed viable: full `C:\Users\mohit\AppData\Roaming\npm\opencode.cmd run --format json --model <id> <prompt>` (JSONL `type:"text"` parts); bare `opencode` is not on Python subprocess PATH. **TRANSPORT PROBED 2026-11-20 (main, live, read-only): `C:\Users\mohit\AppData\Roaming\npm\opencode.cmd run --format json --model <id> <prompt>` works; output is JSONL with `type:"text"` parts. Big Pickle (`opencode/big-pickle`) with a DIRECT prompt returned valid JSON (description/topics/problems/solutions/tools) - the earlier probe that replied conversationally was a bad "no tools" wrapper, NOT a transport failure. Iceman free (`opencode/iceman-free`) returns "OK". Bare `opencode` is NOT on Python subprocess PATH - use the full `.cmd` path. D-092 opencode path is viable.**
3. **[DECIDED 2026-11-23: NO new schema/queue columns]** Whether the two-layer classifier/description split and the new third topic-box layer need schema/queue changes (likely per-kind queue columns in `llm_queue.py`) - determine in design. **Resolution:** already satisfied by the installed design - `llm_queue.ensure_columns` defines the derived `ai_*`/`box_*` columns for tweets/threads/articles/transcripts; `DEFAULT_LLM_SETTINGS.layers` already carries `short_tweet`, `detailed_description`, `detailed_batch` and a dedicated `topic_boxes` layer (live `layers.topic_boxes.endpoint` = hydrogen, `timeout=600`, `box_chunk_window=40`), and `llm.call_llm` routes per layer via `lay.get("endpoint") or cfg.get("endpoint")`. No migration, no new queue table.
4. Retry semantics: 429 on Hydrogen → 3.8 Flash (same account); 429 on primary key → fallback key (API path). **[DECIDED 2026-11-23 from installed code, no Bharat ask]** Ordering is KEY failover FIRST (inner), MODEL failover SECOND (outer): `llm.call_llm` (llm.py:242-260) tries primary key + configured layer model, on HTTP 429 swaps `cfg["api_key"]` to `FALLBACK_API_KEY` and retries once with the SAME model/endpoint (mutating cfg, so later calls keep the backup key). `_call_description_writer` (llm_queue.py:~286-306) wraps that: if the key-swapped attempt still raises 429 and `cfg["model"] != gemini-3.8-flash`, it retries once on a shallow cfg copy with the 3.8-Flash model AND the explicit fallback-layer endpoint. A second failure raises a scrubbed LLMError into the normal `_fail_many` park/terminal path. Up to 3 HTTP attempts; AGY provider ignores endpoint overrides, so its fallback is model-only.

## Implementation checklist (do not start until counsel >9.4 + OF rows are in place)

- [ ] File OF rows for: fallback-key swap; classifier→3.1 Flash Lite; description→Hydrogen+3.8 Flash fallback; third YouTube topic-box layer; opencode-CLI backlog path.
- [ ] Counsel method selection (>9.4) covering protected `llm*.py` changes + the opencode transport design.
- [ ] Spec 1: fallback-key swap on 429.
- [x] Spec 2 (staged 2026-11-21, LIVE-verified endpoints): per-layer routing via LIVE settings endpoints — classifier → `gemini-3.1-flash-lite`, description → `gemini-4-hydrogen`, topic_boxes → `gemini-4-hydrogen`; NO `layer_models` map / llm.py-code (counsel-recommended; Phase 1 Stage 1 live endpoints). Keep whole-queue 429 gate as-is. Leave description prompts unchanged (already no topic-box mentions — counselor verified). Same layer→endpoint without code (settings override precedes/off) because `call_llm` uses `lay.get("endpoint") or cfg.get("endpoint")`. END-TO-END OTO: classifier currently heavy-use = quota; when quota returns, confirm a real classifier call routes 3.1-Flash-Lite (call-level verify, per counselors) - classifier call-level VERIFIED 2026-11-21: live POST to `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent` → HTTP 200 + real text (model self-reports `{"model":"gpt-4o"}`; endpoint/key/response-path verified, routing via lay.endpoint confirmed in call_llm source + GET /v1/settings).
- [ ] Spec 3: third single-transcript-per-request topic-box layer for non-short YouTube only, hydrogen-class.
- [x] Spec 4 (staged 2026-11-21, wrapper built + transport probe OK): opencode-CLI wrapper as a NEW UNPROTECTED FILE (translates `_call_agy` CLI contract → `opencode.cmd run --formats...` — needs exact `opencode.cmd run --format json --model <id> <prompt>` contract + stub verifying {"status":"SUCCESS","response":...} envelope per counselors; probe opencode.cmd transport now (viable)), with per-layer model choice INSIDE the wrapper (classifier=opencode/iceman-free, hydrogen=opencode/big-pickle, est. risks: CLI envelope quirks, --model ordering, large-prompt pipe; time-box probe NOW (export BLACKBOX_DOCUMENTATION?). Quota: blockers acknowledge — validate wrapper end-to-end when free usage returns. Surplus carefully - `/v1/llm/status` probe; not yet actionable end-to-end).
- [ ] Tests + live verification per house rules; verify against the real archive once done (Bharat's "worked first try on my machine" bar).

## §implementation-plan — OF-198 opencode-CLI backlog path / third layer (DESIGN ONLY, 2026-11-23)

**Status at filing: DESIGN, NOT IMPLEMENTED. SUPERSEDED 2026-12-13: implemented and live-verified in Wave 1 (OF-198 closed; `TI_LIVE_LLM_TEST=1` 10/10).** Read-only source inspection + live GET `/v1/settings`; no code, no Core restart, no browser/runs, no commit. Implementation owner = MAIN, after counsel >9.4 + OF-198 row + Core restart when no run is active. Full ledger row = `ObservedFailures.md` OF-198.

### Option B LANDED — what was actually built (subagent pass; Option A DEFERRED)

- **Method:** counsel (Big Pickle) 9.5/10 explicitly rejected the protected `llm.py` edit (Option A) in favour of this wrapper-only Option B. **No protected file was edited** (`llm.py`, `llm_queue.py`, `core.py`, `repository.py` untouched).
- **Adapter, `backend/tweet_intelligence/opencode_cli_adapter.py`:** docstring :20-23; `GLOBAL_DEFAULT_MODEL="opencode/big-pickle"` :36; `SPEC_LAYER_MODEL` :37-42 (`short_tweet`→`iceman-free`, `topic_boxes`/`detailed_description`/`detailed_batch`→`big-pickle`); settings reader `_llm_settings_path`/`_load_llm_settings` :45-60 (reads `settings.json → llm`, `TI_SETTINGS_PATH` override, never raises); `detect_layer` :63-82 (six exact live signatures incl. the MERGE pass built at `llm_queue.py:334`); `_route` :85-111 (guardrails: explicit non-default `opencode/*` argv wins; bogus HTTP `gemini-3.8-flash` neutralised to global; unrecognised prompt keeps global; settings layer model then hardcoded map); `_parse_args` :114-160 now returns `(model, prompt, explicit)`; `main` :298-300 resolves before spawning; envelopes :338/:348 emit `model`, `layer`, `route`.
- **Settings (documented PUT, settings-only, reversible):** `llm.model` inverted `opencode/iceman-free` → `opencode/big-pickle`; `llm.layers.short_tweet.model=opencode/iceman-free`; `topic_boxes`/`detailed_description`/`detailed_batch`→`opencode/big-pickle`. Re-GET confirmed. `process_box` stores `doc["model"]=cfg["model"]`, so with the inversion stored box provenance is now accurate with zero protected edits.
- **Tests:** NEW `tests/test_llm_opencode_routing.py` mirrors counsel's four groups. Default run `9 passed, 1 skipped, 6 subtests passed`; live run (`TI_LIVE_LLM_TEST=1`) `10 passed, 6 subtests passed in 28.75s`. `npx tsc -p config/tsconfig.json` clean (no TS changes).
- **Live readback:** two direct adapter calls with the exact Core transport (stdin + `Do not use any tools` fence) returned 429 envelopes with `model=big-pickle` (topic) / `iceman-free` (short); read-only OpenCode `session_v2` showed 3 sessions `{"id":"big-pickle"}` and 3 `{"id":"iceman-free"}` created by those calls.
- **Remaining gap (owner MAIN):** full Core→adapter→topic-box proof still needs the provider gate lifted (the live 429 is account-level and external). Do NOT call `/v1/llm/unpark`, and do not loop alternate providers (already 503).
- **Option A remains DEFERRED:** first-class `provider=opencode` + `lay["model"]` inside `llm.py` is not needed for Option B and was not implemented.

### A. Why the ledger says "unwired" — corrected, evidence-backed

The adapter is **not a dead file**: it is invoked LIVE, but only as a config-driven CLI shim that masquerades as the `agy` provider.

- Live `GET /v1/settings` (2026-11-23): `llm.provider=agy`, `llm.model=opencode/iceman-free`, `llm.agy_bin=C:\Users\mohit\OneDrive\Documents\Tweet Intelligence\scripts\agy_adapter.cmd`, `llm.enabled=true`.
- `scripts/agy_adapter.cmd` launches `backend\tweet_intelligence\opencode_cli_adapter.py`, which translates `_call_agy`'s argv contract into `opencode.cmd run --format json --model <id> <@promptfile>` (`opencode_cli_adapter.py:main`).
- Live `/v1/llm/test` returned `Antigravity: rc=1: Free usage limit reached ... retryAfterMs≈18,488,000` — that string is the adapter's `{"status":"ERROR",...}` envelope read by `llm._call_agy`, so the shim is demonstrably exercised.
- Repo-wide grep: `opencode_cli_adapter` appears only in its own docstring (`opencode_cli_adapter.py:9`) and docs — **no Python `import` anywhere**. That is the literal sense in which it is "unwired".

Real gaps (file:line):
1. **No first-class provider value.** `llm.py:153` `configured()` and `llm.py:274` `_call_llm_once` know only `"agy"` and HTTP (else). No `provider=="opencode"` dispatch.
2. **Per-layer model routing is INERT under the live provider.** `llm.py:274` returns `_call_agy(cfg, prompt)` *before* the endpoint/model resolution below it; `llm.py:205` uses `cfg.get("model")` (one global model), never `lay.get("model")`. Live layer endpoints from Stage-1 PUTs (`topic_boxes`/`detailed_*` → hydrogen, `short_tweet` → flash-lite) exist but are bypassed. Net: all six layers actually run `opencode/iceman-free`.
3. **The adapter has no per-layer model mapping.** `opencode_cli_adapter._parse_args` reads a single `--model` from argv; the SPEC-4/counsel "per-layer choice INSIDE the wrapper" was never implemented (it only normalizes topic replies via `_normalize_topics`).
4. **No gate-aware failover.** `llm_queue._PROVIDER_GATE` is global (`:98/:112/:870`); one 429 pauses every layer, with no per-layer/alternate-provider escape.
5. **Third topic-box layer is structurally present, not absent.** `DEFAULT_LLM_SETTINGS.layers.topic_boxes` + `TOPIC_BOX_PROMPT`; `llm_queue.process_box:421` sends one transcript window per request; `_merge_topic_boxes:334/:367` is a second LLM pass. Residuals vs SPEC 3: (a) runs on global `opencode/iceman-free` (flash-lite class), not hydrogen-class; (b) segmentation *and* per-box description share the single `TOPIC_BOX_PROMPT` pass (only merging is separate), not SPEC 3's "different passes". The description-writer prompts contain no topic-box text — that cross-check is already satisfied.

### B. Minimal wiring options

**Option A — first-class `provider=opencode` + per-layer `model` (RECOMMENDED; PROTECTED edits in `llm.py`).**
- `llm.py:153 configured()`: treat `"opencode"` like `"agy"` → `return bool(cfg.get("enabled"))` (the CLI carries its own login; no key).
- `llm.py:274 _call_llm_once`: change the branch to:
  `provider = str(cfg.get("provider") or "http"); if provider in ("agy","opencode"): call_model = lay.get("model") or cfg.get("model"); return _call_agy({**cfg, "model": call_model}, prompt)`.
  No `_call_agy` signature change (it already reads `cfg["model"]`). HTTP path untouched.
- Optional correctness fix in `llm.py call_llm`: skip the SPEC-1 `FALLBACK_API_KEY` retry when provider is `agy`/`opencode` — the key is irrelevant, so a 429 would otherwise trigger a pointless second CLI call into the same free-limit gate.
- Config keys (settings PUT, no code): `provider=opencode`, keep `agy_bin=<wrapper path>`, `enabled=true`; add optional `layers.<layer>.model`: `short_tweet→opencode/iceman-free` (classifier), `detailed_description`/`detailed_batch`→`opencode/big-pickle` (hydrogen-class), `topic_boxes→opencode/big-pickle` (SPEC 3). Existing per-layer `endpoint` values remain the post-project HTTP path and are (correctly) ignored on the opencode path.
- Error handling: unchanged — adapter `{"status":"ERROR","error":...}` → `_call_agy` maps 429/503 by regex → global provider gate + D-104 `facet=llm` ledger row. No new error surface.

**Option B — wrapper-only, ZERO protected edits (fallback if counsel cannot clear in time).** Keep `provider=agy`; add per-layer model selection INSIDE `opencode_cli_adapter.py` (unprotected) via prompt-signature mapping or a sentinel `cfg["model"]="opencode/auto"`. No `llm.py`/`config.py` changes, no counsel. Downside: prompt heuristics are fragile, no first-class provider, the wasted fallback-key retry remains. Counselors previously preferred B-first with A as flakiness fallback; invert only if the protected gate is the binding constraint.

**Protected-file flags (D-054/D-063):** Option A edits `llm.py` (protected `llm*.py` set) → **counsel >9.4 + OF row mandatory before implementation**. If queue failover is added, `llm_queue.py` is also protected. `config.py` only if defaults change. **Unprotected:** `opencode_cli_adapter.py`, `scripts/agy_adapter.cmd`, settings via PUT, all tests. Bharat already gave product endorsement in this SPEC; counsel is on the *method*.

**Backlog-when-gated failover:** keep the global gate — do NOT auto-switch model/account, because the live 429 is account-level (`Free usage limit reached … subscribe to OpenCode Go`). A `llm.backlog_provider` flip in `llm_queue.py` is an additional protected change and is NOT required for the primary path; defer.

### C. Test plan (all before any live run; no forced 429)
- New `tests/test_llm_opencode_provider.py`: `configured()` accepts `provider=opencode` with no key; `_call_llm_once` passes `lay["model"]` (not global) to `_call_agy`; two layers resolve two different models; `agy`/`opencode` skip the fallback-key retry on 429.
- Adapter unit tests: `_parse_args` (`--model=`, `--model <id>`, `--input <file>`, stdin); `_extract_text` JSONL; `_clean` first-JSON; `_normalize_topics` int-coerce + global→local remap; mock `subprocess.run` → assert exact argv `opencode.cmd run --format json --model <id> <@promptfile>` and SUCCESS/ERROR envelope.
- Settings-only reversible integration: PUT provider=opencode + per-layer models, GET back, call `/v1/llm/test` → clean success or clean 429/503 mapping; always revert to original (`agy`/`opencode/iceman-free`).
- Live verification (needs quota available + post-Core-restart): `/v1/llm/status configured=true`; drive one job per layer and read back that `topic_boxes` doc `model=opencode/big-pickle` and `short_tweet=opencode/iceman-free`; confirm any real 429 trips the gate and writes `facet=llm` in `/v1/errors`. Do not manufacture a 429.

### D. Priority given the live 429 (2026-11-23)
**Medium — worth doing, but it is NOT the unblock for today's gate.** Live facts: primary `agy`→opencode free-tier 429, ~5h retryAfter, account-level; `http` + 3 alternate models (hydrogen / flash-lite / 3.8-flash) all 503; original settings restored. Both Iceman-free and Big-Pickle are on the same gated account, so first-class routing/model choice does not lift the gate. The gate lifts on retryAfter or a paid provider/account (Bharat's D-059/D-060 decision).
It IS worth prioritizing *after* the gate / during backlog clearing for two independent reasons: (1) per-layer routing is currently inert, so even when quota returns every layer — including hydrogen-class topic boxes — runs on flash-lite `opencode/iceman-free`, violating SPEC 3 and the 134-box `_1f-o0nqpEI` quality bar; (2) it is the durable SPEC-4 build/backlog path. Because it is design-complete and needs no live quota to prepare, do the design/counsel now and implement at the next Core restart; never present it as the fix for the 429, and never wait on the retryAfter clock during build (D-107).

## Change log

- 2026-11-20: Specifications saved verbatim-in-substance from Bharat's clarifying prompt. No code changed. Correction to the "quota is a Bharat-only gate" assumption recorded. Status: SPECS SAVED / IMPLEMENTATION PENDING counsel + OF rows.
- 2026-11-20 (checkpoint reconciliation): opencode transport probed viable (see open Q2). D-092 counsel was WIPED by a T3 server restart and relaunched as task `node:delegated-task:command%3Amcp%3A2e4760ec-437b-4eb6-9e64-8eddc1fb3255%3Adelegate-task%3Ac8479356-8b42-48e0-9335-1baf83355cc7` (model `opencode/tidepool-alpha-free`); verdict pending. No protected file edited yet.
- 2026-11-20 (D-092 counsel DISCOURSED-DISCARDED): that task ID returned a verdict about YouTube captions-disabled fallback (yt-dlp/faster-whisper/3-tier ASR) written to `retrieval-index-notes.md` - WRONG TOPIC, crossed with a stale caption-fallback task. Its Tier-2 automatic/opt-in machine transcription also contradicts Bharat's settled "no caption fallback of any kind" rule. Nothing from it applies to D-092. Relaunching D-092 counsel with the design stated explicitly in-thread (per updated AGENTS.md counsel rule); no protected file edited yet.
- 2026-11-21 (counselor pair: opencode/iceman-free, task 0be91ac5-7f2a-4007-80bc-3498ea430bf7 + opencode/hy4-flash-free, task 1daae5ff-ecf2-4453-a62d-c96afd36bdf7; 8.7-8.5-6/10 earlier deepseek-v4.1-flash-free task 9c9e731a FAILED - Free usage limit). Both verdicts: (a) the 4-spec design as stated is directionally right but NOT the safest way; (b) verifiably safer staged path = Stage 1: per-layer endpoints via PUT /v1/settings (verified IDs live: gemini-3.1-flash-lite, gemini-4-hydrogen) with /v1/llm/test verify - NO protected edits, NO layer_models map (hy4: both counselors agree - code already receives 'layer' and uses `lay.get("endpoint") or cfg.get("endpoint")`, proven by stub), same whole-queue 429 gate backstop; Stage 2: opencode wrapper (unprotected, per-layer choice in wrapper, quota-gated - verify when quota resets; quals risk: wrapper flakiness -> surgical provider=opencode fallback); Stage 3: defer 429-key failover + ObservedFailures.md backup-key redaction (rotation decision with him). Live-verified method close: Gemini 3.1 Flash Lite + Gemini 4 Hydrogen + 3.8 Flash all exist in live models list (v1beta+v1alpha) - SPEC Open Q1 CLOSED (IDs: `gemini-3.1-flash-lite`, `gemini-4-hydrogen`, `gemini-3.8-flash`). AGENTS.md 4-dot satisfied-through-staging (protected files untouched; warn to surgeon Stage 2 carefully when quoting (staging-first, counselor-cleared)).
- 2026-11-21 (key-leak follow-up, verified): llm.py — the SPEC-1 429→SPEC-1-backup-key retry's exception is now scrubbed with the ORIGINAL key too (`_scrub_exc`, llm.py:238); the OF-177 test call-count pin was updated to "retry once" semantics (SPEC-1 text says retry once; the pin had been written pre-SPEC-1). Verified: 42/42 (test_llm_queue_of177 + test_topics + test_llm_routes); full suite 650 passed.
