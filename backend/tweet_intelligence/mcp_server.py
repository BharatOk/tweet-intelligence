"""MCPServer over SSE (Server-Sent Events) for Tweet Intelligence.

Protocol: SSE over HTTP mounted on http://127.0.0.1:3010/sse (with optional streamable HTTP).
Mounts directly into FastAPI or runs standalone on port 3010.
Keeps embeddings warm in memory, eliminating subprocess spawning overhead.
Enables native Claude Desktop connectivity via:
  npx -y mcp-remote http://localhost:3010/sse

Exposes exactly the 9 documented MCP tools:
1. search_tweets
2. get_thread
3. get_article
4. get_recent_tweets
5. get_tweets_by_author
6. search_youtube_transcripts
7. get_video_transcript
8. get_channel_videos
9. search_all

All results are formatted with [Tweet], [Article], or [YouTube], original date or 'unknown date',
capture state, unread media notices ("This item contains media not transcribed/read"), and coverage warnings.
Includes non-destructive Claude Desktop configuration helpers preserving existing servers like YourMemory.
"""

from datetime import datetime, timezone, timedelta
import asyncio
from functools import wraps
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Union

# Ensure root and backend are on sys.path
_current_dir = Path(__file__).resolve().parent
_backend_dir = _current_dir.parent
_workspace_root = _backend_dir.parent
if str(_workspace_root) not in sys.path:
    sys.path.insert(0, str(_workspace_root))
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

# Import MCPServer with fallbacks
try:
    from mcp.server.mcpserver import MCPServer
except (ImportError, ModuleNotFoundError):
    try:
        from mcp.server.fastmcp import FastMCP as MCPServer
    except (ImportError, ModuleNotFoundError):
        class MCPServer:  # type: ignore
            def __init__(self, name: str, **kwargs: Any):
                self.name = name
                self.tools: Dict[str, Any] = {}

            def tool(self, **kwargs: Any):
                def decorator(fn: Any):
                    self.tools[fn.__name__] = fn
                    return fn
                return decorator

            def sse_app(self, **kwargs: Any):
                from starlette.applications import Starlette
                return Starlette()

            def run(self):
                pass

# Transport Security Settings
try:
    from mcp.server.transport_security import TransportSecuritySettings
except (ImportError, ModuleNotFoundError):
    TransportSecuritySettings = None  # type: ignore

try:
    from backend.tweet_intelligence.search import resolve_author_filter, search_content
    from backend.tweet_intelligence import author_display, repository
except (ImportError, ModuleNotFoundError):
    from tweet_intelligence.search import resolve_author_filter, search_content
    from tweet_intelligence import author_display, repository

logger = logging.getLogger("tweet_intelligence.mcp_server")

# Define the MCPServer instance
mcp = MCPServer("Tweet Intelligence")

_ACTIVE_DB: Optional[Any] = None


def set_active_db(db: Any) -> None:
    """Set active database instance for MCP tools (used in tests or runner)."""
    global _ACTIVE_DB
    _ACTIVE_DB = db


def get_db() -> Any:
    """MCP uses the Core's owner; it never silently creates a second archive."""
    if _ACTIVE_DB is None:
        raise RuntimeError('Core database is unavailable. Start the local Core before using MCP.')
    return _ACTIVE_DB


