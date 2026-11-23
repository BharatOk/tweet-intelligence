#!/usr/bin/env python3
"""Extract the JSON topic block from the raw 638-chunk model output and write the review file."""
import json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "topic-box-review"
BASE = "http://127.0.0.1:3010"

raw = (OUT / "_1f-o0nqpEI.raw0.txt").read_text(encoding="utf-8")
# find last {...} block containing "topics"
idx = raw.rfind('{"topics"')
if idx < 0:
    idx = raw.rfind('{"topics"')
end = raw.rfind('}]}')
block = raw[idx:end+3] if idx >= 0 and end > idx else raw
try:
    data = json.loads(block)
except Exception:
    # try trimming to matching braces
    depth = 0; start = idx; stop = None
    for i, ch in enumerate(raw[idx:], start):
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: stop = i+1; break
    data = json.loads(raw[start:stop])
topics = data.get("topics", data)

tr = json.loads(urllib.request.urlopen(BASE + "/v1/transcripts/_1f-o0nqpEI", timeout=60).read().decode())["data"][0]
spans = tr["chunk_spans"]
covered = set()
body = ["VIDEO: " + "DeepSeek, China, OpenAI, NVIDIA, xAI, TSMC, Stargate, and AI Megaclusters | Lex Fridman Podcast #459",
        "CHANNEL: Lex Fridman", "VIDEO_ID: _1f-o0nqpEI", f"CHUNKS: {len(spans)}", f"TOPICS: {len(topics)}",
        "MODEL: opencode/big-pickle", "", "="*70, ""]
for k, tp in enumerate(topics, 1):
    desc = str(tp.get("description", "")).strip()
    ids_ = [int(i) for i in (tp.get("chunk_ids") or []) if isinstance(i, int) and 0 <= i < len(spans)]
    covered.update(ids_)
    body.append(f"[{k}] {desc}")
    body.append(f"    chunks ({len(ids_)}): {ids_}")
    body.append("")
missing = [i for i in range(len(spans)) if i not in covered]
body.append("="*70)
body.append(f"COVERAGE: {len(spans)-len(missing)}/{len(spans)}; missing={len(missing)}")
(OUT / "_1f-o0nqpEI.txt").write_text("\n".join(body), encoding="utf-8")
print(f"wrote _1f-o0nqpEI.txt: {len(topics)} topics, {len(missing)} missing")
