"""Littlebird's (g) verification: does an active queue stretch the backup window?

She endorsed the per-statement `_HeavyDb` lock and asked for one line of evidence: re-run
the live backup-window measurement once under active queue load and confirm the window
did not stretch past ~414 s. The recorded baseline (no queue load) was 414.2 s.

What this measures, on a copy - never the production database:

  window    how long the backup holds HEAVY_WORK with a QueueWorker actively calling the model
  stretch   window minus the recorded baseline
  calls     model calls completed inside the window (proves the worker was not frozen)
  statements  every worker DB statement, with the slowest one - a statement may wait for
              the window; an LLM call must not hold it

The claim under test is narrow: a statement takes the window for milliseconds, an LLM
call takes it for none. So the loaded window should land within noise of the baseline.

    python tools/queue_load_backup_window_check.py --source data/backups/<verified>.duckdb
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.tweet_intelligence import llm, llm_queue as Q  # noqa: E402
from backend.tweet_intelligence.db_owner import HEAVY_WORK, DatabaseOwner  # noqa: E402
from backend.tweet_intelligence.paths import DB_PATH  # noqa: E402

SHORT_MAX = Q.SHORT_MAX


class _Cfg:
    """Minimal config manager: the worker reads `load_settings()['llm']`."""

    def __init__(self, batch: int) -> None:
        self.batch = batch

    def load_settings(self) -> dict:
        return {"llm": {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "COPY-ONLY",
                        "short_tweet_batch": self.batch, "seconds_between_calls": 0,
                        "retry_minutes": 15}}


class Resp:
    def __init__(self, status: int, payload=None, text: str = "") -> None:
        self.status_code, self._p, self.text, self.headers = status, payload, text, {}

    def json(self):
        return self._p


def _reply(ids: list) -> Resp:
    rows = [{"id": i, "verdict": "keep", "description": f"Describes post {i}.", "facets": {}} for i in ids]
    return Resp(200, {"candidates": [{"content": {"parts": [{"text": json.dumps({"results": rows})}]}}]})


def _unpark_short_posts(db) -> int:
    """The live copy parks its short posts until 03:00; a measurement needs work now.

    Scratch copy only, and only the retry deadline - no data changes. Boxes, long posts,
    threads and articles stay parked so every call the worker makes is a short batch.
    """
    db.execute("UPDATE tweets SET ai_status=NULL, ai_retry_after=NULL WHERE content_state='complete' "
               f"AND length(clean_text) BETWEEN 1 AND {SHORT_MAX}")
    return db.execute("SELECT count(*) FROM tweets WHERE content_state='complete' "
                      f"AND length(clean_text) BETWEEN 1 AND {SHORT_MAX} AND {Q.STANDALONE}").fetchone()[0]


def _instrument_statements() -> dict:
    """Times every worker statement. Lock wait shows up here; an LLM call never does."""
    stats: dict = {"count": 0, "max_ms": 0.0, "total_ms": 0.0}
    original = Q._HeavyDb.execute

    def timed(self, sql, params=None):
        started = time.monotonic()
        try:
            return original(self, sql, params)
        finally:
            ms = (time.monotonic() - started) * 1000
            stats["count"] += 1
            stats["total_ms"] += ms
            stats["max_ms"] = max(stats["max_ms"], ms)

    Q._HeavyDb.execute = timed
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="verified backup to copy")
    parser.add_argument("--baseline", type=float, default=414.2, help="recorded unloaded window, seconds")
    parser.add_argument("--call-latency", type=float, default=6.0, help="simulated model latency per call")
    parser.add_argument("--batch", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=1800.0)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--idle", action="store_true",
                        help="control run: same copy, same dirty state, no queue worker")
    args = parser.parse_args()

    source = Path(args.source).resolve()
    if not source.exists():
        print(f"source not found: {source}")
        return 2
    if source.resolve() == Path(DB_PATH).resolve():
        print("refusing to run against the production database")
        return 2

    scratch = Path(tempfile.mkdtemp(prefix="queue-load-window-"))
    copy = scratch / "copy.duckdb"
    started = time.monotonic()
    shutil.copy2(source, copy)
    print(f"copied {source.stat().st_size // 1_000_000} MB in {time.monotonic() - started:.0f}s")

    result: dict = {"source": source.name, "baseline_seconds": args.baseline, "call_latency": args.call_latency}
    owner = DatabaseOwner(copy)
    worker = None
    try:
        print(f"owner open; tables={len(owner.get_table_names())}")
        result["short_posts_available"] = _unpark_short_posts(owner)
        print(f"unparked short posts on the copy: {result['short_posts_available']}")

        stats = _instrument_statements()
        calls = {"n": 0, "seconds": 0.0}

        def post(url, headers=None, json=None, timeout=None):
            calls["n"] += 1
            time.sleep(args.call_latency)  # stand-in for the 180 s model window
            started_call = time.monotonic()
            ids = []
            try:
                text = (json or {}).get("contents", [{}])[0].get("parts", [{}])[0].get("text", "")
                for line in text.splitlines():
                    row = __import__("json").loads(line)
                    if "id" in row:
                        ids.append(row["id"])
            except Exception:
                pass
            reply = _reply(ids or ["x"])
            calls["seconds"] += time.monotonic() - started_call + args.call_latency
            return reply

        backup_dir = scratch / "backups"
        backup_dir.mkdir()
        box: dict = {}

        def run_backup() -> None:
            began = time.monotonic()
            try:
                box["path"] = str(owner.backup(backup_dir, max_backups=1))
            except Exception as exc:
                box["error"] = repr(exc)
            box["seconds"] = round(time.monotonic() - began, 1)

        backup_thread = threading.Thread(target=run_backup, daemon=True)
        backup_thread.start()
        deadline = time.monotonic() + 60
        while not HEAVY_WORK.locked() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not HEAVY_WORK.locked():
            print("backup never took HEAVY_WORK; cannot run the experiment")
            return 1
        print(f"backup holds HEAVY_WORK at {time.strftime('%H:%M:%S')}")

        if not args.idle:
            worker = Q.QueueWorker(owner, lambda: _Cfg(args.batch), scratch, lambda: None, post)
            worker.start()
        else:
            print("control run: no queue worker")

        window_start = time.monotonic()
        while backup_thread.is_alive() and time.monotonic() - window_start < args.timeout:
            time.sleep(0.25)
        window = round(time.monotonic() - window_start, 1)

        if worker is not None:
            worker.stop()
            worker.join(timeout=60)
        backup_thread.join(timeout=args.timeout)

        result["loaded"] = not args.idle
        result["loaded_window_seconds"] = window
        result["stretch_seconds"] = round(window - args.baseline, 1)
        result["stretch_pct"] = round((window - args.baseline) / args.baseline * 100, 1)
        result["calls_during_window"] = calls["n"]
        result["statement_stats"] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in stats.items()}
        result["backup"] = {"seconds": box.get("seconds"), "error": box.get("error")}
        if box.get("path"):
            with DatabaseOwner(box["path"]) as verify:
                result["backup"]["tables"] = len(verify.get_table_names())
                result["backup"]["tweets"] = verify.fetchone("SELECT COUNT(*) FROM tweets")[0]
        print(json.dumps(result, indent=2))
    finally:
        if worker is not None and worker.is_alive():
            worker.stop()
        owner.close()
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
        else:
            print(f"kept: {scratch}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
