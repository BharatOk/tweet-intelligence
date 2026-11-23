#!/usr/bin/env python3
"""D-092 SPEC 4 build-mode sample generator: topic boxes for N long videos via opencode CLI.

Pulls chunk_spans from Core HTTP (DB is locked by Core), calls opencode CLI with the
CURRENT topic-box prompt, and writes one human-readable review file per video to
docs/topic-box-review/. Does NOT touch the DB, queue, or Core state.
"""
import json, os, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "topic-box-review"
BASE = "http://127.0.0.1:3010"
OPENCODE = Path(os.environ.get("APPDATA", "")) / "npm" / "opencode.cmd"
MODEL = os.environ.get("TI_BOX_MODEL", "opencode/big-pickle")

TOPIC_BOX_PROMPT = """You are indexing one long video transcript for a research archive used by sales/GTM agents.
Video: {video_title} (channel: {channel})

The transcript is split into numbered chunks (with timestamps). Read ALL of them, then decide how many DISTINCT
topics the video really contains (no preset number). For each topic write ONE specific one-line description of what is
actually said (concrete claims, tactics, numbers; never a generic label like "Introduction" or "Tips").

Rules:
- Assign every chunk to one or more topics. A chunk that touches two topics belongs in BOTH. Never force-fit.
- Chunks of the same topic that are far apart in the video belong in the same topic.
- Write each description as ONE complete sentence of at most 45 words, ending with a full stop. Never leave one unfinished.
- Every chunk id must appear in at least one topic. Anything truly unclassifiable goes in a topic whose description
  starts with "Unclassified".
Return ONLY JSON: {"topics":[{"description":"...","chunk_ids":[0,1,2]}]}

CHUNKS:
{chunks}"""


def get(p):
    with urllib.request.urlopen(BASE + p, timeout=60) as r:
        return json.loads(r.read().decode()).get("data")


def mmss(ms):
    s = int(ms or 0) // 1000
    return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"


def call_opencode(prompt):
    workdir = tempfile.mkdtemp(prefix="ti_box_review_")
    pf = Path(workdir) / "prompt.txt"
    pf.write_text(prompt, encoding="utf-8")
    r = subprocess.run([str(OPENCODE), "run", "--format", "json", "--model", MODEL, f"@{pf}"],
                       cwd=workdir, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=1200)
    texts = []
    for line in (r.stdout or "").splitlines():
        try:
            d = json.loads(line.strip())
        except ValueError:
            continue
        part = d.get("part") or {}
        if part.get("type") == "text" and part.get("text"):
            texts.append(part["text"])
    text = "\n".join(texts).strip()
    if r.returncode != 0 or not text:
        raise RuntimeError(f"rc={r.returncode} stderr={(r.stderr or '')[:300]}")
    return text


def parse_topics(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    data = json.loads(t)
    return data.get("topics") if isinstance(data, dict) else data


def main():
    ids = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    wanted = [c["video_id"] for c in ids[:5]]
    print(f"videos={wanted} model={MODEL}")
    for vid in wanted:
        meta = next(c for c in ids if c["video_id"] == vid)
        b = get(f"/v1/videos/{vid}/topic-boxes") or {}
        track = (b.get("tracks") or [{}])[0]
        spans = track.get("chunk_spans") or []
        # /v1/videos/{id}/topic-boxes may not include spans; fall back to full transcript
        if not spans:
            tr = get(f"/v1/transcripts/{vid}") or []
            if isinstance(tr, list) and tr:
                spans = tr[0].get("chunk_spans") or []
        if not spans:
            (OUT / f"{vid}.ERROR.txt").write_text(f"video={vid}\nno chunk_spans available\n", encoding="utf-8")
            print(f"  {vid}: NO SPANS", flush=True)
            continue
        title, chan = meta.get("title", ""), meta.get("channel", "")
        lines = [f"[{i}] ({mmss(s.get('start_ms',0))}-{mmss(s.get('end_ms',0))}) {s.get('text','')}" for i, s in enumerate(spans)]
        chunks_text = "\n".join(lines)
        prompt = (TOPIC_BOX_PROMPT.replace("{video_title}", title)
                  .replace("{channel}", chan).replace("{chunks}", chunks_text))
        print(f"  {vid}: {len(spans)} chunks, {len(chunks_text)} chars -> {MODEL} ...", flush=True)
        try:
            out = call_opencode(prompt)
            topics = parse_topics(out)
        except Exception as e:
            (OUT / f"{vid}.ERROR.txt").write_text(f"video={vid}\ntitle={title}\nerror={e}\n", encoding="utf-8")
            print(f"    ERROR {e}", flush=True)
            continue
        covered = set()
        body = [f"VIDEO: {title}", f"CHANNEL: {chan}", f"VIDEO_ID: {vid}",
                f"CHUNKS: {len(spans)}", f"TOPICS: {len(topics)}", f"MODEL: {MODEL}", "", "="*70, ""]
        for k, tp in enumerate(topics, 1):
            desc = str(tp.get("description", "")).strip()
            ids_ = [int(i) for i in (tp.get("chunk_ids") or []) if isinstance(i, int) and 0 <= i < len(spans)]
            covered.update(ids_)
            body.append(f"[{k}] {desc}")
            body.append(f"    chunks ({len(ids_)}): {ids_}")
            body.append("")
        missing = [i for i in range(len(spans)) if i not in covered]
        body.append("="*70)
        body.append(f"COVERAGE: {len(spans)-len(missing)}/{len(spans)} chunks; missing={len(missing)}")
        (OUT / f"{vid}.txt").write_text("\n".join(body), encoding="utf-8")
        print(f"    wrote {vid}.txt ({len(topics)} topics, {len(missing)} missing)", flush=True)
    print("done")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    main()
