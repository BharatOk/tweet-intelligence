"""Prove or disprove the empty-index window during a backup.

Reproduces the defect where `VectorIndex.snapshot()` returns an empty snapshot
whenever it cannot take `HEAVY_WORK`, and measures whether the index can instead
be built while a backup holds that lock.

Never touches the production database: it copies a verified backup into a
scratch directory and works only on the copy.

    python tools/empty_index_window_check.py --source data/backups/<verified>.duckdb

Measured 2026-11-18 on a 591 MB copy (see docs/EMPTY-INDEX-WINDOW-EVIDENCE.md):
    A  cold snapshot() during a real backup -> 0 chunks
    B  build without the lock, same window -> 2,089 sources in 17.0 s
    C  backup completed after 414.2 s and verified (8 tables)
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

from backend.tweet_intelligence import vector_index  # noqa: E402
from backend.tweet_intelligence.db_owner import HEAVY_WORK, DatabaseOwner  # noqa: E402
from backend.tweet_intelligence.paths import DB_PATH  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="verified backup to copy")
    parser.add_argument("--wait", type=float, default=5.0, help="seconds snapshot may wait for the lock")
    parser.add_argument("--backup-timeout", type=float, default=900.0)
    parser.add_argument("--keep", action="store_true", help="keep the scratch copy")
    args = parser.parse_args()

    source = Path(args.source).resolve()
    if not source.exists():
        print(f"source not found: {source}")
        return 2
    if source.resolve() == Path(DB_PATH).resolve():
        print("refusing to run against the production database")
        return 2

    scratch = Path(tempfile.mkdtemp(prefix="empty-index-window-"))
    copy = scratch / "copy.duckdb"
    started = time.monotonic()
    shutil.copy2(source, copy)
    print(f"copied {source.stat().st_size // 1_000_000} MB in {time.monotonic() - started:.0f}s")

    result: dict = {"phase": "start"}
    owner = DatabaseOwner(copy)
    try:
        print(f"owner open; tables={len(owner.get_table_names())}")

        backup_dir = scratch / "backups"
        backup_dir.mkdir()
        box: dict = {}

        def run_backup() -> None:
            try:
                box["path"] = str(owner.backup(backup_dir, max_backups=1))
            except Exception as exc:  # recorded, not raised: the main thread must finish
                box["error"] = repr(exc)

        thread = threading.Thread(target=run_backup, daemon=True)
        thread.start()

        deadline = time.monotonic() + 30
        while not HEAVY_WORK.locked() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not HEAVY_WORK.locked():
            print("backup never took HEAVY_WORK; cannot run the experiment")
            return 1
        print(f"HEAVY_WORK held at {time.strftime('%H:%M:%S')}")

        # A - the defect: a cold index asked for a snapshot inside the window.
        index = vector_index.VectorIndex()
        a_started = time.monotonic()
        snap = index.snapshot(owner, max_age=args.wait)
        result["A"] = {
            "wait_seconds": round(time.monotonic() - a_started, 3),
            "chunks": len(snap.chunks),
            "empty": len(snap.chunks) == 0,
        }
        print(f"A: snapshot() -> {len(snap.chunks)} chunks (empty={result['A']['empty']})")

        # B - the premise: build the same index with the lock bypassed.
        b_started = time.monotonic()
        index._refresh(owner)
        counts = {table: len(rows) for table, rows in index._sources.items()}
        result["B"] = {
            "seconds": round(time.monotonic() - b_started, 1),
            "sources": counts,
            "total": sum(counts.values()),
            "backup_still_held": HEAVY_WORK.locked(),
        }
        print(f"B: built in {result['B']['seconds']}s, {result['B']['total']} sources {counts}")

        # C - the backup must survive the concurrent build and still verify.
        thread.join(timeout=args.backup_timeout)
        result["C"] = {
            "path": box.get("path"),
            "error": box.get("error"),
            "finished": not thread.is_alive(),
            "hold_seconds": round(time.monotonic() - a_started, 1),
        }
        if result["C"]["path"]:
            with DatabaseOwner(result["C"]["path"]) as verify:
                result["C"]["tables"] = len(verify.get_table_names())
                result["C"]["tweets"] = verify.fetchone("SELECT COUNT(*) FROM tweets")[0]
        print(f"C: {json.dumps(result['C'])}")

        result["phase"] = "done"
    finally:
        owner.close()
        if not args.keep:
            shutil.rmtree(scratch, ignore_errors=True)
        else:
            print(f"kept: {scratch}")

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
