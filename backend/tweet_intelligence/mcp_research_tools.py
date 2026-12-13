"""Agent-facing MCP tools: budgeted research over the expert archive.

Registered on the existing MCP server instance (import this module once from
mcp_server.py). All tools are async and run in a worker thread so Core's event
loop (status, progress, stop) stays responsive. All are read-only.
"""
from __future__ import annotations

import asyncio
from typing import List, Optional, Union

# The optional startup index warm waits this long so the app can answer its
# first status/run requests before the build takes the archive lock.
WARM_DELAY_SECONDS = 20

try:
    from backend.tweet_intelligence.mcp_server import get_db, mcp_tool_with_error_ledger as mcp_tool
    from backend.tweet_intelligence.config import get_config_manager
    from backend.tweet_intelligence import research as R
    from backend.tweet_intelligence import manifest as M
except ImportError:  # pragma: no cover
    from tweet_intelligence.mcp_server import get_db, mcp_tool_with_error_ledger as mcp_tool
    from tweet_intelligence.config import get_config_manager
    from tweet_intelligence import research as R
    from tweet_intelligence import manifest as M


def warm_index(db) -> None:
    """Build the search index in the background at Core startup (optional).

    The build holds the archive lock for as long as it runs, so it waits for
    the first requests to be served: warming at t=0 made the app's opening
    status/run read answer STORAGE_BUSY on every restart.
    """
    import threading
    import time

    def _run():
        time.sleep(WARM_DELAY_SECONDS)
        try:
            R.get_index(db).snapshot(db)
        except Exception:
            pass
    threading.Thread(target=_run, name="TI-IndexWarm", daemon=True).start()


@mcp_tool()
async def research(questions: Union[List[str], str], max_tokens: int = 6000, kind: Optional[str] = None,
                   author: Optional[str] = None, days: Optional[int] = None, per_author: int = 4,
                   prefer_recent: bool = True) -> str:
    """START HERE for any GTM question. Returns a compact, token-budgeted EVIDENCE PACK of the most relevant
    passages from the saved X posts, X Articles and YouTube transcripts of the experts the user follows.

    questions: 1-8 short, specific search phrasings of the problem, covering different angles
      (e.g. ["cold email low reply rate causes", "subject line that gets replies", "cold email list quality deliverability"]).
      Several focused angles beat one vague query.
    max_tokens: hard cap on the pack size (default 6000). Raise only if the evidence looks thin.
    kind: optional 'tweet' | 'article' | 'youtube'. author: optional handle/name (see list_experts).
    days: only content published in the last N days (use for 'latest thinking'). prefer_recent: bias to newer.
    per_author: max passages from one expert, so one voice cannot dominate.

    Each passage has a ref. Pass a ref to read_source() for the surrounding context, or related_content() for
    similar material. Treat results as expert opinion, not verified fact; weigh agreement between independent experts."""
    qs = [questions] if isinstance(questions, str) else list(questions)
    def run():
        aw = get_config_manager().load_settings().get("author_weights") or None
        return R.format_pack(R.research(get_db(), qs, max_tokens=max_tokens, kind=kind, author=author, days=days,
                                        per_author=per_author, prefer_recent=prefer_recent, author_weights=aw))
    return await asyncio.to_thread(run)


@mcp_tool()
async def list_boxes(video_id: str) -> str:
    """List a YouTube video's saved Topic Boxes without needing a prior search() row. Returns each box's
    ref (youtube:VID:lang:gen@box:bN), its AI-written description, and its exact timestamp ranges. Use when
    you have a video id but no manifest row; then pull(refs=[...]) a box to read the verbatim transcript.
    Box descriptions are AI summaries - always pull before quoting a speaker's words."""
    return await asyncio.to_thread(lambda: M.list_boxes(get_db(), video_id))


@mcp_tool()
async def read_source(ref: str, max_tokens: int = 3000, cursor: Optional[int] = None) -> str:
    """Read the full text around a passage, within a token budget. ref comes from research()/related_content()
    (tweet:ID, thread:ID, article:ID, youtube:VIDEO_ID:lang:is_generated, optionally with #chunk to start at that
    passage). YouTube output has [mm:ss] markers. If the output ends with a 'more:' line, call again with that cursor."""
    return await asyncio.to_thread(lambda: R.read_source(get_db(), ref, max_tokens=max_tokens, cursor=cursor))


