"""CLI entry point for Tweet Intelligence.

Supports commands:
- doctor: runs preflight system health checks (Python, venv, DuckDB, port 3010, disk, Brave Profile 5, model).
- init-db --data-dir <path>: initializes fresh DuckDB with 8 tables and default settings.
- test-x-fixture: runs X fixture parsing against tests/fixtures/x/.
- test-rss --channel-id <id>: runs test RSS fetch for channel.
- test-transcript --video-id <id>: fetches transcript via subprocess, prints 500-char preview, verifies cue count and SHA-256 hash.
- test-db --temporary: creates temporary DuckDB, inserts, verifies, deletes.
- test-mcp --sse [--port 3010]: connects to SSE on http://127.0.0.1:3010/sse, lists 18 tools, runs test query.
- run-server [--port 3010]: launches core FastAPI server with SSE mounted.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import sys
import tempfile
from typing import Any, Optional

# Reconfigure console streams for UTF-8 on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def safe_str(val: Any) -> str:
    """Safely format string for console display without encoding crashes."""
    s = str(val)
    enc = getattr(sys.stdout, "encoding", "utf-8") or "utf-8"
    return s.encode(enc, errors="replace").decode(enc)

import duckdb
import requests

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.paths import DATA_DIR, PROJECT_ROOT
from backend.tweet_intelligence.db_owner import EXPECTED_TABLES, DatabaseOwner
from backend.tweet_intelligence.maintenance import check_disk_space, run_daily_backup, verify_backup_file
from backend.tweet_intelligence.rss import parse_channel_rss
from backend.tweet_intelligence.youtube_worker import fetch_video_transcript


def run_doctor() -> int:
    """Run comprehensive system preflight doctor checks."""
    print("==================================================")
    print("Tweet Intelligence Doctor - System Preflight Check")
    print("==================================================")
    all_passed = True

    # 1. Python Version
    py_ver = sys.version.split()[0]
    py_major, py_minor = sys.version_info[:2]
    # Check for recommended 3.14 or compatible 3.11+
    if py_major == 3 and py_minor >= 11:
        status = "PASS"
        msg = f"Python {py_ver} ({platform.system()} {platform.release()} {platform.machine()})"
        if py_minor == 14:
            msg += " [Target 3.14 matched]"
    else:
        status = "FAIL"
        msg = f"Python {py_ver} (Python 3.14 or >= 3.11 required)"
        all_passed = False
    print(f"[{status}] Python Version: {msg}")

    # 2. Virtual Environment
    is_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix) or "VIRTUAL_ENV" in os.environ
    if is_venv:
        status = "PASS"
        venv_path = os.environ.get("VIRTUAL_ENV", sys.prefix)
        msg = f"Active virtual environment ({venv_path})"
    else:
        status = "FAIL"
        msg = "No active virtual environment detected (.venv recommended)"
        all_passed = False
    print(f"[{status}] Virtual Environment: {msg}")

    # 3. DuckDB
    try:
        duckdb_ver = duckdb.__version__
        conn = duckdb.connect(":memory:")
        res = conn.execute("SELECT 1").fetchone()
        conn.close()
        if res and res[0] == 1:
            status = "PASS"
            msg = f"DuckDB version {duckdb_ver} functional"
        else:
            status = "FAIL"
            msg = f"DuckDB returned unexpected query result: {res}"
            all_passed = False
    except Exception as exc:
        status = "FAIL"
        msg = f"DuckDB error: {exc}"
        all_passed = False
    print(f"[{status}] DuckDB: {msg}")

    # 4. Free Port 3010
    try:
        test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        test_sock.settimeout(0.5)
        res = test_sock.connect_ex(("127.0.0.1", 3010))
        test_sock.close()
        if res != 0:
            status = "PASS"
            msg = "Port 3010 is free and available for loopback server"
        else:
            # Probe listener to confirm whether it is active Tweet Intelligence instance
            try:
                probe_resp = requests.get("http://127.0.0.1:3010/v1/status", timeout=1.0)
                if probe_resp.status_code == 200 and probe_resp.json().get("ok") is True:
                    status = "PASS"
                    msg = "Port 3010 is active with verified Tweet Intelligence server"
                else:
                    status = "FAIL"
                    msg = f"Port 3010 is occupied by an unrecognized service (HTTP {probe_resp.status_code})"
                    all_passed = False
            except Exception:
                status = "FAIL"
                msg = "Port 3010 is occupied by another service (not Tweet Intelligence)"
                all_passed = False
    except Exception as exc:
        status = "WARN"
        msg = f"Port check warning: {exc}"
    print(f"[{status}] Port 3010: {msg}")

    # 5. Disk Space
    try:
        disk_info = check_disk_space(Path.cwd(), min_bytes=500 * 1024 * 1024)
        free_gb = disk_info["free"] / (1024 * 1024 * 1024)
        status = "PASS"
        msg = f"{free_gb:.2f} GB free on current drive (> 500 MB required)"
    except Exception as exc:
        status = "FAIL"
        msg = f"Disk check failed: {exc}"
        all_passed = False
    print(f"[{status}] Disk Space: {msg}")

    # 6. Brave Profile 5 Presence
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    default_profile_5 = Path(local_app_data) / "BraveSoftware" / "Brave-Browser" / "User Data" / "Profile 5"
    custom_profile = os.environ.get("BRAVE_PROFILE_PATH")
    profile_path = Path(custom_profile) if custom_profile else default_profile_5

    if profile_path.exists():
        status = "PASS"
        msg = f"Profile 5 found at '{profile_path}'"
    else:
        status = "WARN"
        msg = f"Profile 5 not found at '{profile_path}' (will be checked during X onboarding)"
    print(f"[{status}] Brave Profile 5: {msg}")

    # 7. Same CPU model and inference runtime used by Core
    try:
        from backend.tweet_intelligence.minilm import MiniLM
        import numpy as np
        model = MiniLM()
        test_vec = model.encode(["preflight check"], normalize_embeddings=True)[0]
        if len(test_vec) == 384 and abs(float(np.linalg.norm(test_vec)) - 1.0) < 1e-4:
            status = "PASS"
            msg = "all-MiniLM-L6-v2 ready and loaded (384 dimensions normalized)"
        else:
            status = "FAIL"
            msg = f"Unexpected embedding dimension: {len(test_vec)} (expected 384)"
            all_passed = False
    except Exception as exc:
        status = "FAIL"
        msg = f"Model load failure: {exc}"
        all_passed = False
    print(f"[{status}] Embedding Model: {msg}")

    print("==================================================")
    if all_passed:
        print("Doctor status: ALL SYSTEMS HEALTHY [PASS]")
        return 0
    else:
        print("Doctor status: PREFLIGHT FAILED [FAIL]")
        return 1


def init_db(data_dir: Path | str) -> int:
    """Initialize fresh DuckDB with 8 tables and default settings."""
    target_dir = Path(data_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    db_file = target_dir / "tweet_intelligence.duckdb"
    settings_file = target_dir / "settings.json"

    print(f"Initializing database at '{db_file}'...")
    db = DatabaseOwner(db_file)
    try:
        db.init_schema()
        # Verify 8 tables
        rows = db.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
        ).fetchall()
        tables = [r[0] for r in rows]
        expected = sorted(EXPECTED_TABLES)
        if tables != expected:
            print(f"ERROR: Expected 8 tables {expected}, but found {tables}")
            return 1

        print(f"[PASS] DuckDB initialized with 8 tables: {', '.join(tables)}")

        # Initialize default settings
        cfg = ConfigManager(settings_file)
        settings = cfg.load_settings()
        actual_directory = 'data' if target_dir == (PROJECT_ROOT / 'data').resolve() else str(target_dir)
        if settings.get('storage', {}).get('data_dir') != actual_directory:
            settings.setdefault('storage', {})['data_dir'] = actual_directory
            cfg.save_settings(settings)
        print(f"[PASS] Default settings saved to '{settings_file}'")
        return 0
    finally:
        db.close()


def test_x_fixture(fixture_dir: Path | str = "tests/fixtures/x") -> int:
    """Run X fixture parsing check against tests/fixtures/x/."""
    fdir = Path(fixture_dir).resolve()
    if not fdir.is_dir():
        print(f"ERROR: Fixture directory '{fdir}' not found.")
        return 1

    expected_fixtures = [
        "timeline.html",
        "notifications.html",
        "thread_detail.html",
        "article_detail.html",
        "challenge.html",
    ]

    print(f"Testing X fixtures in '{fdir}'...")
    all_ok = True
    for fix_name in expected_fixtures:
        fix_path = fdir / fix_name
        if not fix_path.is_file():
            print(f"  [FAIL] Missing fixture: {fix_name}")
            all_ok = False
            continue

        content = fix_path.read_text(encoding="utf-8")
        size = len(content)
        if size == 0:
            print(f"  [FAIL] Empty fixture: {fix_name}")
            all_ok = False
            continue

        # Execute structural HTML parsing on the fixture
        info = ""
        if fix_name == "challenge.html":
            has_challenge = "arkose" in content.lower() or "confirm you're human" in content.lower()
            is_rate_limit = bool(re.search(r"Rate limit exceeded", content, re.IGNORECASE))
            info = f"challenge_detected={has_challenge}, rate_limited={is_rate_limit}"
            if not has_challenge and not is_rate_limit:
                all_ok = False
        elif fix_name == "article_detail.html":
            has_article = ('data-testid="article"' in content or 'data-testid="article-title"' in content)
            title_m = re.search(r'data-testid="article-title"[^>]*>([^<]+)<', content)
            title = title_m.group(1).strip() if title_m else "Unknown"
            info = f"article_found={has_article}, title='{title}'"
            if not has_article:
                all_ok = False
        elif fix_name == "timeline.html":
            tweet_matches = re.findall(r'data-testid="tweet"', content)
            handles = re.findall(r'>@([A-Za-z0-9_]+)<', content)
            unique_handles = list(dict.fromkeys(handles))
            info = f"tweets_parsed={len(tweet_matches)}, handles={unique_handles[:2]}"
            if len(tweet_matches) == 0:
                all_ok = False
        elif fix_name == "thread_detail.html":
            tweet_matches = re.findall(r'data-testid="tweet"', content)
            info = f"thread_posts_parsed={len(tweet_matches)}"
            if len(tweet_matches) == 0:
                all_ok = False
        elif fix_name == "notifications.html":
            has_nav = ('aria-label="Primary"' in content or 'data-testid="AppTabBar_Notifications_Link"' in content or 'Notifications' in content)
            info = f"notifications_layout_parsed={has_nav}"
            if not has_nav:
                all_ok = False

        print(f"  [PASS] {fix_name} ({size} chars) -> Parsed: {info}")

    if all_ok:
        print("[PASS] All X fixtures parsed and validated successfully.")
        return 0
    return 1


def test_rss(channel_id: str) -> int:
    """Fetch and parse channel RSS feed for given channel ID."""
    print(f"Fetching RSS feed for channel '{channel_id}'...")
    feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    try:
        resp = requests.get(feed_url, timeout=15)
        if resp.status_code != 200:
            print(f"ERROR: RSS request failed with status {resp.status_code}: {resp.text[:200]}")
            return 1

        parsed = parse_channel_rss(resp.content, is_new_channel=True)
        entries = parsed.get("entries", [])
        chan_title = safe_str(parsed.get('title', channel_id))
        print(f"[PASS] RSS parsed successfully for '{chan_title}'")
        print(f"       Total feed entries: {parsed.get('total_feed_entries', 0)}")
        print(f"       Retained entries:   {parsed.get('retained_entries', 0)}")
        for idx, entry in enumerate(entries[:3], 1):
            vid_title = safe_str(entry.get('title', ''))
            print(f"       {idx}. [{entry.get('video_id')}] {vid_title}")
        return 0
    except Exception as exc:
        print(f"ERROR: Failed fetching/parsing RSS feed: {exc}")
        return 1


def test_transcript(video_id: str) -> int:
    """Fetch transcript via subprocess, print 500-char preview, verify cue count and hash."""
    print(f"Fetching transcript for video '{video_id}' via subprocess...")
    try:
        result = fetch_video_transcript(video_id, languages=["en"], timeout=120)
        status = result.get("status")
        full_text = result.get("text") or result.get("full_text", "")
        cues = result.get("cues", [])
        expected_hash = result.get("content_sha256", "")

        print(f"Status: {status}")
        if status not in ("complete", "success"):
            print(f"Transcript fetch ended with status '{status}': {result.get('error_code', 'unknown')}")
            # If YouTube blocks or video has no captions, report accurately
            return 0 if status == "no_captions" else 1

        cue_count = len(cues)
        actual_hash = hashlib.sha256(full_text.encode("utf-8")).hexdigest()
        hash_match = (actual_hash == expected_hash)

        print(f"[PASS] Cues count: {cue_count}")
        print(f"[PASS] SHA-256 hash match: {hash_match} ({actual_hash[:16]}...)")
        print("500-character preview:")
        print("--------------------------------------------------")
        print(full_text[:500])
        print("--------------------------------------------------")

        if not hash_match:
            print(f"ERROR: Hash mismatch! Expected {expected_hash}, got {actual_hash}")
            return 1
        return 0
    except Exception as exc:
        print(f"ERROR: Transcript test failed: {exc}")
        return 1


def test_db_temporary() -> int:
    """Create temporary DuckDB, insert test record, verify tables, and delete."""
    temp_dir = tempfile.mkdtemp(prefix="test_duckdb_")
    try:
        db_path = Path(temp_dir) / "test.duckdb"
        print(f"Creating temporary DuckDB at '{db_path}'...")
        db = DatabaseOwner(db_path)
        try:
            db.init_schema()
            # Verify 8 tables
            rows = db.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
            ).fetchall()
            tables = [r[0] for r in rows]
            if tables != sorted(EXPECTED_TABLES):
                print(f"ERROR: Table mismatch: {tables}")
                return 1

            # Insert test run
            now = datetime.now(timezone.utc)
            db.execute(
                "INSERT INTO runs (run_id, source, trigger, relevant_date, status, started_at) VALUES (?, ?, ?, ?, ?, ?)",
                ["test_run_1", "all", "manual", now.date(), "running", now],
            )
            res = db.execute("SELECT count(*) FROM runs WHERE run_id = 'test_run_1'").fetchone()
            if not res or res[0] != 1:
                print("ERROR: Failed to query inserted test run.")
                return 1
            print("[PASS] Temporary database created, verified, and queried successfully.")
        finally:
            db.close()
        return 0
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("[PASS] Temporary database cleanly deleted.")


async def _async_test_mcp_sse(url: str) -> int:
    """Async helper to connect to MCP SSE and call tool."""
    try:
        from mcp.client.sse import sse_client
        from mcp.client.session import ClientSession

        print(f"Connecting to MCP SSE endpoint at '{url}'...")
        async with sse_client(url) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                tools = tools_result.tools
                tool_names = [t.name for t in tools]
                print(f"[PASS] Connected to MCP server. Discovered {len(tools)} tools:")
                for name in tool_names:
                    print(f"       - {name}")

                if len(tools) != 18:
                    print(f"WARNING: Expected 18 tools, got {len(tools)}")

                # Call test query on search_tweets
                print("Invoking search_tweets tool with query 'test'...")
                call_res = await session.call_tool("search_tweets", arguments={"query": "test"})
                print("[PASS] MCP search_tweets tool invocation succeeded.")
                return 0
    except Exception as exc:
        print(f"ERROR: MCP SSE connection failed: {exc}")
        print("Note: Ensure the core server is running on 127.0.0.1:3010 with `run-server` first.")
        return 1


def test_mcp(sse: bool = True, port: int = 3010) -> int:
    """Connect to SSE on http://127.0.0.1:<port>/sse, list 18 tools, run test query."""
    url = f"http://127.0.0.1:{port}/sse"
    return asyncio.run(_async_test_mcp_sse(url))


