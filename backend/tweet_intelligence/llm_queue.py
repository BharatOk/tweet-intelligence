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
            "ai_done_at TIMESTAMPTZ", "ai_facets JSON", "ai_embeddings FLOAT[384][]", "ai_spans JSON",
            "ai_error VARCHAR")
_ALTERS = [
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS topic_boxes JSON",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_sig VARCHAR",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_status VARCHAR",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_attempts INTEGER DEFAULT 0",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_retry_after TIMESTAMPTZ",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS box_error VARCHAR",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_done_at TIMESTAMPTZ",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_embeddings FLOAT[384][]",
    "ALTER TABLE transcripts ADD COLUMN IF NOT EXISTS ai_spans JSON",
    "ALTER TABLE tweets ADD COLUMN IF NOT EXISTS ai_class VARCHAR",
] + [f"ALTER TABLE {t} ADD COLUMN IF NOT EXISTS {c}" for t in ("tweets", "threads", "articles") for c in _AI_COLS]

# standalone = not a member of a (>=2 post) thread; those are described through their thread row
STANDALONE = "(thread_id IS NULL OR thread_id NOT IN (SELECT thread_id FROM threads WHERE json_array_length(members) >= 2))"
DUE = "(ai_status IS NULL OR (ai_status='failed' AND ai_retry_after <= ?))"
SHORT_MAX = 380  # characters; longer standalone posts go through the detailed-description path
DEFAULT_MAX_ATTEMPTS = 5

# ---- OF-177: one provider, one fact -----------------------------------------------
# A provider-wide 429 used to be materialised as an independent 13-hour park on every
# row: 1,282 parks for one global limit, because the queue had "this row failed" and
# never "the provider is unavailable". The gate below is that missing fact.
#
# It lives in memory on purpose. A restart during a park costs one probe call: the
# first 429 re-trips the gate and the rest of the queue never reaches the provider.
# The per-row `retry_after` already stored is the durable backstop. Settings are for
# values a human sets, not state a process writes.
_PROVIDER_GATE_LOCK = threading.Lock()
_PROVIDER_GATE: Dict[str, Any] = {"until": 0.0, "reason": "", "status": None}

# HTTP statuses that mean "the provider is the problem", not "this item is the problem".
PROVIDER_STATUSES = frozenset({408, 429, 500, 502, 503, 504, 529})


class PermanentJobError(llm.LLMError):
    """A condition that is a function of the content, so it fails identically forever.

    The dividing line (Littlebird, 2026-11-18): content-shaped failures terminate once
    with the reason on the row; provider-shaped failures park. An oversized transcript
    is the same failure every time - retrying it monthly is the queue paying rent on a
    lie, and it made a permanent condition indistinguishable from a genuine park.
    """


def _is_provider_shape(err: Exception) -> bool:
    status = getattr(err, "status", None)
    if status in PROVIDER_STATUSES:
        return True
    # A transport failure the provider told us when to retry is also the provider's.
    return status is None and getattr(err, "retry_after", None) is not None


def _trip_provider_gate(err: Exception) -> None:
    seconds = max(60.0, float(getattr(err, "retry_after", None) or 900))
    with _PROVIDER_GATE_LOCK:
        until = time.time() + seconds
        if until > _PROVIDER_GATE["until"]:
            _PROVIDER_GATE.update(until=until, reason=str(err)[:300], status=getattr(err, "status", None))


def clear_provider_gate() -> None:
    """One successful call is proof the provider is back."""
    with _PROVIDER_GATE_LOCK:
        _PROVIDER_GATE.update(until=0.0, reason="", status=None)


def provider_gate(now: Optional[float] = None) -> Dict[str, Any]:
    """The gate as a banner, never as rows: a global condition shown per row is OF-177 in the UI."""
    with _PROVIDER_GATE_LOCK:
        until, reason, status = float(_PROVIDER_GATE["until"]), _PROVIDER_GATE["reason"], _PROVIDER_GATE["status"]
    current = time.time() if now is None else now
    remaining = max(0.0, until - current)
    return {
        "paused": remaining > 0,
        "until": datetime.fromtimestamp(until, timezone.utc).isoformat() if until else None,
        "seconds_remaining": int(round(remaining)),
        "reason": reason,
        "status": status,
    }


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
def log_error(data_dir: Any, layer: str, ref: str, message: str, status: Optional[int] = None, db: Any = None) -> None:
    now = _now().isoformat()
    try:
        path = Path(data_dir) / ERROR_LOG
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": now, "layer": layer, "ref": ref, "status": status,
                           "message": message[:500]}, ensure_ascii=False)
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        lines = (lines + [line])[-300:]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        logger.exception("Could not write LLM error log")
    # D-104: mirror to the universal error ledger so /v1/errors, the UI errors
    # screen, and MCP errors() see LLM failures without reading llm_errors.jsonl.
    if db is not None:
        try:
            from . import repository as _repository
        except ImportError:  # pragma: no cover
            from backend.tweet_intelligence import repository as _repository
        try:
            _repository.record_error(db, {
                "source": "llm", "code": f"LLM_{str(layer).upper()}_FAILED",
                "message": str(message)[:500],
                "action": "Check LLM settings/provider and retry the affected layer.",
                "technical_context": json.dumps({"layer": layer, "ref": ref, "status": status}, ensure_ascii=False),
                "retryable": True, "item_id": str(ref), "stage": str(layer),
            }, facet="llm")
        except Exception:
            logger.debug("Could not persist LLM error to universal ledger", exc_info=True)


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


