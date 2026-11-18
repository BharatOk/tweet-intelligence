# Claude-authored files: outside transformation scope

Standing user directive, 2026-11-18 (D-051). The most sophisticated part of this
project was written or fixed by Claude, a stronger model. Those files are **not
subject to the codebase transformation**. They are not rewritten, "improved",
simplified or restyled by this agent, even under transformation mode.

If a Claude file has a real problem, the fix goes through Claude in the Claude
app, in the session that produced the file (D-053), not through a local rewrite.

## Authority

Two zips on this machine, both Claude handoffs:

- `C:\Users\mohit\Downloads\files.zip` - the research-layer handoff (10 files).
- `C:\Users\mohit\Downloads\SharkWormhole.zip` - a separate, unrelated app. Not
  part of this repository.

`files.zip` is the authority for the research layer. Its `INTEGRATION.md` names
the files Claude created, and `existing-files.patch` names the one existing file
Claude modified.

## Verified inventory (2026-11-18, SHA-256 against `files.zip`)

| File | State |
|---|---|
| `backend/tweet_intelligence/semantic_chunking.py` | Identical to Claude. |
| `backend/tweet_intelligence/research.py` | Identical to Claude. |
| `tests/test_research.py` | Identical to Claude. |
| `tests/test_llm_routes.py` | Identical to Claude. |
| `docs/gtm-agent-playbook.md` | Identical to Claude. |
| `backend/tweet_intelligence/mcp_research_tools.py` | Claude's content intact; additive only (`WARM_DELAY_SECONDS` startup delay, `daily_brief` tool). |
| `tests/test_topics.py` | Claude's content intact; additive only (3 tests for index signatures and provider retry delay; one assertion corrected to the stored retry time). |
| `tests/test_manifest.py` | Claude's content intact; one line corrected from `id(counting)` to `counting` (live-connection keying). |
| `backend/tweet_intelligence/search.py` | Claude's semantic-chunking hook present verbatim at the `generate_content_embeddings` chunk step (lines ~294-305). |
| `INTEGRATION.md` | Was absent from the repo; restored at `docs/claude-handoff/INTEGRATION.md`. |
| `existing-files.patch` | Was absent from the repo; restored at `docs/claude-handoff/existing-files.patch`. |

No Claude content was found removed, weakened or degraded. The three differing
files differ only by additions and by two deliberate corrections that are
themselves the fixes for verified defects.

## Files Claude also owns, from the earlier phase-4 handoff

Not present in `files.zip`; named in commit `dd977e1` and in `INTEGRATION.md`.
Treat them as Claude's unless evidence shows otherwise:

- `backend/tweet_intelligence/vector_index.py`
- `backend/tweet_intelligence/llm.py`
- `backend/tweet_intelligence/llm_queue.py`
- `backend/tweet_intelligence/llm_routes.py`
- `backend/tweet_intelligence/manifest.py` (manifest tools)

## How to re-verify after any doubt

1. Re-extract `files.zip` and SHA-256 each file against the repository copy.
2. For any difference, read the diff: additions and corrections keep Claude's
   content; deletions of Claude logic are the only real degradation.
3. Never "fix" a Claude file locally. Ask Claude, in the session that produced
   it, and apply what Claude returns.
