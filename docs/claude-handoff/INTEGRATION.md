# Integrating the research layer (3 small edits)

New files (copy into place): `backend/tweet_intelligence/vector_index.py`, `research.py`,
`mcp_research_tools.py`, `tests/test_research.py`, `docs/gtm-agent-playbook.md`.
Tests: `python -m unittest tests/test_research.py` (9 tests, passing in my sandbox against your schema
with a fake embedder; not run against your real data or real MiniLM).

1. **mcp_server.py** - add as the last lines before `if __name__ == "__main__":`
```python
try:
    from backend.tweet_intelligence import mcp_research_tools  # noqa: F401  registers new tools
except ImportError:
    from tweet_intelligence import mcp_research_tools  # noqa: F401
```
2. **core.py** lifespan - after `mcp_server.set_active_db(app.state.db)` (optional, avoids a slow first query):
```python
            from backend.tweet_intelligence import mcp_research_tools
            mcp_research_tools.warm_index(app.state.db)
```
3. **Tool-count assertions**: `__main__.py` (`test-mcp`) and the README say "exactly 9 tools". There are now 18 once the manifest tools (search, pull, narrow) from docs/FEATURES-1-2.md are in.
   Update that warning/text and any test asserting 9.

Notes
- Index memory is about 250 MB per 100k chunks, held in Core's process, outside DuckDB's 256 MB limit.
- Index is read-only and rebuilds incrementally (new/updated rows); a full refresh runs every 30 min.
- Items saved but not embedded are keyword-searchable via `research` and appear in `archive_status`.

## YouTube transcript reliability (not implemented; needs your decision)
- Blocks (`RequestBlocked`/`IpBlocked`) are the main failure. `youtube-transcript-api` 1.2.4 accepts a
  `proxy_config` (e.g. `GenericProxyConfig`). Reading an optional `TI_YT_PROXY` env var in `youtube_worker.run_worker`
  is a 4-line change if you have a residential proxy; without one, blocks will keep recurring.
- A second-source fallback (yt-dlp subtitles) would cover blocked videos but adds a dependency; I did not add it.
