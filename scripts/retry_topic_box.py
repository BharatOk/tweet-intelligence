#!/usr/bin/env python3
"""Retry the two failed topic-box samples, saving raw model output for diagnosis."""
import json, os, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "topic-box-review"
BASE = "http://127.0.0.1:3010"
OPENCODE = Path(os.environ.get("APPDATA", "")) / "npm" / "opencode.cmd"
MODEL = os.environ.get("TI_BOX_MODEL", "opencode/big-pickle")

PROMPT = """You are indexing one long video transcript for a research archive used by sales/GTM agents.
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
Return ONLY JSON: {{"topics":[{{"description":"...","chunk_ids":[0,1,2]}}]}}

CHUNKS:
{chunks}"""


def get(p):
    with urllib.request.urlopen(BASE + p, timeout=60) as r:
        return json.loads(r.read().decode()).get("data")


def mmss(ms):
    s = int(ms or 0) // 1000
    return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"


def call(prompt):
    wd = tempfile.mkdtemp(prefix="ti_box_retry_")
    pf = Path(wd) / "p.txt"
    pf.write_text(prompt, encoding="utf-8")
    r = subprocess.run([str(OPENCODE), "run", "--format", "json", "--model", MODEL, f"@{pf}"],
                       cwd=wd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
    texts = []
    for line in (r.stdout or "").splitlines():
        try:
            d = json.loads(line.strip())
        except ValueError:
            continue
        part = d.get("part") or {}
        if part.get("type") == "text" and part.get("text"):
            texts.append(part["text"])
    return "\n".join(texts).strip(), r.returncode, (r.stderr or "")[:300]


def main():
    ids = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    for vid in ["jlOjM7pQSEY", "_1f-o0nqpEI"]:
        meta = next(c for c in ids if c["video_id"] == vid)
        tr = get(f"/v1/transcripts/{vid}")
        spans = tr[0].get("chunk_spans") if isinstance(tr, list) and tr else []
        lines = [f"[{i}] ({mmss(s.get('start_ms',0))}-{mmss(s.get('end_ms',0))}) {s.get('text','')}" for i, s in enumerate(spans)]
        chunks_text = "\n".join(lines)
        prompt = PROMPT.replace("{video_title}", meta["title"]).replace("{channel}", meta["channel"]).replace("{chunks}", chunks_text)
        print(f"{vid}: {len(spans)} chunks, {len(chunks_text)} chars", flush=True)
        for attempt in range(3):
            text, rc, err = call(prompt)
            (OUT / f"{vid}.raw{attempt}.txt").write_text(text, encoding="utf-8")
            try:
                t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
                data = json.loads(t)
                topics = data.get("topics") if isinstance(data, dict) else data
                if not isinstance(topics, list):
                    raise ValueError("no topics list")
                break
            except Exception as e:
                print(f"  attempt {attempt}: parse fail ({e}) rawlen={len(text)} rc={rc} err={err}", flush=True)
                if attempt == 2:
                    topics = None
                else:
                    prompt = "IMPORTANT: Output ONLY a JSON object, no prose, no markdown.\n\n" + prompt
        if topics is None:
            print(f"  {vid}: GAVE UP", flush=True)
            continue
        covered = set()
        body = [f"VIDEO: {meta['title']}", f"CHANNEL: {meta['channel']}", f"VIDEO_ID: {vid}",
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
        body.append(f"COVERAGE: {len(spans)-len(missing)}/{len(spans)}; missing={len(missing)}")
        (OUT / f"{vid}.txt").write_text("\n".join(body), encoding="utf-8")
        print(f"  wrote {vid}.txt ({len(topics)} topics, {len(missing)} missing)", flush=True)


if __name__ == "__main__":
    main()
