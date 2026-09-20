"""Test suite for Subprocess Error Isolation (TC-YT-04) and Gate 08 / Gate 09 verification.
"""

import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from tweet_intelligence import youtube_worker
from tweet_intelligence.db_owner import DatabaseOwner
from tweet_intelligence import repository
from tweet_intelligence.core import run_youtube_pipeline


class TestSubprocessErrorIsolation(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_no_captions_error_handling(self):
        """Worker maps NoTranscriptFound to status='no_captions'."""
        out_file = str(Path(self.temp_dir.name) / "no_captions.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            ntf = youtube_worker.NoTranscriptFound("vid_nc", ["en"], MagicMock())
            ntf._transcript_data = {}
            mock_list = MagicMock()
            mock_list.find_transcript.side_effect = ntf
            mock_inst.list.return_value = mock_list
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_nc", ["en"], out_file)

        with open(out_file, "r", encoding="utf-8") as f:
            res = json.load(f)
        self.assertEqual(res["status"], "no_captions")
        self.assertEqual(res["source_cue_count"], 0)
        self.assertEqual(res["text"], "")

    def test_unavailable_video_error_handling(self):
        """Worker maps VideoUnavailable to status='unavailable'."""
        out_file = str(Path(self.temp_dir.name) / "unavailable.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.list.side_effect = youtube_worker.VideoUnavailable("vid_unavail")
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_unavail", ["en"], out_file)

        with open(out_file, "r", encoding="utf-8") as f:
            res = json.load(f)
        self.assertEqual(res["status"], "unavailable")
        self.assertIn("vid_unavail", res["error"])

    def test_captions_disabled_error_handling(self):
        """Worker maps TranscriptsDisabled to status='captions_disabled'."""
        out_file = str(Path(self.temp_dir.name) / "captions_disabled.json")
        with patch.object(youtube_worker, "YouTubeTranscriptApi", create=True) as mock_api:
            mock_inst = MagicMock()
            mock_inst.list.side_effect = youtube_worker.TranscriptsDisabled("vid_cd")
            mock_api.return_value = mock_inst

            youtube_worker.run_worker("vid_cd", ["en"], out_file)

        with open(out_file, "r", encoding="utf-8") as f:
            res = json.load(f)
        self.assertEqual(res["status"], "captions_disabled")

    def test_timeout_termination_kills_subprocess(self):
        """TimeoutExpired kills subprocess cleanly and returns status='timeout'."""
        with patch("subprocess.Popen") as mock_popen_cls:
            mock_proc = MagicMock()
            mock_proc.communicate.side_effect = [
                subprocess.TimeoutExpired(cmd=["python"], timeout=1),
                (b"", b""),
            ]
            mock_popen_cls.return_value = mock_proc

            res = youtube_worker.fetch_video_transcript("vid_to", timeout=1)
            self.assertEqual(res["status"], "timeout")
            self.assertIn("timed out", res["error"])
            mock_proc.kill.assert_called_once()

    def test_coordinator_error_isolation_in_pipeline(self):
        """Pipeline marks failed/unavailable videos without crashing and records errors."""
        db_path = str(Path(self.temp_dir.name) / "test_iso.duckdb")
        db = DatabaseOwner(db_path)
        try:
            db.init_schema()
            repository.create_run(db, run_id="run_iso_test", source="youtube", trigger="manual")
            chan_id = "UC_error_iso_chan"
            repository.upsert_channel(db, {"channel_id": chan_id, "name": "Error Iso Channel", "rss_url": "https://yt.com"})
            repository.upsert_video(db, {
                "video_id": "vid_bad_01",
                "channel_id": chan_id,
                "url": "https://youtube.com/watch?v=vid_bad_01",
                "title": "Bad Video",
                "transcript_status": "pending",
            })
            repository.upsert_video(db, {
                "video_id": "vid_good_02",
                "channel_id": chan_id,
                "url": "https://youtube.com/watch?v=vid_good_02",
                "title": "Good Video",
                "transcript_status": "pending",
            })

            # Mock fetch_video_transcript: first video fails as unavailable, second succeeds
            def mock_fetch(vid_id, languages=None, timeout=120):
                if vid_id == "vid_bad_01":
                    return {"video_id": vid_id, "status": "unavailable", "error": "Video unavailable"}
                return {
                    "video_id": vid_id,
                    "status": "complete",
                    "language": "en",
                    "is_generated": False,
                    "text": "Good transcript text",
                    "cues": [{"text": "Good transcript text", "start_ms": 0, "duration_ms": 1000, "end_ms": 1000}],
                    "raw_cues": [],
                    "content_sha256": "sha_good_02",
                    "source_cue_count": 1,
                    "last_cue_end_ms": 1000,
                }

            with patch("backend.tweet_intelligence.rss.sync_channel_feed", return_value={"channel_id": chan_id, "gap_detected": False, "videos": []}):
                with patch("backend.tweet_intelligence.youtube_worker.fetch_video_transcript", side_effect=mock_fetch):
                    summary = run_youtube_pipeline(db, run_id="run_iso_test", channel_ids=[chan_id])

            self.assertEqual(summary["transcripts_completed"], 1)
            self.assertEqual(summary["transcripts_failed"], 1)

            bad_v = repository.get_video(db, "vid_bad_01")
            self.assertEqual(bad_v["transcript_status"], "unavailable")
            self.assertEqual(bad_v["transcript_error"], "Video unavailable")

            good_v = repository.get_video(db, "vid_good_02")
            self.assertEqual(good_v["transcript_status"], "complete")

            # Check error logged in runs table
            run_rec = repository.get_run(db, "run_iso_test")
            err_codes = [e["code"] for e in run_rec.get("errors", [])]
            self.assertIn("UNAVAILABLE", err_codes)
        finally:
            db.close()

    def test_ast_zero_duckdb_imports(self):
        """Strict isolation: youtube_worker.py AST imports 0 DuckDB modules."""
        worker_path = Path(__file__).resolve().parent.parent / "backend" / "tweet_intelligence" / "youtube_worker.py"
        with open(worker_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(worker_path))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn("duckdb", alias.name.lower(), "youtube_worker.py must NOT import duckdb")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    self.assertNotIn("duckdb", node.module.lower(), "youtube_worker.py must NOT import duckdb")


if __name__ == "__main__":
    unittest.main()