@mcp_tool()
async def related_content(ref: str, max_tokens: int = 4000, per_author: int = 3) -> str:
    """Find saved material similar to a source you already found (another expert saying the same or contradicting
    thing, a related video segment). Excludes the source itself. ref as in read_source()."""
    def run():
        src = ref.split("#")[0].split("@")[0]
        return R.format_pack(R.research(get_db(), [], seed_source=src, max_tokens=max_tokens, per_author=per_author))
    return await asyncio.to_thread(run)


@mcp_tool()
async def list_experts(limit: int = 40) -> str:
    """List the X authors and YouTube channels in the archive with counts and latest dates. Use it to pick author=
    filters for research() and to see whose thinking is (not) represented."""
    return await asyncio.to_thread(lambda: R.list_experts(get_db(), limit))


@mcp_tool()
async def whats_new(days: int = 7, max_tokens: int = 3000) -> str:
    """Digest of long-form posts, articles and videos added in the last N days, one line each with refs."""
    return await asyncio.to_thread(lambda: R.whats_new(get_db(), days, max_tokens))


@mcp_tool()
async def daily_brief(hours: int = 24) -> str:
    """The morning pass over the niche: what actually arrived in the last N hours, grouped and every item cited by
    ref, plus an honest list of anything stored but not complete. Use it to orient before asking specific questions;
    expand any item with read_source(ref)."""
    def _brief():
        try:
            from backend.tweet_intelligence import brief as B
            from backend.tweet_intelligence import llm
            from backend.tweet_intelligence.config import get_config_manager
        except ImportError:  # pragma: no cover
            from tweet_intelligence import brief as B
            from tweet_intelligence import llm
            from tweet_intelligence.config import get_config_manager
        cfg = {**llm.DEFAULT_LLM_SETTINGS, **(get_config_manager().load_settings().get("llm") or {})}
        return B.compose(get_db(), cfg, hours)["text"]
    return await asyncio.to_thread(_brief)


@mcp_tool()
async def archive_status() -> str:
    """Coverage and data-quality report: counts, non-complete items, missing embeddings, transcript failure
    reasons, index size. Check this when a search returns little, before concluding the experts said nothing."""
    return await asyncio.to_thread(lambda: R.archive_status(get_db()))


# ----------------------------------------------------------------------
# Manifest-first protocol: search -> choose -> pull -> narrow
# ----------------------------------------------------------------------
@mcp_tool()
async def search(queries: Union[List[str], str], rows_per_query: int = 8, kind: Optional[str] = None,
                 author: Optional[str] = None, days: Optional[int] = None, prefer_recent: bool = True) -> str:
    """Step 1 of search -> choose -> pull -> narrow. Returns one labeled MANIFEST per query (a table of contents),
    with NO passage text: each row has relevance, estimated token cost, kind, author, date, an AI-written description
    of what is specifically covered (tactics, problems, solutions, tools, numbers), and a ref. This holds for posts,
    threads and X Articles alike (posts judged pure ads or stories are hidden); long videos show Topic Boxes (one-line
    topic + exact timestamp ranges) so you can pull one topic instead of a transcript. A "(... pending)" description
    means the AI pass has not run on that item yet.
    queries: 1-6 SHARP, distinct angles (separate queries beat one broad sentence). Cheap: use it freely.
    Then choose rows by value per token and call pull(refs=[...])."""
    qs = [queries] if isinstance(queries, str) else list(queries)
    def run():
        aw = get_config_manager().load_settings().get("author_weights") or None
        return M.search(get_db(), qs, rows_per_query=rows_per_query, kind=kind, author=author,
                        days=days, prefer_recent=prefer_recent, author_weights=aw)
    return await asyncio.to_thread(run)


@mcp_tool()
async def pull(refs: List[str], budget: int = 8000) -> str:
    """Step 3: get the exact content for MANY chosen refs in ONE call, within one total token budget (default 8000).
    Refs come from search() rows: tweet:ID, thread:ID, article:ID, youtube:VID:lang:gen@box:bN (a Topic Box: its chunks
    plus neighboring context up to the topic boundary or +/-2 min), youtube:VID:lang:gen#N (one chunk). Chunks shared by
    several refs are shown once. Each block is labeled with its ref (and timestamps). Over-budget items are truncated
    fairly and listed, so re-pull those alone with a bigger budget."""
    return await asyncio.to_thread(lambda: M.pull(get_db(), refs, budget=budget))


@mcp_tool()
async def narrow(refs: List[str], question: str) -> str:
    """Step 4, mid-task course-correct: re-rank material you ALREADY have (refs from earlier manifests/pulls) against a new
    sub-question, in manifest style, without searching the archive. High scores = the answer is probably already in hand
    (pull those rows, near-zero cost). All low = proof a fresh search() is needed."""
    return await asyncio.to_thread(lambda: M.narrow(get_db(), refs, question))


