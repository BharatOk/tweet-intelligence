"""Loopback HTTP API service for Tweet Intelligence.

Binds to 127.0.0.1:3010.
Enforces 128 KiB request size boundary on ingestion endpoints,
manages staged content assembly and SHA-256 validation,
guarantees atomic commit before acknowledgement,
and provides durable fallback error logging.
"""

import base64
import asyncio
from contextlib import asynccontextmanager, nullcontext
from datetime import datetime, timezone, timedelta
import hashlib
import json
import logging
import math
import time
import threading
import os
from pathlib import Path
import re
from time import perf_counter
from urllib.parse import urlsplit
from copy import deepcopy
from typing import Any, Dict, List, Optional
import uuid

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status, BackgroundTasks
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from backend.tweet_intelligence.paths import DATA_DIR, DB_PATH, project_path
from backend.tweet_intelligence.config import ConfigManager, get_config_manager
from backend.tweet_intelligence.storage_guard import IngestionDiskGuard, IngestionDiskUnavailable
from backend.tweet_intelligence.db_owner import (
    DatabaseBackupError,
    DatabaseError,
    DatabaseLockError,
    DatabaseOwner,
)
from backend.tweet_intelligence import repository
try:
    from backend.tweet_intelligence import channels, rss, youtube_worker, transcripts, scheduler, search, diagnostics, maintenance
except ImportError:
    from tweet_intelligence import channels, rss, youtube_worker, transcripts, scheduler, search, diagnostics, maintenance
try:
    from backend.tweet_intelligence.vector_index import get_index as get_chunk_index
except ImportError:  # pragma: no cover - installed layout
    from tweet_intelligence.vector_index import get_index as get_chunk_index

logger = logging.getLogger("tweet_intelligence.core")

MAX_REQUEST_BYTES = 131072  # 128 KiB


# ----------------------------------------------------------------------
# Envelopes and Exceptions
# ----------------------------------------------------------------------


from fastapi.encoders import jsonable_encoder


def success_response(data: Any, status_code: int = status.HTTP_200_OK) -> JSONResponse:
    """Return standard success response envelope."""
    encoded = jsonable_encoder({"ok": True, "data": data})
    return JSONResponse(status_code=status_code, content=encoded)


def error_response(
    code: str,
    message: str,
    retryable: bool = False,
    action: str = "",
    status_code: int = status.HTTP_400_BAD_REQUEST,
    details: Optional[Any] = None,
) -> JSONResponse:
    """Return standard failure error envelope."""
    payload = {
        "ok": False,
        "error": {
            "code": code,
            "message": message,
            "retryable": retryable,
            "action": action,
        },
    }
    if details is not None:
        payload["error"]["details"] = details
    encoded = jsonable_encoder(payload)
    return JSONResponse(status_code=status_code, content=encoded)


# ----------------------------------------------------------------------
# Read-only stale-error derivation (D-104 / OF-195)
# ----------------------------------------------------------------------


def _live_error_run_ids(active_runs=None, latest_by_source=None):
    """Run ids whose errors are 'live' right now - derived, never written.

    Mirrors /v1/status exactly: for each data source the active runs win; when
    a source has none, that source's latest run is used. Sentinel
    ``system:<facet>`` buckets are never active/latest, so they correctly land
    outside this set. Pure derivation from rows already read from the DB.
    """
    latest_by_source = latest_by_source or {}
    live = set()
    for source in ("x", "youtube"):
        src_active = [r for r in (active_runs or []) if r.get("source") in (source, "all")]
        if src_active:
            # A malformed active run with no run_id must never enter the set:
            # otherwise every row with a missing run_id looks falsely live.
            live.update(r.get("run_id") for r in src_active if r.get("run_id") is not None)
        elif latest_by_source.get(source) and latest_by_source[source].get("run_id") is not None:
            live.add(latest_by_source[source].get("run_id"))
    return live


def _error_is_stale(err, live_ids, fallback_run_id=None):
    """Unresolved and not on an active/latest run = historical-but-unresolved.

    ``live_ids=None`` means the derivation could not be completed; in that case
    nothing is marked stale so a possibly-live defect is never hidden.
    Sentinel ``system:<facet>`` rows are never stale: a fresh facet failure
    (e.g. an LLM rate-limit mid-run) is genuinely live but has no run linkage,
    so calling it "Stale — no live activity" would be factually false (D-104).
    """
    if not isinstance(err, dict) or err.get("resolved", False) or live_ids is None:
        return False
    run_id = err.get("run_id") or fallback_run_id
    if isinstance(run_id, str) and run_id.startswith("system:"):
        return False
    return run_id not in live_ids


class _LocalOnlyMiddleware:
    """Keep HTTP and streaming transports within the local trust boundary."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'http':
            headers = {k.decode('latin-1').lower(): v.decode('latin-1') for k, v in scope['headers']}
            try:
                host = urlsplit('//' + headers.get('host', '')).hostname
                origin = headers.get('origin')
                parsed = urlsplit(origin) if origin is not None else None
                allowed = {'127.0.0.1', 'localhost', '::1', 'testserver'}
                trusted_origin = (origin is None or origin == 'chrome-extension://abcckjflghfoiodbijgppbkfbojalidk'
                    or (parsed.scheme == 'http' and parsed.hostname in allowed
                        and parsed.netloc == headers.get('host')))
                forbidden = host not in allowed or not trusted_origin
            except ValueError:
                forbidden = True
            if forbidden:
                await error_response('FORBIDDEN_ORIGIN', 'Only local clients and the registered extension may call Core.', status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


class PayloadTooLargeError(Exception):
    """Raised when incoming request body exceeds 128 KiB limit."""
    pass


# ----------------------------------------------------------------------
# Fallback Error Logger
# ----------------------------------------------------------------------


def log_error(
    db: Any,
    run_id: Optional[str],
    error_obj: Dict[str, Any],
    errors_log_path: Path | str = DATA_DIR / "errors.log",
) -> None:
    """Durable fallback error logger.

    Appends error object to runs.errors JSON. If database write fails or DB is locked,
    falls back immediately to appending plain text entry to data/errors.log.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    normalized = {
        "source": error_obj.get("source", "core"),
        "code": error_obj.get("code", "INTERNAL_ERROR"),
        "message": error_obj.get("message", "An unexpected error occurred"),
        "action": error_obj.get("action", "Check logs and retry"),
        "technical_context": error_obj.get("technical_context", ""),
        "retryable": bool(error_obj.get("retryable", False)),
        "first_seen_at": error_obj.get("first_seen_at") or now_iso,
        "last_seen_at": error_obj.get("last_seen_at") or now_iso,
        "resolved": bool(error_obj.get("resolved", False)),
    }
    if "stage" in error_obj:
        normalized["stage"] = error_obj["stage"]
    if "item_url" in error_obj:
        normalized["item_url"] = error_obj["item_url"]
    if "item_id" in error_obj:
        normalized["item_id"] = error_obj["item_id"]
    if "item_key" in error_obj:
        normalized["item_key"] = error_obj["item_key"]
    if "retry_after" in error_obj:
        normalized["retry_after"] = error_obj["retry_after"]

    db_success = False
    if db is not None and run_id:
        try:
            repository.append_run_error(db, run_id, normalized)
            db_success = True
        except Exception:
            db_success = False

    # D-104: no silent failure. If the run append failed or there is no run_id,
    # mirror into the universal sentinel ledger so /v1/errors, the UI errors
    # screen, and MCP errors() can see it. Never double-record a successful
    # run-scoped append (that is already visible via list_errors).
    if not db_success and db is not None:
        try:
            facet = str(normalized.get("source") or "core")
            repository.record_error(db, dict(normalized), facet=facet)
            db_success = True
        except Exception:
            db_success = False

    if not db_success:
        log_path = Path(errors_log_path)
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_line = (
                f"[{now_iso}] [run_id: {run_id or 'none'}] [source: {normalized['source']}] "
                f"[{normalized['code']}] {normalized['message']} | "
                f"action: {normalized['action']} | context: {normalized['technical_context']}\n"
            )
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception:
            pass


# ----------------------------------------------------------------------
# Request Bounds Guard
# ----------------------------------------------------------------------


async def verify_bounded_body(request: Request) -> bytes:
    """Validate that request body does not exceed 128 KiB (131072 bytes) before parsing."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                raise PayloadTooLargeError(
                    f"Request body exceeds 128 KiB limit ({MAX_REQUEST_BYTES} bytes)"
                )
        except ValueError:
            pass

    body = await request.body()
    if len(body) > MAX_REQUEST_BYTES:
        raise PayloadTooLargeError(
            f"Request body exceeds 128 KiB limit ({MAX_REQUEST_BYTES} bytes)"
        )
    return body


# ----------------------------------------------------------------------
# Application Factory and Lifecycle
# ----------------------------------------------------------------------

WARM_FLOOR_BYTES = 1024 ** 3      # the build needs ~400 MB; below 1 GB free the machine is already paging
WARM_WAIT_SECONDS = 1800.0        # keep waiting through a drain, then give up until the next start
WARM_STEP_SECONDS = 30.0


def warm_chunk_index(db: Any, stop_event: Any = None, free_bytes: Any = None,
                     wait_seconds: float = WARM_WAIT_SECONDS) -> bool:
    """Build the chunk index once, off the request path, when memory allows.

    Measured 2026-11-18: the first search after a Core start paid a 22 s cold build
    on top of its own work (30.3 s end to end) while the extension aborts a search at
    30 s, so that search returned a timeout instead of results. The same build at
    startup is the same work at a moment when nobody is waiting for it.

    It waits for memory rather than taking it from an active drain: the build holds
    roughly 400 MB, and a host with under a gigabyte free is already paging.
    """
    free_bytes = free_bytes or maintenance.free_memory_bytes
    deadline = time.monotonic() + max(0.0, wait_seconds)
    announced = False
    while True:
        if stop_event is not None and stop_event.is_set():
            return False
        free = free_bytes()
        if free is None or free >= WARM_FLOOR_BYTES:
            break
        if time.monotonic() >= deadline:
            logger.info("Chunk index warm skipped: %.2f GB free is below the %.2f GB floor",
                        free / (1024 ** 3), WARM_FLOOR_BYTES / (1024 ** 3))
            return False
        if not announced:
            logger.info("Chunk index warm waiting: %.2f GB free is below the %.2f GB floor",
                        free / (1024 ** 3), WARM_FLOOR_BYTES / (1024 ** 3))
            announced = True
        time.sleep(min(WARM_STEP_SECONDS, max(0.0, deadline - time.monotonic())))
    try:
        get_chunk_index(db).snapshot(db, max_age=0)
    except Exception as exc:
        logger.warning("Startup chunk index warm failed: %s: %s", type(exc).__name__, exc)
        return False
    logger.info("Chunk index warmed at startup")
    return True


def _start_index_warm(app: FastAPI) -> None:
    threading.Thread(target=warm_chunk_index, args=(app.state.db, app.state.shutdown_event),
                     name="chunk-index-warm", daemon=True).start()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: ensure staging directory exists and resources initialized."""
    staging_dir = Path(getattr(app.state, "staging_dir", DATA_DIR / "staging"))
    staging_dir.mkdir(parents=True, exist_ok=True)

    # If db is not already assigned to app.state, create default owner
    if not hasattr(app.state, "db") or app.state.db is None:
        owner = None
        try:
            owner = DatabaseOwner(DB_PATH)
            owner.init_schema()
            app.state.db = owner
            app.state.owns_db = True
        except Exception:
            logger.exception("Failed to initialize DuckDB owner at data/tweet_intelligence.duckdb")
            if owner is not None:
                try:
                    owner.close()
                except Exception:
                    pass
            app.state.db = None
            app.state.owns_db = False

    if app.state.db is not None:
        repaired_threads = repository.invalidate_invalid_thread_claims(app.state.db)
        if repaired_threads:
            logger.warning('Reclassified invalid insertion-order thread claims: %s', repaired_threads)
        try:
            from backend.tweet_intelligence import mcp_server
            mcp_server.set_active_db(app.state.db)
        except Exception:
            try:
                from tweet_intelligence import mcp_server
                mcp_server.set_active_db(app.state.db)
            except Exception:
                pass
        # Warm the in-memory research index at startup (optional, avoids a slow first query).
        try:
            from backend.tweet_intelligence import mcp_research_tools
            mcp_research_tools.warm_index(app.state.db)
        except Exception:
            try:
                from tweet_intelligence import mcp_research_tools
                mcp_research_tools.warm_index(app.state.db)
            except Exception:
                pass

    if not hasattr(app.state, "config") or app.state.config is None:
        app.state.config = get_config_manager(DATA_DIR / "settings.json")

    # Initialize SchedulerManager and recover interrupted runs on startup
    if not hasattr(app.state, "scheduler") or app.state.scheduler is None:
        app.state.scheduler = scheduler.SchedulerManager(
            db_owner=app.state.db, config=app.state.config
        )

    if app.state.db is not None:
        try:
            app.state.scheduler.recover_interrupted_runs(app.state.db)
        except Exception:
            pass
        # Derived columns belong to startup, not to the first request: the LLM
        # worker's ALTER burst used to land right after the app began serving
        # and made the first status/run read answer STORAGE_BUSY.
        try:
            try:
                from backend.tweet_intelligence import llm_queue
            except ImportError:
                from tweet_intelligence import llm_queue
            llm_queue.ensure_columns(app.state.db)
        except Exception:
            logger.exception("Could not add derived columns before serving requests")

    # Initialize EmbeddingEngine on startup (fixes F1)
    if not hasattr(app.state, "embedding_engine") or app.state.embedding_engine is None:
        try:
            try:
                from backend.tweet_intelligence import search
            except ImportError:
                from tweet_intelligence import search
            app.state.embedding_engine = search.get_default_engine()
        except Exception as exc:
            logger.warning("Failed to initialize EmbeddingEngine in lifespan: %s", exc)

    if getattr(app.state, "owns_db", False) and app.state.db is not None:
        def daily_backup():
            settings = app.state.config.load_settings()
            storage = settings.get('storage') or {}
            try:
                return maintenance.backup_if_due(app.state.db, app.state.backup_dir,
                    max_backups=storage.get('max_backups', 7),
                    tz_name=(settings.get('schedule') or {}).get('timezone', 'America/New_York'))
            except Exception as exc:
                log_error(app.state.db, None, {'code':'DAILY_BACKUP_FAILED', 'message':str(exc),
                    'retryable':True, 'action':'Check Diagnostics, disk space and backup permissions.'}, app.state.errors_log_path)
                raise
        app.state.scheduler.start_background_runner(app.state.youtube_pipeline, backup_func=daily_backup)

    app.state.shutdown_event.clear()
    # Tier 1 cloud X sync: pull-only background loop (never blocks startup;
    # offline/feed failures are contained inside x_cloud_sync).
    if getattr(app.state, "owns_db", False) and app.state.db is not None:
        try:
            try:
                from backend.tweet_intelligence import x_cloud_sync
            except ImportError:
                from tweet_intelligence import x_cloud_sync
            x_cloud_sync.start_background_sync(
                app.state.db,
                settings_provider=lambda: app.state.config.load_settings(),
                shutdown_event=app.state.shutdown_event,
            )
        except Exception:
            logger.exception("Cloud X sync loop failed to start")
    if getattr(app.state, "owns_db", False) and app.state.db is not None:
        _start_index_warm(app)
    try:
        yield
    finally:
        app.state.shutdown_event.set()

        def drain_producers():
            sched = getattr(app.state, "scheduler", None)
            drained = sched is None or sched.stop_background_runner()
            with app.state.youtube_condition:
                jobs_drained = app.state.youtube_condition.wait_for(
                    lambda: app.state.active_youtube_jobs == 0, timeout=5.0,
                )
            return drained and jobs_drained

        if not await run_in_threadpool(drain_producers):
            raise RuntimeError("Background producers have not stopped; database owner remains open.")
        if getattr(app.state, "owns_db", False) and app.state.db is not None:
            app.state.db.close()


def _youtube_cooldown(db: Any) -> Optional[datetime]:
    row = db.execute("SELECT MAX(retry_after) FROM runs WHERE source='youtube' AND retry_after > ?",
                     [datetime.now(timezone.utc)]).fetchone()
    return row[0] if row else None


def shorts_allowed(channel: Dict[str, Any], policy: Dict[str, Any]) -> bool:
    """Whether Shorts may be ingested: channel preference AND policy preference."""
    return bool(channel.get('include_shorts', True) and policy.get('include_shorts', True))


def archived_live_allowed(channel: Dict[str, Any], policy: Dict[str, Any]) -> bool:
    """Whether archived live streams may be ingested.

    Two independent switches, at two levels, and all of them must agree: the
    channel's own `include_live`/`include_archived_live`, and the policy's. The
    policy-level `include_archived_live` used to be written by settings but read
    by nothing, so turning it off changed nothing - a saved setting that did not
    exist in behaviour. It is honoured here, and it defaults on, so no existing
    configuration changes.
    """
    return bool(channel.get('include_live', True) and channel.get('include_archived_live', True)
                and policy.get('include_live', True) and policy.get('include_archived_live', True))


