"""Asynchronous, one-at-a-time queue for the AI understanding passes and the semantic-rechunk backfill.

No new table: queue state lives in derived columns added lazily to existing tables (ensure_columns):
  transcripts: topic_boxes JSON, box_sig, box_status, box_attempts, box_retry_after
  threads/articles: ai_summary, ai_status, ai_attempts, ai_retry_after
NULL status = pending. 'failed' retries when *_retry_after passes. Boxes/summaries are DERIVED: they reference
chunk indices and never copy chunk text; wipe_boxes() + the worker rebuild them from stored chunks.
The worker runs in its own thread, calls the LLM outside any DB lock, and never touches capture/ingest paths.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import weakref
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from backend.tweet_intelligence import llm
except ImportError:  # pragma: no cover
    from tweet_intelligence import llm

try:
    from backend.tweet_intelligence.db_owner import HEAVY_WORK
except ImportError:  # pragma: no cover
    from tweet_intelligence.db_owner import HEAVY_WORK

try:
    from backend.tweet_intelligence.semantic_chunking import semantic_chunk_transcript
except (ImportError, ModuleNotFoundError):
    try:
        from tweet_intelligence.semantic_chunking import semantic_chunk_transcript
    except (ImportError, ModuleNotFoundError):
        semantic_chunk_transcript = None

logger = logging.getLogger("tweet_intelligence.llm_queue")
ERROR_LOG = "llm_errors.jsonl"
_ENSURED: "weakref.WeakSet[Any]" = weakref.WeakSet()
_AI_COLS = ("ai_summary VARCHAR", "ai_status VARCHAR", "ai_attempts INTEGER DEFAULT 0", "ai_retry_after TIMESTAMPTZ",
            "ai_done_at TIMESTAMPTZ", "ai_facets JSON", "ai_embeddings FLOAT[384][]", "ai_spans JSON")
_ALTERS = [
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS topic_boxes JSON",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_sig VARCHAR",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_status VARCHAR",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_attempts INTEGER DEFAULT 0",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_retry_after TIMESTAMPTZ",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_done_at TIMESTAMPTZ",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_embeddings FLOAT[384][]",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_spans JSON",
    "ALTER TABLE tweets ADD COLUMN IF NOT EXISTS ai_class VARCHAR",
] + [f"ALTER TABLE {t} ADD COLUMN IF NOT EXISTS {c}" for t in ("tweets", "threads", "articles") for c in _AI_COLS]

# standalone = not a member of a (>=2 post) thread; those are described through their thread row
STANDALONE = "(thread_id IS NULL OR thread_id NOT IN (SELECT thread_id FROM threads WHERE json_array_length(members) >= 2))"
DUE = "(ai_status IS NULL OR (ai_status='failed' AND ai_retry_after <= ?))"
SHORT_MAX = 380  # characters; longer standalone posts go through the detailed-description path


def ensure_columns(db: Any) -> None:
    """Add the derived AI columns once per live database connection.

    Keyed by the connection object: id(db) is reused after a connection closes,
    which would skip the ALTERs on a fresh database and make every ai_* read
    fail on missing columns.
    """
    if db in _ENSURED:
        return
    for sql in _ALTERS:
        db.execute(sql)
    _ENSURED.add(db)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------- error log (tail shown in the UI) ----------------
def log_error(data_dir: Any, layer: str, ref: str, message: str, status: Optional[int] = None) -> None:
    try:
        path = Path(data_dir) / ERROR_LOG
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": _now().isoformat(), "layer": layer, "ref": ref, "status": status,
                           "message": message[:500]}, ensure_ascii=False)
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        lines = (lines + [line])[-300:]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        logger.exception("Could not write LLM error log")


def tail_errors(data_dir: Any, limit: int = 50) -> List[Dict[str, Any]]:
    path = Path(data_dir) / ERROR_LOG
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines()[-max(1, min(limit, 300)):]:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out[::-1]  # newest first


def _fail(db: Any, table: str, where: str, params: list, prefix: str, cfg: Dict[str, Any], err: Exception) -> None:
    minutes = max(1.0, float(cfg.get("retry_minutes") or 15))
    seconds = max(minutes * 60, float(getattr(err, "retry_after", None) or 0))
    db.execute(f"UPDATE {table} SET {prefix}_status='failed', {prefix}_attempts=COALESCE({prefix}_attempts,0)+1, "
               f"{prefix}_retry_after=? WHERE {where}", [_now() + timedelta(seconds=seconds)] + params)


# ---------------- jobs ----------------
def _mmss(ms: int) -> str:
    s = max(0, int(ms) // 1000)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def process_box(db: Any, cfg: Dict[str, Any], key: Tuple[str, str, bool], data_dir: Any, post: Optional[Callable] = None, engine: Any = None) -> bool:
    vid, lang, gen = key
    where = "video_id=? AND language=? AND is_generated=?"
    row = db.execute(
        "SELECT t.chunk_spans, md5(CAST(t.chunk_spans AS VARCHAR)), COALESCE(v.title,''), COALESCE(y.name,'') FROM transcripts t "
        "LEFT JOIN videos v ON v.video_id=t.video_id LEFT JOIN youtube_channels y ON y.channel_id=v.channel_id "
        "WHERE t.video_id=? AND t.language=? AND t.is_generated=?", [vid, lang, gen]).fetchone()
    if not row:
        return False
    spans = json.loads(row[0]) if isinstance(row[0], str) else (row[0] or [])
    ref = f"youtube:{vid}:{lang}:{gen}"
    try:
        lines = [f"[{i}] ({_mmss(s.get('start_ms', 0))}-{_mmss(s.get('end_ms', 0))}) {s.get('text', '')}" for i, s in enumerate(spans)]
        chunks_text = "\n".join(lines)
        if len(chunks_text) > int(cfg.get("max_input_chars") or 700000):
            raise llm.LLMError("Transcript too long for a single topic pass (max_input_chars).", retry_after=30 * 86400)
        out = llm.call_llm(cfg, "topic_boxes", {"video_title": row[2], "channel": row[3], "chunks": chunks_text}, post=post)
        boxes = llm.parse_topics(out, len(spans))
        doc = {"version": 1, "model": cfg.get("model"), "built_at": _now().isoformat(), "chunk_count": len(spans), "boxes": boxes}
        embs, bspans = _embed_lines(engine, [(b["id"], b["description"]) for b in boxes])  # box descriptions are searchable too
        if embs is not None:
            bspans = json.dumps([{"text": b["description"], "box": b["id"]} for b in boxes], ensure_ascii=False)
        done = db.execute(
            f"UPDATE transcripts SET topic_boxes=?::JSON, box_sig=?, box_status='done', box_attempts=0, box_retry_after=NULL, "
            f"ai_embeddings=?, ai_spans=?::JSON, ai_done_at=? WHERE {where} AND md5(CAST(chunk_spans AS VARCHAR))=? RETURNING video_id",
            [json.dumps(doc), row[1], embs, bspans, _now(), vid, lang, gen, row[1]]).fetchall()
        return bool(done)  # empty => chunks changed mid-pass; boxes discarded, will be rebuilt
    except Exception as exc:
        log_error(data_dir, "topic_boxes", ref, str(exc), getattr(exc, "status", None))
        _fail(db, "transcripts", where, [vid, lang, gen], "box", cfg, exc)
        return False


def _embed_lines(engine: Any, lines: list):
    """lines: [(facet, text)] -> (embeddings, spans_json) or (None, None) when no usable embedder."""
    if engine is None or getattr(engine, "degraded", False) or not lines:
        return None, None
    embs = engine.embed_chunks([{"text": t} for _, t in lines])
    if len(embs) != len(lines):
        return None, None
    return embs, json.dumps([{"text": t, "facet": f} for f, t in lines], ensure_ascii=False)


def _store_ai(db: Any, table: str, where: str, params: list, desc: str, facets: dict, engine: Any, extra_set: str = "", extra: Optional[list] = None) -> None:
    embs, spans = _embed_lines(engine, llm.facet_lines(desc, facets))
    db.execute(f"UPDATE {table} SET ai_summary=?, ai_facets=?::JSON, ai_embeddings=?, ai_spans=?::JSON, ai_status='done', ai_attempts=0, "
               f"ai_retry_after=NULL, ai_done_at=?{extra_set} WHERE {where}",
               [desc, json.dumps(facets, ensure_ascii=False), embs, spans, _now()] + (extra or []) + params)


def process_short_batch(db: Any, cfg: Dict[str, Any], rows: list, data_dir: Any, engine: Any = None, post: Optional[Callable] = None) -> int:
    """rows: [(tweet_id, clean_text)] of standalone posts <= 380 chars. One call classifies + describes the whole batch."""
    ids = [r[0] for r in rows]
    try:
        posts = "\n".join(json.dumps({"id": i, "text": t}, ensure_ascii=False) for i, t in rows)
        got = llm.parse_short_batch(llm.call_llm(cfg, "short_tweet", {"posts": posts}, post=post), set(ids))
    except Exception as exc:
        log_error(data_dir, "short_tweet", f"{len(ids)} posts", str(exc), getattr(exc, "status", None))
        for i in ids:
            _fail(db, "tweets", "tweet_id=?", [i], "ai", cfg, exc)
        return 0
    done = 0
    for tid, text in rows:
        r = got.get(tid)
        if r is None:  # model omitted/garbled this one: retry later rather than guess
            _fail(db, "tweets", "tweet_id=?", [tid], "ai", cfg, llm.LLMError("Post missing from batch response."))
            continue
        if r["verdict"] == "keep":
            _store_ai(db, "tweets", "tweet_id=? AND clean_text=?", [tid, text], r["description"], r["facets"], engine, ", ai_class='keep'")
        else:  # rejected: keep the reason, no vectors; hidden from manifests, visible in the Rejected tab
            db.execute("UPDATE tweets SET ai_class=?, ai_summary=?, ai_facets=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_status='done', "
                       "ai_attempts=0, ai_retry_after=NULL, ai_done_at=? WHERE tweet_id=? AND clean_text=?", [r["verdict"], r["description"], _now(), tid, text])
        done += 1
    return done


def process_long(db: Any, cfg: Dict[str, Any], kind: str, key: str, data_dir: Any, engine: Any = None, post: Optional[Callable] = None) -> bool:
    """Long standalone post (> 380 chars), multi-tweet thread, or X article: one detailed structured description."""
    table, where, label = {"tweet": ("tweets", "tweet_id=?", "X post"), "thread": ("threads", "thread_id=?", "X thread"),
                           "article": ("articles", "article_id=?", "X article")}[kind]
    try:
        if kind == "tweet":
            row = db.execute("SELECT '', clean_text FROM tweets WHERE tweet_id=?", [key]).fetchone()
        elif kind == "thread":
            r = db.execute("SELECT members FROM threads WHERE thread_id=?", [key]).fetchone()
            m = (json.loads(r[0]) if isinstance(r[0], str) else (r[0] or [])) if r else []
            row = ("", "\n\n".join(f"({i + 1}/{len(m)}) {x.get('text') or x.get('clean_text') or ''}" for i, x in enumerate(m))) if m else None
        else:
            row = db.execute("SELECT COALESCE(title,''), COALESCE(NULLIF(text,''), raw_text, '') FROM articles WHERE article_id=?", [key]).fetchone()
        if not row or not (row[1] or "").strip():
            return False
        parsed = llm.parse_detailed(llm.call_llm(cfg, "detailed_description", {"kind": label, "title": row[0], "content": row[1][:60000]}, post=post))
        _store_ai(db, table, where, [key], parsed["description"], parsed["facets"], engine, ", ai_class='keep'" if kind == "tweet" else "")
        return True
    except Exception as exc:
        log_error(data_dir, "detailed_description", f"{kind}:{key}", str(exc), getattr(exc, "status", None))
        _fail(db, table, where, [key], "ai", cfg, exc)
        return False


def embed_catchup(db: Any, engine: Any, table: str, key: Any) -> bool:
    """Descriptions saved while no embedder was available (or boxes built then): add their vectors now."""
    if table == "transcripts":
        vid, lang, gen = key
        row = db.execute("SELECT topic_boxes FROM transcripts WHERE video_id=? AND language=? AND is_generated=?", [vid, lang, gen]).fetchone()
        boxes = (json.loads(row[0]) if isinstance(row[0], str) else row[0] or {}).get("boxes", []) if row else []
        embs, spans = _embed_lines(engine, [(b["id"], b["description"]) for b in boxes])
        if embs is None:
            return False
        spans = json.dumps([{"text": b["description"], "box": b["id"]} for b in boxes], ensure_ascii=False)
        return bool(db.execute("UPDATE transcripts SET ai_embeddings=?, ai_spans=?::JSON, ai_done_at=? WHERE video_id=? AND language=? AND is_generated=? RETURNING video_id",
                               [embs, spans, _now(), vid, lang, gen]).fetchall())
    col = {"tweets": "tweet_id", "threads": "thread_id", "articles": "article_id"}[table]
    row = db.execute(f"SELECT ai_summary, ai_facets FROM {table} WHERE {col}=?", [key]).fetchone()
    if not row or not row[0]:
        return False
    facets = json.loads(row[1]) if isinstance(row[1], str) else (row[1] or {})
    embs, spans = _embed_lines(engine, llm.facet_lines(row[0], facets))
    if embs is None:
        return False
    return bool(db.execute(f"UPDATE {table} SET ai_embeddings=?, ai_spans=?::JSON, ai_done_at=? WHERE {col}=? RETURNING {col}", [embs, spans, _now(), key]).fetchall())


def rechunk_transcript(db: Any, engine: Any, key: Tuple[str, str, bool]) -> Optional[bool]:
    """Backfill: re-chunk one old fixed-size transcript semantically and re-embed. None = not possible now."""
    vid, lang, gen = key
    row = db.execute("SELECT text, cues, content_sha256 FROM transcripts WHERE video_id=? AND language=? AND is_generated=?",
                     [vid, lang, gen]).fetchone()
    if not row or not (row[0] or "").strip():
        return None
    cues = json.loads(row[1]) if isinstance(row[1], str) else (row[1] or [])
    if semantic_chunk_transcript is None:
        return None
    chunks = semantic_chunk_transcript(row[0], cues, engine)
    if not chunks:
        return None
    embs = engine.embed_chunks(chunks)
    if len(embs) != len(chunks):
        return None
    done = db.execute(
        "UPDATE transcripts SET embeddings=?, chunk_spans=?::JSON, model_name=?, topic_boxes=NULL, box_sig=NULL, box_status=NULL, "
        "box_attempts=0, box_retry_after=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_done_at=NULL WHERE video_id=? AND language=? AND is_generated=? AND content_sha256=? RETURNING video_id",
        [embs, json.dumps(chunks, ensure_ascii=False), getattr(engine, "model_name", "all-MiniLM-L6-v2"),
         vid, lang, gen, row[2]]).fetchall()
    if done:
        # The row count and timestamps did not change, so the search index cannot
        # notice this rewrite on its own.
        try:
            from backend.tweet_intelligence import vector_index
        except ImportError:  # pragma: no cover - installed layout
            from tweet_intelligence import vector_index
        vector_index.invalidate("transcripts")
    return bool(done)


def wipe_boxes(db: Any) -> int:
    """Delete every Topic Box. Chunks/transcripts are untouched; the worker rebuilds boxes from stored chunks."""
    ensure_columns(db)
    return len(db.execute("UPDATE transcripts SET topic_boxes=NULL, box_sig=NULL, box_status=NULL, box_attempts=0, "
                          "box_retry_after=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_done_at=NULL WHERE topic_boxes IS NOT NULL OR box_status IS NOT NULL RETURNING video_id").fetchall())


def next_llm_job(db: Any, cfg: Dict[str, Any], now: Optional[datetime] = None):
    now = now or _now()
    min_ms = int(float(cfg.get("box_min_minutes") or 15) * 60000)
    r = db.execute(
        "SELECT video_id, language, is_generated FROM transcripts WHERE content_state='complete' AND "
        "json_exists(chunk_spans,'$[0].method') AND COALESCE(last_cue_end_ms,0) >= ? AND "
        "(box_status IS NULL OR (box_status='failed' AND box_retry_after <= ?)) ORDER BY fetched_at DESC LIMIT 1", [min_ms, now]).fetchone()
    if r:
        return "box", (r[0], r[1], bool(r[2]))
    n = max(1, min(int(cfg.get("short_tweet_batch") or 10), 30))
    rows = db.execute(f"SELECT tweet_id, clean_text FROM tweets WHERE content_state='complete' AND length(clean_text) BETWEEN 1 AND {SHORT_MAX} "
                      f"AND {STANDALONE} AND {DUE} ORDER BY posted_at DESC NULLS LAST LIMIT {n}", [now]).fetchall()
    if rows:
        return "short", [(r[0], r[1]) for r in rows]
    r = db.execute(f"SELECT tweet_id FROM tweets WHERE content_state='complete' AND length(clean_text) > {SHORT_MAX} AND {STANDALONE} AND {DUE} "
                   "ORDER BY posted_at DESC NULLS LAST LIMIT 1", [now]).fetchone()
    if r:
        return "long", ("tweet", r[0])
    r = db.execute(f"SELECT thread_id FROM threads WHERE coverage_state='complete' AND json_array_length(members) >= 2 AND {DUE} ORDER BY updated_at DESC LIMIT 1", [now]).fetchone()
    if r:
        return "long", ("thread", r[0])
    r = db.execute(f"SELECT article_id FROM articles WHERE content_state='complete' AND length(COALESCE(NULLIF(text,''), raw_text, '')) >= 200 AND {DUE} "
                   "ORDER BY collected_at DESC LIMIT 1", [now]).fetchone()
    return ("long", ("article", r[0])) if r else None


def next_catchup(db: Any, skip: set):
    """Descriptions/boxes that exist but have no vectors yet (embedder was unavailable when they were saved)."""
    for table, col, extra in (("tweets", "tweet_id", " AND COALESCE(ai_class,'keep')='keep'"), ("threads", "thread_id", ""), ("articles", "article_id", "")):
        for (k,) in db.execute(f"SELECT {col} FROM {table} WHERE ai_status='done' AND ai_summary IS NOT NULL AND ai_embeddings IS NULL{extra} LIMIT 5").fetchall():
            if (table, k) not in skip:
                return table, k
    for v, l, g in db.execute("SELECT video_id, language, is_generated FROM transcripts WHERE box_status='done' AND ai_embeddings IS NULL LIMIT 5").fetchall():
        if ("transcripts", (v, l, bool(g))) not in skip:
            return "transcripts", (v, l, bool(g))
    return None


def next_backfill(db: Any, skip: set):
    for vid, lang, gen in db.execute(
            "SELECT video_id, language, is_generated FROM transcripts WHERE content_state='complete' AND trim(COALESCE(text,''))<>'' "
            "AND NOT json_exists(chunk_spans,'$[0].method') ORDER BY fetched_at DESC LIMIT 20").fetchall():
        if (vid, lang, bool(gen)) not in skip:
            return (vid, lang, bool(gen))
    return None


def queue_status(db: Any, cfg: Dict[str, Any]) -> Dict[str, Any]:
    ensure_columns(db)
    min_ms = int(float(cfg.get("box_min_minutes") or 15) * 60000)
    one = lambda sql, p=None: db.execute(sql, p or []).fetchone()[0]
    trio = lambda f: {s: f(s) for s in ("pending", "done", "failed")}
    short = f"content_state='complete' AND length(clean_text) BETWEEN 1 AND {SHORT_MAX} AND {STANDALONE.replace('?', '?')}"
    longp = f"content_state='complete' AND length(clean_text) > {SHORT_MAX} AND {STANDALONE}"
    return {
        "configured": llm.configured(cfg),
        "boxes": trio(lambda s: one("SELECT count(*) FROM transcripts WHERE COALESCE(box_status,'pending')=? AND json_exists(chunk_spans,'$[0].method') "
                                    "AND COALESCE(last_cue_end_ms,0) >= ?", [s, min_ms])),
        "short_posts": trio(lambda s: one(f"SELECT count(*) FROM tweets WHERE {short} AND COALESCE(ai_status,'pending')=?", [s])),
        "rejected_posts": {c: one("SELECT count(*) FROM tweets WHERE ai_class=?", [c]) for c in ("ad", "story")},
        "long_posts": trio(lambda s: one(f"SELECT count(*) FROM tweets WHERE {longp} AND COALESCE(ai_status,'pending')=?", [s])),
        "threads": trio(lambda s: one("SELECT count(*) FROM threads WHERE COALESCE(ai_status,'pending')=? AND coverage_state='complete' "
                                      "AND json_array_length(members)>=2", [s])),
        "articles": trio(lambda s: one("SELECT count(*) FROM articles WHERE COALESCE(ai_status,'pending')=? AND content_state='complete'", [s])),
        "transcripts_awaiting_semantic_rechunk": one("SELECT count(*) FROM transcripts WHERE content_state='complete' AND "
                                                     "trim(COALESCE(text,''))<>'' AND NOT json_exists(chunk_spans,'$[0].method')"),
    }


class _HeavyDb:
    """The queue's view of the archive: every statement runs inside HEAVY_WORK.

    The worker used to take HEAVY_WORK around the whole step, so a single LLM call
    (timeout 180s) held the backup window shut for up to three minutes - the same
    starvation that made a cold index snapshot return 0 sources. The lock exists to
    keep the queue's archive work out of a backup's allocation window, not to cover
    a network wait, so it is taken per statement: statement execution is where
    DuckDB allocates, and the network/CPU work between statements runs with the
    window open. A fetch after execute only walks the already-materialised result.
    """

    def __init__(self, db: Any):
        self._db = db

    def execute(self, query: str, parameters: Optional[Any] = None) -> Any:
        with HEAVY_WORK:
            return self._db.execute(query, parameters)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._db, name)


class QueueWorker(threading.Thread):
    """Single worker: new-content boxes > thread/article summaries > semantic backfill. Never touches ingest."""

    def __init__(self, db: Any, get_config: Callable, data_dir: Any, get_engine: Callable, post: Optional[Callable] = None):
        super().__init__(name="TI-LLMQueue", daemon=True)
        self.db, self.get_config, self.data_dir, self.get_engine, self.post = db, get_config, data_dir, get_engine, post
        self.stop_event = threading.Event()
        self._skip: set = set()
        self._last_sweep = 0.0

    def stop(self) -> None:
        self.stop_event.set()

    def run(self) -> None:
        try:
            ensure_columns(self.db)
        except Exception:
            logger.exception("Could not add derived columns; queue worker not started")
            return
        while not self.stop_event.is_set():
            if self.stop_event.is_set():
                break
            try:
                busy = self.step()
            except Exception:
                logger.exception("LLM queue step failed")
                busy = False
            cfg = self.get_config().load_settings().get("llm", {})
            self.stop_event.wait(float(cfg.get("seconds_between_calls") or 2) if busy else 15)

    def step(self) -> bool:
        db = _HeavyDb(self.db)
        cfg = {**llm.DEFAULT_LLM_SETTINGS, **(self.get_config().load_settings().get("llm") or {})}
        engine = self.get_engine()
        if time.monotonic() - self._last_sweep > 600:  # chunks changed since a box was built => box is stale
            self._last_sweep = time.monotonic()
            db.execute("UPDATE transcripts SET box_status=NULL, topic_boxes=NULL, box_sig=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_done_at=NULL "
                       "WHERE box_status='done' AND box_sig IS DISTINCT FROM md5(CAST(chunk_spans AS VARCHAR))")
        if llm.configured(cfg):
            job = next_llm_job(db, cfg)
            if job:
                kind, key = job
                if kind == "box":
                    process_box(db, cfg, key, self.data_dir, self.post, engine)
                elif kind == "short":
                    process_short_batch(db, cfg, key, self.data_dir, engine, self.post)
                else:
                    process_long(db, cfg, key[0], key[1], self.data_dir, engine, self.post)
                return True
        if engine is not None and not getattr(engine, "degraded", False):
            job = next_catchup(db, self._skip)
            if job:
                if not embed_catchup(db, engine, *job):
                    self._skip.add(job)
                return True
            key = next_backfill(db, self._skip)
            if key:
                if not rechunk_transcript(db, engine, key):
                    self._skip.add(key)  # not possible now (or changed mid-pass); retried after restart
                return True
        return False
