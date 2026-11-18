"""In-memory chunk-level index over the archive's stored embeddings.

Why: the legacy search path rescans and deserializes every stored vector on
each query and returns one best chunk per parent. Agents need chunk-level
passages, fast (milliseconds), so this module keeps every stored chunk vector
and its text in RAM as float32 and refreshes incrementally.

Read-only: it never writes to DuckDB and never changes stored data. Core
remains the sole database owner; this runs inside Core's process.
Memory: ~1.5 KB per chunk for vectors plus the chunk text (100k chunks ~ 250 MB).
"""
from __future__ import annotations

import json
import logging
import math
import re
import threading
import time
import weakref
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np

logger = logging.getLogger("tweet_intelligence.vector_index")

DIM = 384
_WORD = re.compile(r"\w+", re.UNICODE)
FULL_REBUILD_SECONDS = 1800  # also repairs in-place embedding backfills


def tokenize(text: str) -> List[str]:
    return [w for w in _WORD.findall((text or "").lower()) if len(w) >= 2]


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


class Chunk:
    __slots__ = ("source", "idx", "kind", "text", "tokens", "author_id", "author", "url",
                 "title", "date", "state", "start_ms", "end_ms", "thread", "parent", "ai", "box")

    @property
    def ref(self) -> str:
        return self.parent if self.ai else f"{self.source}#{self.idx}"


class Snapshot:
    """Immutable compiled view used by queries."""

    def __init__(self, sources: Dict[str, Dict[str, Any]]):
        chunks: List[Chunk] = []
        mats = []
        self.by_source: Dict[str, List[int]] = {}
        for source, entry in sources.items():
            start = len(chunks)
            chunks.extend(entry["chunks"])
            mats.append(entry["vecs"])
            self.by_source[source] = list(range(start, len(chunks)))
        self.chunks = chunks
        self.vecs = np.vstack(mats).astype(np.float32) if mats else np.zeros((0, DIM), np.float32)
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

    # ---------------- public ----------------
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
                dirty = False
                for table in self.TABLES:
                    dirty |= self._refresh_table(db, table)
                if dirty or self._snap is None:
                    self._snap = Snapshot({s: e for t in self.TABLES for s, e in self._sources[t].items()})
                self._checked = time.monotonic()
                self.last_refresh_seconds = self._checked - started
            return self._snap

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
        # extra before the timestamp: a semantic re-chunk changes neither row count nor timestamps; max(ts) must stay LAST
        terms = ["count(*)", "count(*) FILTER (WHERE array_length(embeddings) > 0)"]
        if table == "transcripts":
            terms.append("count(*) FILTER (WHERE json_exists(chunk_spans, '$[0].method'))")
        terms.append(f"max({self._TS[table]})")
        return tuple(self._scalar(db, table, term) for term in terms)

    @staticmethod
    def _scalar(db: Any, table: str, term: str) -> Any:
        return db.execute(f"SELECT {term} FROM {table}").fetchone()[0]

    def _refresh_table(self, db: Any, table: str) -> bool:
        sig = self._signature(db, table)
        old = self._sig.get(table)
        if sig == old:
            return False
        now = time.monotonic()
        full = (old is None or sig[-1] == old[-1] or now - self._last_full.get(table, 0) > FULL_REBUILD_SECONDS
                or sig[0] < old[0])
        ts_col, key_cols = self._TS[table], self._KEY[table]
        base = table[3:] if table.startswith("ai_") else table
        if full:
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
        batch = 4 if "transcripts" in table else 16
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
            cond = " OR ".join("(t.video_id=? AND t.language=? AND t.is_generated=?)" for _ in keys)
            params = [v for k in keys for v in k]
            rows = db.execute(
                "SELECT t.video_id, t.language, t.is_generated, v.url, v.title, v.published_at, t.fetched_at, "
                "y.author_id, y.handle, y.name, t.content_state, substring(t.text, 1, 1500), t.embeddings, t.chunk_spans "
                "FROM transcripts t JOIN videos v ON v.video_id=t.video_id "
                f"JOIN youtube_channels y ON y.channel_id=v.channel_id WHERE {cond}", params).fetchall()
            for (vid, lang, gen, url, title, pub, fetched, aid, handle, name, state, fallback, embs, spans) in rows:
                date = to_ts(pub)
                date = to_ts(fetched) if math.isnan(date) else date
                src = f"youtube:{vid}:{lang}:{bool(gen)}"
                out[src] = self._entry(src, "youtube", aid, name or handle or "YouTube", url, title or "", date,
                                       state, None, fallback, embs, spans)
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
            c.tokens = frozenset(tokenize(c.text))
            c.author_id, c.author, c.url, c.title, c.date, c.state, c.thread = author_id, author, url or "", title, date, "complete", None
            c.parent, c.ai, c.box = parent, True, spans[i].get("box")
            chunks.append(c)
        out[f"ai|{parent}"] = {"chunks": chunks, "vecs": arr[:n] / norms}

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
            c.tokens = frozenset(tokenize(c.text))
            c.author_id, c.author, c.url, c.title = author_id, author, url or "", title
            c.date, c.state, c.thread = date, state or "complete", thread
            c.parent, c.ai, c.box = None, False, None
        return {"chunks": chunks, "vecs": vecs if vecs is not None else np.zeros((0, DIM), np.float32)}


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
