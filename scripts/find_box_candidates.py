#!/usr/bin/env python3
"""Find long videos with complete transcripts but no/failed Topic Boxes, via Core HTTP only."""
import json, urllib.request

BASE = "http://127.0.0.1:3010"

def get(p):
    with urllib.request.urlopen(BASE + p, timeout=30) as r:
        return json.loads(r.read().decode()).get("data")

def main():
    channels = get("/v1/channels") or []
    seen = {}
    for ch in channels:
        cid = ch.get("channel_id")
        try:
            v = get(f"/v1/channels/{cid}/videos") or {}
        except Exception:
            continue
        items = v.get("items", []) if isinstance(v, dict) else (v if isinstance(v, list) else [])
        for it in items:
            vid = it.get("video_id")
            if vid and vid not in seen:
                seen[vid] = (it.get("title", ""), ch.get("name", ""), it.get("transcript_status"))
    print("total_videos", len(seen))
    cands = []
    for vid, (title, chan, tstatus) in seen.items():
        if tstatus != "complete":
            continue
        try:
            b = get(f"/v1/videos/{vid}/topic-boxes") or {}
        except Exception:
            continue
        # shape: list of tracks with box_status / chunk_spans
        tracks = b if isinstance(b, list) else b.get("tracks", [])
        for t in (tracks or []):
            bs = t.get("status")
            n = int(t.get("chunk_count") or 0)
            has_boxes = bool(t.get("boxes"))
            if n >= 40 and not has_boxes and bs in (None, "failed", "pending", "needs_attention"):
                cands.append((n, vid, bs, title[:60], chan))
    cands.sort(reverse=True)
    print("candidates", len(cands))
    for c in cands[:20]:
        print(c)
    with open("docs/topic-box-review/candidates.json", "w", encoding="utf-8") as f:
        json.dump([{"chunks": c[0], "video_id": c[1], "box_status": c[2], "title": c[3], "channel": c[4]} for c in cands[:20]], f, indent=2)

if __name__ == "__main__":
    import os
    os.makedirs("docs/topic-box-review", exist_ok=True)
    main()
