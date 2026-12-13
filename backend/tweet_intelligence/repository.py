"""Repository operations for Tweet Intelligence.

Implements named-column INSERT ... ON CONFLICT DO UPDATE on natural source keys,
strict non-downgrade rules (preventing preview/partial from overwriting complete text),
SHA-256 transcript content hashing, author alias updates, and run/error lifecycle queries.
"""

from contextlib import nullcontext
from datetime import date, datetime, timezone
import hashlib
import json
import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

# Helper functions to interface with either DatabaseOwner or duckdb.DuckDBPyConnection


def _execute(db: Any, query: str, parameters: Optional[Any] = None) -> Any:
    if hasattr(db, "execute") and hasattr(db, "lock"):
        return db.execute(query, parameters)
    elif hasattr(db, "execute"):
        if parameters is not None:
            return db.execute(query, parameters)
        return db.execute(query)
    raise TypeError(f"Expected DatabaseOwner or DuckDBPyConnection, got {type(db)}")


def _fetchall(db: Any, query: str, parameters: Optional[Any] = None) -> List[tuple]:
    if hasattr(db, "fetchall") and hasattr(db, "lock"):
        return db.fetchall(query, parameters)
    res = _execute(db, query, parameters)
    return res.fetchall()


def _fetchone(db: Any, query: str, parameters: Optional[Any] = None) -> Optional[tuple]:
    if hasattr(db, "fetchone") and hasattr(db, "lock"):
        return db.fetchone(query, parameters)
    res = _execute(db, query, parameters)
    return res.fetchone()


_JSON_COLUMNS = frozenset({
    "aliases", "hashtags", "links", "media", "article_links", "observed_occurrences",
    "chunk_spans", "tweet_ids", "members", "coverage", "blocks", "preferred_languages",
    "cues", "raw_cues", "errors", "counts",
})


def _row_to_dict(cursor_or_cols: Any, row: Optional[tuple]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    if hasattr(cursor_or_cols, "description"):
        cols = [col[0] for col in cursor_or_cols.description]
    else:
        cols = cursor_or_cols

    res: Dict[str, Any] = dict(zip(cols, row))
    for k, v in res.items():
        # Source text may itself be valid JSON; only schema JSON fields are decoded.
        if k in _JSON_COLUMNS and isinstance(v, str):
            try:
                res[k] = json.loads(v)
            except json.JSONDecodeError:
                pass
    return res


def _to_json_str(val: Any, default_str: str = "[]") -> str:
    if val is None:
        return default_str
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, str):
        return val
    return default_str


# ----------------------------------------------------------------------
# Authors
# ----------------------------------------------------------------------