class BatchGap(Exception):
    """The model left this item out of a batch response. The row is fine; the batch is not."""


def _fail(db: Any, table: str, where: str, params: list, prefix: str, cfg: Dict[str, Any], err: Exception) -> None:
    """One failure, one honest state - never a permanent condition wearing a retry.

    content-shaped  -> terminal on the first failure, reason stored, no retry
    provider-shaped -> parked until the provider's own retryDelay, and the gate is tripped
    otherwise       -> parked, and terminal once the attempt ceiling is reached
    """
    ceiling = max(1, int(cfg.get("max_attempts") or DEFAULT_MAX_ATTEMPTS))
    if isinstance(err, BatchGap):
        # A batch that came back short says nothing about this row. Give it many more
        # chances than a genuinely bad item, so a truncating model cannot terminalise
        # good rows by repeatedly dropping the same tail.
        ceiling = max(ceiling, 20)
    seconds = max(60.0, float(cfg.get("retry_minutes") or 15) * 60,
                  float(getattr(err, "retry_after", None) or 0))
    reason = str(err)[:300]
    if _is_provider_shape(err):
        # The row is not the problem, so it is not parked and it does not spend an
        # attempt: five provider-wide limits must never terminalise a good row. Its
        # reason is recorded for the operator and the gate stops the next call.
        db.execute(f"UPDATE {table} SET {prefix}_error=? WHERE {where}", [reason] + params)
        _trip_provider_gate(err)
        return
    bumped = db.execute(
        f"UPDATE {table} SET {prefix}_attempts=COALESCE({prefix}_attempts,0)+1 WHERE {where} RETURNING {prefix}_attempts",
        params).fetchone()
    attempts = int(bumped[0]) if bumped else 1
    if isinstance(err, PermanentJobError) or attempts >= ceiling:
        db.execute(f"UPDATE {table} SET {prefix}_status='terminal', {prefix}_retry_after=NULL, {prefix}_error=? WHERE {where}",
                   [reason] + params)
        return
    db.execute(f"UPDATE {table} SET {prefix}_status='failed', {prefix}_retry_after=?, {prefix}_error=? WHERE {where}",
               [_now() + timedelta(seconds=seconds), reason] + params)


def _fail_many(db: Any, table: str, col: str, keys: list, prefix: str, cfg: Dict[str, Any], err: Exception) -> None:
    """A batch failure is one event, not N of them.

    A 429 on a 250-post batch used to write 250 rows and trip the gate 250 times. The
    provider-shaped case is one statement and one trip; a genuine per-item problem still
    goes through _fail so each row keeps its own attempt count and ceiling.
    """
    if not keys:
        return
    if _is_provider_shape(err):
        marks = ",".join("?" * len(keys))
        db.execute(f"UPDATE {table} SET {prefix}_error=? WHERE {col} IN ({marks})", [str(err)[:300]] + list(keys))
        _trip_provider_gate(err)
        return
    for k in keys:
        _fail(db, table, f"{col}=?", [k], prefix, cfg, err)


def requeue_terminal(db: Any, table: str, prefix: str, key: Optional[str] = None) -> int:
    """Operator's way back from terminal. Terminal means "stopped asking until told
    otherwise", never "deleted" - a terminal state with no requeue path would be a new
    comfortable lie, asserted by a constant."""
    cols = {"tweets": "tweet_id", "threads": "thread_id", "articles": "article_id"}
    if table == "transcripts":
        where, params = "1=1", []
    elif table in cols:
        where = f"{cols[table]}=?" if key else "1=1"
        params = [key] if key else []
    else:
        raise ValueError(f"Unknown LLM queue table: {table}")
    rows = db.execute(f"UPDATE {table} SET {prefix}_status=NULL, {prefix}_attempts=0, {prefix}_retry_after=NULL, "
                      f"{prefix}_error=NULL WHERE {where} AND {prefix}_status='terminal' RETURNING 1", params).fetchall()
    return len(rows)


# ---------------- jobs ----------------
def _mmss(ms: int) -> str:
    s = max(0, int(ms) // 1000)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


# ---------------- SPEC 2: description-writer 429 fallback (D-092) ----------------
# Gemini 4 Hydrogen is the description writer's model. When its own quota is
# exhausted (HTTP 429) a row's description is retried once with the SPEC-2
# fallback model — and overriding cfg["model"] alone is NOT enough: Stage 1
# baked the hydrogen model into the layer's endpoint, and _call_llm_once prefers
# the layer's endpoint over the global one, so the fallback must set it too.
# llm.py stays untouched; failing at the call site, not the row, is unchanged
# (a fallback-exhausted 429 still reaches the same _fail paths as before).
DESCRIPTION_WRITER_FALLBACK_MODEL = "gemini-3.8-flash"
_DESCRIPTION_WRITER_FALLBACK_ENDPOINT = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{DESCRIPTION_WRITER_FALLBACK_MODEL}:generateContent"
)


