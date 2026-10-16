#!/usr/bin/env python3
"""Backfill via the sole Core owner, or an explicitly selected offline archive."""
import argparse
import json
import logging
from pathlib import Path
import socket
import sys
import urllib.request

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
logger = logging.getLogger("backfill_embeddings")


def check_server_running(port=3010):
    """Any listener forbids direct mode; a failed HTTP response proves no ownership."""
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def run_http_backfill(port=3010):
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/maintenance/backfill-embeddings",
        data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))
    if result.get("ok") is not True or not isinstance(result.get("data"), dict):
        raise RuntimeError(f"HTTP backfill failed: {result}")
    return result["data"]


def run_direct_backfill(db_path, port=3010):
    """Explicit offline access only; lock refusal is final, never a bypass."""
    if check_server_running(port):
        raise RuntimeError("A loopback listener is active; stop Core before explicit offline repair.")
    path = Path(db_path).resolve(strict=True)
    from backend.tweet_intelligence.db_owner import DatabaseOwner
    from backend.tweet_intelligence.indexing import backfill_embeddings
    with DatabaseOwner(path) as owner:
        return backfill_embeddings(owner)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-path", default=str(PROJECT_ROOT / "data/tweet_intelligence.duckdb"),
                        help="Existing archive for explicit --direct mode; default is project-relative.")
    parser.add_argument("--port", type=int, default=3010)
    parser.add_argument("--direct", action="store_true", help="Explicit offline repair; refuses an active listener or database owner.")
    args = parser.parse_args()
    try:
        if not 1 <= args.port <= 65535:
            raise ValueError("Port must be between 1 and 65535.")
        if args.direct:
            if check_server_running(args.port):
                raise RuntimeError("A loopback listener is active; direct archive access refused.")
            result = run_direct_backfill(Path(args.db_path), port=args.port)
        else:
            result = run_http_backfill(args.port)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        # Empty parents legitimately have no vectors; success is not zero SQL NULLs.
        remaining = result.get("remaining")
        if not isinstance(remaining, dict) or set(remaining) != {"tweets", "articles", "transcripts"}:
            raise RuntimeError("Backfill response lacks source-aware verification; update Core before retrying.")
        return 1 if result.get("errors") or any(remaining.values()) else 0
    except Exception as exc:
        logger.error("Backfill failed: %s. No implicit direct fallback is permitted.", exc)
        return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main())
