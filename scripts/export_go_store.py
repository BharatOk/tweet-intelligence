"""Export Tweet Intelligence DuckDB archive -> SQLite + FTS5 + IVF16 + compact chunk metadata.

Idempotent, atomic, read-only on source snapshot (never contends with Core lock).
Produces:
  - data/ti.sqlite
  - data/vectors.ivf16
  - data/vectors.meta
  - data/models/minilm_l6_int8.bin (converted/copied from MiniLM safetensors if missing)
  - bin/sqlite3.dll (copied from scratch/go_proto/sqlite3.dll if present)
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
import zlib

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import duckdb
import numpy as np

DIM = 384
CLUSTERS = 128
KIND_CODE = {"tweet": 0, "article": 1, "youtube": 2}
INT64_UNKNOWN = -(1 << 62)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_source_duckdb(root: Path, explicit: Optional[str]) -> Path:
    if explicit:
        p = Path(explicit)
        return p if p.is_absolute() else (root / p)
    meta = root / "data" / "backups" / "last_verified_backup.json"
    if meta.is_file():
        try:
            doc = json.loads(meta.read_text(encoding="utf-8"))
            bkp = Path(doc.get("path", ""))
            if bkp.is_file():
                return bkp
        except Exception:
            pass
    backups = sorted((root / "data" / "backups").glob("backup_*.duckdb"), key=lambda p: p.stat().st_mtime, reverse=True)
    if backups:
        return backups[0]
    return root / "data" / "tweet_intelligence.duckdb"


def _json_loads(val: Any, fallback: Any) -> Any:
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return fallback
    return val if val is not None else fallback


def _to_json_str(val: Any) -> Optional[str]:
    if val is None:
        return None
    if isinstance(val, str):
        return val
    return json.dumps(val, ensure_ascii=False, default=str)


def _ts_epoch(val: Any) -> int:
    if val is None:
        return INT64_UNKNOWN
    if isinstance(val, datetime):
        if val.tzinfo is None:
            val = val.replace(tzinfo=timezone.utc)
        return int(val.timestamp())
    return INT64_UNKNOWN


def _ts_iso(val: Any) -> Optional[str]:
    if val is None:
        return None
    if isinstance(val, datetime):
        if val.tzinfo is None:
            val = val.replace(tzinfo=timezone.utc)
        return val.isoformat()
    return str(val)


def _norm_ref_digest(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8", errors="replace")).hexdigest()[:8]


def _ensure_minilm_int8(root: Path, dst: Path) -> None:
    if dst.is_file() and dst.stat().st_size > 1_000_000:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    proto = root / "scratch" / "go_proto" / "minilm_l6_int8.bin"
    if proto.is_file() and proto.stat().st_size > 1_000_000:
        shutil.copy2(proto, dst)
        print(f"Copied model -> {dst} ({dst.stat().st_size} bytes)")
        return
    cache = Path(os.path.expandvars(r"%LOCALAPPDATA%\rembed\sentence-transformers--all-MiniLM-L6-v2"))
    st_path = cache / "model.safetensors"
    vocab_path = cache / "vocab.txt"
    if not st_path.is_file() or not vocab_path.is_file():
        raise FileNotFoundError(f"MiniLM model not found at {proto} or {st_path}")
    raw = st_path.read_bytes()
    hlen = struct.unpack_from("<Q", raw, 0)[0]
    header = json.loads(raw[8 : 8 + hlen])
    data_off = 8 + hlen
    tensors: Dict[str, Any] = {}
    for name, meta in header.items():
        if name == "__metadata__":
            continue
        s, e = meta["data_offsets"]
        if meta["dtype"] == "F32":
            arr = np.frombuffer(raw[data_off + s : data_off + e], dtype=np.float32)
            if meta["shape"]:
                arr = arr.reshape(meta["shape"]).copy()
            tensors[name] = arr
    vocab = [line.rstrip("\n") for line in vocab_path.read_text(encoding="utf-8").splitlines()]
    blobs: List[Tuple[str, bytes, Optional[bytes], List[int], str]] = []

    def add_f32(name: str, arr: np.ndarray) -> None:
        a = np.asarray(arr, dtype="<f4")
        blobs.append((name, a.tobytes(), None, list(a.shape), "f32"))

    def add_i8(name: str, w: np.ndarray) -> None:
        wf = np.asarray(w, dtype=np.float32)
        maxabs = np.max(np.abs(wf), axis=1)
        maxabs[maxabs == 0] = 1.0
        scale = (maxabs / 127.0).astype(np.float32)
        q = np.clip(np.round(wf / scale[:, None]), -127, 127).astype(np.int8)
        blobs.append((name, q.tobytes(), scale.tobytes(), list(wf.shape), "i8"))

    we = tensors["embeddings.word_embeddings.weight"].reshape(-1, DIM)
    blobs.append(("tok_emb", we.astype("<f2").tobytes(), None, list(we.shape), "f16"))
    add_f32("pos_emb", tensors["embeddings.position_embeddings.weight"])
    add_f32("tok_type_emb", tensors["embeddings.token_type_embeddings.weight"])
    add_f32("emb_ln_w", tensors["embeddings.LayerNorm.weight"])
    add_f32("emb_ln_b", tensors["embeddings.LayerNorm.bias"])

    linmap = [
        ("q", "attention.self.query"),
        ("k", "attention.self.key"),
        ("v", "attention.self.value"),
        ("attnout", "attention.output.dense"),
        ("inter", "intermediate.dense"),
        ("out", "output.dense"),
    ]
    for i in range(6):
        p = f"encoder.layer.{i}."
        for short, lin in linmap:
            add_i8(f"L{i}_{short}", tensors[p + lin + ".weight"])
            add_f32(f"L{i}_{short}_b", tensors[p + lin + ".bias"])
        add_f32(f"L{i}_attn_ln_w", tensors[p + "attention.output.LayerNorm.weight"])
        add_f32(f"L{i}_attn_ln_b", tensors[p + "attention.output.LayerNorm.bias"])
        add_f32(f"L{i}_out_ln_w", tensors[p + "output.LayerNorm.weight"])
        add_f32(f"L{i}_out_ln_b", tensors[p + "output.LayerNorm.bias"])

    index: Dict[str, Any] = {"vocab": vocab, "tensors": {}}
    off = 0
    for name, data, scales, shape, dtype in blobs:
        entry: Dict[str, Any] = {"off": off, "shape": shape, "dtype": dtype}
        if scales is not None:
            entry["scale_off"] = off + len(data)
        index["tensors"][name] = entry
        off += len(data) + (len(scales) if scales else 0)
    idx_bytes = json.dumps(index, separators=(",", ":")).encode("utf-8")
    tmp = dst.with_suffix(".bin.tmp")
    with open(tmp, "wb") as f:
        f.write(b"MLM8")
        f.write(struct.pack("<I", len(idx_bytes)))
        f.write(idx_bytes)
        for _, data, scales, _, _ in blobs:
            f.write(data)
            if scales:
                f.write(scales)
    os.replace(tmp, dst)
    print(f"Exported MiniLM INT8 model -> {dst} ({dst.stat().st_size} bytes)")


def _ensure_sqlite_dll(root: Path, bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    dst = bin_dir / "sqlite3.dll"
    if dst.is_file() and dst.stat().st_size > 1_000_000:
        return
    src = root / "scratch" / "go_proto" / "sqlite3.dll"
    if not src.is_file():
        raise FileNotFoundError(f"Official x64 sqlite3.dll missing at {src}")
    shutil.copy2(src, dst)
    print(f"Copied sqlite3.dll -> {dst} ({dst.stat().st_size} bytes)")


def _count_media(media_raw: Any) -> int:
    m = _json_loads(media_raw, [])
    return len(m) if isinstance(m, list) else 0


def _create_sqlite_schema(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        PRAGMA journal_mode=OFF;
        PRAGMA synchronous=OFF;
        PRAGMA temp_store=MEMORY;

        CREATE TABLE tweets (
            tweet_id TEXT PRIMARY KEY,
            url TEXT,
            author_id TEXT,
            author_handle TEXT,
            author_name TEXT,
            raw_text TEXT,
            clean_text TEXT,
            posted_at TEXT,
            posted_ts INTEGER,
            collected_at TEXT,
            likes INTEGER DEFAULT 0,
            replies INTEGER DEFAULT 0,
            reposts INTEGER DEFAULT 0,
            thread_id TEXT,
            is_thread_root INTEGER DEFAULT 0,
            reply_to_tweet_id TEXT,
            quote_tweet_id TEXT,
            content_state TEXT,
            chunk_spans TEXT,
            model_name TEXT,
            ai_class TEXT,
            ai_summary TEXT,
            ai_done_at TEXT,
            unread_media INTEGER DEFAULT 0
        );

        CREATE TABLE articles (
            article_id TEXT PRIMARY KEY,
            url TEXT,
            linked_tweet_id TEXT,
            author_id TEXT,
            title TEXT,
            author_handle TEXT,
            author_name TEXT,
            raw_text TEXT,
            text TEXT,
            preview_text TEXT,
            published_at TEXT,
            published_ts INTEGER,
            collected_at TEXT,
            content_state TEXT,
            chunk_spans TEXT,
            model_name TEXT,
            ai_summary TEXT,
            ai_done_at TEXT,
            unread_media INTEGER DEFAULT 0
        );

        CREATE TABLE threads (
            thread_id TEXT PRIMARY KEY,
            root_tweet_id TEXT,
            tweet_ids TEXT,
            members TEXT,
            coverage_state TEXT,
            updated_at TEXT,
            updated_ts INTEGER,
            ai_summary TEXT,
            ai_done_at TEXT
        );

        CREATE TABLE authors (
            author_id TEXT PRIMARY KEY,
            platform TEXT,
            handle TEXT,
            name TEXT,
            aliases TEXT,
            first_seen_at TEXT,
            last_seen_at TEXT
        );

        CREATE TABLE youtube_channels (
            channel_id TEXT PRIMARY KEY,
            author_id TEXT,
            handle TEXT,
            name TEXT,
            rss_url TEXT,
            enabled INTEGER DEFAULT 1,
            preferred_languages TEXT,
            include_shorts INTEGER DEFAULT 1,
            include_live INTEGER DEFAULT 1,
            include_archived_live INTEGER DEFAULT 1,
            status TEXT,
            last_attempt_at TEXT,
            last_full_success_at TEXT,
            last_checked_at TEXT,
            last_error TEXT,
            retry_attempts INTEGER DEFAULT 0,
            retry_after TEXT
        );

        CREATE TABLE videos (
            video_id TEXT PRIMARY KEY,
            channel_id TEXT,
            url TEXT,
            title TEXT,
            description TEXT,
            duration_ms INTEGER,
            published_at TEXT,
            published_ts INTEGER,
            discovered_at TEXT,
            transcript_status TEXT,
            transcript_error TEXT,
            last_attempt_at TEXT,
            last_complete_at TEXT,
            content_kind TEXT,
            retry_attempts INTEGER DEFAULT 0,
            retry_after TEXT
        );

        CREATE TABLE transcripts (
            video_id TEXT NOT NULL,
            language TEXT NOT NULL,
            is_generated INTEGER NOT NULL,
            content_sha256 TEXT,
            title TEXT,
            text TEXT,
            cues_z BLOB,
            chunk_spans TEXT,
            fetched_at TEXT,
            fetched_ts INTEGER,
            content_state TEXT,
            model_name TEXT,
            topic_boxes TEXT,
            box_sig TEXT,
            box_valid INTEGER DEFAULT 0,
            ai_done_at TEXT,
            PRIMARY KEY (video_id, language, is_generated)
        );

        CREATE TABLE runs (
            run_id TEXT PRIMARY KEY,
            source TEXT,
            trigger TEXT,
            relevant_date TEXT,
            status TEXT,
            started_at TEXT,
            finished_at TEXT,
            coverage TEXT,
            errors TEXT,
            counts TEXT,
            stop_reason TEXT,
            retry_after TEXT
        );

        CREATE TABLE errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT,
            source TEXT,
            facet TEXT,
            code TEXT,
            message TEXT,
            item_id TEXT,
            item_url TEXT,
            resolved INTEGER DEFAULT 0,
            action TEXT,
            retryable INTEGER DEFAULT 0,
            first_seen_at TEXT,
            last_seen_at TEXT,
            occurrences INTEGER DEFAULT 1,
            stale INTEGER DEFAULT 0
        );

        CREATE TABLE watchlist (
            handle TEXT PRIMARY KEY
        );

        CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value_json TEXT
        );

        CREATE TABLE query_embed_cache (
            query_hash TEXT PRIMARY KEY,
            query_text TEXT,
            vec BLOB NOT NULL,
            created_at INTEGER NOT NULL
        );

        CREATE TABLE chunk_meta (
            gid INTEGER PRIMARY KEY,
            source TEXT NOT NULL,
            parent TEXT,
            box TEXT,
            idx INTEGER NOT NULL,
            kind TEXT NOT NULL,
            ref TEXT NOT NULL,
            author_id TEXT,
            author TEXT,
            title TEXT,
            url TEXT,
            date_ts INTEGER,
            state TEXT,
            thread_id TEXT,
            start_ms INTEGER,
            end_ms INTEGER,
            ai INTEGER NOT NULL DEFAULT 0,
            usable INTEGER NOT NULL DEFAULT 0,
            text TEXT
        );

        CREATE VIRTUAL TABLE fts USING fts5(kind, ext_id, title, author, body, tokenize='unicode61');
        """
    )