def _format_item(item: Dict[str, Any]) -> str:
    """Format an individual search item with markdown, badges, and warnings."""
    kind = item.get("kind", "tweet").lower()
    tag = "[Tweet]"
    if kind == "article":
        tag = "[Article]"
    elif kind in ("youtube", "transcript"):
        tag = "[YouTube]"

    canonical_id = item.get("canonical_id") or item.get("id") or "unknown"
    author = (item.get("author") or "unknown").lstrip("@")
    date_str = item.get("date") or "unknown date"
    capture_status = item.get("capture_status") or "complete"
    url = item.get("url") or ""

    header = f"{tag} ID: {canonical_id} | Author: @{author} | Date: {date_str} | Status: [{capture_status}]"
    if url:
        header += f"\nURL: {url}"

    title = item.get("title")
    if title:
        header += f"\nTitle: {title}"
    if kind in ("youtube", "transcript") and item.get('language'):
        header += f"\nTrack: Language={item['language']}, Auto-generated={item.get('is_generated')}"

    body_lines = []
    clean_text = item.get("clean_text") or ""
    if clean_text:
        body_lines.append(clean_text)

    matched_spans = item.get("matched_spans") or []
    if matched_spans and not clean_text:
        body_lines.append(f"Matched text: {matched_spans[0]}")

    rank_comps = item.get("rank_components") or {}
    if rank_comps:
        f_score = rank_comps.get("final_score", 0.0)
        s_rank = rank_comps.get("semantic_rank", "-")
        k_rank = rank_comps.get("keyword_rank", "-")
        body_lines.append(f"[Score: {f_score} | Semantic Rank: {s_rank} | Keyword Rank: {k_rank}]")

    if item.get("unread_media"):
        body_lines.append("Notice: This item contains media not transcribed/read.")

    warnings = item.get("coverage_warnings") or []
    for w in warnings:
        body_lines.append(f"Warning: {w}")

    return header + "\n" + "\n".join(body_lines)


def record_mcp_tool_exception(tool_name: str, exc: BaseException) -> None:
    """D-104: mirror an MCP tool failure into the universal ``system:mcp`` ledger.

    This lives at the tool boundary, not in the tool's own return path, so every
    documented return shape stays exactly as it was. The message is stable per
    (tool, exception type) so ``repository.record_error`` dedups repeats into
    occurrences; volatile detail goes in technical_context. Ledger errors are
    swallowed - losing a diagnostic must never change what the caller sees.
    """
    if _ACTIVE_DB is None:
        return
    try:
        repository.record_error(_ACTIVE_DB, {
            'source': 'system:mcp',
            'facet': 'mcp',
            'code': 'MCP_TOOL_FAILED',
            'message': f"MCP tool '{tool_name}' raised {type(exc).__name__}",
            'action': 'Inspect /v1/errors (facet=mcp), fix the underlying failure, then retry the tool.',
            'technical_context': f"{type(exc).__name__}: {exc}",
            'retryable': True,
            'resolved': False,
        }, facet='mcp')
    except Exception as ledger_error:  # pragma: no cover - safety net
        logger.warning("Could not record MCP tool failure in the ledger: %s", ledger_error)


def mcp_tool_with_error_ledger():
    """Register an async MCP tool whose exceptions also reach the D-104 ledger."""
    def decorator(fn):
        @wraps(fn)
        async def guarded(*args, **kwargs):
            try:
                return await fn(*args, **kwargs)
            except Exception as exc:
                # Off the event loop: a busy archive must not stall Core while
                # recording, and the original exception is always re-raised.
                try:
                    await asyncio.to_thread(record_mcp_tool_exception, fn.__name__, exc)
                except Exception:  # pragma: no cover - never mask the tool error
                    pass
                raise
        mcp.tool()(guarded)
        return guarded
    return decorator


