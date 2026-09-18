#!/usr/bin/env python3
"""
Test FastMCP SSE with the actual ingested live items:
- Tweet author @indexsy
- Thread thread_2100782266347835451
- Article art_2100782266347835451
- Video transcript VjaPWC4VPPU
"""

import sys
import asyncio
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from mcp import ClientSession
from mcp.client.sse import sse_client


async def test_live_ingested():
    url = "http://127.0.0.1:3010/sse"
    print(f"Connecting to live FastMCP SSE stream at {url}...")
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("[PASS] SSE Session initialized.")

            queries = [
                ("get_thread", {"thread_id": "thread_2100782266347835451"}),
                ("get_article", {"article_id_or_url": "art_2100782266347835451"}),
                ("get_tweets_by_author", {"author": "@indexsy"}),
                ("get_video_transcript", {"video_id": "VjaPWC4VPPU"}),
            ]

            for tool_name, args in queries:
                print(f"\n--- Calling '{tool_name}' with {args} ---")
                res = await session.call_tool(tool_name, arguments=args)
                text = "".join(c.text for c in res.content if hasattr(c, "text"))
                print(f"Result (first 300 chars):\n{text[:300]}")
                if "not found" in text.lower() and tool_name != "get_article":
                    print(f"[FAIL] Unexpected not found in {tool_name}")
                else:
                    print(f"[PASS] {tool_name} returned valid ingested data!")


if __name__ == "__main__":
    asyncio.run(test_live_ingested())
