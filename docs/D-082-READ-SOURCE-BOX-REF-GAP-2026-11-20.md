# D-082 citation-resolution sweep — `read_source(@box:bN)` silently ignores the box span (2026-11-20)

Purpose: read-only user-level test (D-082/D-059) of the citation-resolution path a real GTM agent uses: an evidence pack returns a `ref:`, and the agent expands it with `read_source()`. No protected code, DB, browser, Core or soak child touched. This documents a real, reproducible gap; it is NOT a fix and no method is committed.

## The finding (fresh raw output, same ref, this date)

Ref under test: `youtube:M-fEEXAhorc:en:True@box:b5` (a real Topic Box ref emitted by `research()`/`search()` manifests and documented as a valid ref form in `manifest.py:8`).

- `read_source(ref="youtube:M-fEEXAhorc:en:True@box:b5", max_tokens=3000)` →
  `[YouTube] This is why your Cold Email isn't converting | Levi Munneke ... [0:00] So, I just wanted to make a quick video...`
  **Starts at [0:00] — the `@box:b5` span is silently ignored, with no error or warning.**
- `pull(refs=["youtube:M-fEEXAhorc:en:True@box:b5"], budget=2500)` →
  `[youtube:...@box:b5] ... [11:13-13:16] worked with a bit of sasses...`
  **Correctly returns the box's [11:13-13:16] span.**

So two registered MCP tools given the IDENTICAL ref disagree: `pull()` honors `@box:bN`; `read_source()` returns the whole transcript from the start. An agent following the documented "expand a ref with read_source" path gets the full transcript instead of the cited box — a context-flood risk (D-060/D-059) and a citation-granularity failure, though NOT data loss (the content returned is real, just unscoped).

## Root cause (read in installed source, this date)

- `research.py:265-270` `_parse(ref)`: splits only on `#` for a numeric chunk (`int(chunk) if chunk.isdigit() else None`); it does not recognize `@box:bN`. For a `@box` ref, `parts = ['youtube','M-fEEXAhorc','en','True@box:b5']` and `chunk=None`.
- `research.py:320-354` `read_source()` YouTube branch: `if len(parts) >= 3: rows = [r for r in rows if r[0]==parts[1] and str(bool(r[1]))==parts[2]] or rows`. `parts[2]` is `'True@box:b5'`, which never equals `'True'`/`'False'`, so the filter is empty and falls back to `or rows` (all transcripts). With `chunk=None` and `cursor=None`, `i=0` (`:331-338`), so output starts at cue 0. The `@box` token is inert everywhere.
- By contrast `manifest.py:203-205, :445-446` explicitly parses `@box:` and resolves the box, which is why `pull()` scoping works.
- `mcp_research_tools.py:70-74` `read_source()` docstring advertises `youtube:VIDEO_ID:lang:is_generated` and `#chunk` but not `@box`, so the tool's own docs do not promise box scoping — but the manifest layer emits `@box:bN` refs as a first-class form (`manifest.py:8`), and agents naturally pass those to `read_source()`. The divergence is undocumented at the point of use.

## Severity (honest)

Modest, not a silent-data-loss class: `pull()` is the documented authoritative fetch path and is unaffected; `read_source()` returns MORE real text, not wrong or dropped content. Impact is (a) context pollution when an agent expands one box ref and receives a whole ~290k-char transcript, and (b) a claim cited to "what the box said" could be mis-attributed to the wrong part of the video. Fix lives in protected `research.py`/`mcp_research_tools.py` (D-054/D-063) — needs the batched Littlebird brainstorm + counsel >9.4; no protected file changed here.

## Fix options for the batched Littlebird brainstorm (prepared, not committed)

1. Teach `_parse()`/`read_source()` to recognize `@box:bN`: resolve the box's `[start,end]` and start at the matching cue (mirror `manifest.py:203-205`). Fully closes the divergence; protected;
2. Make `read_source()` reject `@box` refs with a clear message directing the caller to `pull()` — cheap honesty fix, no behavior change to the documented ref forms;
3. Document-only: add `@box` guidance to the `read_source()` docstring + the GTM playbook so agents always use `pull()` for box refs. Non-protected, zero code risk, relies on agent discipline.

## Cross-references

- Ledger: filed as its own OPEN row **OF-192** (D-082 directive gap 8); full detail has its home here, the ledger row is one line — per the D-082 anti-drift invariant (a gap is not filed until its OF row exists and the directive cites its ID). Related but distinct: OF-186 (box enumeration / fetch-by-timestamp) and OF-190 (manifest vs pull timestamp granularity) — neither covers this `read_source` divergence; bidirectional links added in all three.
- `docs/D-082-GAP-FIX-SPECS-2026-11-20.md` (the seven filed D-082 gaps and the batched brainstorm question).
- `docs/REPRO-OF-186-187-189-191-2026-11-20.md`, `docs/OF-185-CROSS-PLATFORM-AUTHOR-REPRO-2026-11-20.json` (sibling live repros).
- `docs/D-082-GTM-AGENT-LOOP-PASS-2026-11-20.md` (positive product proof from the same sweep session).
