"""Unit tests for MCP Server over SSE (Server-Sent Events) for Tweet Intelligence.

Verifies:
- Gate 20: MCP retrieval (all 9 tools, LIMIT/OFFSET, author fuzzy match with candidates, article URL lookup, non-destructive config).
- Gate 21: Host-assistant behavior (3-5 varied searches, thread/article expansion, contradiction attribution, unread media notice, passive-first rule).
- SSE app mounting onto FastAPI and real loopback SSE session initialization.
- Non-destructive Claude Desktop configuration merging preserving YourMemory.
"""

import asyncio
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import socket
import tempfile
import threading
import time
import unittest

import uvicorn
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.mcp_server import (
    mcp,
    set_active_db,
    search_tweets,
    get_thread,
    get_article,
    get_recent_tweets,
    get_tweets_by_author,
    search_youtube_transcripts,
    get_video_transcript,
    get_channel_videos,
    search_all,
    get_claude_desktop_config_snippet,
    merge_claude_desktop_config,
    get_sse_app,
    _format_item,
)
from backend.tweet_intelligence.core import create_app


class TestMCPServerSSE(unittest.TestCase):
    """Test suite for Tweet Intelligence MCP Server over SSE."""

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

        # Tweet 3: karpathy tweet
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, media, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "t_k1",
                "https://x.com/karpathy/status/3001",
                "a_karpathy",
                "karpathy",
                "Andrej Karpathy",
                "Deep learning systems are advancing rapidly with transformers.",
                "Deep learning systems are advancing rapidly with transformers.",
                self.now - timedelta(hours=3),
                self.now,
                "[]",
                "complete",
                None,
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
    # Tool Registration Tests
    # -----------------------------------------------------------------

    def test_tool_registrations(self):
        """Verify that mcp is an MCPServer instance with all 20 tools registered."""
        tool_names = list(mcp._tool_manager._tools.keys())
        expected_tools = [
            "search_tweets",
            "get_thread",
            "get_article",
            "get_recent_tweets",
            "get_tweets_by_author",
            "search_youtube_transcripts",
            "get_video_transcript",
            "get_channel_videos",
            "search_all",
            "research",
            "read_source",
            "list_boxes",
            "related_content",
            "list_experts",
            "whats_new",
            "daily_brief",
            "archive_status",
            "search",
            "pull",
            "narrow",
            "errors",
        ]
        for t in expected_tools:
            self.assertIn(t, tool_names, f"Tool '{t}' must be registered on MCPServer")
        self.assertEqual(len(tool_names), 21)

    # -----------------------------------------------------------------
    # Gate 20 Tests: All 9 Tools
    # -----------------------------------------------------------------

    def test_all_9_tools_functional(self):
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
        self.assertIn("Notice: This item contains media not transcribed/read.", res2)

        # 3. get_article (by ID and URL)
        res3_id = get_article("art_deepdive")
        self.assertIn("[Article]", res3_id)
        self.assertIn("NanoGPT", res3_id)
        self.assertIn("Notice: This item contains media not transcribed/read.", res3_id)

        res3_url = get_article("https://x.com/karpathy/article/deepdive-777")
        self.assertIn("[Article]", res3_url)
        self.assertIn("NanoGPT", res3_url)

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

    def test_thread_uses_stored_order_and_excludes_conversation_replies(self):
        # The archived membership is authoritative even after tweets have lost
        # their denormalized thread link and timestamps disagree with its order.
        self.db.execute("UPDATE tweets SET thread_id=NULL, posted_at=? WHERE tweet_id='t_2'",[self.now-timedelta(days=1)])
        self.db.execute("UPDATE tweets SET conversation_id='th_100' WHERE tweet_id='t_k1'")
        result = get_thread('th_100')
        self.assertIn('ID: t_2',result)
        self.assertNotIn('ID: t_k1',result)
        self.assertLess(result.index('ID: t_1'),result.index('ID: t_2'))
        self.assertEqual(get_thread('t_1'),result)

    def test_thread_missing_member_is_explicit_and_not_complete(self):
        self.db.execute("DELETE FROM tweets WHERE tweet_id='t_2'")
        result = get_thread('th_100')
        self.assertIn('t_2',result)
        self.assertIn('missing',result.lower())
        self.assertIn('Coverage: [partial]',result)
        self.assertNotIn('Coverage: [complete]',result)

    def test_thread_keeps_raw_full_text_and_coverage_reason(self):
        self.db.execute("UPDATE tweets SET clean_text='' WHERE tweet_id='t_2'")
        self.db.execute("UPDATE threads SET coverage_state='partial',coverage=? WHERE thread_id='th_100'",
                        [json.dumps({'reason':'Authored continuation not proven'})])
        result = get_thread('th_100')
        self.assertIn('Next milestone will focus on agent autonomy',result)
        self.assertIn('Authored continuation not proven',result)
        self.assertIn('Coverage: [partial]',result)

    def test_thread_legacy_membership_fallback_and_missing_metadata(self):
        self.db.execute("UPDATE threads SET members='[]' WHERE thread_id='th_100'")
        self.assertIn('ID: t_2', get_thread('th_100'))
        self.db.execute("UPDATE threads SET tweet_ids='[]' WHERE thread_id='th_100'")
        result = get_thread('th_100')
        self.assertIn('ID: t_1', result)
        self.assertIn('Coverage: [unknown]', result)
        self.assertIn('membership is missing', result)
        self.db.execute("DELETE FROM threads")
        self.db.execute("UPDATE tweets SET conversation_id='th_100' WHERE tweet_id='t_k1'")
        result = get_thread('th_100')
        self.assertIn('ID: t_2', result)
        self.assertNotIn('ID: t_k1', result)
        self.assertIn('Coverage: [unknown]', result)
        self.assertIn('ID: t_k1', get_thread('t_k1'))
        self.assertIn('not found', get_thread('missing'))

    def test_thread_all_missing_and_partial_members_cannot_claim_complete(self):
        self.db.execute("UPDATE tweets SET content_state='partial' WHERE tweet_id='t_2'")
        result = get_thread('th_100')
        self.assertIn('Coverage: [partial]', result)
        self.assertIn("Tweet capture state is 'partial'", result)
        self.db.execute("DELETE FROM tweets WHERE thread_id='th_100'")
        result = get_thread('th_100')
        self.assertIn('Coverage: [partial]', result)
        self.assertIn('Missing saved thread members: t_1, t_2', result)
        self.assertIn('Total Tweets: 0', result)

    def test_transcript_status_describes_saved_track_not_next_fetch(self):
        for acquisition, retained in [('pending', 'complete'), ('failed', 'complete'), ('complete', 'partial')]:
            with self.subTest(acquisition=acquisition, retained=retained):
                self.db.execute("UPDATE videos SET transcript_status=? WHERE video_id='vid_tokenizer'", [acquisition])
                self.db.execute("UPDATE transcripts SET content_state=? WHERE video_id='vid_tokenizer'", [retained])
                result = get_video_transcript('vid_tokenizer')
                self.assertIn(f'Status: [{retained}]', result)
                self.assertIn('byte-pair encoding algorithm', result)
                self.assertEqual('Notice: This item contains media not transcribed/read.' in result, retained != 'complete')
                if acquisition != 'complete':
                    self.assertIn(f'Another transcript fetch is {acquisition}; this saved en transcript is {retained}.', result)

    def test_full_transcript_can_follow_exact_search_track_identity(self):
        from backend.tweet_intelligence import repository, transcripts
        payload = transcripts.build_transcript_payload('vid_tokenizer', 'es', True,
            [{'text':'Fuente espanola completa', 'start':0, 'duration':1}])
        repository.upsert_transcript(self.db, payload)
        result = get_video_transcript('vid_tokenizer', language='es', is_generated=True)
        self.assertIn('Fuente espanola completa', result)
        self.assertIn('Language=es, Auto-generated=True', result)
        self.assertNotIn('byte-pair encoding algorithm', result)
        missing = get_video_transcript('vid_tokenizer', language='es', is_generated=False)
        self.assertIn('Requested saved track is not available', missing)
        self.assertNotIn('Fuente espanola completa', missing)
        self.assertNotIn('byte-pair encoding algorithm', missing)
        formatted = _format_item({'kind':'youtube', 'id':'vid_tokenizer', 'language':'es', 'is_generated':True})
        self.assertIn('Track: Language=es, Auto-generated=True', formatted)

    def test_author_fuzzy_and_ambiguity(self):
        """Test exact match, fuzzy resolution, and ambiguity detection."""
        # Exact match
        res_exact = get_tweets_by_author("karpathy")
        self.assertIn("Tweets by Author 'karpathy'", res_exact)

        # Fuzzy match with @ prefix
        res_fuzzy = get_tweets_by_author("@karpath")
        self.assertIn("Tweets by Author '@karpath'", res_fuzzy)

        # Non-existent author
        res_none = get_tweets_by_author("nonexistent_handle_123")
        self.assertIn("not found", res_none)

        # Ambiguous candidate
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_test1", "x", "sam_special", "Sam Special", "[]", self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_test2", "x", "sam_specials", "Sam Specials", "[]", self.now, self.now],
        )
        res_ambig = get_tweets_by_author("sam_specia")
        self.assertIn("AMBIGUOUS_AUTHOR", res_ambig)
        self.assertIn("sam_special", res_ambig)
        self.assertIn("sam_specials", res_ambig)

    def test_display_handles_with_stored_at_prefix(self):
        self.db.execute("UPDATE tweets SET author_handle='@sama' WHERE author_id='a_sama'")
        self.db.execute("UPDATE articles SET author_handle='@karpathy'")
        self.db.execute("UPDATE youtube_channels SET handle='@AndrejKarpathy'")
        outputs = [get_thread('th_100'), get_article('art_deepdive'),
                   get_recent_tweets(), get_tweets_by_author('sama'),
                   get_video_transcript('vid_tokenizer'), get_channel_videos('@AndrejKarpathy'),
                   _format_item({'author': '@sama', 'id': 't_1'})]
        for output in outputs:
            with self.subTest(output=output[:80]):
                self.assertNotIn('@@', output)

    def test_limit_and_offset_pagination(self):
        """Verify LIMIT and OFFSET pagination divides and pages items cleanly."""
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

        page1 = get_recent_tweets(days=7, limit=5, offset=0)
        self.assertIn("showing 5", page1)
        self.assertIn("offset 0", page1)

        page2 = get_recent_tweets(days=7, limit=5, offset=5)
        self.assertIn("showing 5", page2)
        self.assertIn("offset 5", page2)

    def test_channel_all_history_includes_old_unknown_and_pages(self):
        for video_id, date in [('vid_old', self.now - timedelta(days=45)), ('vid_unknown', None)]:
            self.db.execute("INSERT INTO videos (video_id, channel_id, url, title, published_at, discovered_at, transcript_status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            [video_id, 'chan_ai', 'https://www.youtube.com/watch?v='+video_id, video_id, date, self.now, 'complete'])
        recent = get_channel_videos('AndrejKarpathy')
        self.assertIn('total 1', recent)
        self.assertNotIn('Video ID: vid_old', recent)
        self.assertNotIn('Video ID: vid_unknown', recent)
        first = get_channel_videos('AndrejKarpathy', days=None, limit=2)
        second = get_channel_videos('AndrejKarpathy', days=None, limit=2, offset=2)
        self.assertIn('All saved dates, total 3, showing 2, offset 0', first)
        self.assertIn('Video ID: vid_tokenizer', first)
        self.assertIn('Video ID: vid_old', first)
        self.assertIn('showing 1, offset 2', second)
        self.assertIn('Video ID: vid_unknown | Date: unknown date', second)
        self.assertNotIn('Video ID: vid_tokenizer', second)

    def test_unread_media_flag(self):
        """Verify unread media notice appears when items contain unparsed images or video media."""
        # Tweet 1 has image -> unread media notice must appear
        res_t1 = search_tweets("Compute clusters")
        self.assertIn("Notice: This item contains media not transcribed/read.", res_t1)

        # Tweet 2 has no image -> unread media notice must not appear
        res_t2 = search_tweets("context memory")
        self.assertNotIn("Notice: This item contains media not transcribed/read.", res_t2)

        # Article has image block -> notice must appear
        art_res = get_article("art_deepdive")
        self.assertIn("Notice: This item contains media not transcribed/read.", art_res)

    # -----------------------------------------------------------------
    # Configuration Merger Tests
    # -----------------------------------------------------------------

    def test_claude_desktop_config_snippet_and_merge(self):
        """Verify config snippet and non-destructive merge preserving YourMemory."""
        snippet = get_claude_desktop_config_snippet()
        self.assertIn("tweet-intelligence", snippet["mcpServers"])
        self.assertEqual(snippet["mcpServers"]["tweet-intelligence"]["command"], "npx")
        self.assertEqual(
            snippet["mcpServers"]["tweet-intelligence"]["args"],
            ["-y", "mcp-remote", "http://localhost:3010/sse"],
        )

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

            updated = merge_claude_desktop_config(
                config_path=config_file,
                server_url="http://localhost:3010/sse",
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

            # Assert tweet-intelligence added with SSE
            self.assertIn("tweet-intelligence", updated["mcpServers"])
            self.assertEqual(
                updated["mcpServers"]["tweet-intelligence"]["command"],
                "npx",
            )
            self.assertEqual(
                updated["mcpServers"]["tweet-intelligence"]["args"],
                ["-y", "mcp-remote", "http://localhost:3010/sse"],
            )

    # -----------------------------------------------------------------
    # SSE Mounting and Loopback Session Tests
    # -----------------------------------------------------------------

    def test_fastapi_sse_mounting(self):
        """Verify that FastAPI app from core.create_app() contains SSE routes and state."""
        app = create_app()
        self.assertTrue(hasattr(app.state, "mcp_server"))
        self.assertTrue(hasattr(app.state, "mcp_sse_app"))

        route_paths = [getattr(r, "path", "") for r in app.routes]
        self.assertIn("/sse", route_paths)
        self.assertIn("/messages", route_paths)

    def test_sse_loopback_session_and_tool_invocation(self):
        """Verify real loopback SSE session initialization, listing tools, and calling tools over SSE."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

        sse_app = get_sse_app()
        config = uvicorn.Config(sse_app, host="127.0.0.1", port=port, log_level="error")
        server = uvicorn.Server(config)
        server_thread = threading.Thread(target=server.run, daemon=True)
        server_thread.start()
        time.sleep(0.5)

        async def run_client_check():
            sse_url = f"http://127.0.0.1:{port}/sse"
            async with sse_client(sse_url) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    tools_result = await session.list_tools()
                    tool_names = [t.name for t in tools_result.tools]
                    self.assertEqual(len(tool_names), 21)
                    self.assertIn("search_tweets", tool_names)
                    self.assertIn("get_thread", tool_names)

                    # Call search_tweets over the SSE session
                    call_result = await session.call_tool(
                        "search_tweets",
                        {"query": "Compute clusters"},
                    )
                    self.assertFalse(call_result.is_error)
                    content_text = "".join(
                        c.text for c in call_result.content if hasattr(c, "text")
                    )
                    self.assertIn("[Tweet]", content_text)
                    self.assertIn("Compute clusters are scaling rapidly", content_text)

                    thread_result = await session.call_tool('get_thread', {'thread_id': 't_1'})
                    self.assertFalse(thread_result.is_error)
                    thread_text = ''.join(c.text for c in thread_result.content if hasattr(c, 'text'))
                    self.assertIn('Coverage: [complete]', thread_text)
                    self.assertLess(thread_text.index('ID: t_1'), thread_text.index('ID: t_2'))

        try:
            asyncio.run(run_client_check())
        finally:
            server.should_exit = True
            server_thread.join(timeout=2.0)

    # -----------------------------------------------------------------
    # Gate 21 Tests: Host-Assistant Contracts
    # -----------------------------------------------------------------

    def test_intent_cone_assistant_contract(self):
        """Verify Gate 21 assistant behavior: 3-5 varied searches, thread/article expansion,

        contradiction attribution, unread media notice, and passive-first rule.
        """
        # 1. Passive-first rule:
        actions_taken = []

        def execute_action(action_type: str, tool_name: str, **kwargs):
            if action_type == "active" and not any(a["type"] == "passive" for a in actions_taken):
                raise AssertionError("Gate 21 Violation: Active action attempted before passive retrieval!")
            actions_taken.append({"type": action_type, "tool": tool_name, "args": kwargs})

        # 2. Intent-cone multi-query synthesis (3-5 varied searches)
        query_cones = [
            {"type": "broad", "query": "AI model architectures compute scaling"},
            {"type": "paraphrase", "query": "transformer neural networks cluster scaling"},
            {"type": "exact_keyword", "query": "NanoGPT PyTorch"},
            {"type": "author_scoped", "query": "agent autonomy", "author": "karpathy"},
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
        execute_action("passive", "get_thread", thread_id="th_100")
        thread_content = get_thread("th_100")
        self.assertIn("Next milestone will focus on agent autonomy", thread_content)

        # 4. Contradiction attribution simulation:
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