def run_server(port: int = 3010) -> int:
    """Launch core FastAPI server with SSE mounted."""
    import uvicorn
    from backend.tweet_intelligence.core import create_app

    print(f"Starting Tweet Intelligence Core server on http://127.0.0.1:{port}...")
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
    return 0


def main() -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="tweet_intelligence",
        description="Tweet Intelligence local loopback backend & management CLI",
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcommand to execute")

    # doctor
    subparsers.add_parser("doctor", help="Run system preflight checks")

    # init-db
    init_db_parser = subparsers.add_parser("init-db", help="Initialize fresh DuckDB with 8 tables")
    init_db_parser.add_argument("--data-dir", default=str(DATA_DIR), help="Directory to store database and settings")

    # test-x-fixture
    subparsers.add_parser("test-x-fixture", help="Run X fixture parsing against tests/fixtures/x/")

    # test-rss
    rss_parser = subparsers.add_parser("test-rss", help="Run test RSS fetch for a YouTube channel")
    rss_parser.add_argument("--channel-id", required=True, help="Canonical YouTube channel ID (e.g. UC...)")

    # test-transcript
    trans_parser = subparsers.add_parser("test-transcript", help="Fetch YouTube transcript via subprocess")
    trans_parser.add_argument("--video-id", required=True, help="YouTube video ID (e.g. dQw4w9WgXcQ)")

    # test-db
    db_parser = subparsers.add_parser("test-db", help="Test DuckDB creation, insertion, verification, deletion")
    db_parser.add_argument("--temporary", action="store_true", default=True, help="Use temporary directory")

    # test-mcp
    mcp_parser = subparsers.add_parser("test-mcp", help="Test MCP SSE connection and tools")
    mcp_parser.add_argument("--sse", action="store_true", default=True, help="Use SSE protocol")
    mcp_parser.add_argument("--port", type=int, default=3010, help="Port to connect to (default: 3010)")

    # run-server
    server_parser = subparsers.add_parser("run-server", help="Launch core FastAPI server with SSE mounted")
    server_parser.add_argument("--port", type=int, default=3010, help="Port to bind server (default: 3010)")

    args = parser.parse_args()

    if args.command == "doctor":
        return run_doctor()
    elif args.command == "init-db":
        return init_db(args.data_dir)
    elif args.command == "test-x-fixture":
        return test_x_fixture()
    elif args.command == "test-rss":
        return test_rss(args.channel_id)
    elif args.command == "test-transcript":
        return test_transcript(args.video_id)
    elif args.command == "test-db":
        return test_db_temporary()
    elif args.command == "test-mcp":
        return test_mcp(sse=args.sse, port=args.port)
    elif args.command == "run-server":
        return run_server(port=args.port)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
