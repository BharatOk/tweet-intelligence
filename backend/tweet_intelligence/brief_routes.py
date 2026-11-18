"""HTTP surface for the daily brief.

Wire-up is ONE line in core.create_app:   brief_routes.register(app)

`GET /v1/brief?hours=24` returns the gathered sections plus the rendered text.
The plain edition is always available; the written edition appears when the LLM
layer is configured and answers. A provider failure downgrades the brief, it
never fails the request.
"""
from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

try:
    from backend.tweet_intelligence import brief, llm
    from backend.tweet_intelligence.config import get_config_manager
except ImportError:  # pragma: no cover
    from tweet_intelligence import brief, llm
    from tweet_intelligence.config import get_config_manager


def _ok(data: Any) -> JSONResponse:
    return JSONResponse(jsonable_encoder({"ok": True, "data": data}))


def _err(code: str, message: str, status: int = 400) -> JSONResponse:
    return JSONResponse(jsonable_encoder({"ok": False, "error": {"code": code, "message": message,
                                                                "retryable": False, "action": ""}}),
                        status_code=status)


def register(app) -> None:
    def cfg_mgr():
        if getattr(app.state, "config", None) is None:
            app.state.config = get_config_manager()
        return app.state.config

    def llm_cfg():
        return {**llm.DEFAULT_LLM_SETTINGS, **(cfg_mgr().load_settings().get("llm") or {})}

    def db():
        d = getattr(app.state, "db", None)
        if d is None:
            raise RuntimeError("Database is unavailable.")
        return d

    @app.get("/v1/brief")
    def get_brief(hours: int = brief.DEFAULT_HOURS, write: bool = True):
        """The morning pass. `write=false` returns only the deterministic edition."""
        try:
            result = brief.compose(db(), llm_cfg() if write else None, hours)
        except Exception as exc:
            return _err("BRIEF_FAILED", str(exc), 500)
        return _ok(result)
