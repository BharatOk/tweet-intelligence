"""Tweet Intelligence - Vector 5: FastMCP SSE & Search Retrieval Stress.

Tests:
1. Rapid intent-cone queries across all 9 tools:
   - search_all, search_tweets, search_youtube_transcripts, get_thread, get_article,
     get_recent_tweets, get_tweets_by_author, get_video_transcript, get_channel_videos
2. Author fuzzy matching with ambiguous candidates:
   - Disambiguation when multiple candidates match (e.g. @Bharat with @OverTimeBharat, @BharatX)
3. Recency scoring boost (90-day decay curve) and 0.7 semantic / 0.3 keyword fusion.
4. Claude Desktop config merge preserving YourMemory on port 3000.
"""

from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.search import search_content, resolve_author_filter
from backend.tweet_intelligence.mcp_server import (
    set_active_db,
    search_all,
    search_tweets,
    search_youtube_transcripts,
    get_thread,
    get_article,
    get_recent_tweets,
    get_tweets_by_author,
    get_video_transcript,
    get_channel_videos,
    merge_claude_desktop_config,
)


class TestStressMcpSseAndRetrieval(unittest.TestCase):
    """Vector 5 FastMCP SSE & Search Retrieval Stress Test Suite."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="stress_mcp_")
        self.db_path = Path(self.temp_dir) / "mcp_stress.duckdb"
        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()
        set_active_db(self.db)
        self.now = datetime.now(timezone.utc)
        self._seed_data()

    def tearDown(self):
        set_active_db(None)
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _seed_data(self):
        """Seed rich test data across tweets, articles, channels, and videos."""
        # 1. Ambiguous authors
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_otb", "x", "OverTimeBharat", "Bharat GTM", json.dumps(["@Bharat"]), self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_bx", "x", "BharatX", "Bharat Fintech", json.dumps(["@Bharat"]), self.now, self.now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_yt_1", "youtube", "TechInsights", "Tech Insights", "[]", self.now, self.now],
        )

        # 2. Tweets for recency scoring & search
        # Recent tweet
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "tw_recent",
                "https://x.com/OverTimeBharat/status/tw_recent",
                "auth_otb",
                "OverTimeBharat",
                "Bharat GTM",
                "Autonomous agentic intelligence architecture is scaling rapidly.",
                "Autonomous agentic intelligence architecture is scaling rapidly.",
                self.now - timedelta(days=2),
                self.now,
                "complete",
                "th_root_1",
            ],
        )

        # Old tweet with identical subject (120 days old)
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "tw_old",
                "https://x.com/OverTimeBharat/status/tw_old",
                "auth_otb",
                "OverTimeBharat",
                "Bharat GTM",
                "Autonomous agentic intelligence architecture is beginning to emerge.",
                "Autonomous agentic intelligence architecture is beginning to emerge.",
                self.now - timedelta(days=120),
                self.now - timedelta(days=120),
                "complete",
                None,
            ],
        )

        # Thread tweets
        self.db.execute(
            """
            INSERT INTO threads (thread_id, root_tweet_id, tweet_ids, members, coverage_state, coverage, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ["th_root_1", "tw_recent", json.dumps(["tw_recent", "tw_child_1"]), "[]", "complete", "{}", self.now],
        )
        self.db.execute(
            """
            INSERT INTO tweets (tweet_id, url, author_id, author_handle, author_name,
                                raw_text, clean_text, posted_at, collected_at, content_state, thread_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "tw_child_1",
                "https://x.com/OverTimeBharat/status/tw_child_1",
                "auth_otb",
                "OverTimeBharat",
                "Bharat GTM",
                "Second part of the autonomous intelligence thread with actionable insights.",
                "Second part of the autonomous intelligence thread with actionable insights.",
                self.now - timedelta(days=2),
                self.now,
                "complete",
                "th_root_1",
            ],
        )

        # 3. Article
        self.db.execute(
            """
            INSERT INTO articles (article_id, url, author_id, title, author_handle, author_name,
                                  raw_text, text, content_state, published_at, collected_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "art_deep_dive",
                "https://x.com/OverTimeBharat/article/112233",
                "auth_otb",
                "Deep Dive into Autonomous Agent Systems",
                "OverTimeBharat",
                "Bharat GTM",
                "Complete guide on building local loopback MCP agents.",
                "Complete guide on building local loopback MCP agents.",
                "complete",
                self.now - timedelta(days=5),
                self.now,
            ],
        )

        # 4. YouTube Channel, Video, and Transcript
        self.db.execute(
            """
            INSERT INTO youtube_channels (channel_id, author_id, handle, name, rss_url, enabled, preferred_languages, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "UC_tech_1",
                "auth_yt_1",
                "TechInsights",
                "Tech Insights",
                "https://youtube.com/feeds/videos.xml?channel_id=UC_tech_1",
                True,
                json.dumps(["en"]),
                "idle",
            ],
        )

        self.db.execute(
            """
            INSERT INTO videos (video_id, channel_id, url, title, description, duration_ms, published_at, discovered_at, transcript_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                "vid_mcp_1",
                "UC_tech_1",
                "https://www.youtube.com/watch?v=vid_mcp_1",
                "AI Architecture Breakdown",
                "Complete guide to autonomous intelligence architecture.",
                360000,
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
                "vid_mcp_1",
                "en",
                False,
                "mock_sha256_hash",
                "In this video we explore autonomous agents and local embedding vectors.",
                json.dumps([{"start_ms": 0, "end_ms": 5000, "text": "In this video we explore autonomous agents."}]),
                json.dumps([]),
                self.now,
                "complete",
            ],
        )

    # ------------------------------------------------------------------
    # 1. Rapid Intent-Cone Queries Across All 9 Tools
    # ------------------------------------------------------------------

    def test_rapid_intent_cone_queries_all_9_tools(self):
        """Execute rapid intent-cone queries covering all 9 FastMCP tools."""
        cone_queries = [
            "autonomous agents",
            "agentic intelligence",
            "local embedding vectors",
            "loopback MCP",
            "autonomous architecture",
        ]

        # 1. search_all
        for q in cone_queries:
            res = search_all(query=q, limit=5)
            self.assertIsInstance(res, str)
            self.assertNotIn("Error executing search_all", res)

        # 2. search_tweets
        for q in cone_queries:
            res = search_tweets(query=q, limit=5)
            self.assertIsInstance(res, str)
            self.assertNotIn("Error executing search_tweets", res)

        # 3. search_youtube_transcripts
        for q in cone_queries:
            res = search_youtube_transcripts(query=q, limit=5)
            self.assertIsInstance(res, str)
            self.assertNotIn("Error executing search_youtube_transcripts", res)

        # 4. get_thread
        res_thread = get_thread(thread_id="th_root_1")
        self.assertIn("Thread: th_root_1", res_thread)
        self.assertIn("tw_recent", res_thread)
        self.assertIn("tw_child_1", res_thread)

        # 5. get_article
        res_art = get_article(article_id_or_url="art_deep_dive")
        self.assertIn("[Article]", res_art)
        self.assertIn("Deep Dive into Autonomous Agent Systems", res_art)

        # 6. get_recent_tweets
        res_recent = get_recent_tweets(limit=5)
        self.assertIn("[Tweet]", res_recent)
        self.assertIn("OverTimeBharat", res_recent)

        # 7. get_tweets_by_author
        res_auth_tweets = get_tweets_by_author(author="@OverTimeBharat", limit=5)
        self.assertIn("[Tweet]", res_auth_tweets)

        # 8. get_video_transcript
        res_vid_tr = get_video_transcript(video_id="vid_mcp_1")
        self.assertIn("[YouTube]", res_vid_tr)
        self.assertIn("AI Architecture Breakdown", res_vid_tr)
        self.assertIn("autonomous agents and local embedding vectors", res_vid_tr)

        # 9. get_channel_videos
        res_chan_vids = get_channel_videos(channel="UC_tech_1", days=30)
        self.assertIn("AI Architecture Breakdown", res_chan_vids)

    # ------------------------------------------------------------------
    # 2. Author Fuzzy Matching with Ambiguous Candidates
    # ------------------------------------------------------------------

    def test_author_fuzzy_matching_disambiguation(self):
        """Verify author fuzzy matching surfaces candidate disambiguation when ambiguous."""
        # Searching @Bharat should match both @OverTimeBharat and @BharatX
        res_ambiguous = search_content(
            self.db,
            query="intelligence",
            author="@Bharat",
        )
        self.assertTrue(res_ambiguous.get("ambiguous"), "Query for '@Bharat' must return ambiguous=True")
        candidates = res_ambiguous.get("candidates", [])
        self.assertGreaterEqual(len(candidates), 2)
        self.assertTrue(any("OverTimeBharat" in c for c in candidates))
        self.assertTrue(any("BharatX" in c for c in candidates))

        # Disambiguating with exact handle returns single resolved author
        res_exact = search_content(
            self.db,
            query="intelligence",
            author="@OverTimeBharat",
        )
        self.assertFalse(res_exact.get("ambiguous", False))
        self.assertGreaterEqual(len(res_exact.get("items", [])), 1)

    # ------------------------------------------------------------------
    # 3. Recency Scoring Boost (90-Day Decay) & 0.7/0.3 Fusion
    # ------------------------------------------------------------------

    def test_recency_scoring_boost_90_day_decay(self):
        """Verify recent tweet receives higher score than 120-day-old tweet with identical keywords."""
        res = search_content(
            self.db,
            query="Autonomous agentic intelligence architecture",
            limit=10,
        )
        items = res.get("items", [])
        self.assertGreaterEqual(len(items), 2)

        # Recent tweet (2 days old) should rank above old tweet (120 days old)
        item_ids = [it.get("canonical_id") for it in items]
        self.assertIn("tw_recent", item_ids)
        self.assertIn("tw_old", item_ids)

        recent_idx = item_ids.index("tw_recent")
        old_idx = item_ids.index("tw_old")
        self.assertLess(recent_idx, old_idx, "Recent tweet should rank higher than old tweet due to 90-day recency decay")

        # Verify rank components fusion
        recent_item = items[recent_idx]
        rank_comp = recent_item.get("rank_components", {})
        self.assertIn("final_score", rank_comp)
        self.assertGreater(rank_comp["final_score"], 0.0)

    # ------------------------------------------------------------------
    # 4. Claude Desktop Config Merge Preserving YourMemory
    # ------------------------------------------------------------------

    def test_claude_desktop_config_merge_preserves_yourmemory(self):
        """Verify merge_claude_desktop_config preserves YourMemory on port 3000 non-destructively."""
        config_path = Path(self.temp_dir) / "claude_desktop_config.json"

        # Seed initial config containing YourMemory on port 3000
        initial_config = {
            "mcpServers": {
                "YourMemory": {
                    "command": "node",
                    "args": ["C:\\Users\\mohit\\yourmemory\\dist\\index.js"],
                    "env": {
                        "PORT": "3000",
                        "MEMORY_STORE": "local",
                    },
                }
            }
        }
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(initial_config, f, indent=2)

        # Execute merge
        merged = merge_claude_desktop_config(
            config_path=config_path,
            server_url="http://localhost:3010/sse",
        )

        # Verify YourMemory is 100% intact
        self.assertIn("mcpServers", merged)
        self.assertIn("YourMemory", merged["mcpServers"])
        ym = merged["mcpServers"]["YourMemory"]
        self.assertEqual(ym["command"], "node")
        self.assertEqual(ym["env"]["PORT"], "3000")

        # Verify tweet-intelligence server is registered
        self.assertIn("tweet-intelligence", merged["mcpServers"])
        ti = merged["mcpServers"]["tweet-intelligence"]
        self.assertEqual(ti["command"], "npx")
        self.assertIn("mcp-remote", ti["args"])
        self.assertIn("http://localhost:3010/sse", ti["args"])

        # Verify persisted file matches
        with open(config_path, "r", encoding="utf-8") as f:
            persisted = json.load(f)
        self.assertEqual(persisted["mcpServers"]["YourMemory"]["env"]["PORT"], "3000")
        self.assertIn("tweet-intelligence", persisted["mcpServers"])


if __name__ == "__main__":
    unittest.main()
