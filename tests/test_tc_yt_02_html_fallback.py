"""Test suite for YouTube RSS 404 HTML Fallback (TC-YT-02) and Gate 08 / Gate 09 verification.
"""

from datetime import datetime, timezone
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import urllib.error

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.rss import sync_channel_feed, parse_channel_videos_html


class TestRSS404HTMLFallback(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test_rss_fallback.duckdb")
        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()

    def tearDown(self):
        self.db.close()
        self.temp_dir.cleanup()

    def test_sync_channel_feed_falls_back_to_html_on_rss_404(self):
        """When YouTube RSS returns HTTP 404, sync_channel_feed automatically invokes parse_channel_videos_html."""
        chan_id = "UCSHZKyawb77ixDdsGog4iWA"
        repository.upsert_channel(
            self.db,
            {
                "channel_id": chan_id,
                "handle": "@lexfridman",
                "name": "Lex Fridman",
                "rss_url": f"https://www.youtube.com/feeds/videos.xml?channel_id={chan_id}",
                "enabled": True,
            },
        )

        mock_html_result = {
            "entries": [
                {
                    "video_id": "vid_fallback_01",
                    "url": "https://www.youtube.com/watch?v=vid_fallback_01",
                    "title": "Fallback Video 1",
                    "published_at": datetime.now(timezone.utc),
                },
                {
                    "video_id": "vid_fallback_02",
                    "url": "https://www.youtube.com/watch?v=vid_fallback_02",
                    "title": "Fallback Video 2",
                    "published_at": datetime.now(timezone.utc),
                },
            ],
            "gap_detected": False,
        }

        # Mock urllib.request.urlopen to raise HTTPError 404
        with patch("backend.tweet_intelligence.rss.urllib.request.urlopen") as mock_url, patch("backend.tweet_intelligence.rss.video_publication_date", return_value=datetime.now(timezone.utc)):
            mock_url.side_effect = urllib.error.HTTPError(
                url="https://youtube.com/feeds/videos.xml",
                code=404,
                msg="Not Found",
                hdrs={},
                fp=None,
            )
            with patch("backend.tweet_intelligence.rss.parse_channel_videos_html", return_value=mock_html_result) as mock_html_parse:
                res = sync_channel_feed(self.db, chan_id)

                # Verify parse_channel_videos_html was called
                self.assertEqual(mock_html_parse.call_count, 3)
                self.assertEqual({call.kwargs['surface'] for call in mock_html_parse.call_args_list}, {'videos','shorts','streams'})
                self.assertEqual(res["videos_found"], 2)

        # Verify videos committed to DuckDB with transcript_status='pending'
        v1 = repository.get_video(self.db, "vid_fallback_01")
        v2 = repository.get_video(self.db, "vid_fallback_02")
        self.assertIsNotNone(v1)
        self.assertIsNotNone(v2)
        self.assertEqual(v1["transcript_status"], "pending")
        self.assertEqual(v2["transcript_status"], "pending")

    @unittest.skipUnless(os.environ.get('TI_LIVE_TESTS') == '1', 'Live upstream probe requires TI_LIVE_TESTS=1; no network in local regression suite')
    def test_real_world_parse_channel_videos_html_extraction(self):
        """Live test: parse_channel_videos_html against live YouTube channel page extracts video IDs."""
        chan = {
            "channel_id": "UCSHZKyawb77ixDdsGog4iWA",
            "handle": "@lexfridman",
        }
        res = parse_channel_videos_html(chan)
        entries = res.get("entries", [])
        self.assertGreater(len(entries), 0, "HTML fallback should find videos on live channel page")
        for e in entries:
            self.assertEqual(len(e["video_id"]), 11, f"Video ID '{e['video_id']}' must be 11 chars")
            self.assertTrue(e["url"].startswith("https://www.youtube.com/watch?v="))


if __name__ == "__main__":
    unittest.main()