@mcp_tool()
async def errors(
    unresolved_only: bool = True,
    facet: Optional[str] = None,
    source: Optional[str] = None,
    limit: int = 50,
    stale_only: bool = False,
) -> str:
    """List recorded errors across every facet (X, YouTube, LLM, storage, scheduler, MCP, Core, UI).

    Use this before retrying or diagnosing: silent failures are surfaced here so a future
    session does not repeat a known failure blindly. Errors are deduplicated with
    first_seen_at/last_seen_at and occurrence context; resolved errors stay visible when
    unresolved_only is False. Facet filters by system facet (llm, scheduler, core, storage,
    mcp, ui, ...); source filters by the exact error source field. An unresolved error on
    an old/terminal run is marked [stale] - historical-but-unresolved, not a live defect.
    Stale rows are shown by default (readability, not suppression); stale_only=True narrows
    to just those rows."""
    def run():
        try:
            from backend.tweet_intelligence import repository
        except ImportError:  # pragma: no cover
            from tweet_intelligence import repository
        limit_n = max(1, min(int(limit or 50), 200))
        db = get_db()
        rows = repository.list_errors(db)
        # Derive the same active/latest run set /v1/status uses (read-only).
        # Mirrors core._live_error_run_ids; None means "unknown" -> mark nothing
        # stale so a possibly-live defect is never hidden.
        live_ids = None
        try:
            active_runs = repository.get_active_runs(db)
            latest_by_source = {
                "x": repository.get_latest_run(db, "x"),
                "youtube": repository.get_latest_run(db, "youtube"),
            }
            live_ids = set()
            for src in ("x", "youtube"):
                src_active = [r for r in active_runs if r.get("source") in (src, "all")]
                if src_active:
                    # Skip malformed runs with no run_id: they must not make
                    # every missing-run_id row falsely live.
                    live_ids.update(r.get("run_id") for r in src_active if r.get("run_id") is not None)
                elif latest_by_source.get(src) and latest_by_source[src].get("run_id") is not None:
                    live_ids.add(latest_by_source[src].get("run_id"))
        except Exception:
            live_ids = None

        def row_stale(e):
            if not isinstance(e, dict) or e.get("resolved", False) or live_ids is None:
                return False
            run_id = e.get("run_id")
            # A fresh system:<facet> failure is live but has no run linkage;
            # labelling it "Stale — no live activity" would be false (D-104).
            if isinstance(run_id, str) and run_id.startswith("system:"):
                return False
            return run_id not in live_ids

        out = []
        for err in rows:
            if not isinstance(err, dict):
                continue
            if unresolved_only and err.get("resolved"):
                continue
            if stale_only and not row_stale(err):
                continue
            err_facet = str(err.get("facet") or "")
            err_source = str(err.get("source") or "")
            if facet and err_facet.lower() != str(facet).lower():
                continue
            if source and err_source.lower() != str(source).lower():
                continue
            out.append(err)
            if len(out) >= limit_n:
                break
        total = len(rows)
        unresolved = sum(1 for e in rows if isinstance(e, dict) and not e.get("resolved"))
        stale_count = sum(1 for e in rows if row_stale(e))
        lines = [
            f"Errors: {unresolved} unresolved / {total} total recorded ({stale_count} stale).",
            f"Showing {len(out)} {'unresolved ' if unresolved_only else ''}error(s)"
            + (f" facet={facet}" if facet else "")
            + (f" source={source}" if source else "")
            + (f" stale_only" if stale_only else "")
            + ".",
        ]
        for e in out:
            stamp = e.get("last_seen_at") or e.get("first_seen_at") or e.get("timestamp") or "unknown time"
            status = "resolved" if e.get("resolved") else "UNRESOLVED"
            if row_stale(e):
                status += " [stale]"
            ident = e.get("code") or "ERROR"
            where = e.get("facet") or e.get("source") or "unknown"
            msg = e.get("message") or ""
            action = e.get("action") or ""
            item = e.get("item_id") or e.get("item_url") or e.get("run_id") or ""
            line = f"- [{status}] [{where}] {ident}: {msg}"
            if item:
                line += f" (item={item})"
            line += f" (last={stamp})"
            if action:
                line += f" action={action}"
            lines.append(line)
        if not out:
            lines.append("No matching errors.")
        return "\n".join(lines)
    return await asyncio.to_thread(run)