def upsert_author(db: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """Upsert author record by author_id."""
    author_id = data["author_id"]
    platform = data["platform"]
    handle = data.get("handle")
    name = data.get("name")
    aliases = _to_json_str(data.get("aliases"), "[]")
    first_seen_at = data.get("first_seen_at") or datetime.now(timezone.utc)
    last_seen_at = data.get("last_seen_at") or datetime.now(timezone.utc)

    query = """
    INSERT INTO authors (author_id, platform, handle, name, aliases, first_seen_at, last_seen_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (author_id) DO UPDATE SET
      platform = EXCLUDED.platform,
      handle = COALESCE(EXCLUDED.handle, authors.handle),
      name = COALESCE(EXCLUDED.name, authors.name),
      aliases = CASE WHEN EXCLUDED.aliases = '[]'::JSON THEN authors.aliases ELSE EXCLUDED.aliases END,
      last_seen_at = COALESCE(EXCLUDED.last_seen_at, authors.last_seen_at);
    """
    _execute(db, query, [author_id, platform, handle, name, aliases, first_seen_at, last_seen_at])
    return get_author(db, author_id)  # type: ignore


def update_author_aliases(db: Any, author_id: str, aliases_list: List[str]) -> None:
    """Update aliases for an author without requiring a schema migration or new table."""
    deduped = list(dict.fromkeys(aliases_list))
    aliases_json = json.dumps(deduped, ensure_ascii=False)
    _execute(db, "UPDATE authors SET aliases = ? WHERE author_id = ?", [aliases_json, author_id])


def get_author(db: Any, author_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve author by author_id."""
    res = _execute(db, "SELECT * FROM authors WHERE author_id = ?", [author_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


# ----------------------------------------------------------------------
# Tweets
# ----------------------------------------------------------------------


def _has_vector_tuple(embeddings: Any) -> bool:
    """A usable vector tuple: non-empty, and every vector the pinned 384 dimensions.

    Tolerant of the sequence type on purpose - a row read back from DuckDB carries
    arrays, not lists, and re-indexing a read-back row must not look like a failure.
    """
    if embeddings is None or isinstance(embeddings, (str, bytes)):
        return False
    try:
        vectors = list(embeddings)
    except TypeError:
        return False
    if not vectors:
        return False
    for vec in vectors:
        if isinstance(vec, (str, bytes)):
            return False
        try:
            if len(vec) != 384:
                return False
        except TypeError:
            return False
    return True


def _has_spans(spans: Any) -> bool:
    if isinstance(spans, str):
        try:
            spans = json.loads(spans)
        except Exception:
            return False
    return isinstance(spans, (list, tuple)) and len(spans) > 0


def _clear_tuple(data: Dict[str, Any]) -> None:
    """No vectors, no spans, no model - one consistent empty tuple, never half of one."""
    data["embeddings"] = None
    data["chunk_spans"] = "[]"
    data["model_name"] = None


def _auto_embed(
    data: Dict[str, Any],
    text: str,
    cues: Optional[List[Dict[str, Any]]] = None,
    fallback_text: Optional[str] = None,
    *,
    key: str = "source",
) -> str:
    """Make `data` carry one atomic (vectors, spans, model) tuple, and say which way.

    The four defects in this path (OF-048, OF-049, OF-065, OF-081) were one silence: a
    complete source stored with no vectors, or with vectors and spans that disagreed, and
    nothing anywhere saying which had happened. So the rules are explicit and the outcome
    is returned rather than logged:

      provided     the caller's tuple was already complete and consistent - kept as is
      computed     the encoder produced a complete tuple - stored atomically
      empty        the source has no text - no vectors and no placeholder (OF-049)
      unavailable  the encoder failed or returned nothing - the row is still written, with
                   a consistent empty tuple, and the outcome travels to the caller so its
                   error channel can name the item (OF-048, OF-081)

    Capture always wins over indexing: an encoder outage never costs the source, it only
    costs the vectors, visibly.
    """
    embeddings = data.get("embeddings")
    if not str(text or "").strip():
        # A source with no text has nothing to embed, so a vector for it is always a
        # placeholder - drop it whatever the caller sent (OF-049).
        _clear_tuple(data)
        return "empty"
    if _has_vector_tuple(embeddings):
        if _has_spans(data.get("chunk_spans")):
            return "provided"
        # Vectors whose spans are unknown cannot be cited, so the pair is dropped and
        # recomputed rather than stored half-consistent (OF-065).
        _clear_tuple(data)
    if not str(text or "").strip():
        _clear_tuple(data)
        return "empty"
    try:
        try:
            from backend.tweet_intelligence.search import generate_content_embeddings
        except ImportError:
            from tweet_intelligence.search import generate_content_embeddings
        vectors, spans, model = generate_content_embeddings(
            str(text or ""), cues=cues, fallback_text=fallback_text
        )
    except Exception as exc:
        logger.warning("Embedding unavailable for %s: %s", key, exc)
        _clear_tuple(data)
        return "unavailable"
    if not _has_vector_tuple(vectors) or not _has_spans(spans):
        # An empty generation is a fact, not a success (OF-049): it must not be stored as
        # a tuple, and it must not be counted as one.
        logger.warning("Embedding produced no usable tuple for %s; source stored without vectors", key)
        _clear_tuple(data)
        return "unavailable"
    data["embeddings"] = vectors
    data["chunk_spans"] = spans
    data["model_name"] = model
    return "computed"


def upsert_tweet(db: Any, data: Dict[str, Any], *, embed_if_missing: bool = True) -> Dict[str, Any]:
    """Upsert tweet with non-downgrade guarantee:

    A complete content_state cannot be overwritten by preview, partial, unavailable, or failed.
    """
    tweet_id = data["tweet_id"]
    url = (data.get("url") or "").strip() or f"https://x.com/i/status/{tweet_id}"
    author_id = data.get("author_id")
    author_handle = data.get("author_handle")
    author_name = data.get("author_name")
    raw_text = data.get("raw_text") or data.get("clean_text") or data.get("text") or data.get("content_text") or ""
    clean_text = data.get("clean_text") or raw_text
    fb_text = f"Tweet {tweet_id} by {author_name or author_handle or 'unknown'}: {url}"
    if embed_if_missing:
        _auto_embed(data, clean_text, fallback_text=fb_text)
    posted_at = data.get("posted_at")
    collected_at = data.get("collected_at") or datetime.now(timezone.utc)
    likes = data.get("likes", 0)
    replies = data.get("replies", 0)
    reposts = data.get("reposts", 0)
    show_more_clicked = bool(data.get("show_more_clicked", False))
    detail_checked_at = data.get("detail_checked_at")
    thread_id = data.get("thread_id")
    is_thread_root = bool(data.get("is_thread_root", False))
    reply_to_tweet_id = data.get("reply_to_tweet_id")
    quote_tweet_id = data.get("quote_tweet_id")
    conversation_id = data.get("conversation_id")
    hashtags = _to_json_str(data.get("hashtags"), "[]")
    links = _to_json_str(data.get("links"), "[]")
    media = _to_json_str(data.get("media"), "[]")
    article_links = _to_json_str(data.get("article_links"), "[]")
    observed_occurrences = _to_json_str(data.get("observed_occurrences"), "[]")
    content_state = data.get("content_state", "complete")
    content_error = data.get("content_error")
    # Avoid DuckDB probing optional Python numeric modules for every nested scalar.
    embeddings = json.dumps(data["embeddings"]) if data.get("embeddings") is not None else None
    chunk_spans = _to_json_str(data.get("chunk_spans"), "[]")
    model_name = data.get("model_name")

    query = """
    INSERT INTO tweets (
      tweet_id, url, author_id, author_handle, author_name, raw_text, clean_text,
      posted_at, collected_at, likes, replies, reposts, show_more_clicked,
      detail_checked_at, thread_id, is_thread_root, reply_to_tweet_id,
      quote_tweet_id, conversation_id, hashtags, links, media, article_links,
      observed_occurrences, content_state, content_error, embeddings,
      chunk_spans, model_name
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (tweet_id) DO UPDATE SET
      url = EXCLUDED.url,
      author_id = COALESCE(EXCLUDED.author_id, tweets.author_id),
      author_handle = COALESCE(EXCLUDED.author_handle, tweets.author_handle),
      author_name = COALESCE(EXCLUDED.author_name, tweets.author_name),
      raw_text = CASE WHEN tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN tweets.raw_text ELSE EXCLUDED.raw_text END,
      clean_text = CASE WHEN tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN tweets.clean_text ELSE EXCLUDED.clean_text END,
      posted_at = COALESCE(EXCLUDED.posted_at, tweets.posted_at),
      collected_at = EXCLUDED.collected_at,
      likes = COALESCE(EXCLUDED.likes, tweets.likes),
      replies = COALESCE(EXCLUDED.replies, tweets.replies),
      reposts = COALESCE(EXCLUDED.reposts, tweets.reposts),
      show_more_clicked = (tweets.show_more_clicked OR EXCLUDED.show_more_clicked),
      detail_checked_at = COALESCE(EXCLUDED.detail_checked_at, tweets.detail_checked_at),
      thread_id = COALESCE(EXCLUDED.thread_id, tweets.thread_id),
      is_thread_root = (tweets.is_thread_root OR EXCLUDED.is_thread_root),
      reply_to_tweet_id = COALESCE(EXCLUDED.reply_to_tweet_id, tweets.reply_to_tweet_id),
      quote_tweet_id = COALESCE(EXCLUDED.quote_tweet_id, tweets.quote_tweet_id),
      conversation_id = COALESCE(EXCLUDED.conversation_id, tweets.conversation_id),
      hashtags = CASE WHEN EXCLUDED.hashtags = '[]'::JSON THEN tweets.hashtags ELSE EXCLUDED.hashtags END,
      links = CASE WHEN EXCLUDED.links = '[]'::JSON THEN tweets.links ELSE EXCLUDED.links END,
      media = CASE WHEN EXCLUDED.media = '[]'::JSON THEN tweets.media ELSE EXCLUDED.media END,
      article_links = CASE WHEN EXCLUDED.article_links = '[]'::JSON THEN tweets.article_links ELSE EXCLUDED.article_links END,
      observed_occurrences = CASE WHEN EXCLUDED.observed_occurrences = '[]'::JSON THEN tweets.observed_occurrences ELSE EXCLUDED.observed_occurrences END,
      content_state = CASE WHEN tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN tweets.content_state ELSE EXCLUDED.content_state END,
      content_error = CASE WHEN tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN tweets.content_error ELSE EXCLUDED.content_error END,
      embeddings = CASE WHEN (tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.clean_text IS NOT DISTINCT FROM tweets.clean_text) THEN tweets.embeddings ELSE EXCLUDED.embeddings END,
      chunk_spans = CASE WHEN (tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.clean_text IS NOT DISTINCT FROM tweets.clean_text) THEN tweets.chunk_spans ELSE EXCLUDED.chunk_spans END,
      model_name = CASE WHEN (tweets.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.clean_text IS NOT DISTINCT FROM tweets.clean_text) THEN tweets.model_name ELSE EXCLUDED.model_name END;
    """
    _execute(
        db,
        query,
        [
            tweet_id,
            url,
            author_id,
            author_handle,
            author_name,
            raw_text,
            clean_text,
            posted_at,
            collected_at,
            likes,
            replies,
            reposts,
            show_more_clicked,
            detail_checked_at,
            thread_id,
            is_thread_root,
            reply_to_tweet_id,
            quote_tweet_id,
            conversation_id,
            hashtags,
            links,
            media,
            article_links,
            observed_occurrences,
            content_state,
            content_error,
            embeddings,
            chunk_spans,
            model_name,
        ],
    )
    return get_tweet(db, tweet_id)  # type: ignore


def get_tweet(db: Any, tweet_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve tweet by tweet_id."""
    res = _execute(db, "SELECT * FROM tweets WHERE tweet_id = ?", [tweet_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_tweet_by_url(db: Any, url: str) -> Optional[Dict[str, Any]]:
    """Retrieve tweet by url."""
    res = _execute(db, "SELECT * FROM tweets WHERE url = ?", [url])
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_recent_tweet_ids(db: Any, limit: int = 100) -> List[str]:
    """Retrieve recent tweet IDs for overlap checkpointing."""
    res = _execute(
        db,
        """SELECT t.tweet_id FROM tweets t WHERE t.content_state='complete'
        AND NOT EXISTS (SELECT 1 FROM threads th WHERE (th.root_tweet_id=t.tweet_id OR th.thread_id=t.thread_id)
                        AND th.coverage_state<>'complete')
        AND NOT EXISTS (SELECT 1 FROM articles a WHERE a.linked_tweet_id=t.tweet_id AND a.content_state<>'complete')
        ORDER BY t.posted_at DESC NULLS LAST, t.collected_at DESC LIMIT ?""",
        [limit],
    )
    rows = res.fetchall()
    return [str(r[0]) for r in rows if r and r[0]]


def get_all_captured_tweet_ids(db: Any) -> List[str]:
    """Return all tweet IDs already captured (any state) for cheap skip/dedup.

    D-072a: the collector must know the full captured set so already-captured
    cards are cheap skips that do not consume the run's genuinely-new budget.
    """
    res = _execute(db, "SELECT tweet_id FROM tweets WHERE tweet_id IS NOT NULL")
    rows = res.fetchall()
    return [str(r[0]) for r in rows if r and r[0]]


# ----------------------------------------------------------------------
# Threads
# ----------------------------------------------------------------------


def upsert_thread(db: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """Upsert thread with non-downgrade guarantee."""
    thread_id = data["thread_id"]
    root_tweet_id = data.get("root_tweet_id") or data.get("thread_id") or thread_id
    tweet_ids = _to_json_str(data.get("tweet_ids"), "[]")
    members = _to_json_str(data.get("members"), "[]")
    coverage_state = data.get("coverage_state", "unknown")
    coverage = _to_json_str(data.get("coverage"), "{}")
    updated_at = data.get("updated_at") or datetime.now(timezone.utc)

    query = """
    INSERT INTO threads (thread_id, root_tweet_id, tweet_ids, members, coverage_state, coverage, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (thread_id) DO UPDATE SET
      root_tweet_id = EXCLUDED.root_tweet_id,
      tweet_ids = CASE WHEN threads.coverage_state = 'complete' AND EXCLUDED.coverage_state != 'complete' THEN threads.tweet_ids ELSE EXCLUDED.tweet_ids END,
      members = CASE WHEN threads.coverage_state = 'complete' AND EXCLUDED.coverage_state != 'complete' THEN threads.members ELSE EXCLUDED.members END,
      coverage_state = CASE WHEN threads.coverage_state = 'complete' AND EXCLUDED.coverage_state != 'complete' THEN threads.coverage_state ELSE EXCLUDED.coverage_state END,
      coverage = CASE WHEN threads.coverage_state = 'complete' AND EXCLUDED.coverage_state != 'complete' THEN threads.coverage ELSE EXCLUDED.coverage END,
      updated_at = EXCLUDED.updated_at;
    """
    _execute(db, query, [thread_id, root_tweet_id, tweet_ids, members, coverage_state, coverage, updated_at])
    if coverage_state == "complete" and json.loads(tweet_ids):
        # A newly verified thread can correct earlier recommendation membership.
        # Partial captures cannot invalidate the existing complete relationship.
        _execute(db, """UPDATE tweets SET thread_id = NULL, is_thread_root = FALSE
                   WHERE thread_id = ? AND tweet_id NOT IN
                   (SELECT unnest(?::JSON::VARCHAR[]))""", [thread_id, tweet_ids])
    return get_thread(db, thread_id)  # type: ignore


def get_thread(db: Any, thread_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve thread by thread_id."""
    res = _execute(db, "SELECT * FROM threads WHERE thread_id = ?", [thread_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def invalidate_invalid_thread_claims(db: Any) -> List[str]:
    """Reclassify empty captures and the known invalid revision-1 proof.

    Retain captured text; this repair is run by Core, its sole archive owner.
    """
    bad_reason = 'Authored prefix retained across viewport traversal, settled at source bottom, and each member verified on its canonical page.'
    repaired = []
    with db.transaction() as conn:
        conn.execute('BEGIN TRANSACTION')
        try:
            rows = conn.execute("SELECT thread_id, members, coverage FROM threads WHERE coverage_state = 'complete'").fetchall()
            for thread_id, members_raw, coverage_raw in rows:
                coverage = json.loads(coverage_raw) if isinstance(coverage_raw, str) else coverage_raw
                members = json.loads(members_raw) if isinstance(members_raw, str) else members_raw
                empty_members = not members
                bad_order = coverage.get('reason') == bad_reason and coverage.get('verification_revision', 1) == 1
                if not empty_members and not bad_order:
                    continue
                for member in members:
                    member['verification'] = 'uncertain'
                reason = 'No thread members were captured; recapture required.' if empty_members else 'Previous insertion-order traversal did not prove membership or completeness; recapture required.'
                coverage.update(source_end_observed=False, reason=reason)
                conn.execute("UPDATE threads SET coverage_state='partial', coverage=?, members=? WHERE thread_id=?", [json.dumps(coverage), json.dumps(members), thread_id])
                conn.execute('UPDATE tweets SET thread_id=NULL, is_thread_root=FALSE WHERE thread_id=?', [thread_id])
                repaired.append(thread_id)
            conn.execute('COMMIT')
        except Exception:
            conn.execute('ROLLBACK')
            raise
    return repaired


# ----------------------------------------------------------------------
# Articles
# ----------------------------------------------------------------------


def upsert_article(db: Any, data: Dict[str, Any], *, embed_if_missing: bool = True) -> Dict[str, Any]:
    """Upsert article with non-downgrade guarantee."""
    article_id = data["article_id"]
    url = (data.get("url") or "").strip() or f"https://x.com/i/article/{article_id}"
    linked_tweet_id = data.get("linked_tweet_id")
    author_id = data.get("author_id")
    title = data.get("title")
    author_handle = data.get("author_handle")
    author_name = data.get("author_name")
    raw_text = data.get("raw_text") or data.get("content_text") or data.get("text") or ""
    text = data.get("text") or data.get("content_text") or raw_text
    fb_text = title or f"Article {article_id}: {url}"
    if embed_if_missing:
        _auto_embed(data, text, fallback_text=fb_text)
    blocks = _to_json_str(data.get("blocks"), "[]")
    preview_text = data.get("preview_text")
    published_at = data.get("published_at")
    collected_at = data.get("collected_at") or datetime.now(timezone.utc)
    full_body_checked_at = data.get("full_body_checked_at")
    content_state = data.get("content_state", "complete")
    content_error = data.get("content_error")
    # Avoid DuckDB probing optional Python numeric modules for every nested scalar.
    embeddings = json.dumps(data["embeddings"]) if data.get("embeddings") is not None else None
    chunk_spans = _to_json_str(data.get("chunk_spans"), "[]")
    model_name = data.get("model_name")

    query = """
    INSERT INTO articles (
      article_id, url, linked_tweet_id, author_id, title, author_handle, author_name,
      raw_text, text, blocks, preview_text, published_at, collected_at,
      full_body_checked_at, content_state, content_error, embeddings,
      chunk_spans, model_name
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (article_id) DO UPDATE SET
      url = EXCLUDED.url,
      linked_tweet_id = COALESCE(EXCLUDED.linked_tweet_id, articles.linked_tweet_id),
      author_id = COALESCE(EXCLUDED.author_id, articles.author_id),
      title = COALESCE(EXCLUDED.title, articles.title),
      author_handle = COALESCE(EXCLUDED.author_handle, articles.author_handle),
      author_name = COALESCE(EXCLUDED.author_name, articles.author_name),
      raw_text = CASE WHEN articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN articles.raw_text ELSE EXCLUDED.raw_text END,
      text = CASE WHEN articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN articles.text ELSE EXCLUDED.text END,
      blocks = CASE WHEN articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN articles.blocks ELSE EXCLUDED.blocks END,
      preview_text = COALESCE(EXCLUDED.preview_text, articles.preview_text),
      published_at = COALESCE(EXCLUDED.published_at, articles.published_at),
      collected_at = EXCLUDED.collected_at,
      full_body_checked_at = COALESCE(EXCLUDED.full_body_checked_at, articles.full_body_checked_at),
      content_state = CASE WHEN articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN articles.content_state ELSE EXCLUDED.content_state END,
      content_error = CASE WHEN articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN articles.content_error ELSE EXCLUDED.content_error END,
      embeddings = CASE WHEN (articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM articles.text) THEN articles.embeddings ELSE EXCLUDED.embeddings END,
      chunk_spans = CASE WHEN (articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM articles.text) THEN articles.chunk_spans ELSE EXCLUDED.chunk_spans END,
      model_name = CASE WHEN (articles.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM articles.text) THEN articles.model_name ELSE EXCLUDED.model_name END;
    """
    _execute(
        db,
        query,
        [
            article_id,
            url,
            linked_tweet_id,
            author_id,
            title,
            author_handle,
            author_name,
            raw_text,
            text,
            blocks,
            preview_text,
            published_at,
            collected_at,
            full_body_checked_at,
            content_state,
            content_error,
            embeddings,
            chunk_spans,
            model_name,
        ],
    )
    return get_article(db, article_id)  # type: ignore


def get_article(db: Any, article_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve article by article_id."""
    res = _execute(db, "SELECT * FROM articles WHERE article_id = ?", [article_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_article_by_url(db: Any, url: str) -> Optional[Dict[str, Any]]:
    """Retrieve article by url."""
    res = _execute(db, "SELECT * FROM articles WHERE url = ?", [url])
    row = res.fetchone()
    return _row_to_dict(res, row)


# ----------------------------------------------------------------------
# YouTube Channels
# ----------------------------------------------------------------------


def upsert_channel(db: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """Upsert YouTube channel."""
    channel_id = data["channel_id"]
    author_id = data.get("author_id")
    handle = data.get("handle")
    name = data["name"]
    rss_url = data["rss_url"]
    enabled = bool(data.get("enabled", True))
    preferred_languages = _to_json_str(data.get("preferred_languages"), '["en"]')
    include_shorts = bool(data.get("include_shorts", True))
    include_live = bool(data.get("include_live", True))
    include_archived_live = bool(data.get("include_archived_live", True))
    status = data.get("status", "idle")
    rss_etag = data.get("rss_etag")
    rss_last_modified = data.get("rss_last_modified")
    last_attempt_at = data.get("last_attempt_at")
    last_full_success_at = data.get("last_full_success_at")
    last_checked_at = data.get("last_checked_at")
    last_error_explicit = "last_error" in data
    last_error = data.get("last_error")

    query = """
    INSERT INTO youtube_channels (
      channel_id, author_id, handle, name, rss_url, enabled,
      preferred_languages, include_shorts, include_live, include_archived_live,
      status, rss_etag, rss_last_modified, last_attempt_at, last_full_success_at,
      last_checked_at, last_error
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (channel_id) DO UPDATE SET
      author_id = COALESCE(EXCLUDED.author_id, youtube_channels.author_id),
      handle = COALESCE(EXCLUDED.handle, youtube_channels.handle),
      name = EXCLUDED.name,
      rss_url = EXCLUDED.rss_url,
      enabled = EXCLUDED.enabled,
      preferred_languages = EXCLUDED.preferred_languages,
      include_shorts = EXCLUDED.include_shorts,
      include_live = EXCLUDED.include_live,
      include_archived_live = EXCLUDED.include_archived_live,
      status = EXCLUDED.status,
      rss_etag = COALESCE(EXCLUDED.rss_etag, youtube_channels.rss_etag),
      rss_last_modified = COALESCE(EXCLUDED.rss_last_modified, youtube_channels.rss_last_modified),
      last_attempt_at = COALESCE(EXCLUDED.last_attempt_at, youtube_channels.last_attempt_at),
      last_full_success_at = COALESCE(EXCLUDED.last_full_success_at, youtube_channels.last_full_success_at),
      last_checked_at = COALESCE(EXCLUDED.last_checked_at, youtube_channels.last_checked_at),
      last_error = CASE WHEN ? THEN EXCLUDED.last_error ELSE COALESCE(EXCLUDED.last_error, youtube_channels.last_error) END;
    """
    _execute(
        db,
        query,
        [
            channel_id,
            author_id,
            handle,
            name,
            rss_url,
            enabled,
            preferred_languages,
            include_shorts,
            include_live,
            include_archived_live,
            status,
            rss_etag,
            rss_last_modified,
            last_attempt_at,
            last_full_success_at,
            last_checked_at,
            last_error,
            last_error_explicit,
        ],
    )
    return get_channel(db, channel_id)  # type: ignore


def get_channel(db: Any, channel_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve channel by channel_id."""
    res = _execute(db, "SELECT * FROM youtube_channels WHERE channel_id = ?", [channel_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def list_channels(db: Any, enabled_only: bool = False) -> List[Dict[str, Any]]:
    """List YouTube channels ordered by name."""
    if enabled_only:
        res = _execute(db, "SELECT * FROM youtube_channels WHERE enabled = TRUE ORDER BY name ASC")
    else:
        res = _execute(db, "SELECT * FROM youtube_channels ORDER BY name ASC")
    cols = [col[0] for col in res.description]
    rows = res.fetchall()
    return [_row_to_dict(cols, r) for r in rows if r is not None]  # type: ignore


# ----------------------------------------------------------------------
# Videos
# ----------------------------------------------------------------------


def upsert_video(db: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """Upsert video record."""
    video_id = data["video_id"]
    channel_id = data["channel_id"]
    url = data["url"]
    title = data["title"]
    description = data.get("description")
    duration_ms = data.get("duration_ms")
    published_at = data.get("published_at")
    discovered_at = data.get("discovered_at") or datetime.now(timezone.utc)
    transcript_status = data.get("transcript_status", "pending")
    transcript_error = data.get("transcript_error")
    last_attempt_at = data.get("last_attempt_at")
    last_complete_at = data.get("last_complete_at")

    query = """
    INSERT INTO videos (
      video_id, channel_id, url, title, description, duration_ms,
      published_at, discovered_at, transcript_status, transcript_error,
      last_attempt_at, last_complete_at, content_kind
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (video_id) DO UPDATE SET
      channel_id = EXCLUDED.channel_id,
      url = EXCLUDED.url,
      title = EXCLUDED.title,
      description = COALESCE(EXCLUDED.description, videos.description),
      content_kind = COALESCE(EXCLUDED.content_kind, videos.content_kind),
      duration_ms = COALESCE(EXCLUDED.duration_ms, videos.duration_ms),
      published_at = COALESCE(EXCLUDED.published_at, videos.published_at),
      transcript_status = CASE WHEN videos.transcript_status IN ('complete','no_matching_language') AND EXCLUDED.transcript_status != 'complete' THEN videos.transcript_status ELSE EXCLUDED.transcript_status END,
      transcript_error = CASE WHEN videos.transcript_status IN ('complete','no_matching_language') AND EXCLUDED.transcript_status != 'complete' THEN videos.transcript_error WHEN videos.transcript_status = 'pending' AND EXCLUDED.transcript_status = 'pending' THEN COALESCE(EXCLUDED.transcript_error, videos.transcript_error) ELSE EXCLUDED.transcript_error END,
      last_attempt_at = COALESCE(EXCLUDED.last_attempt_at, videos.last_attempt_at),
      last_complete_at = COALESCE(EXCLUDED.last_complete_at, videos.last_complete_at);
    """
    _execute(
        db,
        query,
        [
            video_id,
            channel_id,
            url,
            title,
            description,
            duration_ms,
            published_at,
            discovered_at,
            transcript_status,
            transcript_error,
            last_attempt_at,
            last_complete_at,
            data.get("content_kind"),
        ],
    )
    return get_video(db, video_id)  # type: ignore


def get_video(db: Any, video_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve video by video_id."""
    res = _execute(db, "SELECT * FROM videos WHERE video_id = ?", [video_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_video_by_url(db: Any, url: str) -> Optional[Dict[str, Any]]:
    """Retrieve video by url."""
    res = _execute(db, "SELECT * FROM videos WHERE url = ?", [url])
    row = res.fetchone()
    return _row_to_dict(res, row)


# ----------------------------------------------------------------------
# Transcripts
# ----------------------------------------------------------------------


def upsert_transcript(
    db: Any, data: Dict[str, Any], *, return_stored: bool = True, embed_if_missing: bool = True,
) -> Optional[Dict[str, Any]]:
    """Upsert transcript with composite key (video_id, language, is_generated).

    Computes content_sha256 = hashlib.sha256(text.encode('utf-8')).hexdigest().
    Enforces non-downgrade rule: complete state/text cannot be overwritten by partial/unavailable/failed.
    """
    video_id = data["video_id"]
    language = data.get("language", "en")
    is_generated = bool(data.get("is_generated", False))
    text = data.get("text", "")

    # Always compute or verify content_sha256 from text
    content_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

    cues_val = data.get("cues")
    if isinstance(cues_val, str):
        try:
            cues_val = json.loads(cues_val)
        except Exception:
            cues_val = None
    if embed_if_missing:
        _auto_embed(data, text, cues=cues_val, fallback_text=f"Transcript for video {video_id} ({language})")

    cues = _to_json_str(data.get("cues"), "[]")
    raw_cues = _to_json_str(data.get("raw_cues"), "[]")
    fetched_at = data.get("fetched_at") or datetime.now(timezone.utc)
    source_cue_count = data.get("source_cue_count", 0)
    last_cue_end_ms = data.get("last_cue_end_ms", 0)
    content_state = data.get("content_state", "complete")
    completion_error = data.get("completion_error")
    # Match tweet/article binding: DuckDB casts JSON to the typed vector column.
    embeddings = json.dumps(data["embeddings"]) if data.get("embeddings") is not None else None
    chunk_spans = _to_json_str(data.get("chunk_spans"), "[]")
    model_name = data.get("model_name")

    query = """
    INSERT INTO transcripts (
      video_id, language, is_generated, content_sha256, text, cues,
      raw_cues, fetched_at, source_cue_count, last_cue_end_ms,
      content_state, completion_error, embeddings, chunk_spans, model_name
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (video_id, language, is_generated) DO UPDATE SET
      content_sha256 = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.content_sha256 ELSE EXCLUDED.content_sha256 END,
      text = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.text ELSE EXCLUDED.text END,
      cues = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.cues ELSE EXCLUDED.cues END,
      raw_cues = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.raw_cues ELSE EXCLUDED.raw_cues END,
      fetched_at = EXCLUDED.fetched_at,
      source_cue_count = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.source_cue_count ELSE COALESCE(EXCLUDED.source_cue_count, transcripts.source_cue_count) END,
      last_cue_end_ms = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.last_cue_end_ms ELSE COALESCE(EXCLUDED.last_cue_end_ms, transcripts.last_cue_end_ms) END,
      content_state = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.content_state ELSE EXCLUDED.content_state END,
      completion_error = CASE WHEN transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete' THEN transcripts.completion_error ELSE EXCLUDED.completion_error END,
      embeddings = CASE WHEN (transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM transcripts.text AND EXCLUDED.cues = transcripts.cues) THEN transcripts.embeddings ELSE EXCLUDED.embeddings END,
      chunk_spans = CASE WHEN (transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM transcripts.text AND EXCLUDED.cues = transcripts.cues) THEN transcripts.chunk_spans ELSE EXCLUDED.chunk_spans END,
      model_name = CASE WHEN (transcripts.content_state = 'complete' AND EXCLUDED.content_state != 'complete') OR (COALESCE(array_length(EXCLUDED.embeddings), 0) = 0 AND EXCLUDED.text IS NOT DISTINCT FROM transcripts.text AND EXCLUDED.cues = transcripts.cues) THEN transcripts.model_name ELSE EXCLUDED.model_name END;
    """
    _execute(
        db,
        query,
        [
            video_id,
            language,
            is_generated,
            content_sha256,
            text,
            cues,
            raw_cues,
            fetched_at,
            source_cue_count,
            last_cue_end_ms,
            content_state,
            completion_error,
            embeddings,
            chunk_spans,
            model_name,
        ],
    )
    return get_transcript(db, video_id, language, is_generated) if return_stored else None


def get_transcript(
    db: Any, video_id: str, language: str = "en", is_generated: bool = False,
    *, include_embeddings: bool = True,
) -> Optional[Dict[str, Any]]:
    """Retrieve transcript by composite natural key (video_id, language, is_generated)."""
    projection = '*' if include_embeddings else '* EXCLUDE (embeddings, chunk_spans)'
    res = _execute(
        db,
        f"SELECT {projection} FROM transcripts WHERE video_id = ? AND language = ? AND is_generated = ?",
        [video_id, language, is_generated],
    )
    row = res.fetchone()
    return _row_to_dict(res, row)


# ----------------------------------------------------------------------
# Runs and Errors
# ----------------------------------------------------------------------


def create_run(
    db: Any,
    run_id: str,
    source: str,
    trigger: str = "scheduled",
    relevant_date: Optional[Union[str, date]] = None,
    status: str = "running",
    started_at: Optional[datetime] = None,
    finished_at: Optional[datetime] = None,
    coverage: Optional[Dict[str, Any]] = None,
    errors: Optional[List[Dict[str, Any]]] = None,
    counts: Optional[Dict[str, Any]] = None,
    stop_reason: Optional[str] = None,
    retry_after: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Create a new run record."""
    started = started_at or datetime.now(timezone.utc)
    coverage_str = _to_json_str(coverage, "{}")
    errors_str = _to_json_str(errors, "[]")
    counts_str = _to_json_str(counts, "{}")

    query = """
    INSERT INTO runs (
      run_id, source, trigger, relevant_date, status, started_at,
      finished_at, coverage, errors, counts, stop_reason, retry_after
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (run_id) DO UPDATE SET
      source = EXCLUDED.source,
      trigger = EXCLUDED.trigger,
      relevant_date = COALESCE(EXCLUDED.relevant_date, runs.relevant_date),
      status = EXCLUDED.status,
      finished_at = COALESCE(EXCLUDED.finished_at, runs.finished_at),
      coverage = EXCLUDED.coverage,
      errors = EXCLUDED.errors,
      counts = EXCLUDED.counts,
      stop_reason = COALESCE(EXCLUDED.stop_reason, runs.stop_reason),
      retry_after = COALESCE(EXCLUDED.retry_after, runs.retry_after);
    """
    _execute(
        db,
        query,
        [
            run_id,
            source,
            trigger,
            relevant_date,
            status,
            started,
            finished_at,
            coverage_str,
            errors_str,
            counts_str,
            stop_reason,
            retry_after,
        ],
    )
    return get_run(db, run_id)  # type: ignore


def update_run_status(
    db: Any,
    run_id: str,
    status: str,
    finished_at: Optional[datetime] = None,
    stop_reason: Optional[str] = None,
    retry_after: Optional[datetime] = None,
    coverage: Optional[Dict[str, Any]] = None,
    counts: Optional[Dict[str, Any]] = None,
) -> None:
    """Update status, completion time, and metrics of an existing run."""
    clauses = ["status = ?"]
    params: List[Any] = [status]

    if finished_at is not None:
        clauses.append("finished_at = ?")
        params.append(finished_at)
    if stop_reason is not None:
        clauses.append("stop_reason = ?")
        params.append(stop_reason)
    if retry_after is not None:
        clauses.append("retry_after = ?")
        params.append(retry_after)
    if coverage is not None:
        clauses.append("coverage = ?")
        params.append(_to_json_str(coverage, "{}"))
    if counts is not None:
        clauses.append("counts = ?")
        params.append(_to_json_str(counts, "{}"))

    params.append(run_id)
    sql = f"UPDATE runs SET {', '.join(clauses)} WHERE run_id = ?"
    _execute(db, sql, params)


def record_x_network_state(db: Any, run_id: str, waiting: bool, now: datetime) -> str:
    """Retain server-timed offline intervals without changing run status/counters."""
    with db.transaction():
        run = get_run(db, run_id)
        if not run:
            return "not_found"
        if run.get("source") != "x" or run.get("status") != "running":
            return "not_active"
        coverage = dict(run.get("coverage") or {})
        network = dict(coverage.get("network_wait") or {})
        paused_ms = network.get("paused_ms", 0)
        if network.get("waiting") and not waiting:
            since = datetime.fromisoformat(network["since"])
            paused_ms += max(0, (now - since).total_seconds() * 1000)
        since = network.get("since") if network.get("waiting") and waiting else now.isoformat()
        coverage["network_wait"] = {"waiting": waiting, "since": since,
                                    "last_seen": now.isoformat(), "paused_ms": paused_ms}
        update_run_status(db, run_id, "running", coverage=coverage)
    return "recorded"


def _merge_run_error(errors: List[Dict[str, Any]], error: Dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    normalized = {
        **error, "source": error.get("source", "core"), "code": error.get("code", "INTERNAL_ERROR"),
        "message": error.get("message", "An unexpected error occurred"),
        "action": error.get("action", "Check logs and retry"),
        "technical_context": error.get("technical_context", ""),
        "retryable": bool(error.get("retryable", False)), "resolved": bool(error.get("resolved", False)),
        "first_seen_at": error.get("first_seen_at") or error.get("timestamp") or now,
        "last_seen_at": error.get("last_seen_at") or error.get("timestamp") or now,
        "occurrences": max(1, int(error.get("occurrences", 1) or 1)),
    }
    identity = ("source", "code", "message", "item_id", "item_key", "item_kind", "stage")
    for previous in errors:
        if not previous.get("resolved") and all(previous.get(key) == normalized.get(key) for key in identity):
            first = previous.get("first_seen_at") or normalized["first_seen_at"]
            occurrences = max(1, int(previous.get("occurrences", 1) or 1)) + max(1, int(normalized.get("occurrences", 1) or 1))
            previous.update(normalized)
            previous["first_seen_at"] = first
            previous["occurrences"] = occurrences
            return
    errors.append(normalized)


SYSTEM_ERROR_PREFIX = "system:"


def system_run_id(facet: str) -> str:
    """Stable runs-table bucket id for one facet's universal error ledger."""
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(facet)).strip("_") or "core"
    return f"{SYSTEM_ERROR_PREFIX}{safe}"


def record_error(db: Any, error_obj: Dict[str, Any], facet: Optional[str] = None) -> str:
    """Record a facet error in the universal ``runs.errors`` ledger.

    A single sentinel run per facet (``system:<facet>``) holds errors that have
    no real run to attach to — LLM, scheduler, storage, MCP, UI, Core fallback.
    Reusing the existing store means ``list_errors``/``/v1/errors`` see every
    error with no endpoint or schema change, and ``_merge_run_error`` supplies
    the same 7-field dedup, first/last_seen and resolved state as run errors.

    Every caller must pass a distinct ``facet`` (or a ``system:<facet>`` source)
    so a new subsystem never silently lands in another facet's bucket. The
    original code/message/action/context/retryable fields are preserved; only
    ``source`` is namespaced and ``facet`` is added. Nothing is deleted or
    relabelled. Returns the sentinel run_id so callers can verify the write.
    """
    raw_source = str(error_obj.get("source") or "")
    if raw_source.startswith(SYSTEM_ERROR_PREFIX):
        resolved_facet = raw_source.split(":", 1)[1] or "core"
    else:
        resolved_facet = str(facet or raw_source or "core")
    run_id = system_run_id(resolved_facet)
    normalized = dict(error_obj)
    normalized["source"] = f"{SYSTEM_ERROR_PREFIX}{resolved_facet}"
    normalized["facet"] = resolved_facet

    with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
        # A plain INSERT ... DO NOTHING keeps prior errors intact on re-entry.
        _execute(
            conn,
            "INSERT INTO runs (run_id, source, trigger, status, started_at, finished_at, "
            "coverage, errors, counts, stop_reason, retry_after) "
            "VALUES (?, 'all', 'manual', 'failed', ?, NULL, '{}', '[]', '{}', NULL, NULL) "
            "ON CONFLICT (run_id) DO NOTHING",
            [run_id, datetime.now(timezone.utc)],
        )
        append_run_error(conn, run_id, normalized)
    return run_id


def append_run_error(db: Any, run_id: str, error_obj: Dict[str, Any]) -> None:
    """Append a structured error object to the runs.errors JSON array."""
    with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
        db = conn
        row = _fetchone(db, "SELECT errors FROM runs WHERE run_id = ?", [run_id])
        if row is None:
            raise ValueError(f"Run '{run_id}' not found.")

        raw_errors = row[0]
        if raw_errors:
            if isinstance(raw_errors, str):
                try:
                    cur_errors = json.loads(raw_errors)
                except Exception:
                    cur_errors = []
            elif isinstance(raw_errors, list):
                cur_errors = list(raw_errors)
            else:
                cur_errors = []
        else:
            cur_errors = []

        _merge_run_error(cur_errors, error_obj)
        _execute(db, "UPDATE runs SET errors = ? WHERE run_id = ?", [json.dumps(cur_errors), run_id])


def finish_manual_run(
    db: Any,
    run_id: str,
    status: str,
    finished_at: datetime,
    counts: Dict[str, Any],
    stop_reason: Optional[str] = None,
    error: Optional[Dict[str, Any]] = None,
) -> tuple[str, Optional[Dict[str, Any]]]:
    """Atomically finish a manual or scheduled X run, including optional error data."""
    with db.transaction() as conn:
        conn.execute("BEGIN TRANSACTION")
        try:
            run = get_run(db, run_id)
            unresolved = [entry for entry in (run or {}).get('errors', []) if not entry.get('resolved', False)]
            if status == 'success' and unresolved:
                status = 'partial'
                stop_reason = stop_reason or unresolved[0].get('message') or 'Unresolved run errors require review.'
            if not run:
                outcome = ("not_found", None)
            elif run.get("status") in ("success", "partial", "failed"):
                outcome = ("idempotent", run) if run.get("status") == status else ("conflict", run)
            elif run.get("source") != "x" or run.get("trigger") not in ("manual", "scheduled"):
                outcome = ("not_allowed", run)
            elif run.get("status") != "running":
                outcome = ("not_active", run)
            else:
                # Collector acknowledgments include updates/replays; committed counters
                # are authoritative for the distinction between new and updated rows.
                counts = {**counts, **(run.get("counts") or {})}
                for key in ("saved", "updated", "records_processed"):
                    counts[key] = (run.get("counts") or {}).get(key, 0)
                updated_row = conn.execute(
                    """
                    UPDATE runs
                    SET status = ?, finished_at = ?, stop_reason = ?, counts = ?
                    WHERE run_id = ? AND source = 'x' AND trigger IN ('manual', 'scheduled') AND status = 'running'
                    RETURNING run_id
                    """,
                    [status, finished_at, stop_reason, _to_json_str(counts, "{}"), run_id],
                ).fetchone()
                if updated_row is None:
                    current = get_run(db, run_id)
                    outcome = ("conflict", current)
                else:
                    if error is not None:
                        error_row = conn.execute(
                            "SELECT errors FROM runs WHERE run_id = ?", [run_id]
                        ).fetchone()
                        raw_errors = error_row[0] if error_row else None
                        if isinstance(raw_errors, str):
                            try:
                                current_errors = json.loads(raw_errors)
                            except Exception:
                                current_errors = []
                        elif isinstance(raw_errors, list):
                            current_errors = list(raw_errors)
                        else:
                            current_errors = []
                        _merge_run_error(current_errors, error)
                        conn.execute(
                            "UPDATE runs SET errors = ? WHERE run_id = ?",
                            [json.dumps(current_errors), run_id],
                        )
                    outcome = ("finished", None)

            conn.execute("COMMIT" if outcome[0] == "finished" else "ROLLBACK")
            if outcome[0] == "finished":
                outcome = ("finished", get_run(db, run_id))
            return outcome
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise


def cancel_active_run(
    db: Any, run_id: str, finished_at: datetime
) -> Optional[Dict[str, Any]]:
    """Mark an active run interrupted without overwriting a concurrent terminal state."""
    with db.transaction() as conn:
        updated = conn.execute(
            """
            UPDATE runs
            SET status = 'interrupted', finished_at = ?, stop_reason = 'user_cancelled'
            WHERE run_id = ? AND status IN ('running', 'paused')
            RETURNING run_id
            """,
            [finished_at, run_id],
        ).fetchone()
        if updated is None:
            return get_run(db, run_id)
        return get_run(db, run_id)


def finish_manual_youtube_run(
    db: Any,
    run_id: str,
    status: str,
    finished_at: datetime,
    counts: Dict[str, Any],
    error: Optional[Dict[str, Any]] = None,
) -> tuple[str, Optional[Dict[str, Any]]]:
    """Finish a manual YouTube pipeline run without overwriting cancellation."""
    if status not in ("success", "partial", "failed"):
        raise ValueError(f"Unsupported YouTube run status: {status}")

    with db.transaction() as conn:
        conn.execute("BEGIN TRANSACTION")
        try:
            updated = conn.execute(
                """
                UPDATE runs
                SET status = ?, finished_at = ?, counts = ?
                WHERE run_id = ? AND source = 'youtube' AND trigger = 'manual' AND status = 'running'
                RETURNING run_id
                """,
                [status, finished_at, _to_json_str(counts, "{}"), run_id],
            ).fetchone()
            if updated is None:
                run = get_run(db, run_id)
                outcome = ("not_active", run)
            else:
                if error is not None:
                    row = conn.execute("SELECT errors FROM runs WHERE run_id = ?", [run_id]).fetchone()
                    raw_errors = row[0] if row else None
                    current_errors = json.loads(raw_errors) if isinstance(raw_errors, str) else list(raw_errors or [])
                    _merge_run_error(current_errors, error)
                    conn.execute("UPDATE runs SET errors = ? WHERE run_id = ?", [json.dumps(current_errors), run_id])
                conn.execute("COMMIT")
                outcome = ("finished", get_run(db, run_id))
            if outcome[0] != "finished":
                conn.execute("ROLLBACK")
            return outcome
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise


def update_manual_youtube_progress(db: Any, run_id: str, counts: Dict[str, Any]) -> bool:
    """Persist known manual YouTube progress only while its run remains active."""
    with db.transaction() as conn:
        updated = conn.execute(
            """
            UPDATE runs SET counts = ?
            WHERE run_id = ? AND source = 'youtube' AND status = 'running'
            RETURNING run_id
            """,
            [_to_json_str(counts, "{}"), run_id],
        ).fetchone()
    return updated is not None


def get_run(db: Any, run_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve run record by run_id."""
    res = _execute(db, "SELECT * FROM runs WHERE run_id = ?", [run_id])
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_active_run(db: Any, source: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve currently active (running or paused) run, optionally filtered by source ('x', 'youtube', 'all').

    If source is 'x' or 'youtube', a run with source='all' also matches.
    """
    if source in ("x", "youtube"):
        query = "SELECT * FROM runs WHERE (status = 'running' OR (status = 'paused' AND json_exists(coverage, '$.collector_pause'))) AND source IN (?, 'all') ORDER BY started_at DESC LIMIT 1"
        res = _execute(db, query, [source])
    elif source == "all":
        query = "SELECT * FROM runs WHERE (status = 'running' OR (status = 'paused' AND json_exists(coverage, '$.collector_pause'))) ORDER BY started_at DESC LIMIT 1"
        res = _execute(db, query)
    elif source is not None:
        query = "SELECT * FROM runs WHERE (status = 'running' OR (status = 'paused' AND json_exists(coverage, '$.collector_pause'))) AND source = ? ORDER BY started_at DESC LIMIT 1"
        res = _execute(db, query, [source])
    else:
        query = "SELECT * FROM runs WHERE (status = 'running' OR (status = 'paused' AND json_exists(coverage, '$.collector_pause'))) ORDER BY started_at DESC LIMIT 1"
        res = _execute(db, query)
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_last_completed_run(db: Any, source: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve last completed run, optionally filtered by source."""
    if source in ("x", "youtube"):
        query = "SELECT * FROM runs WHERE status = 'success' AND source IN (?, 'all') ORDER BY finished_at DESC, started_at DESC LIMIT 1"
        res = _execute(db, query, [source])
    elif source is not None:
        query = "SELECT * FROM runs WHERE status = 'success' AND source = ? ORDER BY finished_at DESC, started_at DESC LIMIT 1"
        res = _execute(db, query, [source])
    else:
        query = "SELECT * FROM runs WHERE status = 'success' ORDER BY finished_at DESC, started_at DESC LIMIT 1"
        res = _execute(db, query)
    row = res.fetchone()
    return _row_to_dict(res, row)


def get_active_runs(db: Any) -> List[Dict[str, Any]]:
    res = _execute(db, "SELECT * FROM runs WHERE (status = 'running' OR (status = 'paused' AND json_exists(coverage, '$.collector_pause'))) ORDER BY started_at DESC")
    return [_row_to_dict(res, row) for row in res.fetchall()]


def get_latest_run(db: Any, source: str) -> Optional[Dict[str, Any]]:
    res = _execute(
        db,
        "SELECT * FROM runs WHERE source IN (?, 'all') AND run_id NOT LIKE ? ORDER BY started_at DESC LIMIT 1",
        [source, f"{SYSTEM_ERROR_PREFIX}%"],
    )
    return _row_to_dict(res, res.fetchone())


def get_saved_source_count(db: Any) -> int:
    """Count the canonical sources available in an unfiltered Library listing."""
    return _execute(db, """
        SELECT COUNT(*) FROM (
            SELECT 'tweet' AS family, tweet_id AS source_id FROM tweets
            UNION
            SELECT 'tweet', thread_id FROM threads
            UNION
            SELECT 'article', article_id FROM articles
            UNION
            SELECT 'youtube', t.video_id FROM transcripts t
            JOIN videos v ON v.video_id = t.video_id
            JOIN youtube_channels y ON y.channel_id = v.channel_id
        ) sources
    """).fetchone()[0]


def get_table_counts(db: Any) -> Dict[str, int]:
    """Get row counts for main content tables."""
    counts = {}
    for tbl in ("tweets", "threads", "articles", "transcripts", "videos", "youtube_channels"):
        counts[tbl] = _execute(db, f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    return counts


def resolve_matching_errors(
    db: Any,
    run_id: Optional[str] = None,
    item_url: Optional[str] = None,
    item_id: Optional[str] = None,
    source: Optional[str] = None,
    error_code: Optional[str] = None,
    item_kind: Optional[str] = None,
    exclude_error_code: Optional[str] = None,
) -> int:
    """Resolve error entries in runs.errors that match a successfully committed item.

    Matches by item_url or item_id (or source if neither provided).
    Sets 'resolved' = True and 'resolved_at' = ISO timestamp.
    Returns the count of resolved error objects.
    """
    with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
        db = conn
        if not item_url and not item_id and not source and not run_id:
            return 0

        now_iso = datetime.now(timezone.utc).isoformat()
        if run_id:
            rows = _fetchall(db, "SELECT run_id, errors FROM runs WHERE run_id = ?", [run_id])
        else:
            rows = _fetchall(db, "SELECT run_id, errors FROM runs WHERE errors IS NOT NULL ORDER BY started_at DESC")

        resolved_count = 0
        for r_id, raw_errors in rows:
            # Sentinel runs hold system/facet errors, not item-recovery errors.
            # A source-only resolve must never mass-resolve them (D-104).
            if str(r_id).startswith(SYSTEM_ERROR_PREFIX):
                continue
            if not raw_errors:
                continue
            try:
                err_list = json.loads(raw_errors) if isinstance(raw_errors, str) else list(raw_errors)
            except Exception:
                continue

            modified = False
            for err in err_list:
                if not isinstance(err, dict):
                    continue
                if err.get("system_error") or str(err.get("source", "")).startswith(SYSTEM_ERROR_PREFIX):
                    continue
                if err.get("resolved", False):
                    continue
                if error_code and err.get('code') != error_code:
                    continue
                if exclude_error_code and err.get('code') == exclude_error_code:
                    continue
                if item_kind and err.get('item_kind') and err['item_kind'] != item_kind:
                    continue

                match = False
                if item_url and err.get("item_url") == item_url:
                    match = True
                elif item_id and (
                    err.get("item_id") == item_id
                    or err.get("item_key") == item_id
                    or err.get("tweet_id") == item_id
                    or err.get("article_id") == item_id
                ):
                    match = True
                elif source and not item_url and not item_id and err.get("source") == source:
                    match = True

                if match:
                    err["resolved"] = True
                    err["resolved_at"] = now_iso
                    modified = True
                    resolved_count += 1

            if modified:
                _execute(db, "UPDATE runs SET errors = ? WHERE run_id = ?", [json.dumps(err_list), r_id])

        return resolved_count


def resolve_system_errors(
    db: Any,
    facet: str,
    codes: Optional[List[str]] = None,
    item_ids: Optional[List[str]] = None,
) -> int:
    """Resolve unresolved errors in one system sentinel run (system:<facet>).

    Narrow by design: only the named sentinel run is touched, never real run
    errors, and never other facets. This avoids the mass-resolve risk that
    D-104 guards against in resolve_matching_errors. Returns resolved count.
    """
    run_id = system_run_id(facet)
    now_iso = datetime.now(timezone.utc).isoformat()
    with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
        row = _fetchone(conn, "SELECT errors FROM runs WHERE run_id = ?", [run_id])
        if not row or not row[0]:
            return 0
        raw_errors = row[0]
        try:
            err_list = json.loads(raw_errors) if isinstance(raw_errors, str) else list(raw_errors)
        except Exception:
            return 0
        modified = False
        resolved_count = 0
        wanted_items = {str(x) for x in item_ids} if item_ids is not None else None
        for err in err_list:
            if not isinstance(err, dict):
                continue
            if err.get("resolved", False):
                continue
            if str(err.get("source", "")).startswith(SYSTEM_ERROR_PREFIX) is False and not err.get("system_error"):
                continue
            if codes and err.get("code") not in codes:
                continue
            if wanted_items is not None and str(err.get("item_id") or "") not in wanted_items:
                continue
            err["resolved"] = True
            err["resolved_at"] = now_iso
            modified = True
            resolved_count += 1
        if modified:
            _execute(conn, "UPDATE runs SET errors = ? WHERE run_id = ?", [json.dumps(err_list), run_id])
        return resolved_count


def resolve_completed_youtube_run_errors(db: Any) -> int:
    """Resolve historical YOUTUBE_SYNC_ERRORS run summaries whose item errors have all cleared."""
    with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
        db = conn
        now_iso = datetime.now(timezone.utc).isoformat()
        rows = _fetchall(
            db,
            "SELECT run_id, errors FROM runs WHERE source = 'youtube' AND errors IS NOT NULL "
            "AND NOT starts_with(run_id, ?)",
            [SYSTEM_ERROR_PREFIX],
        )
        resolved_count = 0
        for r_id, raw_errors in rows:
            if not raw_errors:
                continue
            try:
                err_list = json.loads(raw_errors) if isinstance(raw_errors, str) else list(raw_errors)
            except Exception:
                continue
            non_summary_unresolved = any(
                isinstance(e, dict)
                and not e.get("resolved", False)
                and e.get("code") != "YOUTUBE_SYNC_ERRORS"
                for e in err_list
            )
            if non_summary_unresolved:
                continue
            modified = False
            for err in err_list:
                if (
                    isinstance(err, dict)
                    and not err.get("resolved", False)
                    and err.get("code") == "YOUTUBE_SYNC_ERRORS"
                ):
                    err["resolved"] = True
                    err["resolved_at"] = now_iso
                    modified = True
                    resolved_count += 1
            if modified:
                _execute(db, "UPDATE runs SET errors = ? WHERE run_id = ?", [json.dumps(err_list), r_id])
        return resolved_count


def resolve_committed_delivery(db: Any, run_id: str, batch_key: str) -> None:
    """Resolve delivery failures once distinct replay receipts cover the queued records.

    Called under the batch transaction. Preserve the historical partial outcome
    and queued-at-finish count; unrelated capture/indexing failures stay unresolved.
    """
    run = get_run(db, run_id) or {}
    queued = int((run.get('counts') or {}).get('queued_at_finish') or 0)
    coverage = dict(run.get('coverage') or {})
    receipts = coverage.get('x_batch_receipts') or {}
    if not queued or run.get('status') not in ('partial', 'failed') or batch_key not in receipts:
        return
    keys = set(coverage.get('delivery_replayed_receipts') or [])
    keys.add(batch_key)
    coverage['delivery_replayed_receipts'] = sorted(keys)
    errors = run.get('errors') or []
    if sum(int(receipts[key].get('accepted') or 0) for key in keys if key in receipts) >= queued:
        delivery_codes = ('DB_COMMIT_FAILED', 'X_BATCH_QUEUED', 'X_BATCH_REJECTED')
        delivery_messages = {error.get('message') for error in errors
                             if error.get('code') in delivery_codes and error.get('message')}
        for error in errors:
            if error.get('code') in delivery_codes or (
                error.get('code') == 'MANUAL_RUN_FAILED' and (
                    error.get('message') in delivery_messages or
                    error.get('message', '').startswith('X records retained for retry;')
                )
            ):
                error['resolved'] = True
                error['resolved_at'] = datetime.now(timezone.utc).isoformat()
    _execute(db, 'UPDATE runs SET coverage = ?, errors = ? WHERE run_id = ?',
             [json.dumps(coverage), json.dumps(errors), run_id])


def list_errors(db: Any, run_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """List error objects. If run_id is provided, returns errors from that run.

    Otherwise returns all errors from all runs with run_id attached.
    """
    if run_id is not None:
        run = get_run(db, run_id)
        if not run:
            return []
        errs = run.get("errors", [])
        return errs if isinstance(errs, list) else []

    rows = _fetchall(db, "SELECT run_id, errors FROM runs ORDER BY started_at DESC")
    all_errors = []
    for r in rows:
        r_id, err_data = r[0], r[1]
        if err_data:
            err_list = json.loads(err_data) if isinstance(err_data, str) else list(err_data)
            for err in err_list:
                if isinstance(err, dict):
                    err_copy = dict(err)
                    err_copy.setdefault("run_id", r_id)
                    source = str(err_copy.get("source") or "")
                    if str(r_id).startswith(SYSTEM_ERROR_PREFIX) or source.startswith(SYSTEM_ERROR_PREFIX):
                        # Universal ledger: tag the facet so the single errors
                        # screen can filter any present or future subsystem.
                        err_copy.setdefault("system_error", True)
                        err_copy.setdefault(
                            "facet",
                            source.split(":", 1)[1] if source.startswith(SYSTEM_ERROR_PREFIX)
                            else str(r_id).split(":", 1)[1],
                        )
                    all_errors.append(err_copy)
                else:
                    all_errors.append({"run_id": r_id, "error": err})
    return all_errors
def verify_setup_storage(db):
    """Prove owner-side write/read without leaving a synthetic archive row."""
    import uuid
    key = "setup_" + uuid.uuid4().hex
    with db.transaction() as conn:
        conn.execute("BEGIN TRANSACTION")
        try:
            conn.execute("INSERT INTO authors (author_id, platform) VALUES (?, 'x')", [key])
            if conn.execute("SELECT author_id FROM authors WHERE author_id = ?", [key]).fetchone() != (key,):
                raise RuntimeError("Setup database read did not match the test write.")
        finally:
            conn.execute("ROLLBACK")
        if conn.execute("SELECT author_id FROM authors WHERE author_id = ?", [key]).fetchone():
            raise RuntimeError("Setup test row was not rolled back.")
    return {"database_write_read": True, "test_row_removed": True}

