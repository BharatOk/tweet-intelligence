"""In-memory chunk-level index over the archive's stored embeddings.

Why: the legacy search path rescans and deserializes every stored vector on
each query and returns one best chunk per parent. Agents need chunk-level
passages, fast (milliseconds), so this module keeps every stored chunk vector
and its text in RAM as float32 and refreshes incrementally.

Read-only: it never writes to DuckDB and never changes stored data. Core
remains the sole database owner; this runs inside Core's process.
Memory: vectors are stored as float16 (~0.75 KB per chunk; the mat-vec casts
to float32 on the fly in NumPy, scores stay within ~1e-3 of the float32
reference — pinned by tests) plus chunk text and interned token sets.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import sys
import threading
import time
import weakref
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import duckdb
import numpy as np

logger = logging.getLogger("tweet_intelligence.vector_index")

DIM = 384
_WORD = re.compile(r"\w+", re.UNICODE)
FULL_REBUILD_SECONDS = 1800  # also repairs in-place embedding backfills
TRANSCRIPT_RANGE_ROWS = 64  # rowid window: a whole table of vectors cannot fit the pool


def tokenize(text: str) -> List[str]:
    return [w for w in _WORD.findall((text or "").lower()) if len(w) >= 2]


def _interned_tokens(text: str) -> frozenset:
    """Token set with strings interned process-wide.

    Every chunk otherwise allocates its own copies of the same words; interning
    makes each distinct token one shared object, cutting the per-chunk string
    duplication across ~90k chunks. Membership semantics are unchanged.
    """
    return frozenset(map(sys.intern, tokenize(text)))


def to_ts(value: Any) -> float:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.timestamp()
    return float("nan")


def _json(value: Any, fallback: Any) -> Any:
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return fallback
    return value if value is not None else fallback


def _to_bytes(value: Any) -> Optional[int]:
    """Read pragma_database_size()'s formatted sizes ('66.2 MiB') as bytes."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    parts = str(value).split()
    try:
        number = float(parts[0])
    except (IndexError, ValueError):
        return None
    unit = parts[1].lower() if len(parts) > 1 else "b"
    scale = {"b": 1, "kib": 1024, "mib": 1024 ** 2, "gib": 1024 ** 3,
             "kb": 1000, "mb": 1000 ** 2, "gb": 1000 ** 3}.get(unit)
    return int(number * scale) if scale else None


class Chunk:
    __slots__ = ("source", "idx", "kind", "text", "tokens", "author_id", "author", "url",
                 "title", "date", "state", "start_ms", "end_ms", "thread", "parent", "ai", "box")

    @property
    def ref(self) -> str:
        if self.ai:
            return self.parent
        if self.kind == "youtube":
            return f"{self.source}#{self.idx}@{self.start_ms}" if self.start_ms >= 0 else f"{self.source}#{self.idx}"
        digest = hashlib.sha1((self.text or "").encode("utf-8", errors="replace")).hexdigest()[:8]
        return f"{self.source}#{self.idx}@{digest}"


class IndexUnavailable(RuntimeError):
    """The chunk index cannot be built yet and there is no earlier snapshot to serve.

    Raised instead of returning an empty snapshot: an empty snapshot is
    indistinguishable from an archive with nothing in it, and that made a
    backup window answer "your archive is empty" (docs/EMPTY-INDEX-WINDOW-EVIDENCE.md).
    """


class Snapshot:
    """Immutable compiled view used by queries."""

    def __init__(self, sources: Dict[str, Dict[str, Any]]):
        self.stale = False  # True when a rebuild failed and an older build is being served
        chunks: List[Chunk] = []
        mats = []
        self.by_source: Dict[str, List[int]] = {}
        for source, entry in sources.items():
            start = len(chunks)
            chunks.extend(entry["chunks"])
            mats.append(entry["vecs"])
            self.by_source[source] = list(range(start, len(chunks)))
        self.chunks = chunks
        self.vecs = np.vstack(mats).astype(np.float16) if mats else np.zeros((0, DIM), np.float16)
        self.kind = np.array([c.kind for c in chunks], dtype=object)
        self.author_id = np.array([c.author_id for c in chunks], dtype=object)
        self.date = np.array([c.date for c in chunks], dtype=np.float64)
        self.usable = np.array([c.state in ("complete", "partial", "preview") for c in chunks], dtype=bool)
        self.has_vec = (np.abs(self.vecs).sum(axis=1) > 0) if len(chunks) else np.zeros(0, bool)