def export_all(
    source_duckdb: Path,
    data_dir: Path,
    bin_dir: Path,
    n_clusters: int = CLUSTERS,
) -> Dict[str, Any]:
    t_start = time.perf_counter()
    root = _repo_root()
    data_dir.mkdir(parents=True, exist_ok=True)
    _ensure_sqlite_dll(root, bin_dir)
    _ensure_minilm_int8(root, data_dir / "models" / "minilm_l6_int8.bin")

    sqlite_path = data_dir / "ti.sqlite"
    sqlite_tmp = data_dir / ".ti.sqlite.tmp"
    ivf_path = data_dir / "vectors.ivf16"
    ivf_tmp = data_dir / ".vectors.ivf16.tmp"
    meta_path = data_dir / "vectors.meta"
    meta_tmp = data_dir / ".vectors.meta.tmp"
    for p in (sqlite_tmp, ivf_tmp, meta_tmp):
        p.unlink(missing_ok=True)

    print(f"Opening DuckDB read-only: {source_duckdb}")
    src = duckdb.connect(str(source_duckdb), read_only=True)
    db = sqlite3.connect(str(sqlite_tmp))
    _create_sqlite_schema(db)

    vec_blocks: List[np.ndarray] = []
    meta_records: List[Tuple[int, int, str, int, int]] = []  # (kind_code, flags, author_id, idx, date_ts)
    chunk_rows: List[tuple] = []
    fts_rows: List[tuple] = []
    next_gid = 0

    def append_chunk(
        *,
        source: str,
        parent: str,
        box: str,
        idx: int,
        kind: str,
        ref: str,
        author_id: Optional[str],
        author: str,
        title: str,
        url: str,
        date_ts: int,
        state: str,
        thread_id: Optional[str],
        start_ms: int,
        end_ms: int,
        ai: bool,
        usable: bool,
        rejected: bool,
        text: str,
        vec: Optional[np.ndarray],
    ) -> None:
        nonlocal next_gid
        gid = next_gid
        next_gid += 1
        has_vec = vec is not None and float(np.linalg.norm(vec)) > 0.0
        if has_vec:
            vn = (vec / float(np.linalg.norm(vec))).astype(np.float16)
            vec_blocks.append(vn.reshape(1, DIM))
        else:
            vec_blocks.append(np.zeros((1, DIM), dtype=np.float16))
        flags = (1 if usable else 0) | (2 if ai else 0) | (4 if has_vec else 0) | (8 if rejected else 0)
        aid_s = author_id or ""
        meta_records.append((KIND_CODE[kind], flags, aid_s, idx, date_ts))
        chunk_rows.append((
            gid, source, parent, box or None, idx, kind, ref,
            aid_s or None, author, title, url,
            None if date_ts == INT64_UNKNOWN else date_ts,
            state, thread_id, start_ms, end_ms,
            1 if ai else 0, 1 if usable else 0, text,
        ))

    def flush_chunks_and_fts() -> None:
        if chunk_rows:
            db.executemany(
                "INSERT INTO chunk_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                chunk_rows,
            )
            chunk_rows.clear()
        if fts_rows:
            db.executemany("INSERT INTO fts VALUES (?,?,?,?,?)", fts_rows)
            fts_rows.clear()

    counts: Dict[str, int] = {}

    # 1. Authors
    auth_rows = src.execute(
        "SELECT author_id, platform, handle, name, aliases, first_seen_at, last_seen_at FROM authors"
    ).fetchall()
    db.executemany(
        "INSERT INTO authors VALUES (?,?,?,?,?,?,?)",
        [(r[0], r[1], r[2], r[3], _to_json_str(r[4]), _ts_iso(r[5]), _ts_iso(r[6])) for r in auth_rows],
    )
    counts["authors"] = len(auth_rows)

    # 2. YouTube channels
    ch_rows = src.execute(
        "SELECT channel_id, author_id, handle, name, rss_url, enabled, preferred_languages, "
        "include_shorts, include_live, include_archived_live, status, last_attempt_at, "
        "last_full_success_at, last_checked_at, last_error, retry_attempts, retry_after "
        "FROM youtube_channels"
    ).fetchall()
    ch_map: Dict[str, Tuple[Optional[str], Optional[str], Optional[str]]] = {}
    for r in ch_rows:
        ch_map[r[0]] = (r[1], r[2], r[3])
    db.executemany(
        "INSERT INTO youtube_channels VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (
                r[0], r[1], r[2], r[3], r[4], 1 if r[5] else 0, _to_json_str(r[6]),
                1 if r[7] else 0, 1 if r[8] else 0, 1 if r[9] else 0,
                r[10], _ts_iso(r[11]), _ts_iso(r[12]), _ts_iso(r[13]),
                r[14], r[15] or 0, _ts_iso(r[16]),
            )
            for r in ch_rows
        ],
    )
    counts["youtube_channels"] = len(ch_rows)

    # 3. Videos
    vid_rows = src.execute(
        "SELECT video_id, channel_id, url, title, description, duration_ms, published_at, "
        "discovered_at, transcript_status, transcript_error, last_attempt_at, last_complete_at, "
        "content_kind, retry_attempts, retry_after FROM videos"
    ).fetchall()
    vid_map: Dict[str, Tuple[str, str, int, str]] = {}
    for r in vid_rows:
        vid_map[r[0]] = (r[2] or "", r[3] or "", _ts_epoch(r[6]), r[1] or "")
    db.executemany(
        "INSERT INTO videos VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (
                r[0], r[1], r[2], r[3], r[4], r[5], _ts_iso(r[6]), _ts_epoch(r[6]) if r[6] is not None else None,
                _ts_iso(r[7]), r[8], r[9], _ts_iso(r[10]), _ts_iso(r[11]),
                r[12], r[13] or 0, _ts_iso(r[14]),
            )
            for r in vid_rows
        ],
    )
    counts["videos"] = len(vid_rows)

    # 4. Tweets (streamed so DuckDB stays low-memory)
    t0 = time.perf_counter()
    tw_cnt = 0
    tw_cur = src.execute(
        "SELECT tweet_id, url, author_id, author_handle, author_name, raw_text, clean_text, "
        "posted_at, collected_at, likes, replies, reposts, thread_id, is_thread_root, "
        "reply_to_tweet_id, quote_tweet_id, content_state, chunk_spans, model_name, "
        "ai_class, ai_summary, ai_done_at, media, embeddings, ai_embeddings, ai_spans "
        "FROM tweets"
    )
    while True:
        batch = tw_cur.fetchmany(256)
        if not batch:
            break
        ins = []
        for r in batch:
            (tid, url, aid, handle, name, raw_text, clean_text, posted_at, collected_at,
             likes, replies, reposts, thread_id, is_root, reply_to, quote_to, state,
             spans_raw, model_name, ai_class, ai_summary, ai_done_at, media_raw, embs, ai_embs, ai_spans_raw) = r
            pts = _ts_epoch(posted_at)
            unread_m = _count_media(media_raw)
            ins.append((
                tid, url, aid, handle, name, raw_text, clean_text, _ts_iso(posted_at),
                None if pts == INT64_UNKNOWN else pts, _ts_iso(collected_at),
                likes or 0, replies or 0, reposts or 0, thread_id, 1 if is_root else 0,
                reply_to, quote_to, state, _to_json_str(spans_raw), model_name,
                ai_class, ai_summary, _ts_iso(ai_done_at), unread_m,
            ))
            author_disp = handle or name or "unknown"
            body_text = clean_text or raw_text or ""
            if body_text:
                fts_rows.append(("tweet", tid, "", author_disp, body_text))
            eff_state = "rejected" if ai_class in ("ad", "story") else (state or "complete")
            usable = eff_state in ("complete", "partial", "preview")
            rejected = ai_class in ("ad", "story")
            source_ref = f"tweet:{tid}"
            spans = _json_loads(spans_raw, [])
            arr = np.asarray(embs, dtype=np.float32) if embs is not None and len(embs) > 0 else None
            if arr is not None and arr.ndim == 2 and arr.shape[1] == DIM and isinstance(spans, list) and spans:
                n = min(len(arr), len(spans))
                for i in range(n):
                    sp = spans[i] if isinstance(spans[i], dict) else {"text": str(spans[i])}
                    txt = sp.get("text") or ""
                    if not txt:
                        continue
                    append_chunk(
                        source=source_ref, parent="", box="", idx=i, kind="tweet",
                        ref=f"{source_ref}#{i}@{_norm_ref_digest(txt)}",
                        author_id=aid, author=author_disp, title="", url=url or "",
                        date_ts=pts, state=eff_state, thread_id=thread_id,
                        start_ms=-1, end_ms=-1, ai=False, usable=usable, rejected=rejected,
                        text=txt, vec=arr[i],
                    )
            elif body_text[:1500]:
                append_chunk(
                    source=source_ref, parent="", box="", idx=0, kind="tweet",
                    ref=f"{source_ref}#0@{_norm_ref_digest(body_text[:1500])}",
                    author_id=aid, author=author_disp, title="", url=url or "",
                    date_ts=pts, state=eff_state, thread_id=thread_id,
                    start_ms=-1, end_ms=-1, ai=False, usable=usable, rejected=rejected,
                    text=body_text[:1500], vec=None,
                )
            # AI tweet chunk
            ai_spans = _json_loads(ai_spans_raw, [])
            ai_arr = np.asarray(ai_embs, dtype=np.float32) if ai_embs is not None and len(ai_embs) > 0 else None
            if (ai_class or "keep") == "keep" and ai_arr is not None and ai_arr.ndim == 2 and ai_arr.shape[1] == DIM and isinstance(ai_spans, list) and ai_spans:
                for i in range(min(len(ai_arr), len(ai_spans))):
                    txt = str(ai_spans[i].get("text", "") if isinstance(ai_spans[i], dict) else "")
                    append_chunk(
                        source=f"ai|{source_ref}", parent=source_ref, box="", idx=i, kind="tweet",
                        ref=source_ref, author_id=aid, author=author_disp, title="", url=url or "",
                        date_ts=pts, state="complete", thread_id=None,
                        start_ms=-1, end_ms=-1, ai=True, usable=True, rejected=False,
                        text=txt, vec=ai_arr[i],
                    )
            tw_cnt += 1
        db.executemany("INSERT INTO tweets VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ins)
        flush_chunks_and_fts()
    counts["tweets"] = tw_cnt
    print(f"Exported tweets={tw_cnt} in {time.perf_counter() - t0:.1f}s")

    # 5. Articles
    t0 = time.perf_counter()
    art_cnt = 0
    for r in src.execute(
        "SELECT article_id, url, linked_tweet_id, author_id, title, author_handle, author_name, "
        "raw_text, text, preview_text, published_at, collected_at, content_state, chunk_spans, "
        "model_name, ai_summary, ai_done_at, embeddings, ai_embeddings, ai_spans "
        "FROM articles"
    ).fetchall():
        (aid_, url, ltid, aid, title, handle, name, raw_text, text, preview_text,
         pub, coll, state, spans_raw, model_name, ai_summary, ai_done_at, embs, ai_embs, ai_spans_raw) = r
        pts = _ts_epoch(pub)
        if pts == INT64_UNKNOWN:
            pts = _ts_epoch(coll)
        db.execute(
            "INSERT INTO articles VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                aid_, url, ltid, aid, title, handle, name, raw_text, text, preview_text,
                _ts_iso(pub), None if pts == INT64_UNKNOWN else pts, _ts_iso(coll), state,
                _to_json_str(spans_raw), model_name, ai_summary, _ts_iso(ai_done_at), 0,
            ),
        )
        author_disp = handle or name or "unknown"
        body = text or raw_text or ""
        if body:
            fts_rows.append(("article", aid_, title or "", author_disp, (title or "") + "\n" + body))
        eff_state = state or "complete"
        usable = eff_state in ("complete", "partial", "preview")
        source_ref = f"article:{aid_}"
        spans = _json_loads(spans_raw, [])
        arr = np.asarray(embs, dtype=np.float32) if embs is not None and len(embs) > 0 else None
        if arr is not None and arr.ndim == 2 and arr.shape[1] == DIM and isinstance(spans, list) and spans:
            for i in range(min(len(arr), len(spans))):
                sp = spans[i] if isinstance(spans[i], dict) else {"text": str(spans[i])}
                txt = sp.get("text") or ""
                if not txt:
                    continue
                append_chunk(
                    source=source_ref, parent="", box="", idx=i, kind="article",
                    ref=f"{source_ref}#{i}@{_norm_ref_digest(txt)}",
                    author_id=aid, author=author_disp, title=title or "", url=url or "",
                    date_ts=pts, state=eff_state, thread_id=None,
                    start_ms=-1, end_ms=-1, ai=False, usable=usable, rejected=False,
                    text=txt, vec=arr[i],
                )
        elif body[:1500]:
            append_chunk(
                source=source_ref, parent="", box="", idx=0, kind="article",
                ref=f"{source_ref}#0@{_norm_ref_digest(body[:1500])}",
                author_id=aid, author=author_disp, title=title or "", url=url or "",
                date_ts=pts, state=eff_state, thread_id=None,
                start_ms=-1, end_ms=-1, ai=False, usable=usable, rejected=False,
                text=body[:1500], vec=None,
            )
        ai_spans = _json_loads(ai_spans_raw, [])
        ai_arr = np.asarray(ai_embs, dtype=np.float32) if ai_embs is not None and len(ai_embs) > 0 else None
        if ai_arr is not None and ai_arr.ndim == 2 and ai_arr.shape[1] == DIM and isinstance(ai_spans, list) and ai_spans:
            for i in range(min(len(ai_arr), len(ai_spans))):
                txt = str(ai_spans[i].get("text", "") if isinstance(ai_spans[i], dict) else "")
                append_chunk(
                    source=f"ai|{source_ref}", parent=source_ref, box="", idx=i, kind="article",
                    ref=source_ref, author_id=aid, author=author_disp, title=title or "", url=url or "",
                    date_ts=pts, state="complete", thread_id=None,
                    start_ms=-1, end_ms=-1, ai=True, usable=True, rejected=False,
                    text=txt, vec=ai_arr[i],
                )
        art_cnt += 1
    flush_chunks_and_fts()
    counts["articles"] = art_cnt
    print(f"Exported articles={art_cnt} in {time.perf_counter() - t0:.1f}s")

    # 6. Threads
    th_cnt = 0
    for r in src.execute(
        "SELECT th.thread_id, th.root_tweet_id, th.tweet_ids, th.members, th.coverage_state, "
        "th.updated_at, th.ai_summary, th.ai_done_at, th.ai_embeddings, th.ai_spans, "
        "tw.author_id, tw.author_handle, tw.author_name, tw.url, tw.posted_at "
        "FROM threads th LEFT JOIN tweets tw ON tw.tweet_id = th.root_tweet_id"
    ).fetchall():
        (th_id, root_id, tids_json, members_raw, cov_state, upd_at, ai_summ, ai_done,
         ai_embs, ai_spans_raw, aid, handle, name, url, posted_at) = r
        uts = _ts_epoch(upd_at)
        pts = _ts_epoch(posted_at)
        if pts == INT64_UNKNOWN:
            pts = uts
        db.execute(
            "INSERT INTO threads VALUES (?,?,?,?,?,?,?,?,?)",
            (
                th_id, root_id, _to_json_str(tids_json), _to_json_str(members_raw),
                cov_state, _ts_iso(upd_at), None if uts == INT64_UNKNOWN else uts,
                ai_summ, _ts_iso(ai_done),
            ),
        )
        author_disp = handle or name or "unknown"
        ai_spans = _json_loads(ai_spans_raw, [])
        ai_arr = np.asarray(ai_embs, dtype=np.float32) if ai_embs is not None and len(ai_embs) > 0 else None
        source_ref = f"thread:{th_id}"
        if ai_arr is not None and ai_arr.ndim == 2 and ai_arr.shape[1] == DIM and isinstance(ai_spans, list) and ai_spans:
            for i in range(min(len(ai_arr), len(ai_spans))):
                txt = str(ai_spans[i].get("text", "") if isinstance(ai_spans[i], dict) else "")
                append_chunk(
                    source=f"ai|{source_ref}", parent=source_ref, box="", idx=i, kind="tweet",
                    ref=source_ref, author_id=aid, author=author_disp, title="", url=url or "",
                    date_ts=pts, state="complete", thread_id=None,
                    start_ms=-1, end_ms=-1, ai=True, usable=True, rejected=False,
                    text=txt, vec=ai_arr[i],
                )
        th_cnt += 1
    flush_chunks_and_fts()
    counts["threads"] = th_cnt

    # 7. Transcripts (streamed in small batches to keep DuckDB pool <= 256MB)
    t0 = time.perf_counter()
    tr_cnt = 0
    cues_raw_total = cues_comp_total = 0
    tr_cur = src.execute(
        "SELECT video_id, language, is_generated, content_sha256, text, cues, chunk_spans, "
        "fetched_at, content_state, model_name, topic_boxes, box_sig, "
        "(box_sig IS NOT DISTINCT FROM md5(CAST(chunk_spans AS VARCHAR))) AS box_valid, "
        "ai_done_at, embeddings, ai_embeddings, ai_spans FROM transcripts"
    )
    while True:
        batch = tr_cur.fetchmany(64)
        if not batch:
            break
        ins = []
        for r in batch:
            (vid, lang, gen, sha, text, cues_raw, spans_raw, fetched_at, state, model_name,
             boxes_raw, box_sig, box_valid, ai_done_at, embs, ai_embs, ai_spans_raw) = r
            cues_s = _to_json_str(cues_raw) or ""
            cues_b = cues_s.encode("utf-8")
            cues_comp = zlib.compress(cues_b, 6) if cues_b else b""
            cues_raw_total += len(cues_b)
            cues_comp_total += len(cues_comp)
            v_url, v_title, v_pts, ch_id = vid_map.get(vid, ("", "", INT64_UNKNOWN, ""))
            ch_aid, ch_handle, ch_name = ch_map.get(ch_id, (None, None, None))
            fts = _ts_epoch(fetched_at)
            date_ts = v_pts if v_pts != INT64_UNKNOWN else fts
            author_disp = ch_name or ch_handle or "YouTube"
            spans_s = _to_json_str(spans_raw)
            boxes_s = _to_json_str(boxes_raw)
            ins.append((
                vid, lang, 1 if gen else 0, sha, v_title, text, cues_comp, spans_s,
                _ts_iso(fetched_at), None if fts == INT64_UNKNOWN else fts,
                state, model_name, boxes_s, box_sig, 1 if box_valid else 0, _ts_iso(ai_done_at),
            ))
            if text:
                fts_rows.append(("youtube", f"youtube:{vid}:{lang}:{bool(gen)}", v_title, author_disp, (v_title + "\n" + text)))
            eff_state = state or "complete"
            usable = eff_state in ("complete", "partial", "preview")
            source_ref = f"youtube:{vid}:{lang}:{bool(gen)}"
            spans = _json_loads(spans_raw, [])
            arr = np.asarray(embs, dtype=np.float32) if embs is not None and len(embs) > 0 else None
            if arr is not None and arr.ndim == 2 and arr.shape[1] == DIM and isinstance(spans, list) and spans:
                for i in range(min(len(arr), len(spans))):
                    sp = spans[i] if isinstance(spans[i], dict) else {"text": str(spans[i])}
                    txt = sp.get("text") or ""
                    if not txt:
                        continue
                    sms = int(sp["start_ms"]) if isinstance(sp.get("start_ms"), (int, float)) else -1
                    ems = int(sp["end_ms"]) if isinstance(sp.get("end_ms"), (int, float)) else -1
                    ref = f"{source_ref}#{i}@{sms}" if sms >= 0 else f"{source_ref}#{i}"
                    append_chunk(
                        source=source_ref, parent="", box="", idx=i, kind="youtube",
                        ref=ref, author_id=ch_aid, author=author_disp, title=v_title, url=v_url,
                        date_ts=date_ts, state=eff_state, thread_id=None,
                        start_ms=sms, end_ms=ems, ai=False, usable=usable, rejected=False,
                        text=txt, vec=arr[i],
                    )
            elif text and text[:1500]:
                append_chunk(
                    source=source_ref, parent="", box="", idx=0, kind="youtube",
                    ref=f"{source_ref}#0", author_id=ch_aid, author=author_disp, title=v_title, url=v_url,
                    date_ts=date_ts, state=eff_state, thread_id=None,
                    start_ms=-1, end_ms=-1, ai=False, usable=usable, rejected=False,
                    text=text[:1500], vec=None,
                )
            ai_spans = _json_loads(ai_spans_raw, [])
            ai_arr = np.asarray(ai_embs, dtype=np.float32) if ai_embs is not None and len(ai_embs) > 0 else None
            if ai_arr is not None and ai_arr.ndim == 2 and ai_arr.shape[1] == DIM and isinstance(ai_spans, list) and ai_spans:
                for i in range(min(len(ai_arr), len(ai_spans))):
                    sp = ai_spans[i] if isinstance(ai_spans[i], dict) else {}
                    txt = str(sp.get("text", ""))
                    box_id = str(sp.get("box") or "")
                    append_chunk(
                        source=f"ai|{source_ref}", parent=source_ref, box=box_id, idx=i, kind="youtube",
                        ref=source_ref, author_id=ch_aid, author=author_disp, title=v_title, url=v_url,
                        date_ts=date_ts, state="complete", thread_id=None,
                        start_ms=-1, end_ms=-1, ai=True, usable=True, rejected=False,
                        text=txt, vec=ai_arr[i],
                    )
            tr_cnt += 1
        db.executemany("INSERT INTO transcripts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ins)
        flush_chunks_and_fts()
    counts["transcripts"] = tr_cnt
    print(
        f"Exported transcripts={tr_cnt} in {time.perf_counter() - t0:.1f}s "
        f"(cues zlib {cues_raw_total} -> {cues_comp_total}, {cues_raw_total / max(cues_comp_total, 1):.2f}x)"
    )

    # 8. Runs + flattened errors
    run_rows = src.execute(
        "SELECT run_id, source, trigger, relevant_date, status, started_at, finished_at, "
        "coverage, errors, counts, stop_reason, retry_after FROM runs ORDER BY started_at DESC"
    ).fetchall()
    active_ids = {r[0] for r in run_rows if r[4] == "running"}
    latest_by_src: Dict[str, str] = {}
    for r in run_rows:
        if r[1] in ("x", "youtube") and r[1] not in latest_by_src and not str(r[0]).startswith("system:"):
            latest_by_src[r[1]] = r[0]
    live_ids = set(active_ids) | set(latest_by_src.values())

    err_rows = []
    for r in run_rows:
        run_id, r_src, trig, rel_date, r_status, started_at, finished_at, cov, errs_raw, r_counts, stop_r, retry_a = r
        errs_s = _to_json_str(errs_raw)
        db.execute(
            "INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                run_id, r_src, trig, str(rel_date) if rel_date is not None else None,
                r_status, _ts_iso(started_at), _ts_iso(finished_at),
                _to_json_str(cov), errs_s, _to_json_str(r_counts), stop_r, _ts_iso(retry_a),
            ),
        )
        parsed_errs = _json_loads(errs_raw, [])
        if isinstance(parsed_errs, list):
            for e in parsed_errs:
                if not isinstance(e, dict):
                    continue
                resolved = bool(e.get("resolved", False))
                is_stale = (not resolved) and (not str(run_id).startswith("system:")) and (run_id not in live_ids)
                err_rows.append((
                    run_id, e.get("source") or r_src, e.get("facet"), e.get("code") or "ERROR",
                    _to_json_str(e.get("message")) if isinstance(e.get("message"), (dict, list)) else str(e.get("message") or ""),
                    e.get("item_id") or e.get("item_key") or e.get("tweet_id") or e.get("article_id"),
                    e.get("item_url"), 1 if resolved else 0, e.get("action"),
                    1 if e.get("retryable") else 0, e.get("first_seen_at") or e.get("timestamp"),
                    e.get("last_seen_at") or e.get("first_seen_at") or e.get("timestamp"),
                    int(e.get("occurrences") or 1), 1 if is_stale else 0,
                ))
    if err_rows:
        db.executemany(
            "INSERT INTO errors(run_id, source, facet, code, message, item_id, item_url, resolved, "
            "action, retryable, first_seen_at, last_seen_at, occurrences, stale) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            err_rows,
        )
    counts["runs"] = len(run_rows)

    # 9. Watchlist + settings snapshot
    wl_seen = set()
    for wl_path in (root / "config" / "x_watchlist.json", root / "data" / "x_watchlist.json"):
        if wl_path.is_file():
            try:
                doc = json.loads(wl_path.read_text(encoding="utf-8"))
                items = doc.get("handles") if isinstance(doc, dict) else doc
                for h in items or []:
                    nh = str(h or "").lstrip("@").strip().lower()
                    if nh and nh not in wl_seen:
                        wl_seen.add(nh)
                        db.execute("INSERT OR IGNORE INTO watchlist VALUES (?)", (nh,))
            except Exception:
                pass
    settings_path = root / "data" / "settings.json"
    if settings_path.is_file():
        try:
            sdoc = json.loads(settings_path.read_text(encoding="utf-8"))
            if isinstance(sdoc, dict):
                for k, v in sdoc.items():
                    db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (k, json.dumps(v)))
        except Exception:
            pass

    # Verify exact row-count parity before finalizing
    duck_counts = {
        t: src.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        for t in ("tweets", "articles", "threads", "transcripts", "videos", "youtube_channels", "runs", "authors")
    }
    src.close()
    for t, dc in duck_counts.items():
        sc = db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        if dc != sc:
            raise RuntimeError(f"Parity mismatch on {t}: duck={dc} vs sqlite={sc}")

    # Add query indexes before closing SQLite
    db.executescript(
        """
        CREATE INDEX idx_chunk_source ON chunk_meta(source, idx);
        CREATE INDEX idx_chunk_parent ON chunk_meta(parent);
        CREATE INDEX idx_tweets_posted ON tweets(posted_ts DESC);
        CREATE INDEX idx_tweets_author ON tweets(author_id);
        CREATE INDEX idx_tweets_thread ON tweets(thread_id);
        CREATE INDEX idx_errors_resolved ON errors(resolved, id);
        """
    )
    db.commit()
    db.execute("PRAGMA journal_mode=WAL")
    db.close()

    # 10. Build vectors.ivf16 (spherical k-means over unit-norm chunks with vectors)
    t_vec = time.perf_counter()
    V = np.vstack(vec_blocks).astype(np.float16) if vec_blocks else np.zeros((0, DIM), dtype=np.float16)
    nvec = len(V)
    has_vec_indices = np.array([i for i, m in enumerate(meta_records) if (m[1] & 4) != 0], dtype=np.int64)
    k_eff = min(n_clusters, max(1, len(has_vec_indices)))
    rng = np.random.default_rng(42)
    if len(has_vec_indices) > 0:
        Vf = V[has_vec_indices].astype(np.float32)
        init_pick = rng.choice(len(Vf), size=k_eff, replace=False)
        C = Vf[init_pick].copy()
        for _ in range(12):
            assign_nz = np.argmax(Vf @ C.T, axis=1)
            newC = np.zeros_like(C)
            counts_c = np.bincount(assign_nz, minlength=k_eff)
            np.add.at(newC, assign_nz, Vf)
            empty = counts_c == 0
            if empty.any():
                newC[empty] = Vf[rng.choice(len(Vf), size=int(empty.sum()), replace=False)]
            norms_c = np.linalg.norm(newC, axis=1, keepdims=True)
            norms_c[norms_c == 0] = 1.0
            C = newC / norms_c
        assign_nz = np.argmax(Vf @ C.T, axis=1)
        order_clusters = [has_vec_indices[assign_nz == c] for c in range(k_eff)]
    else:
        C = np.zeros((1, DIM), dtype=np.float32)
        order_clusters = [np.zeros(0, dtype=np.int64)]

    with open(ivf_tmp, "wb") as f:
        f.write(struct.pack("<4sIIII", b"IV16", nvec, k_eff, DIM, 0))
        f.write(C.astype("<f4").tobytes())
        off_pos = f.tell()
        f.write(b"\x00" * (8 * (k_eff + 1)))
        offsets = []
        for c in range(k_eff):
            idxs = order_clusters[c]
            offsets.append(f.tell())
            f.write(idxs.astype("<u4").tobytes())
            f.write(np.asarray(V[idxs], dtype="<f2").tobytes())
        offsets.append(f.tell())
        f.seek(off_pos)
        f.write(np.array(offsets, dtype="<u8").tobytes())

    # 11. Build compact binary vectors.meta (~1.1 MiB RAM for instant kind/author/date/usable masks)
    author_list = [""]
    author_to_idx: Dict[str, int] = {"": 0}
    for _, _, aid_s, _, _ in meta_records:
        if aid_s not in author_to_idx:
            author_to_idx[aid_s] = len(author_list)
            author_list.append(aid_s)
    authors_bytes = json.dumps(author_list, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    with open(meta_tmp, "wb") as mf:
        mf.write(struct.pack("<4sIII", b"VMT1", nvec, len(author_list), len(authors_bytes)))
        mf.write(authors_bytes)
        rec_buf = bytearray(nvec * 16)
        for i, (kcode, flags, aid_s, cidx, dts) in enumerate(meta_records):
            struct.pack_into("<BBHiq", rec_buf, i * 16, kcode, flags, author_to_idx[aid_s], cidx, dts)
        mf.write(rec_buf)

    os.replace(sqlite_tmp, sqlite_path)
    os.replace(ivf_tmp, ivf_path)
    os.replace(meta_tmp, meta_path)

    summary = {
        "source": str(source_duckdb),
        "sqlite_path": str(sqlite_path),
        "sqlite_bytes": sqlite_path.stat().st_size,
        "ivf_path": str(ivf_path),
        "ivf_bytes": ivf_path.stat().st_size,
        "meta_path": str(meta_path),
        "meta_bytes": meta_path.stat().st_size,
        "n_chunks": nvec,
        "n_vec_chunks": int(len(has_vec_indices)),
        "clusters": k_eff,
        "parity_counts": duck_counts,
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "vec_elapsed_s": round(time.perf_counter() - t_vec, 2),
    }
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Tweet Intelligence DuckDB to Go SQLite + IVF16 store.")
    parser.add_argument("--source", default=None, help="Path to source DuckDB (defaults to latest verified backup)")
    parser.add_argument("--data-dir", default="data", help="Output data directory")
    parser.add_argument("--bin-dir", default="bin", help="Output bin directory")
    parser.add_argument("--clusters", type=int, default=CLUSTERS, help="Number of IVF clusters (default 128)")
    args = parser.parse_args()
    root = _repo_root()
    src = _resolve_source_duckdb(root, args.source)
    data_dir = Path(args.data_dir)
    if not data_dir.is_absolute():
        data_dir = root / data_dir
    bin_dir = Path(args.bin_dir)
    if not bin_dir.is_absolute():
        bin_dir = root / bin_dir
    export_all(src, data_dir, bin_dir, n_clusters=args.clusters)


if __name__ == "__main__":
    main()
