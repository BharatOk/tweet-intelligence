#!/usr/bin/env python3
"""Render review samples as description + JOINED CHUNK TEXT (no raw chunk IDs to hunt).

For each of the 5 reviewed videos, parse the model's raw JSON from the saved review
file's topic descriptions/chunk IDs, fetch chunk text via Core HTTP, and write a
human-readable file where every topic shows its description followed by the full
transcript text of the chunks it covers.
"""
import json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "topic-box-review"
BASE = "http://127.0.0.1:3010"


def get(p):
    with urllib.request.urlopen(BASE + p, timeout=60) as r:
        return json.loads(r.read().decode()).get("data")


def parse_review(path):
    """Extract (description, chunk_ids) pairs from an existing review file."""
    topics = []
    cur_desc, cur_ids = None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\[(\d+)\]\s+(.*)$", line)
        if m:
            if cur_desc is not None:
                topics.append((cur_desc, cur_ids or []))
            cur_desc, cur_ids = m.group(2).strip(), []
            continue
        m2 = re.match(r"^\s+chunks \(\d+\):\s*\[(.*?)\]", line)
        if m2 and cur_ids is not None:
            cur_ids = [int(x.strip()) for x in m2.group(1).split(",") if x.strip()]
    if cur_desc is not None:
        topics.append((cur_desc, cur_ids or []))
    return topics


def mmss(ms):
    s = int(ms or 0) // 1000
    return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"


def main():
    vids = ["_1f-o0nqpEI", "jlOjM7pQSEY", "5OXWqY6l8vc", "4jG4kKFpo4I", "laJNhfk5JWQ"]
    for vid in vids:
        src = OUT / f"{vid}.txt"
        topics = parse_review(src)
        tr = get(f"/v1/transcripts/{vid}")
        spans = tr[0]["chunk_spans"] if isinstance(tr, list) and tr else []
        by_id = {int(s.get("chunk_index", i)): s for i, s in enumerate(spans)}
        title_line = ""
        for line in src.read_text(encoding="utf-8").splitlines()[:5]:
            if line.startswith("VIDEO:"):
                title_line = line
                break
        body = [title_line, f"VIDEO_ID: {vid}", f"TOPICS: {len(topics)}",
                "Each topic: its description, then the FULL transcript text of every chunk it covers.",
                "=" * 78, ""]
        for k, (desc, ids_) in enumerate(topics, 1):
            body.append(f"### TOPIC {k}: {desc}")
            body.append("")
            for ci in ids_:
                s = by_id.get(ci)
                if not s:
                    continue
                ts = f"({mmss(s.get('start_ms',0))}-{mmss(s.get('end_ms',0))})"
                body.append(f"[chunk {ci} {ts}] {s.get('text','').strip()}")
                body.append("")
            body.append("-" * 78)
            body.append("")
        (OUT / f"{vid}.FULL.txt").write_text("\n".join(body), encoding="utf-8")
        print(f"wrote {vid}.FULL.txt ({len(topics)} topics)")


if __name__ == "__main__":
    main()
