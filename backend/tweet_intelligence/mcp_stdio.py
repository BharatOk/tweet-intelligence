"""Stdio compatibility bridge to the sole Core-owned MCP service.

No subprocess database, model or duplicate retrieval implementation is created.
Run as a module or by absolute script path from any working directory.
"""

import asyncio
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any, Dict, Optional, Union

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolResult, ListToolsResult, TextContent

from backend.tweet_intelligence import mcp_server as shared

# Retain the Python compatibility API; runtime requests below always use Core.
from backend.tweet_intelligence.mcp_server import (
    get_db, set_active_db, search_tweets, get_thread, get_article,
    get_recent_tweets, get_tweets_by_author, search_youtube_transcripts,
    get_video_transcript, get_channel_videos, search_all, _format_item,
)


async def list_tools(_context=None, _params=None) -> ListToolsResult:
    """Advertise the same nine schemas even while Core is unavailable."""
    return ListToolsResult(tools=await shared.mcp.list_tools())


async def call_tool(_context, params) -> CallToolResult:
    """Forward unchanged results/errors; reconnect on each request after restarts."""
    tools = await shared.mcp.list_tools()
    if params.name not in {tool.name for tool in tools}:
        return CallToolResult(is_error=True, content=[TextContent(type="text", text="Unknown Tweet Intelligence tool.")])
    try:
        port = int(os.environ.get("TWEET_INTEL_PORT", os.environ.get("PORT", "3010")))
        async with asyncio.timeout(120):
            async with sse_client(f"http://127.0.0.1:{port}/sse", timeout=5, sse_read_timeout=120) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    return await session.call_tool(params.name, params.arguments or {})
    except Exception:
        logging.getLogger(__name__).exception("Core MCP request failed")
        return CallToolResult(is_error=True, content=[TextContent(
            type="text", text="Core MCP is unavailable or the request failed. Start the local Core and retry; no alternate archive was opened."
        )])


mcp = Server("tweet-intelligence", on_list_tools=list_tools, on_call_tool=call_tool)


def verify_or_update_claude_desktop_config(
    config_path: Optional[Union[Path, str]] = None,
    python_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Register the bridge while preserving all unrelated configuration."""
    if config_path is None:
        appdata = os.environ.get("APPDATA")
        config_path = Path(appdata) / "Claude" / "claude_desktop_config.json" if appdata else Path("claude_desktop_config.json")
    config_path = Path(config_path)
    config_data = {"mcpServers": {}}
    if config_path.exists():
        try:
            config_data = json.loads(config_path.read_text(encoding="utf-8"))
            if not isinstance(config_data, dict):
                raise ValueError("Existing assistant configuration must be an object.")
            if "mcpServers" in config_data and not isinstance(config_data["mcpServers"], dict):
                raise ValueError("Existing mcpServers must be an object.")
        except Exception as exc:
            raise ValueError(f"Existing assistant configuration was not changed: {exc}") from exc
    config_data.setdefault("mcpServers", {})["tweet-intelligence"] = {
        "command": str(python_path or sys.executable),
        "args": [str(Path(__file__).resolve())],
    }
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = config_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(config_data, indent=2), encoding="utf-8")
    os.replace(temporary, config_path)
    return config_data


async def run_stdio() -> None:
    async with stdio_server() as (read, write):
        await mcp.run(read, write, mcp.create_initialization_options())


if __name__ == "__main__":
    logging.basicConfig(stream=sys.stderr)
    asyncio.run(run_stdio())
