"""HTTP endpoints for the AI understanding passes and the lifecycle of the queue worker.

Wire-up is ONE line in core.create_app (after the other routes):   llm_routes.register(app)
It wraps the app's existing lifespan so the worker starts after Core's startup and stops before shutdown.
All handlers are plain `def` (FastAPI runs them in its threadpool), so they never block the event loop.
"""
from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

try:
    from backend.tweet_intelligence import llm, llm_queue as Q
    from backend.tweet_intelligence.config import get_config_manager
except ImportError:  # pragma: no cover
    from tweet_intelligence import llm, llm_queue as Q
    from tweet_intelligence.config import get_config_manager


def _ok(data: Any) -> JSONResponse:
    return JSONResponse(jsonable_encoder({"ok": True, "data": data}))


def _err(code: str, message: str, status: int = 400, retryable: bool = False) -> JSONResponse:
    return JSONResponse(jsonable_encoder({"ok": False, "error": {"code": code, "message": message, "retryable": retryable, "action": ""}}),
                        status_code=status)


def register(app) -> None:
    def cfg_mgr():
        if getattr(app.state, "config", None) is None:
            app.state.config = get_config_manager()
        return app.state.config

    def llm_cfg() -> dict:
        return {**llm.DEFAULT_LLM_SETTINGS, **(cfg_mgr().load_settings().get("llm") or {})}

    def data_dir():
        return getattr(app.state, "data_dir", ".")

    def db():
        d = getattr(app.state, "db", None)
        if d is None:
            raise RuntimeError("Database is unavailable.")
        return d

    original = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(a):
        async with original(a) as state:
            worker = None
            if getattr(a.state, "db", None) is not None:
                worker = Q.QueueWorker(a.state.db, cfg_mgr, data_dir(), lambda: getattr(a.state, "embedding_engine", None))
                a.state.llm_worker = worker
                worker.start()
            try:
                yield state
            finally:
                if worker is not None:
                    worker.stop()

    app.router.lifespan_context = lifespan

    @app.get("/v1/llm/status")
    def llm_status():
        try:
            cfg = llm_cfg()
            worker = getattr(app.state, "llm_worker", None)
            errors = Q.tail_errors(data_dir(), 1)
            return _ok({"enabled": bool(cfg.get("enabled")), "api_key_set": bool(str(cfg.get("api_key", "")).strip()),
                        "configured": llm.configured(cfg), "worker_alive": bool(worker and worker.is_alive()),
                        "provider_gate": Q.provider_gate(),
                        "queue": Q.queue_status(db(), cfg), "last_error": errors[0] if errors else None})
        except Exception as exc:
            return _err("LLM_STATUS_FAILED", str(exc), 500, True)

    @app.post("/v1/llm/requeue")
    def llm_requeue(payload: dict):
        """Operator's way back from terminal: 'stopped asking until told otherwise', not deleted."""
        table = str((payload or {}).get("table") or "").strip()
        prefix = "box" if table == "transcripts" else "ai"
        if table not in ("tweets", "threads", "articles", "transcripts"):
            return _err("LLM_REQUEUE_TABLE_UNKNOWN", "Requeue needs one of: tweets, threads, articles, transcripts.")
        try:
            requeued = Q.requeue_terminal(db(), table, prefix, (payload or {}).get("key"))
            Q.wake_workers()
            return _ok({"table": table, "requeued": requeued})
        except Exception as exc:
            return _err("LLM_REQUEUE_FAILED", str(exc), 500, True)

    @app.post("/v1/llm/unpark")
    def llm_unpark(payload: dict = None):
        """Make every parked row due now, and clear a provider-wide pause.

        A park is a per-row durable backstop for a provider-wide limit. When the provider
        itself changes (the one-time Antigravity backfill), those timestamps and the gate
        would hold the backlog for hours for no reason, so the operator needs one action
        that clears them. Rows are not reset: only the wait is shortened.

        Batched: an UPDATE that rewrites hundreds of transcript rows at once exhausts the
        archive's memory limit, and the whole point is that it works on the big table.
        """
        now = datetime.now(timezone.utc)
        body = payload or {}
        limit = max(1, min(int(body.get("limit") or 40), 200))
        wanted = body.get("tables") or ["tweets", "threads", "articles", "transcripts"]
        counts = {}
        for table in [t for t in wanted if t in ("tweets", "threads", "articles", "transcripts")]:
            prefix = "box" if table == "transcripts" else "ai"
            rows = db().execute(f"UPDATE {table} SET {prefix}_retry_after=? WHERE rowid IN "
                                f"(SELECT rowid FROM {table} WHERE {prefix}_status='failed' "
                                f"AND {prefix}_retry_after > ? LIMIT {limit}) RETURNING 1",
                                [now, now]).fetchall()
            counts[table] = len(rows)
        Q.clear_provider_gate()
        Q.wake_workers()
        return _ok({"unparked": counts, "at": now.isoformat()})

    @app.get("/v1/llm/errors")
    def llm_errors(limit: int = 50):
        return _ok({"items": Q.tail_errors(data_dir(), limit)})

    @app.post("/v1/llm/test")
    def llm_test():
        """One real call with the saved settings, so the UI can show 'connected' or the exact failure."""
        cfg = llm_cfg()
        if not str(cfg.get("api_key", "")).strip():
            return _err("LLM_NOT_CONFIGURED", "Add an API key in Settings first.")
        try:
            text = llm.call_llm(cfg, "test", {}, prompt_override="Reply with the single word OK.")
            try:
                from backend.tweet_intelligence import repository as _repository
            except ImportError:  # pragma: no cover
                from tweet_intelligence import repository as _repository
            try:
                _repository.resolve_system_errors(db(), "llm", codes=["LLM_TEST_FAILED"])
            except Exception:
                pass
            return _ok({"success": True, "reply": text[:200]})
        except llm.LLMError as exc:
            Q.log_error(data_dir(), "test", "settings", str(exc), exc.status)
            return _ok({"success": False, "status": exc.status, "message": str(exc)})

    @app.get("/v1/rejected-posts")
    def rejected_posts(verdict: str = "all", limit: int = 50, offset: int = 0):
        """Posts the AI judged 'ad' or 'story' (hidden from agent manifests). For the extension's dedicated tab."""
        Q.ensure_columns(db())
        if verdict not in ("all", "ad", "story"):
            return _err("INVALID_VERDICT", "verdict must be all, ad, or story.")
        limit, offset = max(1, min(limit, 200)), max(0, offset)
        cond, params = ("ai_class IN ('ad','story')", []) if verdict == "all" else ("ai_class=?", [verdict])
        total = db().execute(f"SELECT count(*) FROM tweets WHERE {cond}", params).fetchone()[0]
        rows = db().execute(f"SELECT tweet_id, url, author_handle, author_name, posted_at, ai_class, ai_summary, clean_text FROM tweets WHERE {cond} "
                            "ORDER BY ai_done_at DESC NULLS LAST LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
        return _ok({"total": total, "items": [{"tweet_id": r[0], "url": r[1], "author_handle": r[2], "author_name": r[3], "posted_at": r[4],
                                               "verdict": r[5], "reason": r[6], "text": r[7]} for r in rows]})

    @app.post("/v1/rejected-posts/{tweet_id}/restore")
    def restore_post(tweet_id: str):
        """User override: make a rejected post visible to agents again (it then shows with a fallback description)."""
        Q.ensure_columns(db())
        got = db().execute("UPDATE tweets SET ai_class='keep', ai_summary=NULL, ai_facets=NULL, ai_embeddings=NULL, ai_spans=NULL, ai_status='done', "
                           "ai_done_at=? WHERE tweet_id=? AND ai_class IN ('ad','story') RETURNING tweet_id", [datetime.now(timezone.utc), tweet_id]).fetchall()
        return _ok({"restored": bool(got)}) if got else _err("NOT_REJECTED", f"Post '{tweet_id}' is not a rejected post.", 404)

    @app.post("/v1/topic-boxes/rebuild")
    def rebuild_boxes(payload: dict = None):
        """Delete Topic Boxes; the queue rebuilds them from stored chunks (no transcript data is touched).

        No body rebuilds every box. `{"video_ids": [...]}` rebuilds only those tracks, which
        is what repairs descriptions written by an older parser without re-asking the model
        for the whole archive.
        """
        try:
            ids = [str(v).strip() for v in ((payload or {}).get("video_ids") or []) if str(v).strip()]
            if not ids:
                return _ok({"boxes_wiped_for_transcripts": Q.wipe_boxes(db())})
            keys = db().execute(
                "SELECT video_id, language, is_generated FROM transcripts WHERE video_id IN (%s)"
                % ",".join("?" * len(ids)), ids).fetchall()
            return _ok({"boxes_wiped_for_transcripts": Q.wipe_boxes(db(), keys),
                        "video_ids": sorted({k[0] for k in keys})})
        except Exception as exc:
            return _err("REBUILD_FAILED", str(exc), 500, True)

    @app.get("/v1/videos/{video_id}/topic-boxes")
    def video_boxes(video_id: str):
        Q.ensure_columns(db())
        rows = db().execute("SELECT language, is_generated, chunk_spans, topic_boxes, box_status, "
                            "box_sig IS NOT DISTINCT FROM md5(CAST(chunk_spans AS VARCHAR)) FROM transcripts WHERE video_id=?", [video_id]).fetchall()
        if not rows:
            return _err("TRANSCRIPT_NOT_FOUND", f"No transcript for '{video_id}'.", 404)
        tracks = []
        for lang, gen, spans, boxes, status, valid in rows:
            spans = json.loads(spans) if isinstance(spans, str) else (spans or [])
            doc = json.loads(boxes) if isinstance(boxes, str) else boxes
            out = []
            for b in ((doc or {}).get("boxes") or []) if valid else []:
                ids = [i for i in b["chunks"] if i < len(spans)]
                out.append({"id": b["id"], "description": b["description"], "unclassified": b.get("unclassified", False),
                            "chunk_ids": ids, "est_tokens": sum(len(spans[i].get("text", "")) for i in ids) // 4,
                            "ranges_ms": [[spans[a].get("start_ms"), spans[b2].get("end_ms")] for a, b2 in _runs(ids)]})
            tracks.append({"language": lang, "is_generated": gen, "status": status or "pending", "chunk_count": len(spans), "boxes": out})
        return _ok({"video_id": video_id, "tracks": tracks})


def _runs(idx):
    out = []
    for i in sorted(set(idx)):
        if out and i == out[-1][1] + 1:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out
