"""Does the archive answer "where in this long video" without paying for the whole video?

Bharat's stated top YouTube concern: find the moment inside a ~290k-character transcript.
This runs the question against the LIVE MCP server over SSE, exactly as a desktop agent
would, and separates two different things that are easy to confuse:

  mechanism - a segment ref pulls a timestamped passage, and it costs a fraction of the
              whole transcript (this is retrieval, and it is what he asked for);
  coverage  - whether that row carries a real AI description instead of a placeholder
              (this is the quota-blocked Topic Box backlog, not retrieval).

    .venv\\Scripts\\python.exe tools\\segment_retrieval_check.py
    .venv\\Scripts\\python.exe tools\\segment_retrieval_check.py --video jdCKiEJpwf4
"""
from __future__ import annotations

import argparse
import asyncio
import re
import sys

URL = "http://127.0.0.1:3010/sse"
QUESTION = "what actually moves cold email reply rate, in the words of the people I follow"

ROW = re.compile(r"^\s+Q(\d+)\.(\d+)\s+\|\s+rel\s+([\d.]+)\s+\|\s+~(\d+)\s+tok\s+\|\s+(.+?)\s+\|")
REF = re.compile(r"^\s+ref:\s+(\S+)")
DESC = re.compile(r"^\s+desc:\s*(.+)$")
STAMP = re.compile(r"\[(\d+:\d{2}(?::\d{2})?)-(\d+:\d{2}(?::\d{2})?)(?: \+context)?\]")
PLACEHOLDER = ("not built for this video", "AI description pending")


def toks(text: str) -> int:
    return max(1, len(text) // 4)


def rows_of(manifest: str):
    rows, cur = [], None
    for line in manifest.splitlines():
        m = ROW.match(line)
        if m:
            cur = {"rel": float(m.group(3)), "cost": int(m.group(4)), "label": m.group(5).strip(),
                   "ref": None, "desc": ""}
            rows.append(cur)
            continue
        r = REF.match(line)
        if r and cur is not None and cur["ref"] is None:
            cur["ref"] = r.group(1)
            continue
        d = DESC.match(line)
        if d and cur is not None and not cur["desc"]:
            cur["desc"] = d.group(1).strip()
    return [r for r in rows if r["ref"]]


def is_placeholder(desc: str) -> bool:
    return (not desc) or any(p in desc for p in PLACEHOLDER)


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", help="test this video id instead of the best-scoring one")
    ap.add_argument("--question", default=QUESTION)
    args = ap.parse_args()

    from mcp.client.sse import sse_client
    from mcp.client.session import ClientSession

    failures: list[str] = []
    gaps: list[str] = []

    async with sse_client(URL) as (rs, ws):
        async with ClientSession(rs, ws) as s:
            await s.initialize()

            res = await s.call_tool("search", arguments={"queries": [args.question], "rows_per_query": 10})
            manifest = "\n".join(getattr(c, "text", "") or "" for c in res.content)
            rows = rows_of(manifest)
            video = [r for r in rows if r["label"].startswith(("YouTube segment", "YouTube topic"))]
            print(f"manifest ~{toks(manifest)} tok | {len(rows)} rows | {len(video)} video rows")
            if not video:
                failures.append("no video rows for a question this archive is full of")
            for r in video:
                mark = "placeholder" if is_placeholder(r["desc"]) else "described"
                print(f"  {r['rel']:.2f}  ~{r['cost']:>6} tok  {r['ref']}  [{mark}]")
            described = [r for r in video if not is_placeholder(r["desc"])]
            if video and not described:
                gaps.append(f"all {len(video)} video rows carry a placeholder description "
                            "(Topic Box backlog, quota-blocked)")

            seg = None
            if args.video:
                seg = next((r for r in video if args.video in r["ref"]), None)
                if seg is None:  # the requested video may not rank for this question
                    seg = {"ref": f"youtube:{args.video}:en:True#0"}
            else:
                seg = next((r for r in video if "#" in r["ref"]), None)
            if seg is None:
                failures.append("no segment ref to pull")
            else:
                res = await s.call_tool("pull", arguments={"refs": [seg["ref"]], "budget": 8000})
                body = "\n".join(getattr(c, "text", "") or "" for c in res.content)
                stamps = STAMP.findall(body)
                print(f"\nsegment pull {seg['ref']} -> {len(body)} chars ~{toks(body)} tok | "
                      f"{len(stamps)} timestamped passage(s)")
                for a, b in stamps[:3]:
                    print(f"  moment {a}-{b}")
                if not body.strip():
                    failures.append("segment pull returned nothing")
                if not stamps:
                    failures.append("segment pull carried no timestamp")

                whole = seg["ref"].split("#")[0].split("@")[0]
                res = await s.call_tool("pull", arguments={"refs": [whole], "budget": 8000})
                full = "\n".join(getattr(c, "text", "") or "" for c in res.content)
                ratio = f"{toks(body)} vs {toks(full)} tok"
                print(f"whole transcript {whole} -> {len(full)} chars ~{toks(full)} tok "
                      f"(segment/whole: {ratio})")
                if body.strip() and toks(body) >= toks(full):
                    failures.append("a moment costs as much as the whole video")

                res = await s.call_tool("narrow", arguments={"refs": [seg["ref"]], "question": args.question})
                narrowed = "\n".join(getattr(c, "text", "") or "" for c in res.content)
                print(f"\nnarrow on one segment -> ~{toks(narrowed)} tok")
                if not narrowed.strip():
                    failures.append("narrow returned nothing")
                else:
                    print("  " + narrowed.strip().splitlines()[0][:160])

    for g in gaps:
        print(f"\nGAP  {g}")
    if failures:
        print("FAIL " + "; ".join(failures))
        return 1
    print("\nPASS  a moment is retrievable with timestamps, and cheaper than the whole video")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
