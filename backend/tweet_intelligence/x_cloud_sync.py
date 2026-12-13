"""Core-side sync of the Tier 1 cloud X feed (pull-only, zero cookies).

Core fetches feed.json from the orphan `cloud-x-feed` branch over HTTPS,
dedupes against captured tweet IDs, and upserts new tweets (auto-embedded by
repository.upsert_tweet). Nothing inbound ever reaches Core: this module only
makes outbound requests. All failures are contained — a dead feed or no
network must never crash startup or spam the error ledger.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("tweet_intelligence.x_cloud_sync")

DEFAULT_FEED_URL = "https://raw.githubusercontent.com/BharatOk/tweet-intelligence/cloud-x-feed/feed.json"
INITIAL_DELAY_S = 5
PERIOD_S = 15 * 60
_ENABLED_KEY = "cloud_x_sync_enabled"


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _data_dir() -> Path:
    try:
        from backend.tweet_intelligence.core import DATA_DIR
    except Exception:
        try:
            from tweet_intelligence.core import DATA_DIR
        except Exception:
            return _repo_root() / "data"
    return Path(DATA_DIR)


def _norm_handle(handle: Any) -> str:
    return str(handle or "").lstrip("@").strip().lower()


def load_watchlist(data_dir: Optional[Path] = None) -> List[str]:
    """Merged watchlist: config/x_watchlist.json + data/x_watchlist.json (deduped, lowercase)."""
    data_dir = Path(data_dir) if data_dir else _data_dir()
    merged: List[str] = []
    seen = set()
    for path in (_repo_root() / "config" / "x_watchlist.json", data_dir / "x_watchlist.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        handles = data.get("handles") if isinstance(data, dict) else data
        for h in handles or []:
            h = _norm_handle(h)
            if h and h not in seen:
                seen.add(h)
                merged.append(h)
    return merged


def save_watchlist(handles: List[str], data_dir: Optional[Path] = None) -> List[str]:
    """Persist handles to data/x_watchlist.json; return the merged effective list."""
    data_dir = Path(data_dir) if data_dir else _data_dir()
    cleaned, seen = [], set()
    for h in handles or []:
        h = _norm_handle(h)
        if h and h not in seen:
            seen.add(h)
            cleaned.append(h)
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "x_watchlist.json").write_text(
        json.dumps({"handles": cleaned}, indent=2), encoding="utf-8")
    return load_watchlist(data_dir)


def fetch_feed(feed_url: Optional[str] = None, feed_path: Optional[str] = None,
               timeout: float = 20) -> tuple:
    """Return (records, source_url). Raises only on unreadable local feed_path."""
    if feed_path:
        path = Path(feed_path)
        if not path.is_absolute():
            path = _repo_root() / path
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("records") or []), str(path)
    url = feed_url or DEFAULT_FEED_URL
    req = urllib.request.Request(url, headers={"User-Agent": "tweet-intelligence-core/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    return list(data.get("records") or []), url


def sync_cloud_feed(db: Any, feed_url: Optional[str] = None, feed_path: Optional[str] = None,
                    fetch: Callable[..., tuple] = fetch_feed) -> Dict[str, Any]:
    """Fetch the cloud feed once and upsert tweets Core does not already have.

    Returns the stats dict; on fetch failure returns zeros plus an ``error``
    field (never raises for network/feed problems — startup safety).
    """
    started = time.perf_counter()
    try:
        from backend.tweet_intelligence import repository
    except ImportError:
        from tweet_intelligence import repository
    try:
        records, source = fetch(feed_url=feed_url, feed_path=feed_path)
    except Exception as exc:
        logger.warning("Cloud X feed fetch failed: %s", str(exc)[:200])
        return {"fetched": 0, "skipped_existing": 0, "saved": 0, "updated": 0,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                "source_url": feed_url or feed_path or DEFAULT_FEED_URL,
                "error": str(exc)[:300]}

    captured = set(repository.get_all_captured_tweet_ids(db))
    saved = updated = skipped = 0
    for record in records:
        tid = str(record.get("tweet_id") or "")
        if not tid:
            continue
        if tid in captured:
            skipped += 1
            continue
        repository.upsert_tweet(db, record)
        captured.add(tid)
        saved += 1

    release = getattr(db, "release_cached_blocks_if_full", None)
    if callable(release):
        try:
            release()
        except Exception:
            pass

    return {"fetched": len(records), "skipped_existing": skipped, "saved": saved,
            "updated": updated, "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
            "source_url": source}


def cloud_sync_enabled(settings_provider: Optional[Callable[[], dict]] = None) -> bool:
    """Default-enabled unless settings explicitly disable the cloud sync."""
    if settings_provider is None:
        return True
    try:
        settings = settings_provider() or {}
    except Exception:
        return True
    block = settings.get("cloud_x_sync") or {}
    if isinstance(block, dict) and "enabled" in block:
        return bool(block["enabled"])
    if _ENABLED_KEY in settings:
        return bool(settings[_ENABLED_KEY])
    return True


def start_background_sync(db: Any, settings_provider: Optional[Callable[[], dict]] = None,
                          shutdown_event: Optional[threading.Event] = None,
                          initial_delay_s: float = INITIAL_DELAY_S, period_s: float = PERIOD_S) -> Optional[threading.Thread]:
    """Start the guarded background sync loop; returns the thread or None if disabled.

    First sync runs after a short delay (never blocking startup), then every
    period. Offline/feed failures are logged once per attempt at WARNING and
    otherwise ignored — the loop always continues until shutdown.
    """
    if not cloud_sync_enabled(settings_provider):
        logger.info("Cloud X sync disabled by settings; background loop not started")
        return None
    stop = shutdown_event or threading.Event()

    def _loop():
        if stop.wait(initial_delay_s):
            return
        while not stop.is_set():
            try:
                stats = sync_cloud_feed(db)
                if stats.get("saved"):
                    logger.info("Cloud X sync saved %s tweets (%s skipped existing)",
                                stats["saved"], stats["skipped_existing"])
            except Exception as exc:  # sync_cloud_feed already contains fetch errors
                logger.warning("Cloud X sync attempt failed: %s", str(exc)[:200])
            if stop.wait(period_s):
                return

    thread = threading.Thread(target=_loop, name="x-cloud-sync", daemon=True)
    thread.start()
    logger.info("Cloud X sync loop started (initial delay %ss, period %ss)", initial_delay_s, period_s)
    return thread