def _call_description_writer(cfg: Dict[str, Any], layer: str, variables: Dict[str, str], *, post: Optional[Callable] = None) -> str:
    """llm.call_llm for the description writers (detailed_description / detailed_batch).

    On an HTTP 429 from the configured model, retry once with the SPEC-2 fallback
    model on a shallow copy of cfg - model AND the layer's baked endpoint. Every
    other outcome is the normal call_llm result/exception, so the caller's _fail
    logic is unchanged.

    AGY provider note: llm.call_llm routes provider=='agy' to _call_agy, which ignores
    HTTP endpoint overrides. SPEC2 fallback still applies as a model-only retry; the
    deterministic test covers this edge case.
    """
    original = str(cfg.get("api_key", "")).strip()
    try:
        return llm.call_llm(cfg, layer, variables, post=post)
    except llm.LLMError as exc:
        if getattr(exc, "status", None) != 429 or cfg.get("model") == DESCRIPTION_WRITER_FALLBACK_MODEL:
            raise
        fb_layers = {**cfg.get("layers", {}),
                     layer: {**cfg.get("layers", {}).get(layer, {}),
                             "endpoint": _DESCRIPTION_WRITER_FALLBACK_ENDPOINT}}
        try:
            return llm.call_llm({**cfg, "model": DESCRIPTION_WRITER_FALLBACK_MODEL, "layers": fb_layers},
                                layer, variables, post=post)
        except llm.LLMError as exc2:
            raise llm._scrub_exc(exc2, original, llm.FALLBACK_API_KEY)