def _threaded_tool(fn):
    """Keep synchronous Python callers while dispatching MCP off the event loop."""
    @wraps(fn)
    def guarded(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            record_mcp_tool_exception(fn.__name__, exc)
            raise

    @wraps(fn)
    async def dispatch(*args, **kwargs):
        return await asyncio.to_thread(guarded, *args, **kwargs)
    mcp.tool()(dispatch)
    return fn


# ---------------------------------------------------------------------
# MCP Tool 1: search_tweets
# ---------------------------------------------------------------------
@_threaded_tool
def search_tweets(
    query: str,
    author: Optional[str] = None,
    days: Optional[int] = None,
    historical: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Search stored tweets using hybrid semantic + keyword retrieval with rank fusion and recency."""
    db = get_db()
    try:
        res = search_content(
            db,
            query=query,
            kind="tweet",
            author=author,
            days=days,
            historical=historical,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        record_mcp_tool_exception('search_tweets', exc)
        return f"Error executing search_tweets: {exc}"

    if res.get("ambiguous"):
        candidates = ", ".join(res.get("candidates", []))
        # OF-185 stage 1 (display-only): name each candidate's platform + live count.
        _detail = author_display.describe_candidates(db, res.get("candidates", []))
        _extra = f" These are separate author rows on different platforms: {_detail}." if _detail else ""
        return f"AMBIGUOUS_AUTHOR: Multiple authors matched '{author}'. Candidates: {candidates}.{_extra} Please refine your search."

    items = res.get("items", [])
    total = res.get("total", 0)
    if not items:
        warning = "[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]\n" if res.get("degraded") else ""
        return warning + f"No tweets found matching query '{query}' (total: {total})."

    output = [f"=== Search Tweets Results for '{query}' (Found {total}, showing {len(items)}, offset {offset}) ==="]
    if res.get("degraded"):
        output.append("[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]")
    output.append("")

    for item in items:
        output.append(_format_item(item))
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 2: get_thread
# ---------------------------------------------------------------------
@_threaded_tool
def get_thread(thread_id: str) -> str:
    """Retrieve full tweet thread by thread_id or root tweet_id, with coverage state."""
    db = get_db()
    # Stored capture order, not conversation replies or timestamps, defines a thread.
    warnings = []
    with db.transaction() as conn:
        thread_row = conn.execute(
            """SELECT thread_id, root_tweet_id, coverage_state, coverage, members, tweet_ids
               FROM threads WHERE thread_id = ? OR root_tweet_id = ?""",
            [thread_id, thread_id],
        ).fetchone()
        target_thread_id = thread_row[0] if thread_row else thread_id
        coverage_state = (thread_row[2] or "unknown") if thread_row else "unknown"
        projection = """SELECT tweet_id, url, author_id, author_handle, author_name,
                               COALESCE(NULLIF(clean_text, ''), raw_text, ''), posted_at,
                               content_state, media, is_thread_root FROM tweets"""
        if thread_row:
            coverage = json.loads(thread_row[3]) if isinstance(thread_row[3], str) else thread_row[3]
            members = json.loads(thread_row[4]) if isinstance(thread_row[4], str) else thread_row[4]
            tweet_ids = json.loads(thread_row[5]) if isinstance(thread_row[5], str) else thread_row[5]
            ordered_ids = [m['tweet_id'] for m in (members or []) if isinstance(m, dict) and m.get('tweet_id')]
            ordered_ids = list(dict.fromkeys(ordered_ids or tweet_ids or []))
            if isinstance(coverage, dict) and coverage.get('reason'):
                warnings.append(f"Capture coverage: {coverage['reason']}")
            if ordered_ids:
                rows_by_id = {r[0]: r for r in conn.execute(
                    projection + " WHERE tweet_id IN (SELECT unnest(?::VARCHAR[]))", [ordered_ids]
                ).fetchall()}
                rows = [rows_by_id[t] for t in ordered_ids if t in rows_by_id]
                missing = [t for t in ordered_ids if t not in rows_by_id]
                if missing:
                    warnings.append('Missing saved thread members: ' + ', '.join(missing))
                    coverage_state = 'partial'
            else:
                rows = conn.execute(projection + ' WHERE tweet_id = ?', [thread_row[1]]).fetchall()
                warnings.append('Stored thread membership is missing; authored order and completeness are unknown.')
                coverage_state = 'unknown'
        else:
            # Keep legacy explicit associations, without treating replies as authored members.
            rows = conn.execute(
                projection + ' WHERE thread_id = ? OR tweet_id = ? ORDER BY posted_at ASC, tweet_id ASC',
                [target_thread_id, target_thread_id],
            ).fetchall()
            warnings.append('No saved thread coverage; authored order and completeness are unknown.')

    if not rows and not thread_row:
        return f"Thread '{thread_id}' not found."
    if coverage_state == 'complete' and any(r[7] != 'complete' for r in rows):
        coverage_state = 'partial'
        warnings.append('One or more saved thread members have incomplete capture state.')
    output = [
        f"=== Thread: {target_thread_id} | Coverage: [{coverage_state}] | Total Tweets: {len(rows)} ===",
        *[f'Warning: {warning}' for warning in warnings],
        "",
    ]

    for idx, r in enumerate(rows):
        t_id, url, a_id, handle, name, clean_txt, posted, state, media_raw, is_root = r
        date_str = posted.isoformat() if posted and isinstance(posted, datetime) else "unknown date"

        media_list = []
        if media_raw:
            try:
                media_list = json.loads(media_raw) if isinstance(media_raw, str) else media_raw
            except Exception:
                pass

        header = f"[Tweet] #{idx+1} | ID: {t_id} | @{(handle or name or 'unknown').lstrip('@')} | Date: {date_str} | Status: [{state}]"
        if url:
            header += f"\nURL: {url}"

        output.append(header)
        output.append(clean_txt or "")
        if media_list:
            output.append("Notice: This item contains media not transcribed/read.")
        if state != "complete":
            output.append(f"Warning: Tweet capture state is '{state}'")
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 3: get_article
# ---------------------------------------------------------------------
@_threaded_tool
def get_article(article_id_or_url: str) -> str:
    """Retrieve full text and metadata of an article by article_id or canonical URL."""
    db = get_db()
    row = db.execute(
        """
        SELECT article_id, url, linked_tweet_id, author_id, author_handle, author_name,
               title, text, raw_text, preview_text, published_at, blocks, content_state
        FROM articles
        WHERE article_id = ? OR url = ?
        """,
        [article_id_or_url, article_id_or_url],
    ).fetchone()

    if not row:
        return f"Article '{article_id_or_url}' not found."

    a_id, url, t_id, auth_id, handle, name, title, txt, raw_txt, prev_txt, pub, blocks_raw, state = row
    date_str = pub.isoformat() if pub and isinstance(pub, datetime) else "unknown date"

    blocks_list = []
    if blocks_raw:
        try:
            blocks_list = json.loads(blocks_raw) if isinstance(blocks_raw, str) else blocks_raw
        except Exception:
            pass

    has_unread_media = any(
        isinstance(b, dict) and b.get("type") in ("image", "media", "video") for b in blocks_list
    )

    output = [
        f"[Article] {title or 'Untitled'} | ID: {a_id} | Author: @{(handle or name or 'unknown').lstrip('@')} | Date: {date_str} | Status: [{state}]",
        f"URL: {url}",
    ]
    if t_id:
        output.append(f"Linked Tweet: {t_id}")
    output.append("")

    content_text = txt or raw_txt or prev_txt or ""
    output.append(content_text)

    if has_unread_media:
        output.append("")
        output.append("Notice: This item contains media not transcribed/read.")
    if state != "complete":
        output.append(f"Warning: Article capture state is '{state}'.")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 4: get_recent_tweets
# ---------------------------------------------------------------------
@_threaded_tool
def get_recent_tweets(days: int = 7, limit: int = 50, offset: int = 0) -> str:
    """Retrieve recent tweets within the specified days (default 7), sorted newest first."""
    db = get_db()
    now_utc = datetime.now(timezone.utc)
    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    if days is not None and days > 0:
        cutoff = now_utc - timedelta(days=days)
        sql = """
        SELECT tweet_id, url, author_id, author_handle, author_name,
               clean_text, posted_at, content_state, media
        FROM tweets
        WHERE posted_at >= ?
        ORDER BY posted_at DESC, tweet_id ASC
        LIMIT ? OFFSET ?
        """
        rows = db.execute(sql, [cutoff, limit, offset]).fetchall()
        count_row = db.execute("SELECT count(*) FROM tweets WHERE posted_at >= ?", [cutoff]).fetchone()
    else:
        sql = """
        SELECT tweet_id, url, author_id, author_handle, author_name,
               clean_text, posted_at, content_state, media
        FROM tweets
        ORDER BY posted_at DESC, tweet_id ASC
        LIMIT ? OFFSET ?
        """
        rows = db.execute(sql, [limit, offset]).fetchall()
        count_row = db.execute("SELECT count(*) FROM tweets").fetchone()

    total = count_row[0] if count_row else len(rows)
    if not rows:
        return f"No tweets found in the last {days} days."

    output = [f"=== Recent Tweets (Last {days} days, total {total}, showing {len(rows)}, offset {offset}) ===", ""]
    for r in rows:
        t_id, url, a_id, handle, name, clean_txt, posted, state, media_raw = r
        date_str = posted.isoformat() if posted and isinstance(posted, datetime) else "unknown date"

        media_list = []
        if media_raw:
            try:
                media_list = json.loads(media_raw) if isinstance(media_raw, str) else media_raw
            except Exception:
                pass

        header = f"[Tweet] ID: {t_id} | Author: @{(handle or name or 'unknown').lstrip('@')} | Date: {date_str} | Status: [{state}]"
        if url:
            header += f"\nURL: {url}"

        output.append(header)
        output.append(clean_txt or "")
        if media_list:
            output.append("Notice: This item contains media not transcribed/read.")
        if state != "complete":
            output.append(f"Warning: Tweet capture state is '{state}'.")
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 5: get_tweets_by_author
# ---------------------------------------------------------------------
@_threaded_tool
def get_tweets_by_author(
    author: str,
    days: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Retrieve tweets posted by a specific author handle or name, with fuzzy resolution."""
    db = get_db()
    resolved = resolve_author_filter(db, author)
    if resolved.get("ambiguous"):
        candidates = ", ".join(resolved.get("candidates", []))
        # OF-185 stage 1 (display-only): name each candidate's platform + live count.
        _detail = author_display.describe_candidates(db, resolved.get("candidates", []))
        _extra = f" These are separate author rows on different platforms: {_detail}." if _detail else ""
        return f"AMBIGUOUS_AUTHOR: Multiple authors matched '{author}'. Candidates: {candidates}.{_extra} Please refine your search."

    author_id = resolved.get("author_id")
    if not author_id:
        return f"Author '{author}' not found."

    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    params: List[Any] = [author_id]
    where_clause = "author_id = ?"
    if days is not None and days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        where_clause += " AND posted_at >= ?"
        params.append(cutoff)

    count_sql = f"SELECT count(*) FROM tweets WHERE {where_clause}"
    count_row = db.execute(count_sql, params).fetchone()
    total = count_row[0] if count_row else 0

    sql = f"""
    SELECT tweet_id, url, author_id, author_handle, author_name,
           clean_text, posted_at, content_state, media
    FROM tweets
    WHERE {where_clause}
    ORDER BY posted_at DESC, tweet_id ASC
    LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])
    rows = db.execute(sql, params).fetchall()

    if not rows:
        return f"No tweets found for author '{author}' (author_id: {author_id})."

    output = [f"=== Tweets by Author '{author}' (Found {total}, showing {len(rows)}, offset {offset}) ===", ""]
    for r in rows:
        t_id, url, a_id, handle, name, clean_txt, posted, state, media_raw = r
        date_str = posted.isoformat() if posted and isinstance(posted, datetime) else "unknown date"

        media_list = []
        if media_raw:
            try:
                media_list = json.loads(media_raw) if isinstance(media_raw, str) else media_raw
            except Exception:
                pass

        header = f"[Tweet] ID: {t_id} | Author: @{(handle or name or 'unknown').lstrip('@')} | Date: {date_str} | Status: [{state}]"
        if url:
            header += f"\nURL: {url}"

        output.append(header)
        output.append(clean_txt or "")
        if media_list:
            output.append("Notice: This item contains media not transcribed/read.")
        if state != "complete":
            output.append(f"Warning: Tweet capture state is '{state}'.")
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 6: search_youtube_transcripts
# ---------------------------------------------------------------------
@_threaded_tool
def search_youtube_transcripts(
    query: str,
    channel: Optional[str] = None,
    days: Optional[int] = None,
    historical: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Search YouTube video transcripts using hybrid semantic + keyword retrieval."""
    db = get_db()
    try:
        res = search_content(
            db,
            query=query,
            kind="transcript",
            author=channel,
            days=days,
            historical=historical,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        record_mcp_tool_exception('search_youtube_transcripts', exc)
        return f"Error executing search_youtube_transcripts: {exc}"

    if res.get("ambiguous"):
        candidates = ", ".join(res.get("candidates", []))
        # OF-185 stage 1 (display-only): name each candidate's platform + live count.
        _detail = author_display.describe_candidates(db, res.get("candidates", []))
        _extra = f" These are separate author rows on different platforms: {_detail}." if _detail else ""
        return f"AMBIGUOUS_AUTHOR: Multiple channels matched '{channel}'. Candidates: {candidates}.{_extra} Please refine your search."

    items = res.get("items", [])
    total = res.get("total", 0)
    if not items:
        warning = "[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]\n" if res.get("degraded") else ""
        return warning + f"No YouTube transcripts found matching query '{query}' (total: {total})."

    output = [f"=== YouTube Transcript Results for '{query}' (Found {total}, showing {len(items)}, offset {offset}) ==="]
    if res.get("degraded"):
        output.append("[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]")
    output.append("")

    for item in items:
        output.append(_format_item(item))
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 7: get_video_transcript
# ---------------------------------------------------------------------
@_threaded_tool
def get_video_transcript(video_id: str, language: Optional[str] = None, is_generated: Optional[bool] = None) -> str:
    """Retrieve a full saved transcript; use search track metadata for exact language/manual selection."""
    db = get_db()
    v_row = db.execute(
        """
        SELECT v.video_id, v.channel_id, v.url, v.title, v.description,
               v.duration_ms, v.published_at, v.transcript_status, y.name, y.handle
        FROM videos v
        JOIN youtube_channels y ON v.channel_id = y.channel_id
        WHERE v.video_id = ?
        """,
        [video_id],
    ).fetchone()

    if not v_row:
        return f"Video '{video_id}' not found."

    vid, c_id, url, title, desc, dur, pub, t_status, c_name, c_handle = v_row
    date_str = pub.isoformat() if pub and isinstance(pub, datetime) else "unknown date"

    # Query transcript
    track_filters, track_parameters = ["video_id = ?"], [video_id]
    if language is not None:
        track_filters.append("language = ?")
        track_parameters.append(language)
    if is_generated is not None:
        track_filters.append("is_generated = ?")
        track_parameters.append(is_generated)
    t_row = db.execute(
        """
        SELECT language, is_generated, content_sha256, text, content_state
        FROM transcripts
        WHERE """ + " AND ".join(track_filters) + """
        ORDER BY is_generated ASC, fetched_at DESC
        LIMIT 1
        """,
        track_parameters,
    ).fetchone()

    capture_status = t_row[4] if t_row else t_status
    output = [
        f"[YouTube] Title: {title} | Video ID: {vid} | Channel: {c_name} (@{(c_handle or '').lstrip('@')}) | Date: {date_str} | Status: [{capture_status}]",
        f"URL: {url}",
    ]

    if not t_row:
        output.append("")
        if language is not None or is_generated is not None:
            output.append(f"Notice: Requested saved track is not available (language={language}, auto-generated={is_generated}).")
            output.append("Notice: This item contains media not transcribed/read.")
            return "\n".join(output)
        output.append(f"Notice: Transcript is not available for this video (status: {t_status}).")
        output.append("Notice: This item contains media not transcribed/read.")
        return "\n".join(output)

    lang, is_gen, sha, full_text, state = t_row
    output.append(f"Track: Language={lang}, Auto-generated={is_gen}, State=[{state}]")
    output.append("")
    output.append(full_text or "")

    if state != "complete":
        output.append("")
        output.append("Notice: This item contains media not transcribed/read.")
        output.append(f"Warning: Saved transcript content state is '{state}'.")
    if t_status != "complete":
        output.append(f"Warning: Another transcript fetch is {t_status}; this saved {lang} transcript is {state}.")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 8: get_channel_videos
# ---------------------------------------------------------------------
@_threaded_tool
def get_channel_videos(
    channel: str,
    days: Optional[int] = 30,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """List channel videos; days=None includes all saved history and unknown dates."""
    db = get_db()
    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    # Resolve channel by channel_id, handle, or name
    clean_chan = channel.lstrip("@").strip().lower()
    ch_row = db.execute(
        """
        SELECT channel_id, name, handle, rss_url
        FROM youtube_channels
        WHERE channel_id = ?
           OR LOWER(TRIM(LEADING '@' FROM handle)) = ?
           OR LOWER(name) = ?
        """,
        [channel, clean_chan, clean_chan],
    ).fetchone()

    if not ch_row:
        return f"YouTube channel '{channel}' not found."

    c_id, name, handle, rss_url = ch_row
    where = "channel_id = ?"
    parameters: List[Any] = [c_id]
    if days is not None:
        where += " AND published_at >= ?"
        parameters.append(datetime.now(timezone.utc) - timedelta(days=days))
    period = "All saved dates" if days is None else f"Last {days} days"
    count_row = db.execute(f"SELECT count(*) FROM videos WHERE {where}", parameters).fetchone()
    total = count_row[0] if count_row else 0
    rows = db.execute(
        f"""
        SELECT video_id, url, title, duration_ms, published_at, transcript_status
        FROM videos
        WHERE {where}
        ORDER BY published_at DESC NULLS LAST, video_id ASC
        LIMIT ? OFFSET ?
        """,
        [*parameters, limit, offset],
    ).fetchall()

    if not rows:
        return f"No videos found for channel '{name}' ({period}, total {total}, offset {offset})."

    output = [
        f"=== Videos for Channel '{name}' (@{(handle or '').lstrip('@')}) ({period}, total {total}, showing {len(rows)}, offset {offset}) ===",
        "",
    ]

    for r in rows:
        vid, url, title, dur, pub, t_status = r
        date_str = pub.isoformat() if pub and isinstance(pub, datetime) else "unknown date"

        header = f"[YouTube] Title: {title} | Video ID: {vid} | Date: {date_str} | Status: [{t_status}]"
        if url:
            header += f"\nURL: {url}"

        output.append(header)
        if t_status != "complete":
            output.append("Notice: This item contains media not transcribed/read.")
            output.append(f"Warning: Transcript status is '{t_status}'.")
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# MCP Tool 9: search_all
# ---------------------------------------------------------------------
@_threaded_tool
def search_all(
    query: str,
    author: Optional[str] = None,
    days: Optional[int] = None,
    historical: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> str:
    """Universal hybrid search across tweets, articles, and YouTube transcripts."""
    db = get_db()
    try:
        res = search_content(
            db,
            query=query,
            kind=None,
            author=author,
            days=days,
            historical=historical,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        record_mcp_tool_exception('search_all', exc)
        return f"Error executing search_all: {exc}"

    if res.get("ambiguous"):
        candidates = ", ".join(res.get("candidates", []))
        # OF-185 stage 1 (display-only): name each candidate's platform + live count.
        _detail = author_display.describe_candidates(db, res.get("candidates", []))
        _extra = f" These are separate author rows on different platforms: {_detail}." if _detail else ""
        return f"AMBIGUOUS_AUTHOR: Multiple authors matched '{author}'. Candidates: {candidates}.{_extra} Please refine your search."

    items = res.get("items", [])
    total = res.get("total", 0)
    if not items:
        warning = "[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]\n" if res.get("degraded") else ""
        return warning + f"No content found matching query '{query}' (total: {total})."

    output = [f"=== Universal Search Results for '{query}' (Found {total}, showing {len(items)}, offset {offset}) ==="]
    if res.get("degraded"):
        output.append("[DEGRADED MODE: Semantic model unavailable, using keyword retrieval only]")
    output.append("")

    for item in items:
        output.append(_format_item(item))
        output.append("---")

    return "\n".join(output)


# ---------------------------------------------------------------------
# Claude Desktop Configuration Snippet & Merger
# ---------------------------------------------------------------------
def get_claude_desktop_config_snippet() -> Dict[str, Any]:
    """Return recommended Claude Desktop configuration snippet for Tweet Intelligence over SSE."""
    return {
        "mcpServers": {
            "tweet-intelligence": {
                "command": "npx",
                "args": [
                    "-y",
                    "mcp-remote",
                    "http://localhost:3010/sse",
                ],
            }
        }
    }


def merge_claude_desktop_config(
    config_path: Optional[Union[Path, str]] = None,
    server_url: str = "http://localhost:3010/sse",
) -> Dict[str, Any]:
    """Safely register tweet-intelligence MCP server in claude_desktop_config.json using SSE via mcp-remote.

    CRITICAL: Preserves existing servers (especially 'YourMemory') completely without modification.
    """
    if config_path is None:
        appdata = os.environ.get("APPDATA")
        if appdata:
            config_path = Path(appdata) / "Claude" / "claude_desktop_config.json"
        else:
            config_path = Path("claude_desktop_config.json")
    else:
        config_path = Path(config_path)

    config_data: Dict[str, Any] = {"mcpServers": {}}
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError('Existing assistant configuration must be a JSON object.')
                config_data = loaded
        except Exception as exc:
            raise ValueError(f'Existing assistant configuration was not changed: {exc}') from exc

    if 'mcpServers' in config_data and not isinstance(config_data['mcpServers'], dict):
        raise ValueError('Existing mcpServers must be a JSON object; configuration was not changed.')
    config_data.setdefault('mcpServers', {})

    had_your_memory = "YourMemory" in config_data["mcpServers"]
    original_your_memory = (
        dict(config_data["mcpServers"]["YourMemory"]) if had_your_memory else None
    )
    original_servers = {
        k: (dict(v) if isinstance(v, dict) else v)
        for k, v in config_data["mcpServers"].items()
        if k != "tweet-intelligence"
    }

    config_data["mcpServers"]["tweet-intelligence"] = {
        "command": "npx",
        "args": [
            "-y",
            "mcp-remote",
            server_url,
        ],
    }

    # Atomically write to destination
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temp_file = config_path.with_suffix(".tmp")
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2)
    os.replace(temp_file, config_path)

    # Verification gate
    if had_your_memory:
        assert (
            config_data["mcpServers"].get("YourMemory") == original_your_memory
        ), "CRITICAL: YourMemory entry was modified or destroyed!"

    for server_name, server_val in original_servers.items():
        assert (
            config_data["mcpServers"].get(server_name) == server_val
        ), f"CRITICAL: Existing server '{server_name}' entry was modified or destroyed!"

    return config_data


def remove_claude_desktop_config(
    config_path: Optional[Union[Path, str]] = None,
) -> Dict[str, Any]:
    """Safely remove tweet-intelligence MCP server from claude_desktop_config.json on uninstall.

    CRITICAL: Preserves existing servers (especially 'YourMemory') completely without modification.
    """
    if config_path is None:
        appdata = os.environ.get("APPDATA")
        if appdata:
            config_path = Path(appdata) / "Claude" / "claude_desktop_config.json"
        else:
            config_path = Path("claude_desktop_config.json")
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        return {"mcpServers": {}}

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config_data = json.load(f)
    except Exception as exc:
        logger.warning("Could not read %s: %s", config_path, exc)
        return {}

    servers = config_data.get("mcpServers", {})
    if "tweet-intelligence" in servers:
        del servers["tweet-intelligence"]
        config_data["mcpServers"] = servers
        temp_file = config_path.with_suffix(".tmp")
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=2)
            os.replace(temp_file, config_path)
            logger.info("Removed tweet-intelligence from %s", config_path)
        except Exception as exc:
            if temp_file.exists():
                temp_file.unlink(missing_ok=True)
            logger.error("Failed writing updated config to %s: %s", config_path, exc)

    return config_data


# Backward-compatible alias
verify_or_update_claude_desktop_config = merge_claude_desktop_config


# ---------------------------------------------------------------------
# SSE App Factory and Standalone Execution
# ---------------------------------------------------------------------
def get_sse_app(
    sse_path: str = "/sse",
    message_path: str = "/messages/",
    transport_security: Optional[Any] = None,
    **kwargs: Any,
) -> Any:
    """Create and return configured Starlette SSE application with DNS rebinding support for localhost/test."""
    if transport_security is None and TransportSecuritySettings is not None:
        transport_security = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[
                "127.0.0.1:*",
                "127.0.0.1",
                "localhost:*",
                "localhost",
                "[::1]:*",
                "[::1]",
                "testserver",
                "testserver:*",
            ],
            allowed_origins=[
                "http://127.0.0.1:*",
                "http://127.0.0.1",
                "http://localhost:*",
                "http://localhost",
                "http://[::1]:*",
                "http://[::1]",
                "http://testserver",
                "http://testserver:*",
            ],
        )

    return mcp.sse_app(
        sse_path=sse_path,
        message_path=message_path,
        transport_security=transport_security,
        **kwargs,
    )


def main() -> None:
    """Run standalone MCP SSE server."""
    import uvicorn
    port = int(os.environ.get("TWEET_INTEL_PORT", os.environ.get("PORT", 3010)))

    from backend.tweet_intelligence.core import create_app
    logger.info("Starting Tweet Intelligence Core with MCP on127.0.0.1:%d/sse", port)
    uvicorn.run(create_app(), host='127.0.0.1', port=port)


try:
    from backend.tweet_intelligence import mcp_research_tools  # noqa: F401  registers new tools
except (ImportError, ModuleNotFoundError):
    from tweet_intelligence import mcp_research_tools  # noqa: F401  registers new tools


if __name__ == "__main__":
    main()