class VectorIndex:
    TABLES = ("tweets", "articles", "transcripts", "ai_tweets", "ai_threads", "ai_articles", "ai_transcripts")

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sources: Dict[str, Dict[str, Dict[str, Any]]] = {t: {} for t in self.TABLES}
        self._sig: Dict[str, tuple] = {}
        self._last_full: Dict[str, float] = {}
        self._snap: Optional[Snapshot] = None
        self._checked = 0.0
        self.last_refresh_seconds = 0.0

    def forget(self, table: Optional[str] = None) -> None:
        """Drop a freshness signature so the next snapshot reloads that table."""
        with self._lock:
            if table is None:
                self._sig.clear()
                self._last_full.clear()
            else:
                self._sig.pop(table, None)
            self._checked = 0.0

    # ---------------- public ----------------
    def peek_snapshot(self) -> Optional[Snapshot]:
        """Return the current cached snapshot without blocking on a cold build or refresh."""
        return self._snap

    def snapshot(self, db: Any, max_age: float = 3.0) -> Snapshot:
        with self._lock:
            try:
                from backend.tweet_intelligence.llm_queue import ensure_columns
            except ImportError:  # pragma: no cover
                from tweet_intelligence.llm_queue import ensure_columns
            ensure_columns(db)  # idempotent; the index reads derived AI columns
            now = time.monotonic()
            if self._snap is None or now - self._checked > max_age:
                started = time.monotonic()
                try:
                    try:
                        dirty = self._refresh(db)
                    except duckdb.OutOfMemoryException:
                        # Cached archive blocks can hold most of the 256MB budget,
                        # and a JSON or vector read then cannot allocate its own
                        # block. Evicting is the supported recovery; one retry.
                        self._release_cached_blocks(db)
                        dirty = self._refresh(db)
                    if dirty or self._snap is None:
                        self._snap = Snapshot({s: e for t in self.TABLES for s, e in self._sources[t].items()})
                    else:
                        self._snap.stale = False
                    self._checked = time.monotonic()
                    self.last_refresh_seconds = self._checked - started
                except Exception as exc:
                    # A failed rebuild is never reported as an empty archive: an
                    # empty snapshot is indistinguishable from "nothing collected
                    # yet", which is how a backup window answered "your archive is
                    # empty" (docs/EMPTY-INDEX-WINDOW-EVIDENCE.md). Serve the last
                    # good build, marked stale so every surface can say so; with
                    # nothing to serve, fail loudly instead of silently.
                    if self._snap is None:
                        raise IndexUnavailable(
                            "The search index could not be built yet and no earlier build exists. "
                            "This is not an empty archive - retry in a moment."
                        ) from exc
                    self._snap.stale = True
                    self._checked = time.monotonic()
                    logger.warning("Index rebuild failed; serving the previous snapshot marked stale", exc_info=True)
            return self._snap

    def _refresh(self, db: Any) -> bool:
        dirty = False
        for table in self.TABLES:
            try:
                dirty |= self._refresh_table(db, table)
            except duckdb.OutOfMemoryException:
                logger.warning("Index build ran out of memory on %s%s", table, self._pool_note(db))
                raise
        return dirty

    @staticmethod
    def _release_cached_blocks(db: Any) -> None:
        release = getattr(db, "release_cached_blocks", None)
        if callable(release):
            release()

    _EVICT_AT = 0.75  # share of the ceiling above which a check gets a clean pool

    def _evict_if_pool_is_full(self, db: Any) -> None:
        """Evict before a freshness check only when the pool is crowding the ceiling.

        ``snapshot(max_age)`` re-checks as often as every 3 seconds, so evicting
        unconditionally would flush the cache under every search on the hot path
        for no benefit; the pool only threatens a check when it holds most of the
        budget. A pool we cannot measure is not a reason to skip the check.
        """
        try:
            used, limit = db.execute(
                "SELECT memory_usage, memory_limit FROM pragma_database_size()").fetchone()
            used_bytes, limit_bytes = _to_bytes(used), _to_bytes(limit)
            if used_bytes is None or not limit_bytes or used_bytes < limit_bytes * self._EVICT_AT:
                return
        except Exception:
            return
        self._release_cached_blocks(db)

    # ---------------- refresh ----------------
    _TS = {"tweets": "collected_at", "articles": "collected_at", "transcripts": "fetched_at", "ai_tweets": "ai_done_at",
           "ai_threads": "ai_done_at", "ai_articles": "ai_done_at", "ai_transcripts": "ai_done_at"}
    _KEY = {"tweets": "tweet_id", "articles": "article_id", "transcripts": "video_id, language, is_generated", "ai_tweets": "tweet_id",
            "ai_threads": "thread_id", "ai_articles": "article_id", "ai_transcripts": "video_id, language, is_generated"}

    def _signature(self, db: Any, table: str) -> tuple:
        """Cheap freshness signature, one aggregate per query.

        Fusing these into a single SELECT makes DuckDB hold the nested vector
        column and every aggregate input at once; on a large archive that alone
        exceeds the 256MB budget. Each term on its own stays small.
        """
        if table.startswith("ai_"):  # description/box-description vectors: change when any AI result is written or cleared
            base = table[3:]
            # max(ai_done_at) must stay the LAST element: the full check compares sig[-1]==old[-1] and the incremental refresh uses it as the cutoff
            terms = ["count(*) FILTER (WHERE ai_done_at IS NOT NULL)",
                     "count(*) FILTER (WHERE ai_done_at IS NOT NULL AND ai_embeddings IS NULL)"]
            if table == "ai_tweets":
                terms.append("count(*) FILTER (WHERE ai_class IN ('ad','story'))")
            terms.append("max(ai_done_at)")
            return tuple(self._scalar(db, base, term) for term in terms)
        # A re-chunk or a re-embed changes neither the row count nor the timestamps.
        # The nested vector column cannot be polled to notice it: that read is ~90MB
        # and the pool is shared, so on a live process it fails. model_name is written
        # with the vectors and cleared with them, so it is the cheap equivalent;
        # max(ts) must stay LAST.
        terms = ["count(*)"]
        terms.extend(self._model_terms(db, table))
        if table == "transcripts" and self._has_column(db, table, "chunk_spans"):
            # A semantic re-chunk rewrites chunk_spans without touching model_name
            # or the timestamps, so model_name alone notices it only when the writer
            # also calls invalidate("transcripts"). This sum is the cheap backstop
            # for a writer that forgets: it moves with any re-chunk and never parses
            # JSON. The json_exists form it replaces needed ~169MB of operator
            # memory over 38MB of spans and OOMed every cold build
            # (docs/INDEX-OOM-EVIDENCE.txt). COALESCE keeps an all-NULL column at 0
            # instead of NULL, so the signature cannot wobble on an empty table.
            terms.append("COALESCE(sum(length(CAST(chunk_spans AS VARCHAR))), 0)")
        terms.append(f"max({self._TS[table]})")
        return tuple(self._scalar(db, table, term) for term in terms)

    @staticmethod
    def _has_column(db: Any, table: str, column: str) -> bool:
        try:
            return any(row[0] == column for row in db.execute(
                f"SELECT column_name FROM duckdb_columns() WHERE table_name='{table}'").fetchall())
        except Exception:  # a minimal fixture schema: treat as absent
            return False

    @staticmethod
    def _model_terms(db: Any, table: str) -> List[str]:
        try:
            # Interpolated on purpose: table is one of TABLES, and a bound
            # parameter here would look like a retried read to the callers.
            columns = {row[0] for row in db.execute(
                f"SELECT column_name FROM duckdb_columns() WHERE table_name='{table}'").fetchall()}
        except Exception:  # a minimal fixture schema: nothing to compare
            return []
        if "model_name" not in columns:
            return []
        return ["count(*) FILTER (WHERE model_name IS NOT NULL)", "max(model_name)"]

    @staticmethod
    def _scalar(db: Any, table: str, term: str) -> Any:
        try:
            return db.execute(f"SELECT {term} FROM {table}").fetchone()[0]
        except Exception as exc:
            # The type and message are part of the evidence: on 2026-11-18 this
            # warning without them read as a pinned-block leak when the real
            # cause was JSON-scan operator memory (docs/INDEX-OOM-EVIDENCE.txt).
            logger.warning("Index freshness check failed on %s: %s%s -> %s: %s", table, term,
                           VectorIndex._pool_note(db), type(exc).__name__, str(exc)[:400])
            raise

    def _fetch(self, db: Any, label: str, sql: str, params: List[Any]) -> List[tuple]:
        try:
            return db.execute(sql, params).fetchall()
        except duckdb.OutOfMemoryException:
            logger.warning("Index read ran out of memory on %s%s", label, self._pool_note(db))
            raise

    @staticmethod
    def _pool_note(db: Any) -> str:
        """Report the pool and its per-tag usage: a warning must say why, not just that.

        ``memory_usage`` alone cannot separate operator memory from cached blocks,
        and that distinction is what the 2026-11-18 index OOM turned on, so the
        ``duckdb_memory()`` breakdown belongs in the message.
        """
        try:
            used, limit = db.execute("SELECT memory_usage, memory_limit FROM pragma_database_size()").fetchone()
        except Exception:
            return ""
        note = f" (pool={used}/{limit}"
        try:
            tags = db.execute(
                "SELECT tag, memory_usage_bytes FROM duckdb_memory() WHERE memory_usage_bytes > 0 "
                "ORDER BY memory_usage_bytes DESC").fetchall()
            if tags:
                note += "; " + " ".join(f"{tag}={round(int(bytes_) / 1048576)}M" for tag, bytes_ in tags)
        except Exception:
            pass  # the pool line still tells the story
        return note + ")"

    def _refresh_table(self, db: Any, table: str) -> bool:
        # A freshness check is the first statement to touch a table, so it runs
        # against whatever the previous table left in the buffer pool. Giving it
        # a clean pool when the pool is crowding the ceiling removes that
        # lottery (docs/INDEX-OOM-EVIDENCE.txt).
        self._evict_if_pool_is_full(db)
        sig = self._signature(db, table)
        old = self._sig.get(table)
        if sig == old:
            return False
        now = time.monotonic()
        # old[-1] is None means the previous build saw no timestamps at all (an
        # empty table). The incremental query is `>= old[-1]`, and `>= NULL`
        # selects nothing while the new signature is still stored as seen, so
        # rows that arrive before the next full rebuild would be invisible for
        # up to FULL_REBUILD_SECONDS. tests/unit/test_index_signature.py lost
        # the first row in 19 of 25 trials this way. A NULL cutoff can never
        # select rows, so it forces a full load.
        full = (old is None or old[-1] is None or sig[-1] == old[-1]
                or now - self._last_full.get(table, 0) > FULL_REBUILD_SECONDS
                or sig[0] < old[0])
        ts_col, key_cols = self._TS[table], self._KEY[table]
        base = table[3:] if table.startswith("ai_") else table
        if full:
            # A full load scans every key and every vector in the table, so give
            # it the room that earlier reads left in the buffer pool.
            self._release_cached_blocks(db)
            keys = db.execute(f"SELECT {key_cols} FROM {base}" + (" WHERE ai_done_at IS NOT NULL" if table.startswith("ai_") else "")).fetchall()
            sources: Dict[str, Dict[str, Any]] = {}
        else:
            if table.startswith("ai_"):  # cleared results (restore / box wipe) may carry an older ai_done_at: never miss them
                keys = db.execute(f"SELECT {key_cols} FROM {base} WHERE {ts_col} >= CAST(? AS TIMESTAMPTZ) OR (ai_done_at IS NOT NULL AND ai_embeddings IS NULL)", [old[-1]]).fetchall()
            else:
                keys = db.execute(f"SELECT {key_cols} FROM {base} WHERE {ts_col} >= ?", [old[-1]]).fetchall()  # max(ts) is always the last signature element
            sources = self._sources[table]
        if table == "ai_tweets" and old is not None and keys:
            # classification may have changed (rejected <-> kept): re-read those tweets so their chunks carry the verdict
            for start in range(0, len(keys), 16):
                for source, entry in self._load(db, "tweets", keys[start:start + 16]).items():
                    self._sources["tweets"][source] = entry
        if table == "transcripts":
            batch = max(1, len(keys))  # one call: _load walks the archive by rowid range
        elif table.startswith("ai_"):
            batch = 4
        else:
            batch = 16
        if table.startswith("ai_") and not full:  # an AI result may have been cleared (restore / box wipe): drop before reloading
            for k in keys:
                sources.pop(self._ai_source(table, k), None)
        for start in range(0, len(keys), batch):
            for source, entry in self._load(db, table, keys[start:start + batch]).items():
                sources[source] = entry
        self._sources[table] = sources
        self._sig[table] = sig
        if full:
            self._last_full[table] = now
            # The loaded rows are in Python now; the cached archive blocks are
            # not, and the next table needs the whole budget for itself.
            self._release_cached_blocks(db)
        return True

    # ---------------- loading ----------------
    def _load(self, db: Any, table: str, keys: List[tuple]) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        if table.startswith("ai_"):
            return self._load_ai(db, table, keys)
        if table == "tweets":
            ids = [k[0] for k in keys]
            rows = db.execute(
                "SELECT tweet_id, author_id, author_handle, author_name, url, posted_at, content_state, thread_id, "
                "substring(COALESCE(NULLIF(clean_text,''), raw_text, ''), 1, 1500), embeddings, chunk_spans, ai_class "
                f"FROM tweets WHERE tweet_id IN ({','.join('?' for _ in ids)})", ids).fetchall()
            for (tid, aid, handle, name, url, posted, state, thread, fallback, embs, spans, ai_class) in rows:
                out[f"tweet:{tid}"] = self._entry(f"tweet:{tid}", "tweet", aid, handle or name or "unknown", url, "",
                                                  to_ts(posted), "rejected" if ai_class in ("ad", "story") else state, thread, fallback, embs, spans)
        elif table == "articles":
            ids = [k[0] for k in keys]
            rows = db.execute(
                "SELECT article_id, author_id, author_handle, author_name, url, title, published_at, collected_at, "
                "content_state, substring(COALESCE(NULLIF(text,''), raw_text, ''), 1, 1500), embeddings, chunk_spans "
                f"FROM articles WHERE article_id IN ({','.join('?' for _ in ids)})", ids).fetchall()
            for (aid_, aid, handle, name, url, title, pub, coll, state, fallback, embs, spans) in rows:
                date = to_ts(pub)
                date = to_ts(coll) if math.isnan(date) else date
                out[f"article:{aid_}"] = self._entry(f"article:{aid_}", "article", aid, handle or name or "unknown", url,
                                                     title or "", date, state, None, fallback, embs, spans)
        else:
            wanted = {(k[0], k[1], bool(k[2])) for k in keys}
            # The archive carries dead row versions, so an OR chain over every
            # wanted key costs more memory than a plain scan, and the pool is
            # shared with the rest of the process: no single statement may ask it
            # for a whole table of vectors. Read the small tables whole, then walk
            # the transcripts by rowid window, one column per statement, evicting
            # after each so the peak is a single row group of one column.
            videos = {vid: (url, title, pub, channel) for vid, url, title, pub, channel in self._fetch(
                db, "videos", "SELECT video_id, url, title, published_at, channel_id FROM videos", [])}
            channels = {cid: (aid, handle, name) for cid, aid, handle, name in self._fetch(
                db, "channels", "SELECT channel_id, author_id, handle, name FROM youtube_channels", [])}
            self._release_cached_blocks(db)
            bounds = db.execute("SELECT min(rowid), max(rowid) FROM transcripts").fetchone()
            if bounds and bounds[0] is not None:
                for start in range(bounds[0], bounds[1] + 1, TRANSCRIPT_RANGE_ROWS):
                    end = start + TRANSCRIPT_RANGE_ROWS - 1
                    meta: Dict[tuple, tuple] = {}
                    for vid, lang, gen, fetched, state, fallback in self._fetch(
                            db, "transcripts.text",
                            "SELECT video_id, language, is_generated, fetched_at, content_state, "
                            "substring(text, 1, 1500) FROM transcripts WHERE rowid BETWEEN ? AND ?",
                            [start, end]):
                        key = (vid, lang, bool(gen))
                        if key in wanted:
                            meta[key] = (fetched, state, fallback)
                    self._release_cached_blocks(db)
                    embs_by_key: Dict[tuple, Any] = {}
                    for vid, lang, gen, embs in self._fetch(
                            db, "transcripts.embeddings",
                            "SELECT video_id, language, is_generated, embeddings FROM transcripts "
                            "WHERE rowid BETWEEN ? AND ?", [start, end]):
                        key = (vid, lang, bool(gen))
                        if key in wanted:
                            embs_by_key[key] = embs
                    self._release_cached_blocks(db)
                    spans_by_key: Dict[tuple, Any] = {}
                    for vid, lang, gen, spans in self._fetch(
                            db, "transcripts.spans",
                            "SELECT video_id, language, is_generated, chunk_spans FROM transcripts "
                            "WHERE rowid BETWEEN ? AND ?", [start, end]):
                        key = (vid, lang, bool(gen))
                        if key in wanted:
                            spans_by_key[key] = spans
                    self._release_cached_blocks(db)
                    for key, (fetched, state, fallback) in meta.items():
                        vid, lang, gen = key
                        if vid not in videos:
                            continue
                        url, title, pub, channel = videos[vid]
                        aid, handle, name = channels.get(channel, (None, None, None))
                        date = to_ts(pub)
                        date = to_ts(fetched) if math.isnan(date) else date
                        src = f"youtube:{vid}:{lang}:{gen}"
                        out[src] = self._entry(src, "youtube", aid, name or handle or "YouTube", url, title or "",
                                               date, state, None, fallback,
                                               embs_by_key.get(key), spans_by_key.get(key))
        return {k: v for k, v in out.items() if v["chunks"]}

    @staticmethod
    def _ai_source(table: str, key: tuple) -> str:
        if table == "ai_transcripts":
            return f"ai|youtube:{key[0]}:{key[1]}:{bool(key[2])}"
        return f"ai|{table[3:-1]}:{key[0]}"  # ai_tweets -> tweet, ai_threads -> thread, ai_articles -> article

    def _load_ai(self, db: Any, table: str, keys: List[tuple]) -> Dict[str, Dict[str, Any]]:
        """Extra searchable entries built from LLM descriptions (and box descriptions): short precise vectors that
        resolve to their PARENT item. Chunk.ai=True, Chunk.parent=<ref of the item>, Chunk.box=<box id for videos>."""
        out: Dict[str, Dict[str, Any]] = {}
        if table == "ai_transcripts":
            cond = " OR ".join("(t.video_id=? AND t.language=? AND t.is_generated=?)" for _ in keys)
            rows = db.execute(
                "SELECT t.video_id, t.language, t.is_generated, v.url, v.title, v.published_at, t.fetched_at, y.author_id, y.handle, y.name, "
                "t.ai_spans, t.ai_embeddings FROM transcripts t JOIN videos v ON v.video_id=t.video_id JOIN youtube_channels y ON y.channel_id=v.channel_id "
                f"WHERE t.ai_embeddings IS NOT NULL AND ({cond})", [v for k in keys for v in k]).fetchall()
            for vid, lang, gen, url, title, pub, fetched, aid, handle, name, spans, embs in rows:
                parent = f"youtube:{vid}:{lang}:{bool(gen)}"
                date = to_ts(pub)
                self._ai_put(out, parent, "youtube", aid, name or handle or "YouTube", url, title or "", to_ts(fetched) if math.isnan(date) else date, spans, embs)
            return out
        ids = [k[0] for k in keys]
        ph = ",".join("?" for _ in ids)
        if table == "ai_tweets":
            rows = db.execute("SELECT tweet_id, author_id, author_handle, author_name, url, posted_at, ai_spans, ai_embeddings FROM tweets "
                              f"WHERE ai_embeddings IS NOT NULL AND COALESCE(ai_class,'keep')='keep' AND tweet_id IN ({ph})", ids).fetchall()
            for i, aid, h, n, url, posted, spans, embs in rows:
                self._ai_put(out, f"tweet:{i}", "tweet", aid, h or n or "unknown", url, "", to_ts(posted), spans, embs)
        elif table == "ai_threads":
            rows = db.execute("SELECT th.thread_id, tw.author_id, tw.author_handle, tw.author_name, tw.url, tw.posted_at, th.ai_spans, th.ai_embeddings "
                              f"FROM threads th LEFT JOIN tweets tw ON tw.tweet_id=th.root_tweet_id WHERE th.ai_embeddings IS NOT NULL AND th.thread_id IN ({ph})", ids).fetchall()
            for i, aid, h, n, url, posted, spans, embs in rows:
                self._ai_put(out, f"thread:{i}", "tweet", aid, h or n or "unknown", url, "", to_ts(posted), spans, embs)
        else:
            rows = db.execute("SELECT article_id, author_id, author_handle, author_name, url, title, published_at, collected_at, ai_spans, ai_embeddings FROM articles "
                              f"WHERE ai_embeddings IS NOT NULL AND article_id IN ({ph})", ids).fetchall()
            for i, aid, h, n, url, title, pub, coll, spans, embs in rows:
                date = to_ts(pub)
                self._ai_put(out, f"article:{i}", "article", aid, h or n or "unknown", url, title or "", to_ts(coll) if math.isnan(date) else date, spans, embs)
        return out

    @staticmethod
    def _ai_put(out, parent, kind, author_id, author, url, title, date, spans_raw, embs) -> None:
        spans = _json(spans_raw, [])
        arr = np.asarray(embs, dtype=np.float32) if embs is not None else None
        if arr is None or arr.ndim != 2 or arr.shape[1] != DIM or not isinstance(spans, list) or not spans:
            return
        n = min(len(arr), len(spans))
        norms = np.linalg.norm(arr[:n], axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        chunks = []
        for i in range(n):
            c = Chunk()
            c.source, c.idx, c.kind, c.text = f"ai|{parent}", i, kind, str(spans[i].get("text", ""))
            c.start_ms = c.end_ms = -1
            c.tokens = _interned_tokens(c.text)
            c.author_id, c.author, c.url, c.title, c.date, c.state, c.thread = author_id, author, url or "", title, date, "complete", None
            c.parent, c.ai, c.box = parent, True, spans[i].get("box")
            chunks.append(c)
        out[f"ai|{parent}"] = {"chunks": chunks, "vecs": (arr[:n] / norms).astype(np.float16)}

    @staticmethod
    def _entry(source, kind, author_id, author, url, title, date, state, thread, fallback, embs, spans_raw):
        spans = _json(spans_raw, [])
        spans = spans if isinstance(spans, list) else []
        chunks: List[Chunk] = []
        vecs = None
        if embs is not None and len(embs) > 0 and spans:
            arr = np.asarray(embs, dtype=np.float32)
            if arr.ndim == 2 and arr.shape[1] == DIM:
                n = min(len(arr), len(spans))
                arr = arr[:n]
                norms = np.linalg.norm(arr, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                vecs = arr / norms
                for i in range(n):
                    span = spans[i] if isinstance(spans[i], dict) else {"text": str(spans[i])}
                    text = span.get("text") or ""
                    if not text:
                        vecs = None  # misaligned spans: fall back to a lexical-only chunk below
                        chunks = []
                        break
                    c = Chunk()
                    c.source, c.idx, c.kind, c.text = source, i, kind, text
                    c.start_ms = int(span["start_ms"]) if span.get("start_ms") is not None else -1
                    c.end_ms = int(span["end_ms"]) if span.get("end_ms") is not None else -1
                    chunks.append(c)
        if vecs is None and (fallback or "").strip():
            # Saved but not (yet) embedded: still keyword-searchable, never silently invisible.
            c = Chunk()
            c.source, c.idx, c.kind, c.text, c.start_ms, c.end_ms = source, 0, kind, fallback, -1, -1
            chunks = [c]
            vecs = np.zeros((1, DIM), np.float32)
        for c in chunks:
            c.tokens = _interned_tokens(c.text)
            c.author_id, c.author, c.url, c.title = author_id, author, url or "", title
            c.date, c.state, c.thread = date, state or "complete", thread
            c.parent, c.ai, c.box = None, False, None
        return {"chunks": chunks, "vecs": vecs.astype(np.float16) if vecs is not None else np.zeros((0, DIM), np.float16)}


_INDEXES: "weakref.WeakKeyDictionary[Any, VectorIndex]" = weakref.WeakKeyDictionary()
_INDEX_LOCK = threading.Lock()


def get_index(db: Any) -> VectorIndex:
    """One index per live database owner, keyed by the owner object itself.

    Keying by id(db) is wrong twice: Python reuses object ids, so a fresh
    database inherits the previous database's snapshot (foreign sources, and no
    transcript scores for its own rows), and closed owners are never released.
    """
    with _INDEX_LOCK:
        index = _INDEXES.get(db)
        if index is None:
            index = _INDEXES[db] = VectorIndex()
        return index


def invalidate(table: Optional[str] = None) -> None:
    """Tell the indexes that a table was rewritten in place.

    A re-chunk or a re-embed leaves the row count and the timestamps alone, and
    the vector column is too expensive to poll for it, so the writer says so.
    """
    with _INDEX_LOCK:
        indexes = list(_INDEXES.values())
    for index in indexes:
        index.forget(table)
