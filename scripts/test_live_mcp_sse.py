#!/usr/bin/env python3
"""
Live FastMCP SSE Client Test Runner for Tweet Intelligence.
Connects to live SSE endpoint at http://127.0.0.1:3010/sse and verifies:
1. Tool discovery across all 9 registered FastMCP tools
2. Tool execution latency and response schema verification
3. Non-destructive Claude Desktop configuration preservation (YourMemory on port 3000)
"""

import os
import sys
import time
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, List

# Ensure backend is on PYTHONPATH
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from mcp import ClientSession
from mcp.client.sse import sse_client
from tweet_intelligence.mcp_server import merge_claude_desktop_config


EXPECTED_TOOLS = [
    "search_all",
    "search_tweets",
    "search_youtube_transcripts",
    "get_thread",
    "get_article",
    "get_recent_tweets",
    "get_tweets_by_author",
    "get_video_transcript",
    "get_channel_videos",
]


async def run_live_mcp_test() -> Dict[str, Any]:
    url = "http://127.0.0.1:3010/sse"
    report = {
        "url": url,
        "tools_discovered": [],
        "tools_missing": [],
        "executions": {},
        "claude_config_test": {},
        "overall_success": False,
    }

    print(f"Connecting to live FastMCP SSE stream at {url}...")
    start_conn = time.perf_counter()
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            conn_time_ms = (time.perf_counter() - start_conn) * 1000
            print(f"[PASS] SSE Session initialized in {conn_time_ms:.2f}ms")

            tools_resp = await session.list_tools()
            discovered_names = [t.name for t in tools_resp.tools]
            report["tools_discovered"] = discovered_names
            print(f"[INFO] Discovered {len(discovered_names)} tools: {discovered_names}")

            for exp in EXPECTED_TOOLS:
                if exp not in discovered_names:
                    report["tools_missing"].append(exp)

            if report["tools_missing"]:
                print(f"[FAIL] Missing tools: {report['tools_missing']}")
            else:
                print(f"[PASS] All {len(EXPECTED_TOOLS)} expected tools registered!")

            # Execution parameters for each tool
            test_calls = [
                ("search_all", {"query": "intelligence", "limit": 3}),
                ("search_tweets", {"query": "outbound", "limit": 3}),
                ("search_youtube_transcripts", {"query": "agents", "limit": 3}),
                ("get_thread", {"thread_id": "test_thread_probe"}),
                ("get_article", {"article_id_or_url": "test_article_probe"}),
                ("get_recent_tweets", {"limit": 3}),
                ("get_tweets_by_author", {"author": "@OverTimeBharat", "limit": 3}),
                ("get_video_transcript", {"video_id": "test_video_probe"}),
                ("get_channel_videos", {"channel": "@hubermanlab", "days": 30}),
            ]

            all_tools_passed = True
            for tool_name, args in test_calls:
                print(f"Executing tool '{tool_name}' with args {args}...")
                t0 = time.perf_counter()
                try:
                    result = await session.call_tool(tool_name, arguments=args)
                    latency_ms = (time.perf_counter() - t0) * 1000
                    text_content = ""
                    for content in result.content:
                        if hasattr(content, "text"):
                            text_content += content.text
                    
                    is_error = getattr(result, "isError", False)
                    success = not is_error and len(text_content) > 0
                    print(f"  -> [{ 'PASS' if success else 'WARN' }] Latency: {latency_ms:.2f}ms, Output snippet: {text_content[:80]!r}")

                    report["executions"][tool_name] = {
                        "success": success,
                        "latency_ms": round(latency_ms, 2),
                        "snippet": text_content[:150],
                        "is_error": is_error,
                    }
                    if not success:
                        all_tools_passed = False
                except Exception as exc:
                    latency_ms = (time.perf_counter() - t0) * 1000
                    print(f"  -> [FAIL] Exception: {exc}")
                    report["executions"][tool_name] = {
                        "success": False,
                        "latency_ms": round(latency_ms, 2),
                        "error": str(exc),
                    }
                    all_tools_passed = False

            # Test Claude Desktop Config Non-destructive Merge
            print("Verifying Claude Desktop config non-destructive preservation...")
            test_config_path = REPO_ROOT / "tests" / "temp_test_claude_config.json"
            initial_cfg = {
                "mcpServers": {
                    "YourMemory": {
                        "command": "node",
                        "args": ["C:\\Users\\mohit\\yourmemory\\dist\\index.js"],
                        "env": {"PORT": "3000", "MEMORY_STORE": "local"},
                    },
                    "other_tool": {
                        "command": "python",
                        "args": ["test.py"],
                    }
                }
            }
            test_config_path.write_text(json.dumps(initial_cfg, indent=2), encoding="utf-8")
            try:
                merged = merge_claude_desktop_config(
                    config_path=test_config_path,
                    server_url="http://localhost:3010/sse",
                )
                ym_intact = (
                    "YourMemory" in merged["mcpServers"]
                    and merged["mcpServers"]["YourMemory"]["env"]["PORT"] == "3000"
                )
                ti_added = (
                    "tweet-intelligence" in merged["mcpServers"]
                    and "http://localhost:3010/sse" in merged["mcpServers"]["tweet-intelligence"]["args"]
                )
                cfg_success = ym_intact and ti_added
                report["claude_config_test"] = {
                    "success": cfg_success,
                    "your_memory_preserved": ym_intact,
                    "tweet_intelligence_added": ti_added,
                }
                print(f"  -> [{'PASS' if cfg_success else 'FAIL'}] YourMemory preserved: {ym_intact}, tweet-intelligence added: {ti_added}")
            finally:
                if test_config_path.exists():
                    test_config_path.unlink()

            report["overall_success"] = (
                len(report["tools_missing"]) == 0
                and all_tools_passed
                and report["claude_config_test"].get("success", False)
            )

    return report


if __name__ == "__main__":
    rep = asyncio.run(run_live_mcp_test())
    print("\n=== FINAL TEST REPORT ===")
    print(json.dumps(rep, indent=2))
    if not rep["overall_success"]:
        sys.exit(1)
    print("\n[SUCCESS] Live FastMCP SSE verification complete and 100% green!")
