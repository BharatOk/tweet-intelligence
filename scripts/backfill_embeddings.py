#!/usr/bin/env python3
"""
Backfill 384-dimensional vector embeddings for Tweet Intelligence DuckDB.

Computes and persists normalized 384-dim embeddings and chunk spans using
'all-MiniLM-L6-v2' on CPU for all rows in:
- tweets (clean_text / raw_text)
- articles (text / raw_text)
- transcripts (text, cue-aligned)

Supports:
1. Direct DuckDB execution (when server is stopped)
2. Live HTTP execution via /v1/maintenance/backfill-embeddings (when server is running on port 3010)
3. Automated verification of NULL counts (must equal 0 for all content tables)
"""

import argparse
import json
import logging
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional

# Ensure project root and backend are on sys.path
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("backfill_embeddings")


def check_server_running(port: int = 3010) -> bool:
    """Check if Tweet Intelligence server is running on port."""
    try:
        import urllib.request
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/status", method="GET")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("ok") is True
    except Exception:
        return False


def run_http_backfill(port: int = 3010) -> Dict[str, Any]:
    """Execute backfill via running server's maintenance endpoint."""
    import urllib.request
    logger.info("Server is active on port %d. Triggering backfill via HTTP maintenance endpoint...", port)
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/maintenance/backfill-embeddings",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if not res.get("ok"):
            raise RuntimeError(f"HTTP backfill failed: {res}")
        return res.get("data", {})


def run_direct_backfill(db_path: Path) -> Dict[str, Any]:
    """Execute backfill directly against DuckDB file."""
    import duckdb
    from backend.tweet_intelligence import search

    logger.info("Running direct backfill against DuckDB file: %s", db_path)
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}")

    engine = search.get_default_engine()
    if engine.degraded:
        raise RuntimeError("EmbeddingEngine is in degraded mode. Cannot compute embeddings.")

    conn = duckdb.connect(str(db_path), read_only=False)
    tweets_updated = 0
    articles_updated = 0
    transcripts_updated = 0
    errors = []

    try:
        # 1. Backfill Tweets
        t_rows = conn.execute(
            "SELECT tweet_id, clean_text, raw_text, author_name, author_handle, url FROM tweets WHERE embeddings IS NULL"
        ).fetchall()
        logger.info("Found %d tweets with NULL embeddings.", len(t_rows))
        for tid, c_txt, r_txt, a_name, a_handle, url in t_rows:
            txt = c_txt or r_txt or ""
            fb = f"Tweet {tid} by {a_name or a_handle or 'unknown'}: {url or ''}"
            try:
                embs, spans, m_name = search.generate_content_embeddings(txt, engine=engine, fallback_text=fb)
                spans_json = json.dumps(spans, ensure_ascii=False)
                conn.execute(
                    "UPDATE tweets SET embeddings = ?, chunk_spans = ?::JSON, model_name = ? WHERE tweet_id = ?",
                    [embs, spans_json, m_name, tid],
                )
                tweets_updated += 1
            except Exception as exc:
                errors.append(f"Tweet {tid}: {exc}")
                logger.error("Failed to backfill tweet %s: %s", tid, exc)

        # 2. Backfill Articles
        a_rows = conn.execute(
            "SELECT article_id, text, raw_text, title, url FROM articles WHERE embeddings IS NULL"
        ).fetchall()
        logger.info("Found %d articles with NULL embeddings.", len(a_rows))
        for aid, txt_val, r_txt, title, url in a_rows:
            txt = txt_val or r_txt or ""
            fb = title or f"Article {aid}: {url or ''}"
            try:
                embs, spans, m_name = search.generate_content_embeddings(txt, engine=engine, fallback_text=fb)
                spans_json = json.dumps(spans, ensure_ascii=False)
                conn.execute(
                    "UPDATE articles SET embeddings = ?, chunk_spans = ?::JSON, model_name = ? WHERE article_id = ?",
                    [embs, spans_json, m_name, aid],
                )
                articles_updated += 1
            except Exception as exc:
                errors.append(f"Article {aid}: {exc}")
                logger.error("Failed to backfill article %s: %s", aid, exc)

        # 3. Backfill Transcripts
        tr_rows = conn.execute(
            "SELECT video_id, language, is_generated, text, cues FROM transcripts WHERE embeddings IS NULL"
        ).fetchall()
        logger.info("Found %d transcripts with NULL embeddings.", len(tr_rows))
        for vid, lang, is_gen, txt, raw_cues in tr_rows:
            cues_list = None
            if raw_cues:
                try:
                    cues_list = json.loads(raw_cues) if isinstance(raw_cues, str) else raw_cues
                except Exception:
                    cues_list = None
            fb = f"Transcript for video {vid} ({lang})"
            try:
                embs, spans, m_name = search.generate_content_embeddings(txt or "", cues=cues_list, engine=engine, fallback_text=fb)
                spans_json = json.dumps(spans, ensure_ascii=False)
                conn.execute(
                    "UPDATE transcripts SET embeddings = ?, chunk_spans = ?::JSON, model_name = ? WHERE video_id = ? AND language = ? AND is_generated = ?",
                    [embs, spans_json, m_name, vid, lang, is_gen],
                )
                transcripts_updated += 1
            except Exception as exc:
                errors.append(f"Transcript {vid}: {exc}")
                logger.error("Failed to backfill transcript %s: %s", vid, exc)

        conn.execute("CHECKPOINT")
        logger.info("CHECKPOINT completed successfully.")
    finally:
        conn.close()

    return {
        "tweets_backfilled": tweets_updated,
        "articles_backfilled": articles_updated,
        "transcripts_backfilled": transcripts_updated,
        "total_backfilled": tweets_updated + articles_updated + transcripts_updated,
        "errors": errors,
    }


