import unittest
from unittest.mock import patch
from backend.tweet_intelligence import mcp_server

class ModelFailureReporting(unittest.TestCase):
    def test_empty_keyword_result_still_discloses_semantic_outage(self):
        for name in ("search_tweets", "search_youtube_transcripts", "search_all"):
            with self.subTest(tool=name), patch.object(mcp_server, "get_db", return_value=object()), patch.object(mcp_server, "search_content", return_value={"items": [], "total": 0, "degraded": True}):
                text = getattr(mcp_server, name)("nonexistent")
                self.assertIn("DEGRADED MODE", text)
                self.assertIn("No ", text)
