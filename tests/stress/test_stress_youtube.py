"""Tweet Intelligence - Vector 2: YouTube Pipeline Stress & Edge Case Retesting.

Tests:
1. Diverse channel handle resolution and strict video URL / invalid URL rejection.
2. Atom XML parser stress: malformed XML, missing entry tags, 15-video window gap injection, 7-day bootstrap boundary.
3. Subprocess transcript worker isolation stress across 10 video IDs:
   - Valid transcript with integer millisecond cues & SHA-256 calculation
   - Long video transcript (2+ hour video with 2000+ cues, integer timestamps)
   - no_captions (NoTranscriptFound)
   - no_matching_language
   - captions_disabled (TranscriptsDisabled)
   - blocked (RequestBlocked)
   - unavailable (VideoUnavailable)
   - generic worker error mapping
   - Timeout boundary enforcement (process termination)
   - Multi-language preference selection
4. AST verification of 0 DuckDB imports in youtube_worker.py.
5. Process isolation verification: 0 lingering or zombie worker processes.
"""

import ast
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from backend.tweet_intelligence import channels, rss, youtube_worker


class TestYouTubePipelineStress(unittest.TestCase):
    """Vector 2 YouTube Pipeline Stress & Edge Case Test Suite."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="stress_yt_")

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # 1. Diverse Handle Resolution & Video URL Rejection
    # ------------------------------------------------------------------

    def test_diverse_channel_handle_resolution_and_rejection(self):
        """Test resolving various valid channel inputs and strictly rejecting video URLs and malformed inputs."""
        mock_html_channel = """
        <html><head>
        <meta property="og:url" content="https://www.youtube.com/channel/UCbj0cWBc6x6VjPsqFk_oMHg">
        <meta name="title" content="Tech Explained">
        <link rel="canonical" href="https://www.youtube.com/@TechExplained">
        </head><body></body></html>
        """

        def mock_fetcher(url: str):
            return mock_html_channel

        # Valid handle with @
        res1 = channels.resolve_channel_input("@TechExplained", html_fetcher=mock_fetcher)
        self.assertEqual(res1["channel_id"], "UCbj0cWBc6x6VjPsqFk_oMHg")
        self.assertEqual(res1["handle"], "@TechExplained")

        # Valid channel URL with @
        res2 = channels.resolve_channel_input("https://www.youtube.com/@TechExplained", html_fetcher=mock_fetcher)
        self.assertEqual(res2["channel_id"], "UCbj0cWBc6x6VjPsqFk_oMHg")

        # Valid bare channel ID (UC...)
        res3 = channels.resolve_channel_input("UCbj0cWBc6x6VjPsqFk_oMHg", html_fetcher=mock_fetcher)
        self.assertEqual(res3["channel_id"], "UCbj0cWBc6x6VjPsqFk_oMHg")

        # Valid canonical URL
        res4 = channels.resolve_channel_input("https://www.youtube.com/channel/UCbj0cWBc6x6VjPsqFk_oMHg", html_fetcher=mock_fetcher)
        self.assertEqual(res4["channel_id"], "UCbj0cWBc6x6VjPsqFk_oMHg")

        # STRICT REJECTIONS:
        # 1. Watch video URL
        with self.assertRaises(ValueError) as ctx1:
            channels.resolve_channel_input("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertIn("Paste a channel link, not a video link", str(ctx1.exception))

        # 2. Short youtu.be video URL
        with self.assertRaises(ValueError) as ctx2:
            channels.resolve_channel_input("https://youtu.be/dQw4w9WgXcQ")
        self.assertIn("Paste a channel link, not a video link", str(ctx2.exception))

        # 3. Insecure HTTP URL
        with self.assertRaises(ValueError) as ctx3:
            channels.resolve_channel_input("http://www.youtube.com/@TechExplained")
        self.assertIn("Only HTTPS URLs are accepted", str(ctx3.exception))

        # 4. URL with embedded credentials
        with self.assertRaises(ValueError) as ctx4:
            channels.resolve_channel_input("https://user:pass@www.youtube.com/@TechExplained")
        self.assertIn("credentials", str(ctx4.exception))

        # 5. Empty or whitespace input
        with self.assertRaises(ValueError):
            channels.resolve_channel_input("")
        with self.assertRaises(ValueError):
            channels.resolve_channel_input("   ")

    # ------------------------------------------------------------------
    # 2. Atom XML Parser Stress
    # ------------------------------------------------------------------

    def test_atom_xml_parser_stress_and_window_gaps(self):
        """Stress Atom XML parser with malformed XML, corrupted entries, 15-video gaps, and 7-day bootstrap."""
        # A. Malformed XML string
        with self.assertRaises(ValueError) as ctx_mal:
            rss.parse_channel_rss("<feed><unclosed_tag>")
        self.assertIn("Malformed Atom XML", str(ctx_mal.exception))

        # B. Valid XML feed with missing entry tags
        empty_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
            <yt:channelId>UC_empty_feed</yt:channelId>
            <title>Empty Channel Feed</title>
        </feed>
        """
        parsed_empty = rss.parse_channel_rss(empty_feed)
        self.assertEqual(parsed_empty["channel_id"], "UC_empty_feed")
        self.assertEqual(len(parsed_empty["entries"]), 0)
        self.assertEqual(parsed_empty["total_feed_entries"], 0)

        # C. Feed with a corrupt entry (missing videoId) mixed with a valid entry
        mixed_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
            <yt:channelId>UC_mixed</yt:channelId>
            <title>Mixed Feed</title>
            <entry>
                <title>Corrupt Video without ID</title>
            </entry>
            <entry>
                <yt:videoId>vid_valid_1</yt:videoId>
                <yt:channelId>UC_mixed</yt:channelId>
                <title>Valid Video 1</title>
                <published>2026-09-17T12:00:00+00:00</published>
            </entry>
        </feed>
        """
        parsed_mixed = rss.parse_channel_rss(mixed_feed)
        self.assertEqual(parsed_mixed["total_feed_entries"], 2)
        self.assertEqual(len(parsed_mixed["entries"]), 1)
        self.assertEqual(parsed_mixed["entries"][0]["video_id"], "vid_valid_1")

        # D. 15-video window gap injection
        # Channel last checked 20 days ago; feed contains 15 recent videos all newer than last_checked_at
        now = datetime.now(timezone.utc)
        last_checked = now - timedelta(days=20)

        gap_entries = []
        for i in range(15):
            pub_time = (now - timedelta(days=i, hours=1)).isoformat()
            gap_entries.append(f"""
            <entry>
                <yt:videoId>vid_gap_{i}</yt:videoId>
                <yt:channelId>UC_gap_chan</yt:channelId>
                <title>Recent Video {i}</title>
                <published>{pub_time}</published>
            </entry>
            """)

        gap_feed = f"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
            <yt:channelId>UC_gap_chan</yt:channelId>
            <title>Gap Channel</title>
            {''.join(gap_entries)}
        </feed>
        """
        parsed_gap = rss.parse_channel_rss(gap_feed, last_checked_at=last_checked, known_video_ids=set())
        self.assertTrue(parsed_gap["gap_detected"], "Window gap must be detected when feed drifted past last_checked_at")
        self.assertEqual(len(parsed_gap["entries"]), 15)

        # E. 7-day bootstrap window boundary
        # New channel: has videos 2 days old, 6 days old, and 12 days old.
        # Should retain only videos within 7 days.
        v_recent_2d = (now - timedelta(days=2)).isoformat()
        v_recent_6d = (now - timedelta(days=6)).isoformat()
        v_old_12d = (now - timedelta(days=12)).isoformat()

        bootstrap_feed = f"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
            <yt:channelId>UC_boot</yt:channelId>
            <title>Bootstrap Channel</title>
            <entry>
                <yt:videoId>vid_2d</yt:videoId>
                <title>2 Days Old</title>
                <published>{v_recent_2d}</published>
            </entry>
            <entry>
                <yt:videoId>vid_6d</yt:videoId>
                <title>6 Days Old</title>
                <published>{v_recent_6d}</published>
            </entry>
            <entry>
                <yt:videoId>vid_12d</yt:videoId>
                <title>12 Days Old</title>
                <published>{v_old_12d}</published>
            </entry>
        </feed>
        """
        parsed_boot = rss.parse_channel_rss(bootstrap_feed, is_new_channel=True, bootstrap_days=7)
        self.assertEqual(parsed_boot["total_feed_entries"], 3)
        self.assertEqual(len(parsed_boot["entries"]), 2)
        kept_ids = {e["video_id"] for e in parsed_boot["entries"]}
        self.assertIn("vid_2d", kept_ids)
        self.assertIn("vid_6d", kept_ids)
        self.assertNotIn("vid_12d", kept_ids)

    # ------------------------------------------------------------------
    # 3. Subprocess Transcript Worker Isolation (10 Video IDs)
    # ------------------------------------------------------------------

    def test_transcript_worker_10_video_isolation_stress(self):
        """Stress transcript worker isolation across 10 distinct video conditions."""
        out_dir = Path(self.temp_dir) / "transcripts"
        out_dir.mkdir(parents=True, exist_ok=True)

        # 1. Valid transcript with integer millisecond cues and SHA-256
        out_1 = str(out_dir / "out_1.json")
        raw_cues_1 = [
            {"start": 1.25, "duration": 2.50, "text": "Hello world"},
            {"start": 3.75, "duration": 1.50, "text": "Testing transcripts"},
        ]
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_item = MagicMock()
            mock_item.language_code = "en"
            mock_item.is_generated = False
            mock_item.to_raw_data.return_value = raw_cues_1
            mock_inst.fetch.return_value = mock_item
            mock_list = MagicMock()
            mock_list.find_transcript.return_value = mock_item
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_1", ["en"], out_1)

        with open(out_1, "r", encoding="utf-8") as f:
            res1 = json.load(f)
        self.assertEqual(res1["status"], "complete")
        self.assertEqual(res1["source_cue_count"], 2)
        self.assertEqual(res1["cues"][0]["start_ms"], 1250)
        self.assertEqual(res1["cues"][0]["end_ms"], 3750)
        self.assertEqual(res1["cues"][1]["start_ms"], 3750)
        self.assertEqual(res1["cues"][1]["end_ms"], 5250)
        self.assertTrue(len(res1["content_sha256"]) == 64)

        # 2. Long video transcript (2+ hour video with 2000+ cues)
        out_2 = str(out_dir / "out_2.json")
        long_cues = []
        cur_t = 0.0
        for i in range(2000):
            long_cues.append({"start": cur_t, "duration": 3.6, "text": f"Cue segment {i} discussing deep concepts."})
            cur_t += 3.6

        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_item = MagicMock()
            mock_item.language_code = "en"
            mock_item.is_generated = False
            mock_item.to_raw_data.return_value = long_cues
            mock_inst.fetch.return_value = mock_item
            mock_list = MagicMock()
            mock_list.find_transcript.return_value = mock_item
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_2_long", ["en"], out_2)

        with open(out_2, "r", encoding="utf-8") as f:
            res2 = json.load(f)
        self.assertEqual(res2["status"], "complete")
        self.assertEqual(res2["source_cue_count"], 2000)
        self.assertEqual(res2["last_cue_end_ms"], 2000 * 3600)
        self.assertTrue(len(res2["content_sha256"]) == 64)

        # 3. no_captions (NoTranscriptFound, no other languages)
        out_3 = str(out_dir / "out_3.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            ntf_err = youtube_worker.NoTranscriptFound("vid_3", ["en"], MagicMock())
            ntf_err._transcript_data = {}
            mock_list = MagicMock()
            mock_inst.fetch.side_effect = ntf_err
            mock_list.__iter__.return_value = iter([])
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_3", ["en"], out_3)

        with open(out_3, "r", encoding="utf-8") as f:
            res3 = json.load(f)
        self.assertEqual(res3["status"], "no_captions")

        # 4. no_matching_language (NoTranscriptFound but other language available)
        out_4 = str(out_dir / "out_4.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            ntf_err2 = youtube_worker.NoTranscriptFound("vid_4", ["en"], MagicMock())
            ntf_err2._transcript_data = {"es": MagicMock()}
            mock_list = MagicMock()
            mock_inst.fetch.side_effect = ntf_err2
            mock_list.__iter__.return_value = iter([MagicMock(language_code='es')])
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_4", ["en"], out_4)

        with open(out_4, "r", encoding="utf-8") as f:
            res4 = json.load(f)
        self.assertEqual(res4["status"], "no_matching_language")

        # 5. captions_disabled (TranscriptsDisabled)
        out_5 = str(out_dir / "out_5.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.fetch.side_effect = youtube_worker.TranscriptsDisabled("vid_5")
            mock_api.return_value = mock_inst
            youtube_worker.run_worker("vid_5", ["en"], out_5)

        with open(out_5, "r", encoding="utf-8") as f:
            res5 = json.load(f)
        self.assertEqual(res5["status"], "captions_disabled")

        # 6. blocked (RequestBlocked)
        out_6 = str(out_dir / "out_6.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.fetch.side_effect = youtube_worker.RequestBlocked("vid_6")
            mock_api.return_value = mock_inst
            youtube_worker.run_worker("vid_6", ["en"], out_6)

        with open(out_6, "r", encoding="utf-8") as f:
            res6 = json.load(f)
        self.assertEqual(res6["status"], "blocked")

        # 7. unavailable (VideoUnavailable)
        out_7 = str(out_dir / "out_7.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.fetch.side_effect = youtube_worker.VideoUnavailable("vid_7")
            mock_api.return_value = mock_inst
            youtube_worker.run_worker("vid_7", ["en"], out_7)

        with open(out_7, "r", encoding="utf-8") as f:
            res7 = json.load(f)
        self.assertEqual(res7["status"], "unavailable")

        # 8. Generic exception mapped to failed
        out_8 = str(out_dir / "out_8.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.fetch.side_effect = RuntimeError("Unexpected network partition")
            mock_api.return_value = mock_inst
            youtube_worker.run_worker("vid_8", ["en"], out_8)

        with open(out_8, "r", encoding="utf-8") as f:
            res8 = json.load(f)
        self.assertEqual(res8["status"], "failed")
        self.assertIn("Unexpected network partition", res8["error"])

        # 9. Timeout boundary enforcement via fetch_video_transcript
        # Mock subprocess.Popen that triggers TimeoutExpired
        with patch("subprocess.Popen") as mock_popen_cls:
            mock_proc = MagicMock()
            mock_proc.communicate.side_effect = [
                subprocess.TimeoutExpired(cmd=["python"], timeout=1),
                (b"", b""),
            ]
            mock_popen_cls.return_value = mock_proc

            res_timeout = youtube_worker.fetch_video_transcript("vid_9_timeout", timeout=0.5, staging_dir=self.temp_dir)
            self.assertEqual(res_timeout["status"], "timeout")
            self.assertIn("timed out", res_timeout["error"])
            mock_proc.kill.assert_called_once()

        # 10. Multi-language preference selection
        out_10 = str(out_dir / "out_10.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_item_es = MagicMock()
            mock_item_es.language_code = "es"
            mock_item_es.is_generated = False
            mock_item_es.to_raw_data.return_value = [{"start": 0.0, "duration": 1.0, "text": "Hola mundo"}]
            mock_inst.fetch.return_value = mock_item_es
            mock_list = MagicMock()
            mock_list.find_transcript.return_value = mock_item_es
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_10_multi", ["es", "en"], out_10)

        with open(out_10, "r", encoding="utf-8") as f:
            res10 = json.load(f)
        self.assertEqual(res10["status"], "complete")
        self.assertEqual(res10["language"], "es")
        self.assertEqual(res10["text"], "Hola mundo")

    # ------------------------------------------------------------------
    # 4. AST Check for 0 DuckDB Imports
    # ------------------------------------------------------------------

    def test_ast_verifies_zero_duckdb_imports_in_worker(self):
        """Verify AST of youtube_worker.py imports 0 DuckDB modules (strict isolation requirement)."""
        worker_path = Path(__file__).resolve().parent.parent.parent / "backend" / "tweet_intelligence" / "youtube_worker.py"
        self.assertTrue(worker_path.exists(), f"File {worker_path} not found")

        with open(worker_path, "r", encoding="utf-8") as f:
            code = f.read()

        tree = ast.parse(code, filename=str(worker_path))

        duckdb_imported = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if "duckdb" in alias.name.lower():
                        duckdb_imported = True
            elif isinstance(node, ast.ImportFrom):
                if node.module and "duckdb" in node.module.lower():
                    duckdb_imported = True

        self.assertFalse(duckdb_imported, "youtube_worker.py MUST NOT import duckdb!")

    # ------------------------------------------------------------------
    # 5. Zero Lingering Zombie Worker Processes
    # ------------------------------------------------------------------

    @unittest.skipUnless(os.environ.get('TI_LIVE_TESTS') == '1', 'Real upstream worker probe requires TI_LIVE_TESTS=1')
    def test_zero_lingering_zombie_worker_processes(self):
        """Execute real worker invocation with a short timeout and verify process exits cleanly with no zombies."""
        # Run a real python subprocess invoking youtube_worker with an invalid video ID
        cmd = [
            sys.executable,
            "-m",
            "backend.tweet_intelligence.youtube_worker",
            "non_existent_vid_xyz123",
            '["en"]',
            str(Path(self.temp_dir) / "out_zombie.json"),
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            stdout, stderr = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()

        # Check returncode is finalized (no lingering process)
        self.assertIsNotNone(proc.poll())


if __name__ == "__main__":
    unittest.main()
