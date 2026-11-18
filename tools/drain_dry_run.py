"""Prove the LLM backlog drains end to end without spending a single provider request.

The 03:00 EST wake is the one event the whole product waits on: parked rows become due
and the queue is supposed to clear ~1,300 rows in a few hundred batched calls. A real
drain cannot be rehearsed on a spent quota, so this runs the *real* selection, packing,
parsing and write path - `next_llm_job` -> `process_box`/`process_short_batch`/
`process_long_batch` - against a copy of the archive with a stub provider standing in
for Gemini. Anything that would park, terminalise or double-count a row shows up here
for free.

    .venv\\Scripts\\python.exe tools\\drain_dry_run.py [db_path] [--jobs N]

Read-only on production: it opens the file you name (default: the oldest backup, which
is disposable) and never touches the live archive while Core holds it.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import tempfile
import time
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

import duckdb  # noqa: E402

from tweet_intelligence import llm, llm_queue as Q  # noqa: E402


class StubEngine:
    """Deterministic 384-dim vectors, so the write path is exercised without MiniLM."""

    degraded = False
    model_name = "stub-minilm"

    @staticmethod
    def _vec(text: str) -> list:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [(digest[i % len(digest)] / 255.0) - 0.5 for i in range(384)]
        norm = sum(v * v for v in raw) ** 0.5 or 1.0
        return [v / norm for v in raw]

    def embed_chunks(self, chunks):
        return [self._vec(str(c.get("text", ""))) for c in chunks]

    def embed_query(self, query):
        return self._vec(str(query))


class StubResponse:
    def __init__(self, payload):
        self.status_code = 200
        self.headers = {}
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


def _items_after(prompt: str, marker: str) -> list:
    tail = prompt.split(marker, 1)[1] if marker in prompt else ""
    out = []
    for line in tail.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _facets(tag: str) -> dict:
    return {"topics": [f"topic {tag}"], "problems": [f"problem {tag}"],
            "solutions": [f"solution {tag}"], "tools": [f"tool {tag}"], "numbers": []}


def stub_post(url, headers=None, body=None, timeout=None, **kwargs):
    """Stand in for Gemini: answer every id we were sent, in the shape the parser expects."""
    body = body if body is not None else kwargs.get("json")
    prompt = body["contents"][0]["parts"][0]["text"]
    if "CHUNKS:" in prompt:
        chunk_ids = [i for i, line in enumerate(prompt.split("CHUNKS:", 1)[1].splitlines()) if line.strip().startswith("[")]
        return StubResponse({"candidates": [{"content": {"parts": [{"text": json.dumps({
            "topics": [{"description": "Stub topic covering the whole transcript for the dry run", "chunk_ids": chunk_ids}]})}]}}]})
    if "POSTS (one JSON object per line):" in prompt:
        results = []
        for item in _items_after(prompt, "POSTS (one JSON object per line):"):
            tid = str(item.get("id", ""))
            if not tid:
                continue
            results.append({"id": tid, "verdict": "keep",
                            "description": f"Stub classification of post {tid}: a specific tactic about cold email deliverability and list quality.",
                            **_facets(tid)})
        return StubResponse({"candidates": [{"content": {"parts": [{"text": json.dumps({"results": results})}]}}]})
    if "ITEMS (one JSON object per line):" in prompt:
        results = []
        for item in _items_after(prompt, "ITEMS (one JSON object per line):"):
            iid = str(item.get("id", ""))
            if not iid:
                continue
            results.append({"id": iid,
                            "description": f"Stub description of {iid}: the problems, the tactics proposed, the tools named and the numbers reported.",
                            **_facets(iid)})
        return StubResponse({"candidates": [{"content": {"parts": [{"text": json.dumps({"results": results})}]}}]})
    raise AssertionError(f"Stub provider does not know this prompt: {prompt[:160]}")


def _counts(db):
    def one(sql):
        return db.execute(sql).fetchone()[0]
    return {
        "short_waiting": one("SELECT count(*) FROM tweets WHERE content_state='complete' AND length(clean_text) <= 380 "
                             "AND ai_status IS NULL AND (ai_retry_after IS NULL OR ai_retry_after <= now())"),
        "short_done": one("SELECT count(*) FROM tweets WHERE ai_status='done'"),
        "short_parked": one("SELECT count(*) FROM tweets WHERE ai_status IN ('failed','terminal')"),
        "long_waiting": one("SELECT count(*) FROM tweets WHERE content_state='complete' AND length(clean_text) > 380 "
                            "AND ai_status IS NULL AND (ai_retry_after IS NULL OR ai_retry_after <= now())"),
        "long_done": one("SELECT count(*) FROM tweets WHERE content_state='complete' AND length(clean_text) > 380 AND ai_status='done'"),
        "threads_done": one("SELECT count(*) FROM threads WHERE ai_status='done'"),
        "articles_done": one("SELECT count(*) FROM articles WHERE ai_status='done'"),
        "boxes_waiting": one("SELECT count(*) FROM transcripts WHERE content_state='complete' AND box_status IS NULL "
                             "AND (box_retry_after IS NULL OR box_retry_after <= now())"),
        "boxes_done": one("SELECT count(*) FROM transcripts WHERE box_status='done'"),
        "box_parked": one("SELECT count(*) FROM transcripts WHERE box_status IN ('failed','terminal')"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db", nargs="?", default="")
    ap.add_argument("--jobs", type=int, default=4000)
    ap.add_argument("--wake-days", type=float, default=2.0,
                    help="select rows as if it were this many days from now, so parked rows are due")
    args = ap.parse_args()

    path = args.db
    if not path:
        backups = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "backups", "*.duckdb")))
        if not backups:
            print("no backup found; pass a db path")
            return 2
        path = backups[0]  # oldest backup: the disposable one
    print(f"db: {path}")

    db = duckdb.connect(path)
    Q.ensure_columns(db)
    cfg = {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "stub-key-not-used"}
    engine = StubEngine()
    wake = Q._now() + timedelta(days=args.wake_days)
    scratch = tempfile.mkdtemp(prefix="drain_dry_run_")  # error log goes here, never into the repo
    before = _counts(db)
    print("before:", json.dumps(before))

    jobs, calls, started = 0, {"box": 0, "short": 0, "long": 0}, time.time()
    while jobs < args.jobs:
        job = Q.next_llm_job(db, cfg, wake)
        if not job:
            break
        kind, key = job
        jobs += 1
        calls[kind] += 1
        if kind == "box":
            Q.process_box(db, cfg, key, scratch, stub_post, engine)
        elif kind == "short":
            Q.process_short_batch(db, cfg, key, scratch, engine, stub_post)
        else:
            Q.process_long_batch(db, cfg, key, scratch, engine, stub_post)
        if jobs % 50 == 0:
            print(f"  {jobs} jobs ({calls}) in {time.time() - started:.0f}s ...", flush=True)

    after = _counts(db)
    print(f"\njobs: {jobs} in {time.time() - started:.1f}s | by kind: {calls}")
    print("after:", json.dumps(after))
    left = Q.next_llm_job(db, cfg, wake)
    print("next job after drain:", None if not left else (left[0], len(left[1]) if isinstance(left[1], list) else left[1]))
    print("gate:", Q.provider_gate()["paused"])
    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