def run_youtube_pipeline(
    db: Any,
    run_id: Optional[str] = None,
    channel_ids: Optional[List[str]] = None,
    timeout_per_video: int = 120,
    max_videos_per_channel: Optional[int] = None,
    _progress_base: Optional[Dict[str, Any]] = None,
    video_ids: Optional[List[str]] = None,
    *,
    config_manager: Optional[ConfigManager] = None,
    embedding_engine: Any = None,
    staging_dir: Optional[Path] = None,
    should_stop: Any = None,
) -> Dict[str, Any]:
    """Execute YouTube pipeline: RSS discovery + isolated subprocess transcript fetching.

    - Syncs Atom RSS feed for target channels.
    - Discovers new videos and records them in DuckDB.
    - Spawns isolated subprocess worker per pending video with strict timeout (Gate 15, 16).
    - Commits staged transcripts to DuckDB via core DB owner without title overwrite.
    """
    from . import youtube_retries
    if should_stop is not None and should_stop():
        raise scheduler.RunShutdown()
    config = config_manager if config_manager is not None else get_config_manager()
    owner_path = getattr(db, "db_path", None)
    data_dir = Path(owner_path).parent if owner_path and str(owner_path) != ":memory:" else project_path(config.load_settings().get("storage", {}).get("data_dir", "data"))
    disk_guard = IngestionDiskGuard(data_dir, config)
    disk_guard.require_space()
    if max_videos_per_channel is None:
        max_videos_per_channel = _configured_max_videos_per_channel(config)
    channel_policy = config.load_settings().get("channels", {})
    bootstrap_days = int(channel_policy.get("auto_discovery_days", 7))
    finalize_channels = []
    if channel_ids is not None:
        target_channels = []
        for cid in channel_ids:
            c = repository.get_channel(db, cid)
            if not c:
                continue
            finalize_channels.append(c)
            if c.get("enabled"):
                target_channels.append(c)
    else:
        target_channels = channels.list_channels(db, enabled_only=True)
        # Keep disabled-channel status honest on full syncs (D-085/D-086): no
        # transcript retries, but stale "pending work" messaging must be reconciled.
        finalize_channels = channels.list_channels(db, enabled_only=False)

    feed_results = []
    gaps_detected: List[str] = []
    transcripts_completed = 0
    transcripts_failed = 0
    indexing_errors = []

    def source_warning(channel_id, code, message):
        error = {'source':'youtube', 'code':code, 'message':message,
                 'item_id':channel_id, 'resolved':False}
        indexing_errors.append(error)
        if run_id:
            repository.append_run_error(db, run_id, error)

    def can_continue() -> bool:
        if should_stop is not None and should_stop():
            raise scheduler.RunShutdown()
        if not run_id:
            return True
        while True:
            if should_stop is not None and should_stop():
                raise scheduler.RunShutdown()
            run = repository.get_run(db, run_id) or {}
            if run.get("status") == "paused":
                time.sleep(0.25)
                continue
            return run.get("status") == "running"

    def persist_progress() -> None:
        if run_id:
            repository.update_manual_youtube_progress(
                db,
                run_id,
                {
                    "channels_synced": len(feed_results) + (_progress_base or {}).get("channels_synced", 0),
                    "gaps_detected": list(dict.fromkeys((_progress_base or {}).get("gaps_detected", []) + gaps_detected)),
                    "transcripts_completed": transcripts_completed + (_progress_base or {}).get("transcripts_completed", 0),
                    "transcripts_failed": transcripts_failed + (_progress_base or {}).get("transcripts_failed", 0),
                },
            )

    persist_progress()
    for chan in target_channels:
        if not can_continue():
            break
        cid = chan["channel_id"]
        repository._execute(db, "UPDATE youtube_channels SET status='running', last_attempt_at=? WHERE channel_id=?", [datetime.now(timezone.utc),cid])
        try:
            feed_res = rss.sync_channel_feed(db, cid, max_videos=max_videos_per_channel,
                                             bootstrap_days=bootstrap_days, policy=channel_policy)
            repository._execute(db,"UPDATE youtube_channels SET retry_attempts=0,retry_after=NULL WHERE channel_id=?",[cid])
            feed_results.append(feed_res)
            if feed_res.get('warnings'):
                source_warning(cid, 'DISCOVERY_PARTIAL', '; '.join(feed_res['warnings']))
            else:
                for code in ('RSS_SYNC_FAILED', 'DISCOVERY_PARTIAL'):
                    repository.resolve_matching_errors(db, item_id=cid, source='youtube', error_code=code)
            persist_progress()
        except Exception as exc:
            youtube_retries.schedule_retry(db,cid,"failed",channel=True)
            source_warning(cid, 'RSS_SYNC_FAILED', f'Channel {cid} feed sync failed: {exc}')

    # Track any window gaps detected
    gaps_detected = [res["channel_id"] for res in feed_results if res.get("gap_detected")]
    persist_progress()
    if gaps_detected and run_id:
        for gid in gaps_detected:
            repository.append_run_error(
                db,
                run_id,
                {
                    "source": "youtube",
                    "code": "WINDOW_GAP_DETECTED",
                    "message": f"Window gap detected for channel {gid}: feed drifted past last_checked_at with no overlapping video.",
                    "item_id": gid,
                    "resolved": False,
                },
            )

    # Preserve previously pending videos across runs while applying the cap per channel.
    pending_channel_ids = list(dict.fromkeys(chan["channel_id"] for chan in target_channels))

    pending_videos = []
    for channel_id in pending_channel_ids:
        discovered_ids = [video['video_id'] for feed in feed_results
                          if feed.get('channel_id') == channel_id for video in feed.get('videos', [])]
        priority = ('CASE WHEN video_id IN (' + ','.join('?' for _ in discovered_ids) + ') THEN 0 ELSE 1 END, ') if discovered_ids else ''
        channel = repository.get_channel(db, channel_id) or {}
        excluded = ['live_pending']
        if not shorts_allowed(channel, channel_policy):
            excluded.append('short')
        if not archived_live_allowed(channel, channel_policy):
            excluded.append('archived_live')
        require_known_kind = len(excluded) > 1
        now_utc = datetime.now(timezone.utc)
        backoff_sql = "AND NOT (COALESCE(transcript_error, '') LIKE 'LIVE_EVENT_PENDING%' AND retry_after > ?) " if video_ids is None else ""
        backoff_params = [now_utc] if video_ids is None else []
        unknown_rows = repository._execute(db,
            "SELECT video_id, channel_id, title, url, content_kind FROM videos "
            "WHERE transcript_status='pending' AND channel_id=? AND content_kind IS NULL " +
            backoff_sql +
            ("AND video_id IN (" + ','.join('?' for _ in video_ids) + ") " if video_ids else ("AND FALSE " if video_ids == [] else "")) +
            "ORDER BY " + priority + "published_at DESC, discovered_at DESC LIMIT ?",
            [channel_id, *backoff_params, *(video_ids or []), *discovered_ids, max_videos_per_channel]).fetchall()
        classified_unknown = 0
        for row in unknown_rows:
            vid, cid, title, url, _kind = row[0], row[1], row[2], row[3], row[4]
            classified = rss.fetch_video_content_kind(vid)
            if classified:
                repository.upsert_video(db, {
                    'video_id': vid, 'channel_id': cid, 'title': title or vid, 'url': url,
                    'transcript_status': 'pending', 'content_kind': classified,
                })
                classified_unknown += 1
        # Policy-excluded pending rows are not actionable transcript work. Mark them
        # terminally as unavailable with explicit policy reason so channel status
        # reflects real work only (schema CHECK allows 'unavailable').
        policy_excluded = [k for k in excluded if k != 'live_pending']
        if policy_excluded:
            repository._execute(
                db,
                "UPDATE videos SET transcript_status='unavailable', "
                "transcript_error=CASE WHEN content_kind='short' THEN 'EXCLUDED_BY_POLICY: shorts disabled.' "
                "WHEN content_kind='archived_live' THEN 'EXCLUDED_BY_POLICY: archived live disabled.' "
                "ELSE 'EXCLUDED_BY_POLICY: channel policy.' END, retry_attempts=0, retry_after=NULL "
                "WHERE transcript_status='pending' AND channel_id=? AND content_kind IN (" + ','.join('?' for _ in policy_excluded) + ") " +
                ("AND video_id IN (" + ','.join('?' for _ in video_ids) + ")" if video_ids else ("AND FALSE" if video_ids == [] else "")),
                [channel_id, *policy_excluded, *(video_ids or [])],
            )
        unknown = repository._execute(db,
            "SELECT count(*) FROM videos WHERE transcript_status='pending' AND channel_id=? AND content_kind IS NULL " +
            ("AND video_id IN (" + ','.join('?' for _ in video_ids) + ")" if video_ids else ("AND FALSE" if video_ids == [] else "")),
            [channel_id, *(video_ids or [])]).fetchone()[0]
        if require_known_kind and unknown:
            source_warning(channel_id, 'YOUTUBE_CLASSIFICATION_UNKNOWN',
                f'Video type is unverified for {unknown} pending source(s); retained until Shorts/live policy can be enforced.')
        else:
            repository.resolve_matching_errors(db, item_id=channel_id, source='youtube', error_code='YOUTUBE_CLASSIFICATION_UNKNOWN')
        res = repository._execute(
            db,
            "SELECT video_id, channel_id, title, url FROM videos "
            "WHERE transcript_status = 'pending' AND channel_id = ? " +
            backoff_sql +
            ("AND video_id IN (" + ",".join("?" for _ in video_ids) + ") " if video_ids else ("AND FALSE " if video_ids == [] else "")) +
            "AND (content_kind IS NULL OR content_kind NOT IN (" + ','.join('?' for _ in excluded) + ")) "
            + ("AND content_kind IS NOT NULL " if require_known_kind else "") +
            "ORDER BY " + priority + "published_at DESC, discovered_at DESC LIMIT ?",
            [channel_id, *backoff_params, *(video_ids or []), *excluded, *discovered_ids, max_videos_per_channel],
        )
        pending_videos.extend(res.fetchall())
        if classified_unknown:
            logger.info("[youtube] classified %d previously unknown-kind pending video(s) for channel %s.", classified_unknown, channel_id)

    cooldown = _youtube_cooldown(db)
    if pending_videos and cooldown:
        if run_id:
            repository.append_run_error(db, run_id, {
                'source':'youtube', 'code':'YOUTUBE_SOURCE_COOLDOWN',
                'message':f'YouTube transcript fetching is paused until {cooldown.isoformat()} after a source block.',
                'resolved':False, 'retryable':True, 'retry_after':cooldown.isoformat(),
            })
        pending_videos = []

    for v_row in pending_videos:
        if not can_continue():
            break
        vid_id = v_row[0]
        c_id = v_row[1]
        v_title = v_row[2] or f"Video {vid_id}"
        v_url = v_row[3] or f"https://www.youtube.com/watch?v={vid_id}"

        chan_data = repository.get_channel(db, c_id) or {}
        if not chan_data.get("enabled"):
            continue
        kind = (repository.get_video(db, vid_id) or {}).get('content_kind')
        if kind is None and not (shorts_allowed(chan_data, channel_policy)
                and archived_live_allowed(chan_data, channel_policy)):
            source_warning(c_id, 'YOUTUBE_CLASSIFICATION_UNKNOWN', 'Video type is unverified; source retained pending classification.')
            continue
        if kind == 'live_pending':
            continue  # Retain metadata until the broadcast becomes a verified replay.
        if kind == 'short' and not shorts_allowed(chan_data, channel_policy):
            continue
        if kind == 'archived_live' and not archived_live_allowed(chan_data, channel_policy):
            continue
        langs = chan_data.get("preferred_languages") or ["en"]
        if isinstance(langs, str):
            try:
                langs = json.loads(langs)
            except Exception:
                langs = ["en"]

        disk_guard.require_space()

        # Mark fetching while preserving authentic RSS title
        repository.upsert_video(
            db,
            {
                "video_id": vid_id,
                "channel_id": c_id,
                "url": v_url,
                "title": v_title,
                "transcript_status": "fetching",
                "last_attempt_at": datetime.now(timezone.utc),
            },
        )

        # Run isolated subprocess worker with strict timeout
        def fetch_cancelled() -> bool:
            if should_stop is not None and should_stop():
                return True
            run_stopped = run_id and (repository.get_run(db, run_id) or {}).get('status') not in ('running', 'paused')
            return bool(run_stopped or not (repository.get_channel(db, c_id) or {}).get('enabled'))

        transcript_staging = Path(staging_dir) if staging_dir is not None else data_dir / "staging" / "youtube"
        res_data = youtube_worker.fetch_video_transcript(
            vid_id, languages=langs, timeout=timeout_per_video, should_cancel=fetch_cancelled, staging_dir=transcript_staging,
        )
        if not can_continue() or not (repository.get_channel(db, c_id) or {}).get("enabled"):
            repository._execute(db, "UPDATE videos SET transcript_status = 'pending' WHERE video_id = ? AND transcript_status = 'fetching'", [vid_id])
            if not can_continue():
                break
            continue
        st = res_data.get("status", "failed")

        if st == "complete":
            try:
                youtube_worker.validate_complete_payload(res_data, vid_id)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                st = 'failed'
                res_data = {'status':st, 'error':str(exc),
                            'error_code':'INVALID_TRANSCRIPT_PAYLOAD', 'stage':'validate_staged_data'}

        if st == "complete":
            # Core DB owner commits staged transcript to DuckDB with embeddings
            full_text = res_data.get("text", "")
            cues = res_data.get("cues", [])
            embs, spans, m_name = [], [], "all-MiniLM-L6-v2"
            try:
                try:
                    from backend.tweet_intelligence import search
                except ImportError:
                    from tweet_intelligence import search
                embs, spans, m_name = search.generate_content_embeddings(full_text, cues=cues, engine=embedding_engine)
            except Exception as exc:
                logger.warning("Transcript embedding generation failed for %s: %s", vid_id, exc)

            t_payload = {
                "video_id": vid_id,
                "language": res_data.get("language", "en"),
                "is_generated": res_data.get("is_generated", False),
                "text": full_text,
                "cues": cues,
                "raw_cues": res_data.get("raw_cues", []),
                "content_sha256": res_data.get("content_sha256", ""),
                "source_cue_count": res_data.get("source_cue_count", 0),
                "last_cue_end_ms": res_data.get("last_cue_end_ms", 0),
                "content_state": "complete",
                "embeddings": embs,
                "chunk_spans": spans,
                "model_name": m_name,
            }
            # Embedding can outlast Stop/disable. Serialize the final decision
            # and writes with those controls, never waiting while holding DB.
            committed = False
            while can_continue():
                with db.transaction() as conn:
                    if fetch_cancelled():
                        break
                    if run_id and (repository.get_run(conn, run_id) or {}).get('status') == 'paused':
                        continue
                    try:
                        disk_guard.require_space()
                    except IngestionDiskUnavailable:
                        repository._execute(conn, "UPDATE videos SET transcript_status = 'pending' WHERE video_id = ? AND transcript_status = 'fetching'", [vid_id])
                        raise
                    # The owner context serializes controls; SQL transaction on
                    # its yielded connection makes parent and video one commit.
                    conn.execute("BEGIN TRANSACTION")
                    try:
                        repository.upsert_transcript(conn, t_payload, return_stored=False, embed_if_missing=False)
                        repository.upsert_video(
                            conn,
                            {
                                "video_id": vid_id,
                                "channel_id": c_id,
                                "url": v_url,
                                "title": v_title,
                                "transcript_status": "complete" if (repository.get_channel(conn,c_id) or {}).get("preferred_languages")==langs else "pending",
                                "last_complete_at": datetime.now(timezone.utc),
                            },
                        )
                        conn.execute("COMMIT")
                    except BaseException:
                        conn.execute("ROLLBACK")
                        repository._execute(conn, "UPDATE videos SET transcript_status = 'pending' WHERE video_id = ? AND transcript_status = 'fetching'", [vid_id])
                        raise
                    committed = True
                    break
            if not committed:
                repository._execute(db, "UPDATE videos SET transcript_status = 'pending' WHERE video_id = ? AND transcript_status = 'fetching'", [vid_id])
                if not can_continue():
                    break
                del res_data, t_payload, full_text, cues, embs, spans
                continue
            stored=repository.get_transcript(db,vid_id,t_payload['language'],t_payload['is_generated'],include_embeddings=False)
            if not stored or any(stored.get(field)!=t_payload[field] for field in ('text','content_sha256','cues','raw_cues','source_cue_count','last_cue_end_ms')):
                raise ValueError(f'Transcript durable readback mismatch for {vid_id}; staged candidate retained.')
            stored_has_embeddings=bool(repository._execute(db,
                'SELECT COALESCE(array_length(embeddings),0)>0 FROM transcripts WHERE video_id=? AND language=? AND is_generated=?',
                [vid_id,t_payload['language'],t_payload['is_generated']]).fetchone()[0])
            if res_data.get('resumed_from_staging') and run_id:
                with db.transaction():
                    run=repository.get_run(db,run_id) or {}
                    coverage=dict(run.get('coverage') or {})
                    coverage['youtube_staging_reused']=list(dict.fromkeys(coverage.get('youtube_staging_reused',[])+[vid_id]))
                    repository.update_run_status(db,run_id,run['status'],coverage=coverage)
            youtube_worker.acknowledge_staged(res_data,transcript_staging)
            repository._execute(db,"UPDATE videos SET retry_attempts=0,retry_after=NULL WHERE video_id=?",[vid_id])
            transcripts_completed += 1
            persist_progress()
            if run_id:
                repository.resolve_matching_errors(db, item_id=vid_id, source="youtube",
                    exclude_error_code='EMBEDDING_FAILED' if not stored_has_embeddings else None)
            if full_text.strip() and not stored_has_embeddings:
                error = {
                    'source': 'youtube', 'stage': 'embedding', 'code': 'EMBEDDING_FAILED',
                    'item_id': vid_id, 'item_kind': 'video', 'item_url': v_url,
                    'message': f'Transcript {vid_id} is saved completely, but semantic indexing failed.',
                    'action': 'Restore the embedding model, then retry missing embeddings in Diagnostics.',
                    'retryable': True, 'resolved': False,
                }
                indexing_errors.append(error)
                if run_id:
                    repository.append_run_error(db, run_id, error)
            del res_data, t_payload, stored, full_text, cues, embs, spans
        elif st == "pending" or "this live event will begin in a few moments" in str(res_data.get("error") or "").lower():
            # Upcoming livestream placeholder: retain pending with a 24h backoff instead of logging an error every sync.
            now_utc = datetime.now(timezone.utc)
            backoff_until = now_utc + timedelta(hours=24)
            live_msg = str(res_data.get("error") or "This live event will begin in a few moments.")
            repository.upsert_video(
                db,
                {
                    "video_id": vid_id,
                    "channel_id": c_id,
                    "url": v_url,
                    "title": v_title,
                    "transcript_status": "pending",
                    "transcript_error": f"LIVE_EVENT_PENDING: {live_msg[:250]}",
                    "last_attempt_at": now_utc,
                },
            )
            repository._execute(
                db,
                "UPDATE videos SET retry_after = ? WHERE video_id = ?",
                [backoff_until, vid_id],
            )
            repository.resolve_matching_errors(db, item_id=vid_id, source="youtube")
            persist_progress()
        else:
            # Mark video status and record error while preserving authentic RSS title
            repository.upsert_video(
                db,
                {
                    "video_id": vid_id,
                    "channel_id": c_id,
                    "url": v_url,
                    "title": v_title,
                    "transcript_status": st,
                    "transcript_error": res_data.get("error"),
                    "last_attempt_at": datetime.now(timezone.utc),
                },
            )
            next_retry = youtube_retries.schedule_retry(db,vid_id,st)
            transcripts_failed += 1
            persist_progress()
            if run_id:
                repository.append_run_error(
                    db,
                    run_id,
                    {
                        "source": "youtube",
                        "code": res_data.get("error_code", st.upper()),
                        "stage": res_data.get("stage", "fetch_transcript"),
                        "technical_context": res_data.get("error_type", ""),
                        "message": res_data.get("error", f"Transcript status: {st}"),
                        "item_id": vid_id,
                        "item_url": v_url,
                        "retry_after": next_retry.isoformat() if next_retry else None,
                        "retryable": next_retry is not None,
                        "resolved": False,
                    },
                )

            # A source-wide block is not a per-video absence. Retain the remaining
            # queue instead of issuing the same rejected request for every video.
            if res_data.get('error_code') == 'NETWORK_UNAVAILABLE':
                # One transport failure already establishes an unavailable source.
                # Preserve the untouched queue and existing per-video retry budget.
                if run_id:
                    with db.transaction():
                        run = repository.get_run(db, run_id) or {}
                        if run.get('status') in ('running', 'paused'):
                            coverage = dict(run.get('coverage') or {})
                            retry = dict(coverage.get('youtube_retry_pending') or {})
                            remaining_channels = [row[1] for row in pending_videos
                                                  if (repository.get_video(db, row[0]) or {}).get('transcript_status') == 'pending']
                            retry['channel_ids'] = list(dict.fromkeys((retry.get('channel_ids') or []) + remaining_channels))
                            retry['all_videos'] = True
                            coverage['youtube_retry_pending'] = retry
                            repository.update_run_status(db, run_id, run['status'],
                                coverage=coverage,
                                retry_after=next_retry or datetime.now(timezone.utc) + timedelta(minutes=1))
                break
            if st == "blocked":
                if run_id:
                    with db.transaction():
                        run = repository.get_run(db, run_id) or {}
                        if run.get('status') in ('running', 'paused'):
                            retry_after = datetime.now(timezone.utc) + timedelta(hours=1)
                            today = scheduler.get_today_date_in_tz(config.load_settings().get('schedule', {}).get('timezone', 'America/New_York'))
                            attempts = db.execute("SELECT COUNT(*) FROM runs WHERE source='youtube' AND retry_after IS NOT NULL AND relevant_date=?",[today]).fetchone()[0]
                            if attempts >= 2:
                                local = scheduler.get_current_time_in_tz(config.load_settings().get('schedule', {}).get('timezone', 'America/New_York'))
                                retry_after = (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                            repository.update_run_status(db, run_id, status=run['status'], retry_after=retry_after)
                            repository._execute(db,"UPDATE videos SET retry_after=? WHERE video_id=?",[retry_after,vid_id])
                break

    # Discovery proves a checked feed, not completed transcript ingestion.
    # Publish channel completion only after its selected batch has settled.
    with db.transaction():
        current_run = repository.get_run(db, run_id) if run_id else None
        stopped = bool(current_run and current_run.get('status') != 'running')
        synced = {result.get('channel_id') for result in feed_results}
        errors = [err for err in ((current_run or {}).get('errors') or []) if not err.get('resolved')] + indexing_errors
        for channel in finalize_channels:
            cid = channel['channel_id']
            latest = repository.get_channel(db, cid) or {}
            excluded = ['live_pending']
            if not shorts_allowed(latest, channel_policy):
                excluded.append('short')
            if not archived_live_allowed(latest, channel_policy):
                excluded.append('archived_live')
            channel_requires_known_kind = len(excluded) > 1
            if not channel_requires_known_kind:
                # Policy allows all content kinds, so unknown-kind rows are not a
                # classification blocker. Clear stale gate errors; actual pending/
                # unsettled work is still reflected by channel status below.
                repository.resolve_matching_errors(db, item_id=cid, source='youtube', error_code='YOUTUBE_CLASSIFICATION_UNKNOWN')
                errors = [err for err in errors if not (err.get('code') == 'YOUTUBE_CLASSIFICATION_UNKNOWN' and err.get('item_id') == cid)]
            selected = [row[0] for row in pending_videos if row[1] == cid]
            unsettled = [vid for vid in selected if (repository.get_video(db, vid) or {}).get('transcript_status') != 'complete']
            channel_errors = [err for err in errors if err.get('item_id') == cid or err.get('item_id') in selected]
            deferred_live = repository._execute(db, "SELECT COUNT(*) FROM videos WHERE channel_id=? AND content_kind='live_pending' AND transcript_status!='complete'", [cid]).fetchone()[0]
            scope_success = cid in synced and not (stopped or unsettled or channel_errors or cooldown or deferred_live or cid in gaps_detected) and latest.get('enabled')
            full_success = scope_success and video_ids is None
            previous_warning = channel.get('last_error') if video_ids is not None else latest.get('last_error')
            if not channel_requires_known_kind and previous_warning and (
                'YOUTUBE_CLASSIFICATION_UNKNOWN' in str(previous_warning)
                or 'Video type is unverified' in str(previous_warning)
            ):
                previous_warning = None
                if 'YOUTUBE_CLASSIFICATION_UNKNOWN' in str(latest.get('last_error') or '') or 'Video type is unverified' in str(latest.get('last_error') or ''):
                    latest['last_error'] = None
            status = 'paused' if stopped or not latest.get('enabled') else ('idle' if scope_success and (full_success or not previous_warning) else 'partial')
            if full_success:
                repository._execute(db, "UPDATE youtube_channels SET status=?,last_full_success_at=?,last_error=NULL WHERE channel_id=?", [status,datetime.now(timezone.utc),cid])
                repository.resolve_matching_errors(db,item_id=cid,source='youtube')
            elif scope_success:
                # An exact-video retry proves only that item, not channel recovery.
                repository._execute(db, "UPDATE youtube_channels SET status=?,last_error=? WHERE channel_id=?", [status,previous_warning,cid])
                if previous_warning is None:
                    repository._execute(db, "UPDATE youtube_channels SET last_error=NULL WHERE channel_id=?", [cid])
            else:
                stale_classification = (not channel_requires_known_kind) and bool(latest.get('last_error')) and (
                    'YOUTUBE_CLASSIFICATION_UNKNOWN' in str(latest.get('last_error'))
                    or 'Video type is unverified' in str(latest.get('last_error'))
                )
                if stale_classification:
                    latest['last_error'] = None
                actionable_excluded = [k for k in excluded if k != 'live_pending']
                if channel_requires_known_kind:
                    action_sql = (
                        "SELECT COUNT(*) FROM videos WHERE channel_id=? AND transcript_status='pending' "
                        "AND (content_kind IS NULL OR content_kind NOT IN (" + ','.join('?' for _ in actionable_excluded) + "))"
                    )
                    action_params = [cid, *actionable_excluded]
                else:
                    action_sql = "SELECT COUNT(*) FROM videos WHERE channel_id=? AND transcript_status='pending'"
                    action_params = [cid]
                actionable_pending = repository._execute(db, action_sql, action_params).fetchone()[0]
                if not latest.get('enabled'):
                    status = 'paused'
                    message = 'Channel disabled/paused; pending transcript residue is not being retried.' if actionable_pending else None
                elif actionable_pending == 0 and not channel_errors and not cooldown and not deferred_live:
                    message = None
                    if cid in synced and not stopped:
                        status = 'idle'
                else:
                    message = channel_errors[-1].get('message') if channel_errors else (latest.get('last_error') or ('Transcript work remains pending.' if actionable_pending or cooldown or deferred_live else None))
                repository._execute(db, "UPDATE youtube_channels SET status=?,last_error=? WHERE channel_id=?", [status,message,cid])

    repository.resolve_completed_youtube_run_errors(db)

    return {
        "channels_synced": len(feed_results),
        "gaps_detected": gaps_detected,
        "transcripts_completed": transcripts_completed,
        "transcripts_failed": transcripts_failed,
        "errors": indexing_errors,
    }


def _run_manual_youtube_pipeline(
    db: Any, run_id: str, max_videos_per_channel: int = 50,
    channel_ids: Optional[List[str]] = None,
    video_ids: Optional[List[str]] = None,
    *, pipeline: Any = None, should_stop: Any = None,
    config_manager: Optional[ConfigManager] = None,
) -> None:
    """Run one already-created manual YouTube run and persist its terminal result.

    `config_manager` is forwarded so callers (and tests) control the policy the
    run is judged by instead of silently inheriting the process-global settings.
    """
    try:
        pipeline_kwargs: Dict[str, Any] = {
            "max_videos_per_channel": max_videos_per_channel,
            "channel_ids": channel_ids,
            "video_ids": video_ids,
            "should_stop": should_stop,
        }
        if config_manager is not None:
            pipeline_kwargs["config_manager"] = config_manager
        scheduler.complete_youtube_run(
            db, run_id, pipeline if pipeline is not None else run_youtube_pipeline,
            **pipeline_kwargs,
        )
    except scheduler.RunShutdown:
        return
    except Exception as exc:
        logger.exception("Manual YouTube run %s failed", run_id)
        run = repository.get_run(db, run_id) or {}
        repository.finish_manual_youtube_run(
            db,
            run_id,
            status="failed",
            finished_at=datetime.now(timezone.utc),
            counts=run.get("counts") or {},
            error={
                "source": "youtube",
                "code": "YOUTUBE_PIPELINE_FAILED",
                "message": str(exc),
                "resolved": False,
            },
        )


def _configured_max_videos_per_channel(config: ConfigManager) -> int:
    settings = config.load_settings()
    value = settings.get("max_videos_per_channel", 50)
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return 50
    return limit if limit > 0 else 50


def create_app(
    db_owner: Optional[Any] = None,
    config_manager: Optional[ConfigManager] = None,
    staging_dir: Path | str = DATA_DIR / "staging",
    errors_log_path: Path | str = DATA_DIR / "errors.log",
    backup_dir: Path | str = DATA_DIR / "backups",
) -> FastAPI:
    """Create and configure FastAPI application for Tweet Intelligence core."""
    app = FastAPI(
        title="Tweet Intelligence Core",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(_LocalOnlyMiddleware)

    app.state.db = db_owner
    if db_owner is not None:
        try:
            from backend.tweet_intelligence import mcp_server
            mcp_server.set_active_db(db_owner)
        except Exception:
            try:
                from tweet_intelligence import mcp_server
                mcp_server.set_active_db(db_owner)
            except Exception:
                pass
    app.state.config = config_manager
    app.state.staging_dir = Path(staging_dir)
    app.state.errors_log_path = Path(errors_log_path)
    app.state.backup_dir = Path(backup_dir)
    app.state.data_dir = Path(staging_dir).parent
    app.state.owns_db = False
    app.state.shutdown_event = threading.Event()
    app.state.youtube_condition = threading.Condition()
    app.state.active_youtube_jobs = 0
    try:
        try:
            from backend.tweet_intelligence import search
        except ImportError:
            from tweet_intelligence import search
        app.state.embedding_engine = search.get_default_engine()
    except Exception:
        app.state.embedding_engine = None

    # Exception Handlers
    @app.exception_handler(PayloadTooLargeError)
    async def payload_too_large_handler(request: Request, exc: PayloadTooLargeError):
        return error_response(
            code="PAYLOAD_TOO_LARGE",
            message=str(exc),
            retryable=False,
            action="Reduce batch size or use content chunking.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return error_response(
            code="INVALID_REQUEST",
            message=f"Request validation failed: {exc}",
            retryable=False,
            action="Verify request schema and data types.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        code = "HTTP_ERROR"
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            code = "NOT_FOUND"
        elif exc.status_code == status.HTTP_413_CONTENT_TOO_LARGE:
            code = "PAYLOAD_TOO_LARGE"
        return error_response(
            code=code,
            message=str(exc.detail),
            retryable=False,
            action="Check requested URL and parameters.",
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return error_response(
            code="INTERNAL_SERVER_ERROR",
            message=str(exc),
            retryable=True,
            action="Check server logs and retry.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Dependency helpers
    def get_db() -> Any:
        db = app.state.db
        if db is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database is currently unavailable or uninitialized.",
            )
        return db

    def get_config() -> ConfigManager:
        cfg = app.state.config
        if cfg is None:
            cfg = get_config_manager(DATA_DIR / "settings.json")
            app.state.config = cfg
        return cfg

    def owned_youtube_work(work: Any, *args: Any, **kwargs: Any) -> Any:
        with app.state.youtube_condition:
            if app.state.shutdown_event.is_set():
                raise scheduler.RunShutdown()
            app.state.active_youtube_jobs += 1
        try:
            return work(*args, **kwargs)
        finally:
            with app.state.youtube_condition:
                app.state.active_youtube_jobs -= 1
                app.state.youtube_condition.notify_all()

    def youtube_pipeline(db: Any, **kwargs: Any) -> Dict[str, Any]:
        return owned_youtube_work(
            run_youtube_pipeline, db, config_manager=get_config(),
            embedding_engine=app.state.embedding_engine,
            staging_dir=Path(app.state.staging_dir) / "youtube",
            should_stop=app.state.shutdown_event.is_set, **kwargs,
        )

    def manual_youtube_job(*args: Any, **kwargs: Any) -> None:
        owned_youtube_work(_run_manual_youtube_pipeline, *args, **kwargs)

    app.state.youtube_pipeline = youtube_pipeline
    app.state.manual_youtube_job = manual_youtube_job

    def get_scheduler() -> scheduler.SchedulerManager:
        sched = getattr(app.state, "scheduler", None)
        if sched is None:
            sched = scheduler.SchedulerManager(
                db_owner=getattr(app.state, "db", None),
                config=get_config(),
            )
            app.state.scheduler = sched
        return sched

    def _wake_background_workers() -> None:
        sched = getattr(app.state, "scheduler", None)
        if sched is not None and hasattr(sched, "wake"):
            sched.wake()
        try:
            try:
                from backend.tweet_intelligence import llm_queue as _llm_queue
            except ImportError:
                from tweet_intelligence import llm_queue as _llm_queue
            _llm_queue.wake_workers()
        except Exception:
            pass

    def get_ingestion_disk_guard():
        guard = getattr(app.state, "ingestion_disk_guard", None)
        if guard is None:
            # The actual owner path wins over editable settings and launch cwd.
            db_path = getattr(app.state.db, "db_path", None)
            data_dir = Path(db_path).parent if db_path and str(db_path) != ":memory:" else app.state.data_dir
            guard = app.state.ingestion_disk_guard = IngestionDiskGuard(data_dir, get_config())
        return guard

    def disk_failure(exc):
        return error_response(code=exc.code, message=str(exc), retryable=True,
                              action="Free at least 1 GiB on the archive drive, then retry retained source.", status_code=503)

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------

    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return success_response(
            {
                "product": "Tweet Intelligence",
                "version": "0.1.0",
                "ready": True,
                "message": "OK",
            }
        )

    @app.post("/v1/setup/check")
    def setup_check():
        return success_response(repository.verify_setup_storage(get_db()))

    @app.get("/v1/status")
    def get_status():
        """Respond during writes without presenting old counters as a fresh read."""
        db = app.state.db
        lock = getattr(db, "lock", None)
        if lock is not None and not lock.acquire(blocking=False):
            snapshot = getattr(app.state, "status_snapshot", None)
            if snapshot is None:
                return error_response(code="STORAGE_BUSY", message="Storage is busy; no verified status snapshot is available yet.", retryable=True, action="Wait for the current storage operation and retry.", status_code=503)
            payload = json.loads(snapshot.body)
            payload["data"].update(storage_busy=True,
                status_observed_at=payload["data"]["timestamp"],
                x_batch_activity=getattr(app.state, "x_batch_activity", None))
            return JSONResponse(content=payload)
        try:
            response = read_status()
            if json.loads(response.body)["data"]["storage_state"] == "ok":
                app.state.status_snapshot = response
            return response
        finally:
            if lock is not None:
                lock.release()

    def read_status():
        """Get system, storage, source, and run state."""
        db = app.state.db
        cfg = get_config()
        settings = cfg.load_settings()

        try:
            disk_space = get_ingestion_disk_guard().inspect()
        except IngestionDiskUnavailable as exc:
            disk_space = {"status": "unavailable", "ingestion_paused": True, "message": str(exc)}

        storage_ok = False
        active_runs_list: List[Dict[str, Any]] = []
        unresolved_errors = None
        errors_read_ok = False
        table_counts = {}
        total_saved = None
        last_x_run = None
        last_yt_run = None
        latest_x_attempt = None
        latest_yt_attempt = None

        if db is not None:
            try:
                tables = db.get_table_names()
                storage_ok = len(tables) == 8
                active_runs_list = repository.get_active_runs(db)
                last_x_run = repository.get_last_completed_run(db, "x")
                last_yt_run = repository.get_last_completed_run(db, "youtube")
                latest_x_attempt = repository.get_latest_run(db, 'x')
                latest_yt_attempt = repository.get_latest_run(db, 'youtube')
                all_errors = repository.list_errors(db)
                errors_read_ok = True
                table_counts = repository.get_table_counts(db)
                total_saved = repository.get_saved_source_count(db)
            except Exception:
                logger.exception("Failed to inspect database state for /v1/status")
                storage_ok = False
                table_counts = {}
                total_saved = None
                all_errors = None

        source_states = {}
        source_errors = {}
        for source, latest in (("x", latest_x_attempt), ("youtube", latest_yt_attempt)):
            active = [r for r in active_runs_list if r.get("source") in (source, "all")]
            reports = active or ([latest] if latest else [])
            source_errors[source] = [
                {**e, 'retry_after': r['retry_after'].isoformat() if isinstance(r['retry_after'], datetime) else r['retry_after'], 'retryable': True}
                if source == 'youtube' and e.get('code') in ('BLOCKED','NETWORK_UNAVAILABLE') and r.get('retry_after') else e
                for r in reports for e in (r.get("errors") or []) if not e.get("resolved")
            ]
            states = {r.get("status") for r in active}
            if "running" in states:
                source_states[source] = "running"
            elif "paused" in states:
                source_states[source] = "paused"
            elif latest and latest.get("status") == "partial":
                source_states[source] = "partial"
            elif source_errors[source] or (latest and latest.get("status") == "failed"):
                source_states[source] = "error"
            else:
                source_states[source] = "idle"

        # "Need attention" mirrors the actionable error surface: unresolved errors on the
        # active/latest run per source - the same errors the source cards display -
        # deduplicated across sources. The full historical unresolved ledger stays
        # browsable via /v1/errors and Diagnostics; counting it here alarmed on
        # months-old transient rows (OF-167). Unknown (None) when the error table
        # could not be read - a failed read must not fabricate "no attention".
        ledger_unresolved_errors = None
        ledger_stale_errors = None
        ledger_error_count = None
        if errors_read_ok:
            seen_attention_ids: set = set()
            unresolved_errors = 0
            for errs in source_errors.values():
                for e in errs:
                    key = (e.get("code"), e.get("message"), e.get("item_id"), e.get("item_url"), e.get("first_seen_at"))
                    if key in seen_attention_ids:
                        continue
                    seen_attention_ids.add(key)
                    unresolved_errors += 1
            # Honest whole-ledger counts do not depend on the live-id
            # derivation. Keep them in their own block so a stale-derivation
            # failure can null ONLY ledger_stale, never unrelated counts.
            try:
                if all_errors is None:
                    all_errors = repository.list_errors(db)
                ledger_error_count = len(all_errors)
                ledger_unresolved_errors = sum(1 for e in all_errors if not e.get("resolved", False))
            except Exception:
                logger.exception("Failed to compute ledger error counts for /v1/status")
                ledger_unresolved_errors = None
                ledger_error_count = None
            if all_errors is not None:
                try:
                    # Same active/latest set the actionable count above is built from.
                    live_ids = _live_error_run_ids(
                        active_runs_list,
                        {"x": latest_x_attempt, "youtube": latest_yt_attempt},
                    )
                    ledger_stale_errors = sum(1 for e in all_errors if _error_is_stale(e, live_ids))
                except Exception:
                    logger.exception("Failed to derive live run ids for /v1/status stale marking")
                    ledger_stale_errors = None

        now_dt = datetime.now(timezone.utc)
        schedule_settings = settings.get('schedule') or {}
        schedule_time_str = schedule_settings.get('x_time', '09:00')
        schedule_timezone = schedule_settings.get('timezone', 'America/New_York')
        next_due_times = {}
        if schedule_settings.get('automatic_enabled', True):
            for source, default_time in (('x', '09:00'), ('youtube', '09:30')):
                configured_time = schedule_settings.get(f'{source}_time', default_time)
                last_date = settings.get(source, {}).get('last_automatic_date')
                due = now_dt if scheduler.is_schedule_due(configured_time, schedule_timezone, last_date, now_dt) else scheduler.get_next_scheduled_time(configured_time, schedule_timezone, last_date, now_dt)
                next_due_times[source] = due
        next_due_iso = min(next_due_times.values()).isoformat() if next_due_times else None
        x_attempted_at = latest_x_attempt.get('started_at') if latest_x_attempt else None
        yt_attempted_at = latest_yt_attempt.get('started_at') if latest_yt_attempt else None

        x_completed_at = last_x_run.get("finished_at") if last_x_run else None
        if isinstance(x_completed_at, datetime):
            x_completed_at = x_completed_at.isoformat()

        yt_completed_at = last_yt_run.get("finished_at") if last_yt_run else None
        if isinstance(yt_completed_at, datetime):
            yt_completed_at = yt_completed_at.isoformat()


        active_run_obj = None
        if active_runs_list:
            r = active_runs_list[0]
            counts = r.get("counts") or {}
            active_run_obj = {
                "run_id": r.get("run_id"),
                "source": r.get("source"),
                "status": r.get("status"),
                "created_at": r.get("started_at"),
                "items_total": counts.get("transcripts_completed", 0) + counts.get("transcripts_failed", 0) if r.get("source") == "youtube" else counts.get("records_processed", 0),
                "items_saved": counts.get("transcripts_completed", 0) if r.get("source") == "youtube" else counts.get("saved", 0),
                "items_updated": counts.get("updated", 0),
                "items_failed": len(r.get("errors", [])),
            }

        return success_response(
            {
                "service": "tweet-intelligence-core",
                "version": "0.1.0",
                "timestamp": now_dt.isoformat(),
                "core_available": True,
                "storage_state": "ok" if storage_ok else "degraded",
                "disk_space": disk_space,
                "x_state": source_states["x"],
                "youtube_state": source_states["youtube"],
                "active_runs": active_runs_list,
                "active_run": active_run_obj,
                "db": {
                    "status": "connected" if storage_ok else "error",
                    "path": str(getattr(app.state, "db_path", DB_PATH)),
                },
                "sources": {
                    "x": {
                        "status": source_states["x"],
                        "last_attempted_at": x_attempted_at,
                        "last_completed_at": x_completed_at,
                        "items_count": table_counts.get("tweets"),
                        "coverage_until": None,
                        "errors": source_errors["x"],
                    },
                    "youtube": {
                        "status": source_states["youtube"],
                        "last_attempted_at": yt_attempted_at,
                        "last_completed_at": yt_completed_at,
                        "items_count": table_counts.get("transcripts"),
                        "coverage_until": None,
                        "errors": source_errors["youtube"],
                    },
                },
                "counters": {
                    "new_saved": total_saved,
                    "need_attention": unresolved_errors,
                    "pending": 0,
                },
                "error_counts": {
                    # Actionable now: unresolved errors on active/latest runs (drives "need attention").
                    "actionable_unresolved": unresolved_errors,
                    # Full historical run-error ledger (browsable via /v1/errors).
                    "ledger_unresolved": ledger_unresolved_errors,
                    # Unresolved rows outside the active/latest set: historical noise,
                    # readable via the derived `stale` flag but never hidden.
                    "ledger_stale": ledger_stale_errors,
                    "ledger_total": ledger_error_count,
                },
                "schedule": {
                    "daily_run_time": schedule_time_str,
                    "next_due_time": next_due_iso,
                    "next_due_times": {source: due.isoformat() for source, due in next_due_times.items()},
                    "time_zone": schedule_timezone,
                },
                "accounts": {
                    "expected_x_handle": settings.get("x", {}).get("expected_account", "@OverTimeBharat"),
                    "detected_x_handle": settings.get("x", {}).get("detected_account"),
                    "is_matched": (
                        str(settings.get("x", {}).get("detected_account")).lstrip("@").casefold()
                        == str(settings.get("x", {}).get("expected_account", "@OverTimeBharat")).lstrip("@").casefold()
                        if settings.get("x", {}).get("detected_account") else None
                    ),
                },
                "x_last_attempt_at": x_attempted_at,
                "x_last_complete_at": x_completed_at,
                "youtube_last_attempt_at": yt_attempted_at,
                "youtube_last_complete_at": yt_completed_at,
                "next_due_time": next_due_iso,
                "x_batch_activity": getattr(app.state, "x_batch_activity", None),
                "pending_outbox_count": 0,
                "unresolved_error_count": unresolved_errors,
            }
        )

    # ------------------------------------------------------------------
    # Runs Management
    # ------------------------------------------------------------------

    @app.post("/v1/runs")
    async def start_run(request: Request, background_tasks: BackgroundTasks, db: Any = Depends(get_db)):
        """Start or coalesce a run."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await run_in_threadpool(_start_run_from_body, body, background_tasks, db)

    def _start_run_from_body(body, background_tasks, db):
        if not isinstance(body, dict):
            return error_response("INVALID_BODY", "Request body must be a JSON object.", status_code=400)
        scope = body.get("scope", "all")
        trigger = body.get("trigger", "scheduled")

        if scope not in ("x", "youtube", "all"):
            return error_response(
                code="INVALID_SCOPE",
                message=f"Invalid scope '{scope}'. Expected 'x', 'youtube', or 'all'.",
                action="Provide a valid scope.",
            )
        if trigger not in ("manual", "scheduled", "resume"):
            return error_response(
                code="INVALID_TRIGGER",
                message=f"Invalid trigger '{trigger}'. Expected 'manual', 'scheduled', or 'resume'.",
                action="Provide a valid trigger.",
            )

        sched = get_scheduler()

        # Manual requests coalesce with an active matching source without consuming scheduled eligibility
        if trigger == "manual":
            res = sched.execute_manual_run(source=scope, db=db)
            _wake_background_workers()
            if scope == "youtube" and not res["coalesced"]:
                background_tasks.add_task(
                    app.state.manual_youtube_job,
                    db,
                    res["run_id"],
                    _configured_max_videos_per_channel(get_config()),
                    pipeline=app.state.youtube_pipeline, should_stop=app.state.shutdown_event.is_set,
                )
            return success_response(res["run"])

        elif trigger == "scheduled":
            date_str = body.get("date_str")
            if scope == "x" and not sched.is_source_due("x"):
                return error_response(
                    code="SCHEDULE_NOT_DUE",
                    message="The X automatic schedule is not due for the current local date.",
                    retryable=False,
                    action="Wait until the configured X schedule is due.",
                    status_code=status.HTTP_409_CONFLICT,
                )
            if scope == "x":
                active_x_run = repository.get_active_run(db, "x")
                if active_x_run:
                    return error_response(
                        code="SCHEDULED_X_ACTIVE_RUN",
                        message=f"The X automatic attempt is waiting for active run '{active_x_run['run_id']}' to finish.",
                        retryable=True,
                        action="The next schedule check will retry after the active X run finishes.",
                        status_code=status.HTTP_409_CONFLICT,
                    )
            try:
                run_id = sched.prepare_automatic_attempt(source=scope, date_str=date_str, db=db)
                run_record = repository.get_run(db, run_id)
                return success_response(run_record)
            except scheduler.ScheduleDateAlreadyConsumedError as exc:
                return error_response(
                    code="SCHEDULE_DATE_ALREADY_CONSUMED",
                    message=str(exc),
                    retryable=False,
                    action="Scheduled date already consumed. Wait for next scheduled time or trigger manual run.",
                    status_code=status.HTTP_409_CONFLICT,
                )

        elif trigger == "resume":
            existing = repository.get_active_run(db, scope if scope != "all" else None)
            if existing:
                return success_response(existing)
            calendar_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
            run_record = repository.create_run(
                db=db,
                run_id=run_id,
                source=scope,
                trigger=trigger,
                relevant_date=calendar_date,
                status="running",
            )
            _wake_background_workers()
            return success_response(run_record)

    @app.get("/v1/runs/{run_id}")
    def get_run_by_id(run_id: str, db: Any = Depends(get_db)):
        """Retrieve stored run record by ID."""
        lock = getattr(db, "lock", None)
        if lock is not None and not lock.acquire(blocking=False):
            return error_response(code="STORAGE_BUSY", message="Storage is busy; the run receipt has not been read.", retryable=True, action="Wait for the current storage operation and retry.", status_code=503)
        try:
            run = repository.get_run(db, run_id)
        finally:
            if lock is not None:
                lock.release()
        if not run:
            return error_response(
                code="RUN_NOT_FOUND",
                message=f"Run '{run_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(run)

    @app.post("/v1/runs/{run_id}/x-network")
    def report_x_network(run_id: str, raw_body: bytes = Depends(verify_bounded_body), db: Any = Depends(get_db)):
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeError):
            return error_response(code="INVALID_JSON", message="Expected UTF-8 JSON.", status_code=400)
        if not isinstance(body, dict) or type(body.get("waiting")) is not bool:
            return error_response(code="INVALID_NETWORK_STATE", message="waiting must be a boolean.", status_code=400)
        outcome = repository.record_x_network_state(db, run_id, body["waiting"], datetime.now(timezone.utc))
        if outcome != "recorded":
            return error_response(code="RUN_NOT_FOUND" if outcome == "not_found" else "RUN_NOT_ACTIVE",
                                  message="Network state requires a running X collector.",
                                  status_code=404 if outcome == "not_found" else 409)
        return success_response({"run_id": run_id, "waiting_for_network": body["waiting"]})

    @app.post("/v1/runs/{run_id}/capture-errors")
    def report_x_capture_error(run_id: str, raw_body: bytes = Depends(verify_bounded_body), db: Any = Depends(get_db)):
        """Persist observed capture failures while an X run remains active."""
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeError):
            return error_response(code="INVALID_JSON", message="Expected UTF-8 JSON.", status_code=400)
        allowed_codes = {
            "X_CAPTURE_FAILED", "X_BATCH_QUEUED", "X_BATCH_REJECTED",
            "X_SHOW_MORE_MISSED", "X_SHOW_THREAD_MISSED", "X_ARTICLE_EXPANSION_MISSED",
            "X_CAPTURE_WEIRD_ISSUE",
        }
        if not isinstance(body, dict) or body.get("code") not in allowed_codes:
            return error_response(code="INVALID_CAPTURE_ERROR", message="Unsupported capture error.", status_code=400)
        message, item_id = body.get("message"), body.get("item_id")
        if not isinstance(message, str) or not message.strip() or len(message) > 4000 or (item_id is not None and (not isinstance(item_id, str) or not item_id.isdigit() or len(item_id) > 40)):
            return error_response(code="INVALID_CAPTURE_ERROR", message="Invalid capture message or item ID.", status_code=400)
        error = {"source": "x", "code": body["code"], "message": message,
                 "stage": "capture", "timestamp": datetime.now(timezone.utc).isoformat(),
                 "resolved": False, "retryable": True, "action": "Review this capture failure and retry the X run."}
        for key in ("url", "scroll_y"):
            value = body.get(key)
            if key == "scroll_y" and isinstance(value, (int, float)) and not isinstance(value, bool):
                error[key] = int(value)
            elif key == "url" and isinstance(value, str) and value.strip():
                error[key] = value.strip()[:2000]
        if item_id is not None:
            error["item_id"] = item_id
        with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
            run = repository.get_run(conn, run_id)
            if not run:
                return error_response(code="RUN_NOT_FOUND", message="Unknown run_id.", status_code=404)
            if run.get("source") != "x" or run.get("status") not in ("running", "paused"):
                return error_response(code="RUN_NOT_ACTIVE", message="Capture errors require an active X run.", status_code=409)
            duplicate = any(e.get("code") == error["code"] and e.get("message") == message and e.get("item_id") == item_id for e in (run.get("errors") or []))
            repository.append_run_error(conn, run_id, error)
        return success_response({"run_id": run_id, "recorded": True, "duplicate": duplicate})

    @app.post("/v1/runs/{run_id}/pause")
    def pause_run(run_id: str, db: Any = Depends(get_db)):
        """Pause in-flight run and checkpoint database."""
        sched = get_scheduler()
        try:
            updated = sched.pause_run(run_id, db=db)
            return success_response(updated)
        except scheduler.RunStateError as error:
            return error_response(code="RUN_NOT_ACTIVE", message=str(error), status_code=409)
        except scheduler.RunNotFoundError:
            return error_response(
                code="RUN_NOT_FOUND",
                message=f"Run '{run_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @app.post("/v1/runs/{run_id}/resume")
    def resume_run(run_id: str, db: Any = Depends(get_db), recovery: bool = Query(False)):
        """Resume paused run."""
        sched = get_scheduler()
        try:
            updated = sched.resume_run(run_id, db=db, recovery=recovery)
            return success_response(updated)
        except scheduler.RunStateError as error:
            return error_response(code="RUN_NOT_ACTIVE", message=str(error), status_code=409)
        except scheduler.RunNotFoundError:
            return error_response(
                code="RUN_NOT_FOUND",
                message=f"Run '{run_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @app.post("/v1/runs/{run_id}/cancel")
    def cancel_run(run_id: str, db: Any = Depends(get_db)):
        """Cancel remaining work of a run."""
        sched = get_scheduler()
        try:
            updated = sched.cancel_run(run_id, db=db)
            return success_response(updated)
        except scheduler.RunNotFoundError:
            return error_response(
                code="RUN_NOT_FOUND",
                message=f"Run '{run_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @app.post("/v1/runs/{run_id}/finish")
    async def finish_manual_x_run(run_id: str, request: Request, db: Any = Depends(get_db)):
        """Persist the terminal outcome reported by the X extension for an X run."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        return await run_in_threadpool(persist_manual_x_finish, run_id, body, db)

    def persist_manual_x_finish(run_id: str, body: Any, db: Any):
        if not isinstance(body, dict):
            return error_response(
                code="INVALID_REQUEST",
                message="Request body must be a JSON object.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        final_status = body.get("status")
        if final_status not in ("completed", "partial", "failed"):
            return error_response(
                code="INVALID_RUN_FINISH",
                message="status must be 'completed', 'partial', or 'failed'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        persisted_status = "success" if final_status == "completed" else final_status

        counts = body.get("counts")
        if not isinstance(counts, dict) or not {"saved", "failed"}.issubset(counts):
            return error_response(
                code="INVALID_RUN_FINISH",
                message="counts must include non-negative integer 'saved' and 'failed' values.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if any(type(value) is not int or value < 0 for value in counts.values()):
            return error_response(
                code="INVALID_RUN_FINISH",
                message="All counts values must be non-negative integers.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        stop_reason = body.get("stop_reason")
        if stop_reason is not None and (not isinstance(stop_reason, str) or not stop_reason.strip()):
            return error_response(
                code="INVALID_RUN_FINISH",
                message="stop_reason must be a non-empty string when provided.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if stop_reason is not None:
            stop_reason = stop_reason.strip()

        error_payload = body.get("error")
        error_record = None
        if final_status in ("failed", "partial"):
            run_context = repository.get_run(db, run_id)
            default_error_code = (
                "SCHEDULED_X_RUN_FAILED"
                if run_context and run_context.get("trigger") == "scheduled"
                else "MANUAL_RUN_FAILED"
            )
            if isinstance(error_payload, str) and error_payload.strip():
                error_message = error_payload.strip()
                error_code = default_error_code
                error_action = "Review the run error and retry if appropriate."
                technical_context = ""
                retryable = False
            elif isinstance(error_payload, dict) and isinstance(error_payload.get("message"), str) and error_payload["message"].strip():
                error_message = error_payload["message"].strip()
                error_code = error_payload.get("code") if isinstance(error_payload.get("code"), str) and error_payload.get("code").strip() else default_error_code
                error_action = error_payload.get("action") if isinstance(error_payload.get("action"), str) else "Review the run error and retry if appropriate."
                technical_context = error_payload.get("technical_context") if isinstance(error_payload.get("technical_context"), str) else ""
                retryable = bool(error_payload.get("retryable", False))
            elif stop_reason:
                error_message = stop_reason
                error_code = default_error_code
                error_action = "Review the run error and retry if appropriate."
                technical_context = ""
                retryable = False
            elif error_payload is not None:
                return error_response(
                    code="INVALID_RUN_FINISH",
                    message="error must be a non-empty string or an object with a non-empty message.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            else:
                return error_response(
                    code="INVALID_RUN_FINISH",
                    message="A failed run requires a non-empty error or stop_reason.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            if stop_reason is None:
                stop_reason = error_message
            if stop_reason.lower() == "user_cancelled":
                return error_response(
                    code="INVALID_RUN_FINISH",
                    message="A failed run cannot use stop_reason 'user_cancelled'.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            error_record = {
                "source": "x",
                "code": error_code,
                "message": error_message,
                "action": error_action,
                "technical_context": technical_context,
                "retryable": retryable,
                "resolved": False,
            }
        elif error_payload is not None:
            return error_response(
                code="INVALID_RUN_FINISH",
                message="error is only valid when status is 'failed'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        outcome, updated = repository.finish_manual_run(
            db,
            run_id,
            status=persisted_status,
            finished_at=datetime.now(timezone.utc),
            counts=counts,
            stop_reason=stop_reason,
            error=error_record,
        )
        if outcome == "not_found":
            return error_response(
                code="RUN_NOT_FOUND",
                message=f"Run '{run_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if outcome == "idempotent":
            return success_response({**updated, "idempotent": True})
        if outcome == "conflict":
            return error_response(
                code="RUN_ALREADY_FINISHED",
                message=f"Run '{run_id}' already finished with status '{updated.get('status')}'.",
                status_code=status.HTTP_409_CONFLICT,
            )
        if outcome == "not_allowed":
            return error_response(
                code="RUN_FINISH_NOT_ALLOWED",
                message="Only manual or scheduled X runs can be finished through this endpoint.",
                status_code=status.HTTP_409_CONFLICT,
            )
        if outcome == "not_active":
            return error_response(
                code="RUN_NOT_ACTIVE",
                message=f"Run '{run_id}' is not active (status '{updated.get('status')}').",
                status_code=status.HTTP_409_CONFLICT,
            )
        if hasattr(db, "checkpoint"):
            try:
                db.checkpoint()
            except Exception:
                logger.exception("Failed to checkpoint finished run %s", run_id)
        return success_response({**updated, "idempotent": False})

    @app.get("/v1/x/checkpoints")
    def get_x_checkpoints_endpoint(
        limit: int = Query(100, ge=1, le=500),
        db: Any = Depends(get_db),
    ):
        """Retrieve recent tweet IDs for overlap checkpointing."""
        ids = repository.get_recent_tweet_ids(db, limit=limit)
        return success_response({"checkpoints": ids, "total": len(ids)})

    @app.get("/v1/x/captured-ids")
    def get_x_captured_ids_endpoint(db: Any = Depends(get_db)):
        """Return all captured tweet IDs for cheap collector dedup (D-072a)."""
        ids = repository.get_all_captured_tweet_ids(db)
        return success_response({"ids": ids, "total": len(ids)})

    @app.get("/v1/x/watchlist")
    def get_x_watchlist_endpoint():
        """Merged cloud-collector watchlist (config + locally persisted handles)."""
        try:
            from backend.tweet_intelligence import x_cloud_sync
        except ImportError:
            from tweet_intelligence import x_cloud_sync
        handles = x_cloud_sync.load_watchlist()
        return success_response({"handles": handles, "total": len(handles)})

    @app.post("/v1/x/watchlist")
    async def update_x_watchlist_endpoint(request: Request):
        """Persist additional watchlist handles to data/x_watchlist.json; returns merged list."""
        try:
            body = await request.json()
        except Exception:
            body = {}
        handles = body.get("handles") if isinstance(body, dict) else None
        if not isinstance(handles, list):
            return error_response(code="INVALID_HANDLES", message="Body must be {\"handles\": [...]}.",
                                  status_code=status.HTTP_400_BAD_REQUEST)
        try:
            from backend.tweet_intelligence import x_cloud_sync
        except ImportError:
            from tweet_intelligence import x_cloud_sync
        merged = await run_in_threadpool(x_cloud_sync.save_watchlist, handles)
        return success_response({"handles": merged, "total": len(merged)})

    @app.post("/v1/x/sync-cloud")
    async def sync_x_cloud_endpoint(request: Request, db: Any = Depends(get_db)):
        """Pull the Tier 1 cloud feed and ingest tweets Core does not already have.

        Optional body: {"feed_path": "..."} (local deterministic proof) or
        {"feed_url": "..."} (override). Defaults to the cloud-x-feed branch.
        """
        try:
            body = await request.json()
        except Exception:
            body = {}
        if not isinstance(body, dict):
            body = {}
        try:
            from backend.tweet_intelligence import x_cloud_sync
        except ImportError:
            from tweet_intelligence import x_cloud_sync
        stats = await run_in_threadpool(
            x_cloud_sync.sync_cloud_feed, db,
            feed_url=body.get("feed_url") or None,
            feed_path=body.get("feed_path") or None,
        )
        if stats.get("saved"):
            _wake_background_workers()
        return success_response(stats)

    # ------------------------------------------------------------------
    # Batch Ingestion
    # ------------------------------------------------------------------

    @app.post("/v1/x/batches")
    @app.post("/v1/x/ingest")
    def ingest_batch(
        raw_body: bytes = Depends(verify_bounded_body),
        db: Any = Depends(get_db),
    ):
        return commit_x_envelope(raw_body, db)

    def commit_x_envelope(raw_body: bytes, db: Any, *, staged_article: bool = False):
        """Shared atomic commit for direct envelopes and both staged formats."""
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed UTF-8 JSON payload: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(payload, dict):
            return error_response(code="INVALID_BATCH", message="Batch must be a JSON object.", status_code=400)
        run_id = payload.get("run_id")
        records = payload.get("records")
        manual_retry = payload.get("manual_retry", False)
        if type(manual_retry) is not bool:
            return error_response(code="INVALID_BATCH", message="manual_retry must be a boolean.", status_code=400)

        if not run_id or not isinstance(run_id, str):
            return error_response(
                code="INVALID_RUN_ID",
                message="Missing or invalid run_id.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(records, list) or not records:
            return error_response(
                code="INVALID_BATCH_SIZE",
                message="records must be a nonempty array.",
                action="Send the complete root and descendants as one envelope; stage bodies over the HTTP byte limit.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Pre-validate each record
        for rec in records:
            if not isinstance(rec, dict):
                return error_response(
                    code="INVALID_RECORD",
                    message="Each record in batch must be a JSON object.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            k = rec.get("kind")
            if k not in ("tweet", "thread", "article", "author"):
                return error_response(code="INVALID_RECORD", message="Unsupported X record kind.", status_code=400)
            if k == "tweet" and not rec.get("tweet_id"):
                return error_response(
                    code="INVALID_RECORD",
                    message="Tweet record missing required 'tweet_id'.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            if k == "article" and not rec.get("article_id"):
                return error_response(
                    code="INVALID_RECORD",
                    message="Article record missing required 'article_id'.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            if k == "thread" and not rec.get("thread_id"):
                return error_response(
                    code="INVALID_RECORD",
                    message="Thread record missing required 'thread_id'.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

        # Durable retry receipts live in the existing run row, not another table.
        batch_key = hashlib.sha256(json.dumps(records, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        started = perf_counter()
        activity = {"run_id": run_id, "batch_key": batch_key, "records": len(records),
                    "started_at": datetime.now(timezone.utc).isoformat(), "phase": "reading_run"}
        app.state.x_batch_activity = activity
        try:
            run = repository.get_run(db, run_id)
            if not run:
                return error_response(code="RUN_NOT_FOUND", message="Unknown run_id.", status_code=404)
            receipt = (run.get("coverage") or {}).get("x_batch_receipts", {}).get(batch_key)
            if receipt:
                with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
                    conn.execute("BEGIN TRANSACTION")
                    try:
                        repository.resolve_committed_delivery(conn, run_id, batch_key)
                        conn.execute("COMMIT")
                    except Exception:
                        conn.execute("ROLLBACK")
                        raise
                app.state.x_batch_activity = {**activity, "phase": "replayed", "total_ms": (perf_counter() - started) * 1000}
                return success_response({**receipt, "replayed": True})

            if run.get("stop_reason") == "user_cancelled" and not manual_retry:
                return error_response(code="RUN_CANCELLED", message="Run stopped; full source remains queued for explicit manual Retry.",
                                      retryable=False, status_code=409)

            get_ingestion_disk_guard().require_space()

            embedding_started = perf_counter()
            activity = {**activity, "phase": "embedding"}
            app.state.x_batch_activity = activity
            engine = getattr(app.state, "embedding_engine", None)
            # Finish CPU work before taking the owner transaction lock.
            for rec in records:
                if rec.get("kind") in ("tweet", "article") and rec.get("embeddings") is None:
                    text = rec.get("clean_text") or rec.get("raw_text") or rec.get("text") or rec.get("content_text") or ""
                    if not text.strip():
                        continue
                    try:
                        embs, spans, model = search.generate_content_embeddings(text, engine=engine)
                    except Exception as exc:
                        # Indexing never blocks capture (OF-048, OF-081). The source is still
                        # written, without vectors, and the failure channel below names it.
                        logger.warning(
                            "Embedding unavailable for %s: %s",
                            rec.get("tweet_id") or rec.get("article_id"), exc,
                        )
                        continue
                    if embs and spans and len(embs) == len(spans):
                        rec.update(embeddings=embs, chunk_spans=spans, model_name=model)

            embedding_ms = (perf_counter() - embedding_started) * 1000
            waiting = perf_counter()
            activity = {**activity, "phase": "waiting_for_database", "embedding_ms": embedding_ms}
            app.state.x_batch_activity = activity
            saved = 0
            updated = 0
            indexing_failures = []
            with db.transaction() if hasattr(db, "transaction") else nullcontext(db) as conn:
                writing = perf_counter()
                lock_wait_ms = (writing - waiting) * 1000
                activity = {**activity, "phase": "writing", "lock_wait_ms": lock_wait_ms}
                app.state.x_batch_activity = activity
                conn.execute("BEGIN TRANSACTION")
                try:
                    current = repository.get_run(conn, run_id)
                    receipt = (current.get("coverage") or {}).get("x_batch_receipts", {}).get(batch_key)
                    if receipt:
                        conn.execute("ROLLBACK")
                        app.state.x_batch_activity = {**activity, "phase": "replayed", "total_ms": (perf_counter() - started) * 1000}
                        return success_response({**receipt, "replayed": True})
                    if current.get("stop_reason") == "user_cancelled" and not manual_retry:
                        conn.execute("ROLLBACK")
                        app.state.x_batch_activity = {**activity, "phase": "cancelled"}
                        return error_response(code="RUN_CANCELLED", message="Run stopped; full source remains queued for explicit manual Retry.",
                                              retryable=False, status_code=409)
                    get_ingestion_disk_guard().require_space()
                    for rec in records:
                        # Auto-upsert author metadata if present
                        author_id = rec.get("author_id")
                        if not author_id and rec.get("author_handle"):
                            clean_handle = rec.get("author_handle").lstrip("@").strip().lower()
                            author_id = f"author_{clean_handle}"
                            rec["author_id"] = author_id

                        if author_id and (rec.get("author_handle") or rec.get("author_name")):
                            repository.upsert_author(
                                conn,
                                {
                                    "author_id": author_id,
                                    "platform": "x",
                                    "handle": rec.get("author_handle"),
                                    "name": rec.get("author_name"),
                                },
                            )

                        kind = rec.get("kind")
                        if kind == "tweet" or "tweet_id" in rec:
                            tweet_id = rec["tweet_id"]
                            existing = repository.get_tweet(conn, tweet_id)
                            if existing:
                                updated += 1
                            else:
                                saved += 1
                            stored = repository.upsert_tweet(conn, rec, embed_if_missing=False)
                            if (stored.get('clean_text') or stored.get('raw_text') or '').strip() and not stored.get('embeddings'):
                                indexing_failures.append((tweet_id, 'tweet', stored.get('url'), stored.get('model_name')))

                        elif kind == "article" or "article_id" in rec:
                            article_id = rec["article_id"]
                            existing = repository.get_article(conn, article_id)
                            if existing:
                                updated += 1
                            else:
                                saved += 1
                            if staged_article:
                                rec["full_body_checked_at"] = datetime.now(timezone.utc)
                            stored = repository.upsert_article(conn, rec, embed_if_missing=False)
                            if (stored.get('text') or stored.get('raw_text') or '').strip() and not stored.get('embeddings'):
                                indexing_failures.append((article_id, 'article', stored.get('url'), stored.get('model_name')))

                        elif kind == "thread" or "thread_id" in rec:
                            thread_id = rec["thread_id"]
                            existing = repository.get_thread(conn, thread_id)
                            if existing:
                                updated += 1
                            else:
                                saved += 1
                            repository.upsert_thread(conn, rec)

                        elif kind == "author" or ("author_id" in rec and "author_handle" in rec):
                            existing = repository.get_author(conn, rec["author_id"])
                            if existing:
                                updated += 1
                            else:
                                saved += 1
                            repository.upsert_author(conn, rec)

                    # A verified root tweet does not repair its partial thread in the same batch.
                    partial_ids = {rec.get("thread_id") for rec in records if rec.get("kind") == "thread" and rec.get("coverage_state") != "complete"}
                    # Resolve matching errors for successfully committed records
                    for rec in records:
                        rec_id = rec.get("tweet_id") or rec.get("article_id") or rec.get("thread_id") or rec.get("author_id")
                        rec_url = rec.get("url")
                        if rec_id not in partial_ids and rec_id not in {item[0] for item in indexing_failures} and rec.get("content_state") not in ("partial", "preview", "failed"):
                            repository.resolve_matching_errors(conn, run_id=run_id, item_id=rec_id, item_url=rec_url)

                    for item_id, item_kind, item_url, model_name in indexing_failures:
                        existing_errors = (repository.get_run(conn, run_id) or {}).get('errors') or []
                        if any(error.get('code') == 'EMBEDDING_FAILED' and error.get('item_id') == item_id and error.get('item_kind') == item_kind and not error.get('resolved') for error in existing_errors):
                            continue
                        now = datetime.now(timezone.utc).isoformat()
                        repository.append_run_error(conn, run_id, {
                            'source': 'x', 'stage': 'embedding', 'code': 'EMBEDDING_FAILED',
                            'item_id': item_id, 'item_kind': item_kind, 'item_url': item_url,
                            'message': 'Full source saved, but semantic indexing is unavailable for this item.',
                            'action': 'Restore the embedding model, then retry missing embeddings in Diagnostics.',
                            'technical_context': f'Model {model_name or "all-MiniLM-L6-v2"} produced no stored vectors.',
                            'retryable': True, 'resolved': False, 'first_seen_at': now, 'last_seen_at': now,
                        })

                    # Update run progress counts
                    run = repository.get_run(conn, run_id)
                    if run:
                        counts = run.get("counts") or {}
                        counts["records_processed"] = counts.get("records_processed", 0) + len(records)
                        counts["saved"] = counts.get("saved", 0) + saved
                        counts["updated"] = counts.get("updated", 0) + updated
                        coverage = run.get("coverage") or {}
                        receipts = coverage.get("x_batch_receipts") or {}
                        receipts[batch_key] = {"accepted": len(records), "saved": saved, "updated": updated, "run_id": run_id,
                                               "timing_ms": {"embedding": embedding_ms, "database_lock_wait": lock_wait_ms,
                                                             "record_writes": (perf_counter() - writing) * 1000}}
                        coverage["x_batch_receipts"] = receipts
                        repository.update_run_status(conn, run_id, status=run["status"], counts=counts, coverage=coverage)
                    committing = perf_counter()
                    app.state.x_batch_activity = {**activity, "phase": "committing"}
                    repository.resolve_committed_delivery(conn, run_id, batch_key)
                    conn.execute("COMMIT")
                    app.state.x_batch_activity = {**activity, "phase": "committed",
                        "commit_ms": (perf_counter() - committing) * 1000, "total_ms": (perf_counter() - started) * 1000}
                    _wake_background_workers()
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
        except IngestionDiskUnavailable as exc:
            app.state.x_batch_activity = {**activity, "phase": "waiting_for_disk", "total_ms": (perf_counter() - started) * 1000}
            return disk_failure(exc)
        except Exception as exc:
            app.state.x_batch_activity = {**activity, "phase": "failed", "total_ms": (perf_counter() - started) * 1000}
            # Commit failure: record durable error and return failure envelope without acknowledging
            err = {
                "source": "x",
                "code": "DB_COMMIT_FAILED",
                "message": f"DuckDB batch commit failed: {exc}",
                "action": "Retain batch in IndexedDB outbox and retry.",
                "technical_context": str(exc),
                "retryable": True,
            }
            log_error(db, run_id, err, errors_log_path=app.state.errors_log_path)
            return error_response(
                code="DB_COMMIT_FAILED",
                message=f"Database commit failed: {exc}",
                retryable=True,
                action="Retain batch in outbox and retry.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Post-commit pool hygiene: return unused cached blocks when the pool
        # is crowding its ceiling (no-op below threshold, outside any txn).
        _release_full = getattr(db, "release_cached_blocks_if_full", None)
        if callable(_release_full):
            try:
                _release_full()
            except Exception:
                pass

        # Acknowledgement returned ONLY after successful DB commit
        return success_response(
            {
                "accepted": len(records),
                "saved": saved,
                "updated": updated,
                "run_id": run_id,
            }
        )

    # ------------------------------------------------------------------
    # Content Chunk Staging
    # ------------------------------------------------------------------

    @app.post("/v1/x/content-chunks")
    def upload_content_chunk(
        raw_body: bytes = Depends(verify_bounded_body),
        db: Any = Depends(get_db),
    ):
        """Receive and stage content chunk in data/staging. On final, verify SHA-256 and commit item."""
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed UTF-8 JSON chunk: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(payload, dict):
            return error_response(code="INVALID_RECORD", message="Chunk must be a JSON object.", status_code=400)
        if type(payload.get("final", False)) is not bool:
            return error_response(code="INVALID_RECORD", message="final must be a boolean.", status_code=400)
        run_id = payload.get("run_id")
        item_key = payload.get("item_key")
        kind = payload.get("kind", "article")
        source_url = payload.get("source_url", "")
        ordinal = payload.get("ordinal")
        is_final = bool(payload.get("final", False))
        bytes_b64 = payload.get("bytes_b64", "")
        final_sha256 = payload.get("final_sha256")

        if not item_key or not isinstance(item_key, str):
            return error_response(
                code="INVALID_ITEM_KEY",
                message="item_key is required.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if kind not in ("tweet", "article", "batch"):
            return error_response(code="INVALID_RECORD", message="Unsupported staged content kind.", status_code=400)
        if kind == "batch" and not re.fullmatch(r"batch_[0-9a-f]{64}", item_key):
            return error_response(code="INVALID_ITEM_KEY", message="Batch staging requires its SHA-256 item key.", status_code=400)

        if ordinal is None or type(ordinal) is not int or ordinal < 0:
            return error_response(
                code="INVALID_ORDINAL",
                message="ordinal must be a non-negative integer.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            chunk_raw = base64.b64decode(bytes_b64, validate=True)
        except Exception as exc:
            return error_response(
                code="INVALID_BASE64",
                message=f"Could not decode base64 chunk: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if len(chunk_raw) > MAX_REQUEST_BYTES:
            return error_response(
                code="CHUNK_TOO_LARGE",
                message=f"Decoded chunk exceeds {MAX_REQUEST_BYTES} bytes.",
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            )

        try:
            get_ingestion_disk_guard().require_space()
        except IngestionDiskUnavailable as exc:
            return disk_failure(exc)

        # Write chunk into staging file
        staging_dir = Path(app.state.staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c if c.isalnum() or c in ("-", "_", ".") else "_" for c in item_key)
        staging_file = staging_dir / f"{safe_name}{'.batch' if kind == 'batch' else ''}.staged"

        chunk_record = {
            "ordinal": ordinal,
            "final": is_final,
            "bytes_b64": bytes_b64,
            "final_sha256": final_sha256,
            "metadata": {
                k: v
                for k, v in payload.items()
                if k not in ("bytes_b64", "ordinal", "final", "final_sha256")
            },
        }

        try:
            with open(staging_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(chunk_record) + "\n")
        except Exception as exc:
            return error_response(
                code="STAGING_WRITE_FAILED",
                message=f"Failed to write staging chunk: {exc}",
                retryable=True,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if not is_final:
            return success_response(
                {
                    "item_key": item_key,
                    "ordinal": ordinal,
                    "staged": True,
                    "final": False,
                }
            )

        # On final=True: enforce valid final_sha256
        if not final_sha256 or not isinstance(final_sha256, str) or len(final_sha256.strip()) != 64:
            err_obj = {
                "source": "x",
                "code": "MISSING_FINAL_SHA256",
                "message": f"final_sha256 (64-character hex string) is required on final chunk for '{item_key}'.",
                "action": "Provide valid final_sha256 hash on final chunk.",
                "retryable": True,
                "item_key": item_key,
                "item_url": source_url,
            }
            log_error(db, run_id, err_obj, errors_log_path=app.state.errors_log_path)
            if kind == "article":
                repository.upsert_article(
                    db,
                    {
                        "article_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "text": "",
                        "content_state": "partial",
                        "content_error": "Missing or invalid final_sha256 on final chunk.",
                    },
                )
            elif kind == "tweet":
                repository.upsert_tweet(
                    db,
                    {
                        "tweet_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "clean_text": "",
                        "content_state": "partial",
                        "content_error": "Missing or invalid final_sha256 on final chunk.",
                    },
                )
            return error_response(
                code="MISSING_FINAL_SHA256",
                message=err_obj["message"],
                retryable=True,
                action=err_obj["action"],
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Read all chunks, verify contiguous ordinals 0..N-1 and SHA-256
        chunks: List[Dict[str, Any]] = []
        try:
            with open(staging_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        chunks.append(json.loads(line))
        except Exception as exc:
            return error_response(
                code="STAGING_READ_FAILED",
                message=f"Failed to read staged chunks: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Deduplicate and sort chunks by ordinal
        by_ordinal = {}
        for c in chunks:
            by_ordinal[c["ordinal"]] = c
        sorted_ordinals = sorted(by_ordinal.keys())

        # Check contiguous ordinals 0..N-1
        expected_ordinals = list(range(len(sorted_ordinals)))
        if sorted_ordinals != expected_ordinals:
            # Leave partial state and log actionable error in runs.errors
            err_obj = {
                "source": "x",
                "code": "CHUNK_SEQUENCE_CORRUPT",
                "message": f"Contiguous ordinal check failed for '{item_key}'. Expected 0 to {len(sorted_ordinals)-1}, got {sorted_ordinals}",
                "action": "Re-upload missing chunks starting from ordinal 0.",
                "retryable": True,
                "item_key": item_key,
                "item_url": source_url,
                "technical_context": f"staged_file: {staging_file}",
            }
            log_error(db, run_id, err_obj, errors_log_path=app.state.errors_log_path)
            # Upsert partial item to preserve knowledge of failure
            if kind == "article":
                repository.upsert_article(
                    db,
                    {
                        "article_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "text": "",
                        "content_state": "partial",
                        "content_error": "Contiguous ordinal check failed during staged upload.",
                    },
                )
            elif kind == "tweet":
                repository.upsert_tweet(
                    db,
                    {
                        "tweet_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "clean_text": "",
                        "content_state": "partial",
                        "content_error": "Contiguous ordinal check failed during staged upload.",
                    },
                )
            return error_response(
                code="CHUNK_SEQUENCE_CORRUPT",
                message=f"Staged chunks for '{item_key}' are not contiguous: expected 0 to {len(sorted_ordinals)-1}, got {sorted_ordinals}",
                retryable=True,
                action="Re-upload all chunks from ordinal 0.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Concatenate raw bytes
        reassembled_bytes = b"".join(
            base64.b64decode(by_ordinal[o]["bytes_b64"]) for o in sorted_ordinals
        )
        calculated_sha = hashlib.sha256(reassembled_bytes).hexdigest()

        if calculated_sha.lower() != final_sha256.lower():
            # Mismatched SHA-256
            err_obj = {
                "source": "x",
                "code": "CHUNK_SHA256_MISMATCH",
                "message": f"SHA-256 mismatch for '{item_key}': expected {final_sha256}, got {calculated_sha}",
                "action": "Re-chunk original content and retry upload.",
                "retryable": True,
                "item_key": item_key,
                "item_url": source_url,
                "technical_context": f"staged_file: {staging_file}",
            }
            log_error(db, run_id, err_obj, errors_log_path=app.state.errors_log_path)
            if kind == "article":
                repository.upsert_article(
                    db,
                    {
                        "article_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "text": "",
                        "content_state": "partial",
                        "content_error": f"SHA-256 verification mismatch: expected {final_sha256}, computed {calculated_sha}",
                    },
                )
            elif kind == "tweet":
                repository.upsert_tweet(
                    db,
                    {
                        "tweet_id": item_key,
                        "url": source_url,
                        "raw_text": "",
                        "clean_text": "",
                        "content_state": "partial",
                        "content_error": f"SHA-256 verification mismatch: expected {final_sha256}, computed {calculated_sha}",
                    },
                )
            return error_response(
                code="CHUNK_SHA256_MISMATCH",
                message=f"Full content SHA-256 mismatch for '{item_key}': expected {final_sha256}, got {calculated_sha}",
                retryable=True,
                action="Re-chunk and re-upload item.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Use the normal atomic ingest and durable receipt for staged envelopes.
        if kind == "batch":
            if item_key != f"batch_{calculated_sha}":
                return error_response(code="CHUNK_SHA256_MISMATCH", message="Batch key does not match verified bytes.", status_code=400)
            try:
                batch_payload = json.loads(reassembled_bytes.decode("utf-8"))
                if not isinstance(batch_payload, dict) or batch_payload.get("run_id") != run_id:
                    raise ValueError("Staged batch run does not match upload run")
            except (ValueError, UnicodeError) as exc:
                return error_response(code="INVALID_JSON", message=str(exc), status_code=400)
            if "manual_retry" in payload:
                batch_payload["manual_retry"] = payload["manual_retry"]
                reassembled_bytes = json.dumps(batch_payload, ensure_ascii=False).encode("utf-8")
            response = ingest_batch(raw_body=reassembled_bytes, db=db)
            if response.status_code == 200:
                staging_file.unlink(missing_ok=True)
            return response

        # Adapt the legacy whole-item transport to the same atomic receipt contract.
        # Never replace undecodable source bytes or delete staging before durable ACK.
        try:
            full_text = reassembled_bytes.decode("utf-8")
        except UnicodeError as exc:
            return error_response(code="INVALID_UTF8", message=str(exc), status_code=400)
        merged_meta = {}
        for o in sorted_ordinals:
            merged_meta.update(by_ordinal[o].get("metadata", {}))
        transport_fields = {"run_id", "item_key", "kind", "source_url", "manual_retry",
                            "embeddings", "chunk_spans", "model_name"}
        record = {key: value for key, value in merged_meta.items() if key not in transport_fields}
        record.update(kind=kind, url=source_url, raw_text=full_text, content_state="complete")
        record["article_id" if kind == "article" else "tweet_id"] = item_key
        record["text" if kind == "article" else "clean_text"] = full_text
        envelope = {"run_id": run_id, "records": [record], "manual_retry": payload.get("manual_retry", False)}
        response = commit_x_envelope(json.dumps(envelope, ensure_ascii=False).encode("utf-8"),
                                     db, staged_article=kind == "article")
        if response.status_code != 200:
            return response
        receipt = json.loads(response.body)["data"]
        staging_file.unlink(missing_ok=True)
        return success_response({**receipt, "item_key": item_key, "committed": True, "sha256": calculated_sha})

    # ------------------------------------------------------------------
    # Item Retrieval
    # ------------------------------------------------------------------

    @app.get("/v1/tweets/{tweet_id}")
    def get_tweet(tweet_id: str, db: Any = Depends(get_db)):
        """Retrieve complete stored tweet."""
        tweet = repository.get_tweet(db, tweet_id)
        if not tweet:
            return error_response(
                code="TWEET_NOT_FOUND",
                message=f"Tweet '{tweet_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(tweet)

    @app.get("/v1/threads/{thread_id}")
    def get_thread(thread_id: str, db: Any = Depends(get_db)):
        """Retrieve complete stored thread."""
        thread = repository.get_thread(db, thread_id)
        if not thread:
            return error_response(
                code="THREAD_NOT_FOUND",
                message=f"Thread '{thread_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(thread)

    @app.get("/v1/articles/by-url")
    def get_article_by_url(url: str = Query(..., description="Canonical X article URL"), db: Any = Depends(get_db)):
        """Retrieve complete stored article by canonical URL."""
        article = repository.get_article_by_url(db, url)
        if not article:
            return error_response(
                code="ARTICLE_NOT_FOUND",
                message=f"Article with URL '{url}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(article)

    @app.get("/v1/articles/{article_id}")
    def get_article(article_id: str, db: Any = Depends(get_db)):
        """Retrieve complete stored article by ID."""
        article = repository.get_article(db, article_id)
        if not article:
            return error_response(
                code="ARTICLE_NOT_FOUND",
                message=f"Article '{article_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(article)

    # ------------------------------------------------------------------
    # Channel Management & YouTube Pipeline (Packet 6 / Gate 13 & 14)
    # ------------------------------------------------------------------

    @app.api_route("/v1/channels/resolve", methods=["GET", "POST"])
    async def resolve_channel_endpoint(request: Request):
        """Resolve YouTube channel handle or canonical URL."""
        input_str: Optional[str] = None
        if request.method == "POST":
            try:
                body = await request.json()
                if isinstance(body, dict):
                    input_str = body.get("input") or body.get("input_str") or body.get("url")
            except Exception:
                pass
        else:
            input_str = request.query_params.get("input_str") or request.query_params.get("input") or request.query_params.get("url")

        if not input_str:
            return error_response(
                code="INVALID_INPUT",
                message="Channel input string is required.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            resolved = await asyncio.to_thread(channels.resolve_channel_input, input_str)
            return success_response(resolved)
        except ValueError as exc:
            err_msg = str(exc)
            if "credentials" in err_msg.lower():
                code = "CREDENTIALS_REJECTED"
            elif "video link" in err_msg.lower():
                code = "VIDEO_LINK_REJECTED"
            elif "exceeds maximum length" in err_msg.lower():
                code = "INPUT_TOO_LONG"
            else:
                code = "INVALID_CHANNEL_INPUT"
            return error_response(
                code=code,
                message=err_msg,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    @app.post("/v1/channels", status_code=status.HTTP_201_CREATED)
    async def add_channel_endpoint(request: Request, background_tasks: BackgroundTasks, db: Any = Depends(get_db)):
        """Add a YouTube channel with re-add deduplication (Gate 13)."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await run_in_threadpool(_add_channel_from_body, body, background_tasks, db)

    def _add_channel_from_body(body, background_tasks, db):
        if not isinstance(body, dict):
            return error_response(
                code="INVALID_BODY",
                message="Request body must be a JSON object.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        channel_id = body.get("channel_id")
        input_str = body.get("input") or body.get("url") or body.get("handle")
        name = body.get("name")
        handle = body.get("handle")
        rss_url = body.get("rss_url")
        preferred_languages = body.get("preferred_languages")
        if preferred_languages is not None and (not isinstance(preferred_languages,list) or not preferred_languages or any(not isinstance(code,str) or not re.fullmatch(r'[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*',code) for code in preferred_languages)):
            return error_response('INVALID_LANGUAGES','Enter a nonempty list of language codes such as en or en-US.',status_code=400)
        if 'enabled' in body and type(body['enabled']) is not bool:
            return error_response('INVALID_ENABLED','Channel enabled must be true or false.',status_code=400)

        if not channel_id and input_str:
            try:
                resolved = channels.resolve_channel_input(input_str)
                channel_id = resolved["channel_id"]
                name = name or resolved.get("name")
                handle = handle or resolved.get("handle")
                rss_url = rss_url or resolved.get("rss_url")
            except ValueError as exc:
                return error_response(
                    code="INVALID_CHANNEL_INPUT",
                    message=str(exc),
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

        if not channel_id:
            return error_response(
                code="MISSING_CHANNEL_ID",
                message="Channel ID or resolvable input is required.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if preferred_languages is None and repository.get_channel(db, channel_id) is None:
            preferred_languages = get_config().load_settings().get("channels", {}).get("preferred_languages", ["en"])

        try:
            record = channels.add_channel(
                db,
                channel_id=channel_id,
                preferred_languages=preferred_languages,
                name=name,
                handle=handle,
                rss_url=rss_url,
                enabled=body.get("enabled", True),
            )
            # Automatic YouTube Ingestion: trigger immediate background sync of videos and transcripts
            if record.get("enabled"):
                with db.transaction():
                    run_request = get_scheduler().execute_manual_run(source="youtube", db=db)
                    scheduler.queue_youtube_channel(db, run_request["run_id"], channel_id)
                if not run_request["coalesced"]:
                    background_tasks.add_task(
                        app.state.manual_youtube_job, db, run_request["run_id"],
                        _configured_max_videos_per_channel(get_config()), [channel_id],
                        pipeline=app.state.youtube_pipeline, should_stop=app.state.shutdown_event.is_set,
                    )
            return success_response(record, status_code=status.HTTP_201_CREATED)
        except Exception as exc:
            return error_response(
                code="ADD_CHANNEL_FAILED",
                message=str(exc),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    @app.get("/v1/channels")
    def list_channels_endpoint(
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
        enabled_only: bool = Query(False),
        db: Any = Depends(get_db),
    ):
        """List YouTube channels."""
        items = channels.list_channels(db, limit=limit, offset=offset, enabled_only=enabled_only)
        for item in items:
            if "name" in item and "title" not in item:
                item["title"] = item["name"]
        return success_response(items)

    @app.get("/v1/channels/{channel_id}")
    def get_channel_endpoint(channel_id: str, db: Any = Depends(get_db)):
        """Get YouTube channel by channel_id."""
        channel = repository.get_channel(db, channel_id)
        if not channel:
            return error_response(
                code="CHANNEL_NOT_FOUND",
                message=f"Channel '{channel_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if "name" in channel and "title" not in channel:
            channel["title"] = channel["name"]
        return success_response(channel)

    @app.patch("/v1/channels/{channel_id}")
    async def update_channel_endpoint(channel_id: str, request: Request, db: Any = Depends(get_db)):
        """Update channel settings."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await run_in_threadpool(_update_channel_from_body, body, channel_id, db)

    def _update_channel_from_body(body, channel_id, db):
        if not isinstance(body, dict):
            return error_response(
                code="INVALID_BODY",
                message="Request body must be a JSON object.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        languages=body.get('preferred_languages')
        if languages is not None and (not isinstance(languages,list) or not languages or any(not isinstance(code,str) or not re.fullmatch(r'[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*',code) for code in languages)):
            return error_response('INVALID_LANGUAGES','Enter a nonempty list of language codes such as en or en-US.',status_code=400)
        for field in ('enabled','include_shorts','include_live','include_archived_live'):
            if field in body and type(body[field]) is not bool:
                return error_response('INVALID_ENABLED',f'Channel {field} must be true or false.',status_code=400)
        previous=repository.get_channel(db,channel_id)
        try:
            updated = channels.update_channel(
                db,
                channel_id=channel_id,
                enabled=body.get("enabled"),
                preferred_languages=body.get("preferred_languages"),
                status=body.get("status"),
                include_shorts=body.get('include_shorts'),
                include_live=body.get('include_live'),
                include_archived_live=body.get('include_archived_live'),
            )
            if languages is not None and previous and languages!=previous.get('preferred_languages'):
                # Existing tracks remain whole and searchable while the next
                # batch asks the public caption library for the new preference.
                repository._execute(db,"UPDATE videos SET transcript_status='pending',retry_attempts=0,retry_after=NULL WHERE channel_id=? AND transcript_status NOT IN ('fetching','pending')",[channel_id])
            return success_response(updated)
        except ValueError as exc:
            return error_response(
                code="CHANNEL_NOT_FOUND",
                message=str(exc),
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @app.delete("/v1/channels/{channel_id}")
    def soft_remove_channel_endpoint(channel_id: str, db: Any = Depends(get_db)):
        """Soft remove channel (sets status='paused', disabled; does NOT delete videos/transcripts)."""
        try:
            removed = channels.soft_remove_channel(db, channel_id)
            return success_response(removed)
        except ValueError as exc:
            return error_response(
                code="CHANNEL_NOT_FOUND",
                message=str(exc),
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @app.post("/v1/youtube/sync")
    async def sync_youtube_endpoint(request: Request, db: Any = Depends(get_db)):
        """Trigger YouTube pipeline coordinator (RSS discovery + isolated transcript workers)."""
        try:
            body = await request.json()
        except Exception:
            body = {}

        channel_ids = body.get("channel_ids") if isinstance(body, dict) else None
        timeout = body.get("timeout_per_video", 120) if isinstance(body, dict) else 120
        run_id = body.get("run_id") if isinstance(body, dict) else None
        created_run = False
        run_status = "success"
        run_error = None
        if not run_id:
            run_req = scheduler.execute_manual_run(db=db, config=get_config(), source="youtube")
            run_id = run_req["run_id"]
            created_run = not run_req.get("coalesced", False)
        try:
            summary = await asyncio.to_thread(
                app.state.youtube_pipeline,
                db,
                run_id=run_id,
                channel_ids=channel_ids,
                timeout_per_video=timeout,
                max_videos_per_channel=_configured_max_videos_per_channel(get_config()),
            )
        except scheduler.RunShutdown:
            raise
        except Exception as exc:
            if created_run:
                run = repository.get_run(db, run_id) or {}
                repository.finish_manual_youtube_run(
                    db, run_id, status="failed", finished_at=datetime.now(timezone.utc),
                    counts=run.get("counts") or {},
                    error={"source":"youtube","code":"YOUTUBE_PIPELINE_FAILED","message":str(exc),"resolved":False},
                )
            raise
        if created_run:
            counts = {
                "channels_synced": int((summary or {}).get("channels_synced", 0) or 0),
                "transcripts_completed": int((summary or {}).get("transcripts_completed", 0) or 0),
                "transcripts_failed": int((summary or {}).get("transcripts_failed", 0) or 0),
                "gaps_detected": len((summary or {}).get("gaps_detected", []) or []),
            }
            failed = counts["transcripts_failed"]
            completed = counts["transcripts_completed"]
            if (summary or {}).get("errors"):
                run_status = "partial" if completed > 0 else "failed"
                run_error = {"source":"youtube","code":"YOUTUBE_SYNC_ERRORS","message":str((summary.get("errors") or ["sync errors"])[0])[:500],"resolved":False}
            elif failed > 0 and completed > 0:
                run_status = "partial"
            repository.finish_manual_youtube_run(db, run_id, status=run_status, finished_at=datetime.now(timezone.utc), counts=counts, error=run_error)
        if isinstance(summary, dict):
            summary.setdefault("run_id", run_id)
        return success_response(summary)

    @app.get("/v1/videos/{video_id}")
    def get_video(video_id: str, db: Any = Depends(get_db)):
        """Retrieve stored video."""
        video = repository.get_video(db, video_id)
        if not video:
            return error_response(
                code="VIDEO_NOT_FOUND",
                message=f"Video '{video_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return success_response(video)

    @app.get("/v1/channels/{channel_id}/videos")
    def get_channel_videos(
        channel_id: str,
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        db: Any = Depends(get_db),
    ):
        """List videos and lightweight transcript artifact summaries for one channel."""
        channel = repository.get_channel(db, channel_id)
        if not channel:
            return error_response(
                code="CHANNEL_NOT_FOUND",
                message=f"Channel '{channel_id}' not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        total_row = db.execute(
            "SELECT COUNT(*) FROM videos WHERE channel_id = ?", [channel_id]
        ).fetchone()
        total = int(total_row[0]) if total_row else 0

        video_rows = db.execute(
            """
            SELECT video_id, title, url, published_at, transcript_status, transcript_error, content_kind
            FROM videos
            WHERE channel_id = ?
            ORDER BY published_at DESC NULLS LAST, video_id ASC
            LIMIT ? OFFSET ?
            """,
            [channel_id, limit, offset],
        ).fetchall()
        page_ids = [row[0] for row in video_rows]
        tracks_by_video: Dict[str, List[Dict[str, Any]]] = {video_id: [] for video_id in page_ids}

        if page_ids:
            # Keep nested transcript decoding within the same small batch as search.
            track_rows = []
            for start in range(0, len(page_ids), 8):
                track_ids = page_ids[start:start + 8]
                placeholders = ','.join('?' for _ in track_ids)
                with db.transaction():
                    # Do not decode nested vectors alongside the JSON source artifacts.
                    vector_counts = {
                        (video_id, language, generated): count
                        for video_id, language, generated, count in db.execute(
                            f'SELECT video_id, language, is_generated, COALESCE(array_length(embeddings), 0) '
                            f'FROM transcripts WHERE video_id IN ({placeholders})', track_ids,
                        ).fetchall()
                    }
                    summaries = db.execute(
                        f"""
                        SELECT t.video_id, t.language, t.is_generated, t.content_sha256,
                               t.fetched_at, t.source_cue_count, t.last_cue_end_ms,
                               t.content_state, t.completion_error, t.model_name,
                               COALESCE(length(t.text), 0) AS parent_text_chars,
                               COALESCE(json_array_length(t.cues), 0) AS cue_count,
                               COALESCE(json_array_length(t.chunk_spans), 0) AS chunk_count
                        FROM transcripts t
                        WHERE t.video_id IN ({placeholders})
                        ORDER BY t.video_id, t.language, t.is_generated
                        """,
                        track_ids,
                    ).fetchall()
                track_rows.extend((*row, vector_counts[row[:3]]) for row in summaries)
            for row in track_rows:
                (
                    video_id, language, is_generated, content_sha256, fetched_at,
                    source_cue_count, last_cue_end_ms, content_state, completion_error,
                    model_name, parent_text_chars, cue_count, chunk_count, embedding_count,
                ) = row
                embedding_count = int(embedding_count or 0)
                chunk_count = int(chunk_count or 0)
                track = {
                    "language": language,
                    "is_generated": is_generated,
                    "content_sha256": content_sha256,
                    "fetched_at": fetched_at,
                    "source_cue_count": source_cue_count,
                    "cue_count": int(cue_count or 0),
                    "last_cue_end_ms": last_cue_end_ms,
                    "content_state": content_state,
                    "completion_error": completion_error,
                    "has_parent_text": int(parent_text_chars or 0) > 0,
                    "parent_text_chars": int(parent_text_chars or 0),
                    "has_cues": int(cue_count or 0) > 0,
                    "chunk_count": chunk_count,
                    "has_embeddings": embedding_count > 0,
                    "embedding_count": embedding_count,
                    "embedding_dimensions": 384 if embedding_count else None,
                    "chunks_match_embeddings": chunk_count > 0 and chunk_count == embedding_count,
                    "model_name": model_name,
                }
                tracks_by_video[video_id].append(track)

        items = [
            {
                "video_id": row[0],
                "title": row[1],
                "url": row[2],
                "published_at": row[3],
                "transcript_status": row[4],
                "transcript_error": row[5],
                "content_kind": row[6],
                "transcripts": tracks_by_video[row[0]],
            }
            for row in video_rows
        ]
        return success_response({"channel_id": channel_id, "items": items, "total": total, "limit": limit, "offset": offset})

    @app.get("/v1/transcripts/{video_id}")
    def get_transcript(
        video_id: str,
        language: Optional[str] = Query(None, description="Transcript language code"),
        is_generated: Optional[bool] = Query(None, description="Whether transcript is auto-generated"),
        include_embeddings: bool = Query(True),
        db: Any = Depends(get_db),
    ):
        """Retrieve stored transcript(s). If language and is_generated provided, returns single track; else returns all retained tracks."""
        projection = '*' if include_embeddings else '* EXCLUDE (embeddings, chunk_spans)'

        if language is not None and is_generated is not None:
            transcript = repository.get_transcript(
                db, video_id, language=language, is_generated=is_generated,
                include_embeddings=include_embeddings,
            )
            if not transcript:
                return error_response(
                    code="TRANSCRIPT_NOT_FOUND",
                    message=f"Transcript for video '{video_id}' with language='{language}' and is_generated={is_generated} not found.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )
            return success_response(transcript)

        if language is not None:
            res = db.execute(
                f"SELECT {projection} FROM transcripts WHERE video_id = ? AND language = ? ORDER BY is_generated ASC",
                [video_id, language],
            )
        elif is_generated is not None:
            res = db.execute(
                f"SELECT {projection} FROM transcripts WHERE video_id = ? AND is_generated = ? ORDER BY language ASC",
                [video_id, is_generated],
            )
        else:
            res = db.execute(
                f"SELECT {projection} FROM transcripts WHERE video_id = ? ORDER BY language ASC, is_generated ASC",
                [video_id],
            )
        cols = [col[0] for col in res.description]
        rows = res.fetchall()
        if not rows:
            return error_response(
                code="TRANSCRIPT_NOT_FOUND",
                message=f"No transcripts found for video '{video_id}'.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        tracks = [repository._row_to_dict(cols, r) for r in rows]
        return success_response(tracks)

    # ------------------------------------------------------------------
    # Errors and Retry
    # ------------------------------------------------------------------

    @app.get("/v1/errors")
    def get_errors(
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        run_id: Optional[str] = Query(None),
        db: Any = Depends(get_db),
    ):
        """List errors with unresolved first, then older errors.

        Each row carries a derived, read-only ``stale`` flag: unresolved and not
        on an active/latest run. Nothing is written and no row is suppressed.
        """
        all_errors = repository.list_errors(db, run_id=run_id)
        # Derive the same active/latest run set /v1/status uses. Read-only; on
        # failure mark nothing stale so a possibly-live defect is never hidden.
        live_ids = None
        try:
            active_runs = repository.get_active_runs(db)
            latest_by_source = {
                "x": repository.get_latest_run(db, "x"),
                "youtube": repository.get_latest_run(db, "youtube"),
            }
            live_ids = _live_error_run_ids(active_runs, latest_by_source)
        except Exception:
            logger.exception("Failed to derive live run ids for /v1/errors stale marking")

        def is_stale(err):
            # A run_id-filtered list carries no run_id on its rows; use the filter.
            return _error_is_stale(err, live_ids, run_id)

        # Unresolved first, newest occurrence first; legacy unknown dates last.
        def error_sort_key(error):
            value = error.get('last_seen_at') or error.get('timestamp') or error.get('first_seen_at')
            try:
                date = datetime.fromisoformat(str(value))
                if date.tzinfo is None:
                    date = date.replace(tzinfo=timezone.utc)
                recency = -date.timestamp()
            except (ValueError, TypeError, OverflowError):
                recency = float('inf')
            return (bool(error.get('resolved', False)), recency)
        sorted_errors = sorted(
            all_errors,
            key=error_sort_key,
        )
        total = len(sorted_errors)
        stale_total = sum(1 for e in sorted_errors if is_stale(e))
        items = []
        for err in sorted_errors[offset : offset + limit]:
            item = dict(err) if isinstance(err, dict) else err
            if isinstance(item, dict):
                if run_id is not None:
                    item.setdefault("run_id", run_id)
                item["stale"] = is_stale(err)
            items.append(item)
        has_more = (offset + limit) < total

        return success_response(
            {
                "items": items,
                "limit": limit,
                "offset": offset,
                "total": total,
                "stale_total": stale_total,
                "has_more": has_more,
            }
        )

    @app.post("/v1/errors/retry")
    async def retry_error(request: Request, background_tasks: BackgroundTasks, db: Any = Depends(get_db)):
        """Start or coalesce retry for an eligible failed source or URL."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await run_in_threadpool(_retry_error_from_body, body, background_tasks, db)

    def _retry_error_from_body(body, background_tasks, db):
        if not isinstance(body, dict):
            return error_response("INVALID_BODY", "Request body must be a JSON object.", status_code=400)
        source = body.get("source", "x")
        item_url = body.get("item_url")

        if source not in ("x", "youtube"):
            return error_response(
                code="INVALID_SOURCE",
                message=f"Invalid source '{source}'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if source == "youtube":
            cooldown = _youtube_cooldown(db)
            if cooldown:
                return error_response('YOUTUBE_SOURCE_COOLDOWN', f'YouTube retry is paused until {cooldown.isoformat()}.',
                                      retryable=True, action='Retry after the source cooldown.', status_code=409,
                                      details={'retry_after':cooldown.isoformat()})
            with db.transaction():
                from .youtube_retries import requeue_manual
                try:
                    retry_videos,retry_channels=requeue_manual(db,item_url)
                except ValueError as exc:
                    return error_response('RETRY_ITEM_NOT_FOUND',str(exc),status_code=404)
                if retry_videos == []:
                    return success_response({'retrying':False,'already_complete':True,'item_url':item_url})
                run_request = get_scheduler().execute_manual_run(source="youtube", db=db)
                if run_request['coalesced']:
                    run=repository.get_run(db,run_request['run_id'])
                    coverage=dict(run.get('coverage') or {})
                    queued=dict(coverage.get('youtube_retry_pending') or {})
                    queued['channel_ids']=list(dict.fromkeys(queued.get('channel_ids',[])+retry_channels))
                    queued['all_videos']=bool(queued.get('all_videos') or retry_videos is None)
                    queued['video_ids']=list(dict.fromkeys(queued.get('video_ids',[])+(retry_videos or [])))
                    coverage['youtube_retry_pending']=queued
                    repository.update_run_status(db,run['run_id'],run['status'],coverage=coverage)
            if not run_request["coalesced"]:
                background_tasks.add_task(
                    app.state.manual_youtube_job, db, run_request["run_id"],
                    _configured_max_videos_per_channel(get_config()), retry_channels,retry_videos,
                    pipeline=app.state.youtube_pipeline, should_stop=app.state.shutdown_event.is_set,
                )
            _wake_background_workers()
            return success_response({"retrying": True, **run_request, "item_url": item_url})

        return error_response(
            'X_EXTENSION_REQUIRED',
            'X capture must be retried by the installed extension; no browser collector was started.',
            retryable=False, action='Open the extension and retry X collection.', status_code=409,
        )

    # ------------------------------------------------------------------
    # Settings and Backups
    # ------------------------------------------------------------------

    _REDACTED_API_KEY = "***REDACTED***"

    def _redact_settings_for_response(settings: Dict[str, Any]) -> Dict[str, Any]:
        """Return a response-safe copy that never exposes the live LLM API key."""
        redacted = deepcopy(settings)
        llm_settings = redacted.get("llm")
        if isinstance(llm_settings, dict) and "api_key" in llm_settings:
            raw_key = llm_settings.get("api_key")
            has_key = bool(str(raw_key).strip())
            llm_settings["api_key"] = _REDACTED_API_KEY if has_key else ""
            llm_settings["api_key_set"] = has_key
        return redacted

    def _sanitize_settings_update(updates: Dict[str, Any]) -> Dict[str, Any]:
        """Drop redacted API key placeholders and sanitize opt-in author_weights."""
        sanitized = deepcopy(updates)
        llm_updates = sanitized.get("llm")
        if isinstance(llm_updates, dict):
            if llm_updates.get("api_key") == _REDACTED_API_KEY:
                llm_updates.pop("api_key", None)
            # api_key_set is response-only metadata; never persist it.
            llm_updates.pop("api_key_set", None)
        if "author_weights" in sanitized:
            raw_weights = sanitized["author_weights"]
            if not isinstance(raw_weights, dict):
                raise ValueError("author_weights must be an object mapping author keys to numeric weights.")
            cleaned_weights: Dict[str, float] = {}
            for raw_key, raw_val in raw_weights.items():
                if not isinstance(raw_key, str) or not raw_key.strip() or isinstance(raw_val, bool):
                    continue
                try:
                    num = float(raw_val)
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(num) or num < 0:
                    continue
                cleaned_weights[raw_key.strip()] = round(max(0.25, min(4.0, num)), 4)
            sanitized["author_weights"] = cleaned_weights
        return sanitized

    @app.get("/v1/settings")
    def get_settings():
        """Retrieve current configuration settings."""
        cfg = get_config()
        return success_response(_redact_settings_for_response(cfg.load_settings()))

    @app.put("/v1/settings")
    async def update_settings(request: Request):
        """Atomically update settings."""
        try:
            updates = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed settings JSON: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await run_in_threadpool(_update_settings_from_body, updates)

    def _update_settings_from_body(updates):
        if not isinstance(updates, dict):
            return error_response(
                code="INVALID_SETTINGS",
                message="Settings must be a JSON object.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        cfg = get_config()
        try:
            sanitized = _sanitize_settings_update(updates)
            new_settings = cfg.update_settings(sanitized)
        except ValueError as exc:
            return error_response(
                code="INVALID_SCHEDULE",
                message=str(exc),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        _wake_background_workers()
        return success_response(_redact_settings_for_response(new_settings))

    @app.post("/v1/backups")
    def trigger_backup(db: Any = Depends(get_db)):
        """Trigger safe verified database backup copy."""
        if not hasattr(db, "backup"):
            return error_response(
                code="BACKUP_NOT_SUPPORTED",
                message="Active database owner does not support file backups.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        try:
            backup_dir = getattr(app.state, "backup_dir", Path(DATA_DIR / "backups"))
            backup_file = maintenance.run_daily_backup(db, backup_dir=backup_dir)
            return success_response(
                {
                    "backup_file": str(backup_file),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        except (maintenance.MaintenanceError, DatabaseBackupError) as exc:
            return error_response(
                code="BACKUP_FAILED",
                message=str(exc),
                retryable=True,
                action="Ensure disk space is available and retry.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as exc:
            return error_response(
                code="BACKUP_ERROR",
                message=str(exc),
                retryable=True,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # ------------------------------------------------------------------
    # Diagnostics (Packet 9 / Gate 19)
    # ------------------------------------------------------------------

    @app.get("/v1/diagnostics")
    def get_diagnostics(db: Any = Depends(get_db)):
        """Retrieve full sanitized diagnostics report."""
        try:
            data_dir = getattr(app.state, "data_dir", DATA_DIR)
            errors_log = getattr(app.state, "errors_log_path", Path(DATA_DIR / "errors.log"))
            staging_dir = getattr(app.state, "staging_dir", Path(DATA_DIR / "staging"))
            report = diagnostics.collect_diagnostic_report(
                db_owner=db,
                data_dir=data_dir,
                errors_log_path=errors_log,
                staging_dir=staging_dir,
                backup_dir=getattr(app.state, "backup_dir", Path(DATA_DIR / "backups")),
            )
            return success_response(report)
        except Exception as exc:
            return error_response(
                code="DIAGNOSTICS_ERROR",
                message=f"Failed to collect diagnostics: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @app.post("/v1/diagnostics/export")
    def export_diagnostics_endpoint(db: Any = Depends(get_db)):
        """Export sanitized diagnostics report to local disk."""
        try:
            data_dir = getattr(app.state, "data_dir", DATA_DIR)
            errors_log = getattr(app.state, "errors_log_path", Path(DATA_DIR / "errors.log"))
            staging_dir = getattr(app.state, "staging_dir", Path(DATA_DIR / "staging"))
            report = diagnostics.collect_diagnostic_report(
                db_owner=db,
                data_dir=data_dir,
                errors_log_path=errors_log,
                staging_dir=staging_dir,
                backup_dir=getattr(app.state, "backup_dir", Path(DATA_DIR / "backups")),
            )
            export_file = diagnostics.export_diagnostics(report, export_dir=data_dir)
            return success_response({
                "export_file": str(export_file),
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        except Exception as exc:
            return error_response(
                code="DIAGNOSTICS_EXPORT_ERROR",
                message=f"Failed to export diagnostics: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # ------------------------------------------------------------------
    # Hybrid Search and Retrieval (Packet 8)
    # ------------------------------------------------------------------

    @app.get("/v1/authors/{author_id}")
    def get_author_endpoint(author_id: str, db: Any = Depends(get_db)):
        author = repository.get_author(db, author_id)
        if author is None:
            return error_response("AUTHOR_NOT_FOUND", "This author is not in the archive.", status_code=404)
        return success_response(author)

    @app.patch("/v1/authors/{author_id}/aliases")
    async def update_author_aliases_endpoint(author_id: str, request: Request, db: Any = Depends(get_db)):
        try:
            body = await request.json()
        except Exception:
            return error_response("INVALID_JSON", "Send aliases as a JSON list.", status_code=400)
        return await run_in_threadpool(_update_aliases_from_body, body, author_id, db)

    def _update_aliases_from_body(body, author_id, db):
        if (not isinstance(body, dict) or set(body) != {"aliases"}
                or not isinstance(body["aliases"], list) or len(body["aliases"]) > 50
                or any(not isinstance(alias, str) or not alias.strip() or len(alias) > 255
                       for alias in body["aliases"])):
            return error_response("INVALID_ALIASES", "Use at most 50 nonempty aliases, each up to 255 characters.", status_code=400)
        if repository.get_author(db, author_id) is None:
            return error_response("AUTHOR_NOT_FOUND", "This author is not in the archive.", status_code=404)
        aliases = list(dict.fromkeys(alias.strip() for alias in body["aliases"]))
        repository.update_author_aliases(db, author_id, aliases)
        return success_response(repository.get_author(db, author_id))

    @app.post("/v1/search")
    async def search_endpoint(request: Request, db: Any = Depends(get_db)):
        """Hybrid semantic + keyword search across stored intelligence."""
        try:
            body = await request.json()
        except Exception as exc:
            return error_response(
                code="INVALID_JSON",
                message=f"Malformed JSON body: {exc}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(body, dict):
            return error_response(
                code="INVALID_REQUEST",
                message="Request body must be a JSON object.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        query = body.get("query", "")
        if query is None:
            query = ""
        if not isinstance(query, str):
            return error_response(
                code="INVALID_QUERY",
                message="Query parameter must be a string.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if len(query) > 1000:
            return error_response(
                code="QUERY_TOO_LONG",
                message="Query exceeds maximum length of 1000 characters.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        days = body.get("days")
        if days is not None:
            try:
                days = int(days)
                if not (1 <= days <= 36500):
                    raise ValueError()
            except (ValueError, TypeError):
                return error_response(
                    code="INVALID_DAYS",
                    message="Days parameter must be an integer between 1 and 36500.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

        kind = body.get("kind")
        author = body.get("author")
        historical = bool(body.get("historical", False))
        try:
            limit = int(body.get("limit", 50))
            offset = int(body.get("offset", 0))
        except (ValueError, TypeError):
            return error_response(
                code="INVALID_PAGINATION",
                message="Limit and offset must be integers.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        engine = getattr(app.state, "embedding_engine", None)
        author_weights = get_config().load_settings().get("author_weights") or None

        try:
            result = await asyncio.to_thread(search.search_content,
                db,
                query=query,
                kind=kind,
                author=author,
                days=days,
                historical=historical,
                limit=limit,
                offset=offset,
                engine=engine,
                allow_empty=True,
                capture_status=body.get('capture_status'),
                author_weights=author_weights,
            )
        except ValueError as exc:
            return error_response(
                code="SEARCH_VALIDATION_ERROR",
                message=str(exc),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            logger.exception("POST search failed")
            return error_response(
                code="SEARCH_ERROR",
                message=f"Internal search error: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if result.get("ambiguous"):
            return error_response(
                code="AMBIGUOUS_AUTHOR",
                message=f"Multiple authors matched filter '{author}'.",
                details={"candidates": result.get("candidates", [])},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        return success_response(result)

    @app.get("/v1/search")
    def search_get_endpoint(
        query: str = Query(""),
        kind: Optional[str] = Query(None),
        author: Optional[str] = Query(None),
        days: Optional[int] = Query(None),
        historical: bool = Query(False),
        limit: int = Query(50),
        offset: int = Query(0),
        capture_status: Optional[str] = Query(None),
        db: Any = Depends(get_db),
    ):
        """Hybrid semantic + keyword search via GET query parameters."""
        if query is None:
            query = ""
        if len(query) > 1000:
            return error_response(
                code="QUERY_TOO_LONG",
                message="Query exceeds maximum length of 1000 characters.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if days is not None and not (1 <= days <= 36500):
            return error_response(
                code="INVALID_DAYS",
                message="Days parameter must be an integer between 1 and 36500.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        engine = getattr(app.state, "embedding_engine", None)
        author_weights = get_config().load_settings().get("author_weights") or None
        try:
            result = search.search_content(
                db,
                query=query,
                kind=kind,
                author=author,
                days=days,
                historical=historical,
                limit=limit,
                offset=offset,
                engine=engine,
                allow_empty=True,
                capture_status=capture_status,
                author_weights=author_weights,
            )
        except ValueError as exc:
            return error_response(
                code="SEARCH_VALIDATION_ERROR",
                message=str(exc),
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            logger.exception("GET search failed")
            return error_response(
                code="SEARCH_ERROR",
                message=f"Internal search error: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if result.get("ambiguous"):
            return error_response(
                code="AMBIGUOUS_AUTHOR",
                message=f"Multiple authors matched filter '{author}'.",
                details={"candidates": result.get("candidates", [])},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        return success_response(result)

    @app.post("/v1/maintenance/backfill-embeddings")
    def backfill_embeddings_endpoint(
        db: Any = Depends(get_db),
    ):
        """Repair indexing through the same source-fenced path as offline maintenance."""
        from backend.tweet_intelligence.indexing import backfill_embeddings
        try:
            return success_response(backfill_embeddings(db, getattr(app.state, "embedding_engine", None)))
        except Exception as exc:
            return error_response(
                code="BACKFILL_FAILED", message=f"Backfill error: {exc}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # ------------------------------------------------------------------
    # LLM routes (Claude edition): Topic Boxes, rejected posts, LLM status
    # ------------------------------------------------------------------
    try:
        from backend.tweet_intelligence import llm_routes
    except (ImportError, ModuleNotFoundError):
        from tweet_intelligence import llm_routes
    try:
        llm_routes.register(app)
    except Exception:
        pass

    # ------------------------------------------------------------------
    # Daily brief: the morning pass over the niche (the product surface)
    # ------------------------------------------------------------------
    try:
        from backend.tweet_intelligence import brief_routes
    except (ImportError, ModuleNotFoundError):
        from tweet_intelligence import brief_routes
    try:
        brief_routes.register(app)
    except Exception:
        pass

    # ------------------------------------------------------------------
    # MCP Server SSE Mount
    # ------------------------------------------------------------------
    try:
        from backend.tweet_intelligence.mcp_server import (
            get_sse_app,
            mcp as mcp_instance,
        )
    except (ImportError, ModuleNotFoundError):
        from tweet_intelligence.mcp_server import (
            get_sse_app,
            mcp as mcp_instance,
        )

    mcp_sse_app = get_sse_app()
    app.state.mcp_server = mcp_instance
    app.state.mcp_sse_app = mcp_sse_app

    # Mount starlette SSE app routes directly for seamless /sse and /messages/ endpoints
    for route in mcp_sse_app.routes:
        app.routes.append(route)

    # Also mount explicitly at /sse for Starlette app mount inspection/access
    app.mount("/sse", mcp_sse_app)

    return app


# Default singleton application instance
app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=3010)