def _topic_box_windows(total: int, window: int) -> list[tuple[int, int]]:
    """Contiguous non-overlapping windows covering [0,total)."""
    if total <= 0:
        return []
    window = max(20, int(window or 120))
    if total <= window:
        return [(0, total)]
    out: list[tuple[int, int]] = []
    i = 0
    while i < total:
        end = min(total, i + window)
        if 0 < (total - end) < max(20, window // 4) and out:
            prev_start, _ = out[-1]
            out[-1] = (prev_start, total)
            break
        out.append((i, end))
        if end == total:
            break
        i = end
    return out


def _merge_topic_boxes(cfg: Dict[str, Any], boxes: list[dict], chunk_count: int, video_title: str, channel: str, post: Optional[Callable] = None) -> list[dict]:
    """Merge windowed topic boxes; fall back to deterministic merge on failure."""
    if len(boxes) <= 40:
        # `boxes` are already normalized with the `chunks` key and a coverage
        # guarantee (from per-window parse_topics calls). Do NOT re-run
        # llm.parse_topics here: it reads the model's `chunk_ids` key, so our
        # `chunks` boxes get no ids -> "Topic response contained no usable topics".
        return boxes
    compact = []
    for b in boxes:
        chunks = sorted(set(int(c) for c in (b.get("chunks") or []) if isinstance(c, int) or str(c).isdigit()))
        if not chunks:
            continue
        ranges = []
        s = pprev = chunks[0]
        for c in chunks[1:]:
            if c == pprev + 1:
                pprev = c
            else:
                ranges.append([s, pprev])
                s = pprev = c
        ranges.append([s, pprev])
        compact.append({"id": b.get("id"), "description": str(b.get("description") or "")[:240], "chunk_ranges": ranges})
    prompt = (
        "You are merging topic boxes produced from consecutive windows of the same long video transcript.\n"
        f"Video: {video_title} (channel: {channel})\n"
        "Merge boxes that describe the same topic across windows. Keep distinct topics separate.\n"
        "Return ONLY JSON: {\"topics\":[{\"id\":\"b1\",\"description\":\"...\",\"chunks\":[0,1,2]}...]}\n"
        "Rules: every chunk number that appears in input must appear in at least one output topic; keep descriptions specific;\n"
        "chunks must be integers in [0, chunk_count-1]; no markdown.\n"
        f"chunk_count={chunk_count}\nINPUT_TOPICS:\n" + json.dumps(compact, ensure_ascii=False)
    )
    try:
        out = llm.call_llm(cfg, "topic_boxes", {"video_title": video_title, "channel": channel, "chunks": ""}, post=post, prompt_override=prompt)
        merged = llm.parse_topics(out, chunk_count)
        if merged:
            return merged
    except Exception as exc:
        logger.warning("Topic-box merge failed for %s; falling back to deterministic normalization: %s", video_title, exc)
    seen: set[int] = set()
    norm = []
    for i, b in enumerate(boxes, start=1):
        ch = []
        for c in (b.get("chunks") or []):
            try:
                ci = int(c)
            except Exception:
                continue
            if 0 <= ci < chunk_count:
                ch.append(ci)
                seen.add(ci)
        if ch:
            norm.append({
                "id": f"b{i}",
                "description": str(b.get("description") or "").strip()[:300] or f"Topic {i}",
                "chunks": sorted(set(ch)),
                "unclassified": bool(b.get("unclassified", False) or str(b.get("description") or "").strip().lower().startswith("unclassified")),
            })
    missing = [i for i in range(chunk_count) if i not in seen]
    if missing:
        norm.append({"id": f"b{len(norm)+1}", "description": "Uncategorized transcript segments", "chunks": missing, "unclassified": True})
    return norm or [{"id": "b1", "description": "Transcript", "chunks": list(range(chunk_count)), "unclassified": False}]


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
        max_chars = int(cfg.get("max_input_chars") or 700000)
        window_size = max(20, int(cfg.get("box_chunk_window") or 120))
        windows = _topic_box_windows(len(spans), window_size)
        all_boxes: list[dict] = []
        wi = 0
        while wi < len(windows):
            start, end = windows[wi]
            local_spans = spans[start:end]
            lines = [f"[{i}] ({_mmss(s.get('start_ms', 0))}-{_mmss(s.get('end_ms', 0))}) {s.get('text', '')}" for i, s in enumerate(local_spans)]
            chunks_text = "\n".join(lines)
            if len(chunks_text) > max_chars:
                if len(local_spans) <= 20:
                    raise PermanentJobError("Transcript window too long for a single topic pass (max_input_chars).")
                mid = start + max(20, len(local_spans) // 2)
                windows[wi:wi+1] = [(start, mid), (mid, end)]
                continue
            out = llm.call_llm(cfg, "topic_boxes", {"video_title": row[2], "channel": row[3], "chunks": chunks_text}, post=post)
            local_boxes = llm.parse_topics(out, len(local_spans))
            for b in local_boxes:
                gchunks = []
                for c in (b.get("chunks") or []):
                    try:
                        ci = int(c)
                    except Exception:
                        continue
                    gi = start + ci
                    if 0 <= gi < len(spans):
                        gchunks.append(gi)
                if gchunks:
                    all_boxes.append({
                        "id": b.get("id"),
                        "description": b.get("description"),
                        "chunks": sorted(set(gchunks)),
                        "unclassified": bool(b.get("unclassified", False)),
                    })
            wi += 1
        boxes = _merge_topic_boxes(cfg, all_boxes, len(spans), row[2], row[3], post=post)
        # _merge_topic_boxes already returns normalized boxes with `chunks` (and a
        # coverage guarantee). Do NOT re-run llm.parse_topics here: that parser reads
        # the model's `chunk_ids` key, so feeding it our `chunks` boxes drops every
        # assignment and raises "no usable topics". Just enforce ids + coverage.
        seen_final: set[int] = set()
        for k, b in enumerate(boxes, 1):
            ch = [int(c) for c in (b.get("chunks") or []) if isinstance(c, int) and 0 <= c < len(spans)]
            b["chunks"] = sorted(set(ch))
            b["id"] = f"b{k}"
            b.setdefault("unclassified", bool(str(b.get("description") or "").strip().lower().startswith("unclassified")))
            seen_final.update(b["chunks"])
        missing_final = [i for i in range(len(spans)) if i not in seen_final]
        if missing_final:
            boxes.append({"id": f"b{len(boxes)+1}", "description": "Unclassified: chunks the topic pass did not assign",
                          "chunks": missing_final, "unclassified": True})
        doc = {"version": 1, "model": cfg.get("model"), "built_at": _now().isoformat(), "chunk_count": len(spans), "boxes": boxes}
        embs, bspans = _embed_lines(engine, [(b["id"], b["description"]) for b in boxes])  # box descriptions are searchable too
        if embs is not None:
            bspans = json.dumps([{"text": b["description"], "box": b["id"]} for b in boxes], ensure_ascii=False)
        done = db.execute(
            f"UPDATE transcripts SET topic_boxes=?::JSON, box_sig=?, box_status='done', box_attempts=0, box_retry_after=NULL, "
            f"ai_embeddings=?, ai_spans=?::JSON, ai_done_at=? WHERE {where} AND md5(CAST(chunk_spans AS VARCHAR))=? RETURNING video_id",
            [json.dumps(doc), row[1], embs, bspans, _now(), vid, lang, gen, row[1]]).fetchall()
        if done:
            clear_provider_gate()
            _resolve_llm_system_errors(db, codes=["LLM_TOPIC_BOXES_FAILED"], item_ids=[ref])
        return bool(done)  # empty => chunks changed mid-pass; boxes discarded, will be rebuilt
    except Exception as exc:
        log_error(data_dir, "topic_boxes", ref, str(exc), getattr(exc, "status", None), db=db)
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
        log_error(data_dir, "short_tweet", f"{len(ids)} posts", str(exc), getattr(exc, "status", None), db=db)
        _fail_many(db, "tweets", "tweet_id", ids, "ai", cfg, exc)
        return 0
    done = 0
    for tid, text in rows:
        r = got.get(tid)
        if r is None:  # model omitted/garbled this one: retry later rather than guess
            _fail(db, "tweets", "tweet_id=?", [tid], "ai", cfg, BatchGap("Post missing from batch response."))
            continue
        if r["verdict"] == "keep":
            _store_ai(db, "tweets", "tweet_id=? AND clean_text=?", [tid, text], r["description"], r["facets"], engine, ", ai_class='keep'")
        else:  # rejected: keep the reason, no vectors; hidden from manifests, visible in the Rejected tab
            db.execute("UPDATE tweets SET ai_class=?, ai_summary=?, ai_facets=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_status='done', "
                       "ai_attempts=0, ai_retry_after=NULL, ai_done_at=? WHERE tweet_id=? AND clean_text=?", [r["verdict"], r["description"], _now(), tid, text])
        done += 1
    if done:
        clear_provider_gate()
    return done


def _pack(rows: list, budget: int) -> list:
    """Take rows until the character budget is spent, always keeping at least one.

    One request per item was paying the provider's rate limit 600 times for one
    minute of work. The budget is characters, which is what the token window is a
    function of, so a batch is as large as the window allows rather than a guess.
    """
    out, used = [], 0
    for tid, text in rows:
        size = len(text or "") + 40
        if out and used + size > budget:
            break
        out.append((tid, text))
        used += size
    return out


_LONG_LABEL = {"tweet": "X post", "thread": "X thread", "article": "X article"}
_LONG_TABLE = {"tweet": ("tweets", "tweet_id=?"), "thread": ("threads", "thread_id=?"), "article": ("articles", "article_id=?")}


def _long_candidates(db: Any, cfg: Dict[str, Any], now: datetime) -> list:
    """Due long-form items, packed into one request up to the character budget."""
    cap = max(1, int(cfg.get("long_batch_items") or 60))
    budget = max(1000, int(cfg.get("long_batch_chars") or 500000))
    out, used = [], 0
    sources = (
        ("tweet", f"SELECT tweet_id, length(clean_text) FROM tweets WHERE content_state='complete' AND length(clean_text) > {SHORT_MAX} "
                  f"AND {STANDALONE} AND {DUE} ORDER BY posted_at DESC NULLS LAST LIMIT {cap}"),
        ("thread", f"SELECT thread_id, length(CAST(members AS VARCHAR)) FROM threads WHERE coverage_state='complete' "
                   f"AND json_array_length(members) >= 2 AND {DUE} ORDER BY updated_at DESC LIMIT {cap}"),
        ("article", f"SELECT article_id, length(COALESCE(NULLIF(text,''), raw_text, '')) FROM articles WHERE content_state='complete' "
                    f"AND length(COALESCE(NULLIF(text,''), raw_text, '')) >= 200 AND {DUE} ORDER BY collected_at DESC LIMIT {cap}"),
    )
    for kind, sql in sources:
        for key, size in db.execute(sql, [now]).fetchall():
            size = int(size or 0)
            if out and (len(out) >= cap or used + size > budget):
                return out
            out.append((kind, key))
            used += size
            if len(out) >= cap:
                return out
    return out


def _long_content(db: Any, kind: str, key: str):
    if kind == "tweet":
        return db.execute("SELECT '', clean_text FROM tweets WHERE tweet_id=?", [key]).fetchone()
    if kind == "thread":
        r = db.execute("SELECT members FROM threads WHERE thread_id=?", [key]).fetchone()
        m = (json.loads(r[0]) if isinstance(r[0], str) else (r[0] or [])) if r else []
        return ("", "\n\n".join(f"({i + 1}/{len(m)}) {x.get('text') or x.get('clean_text') or ''}" for i, x in enumerate(m))) if m else None
    return db.execute("SELECT COALESCE(title,''), COALESCE(NULLIF(text,''), raw_text, '') FROM articles WHERE article_id=?", [key]).fetchone()


def process_long_batch(db: Any, cfg: Dict[str, Any], keys: list, data_dir: Any, engine: Any = None, post: Optional[Callable] = None) -> int:
    """Long posts, threads and articles in one request, keyed by `kind:id`.

    Each item is still stored on its own row, and every id is accounted for: a
    missing id is retried, never silently dropped and never applied to a neighbour.
    """
    max_chars = max(1000, int(cfg.get("max_item_chars") or 60000))
    items, refs = [], []
    for kind, key in keys:
        row = _long_content(db, kind, key)
        if not row or not (row[1] or "").strip():
            continue
        ref = f"{kind}:{key}"
        refs.append((ref, kind, key))
        items.append(json.dumps({"id": ref, "kind": _LONG_LABEL[kind], "title": row[0] or "", "content": row[1][:max_chars]},
                                ensure_ascii=False))
    if not items:
        return 0
    ids = [r[0] for r in refs]
    try:
        got = llm.parse_detailed_batch(_call_description_writer(cfg, "detailed_batch", {"items": "\n".join(items)}, post=post), ids)
    except Exception as exc:
        log_error(data_dir, "detailed_batch", f"{len(ids)} items", str(exc), getattr(exc, "status", None), db=db)
        by_kind: Dict[str, list] = {}
        for _, kind, key in refs:
            by_kind.setdefault(kind, []).append(key)
        for kind, ks in by_kind.items():
            table, where = _LONG_TABLE[kind]
            _fail_many(db, table, where[:-2], ks, "ai", cfg, exc)
        return 0
    done = 0
    for ref, kind, key in refs:
        table, where = _LONG_TABLE[kind]
        r = got.get(ref)
        if r is None:  # model omitted/garbled this one: retry later rather than guess
            _fail(db, table, where, [key], "ai", cfg, BatchGap("Item missing from batch response."))
            continue
        _store_ai(db, table, where, [key], r["description"], r["facets"], engine, ", ai_class='keep'" if kind == "tweet" else "")
        done += 1
    if done:
        clear_provider_gate()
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
        parsed = llm.parse_detailed(_call_description_writer(cfg, "detailed_description", {"kind": label, "title": row[0], "content": row[1][:60000]}, post=post))
        _store_ai(db, table, where, [key], parsed["description"], parsed["facets"], engine, ", ai_class='keep'" if kind == "tweet" else "")
        clear_provider_gate()
        return True
    except Exception as exc:
        log_error(data_dir, "detailed_description", f"{kind}:{key}", str(exc), getattr(exc, "status", None), db=db)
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
        model = getattr(engine, "model_name", "all-MiniLM-L6-v2")
        try:
            from . import repository as _repository
        except ImportError:  # pragma: no cover
            from backend.tweet_intelligence import repository as _repository
        try:
            pending_tracks = db.execute(
                "SELECT count(*) FROM transcripts WHERE video_id=? AND trim(COALESCE(text,''))<>'' "
                "AND (embeddings IS NULL OR array_length(embeddings)=0 OR model_name IS DISTINCT FROM ?)",
                [vid, model],
            ).fetchone()[0]
            if not pending_tracks:
                _repository.resolve_matching_errors(db, item_id=vid, error_code="EMBEDDING_FAILED", item_kind="video")
        except Exception:
            pass
    return bool(done)


_BOX_WIPE_SET = ("topic_boxes=NULL, box_sig=NULL, box_status=NULL, box_attempts=0, "
                 "box_retry_after=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_done_at=NULL")


def wipe_boxes(db: Any, keys: Optional[list] = None) -> int:
    """Delete Topic Boxes. Chunks/transcripts are untouched; the worker rebuilds boxes from stored chunks.

    With no keys every box goes. With keys only those (video_id, language, is_generated)
    tracks go, so repairing a handful of tracks built by an older parser costs one
    request per track instead of rebuilding the whole archive.
    """
    ensure_columns(db)
    if not keys:
        return len(db.execute(f"UPDATE transcripts SET {_BOX_WIPE_SET} "
                              "WHERE topic_boxes IS NOT NULL OR box_status IS NOT NULL RETURNING video_id").fetchall())
    wiped = 0
    for vid, lang, gen in keys:
        wiped += len(db.execute(f"UPDATE transcripts SET {_BOX_WIPE_SET} "
                                "WHERE video_id=? AND language=? AND is_generated=? RETURNING video_id",
                                [vid, lang, gen]).fetchall())
    return wiped


def next_llm_job(db: Any, cfg: Dict[str, Any], now: Optional[datetime] = None):
    """What to describe next: the text backlog first, videos last.

    One request describes up to 150 posts or 60 long items, so the ~1,300 text rows cost
    ~11 requests; a video is one request each because its transcript cannot be split across
    a batch, so the 314 videos cost 314. Serving videos first (as this did) spends the whole
    of a scarce daily quota on 314 calls while every post, thread and article an agent reads
    stays a placeholder. The cheap, high-coverage work goes first.
    """
    now = now or _now()
    cap = max(1, int(cfg.get("short_tweet_batch") or 150))
    rows = db.execute(f"SELECT tweet_id, clean_text FROM tweets WHERE content_state='complete' AND length(clean_text) BETWEEN 1 AND {SHORT_MAX} "
                      f"AND {STANDALONE} AND {DUE} ORDER BY posted_at DESC NULLS LAST LIMIT {cap}", [now]).fetchall()
    if rows:
        return "short", _pack([(r[0], r[1]) for r in rows], max(1000, int(cfg.get("short_batch_chars") or 64000)))
    picked = _long_candidates(db, cfg, now)
    if picked:
        return "long", picked
    min_ms = int(float(cfg.get("box_min_minutes") or 15) * 60000)
    r = db.execute(
        "SELECT video_id, language, is_generated FROM transcripts WHERE content_state='complete' AND topic_boxes IS NULL AND "
        "json_exists(chunk_spans,'$[0].method') AND COALESCE(last_cue_end_ms,0) >= ? AND "
        "(box_status IS NULL OR (box_status='failed' AND box_retry_after <= ?)) ORDER BY length(COALESCE(text,'')) DESC, fetched_at DESC LIMIT 1",
        [min_ms, now]).fetchone()
    if r is None:
        r = db.execute(
            "SELECT video_id, language, is_generated FROM transcripts WHERE content_state='complete' AND "
            "json_exists(chunk_spans,'$[0].method') AND COALESCE(last_cue_end_ms,0) >= ? AND "
            "(box_status IS NULL OR (box_status='failed' AND box_retry_after <= ?)) ORDER BY fetched_at DESC LIMIT 1", [min_ms, now]).fetchone()
    return ("box", (r[0], r[1], bool(r[2]))) if r else None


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


def _bucket_counts(db: Any, table: str, prefix: str, extra: str, params: list, now: datetime) -> Dict[str, int]:
    """pending / waiting / needs_attention / done, from the row's own state.

    `failed` was doing three jobs at once - "waiting its turn", "the provider was
    down" and "this will never work" - so an operator could not tell them apart. The
    provider gate is deliberately not a bucket: a global condition shown as rows is
    OF-177 reproduced in the UI.
    """
    col = f"COALESCE({prefix}_status,'pending')"
    base = f"FROM {table} WHERE ({extra})"

    def count(condition: str, extra_params: list = None) -> int:
        return int(db.execute(f"SELECT count(*) {base} AND ({condition})",
                              list(params) + list(extra_params or [])).fetchone()[0])

    return {
        "pending": count(f"{col}='pending' OR ({col}='failed' AND "
                         f"({prefix}_retry_after IS NULL OR {prefix}_retry_after <= ?))", [now]),
        "waiting": count(f"{col}='failed' AND {prefix}_retry_after > ?", [now]),
        "needs_attention": count(f"{col}='terminal'"),
        "done": count(f"{col}='done'"),
    }


def queue_status(db: Any, cfg: Dict[str, Any]) -> Dict[str, Any]:
    ensure_columns(db)
    now = _now()
    min_ms = int(float(cfg.get("box_min_minutes") or 15) * 60000)
    one = lambda sql, p=None: db.execute(sql, p or []).fetchone()[0]
    short = f"content_state='complete' AND length(clean_text) BETWEEN 1 AND {SHORT_MAX} AND {STANDALONE.replace('?', '?')}"
    longp = f"content_state='complete' AND length(clean_text) > {SHORT_MAX} AND {STANDALONE}"
    return {
        "configured": llm.configured(cfg),
        "boxes": _bucket_counts(db, "transcripts", "box",
                                f"json_exists(chunk_spans,'$[0].method') AND COALESCE(last_cue_end_ms,0) >= {min_ms}", [], now),
        "short_posts": _bucket_counts(db, "tweets", "ai", short, [], now),
        "rejected_posts": {c: one("SELECT count(*) FROM tweets WHERE ai_class=?", [c]) for c in ("ad", "story")},
        "long_posts": _bucket_counts(db, "tweets", "ai", longp, [], now),
        "threads": _bucket_counts(db, "threads", "ai", "coverage_state='complete' AND json_array_length(members)>=2", [], now),
        # A bucket must describe the rows the picker will actually take. `articles`
        # filtered on `content_state='complete'` alone while `_long_candidates` also
        # requires 200 characters, so one short complete article sat as `pending`
        # forever: work the operator could see and no worker would ever do.
        "articles": _bucket_counts(db, "articles", "ai",
                                   "content_state='complete' AND length(COALESCE(NULLIF(text,''), raw_text, '')) >= 200",
                                   [], now),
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


def _resolve_llm_system_errors(db: Any, codes: Optional[List[str]] = None, item_ids: Optional[List[str]] = None) -> int:
    """Resolve drained or completed items in the universal system:llm error ledger."""
    try:
        from . import repository as _repository
    except ImportError:  # pragma: no cover
        from backend.tweet_intelligence import repository as _repository
    try:
        return _repository.resolve_system_errors(db, "llm", codes=codes, item_ids=item_ids)
    except Exception:
        return 0


def reconcile_llm_errors(db: Any, cfg: Dict[str, Any]) -> int:
    """Resolve system:llm errors once their layer/item has succeeded or drained."""
    resolved = 0
    try:
        st = queue_status(db, cfg)
    except Exception:
        return 0
    empty = lambda b: (b.get("pending", 0) == 0 and b.get("waiting", 0) == 0 and b.get("needs_attention", 0) == 0)
    if empty(st.get("short_posts", {})):
        resolved += _resolve_llm_system_errors(db, codes=["LLM_SHORT_TWEET_FAILED"])
    if all(empty(st.get(k, {})) for k in ("long_posts", "threads", "articles")):
        resolved += _resolve_llm_system_errors(db, codes=["LLM_DETAILED_BATCH_FAILED", "LLM_DETAILED_DESCRIPTION_FAILED"])
    if empty(st.get("boxes", {})):
        if st.get("transcripts_awaiting_semantic_rechunk", 0) == 0:
            resolved += _resolve_llm_system_errors(db, codes=["LLM_TOPIC_BOXES_FAILED"])
        else:
            try:
                from . import repository as _repository
            except ImportError:  # pragma: no cover
                from backend.tweet_intelligence import repository as _repository
            try:
                done_items = []
                for err in _repository.list_errors(db, run_id="system:llm"):
                    if not isinstance(err, dict) or err.get("resolved") or err.get("code") != "LLM_TOPIC_BOXES_FAILED":
                        continue
                    item = str(err.get("item_id") or "")
                    if item.startswith("youtube:"):
                        parts = item.split(":", 3)
                        if len(parts) == 4:
                            row = db.execute(
                                "SELECT box_status FROM transcripts WHERE video_id=? AND language=? AND is_generated=?",
                                [parts[1], parts[2], parts[3].lower() == "true"],
                            ).fetchone()
                            if not row or row[0] == "done":
                                done_items.append(item)
                if done_items:
                    resolved += _resolve_llm_system_errors(db, codes=["LLM_TOPIC_BOXES_FAILED"], item_ids=done_items)
            except Exception:
                pass
    return resolved


_ACTIVE_WORKERS: "weakref.WeakSet[QueueWorker]" = weakref.WeakSet()
_ACTIVE_WORKERS_LOCK = threading.Lock()


def wake_workers() -> int:
    """Wake any parked QueueWorker instances immediately (on ingest/requeue/settings change)."""
    with _ACTIVE_WORKERS_LOCK:
        workers = list(_ACTIVE_WORKERS)
    for worker in workers:
        worker.wake()
    return len(workers)


class QueueWorker(threading.Thread):
    """Single worker: new-content boxes > thread/article summaries > semantic backfill. Never touches ingest."""

    IDLE_WAIT_SECONDS = 900.0

    def __init__(self, db: Any, get_config: Callable, data_dir: Any, get_engine: Callable, post: Optional[Callable] = None):
        super().__init__(name="TI-LLMQueue", daemon=True)
        self.db, self.get_config, self.data_dir, self.get_engine, self.post = db, get_config, data_dir, get_engine, post
        self.stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._skip: set = set()
        self._last_sweep = time.monotonic()
        self._reconciled_idle = False
        with _ACTIVE_WORKERS_LOCK:
            _ACTIVE_WORKERS.add(self)

    def wake(self) -> None:
        self._wake_event.set()

    def stop(self) -> None:
        self.stop_event.set()
        self._wake_event.set()
        if self.is_alive() and threading.current_thread() is not self:
            self.join(timeout=2.0)

    def _idle_wait_seconds(self) -> float:
        gate = provider_gate()
        if gate.get("paused"):
            rem = float(gate.get("seconds_remaining") or 0)
            return min(self.IDLE_WAIT_SECONDS, max(5.0, rem))
        return self.IDLE_WAIT_SECONDS

    def run(self) -> None:
        try:
            ensure_columns(self.db)
        except Exception:
            logger.exception("Could not add derived columns; queue worker not started")
            return
        while not self.stop_event.is_set():
            if self.stop_event.is_set():
                break
            # Clear wake BEFORE scanning queues so an ingest mid-step is never lost.
            self._wake_event.clear()
            try:
                busy = self.step()
            except Exception:
                logger.exception("LLM queue step failed")
                busy = False
            if self.stop_event.is_set():
                break
            if busy:
                cfg = self.get_config().load_settings().get("llm", {})
                self.stop_event.wait(float(cfg.get("seconds_between_calls") or 2))
            else:
                self._wake_event.wait(self._idle_wait_seconds())

    def step(self) -> bool:
        db = _HeavyDb(self.db)
        cfg = {**llm.DEFAULT_LLM_SETTINGS, **(self.get_config().load_settings().get("llm") or {})}
        engine = self.get_engine()
        if llm.configured(cfg) and provider_gate()["paused"]:
            return False  # the provider is the problem; walking to the next row would just re-park it
        if time.monotonic() - self._last_sweep > 600:  # chunks changed since a box was built => box is stale
            self._last_sweep = time.monotonic()
            db.execute("UPDATE transcripts SET box_status=NULL, topic_boxes=NULL, box_sig=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_done_at=NULL "
                       "WHERE box_status='done' AND box_sig IS DISTINCT FROM md5(CAST(chunk_spans AS VARCHAR))")
        if llm.configured(cfg):
            job = next_llm_job(db, cfg)
            if job:
                self._reconciled_idle = False
                kind, key = job
                if kind == "box":
                    process_box(db, cfg, key, self.data_dir, self.post, engine)
                elif kind == "short":
                    process_short_batch(db, cfg, key, self.data_dir, engine, self.post)
                else:
                    process_long_batch(db, cfg, key, self.data_dir, engine, self.post)
                reconcile_llm_errors(db, cfg)
                return True
            if not self._reconciled_idle:
                reconcile_llm_errors(db, cfg)
                self._reconciled_idle = True
        if engine is not None and not getattr(engine, "degraded", False):
            job = next_catchup(db, self._skip)
            if job:
                self._reconciled_idle = False
                if not embed_catchup(db, engine, *job):
                    self._skip.add(job)
                return True
            key = next_backfill(db, self._skip)
            if key:
                self._reconciled_idle = False
                if not rechunk_transcript(db, engine, key):
                    self._skip.add(key)  # not possible now (or changed mid-pass); retried after restart
                return True
        return False
