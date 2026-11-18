# Claude-authored files: outside transformation scope

Standing user directive, 2026-11-18 (D-051). The most sophisticated part of this
project was written or fixed by Claude, a stronger model. Those files are **not
subject to the codebase transformation**. They are not rewritten, "improved",
simplified or restyled by this agent, even under transformation mode.

If a Claude file has a real problem, the fix goes through Claude in the Claude
app, in the session that produced the file (D-053), not through a local rewrite.

## Authority

Three zips, on `C:\Users\mohit\OneDrive\Desktop` and `Downloads`:

- `files.zip` - the research-layer handoff (10 files). Delivered 2026-11-12.
- `files2.zip` - the LLM and index layer (6 files). Delivered 2026-11-18.
- `SharkWormhole.zip` - a separate, unrelated app. Not part of this repository.

`files.zip` is the authority for the research layer. Its `INTEGRATION.md` names
the files Claude created, and `existing-files.patch` names the one existing file
Claude modified.

`files2.zip` is the authority for the LLM and index layer, and it is **newer
than the code that was integrated in October** - see the next section.

## `files2.zip`: Claude revised two files after integration

| File | vs repository | vs the October integration (`1a298ab`) |
|---|---|---|
| `manifest.py` | byte-identical | identical |
| `llm.py` | differs: additions only (brief prompt, `test` layer, `_provider_retry_after`) | identical |
| `llm_routes.py` | differs: one line (Test connection called a non-existent layer) | identical |
| `llm_queue.py` | differs | **Claude's zip is ~12 lines newer** |
| `vector_index.py` | differs | **Claude's zip is ~22 lines newer** |

So the repository never carried Claude's last revision of `llm_queue.py` or
`vector_index.py`. Any restoration must start from the zip, not from `1a298ab`.

`FEATURES-1-2.md` was missing from the repository and is restored at
`docs/claude-handoff/FEATURES-1-2.md`. It is Claude's own integration brief for
these six files, including the UI contract for the LLM settings card.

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

## The protected set (D-054)

Some Claude files are more than "not mine to rewrite". These govern the
intelligent MCP tools, MCP retrieval and the manifest layer - the most
sophisticated part of the project:

- `mcp_research_tools.py`
- `research.py`
- `manifest.py`
- `vector_index.py`
- `search.py`
- the `llm.py` / `llm_queue.py` / `llm_routes.py` layer that feeds them

They are never transformed. An edit there is surgical - a targeted fix to a
named defect - and only where the agent is extremely confident it is genuinely
better for Bharat's goals.

**Claude is excluded from that loop while its usage is exhausted (D-054a).** The
agent reasons the change out itself and Littlebird is the fallback reviewer.
Claude returns only when Bharat says so.

## Review protocol for a pre-rule change (D-055, superseded)

The five pre-rule changes were read hunk by hunk and judged. All were defect
fixes, none removed Claude logic, and none needed reverting. They stay. If a
future change to one of these files is judged *not* better, revert it.

One complete prompt per advisor exchange, never a series of partial sends
(D-056): every send spends quota. When a Littlebird chat gets long, open a new
one rather than paying to re-read it (D-058).