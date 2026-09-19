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

async def main():
    url = "http://127.0.0.1:3010/sse"
    print(f"Connecting to FastMCP SSE at {url}...")
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("Session initialized. Running creator queries...")

            # 1. search_tweets for 'decision' (Mitchell Keller's tweet)
            res1 = await session.call_tool("search_tweets", arguments={"query": "decision"})
            print("\n1. search_tweets('decision'):")
            print(res1.content[0].text if res1.content else "No content")

            # 2. search_tweets for 'copywriter' (Arrow of Apollo tweet)
            res2 = await session.call_tool("search_tweets", arguments={"query": "copywriter"})
            print("\n2. search_tweets('copywriter'):")
            print(res2.content[0].text if res2.content else "No content")

            # 3. get_tweets_by_author for '@MitchellKeller_'
            res3 = await session.call_tool("get_tweets_by_author", arguments={"author": "@MitchellKeller_"})
            print("\n3. get_tweets_by_author('@MitchellKeller_'):")
            print(res3.content[0].text if res3.content else "No content")

            # 4. get_tweets_by_author for '@cbwritescopy'
            res4 = await session.call_tool("get_tweets_by_author", arguments={"author": "@cbwritescopy"})
            print("\n4. get_tweets_by_author('@cbwritescopy'):")
            print(res4.content[0].text if res4.content else "No content")

            # 5. search_all for 'fitness' (YouTube Huberman transcript)
            res5 = await session.call_tool("search_all", arguments={"query": "fitness"})
            print("\n5. search_all('fitness'):")
            print(res5.content[0].text[:300] if res5.content else "No content")

if __name__ == "__main__":
    asyncio.run(main())
