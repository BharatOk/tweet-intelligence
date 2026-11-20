# Repro pack — OF-186 / OF-190: timestamp + ref path behaviour

Live-verified 2026-11-20 via the Tweet Intelligence MCP tools (no production DB, no protected-file change).
Ref/id strings below are copied verbatim from raw tool output (D-082 standing gap-filing rule).

## OF-186 — no fetch-by-timestamp; timestamp-styled refs fail silently

- `pull({refs:["youtube:nofbCndcUno:en:True@5:54"], budget:600})`
  -> `PULL | 1 refs | ~5/600 tokens` / `(no saved transcript)` — the `@timestamp` form is **not** a supported
  fetch-by-timestamp path; it silently yields nothing rather than an explicit "unsupported ref" error.
- `pull({refs:["youtube:nofbCndcUno:en:True#5:54"], budget:600})`
  -> returns the `#`-suffixed row from `[0:00]`, i.e. the `#5:54` suffix is not honoured as a time offset;
  the whole segment transcript comes back from its start. Only the integer `#N` segment form works
  (e.g. `#0`, `#18`, `#176`); `@box:b1` box refs resolve for videos whose boxes exist.
- Impact on a real agent: a model that guesses a timestamp ref gets plausible-looking output at the wrong
  moment, with no error. Agent-side rule: never invent `@`/`#mm:ss` refs; select a real `#N`/box row from
  `search()` and use `read_source()` to land at the matching moment.

## OF-190 — manifest timestamps are coarse; `pull()`/`read_source()` are authoritative

Same corpus, two paths:

- `search({queries:["cold email reply rate"], kind:"youtube", rows_per_query:5})` manifest `at` values:
  `5:27-9:13`, `0:00-0:47`, `5:18-6:00`, `18:58-20:56`, `34:55-36:11` (navigation hints / box ranges).
- `pull({refs:["youtube:UGrasGauCiI:en:True#18","youtube:Bn88FvvflW8:en:True#176"], budget:1500})` cue ranges:
  `[7:25-7:53]`, `[1:30:49-1:31:12]` (actual cue boundaries inside those segments).

Rule recorded in `docs/gtm-agent-playbook.md` (step 4 + Rules, 2026-11-20): **cite the `[start-end]` cue range
from pulled text, not the manifest `at` hint.** Manifest is a table of contents; `pull()`/`read_source()` is
the citation source of truth. Manifest parity (OF-190's real fix) lives in the protected retrieval layer
(`manifest.py`/`research.py`) and is queued for D-063 brainstorm — NOT changed here.

## Noticed, not fixed (protected layer / out of scope)

- Whole-video (`#N`-less) abstractive rows can rank above real citable segments (OF-187): live
  `youtube:d3vzbk1VoyM:en:True` at rel 0.83 with a confident summary but no timestamp; `read_source` on that
  same whole-video ref returns timestamped citable text, so the defect is presentation/labeling, not missing
  content.
- Author filtering is platform-split (OF-185) and `research(kind="x")` errors while `kind="youtube"` works
  (OF-191). Both filed under D-082; fixes are in the protected retrieval layer, out of scope for this pack.
