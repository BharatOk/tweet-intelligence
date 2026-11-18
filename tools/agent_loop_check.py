"""End-to-end proof that an agent can work a real GTM problem from the archive.

Runs the loop from docs/gtm-agent-playbook.md against the LIVE MCP server over
SSE, exactly as a desktop agent would, and reports token cost at each step.

    .venv\\Scripts\\python.exe tools\\agent_loop_check.py

Problem: his own worked example - a cold email campaign stuck at a 0.6% reply
rate. The loop is: frame angles -> search (manifests) -> pull (budgeted) ->
narrow (re-rank what we hold) -> follow-up search.
"""
from __future__ import annotations

import asyncio
import re
import sys

URL = "http://127.0.0.1:3010/sse"

PROBLEM = "My cold email campaign has a 0.6% reply rate and I cannot work out why."

# Step 1 - frame the problem as specific angles, not the raw complaint.
ANGLES = [
    "why cold email reply rates are low even with good deliverability",
    "cold email subject line and first line that get replies",
    "cold email offer and call to action that produce replies",
    "cold email list quality and targeting for reply rate",
    "cold email follow-up cadence number of touches to get a reply",
]

NARROW_QUESTION = "which of these actually explains a sub-1% reply rate, as opposed to open rate or deliverability?"

ROW = re.compile(r"^\s+Q(\d+)\.(\d+)\s+\|\s+rel\s+([\d.]+)\s+\|\s+~(\d+)\s+tok\s+\|\s+(.+?)\s+\|")
REF = re.compile(r"^\s+ref:\s+(\S+)")


def toks(text: str) -> int:
    """Cheap token estimate, same order of magnitude as the server's own."""
    return max(1, len(text) // 4)


def parse(manifest: str):
    rows, cur = [], None
    for line in manifest.splitlines():
        m = ROW.match(line)
        if m:
            cur = {"q": int(m.group(1)), "rel": float(m.group(3)), "cost": int(m.group(4)), "label": m.group(5).strip(), "ref": None}
            rows.append(cur)
            continue
        r = REF.match(line)
        if r and cur is not None:
            cur["ref"] = r.group(1)
    return [r for r in rows if r["ref"]]


def kind_of(label: str) -> str:
    for k in ("YouTube topic", "YouTube segment", "X thread", "X article", "X post"):
        if label.startswith(k):
            return k
    return label


async def main() -> int:
    from mcp.client.sse import sse_client
    from mcp.client.session import ClientSession

    failures = []

    async with sse_client(URL) as (rs, ws):
        async with ClientSession(rs, ws) as s:
            await s.initialize()
            tools = {t.name: t for t in (await s.list_tools()).tools}
            print(f"connected | {len(tools)} tools")
            for need in ("search", "pull", "narrow", "read_source"):
                if need not in tools:
                    failures.append(f"missing tool {need}")

            # ---------------- step 1+2: search over framed angles -------------
            res = await s.call_tool("search", arguments={"queries": ANGLES, "rows_per_query": 8})
            manifest = "\n".join(getattr(c, "text", "") or "" for c in res.content)
            rows = parse(manifest)
            manifest_tok = toks(manifest)

            print(f"\nSTEP search  | {len(ANGLES)} angles -> {len(rows)} rows | manifest ~{manifest_tok} tok")
            if not rows:
                failures.append("search returned no parsable rows")

            kinds = {}
            for r in rows:
                kinds[kind_of(r["label"])] = kinds.get(kind_of(r["label"]), 0) + 1
            print(f"  kinds: {kinds}")
            if len(kinds) < 2:
                failures.append(f"search returned a single kind: {kinds}")

            # no passage text may appear in a manifest
            if "desc:" not in manifest:
                failures.append("manifest has no description column")

            # ---------------- step 3: choose by value per token ---------------
            def value_per_token(r):
                return r["rel"] / max(1, r["cost"])

            ranked = sorted(rows, key=value_per_token, reverse=True)
            budget = 8000
            chosen, spent = [], 0
            for r in ranked:
                if spent + r["cost"] > budget:
                    continue
                chosen.append(r)
                spent += r["cost"]
                if len(chosen) >= 8:
                    break
            print(f"\nSTEP choose  | {len(chosen)} refs, {spent} of {budget} tok estimated")
            for r in chosen:
                print(f"  {r['rel']:.2f} rel  ~{r['cost']:>5} tok  {r['label']:<16} {r['ref']}")
            if not chosen:
                failures.append("budget selection chose nothing")

            # ---------------- step 4: one pull, one budget -------------------
            res = await s.call_tool("pull", arguments={"refs": [r["ref"] for r in chosen], "budget": budget})
            pulled = "\n".join(getattr(c, "text", "") or "" for c in res.content)
            pulled_tok = toks(pulled)
            print(f"\nSTEP pull    | {len(chosen)} refs in 1 call | {len(pulled)} chars ~{pulled_tok} tok")
            if pulled_tok > budget * 1.35:
                failures.append(f"pull exceeded budget: ~{pulled_tok} vs {budget}")
            unresolved = [r["ref"] for r in chosen if r["ref"] not in pulled]
            if unresolved:
                print(f"  NOTE refs not echoed verbatim in output: {len(unresolved)}")
            if not pulled.strip():
                failures.append("pull returned nothing")

            # ---------------- step 5: narrow what we hold --------------------
            res = await s.call_tool("narrow", arguments={"refs": [r["ref"] for r in chosen], "question": NARROW_QUESTION})
            narrowed = "\n".join(getattr(c, "text", "") or "" for c in res.content)
            print(f"\nSTEP narrow  | question applied to {len(chosen)} refs | ~{toks(narrowed)} tok")
            if not narrowed.strip():
                failures.append("narrow returned nothing")
            top = [l for l in narrowed.splitlines() if l.strip()][:3]
            for l in top:
                print(f"  {l.strip()[:120]}")

            # ---------------- step 6: follow-up from what was learned --------
            follow = "cold email reply rate benchmark what counts as good"
            res = await s.call_tool("search", arguments={"queries": [follow], "rows_per_query": 5})
            f2 = "\n".join(getattr(c, "text", "") or "" for c in res.content)
            frows = parse(f2)
            print(f"\nSTEP follow  | \"{follow}\" -> {len(frows)} rows | ~{toks(f2)} tok")
            if not frows:
                failures.append("follow-up search returned nothing")

            total = manifest_tok + pulled_tok + toks(narrowed) + toks(f2)
            print(f"\nTOTAL CONTEXT  ~{total} tok  (manifest {manifest_tok} + pull {pulled_tok} + narrow {toks(narrowed)} + follow {toks(f2)})")

    print("\n" + ("FAIL " + "; ".join(failures) if failures else "PASS  agent loop completed unattended"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
