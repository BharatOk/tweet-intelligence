import asyncio
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, Any, List

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from mcp import ClientSession
from mcp.client.sse import sse_client

EXPECTED_TOOLS = [
    "search_tweets",
    "get_thread",
    "get_article",
    "get_recent_tweets",
    "get_tweets_by_author",
    "search_youtube_transcripts",
    "get_video_transcript",
    "get_channel_videos",
    "search_all",
]

async def main():
    url = "http://127.0.0.1:3010/sse"
    print(f"=== FastMCP Real-Data SSE Verification against {url} ===")
    
    t0_conn = time.perf_counter()
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            conn_time_ms = (time.perf_counter() - t0_conn) * 1000
            print(f"[PASS] SSE session initialized in {conn_time_ms:.2f}ms")
            
            # List tools
            tools_list = await session.list_tools()
            discovered = [t.name for t in tools_list.tools]
            print(f"[PASS] Discovered {len(discovered)} tools: {discovered}")
            assert all(t in discovered for t in EXPECTED_TOOLS), "Not all expected tools are discovered!"

            # Define real-data test arguments
            test_matrix = [
                ("search_tweets", {"query": "cold email", "author": "@NickAbraham12", "limit": 3}),
                ("get_thread", {"thread_id": "2100692473383452747"}),
                ("get_article", {"article_id_or_url": "art_1789782865368_8hnv1"}),
                ("get_recent_tweets", {"days": 30, "limit": 5}),
                ("get_tweets_by_author", {"author": "@NickAbraham12", "limit": 5}),
                ("search_youtube_transcripts", {"query": "sleep and longevity", "channel": "@lexfridman", "limit": 3}),
                ("get_video_transcript", {"video_id": "NYFGCESmikA"}),
                ("get_channel_videos", {"channel": "@hubermanlab", "days": 365}),
                ("search_all", {"query": "outbound copywriter", "limit": 5}),
            ]

            results = []
            print("\n--- Executing 9 FastMCP Tools on Real Data ---")
            for tool_name, args in test_matrix:
                t0 = time.perf_counter()
                res = await session.call_tool(tool_name, arguments=args)
                latency_ms = (time.perf_counter() - t0) * 1000
                
                text_content = ""
                for c in res.content:
                    if hasattr(c, "text"):
                        text_content += c.text
                
                is_error = getattr(res, "isError", False)
                char_len = len(text_content)
                status_str = "PASS" if not is_error and char_len > 0 else "FAIL"
                
                results.append({
                    "tool": tool_name,
                    "status": status_str,
                    "latency_ms": round(latency_ms, 2),
                    "response_chars": char_len,
                    "snippet": text_content[:120].replace("\n", " "),
                    "full_content": text_content,
                })
                print(f"[{status_str}] {tool_name:28} | Latency: {latency_ms:6.2f}ms | Chars: {char_len:8d} | Snippet: {text_content[:80]!r}")

            # Specific verification: Gate G-14 (Unchunked Full-Text Retrieval for Long Transcripts)
            vt = next(r for r in results if r["tool"] == "get_video_transcript")
            print("\n--- Gate G-14 Verification: Long Video Transcript (NYFGCESmikA) ---")
            print(f"Total Transcript Output Characters: {vt['response_chars']:,}")
            assert vt["response_chars"] > 260000, f"Expected >260k chars, got {vt['response_chars']}"
            print(f"[PASS] Gate G-14 Full-Text Intact! No chunking truncation detected ({vt['response_chars']:,} chars preserved).")

            # Verification of /v1/search HTTP endpoint scores
            print("\n--- Gate G-01 & G-14 HTTP Semantic Retrieval Check (/v1/search) ---")
            search_url = "http://127.0.0.1:3010/v1/search?query=sleep%20and%20longevity&limit=3"
            t_req0 = time.perf_counter()
            with urllib.request.urlopen(search_url) as resp:
                http_data = json.loads(resp.read().decode("utf-8"))
            http_latency_ms = (time.perf_counter() - t_req0) * 1000
            
            items = http_data.get("data", {}).get("items", [])
            print(f"HTTP Search Latency: {http_latency_ms:.2f}ms, Items returned: {len(items)}")
            for idx, item in enumerate(items):
                rank_info = item.get("rank_components", {})
                print(f"  Item #{idx+1}: {item.get('kind')} {item.get('id')} ({item.get('author')})")
                print(f"     Title/Snippet: {item.get('title') or item.get('clean_text', '')[:70]!r}")
                print(f"     Final Score: {rank_info.get('final_score')} | Semantic Rank: {rank_info.get('semantic_rank')} | Keyword Rank: {rank_info.get('keyword_rank')}")

            # Print Summary Table
            print("\n=== FAST-MCP 9-TOOL VERIFICATION MATRIX ===")
            print("| # | Tool Name | Status | Latency | Response Size | Real Data Target |")
            print("|---|-----------|--------|---------|---------------|------------------|")
            for i, r in enumerate(results, 1):
                target = list(test_matrix[i-1][1].values())[0]
                print(f"| {i} | `{r['tool']}` | {'PASS' if r['status']=='PASS' else 'FAIL'} | {r['latency_ms']} ms | {r['response_chars']:,} chars | `{target}` |")

if __name__ == "__main__":
    asyncio.run(main())
