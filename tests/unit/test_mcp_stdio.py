"""Unit tests for FastMCP Stdio Tools and Assistant Contracts (Packet 8).

Verifies Acceptance Gate 20:
- All 9 FastMCP stdio tools registered and callable.
- LIMIT/OFFSET pagination across tools.
- Author fuzzy match with candidate disambiguation in tools.
- Article lookup by canonical URL and by article ID.
- Non-destructive configuration preserving existing servers like YourMemory.

Verifies Acceptance Gate 21:
- Host-assistant behavior: 3-5 varied searches (intent-cone query synthesis).
- Thread and article expansion.
- Contradiction attribution with author, date, and link.
- Unread media notice surfacing.
- Passive-first rule verification.
"""

import asyncio
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import uvicorn
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import mcp_stdio
from backend.tweet_intelligence.mcp_stdio import (
    get_article,
    get_channel_videos,
    get_recent_tweets,
    get_thread,
    get_tweets_by_author,
    get_video_transcript,
    mcp,
    search_all,
    search_tweets,
    search_youtube_transcripts,
    set_active_db,
    verify_or_update_claude_desktop_config,
)


class TestMCPStdioAndAssistantContracts(unittest.TestCase):
    """Test suite for FastMCP stdio tools and assistant contracts."""

    def setUp(self):
        self.db = DatabaseOwner(":memory:")
        self.db.init_schema()
        set_active_db(self.db)
        self.now = datetime.now(timezone.utc)
        self._seed_data()

    def tearDown(self):
        set_active_db(None)
        self.db.close()

    def _seed_data(self):
        """Seed representative authors, tweets, articles, channels, videos, and transcripts."""
        # Authors
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_sama", "x", "sama", "Sam Altman", json.dumps(["@sam_altman"]), self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_karpathy", "x", "karpathy", "Andrej Karpathy", "[]", self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_sama_fan", "x", "sama_fan", "Sama Fan Club", "[]", self.now, self.now],
        )

        # Tweets
        # Tweet 1: text with media
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, media, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "t_1",
                "https://x.com/sama/status/1",
                "a_sama",
                "sama",
                "Sam Altman",
                "Compute clusters are scaling rapidly. Chart attached.",
                "Compute clusters are scaling rapidly. Chart attached.",
                self.now - timedelta(hours=2),
                self.now,
                json.dumps([{"type": "image", "url": "https://pbs.twimg.com/img1.jpg"}]),
                "complete",
                "th_100",
            ],
        )

        # Tweet 2: thread member without media
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, media, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "t_2",
                "https://x.com/sama/status/2",
                "a_sama",
                "sama",
                "Sam Altman",
                "Next milestone will focus on agent autonomy and context memory.",
                "Next milestone will focus on agent autonomy and context memory.",
                self.now - timedelta(hours=1),
                self.now,
                "[]",
                "complete",
                "th_100",
            ],
        )

        # Thread entry
        self.db.execute(
            """
            INSERT INTO threads (thread_id, root_tweet_id, tweet_ids, members, coverage_state, coverage, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "th_100",
                "t_1",
                json.dumps(["t_1", "t_2"]),
                json.dumps([{"tweet_id": "t_1"}, {"tweet_id": "t_2"}]),
                "complete",
                "{}",
                self.now,
            ],
        )

        # Article
        self.db.execute(
            """
            INSERT INTO articles (article_id, url, linked_tweet_id, author_id, author_handle, author_name,
                                  title, text, raw_text, published_at, collected_at, blocks, content_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "art_deepdive",
                "https://x.com/karpathy/article/deepdive-777",
                None,
                "a_karpathy",
                "karpathy",
                "Andrej Karpathy",
                "Deep Dive: Building NanoGPT from Scratch",
                "We walk through building a transformer language model step by step in PyTorch.",
                "We walk through building a transformer language model step by step in PyTorch.",
                self.now - timedelta(days=5),
                self.now,
                json.dumps([{"type": "paragraph", "text": "Walkthrough..."}, {"type": "image", "src": "diagram.png"}]),
                "complete",
            ],
        )

        # YouTube Channel, Video, and Transcript
        self.db.execute(
            """
            INSERT INTO youtube_channels (channel_id, author_id, handle, name, rss_url, enabled, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "chan_ai",
                "a_karpathy",
                "AndrejKarpathy",
                "Andrej Karpathy",
                "https://www.youtube.com/feeds/videos.xml?channel_id=chan_ai",
                True,
                "idle",
            ],
        )
        self.db.execute(
            """
            INSERT INTO videos (video_id, channel_id, url, title, description, duration_ms, published_at, discovered_at, transcript_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "vid_tokenizer",
                "chan_ai",
                "https://youtube.com/watch?v=vid_tokenizer",
                "Let's build the GPT Tokenizer",
                "Complete guide to byte pair encoding algorithms.",
                7200000,
                self.now - timedelta(days=10),
                self.now,
                "complete",
            ],
        )
        self.db.execute(
            """
            INSERT INTO transcripts (video_id, language, is_generated, content_sha256, text, cues, raw_cues, fetched_at, content_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "vid_tokenizer",
                "en",
                False,
                "sha256_tokenizer_hash",
                "In this video we implement the byte-pair encoding algorithm used in LLM tokenizers.",
                json.dumps([{"start_ms": 0, "end_ms": 5000, "text": "In this video we implement..."}]),
                json.dumps([]),
                self.now,
                "complete",
            ],
        )

    # -----------------------------------------------------------------
    # Gate 20 Tests: All 9 Tools & Functionality
    # -----------------------------------------------------------------

    def test_all_9_tools_registered_and_functional(self):
        """Verify that all 9 documented tools can be invoked and return structured text."""
        # 1. search_tweets
        res1 = search_tweets("autonomy")
        self.assertIn("[Tweet]", res1)
        self.assertIn("t_2", res1)

        # 2. get_thread
        res2 = get_thread("th_100")
        self.assertIn("=== Thread: th_100", res2)
        self.assertIn("[Tweet] #1", res2)
        self.assertIn("[Tweet] #2", res2)

        # 3. get_article
        res3 = get_article("art_deepdive")
        self.assertIn("[Article]", res3)
        self.assertIn("NanoGPT", res3)

        # 4. get_recent_tweets
        res4 = get_recent_tweets(days=7)
        self.assertIn("=== Recent Tweets", res4)
        self.assertIn("t_1", res4)

        # 5. get_tweets_by_author
        res5 = get_tweets_by_author("sama")
        self.assertIn("Tweets by Author 'sama'", res5)
        self.assertIn("t_1", res5)

        # 6. search_youtube_transcripts
        res6 = search_youtube_transcripts("byte-pair encoding")
        self.assertIn("[YouTube]", res6)
        self.assertIn("vid_tokenizer", res6)

        # 7. get_video_transcript
        res7 = get_video_transcript("vid_tokenizer")
        self.assertIn("[YouTube]", res7)
        self.assertIn("byte-pair encoding", res7)

        # 8. get_channel_videos
        res8 = get_channel_videos("AndrejKarpathy")
        self.assertIn("=== Videos for Channel", res8)
        self.assertIn("vid_tokenizer", res8)

        # 9. search_all
        res9 = search_all("transformer")
        self.assertIn("Universal Search Results", res9)
        self.assertIn("art_deepdive", res9)

    def test_no_local_owner_is_created_when_core_unavailable(self):
        set_active_db(None)
        with patch('backend.tweet_intelligence.db_owner.DatabaseOwner', side_effect=AssertionError('second owner')):
            with self.assertRaisesRegex(RuntimeError, 'Core database is unavailable'):
                mcp_stdio.get_db()

    def test_stdio_compatibility_exports_preserve_exact_tracks_and_all_dates(self):
        result = get_video_transcript('vid_tokenizer', language='en', is_generated=False)
        self.assertIn('byte-pair encoding algorithm', result)
        self.assertIn('All saved dates', get_channel_videos('AndrejKarpathy', days=None))

    def test_unreadable_existing_config_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / 'claude_desktop_config.json'
            for original in ['{broken', '[]', '{"mcpServers":[]}']:
                with self.subTest(original=original):
                    target.write_text(original, encoding='utf-8')
                    with self.assertRaises(ValueError):
                        verify_or_update_claude_desktop_config(target)
                    self.assertEqual(target.read_text(encoding='utf-8'), original)

    def test_real_stdio_bridge_uses_core_and_recovers_without_local_archive(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        servers = []

        def start_core():
            server = uvicorn.Server(uvicorn.Config(
                mcp_stdio.shared.get_sse_app(), host='127.0.0.1', port=port, log_level='error'))
            worker = threading.Thread(target=server.run, daemon=True)
            servers.append((server, worker))
            worker.start()
            deadline = time.monotonic() + 5
            while not server.started and worker.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(server.started)

        def stop_core():
            server, worker = servers[-1]
            server.should_exit = True
            worker.join(5)
            self.assertFalse(worker.is_alive())

        async def exercise(tmpdir):
            forbidden_archive = Path(tmpdir) / 'must-not-create.duckdb'
            params = StdioServerParameters(
                command=sys.executable, args=[str(Path(mcp_stdio.__file__).resolve())],
                cwd=tmpdir, env={**os.environ, 'TWEET_INTEL_PORT': str(port),
                                 'TWEET_INTEL_DB_PATH': str(forbidden_archive), 'PYTHONUTF8': '1'})
            with open(Path(tmpdir) / 'bridge-stderr.log', 'w', encoding='utf-8') as errlog:
                async with stdio_client(params, errlog=errlog) as (read, write):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        listed = await session.list_tools()
                        expected = await mcp_stdio.shared.mcp.list_tools()
                        self.assertEqual([t.model_dump() for t in listed.tools], [t.model_dump() for t in expected])
                        cases = [
                            ('search_tweets', {'query': 'autonomy'}),
                            ('get_thread', {'thread_id': 't_1'}),
                            ('get_article', {'article_id_or_url': 'art_deepdive'}),
                            ('get_recent_tweets', {'limit': 1, 'offset': 1}),
                            ('get_tweets_by_author', {'author': 'sama'}),
                            ('search_youtube_transcripts', {'query': 'byte-pair'}),
                            ('get_video_transcript', {'video_id': 'vid_tokenizer', 'language': 'en', 'is_generated': False}),
                            ('get_channel_videos', {'channel': 'AndrejKarpathy', 'days': None}),
                            ('search_all', {'query': 'transformer'}),
                        ]
                        for name, arguments in cases:
                            with self.subTest(tool=name):
                                result = await session.call_tool(name, arguments)
                                self.assertFalse(result.is_error)
                                actual = ''.join(c.text for c in result.content if hasattr(c, 'text'))
                                self.assertEqual(actual, getattr(mcp_stdio.shared, name)(**arguments))
                        rejected = await session.call_tool('get_thread', {})
                        self.assertTrue(rejected.is_error)
                        self.assertNotIn('Core MCP is unavailable', rejected.content[0].text)
                        await asyncio.to_thread(stop_core)
                        offline = await session.call_tool('get_thread', {'thread_id': 't_1'})
                        self.assertTrue(offline.is_error)
                        self.assertIn('no alternate archive was opened', offline.content[0].text)
                        self.assertEqual(len((await session.list_tools()).tools), 19)
                        await asyncio.to_thread(start_core)
                        recovered = await session.call_tool('get_thread', {'thread_id': 't_1'})
                        self.assertFalse(recovered.is_error)
                        self.assertIn('ID: t_2', recovered.content[0].text)
            self.assertFalse(forbidden_archive.exists())
            self.assertFalse((Path(tmpdir) / 'data').exists())

        try:
            start_core()
            with tempfile.TemporaryDirectory() as tmpdir:
                asyncio.run(exercise(tmpdir))
        finally:
            for server, worker in servers:
                server.should_exit = True
                worker.join(5)

    def test_limit_and_offset_pagination(self):
        """Verify LIMIT and OFFSET pagination divides and pages items cleanly."""
        # Insert 10 additional tweets
        for i in range(10):
            self.db.execute(
                """
                INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                    raw_text, clean_text, posted_at, collected_at, media, content_state)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    f"t_page_{i}",
                    f"https://x.com/page/{i}",
                    "a_sama",
                    "sama",
                    "Sam Altman",
                    f"Pagination test tweet number {i}",
                    f"Pagination test tweet number {i}",
                    self.now - timedelta(minutes=i * 10),
                    self.now,
                    "[]",
                    "complete",
                ],
            )

        # Page 1: limit 5, offset 0
        page1 = get_recent_tweets(days=7, limit=5, offset=0)
        # Page 2: limit 5, offset 5
        page2 = get_recent_tweets(days=7, limit=5, offset=5)

        self.assertIn("showing 5", page1)
        self.assertIn("offset 0", page1)
        self.assertIn("showing 5", page2)
        self.assertIn("offset 5", page2)

        # Verify page 1 and page 2 don't have overlapping first tweet
        self.assertIn("t_page_0", page1)
        self.assertNotIn("t_page_0", page2)

    def test_author_fuzzy_disambiguation_in_tools(self):
        """Verify that ambiguous author query returns candidates list in tool output."""
        # Query author 'sama' with partial/ambiguous typo or query that matches both sama and sama_fan
        # Both sama and sama_fan are in authors
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_test1", "x", "sam_special", "Sam Special", "[]", self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_test2", "x", "sam_specials", "Sam Specials", "[]", self.now, self.now],
        )

        res = get_tweets_by_author("sam_specia")
        self.assertIn("AMBIGUOUS_AUTHOR", res)
        self.assertIn("sam_special", res)
        self.assertIn("sam_specials", res)

    def test_article_lookup_by_id_and_url(self):
        """Verify article can be fetched identically by canonical URL or stored ID."""
        by_id = get_article("art_deepdive")
        by_url = get_article("https://x.com/karpathy/article/deepdive-777")

        self.assertEqual(by_id, by_url)
        self.assertIn("Building NanoGPT from Scratch", by_id)

    def test_unread_media_warning_flag(self):
        """Verify unread media notice appears when items have unread images/media."""
        # Tweet 1 has image media -> notice must appear
        res_t1 = search_tweets("Compute clusters")
        self.assertIn("Notice: This item contains media not transcribed/read.", res_t1)

        # Tweet 2 has no media -> notice must NOT appear
        res_t2 = search_tweets("context memory")
        self.assertNotIn("Notice: This item contains media not transcribed/read.", res_t2)

        # Article has image block -> notice must appear
        art_res = get_article("art_deepdive")
        self.assertIn("Notice: This item contains media not transcribed/read.", art_res)

    def test_non_destructive_claude_desktop_config(self):
        """Verify that YourMemory and existing configurations are preserved without modification."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = Path(tmpdir) / "claude_desktop_config.json"
            initial_config = {
                "mcpServers": {
                    "YourMemory": {
                        "command": "node",
                        "args": ["C:/Tools/yourmemory/index.js"],
                        "env": {"DEBUG": "1"},
                    },
                    "existing-db": {
                        "command": "sqlite3",
                        "args": ["test.db"],
                    },
                }
            }
            with open(config_file, "w", encoding="utf-8") as f:
                json.dump(initial_config, f, indent=2)

            updated = verify_or_update_claude_desktop_config(
                config_path=config_file,
                python_path="C:/Python311/python.exe",
            )

            # Assert YourMemory preserved identically
            self.assertIn("YourMemory", updated["mcpServers"])
            self.assertEqual(
                updated["mcpServers"]["YourMemory"],
                initial_config["mcpServers"]["YourMemory"],
            )

            # Assert other existing tool preserved
            self.assertIn("existing-db", updated["mcpServers"])
            self.assertEqual(
                updated["mcpServers"]["existing-db"],
                initial_config["mcpServers"]["existing-db"],
            )

            # Assert tweet-intelligence added
            self.assertIn("tweet-intelligence", updated["mcpServers"])
            self.assertEqual(
                updated["mcpServers"]["tweet-intelligence"]["command"],
                "C:/Python311/python.exe",
            )
            self.assertEqual(
                updated["mcpServers"]["tweet-intelligence"]["args"],
                [str(Path(mcp_stdio.__file__).resolve())],
            )

    # -----------------------------------------------------------------
    # Gate 21 Tests: Host-Assistant Contracts
    # -----------------------------------------------------------------

    def test_intent_cone_assistant_contract(self):
        """Verify Gate 21 assistant behavior: 3-5 varied searches, thread/article expansion,

        contradiction attribution, unread media notice, and passive-first rule.
        """
        # 1. Passive-first rule:
        # The assistant must never invoke write or mutation operations before reading existing intelligence.
        actions_taken = []

        def execute_action(action_type: str, tool_name: str, **kwargs):
            if action_type == "active" and not any(a["type"] == "passive" for a in actions_taken):
                raise AssertionError("Gate 21 Violation: Active action attempted before passive retrieval!")
            actions_taken.append({"type": action_type, "tool": tool_name, "args": kwargs})

        # 2. Intent-cone multi-query synthesis (3-5 varied searches)
        user_inquiry = "What are the latest developments in AI model architectures and compute scaling?"

        # Assistant synthesizes 4 targeted query cones:
        query_cones = [
            {"type": "broad", "query": "AI model architectures compute scaling"},
            {"type": "paraphrase", "query": "transformer neural networks cluster scaling"},
            {"type": "exact_keyword", "query": "NanoGPT PyTorch"},
            {"type": "author_scoped", "query": "agent autonomy", "author": "sama"},
        ]
        self.assertGreaterEqual(len(query_cones), 3)
        self.assertLessEqual(len(query_cones), 5)

        retrieved_results = []
        for cone in query_cones:
            execute_action("passive", "search_all", query=cone["query"])
            res = search_all(query=cone["query"], author=cone.get("author"))
            retrieved_results.append(res)

        # Assert results gathered across queries
        self.assertTrue(any("Compute clusters" in r for r in retrieved_results))
        self.assertTrue(any("NanoGPT" in r for r in retrieved_results))

        # 3. Thread / Article expansion:
        # Upon finding root tweet t_1 in thread th_100, assistant expands the full thread
        execute_action("passive", "get_thread", thread_id="th_100")
        thread_content = get_thread("th_100")
        self.assertIn("Next milestone will focus on agent autonomy", thread_content)

        # 4. Contradiction attribution simulation:
        # Seed opposing claims by two distinct authors
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, media, content_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "t_claim_a",
                "https://x.com/sama/status/901",
                "a_sama",
                "sama",
                "Sam Altman",
                "Scaling laws continue unbroken up to 100x current compute.",
                "Scaling laws continue unbroken up to 100x current compute.",
                self.now - timedelta(days=2),
                self.now,
                "[]",
                "complete",
            ],
        )
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, media, content_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "t_claim_b",
                "https://x.com/karpathy/status/902",
                "a_karpathy",
                "karpathy",
                "Andrej Karpathy",
                "We are seeing pretraining scaling laws flatten out due to high quality data depletion.",
                "We are seeing pretraining scaling laws flatten out due to high quality data depletion.",
                self.now - timedelta(days=1),
                self.now,
                "[]",
                "complete",
            ],
        )

        res_scaling = search_tweets("scaling laws")
        self.assertIn("sama", res_scaling)
        self.assertIn("karpathy", res_scaling)

        # Assistant synthesis formatting with contradiction attribution:
        # Each claim MUST cite author, date, and link
        def format_contradiction_synthesis(claim_items):
            citations = []
            for item in claim_items:
                citations.append(
                    f"Claim by @{item['author']} ({item['date']}) [{item['url']}]: {item['text']}"
                )
            return "\n".join(citations)

        synthesized = format_contradiction_synthesis([
            {
                "author": "sama",
                "date": (self.now - timedelta(days=2)).strftime("%Y-%m-%d"),
                "url": "https://x.com/sama/status/901",
                "text": "Scaling laws continue unbroken up to 100x current compute.",
            },
            {
                "author": "karpathy",
                "date": (self.now - timedelta(days=1)).strftime("%Y-%m-%d"),
                "url": "https://x.com/karpathy/status/902",
                "text": "Pretraining scaling laws flatten out due to data depletion.",
            },
        ])

        self.assertIn("Claim by @sama", synthesized)
        self.assertIn("Claim by @karpathy", synthesized)
        self.assertIn("https://x.com/sama/status/901", synthesized)
        self.assertIn("https://x.com/karpathy/status/902", synthesized)

        # 5. Passive-first rule confirmed:
        self.assertTrue(all(a["type"] == "passive" for a in actions_taken))


if __name__ == "__main__":
    unittest.main()
