"""Topic-honest transcript chunking (TextTiling-style, using MiniLM at sentence granularity).

1. Group caption cues into sentence-sized units (~10-35 words) and embed each UNIT (never a long chunk,
   because MiniLM truncates at 256 word pieces).
2. Compare sliding windows of adjacent units; boundaries go at the deepest similarity valleys.
3. Min/max chunk sizes keep chunks embeddable (the later chunk-embedding step truncates at ~256 pieces).
Chunks carry text, char span, start/end ms and method='semantic' (marks them as new-style for backfill).
Returns None when semantic chunking is impossible (no embedder / no usable cues); callers then use the
legacy fixed-size chunker, so ingest never fails because of this step.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

import numpy as np

logger = logging.getLogger("tweet_intelligence.semantic_chunking")

MIN_UNIT_WORDS, MAX_UNIT_WORDS = 10, 35
WINDOW_UNITS = 4
MIN_CHUNK_WORDS, MAX_CHUNK_WORDS = 40, 150  # 150 words ~ 200 word pieces < MiniLM's 256 limit
_SENTENCE_END = re.compile(r"[.!?][\"')\]]?$")


def _units(text: str, cues: List[Dict[str, Any]]) -> List[Dict[str, int]]:
    units, cur, pos = [], None, 0
    for cue in cues:
        ct = re.sub(r"[ \t]+", " ", str(cue.get("text", "")).replace("\n", " ")).strip()
        if not ct:
            continue
        i = text.find(ct, pos)
        i = pos if i < 0 else i
        j = i + len(ct)
        pos = j
        start = int(cue.get("start_ms", 0))
        end = int(cue.get("end_ms", start))
        if cur is None:
            cur = {"s": i, "ms0": start, "words": 0}
        cur.update(e=j, ms1=end)
        cur["words"] += len(ct.split())
        if (cur["words"] >= MIN_UNIT_WORDS and _SENTENCE_END.search(ct)) or cur["words"] >= MAX_UNIT_WORDS:
            units.append(cur)
            cur = None
    if cur:
        units.append(cur)
    return units


def _depths(sims: np.ndarray) -> np.ndarray:
    """TextTiling depth score: how far each gap sits below the peaks on both sides."""
    n = len(sims)
    out = np.zeros(n)
    for i in range(n):
        lp = i
        while lp > 0 and sims[lp - 1] >= sims[lp]:
            lp -= 1
        rp = i
        while rp < n - 1 and sims[rp + 1] >= sims[rp]:
            rp += 1
        out[i] = (sims[lp] - sims[i]) + (sims[rp] - sims[i])
    return out


def semantic_chunk_transcript(text: str, cues: Optional[List[Dict[str, Any]]], engine: Any) -> Optional[List[Dict[str, Any]]]:
    if not text or not cues or engine is None or getattr(engine, "degraded", False):
        return None
    units = _units(text, cues)
    if not units:
        return None
    n = len(units)
    words = np.cumsum([u["words"] for u in units])  # words[i] = words in units[0..i]

    def wc(a: int, b: int) -> int:  # words in units [a, b)
        return int(words[b - 1] - (words[a - 1] if a > 0 else 0))

    boundaries: List[int] = []  # a boundary b starts a new chunk at unit b
    sims = None
    if n >= 2 * WINDOW_UNITS:
        vecs = engine.embed_chunks([{"text": text[u["s"]:u["e"]]} for u in units])
        if len(vecs) != n:
            return None
        v = np.asarray(vecs, dtype=np.float32)
        gaps = list(range(1, n))
        sim = np.zeros(len(gaps))
        for k, i in enumerate(gaps):
            left = v[max(0, i - WINDOW_UNITS):i].mean(axis=0)
            right = v[i:i + WINDOW_UNITS].mean(axis=0)
            denom = (np.linalg.norm(left) * np.linalg.norm(right)) or 1.0
            sim[k] = float(left @ right) / denom
        sims = sim
        depth = _depths(sim)
        cutoff = max(0.05, float(depth.mean() + 0.5 * depth.std()))
        cands = [k for k in range(len(sim)) if depth[k] >= cutoff and sim[k] <= sim[max(0, k - 2):k + 3].min() + 1e-9]
        for k in sorted(cands, key=lambda k: -depth[k]):
            b = k + 1
            marks = sorted(boundaries + [b])
            ok = all(wc(a, c) >= MIN_CHUNK_WORDS for a, c in zip([0] + marks, marks + [n]))
            if ok:
                boundaries = marks

    def split_long(a: int, b: int) -> List[int]:
        if wc(a, b) <= MAX_CHUNK_WORDS or b - a < 2:
            return []
        valid = [i for i in range(a + 1, b) if wc(a, i) >= MIN_CHUNK_WORDS and wc(i, b) >= MIN_CHUNK_WORDS]
        if not valid:
            valid = list(range(a + 1, b))
        if sims is not None:
            cut = min(valid, key=lambda i: sims[i - 1])
        else:
            half = wc(a, b) / 2
            cut = min(valid, key=lambda i: abs(wc(a, i) - half))
        return split_long(a, cut) + [cut] + split_long(cut, b)

    marks = sorted(boundaries)
    final: List[int] = []
    for a, b in zip([0] + marks, marks + [n]):
        final += split_long(a, b)
        if b != n:
            final.append(b)
    final = sorted(set(final))
    chunks = []
    for ci, (a, b) in enumerate(zip([0] + final, final + [n])):
        s, e = units[a]["s"], units[b - 1]["e"]
        chunks.append({"chunk_index": ci, "start_token": a, "end_token": b, "start_char": s, "end_char": e,
                       "text": text[s:e], "start_ms": units[a]["ms0"], "end_ms": units[b - 1]["ms1"], "method": "semantic"})
    return chunks