def verify_null_counts(db_path: Path, port: int = 3010) -> Dict[str, Any]:
    """Verify that no content items in DuckDB have NULL embeddings."""
    if check_server_running(port):
        # Query via search or status probe
        pass

    import duckdb
    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        t_total, t_null = conn.execute(
            "SELECT count(*), count(*) FILTER (WHERE embeddings IS NULL) FROM tweets"
        ).fetchone()
        a_total, a_null = conn.execute(
            "SELECT count(*), count(*) FILTER (WHERE embeddings IS NULL) FROM articles"
        ).fetchone()
        tr_total, tr_null = conn.execute(
            "SELECT count(*), count(*) FILTER (WHERE embeddings IS NULL) FROM transcripts"
        ).fetchone()

        # Sample vector dimension verification
        dim_sample = None
        sample_row = conn.execute("SELECT len(embeddings[1]) FROM tweets WHERE embeddings IS NOT NULL LIMIT 1").fetchone()
        if sample_row and sample_row[0]:
            dim_sample = sample_row[0]

        return {
            "tweets": {"total": t_total, "null_count": t_null},
            "articles": {"total": a_total, "null_count": a_null},
            "transcripts": {"total": tr_total, "null_count": tr_null},
            "sample_vector_dimension": dim_sample,
            "all_zero_nulls": (t_null == 0 and a_null == 0 and tr_null == 0),
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill 384-dim embeddings into Tweet Intelligence DuckDB")
    parser.add_argument("--db-path", default="data/tweet_intelligence.duckdb", help="Path to DuckDB database")
    parser.add_argument("--port", type=int, default=3010, help="Port of running Tweet Intelligence server")
    parser.add_argument("--direct", action="store_true", help="Force direct DuckDB access without HTTP")
    args = parser.parse_args()

    db_path = Path(args.db_path).resolve()

    start_time = time.time()
    logger.info("Starting embedding backfill process...")

    result = None
    server_up = check_server_running(args.port)

    if server_up and not args.direct:
        logger.info("Detected running server on port %d.", args.port)
        result = run_http_backfill(args.port)
    else:
        result = run_direct_backfill(db_path)

    elapsed = time.time() - start_time
    logger.info("Backfill completed in %.2fs. Results: %s", elapsed, result)

    # Verification
    if not server_up:
        verification = verify_null_counts(db_path, args.port)
        logger.info("Verification Report: %s", json.dumps(verification, indent=2))
        if not verification["all_zero_nulls"]:
            logger.error("VERIFICATION FAILED: Some rows still have NULL embeddings!")
            return 1
        logger.info("ALL CONTENT ROWS VERIFIED: embeddings IS NULL equals 0 across all tables!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
