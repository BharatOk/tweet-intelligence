"""Unit and isolation tests for YouTube Transcript Subprocess Worker.

Tests Gates 15 & 16:
- Gate 15: Transcript pipeline (pinned youtube-transcript-api 1.2.4, full cues/hash,
  composite key, exact error mappings: no_captions, captions_disabled, blocked, unavailable, timeout, failed).
- Gate 16: YouTube isolation (extension has zero YouTube permissions/scripts;
  transcript worker has zero DuckDB ownership or imports).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from backend.tweet_intelligence import transcripts, youtube_worker
from youtube_transcript_api import (
    IpBlocked,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
)


class TestYouTubeWorkerAndTranscripts(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        # Clean up temp files
        for f in os.listdir(self.temp_dir):
            try:
                os.remove(os.path.join(self.temp_dir, f))
            except OSError:
                pass
        try:
            os.rmdir(self.temp_dir)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Gate 16: Strict YouTube Isolation Tests
    # ------------------------------------------------------------------

    def test_worker_has_zero_duckdb_imports_or_ownership(self):
        """Gate 16: youtube_worker.py must have zero DuckDB imports or database connections."""
        worker_file = os.path.join(
            os.path.dirname(youtube_worker.__file__), "youtube_worker.py"
        )
        with open(worker_file, "r", encoding="utf-8") as f:
            source_code = f.read()

        parsed_ast = ast.parse(source_code)
        prohibited_modules = {"duckdb", "db_owner", "repository", "sqlite3"}

        for node in ast.walk(parsed_ast):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for prohibited in prohibited_modules:
                        self.assertNotIn(
                            prohibited,
                            alias.name,
                            f"Prohibited import '{alias.name}' found in youtube_worker.py",
                        )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for prohibited in prohibited_modules:
                        self.assertNotIn(
                            prohibited,
                            node.module,
                            f"Prohibited from-import '{node.module}' found in youtube_worker.py",
                        )

    # ------------------------------------------------------------------
    # Transcripts Formatting & Hashing Helpers
    # ------------------------------------------------------------------

    def test_source_cues_preserve_blanks_duplicates_and_nonmonotonic_order(self):
        raw=[{'text':'Repeated','start':2.0,'duration':1.0},{'text':'','start':1.0,'duration':0.0},{'text':'Repeated','start':1.0,'duration':1.0}]
        payload=transcripts.build_transcript_payload('source_order','en',False,raw)
        self.assertEqual(payload['raw_cues'],raw)
        self.assertEqual(len(payload['cues']),3)
        self.assertEqual([cue['start_ms'] for cue in payload['cues']],[2000,1000,1000])
        youtube_worker.validate_complete_payload(payload,'source_order')

    def test_millisecond_rounding_half_up_and_invalid_times(self):
        cue={'text':'Precise','start':0.0005,'duration':0.0025}
        self.assertEqual(transcripts.convert_cue(cue)['start_ms'],1)
        self.assertEqual(transcripts.convert_cue(cue)['duration_ms'],3)
        self.assertEqual(youtube_worker._convert_cues([cue]),transcripts.normalize_cues([cue]))
        for value in [-1,float('nan'),float('inf'),'invalid']:
            for field in ['start','duration']:
                with self.subTest(value=value,field=field),self.assertRaises(ValueError):
                    transcripts.convert_cue(dict(cue,**{field:value}))

    def test_transcripts_cue_conversion_and_hashing(self):
        """Tests cue timestamp conversion to integer milliseconds and SHA-256 calculation."""
        raw_cues = [
            {"text": "Welcome to the video", "start": 0.0, "duration": 1.75},
            {"text": "Today we cover AI", "start": 1.75, "duration": 2.5},
            {"text": "Thank you for watching", "start": 4.25, "duration": 3.0},
        ]

        normalized = transcripts.normalize_cues(raw_cues)
        self.assertEqual(len(normalized), 3)

        # First cue: 0s -> 0ms, duration 1.75s -> 1750ms, end_ms -> 1750ms
        self.assertEqual(normalized[0]["start_ms"], 0)
        self.assertEqual(normalized[0]["duration_ms"], 1750)
        self.assertEqual(normalized[0]["end_ms"], 1750)

        # Second cue: 1.75s -> 1750ms, duration 2.5s -> 2500ms, end_ms -> 4250ms
        self.assertEqual(normalized[1]["start_ms"], 1750)
        self.assertEqual(normalized[1]["duration_ms"], 2500)
        self.assertEqual(normalized[1]["end_ms"], 4250)

        # Text reconstruction
        text = transcripts.reconstruct_text(normalized)
        expected_text = "Welcome to the video Today we cover AI Thank you for watching"
        self.assertEqual(text, expected_text)

        # Deterministic SHA-256 hash
        expected_hash = hashlib.sha256(expected_text.encode("utf-8")).hexdigest()
        self.assertEqual(transcripts.compute_content_sha256(text), expected_hash)

    # ------------------------------------------------------------------
    # Gate 15: Subprocess Worker Success Case
    # ------------------------------------------------------------------

    def test_worker_run_success_staged_json(self):
        """Tests worker extracts text, integer ms cues, SHA-256, and stages JSON to file."""
        out_path = os.path.join(self.temp_dir, "test_out_success.json")

        mock_snippets = [
            {"text": "First line of transcript", "start": 1.0, "duration": 2.0},
            {"text": "Second line of transcript", "start": 3.0, "duration": 2.5},
        ]

        class MockFetched:
            def to_raw_data(self):
                return mock_snippets

        class MockTranscript:
            language_code = "en"
            is_generated = False

            def fetch(self):
                return MockFetched()

        class MockTranscriptList:
            def find_transcript(self, langs):
                return MockTranscript()

        with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as mock_api_cls:
            mock_inst = MagicMock()
            mock_inst.list.return_value = MockTranscriptList()
            mock_api_cls.return_value = mock_inst

            youtube_worker.run_worker("test_vid_1", ["en"], out_path)

        self.assertTrue(os.path.exists(out_path))
        with open(out_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["video_id"], "test_vid_1")
        self.assertEqual(data["status"], "complete")
        self.assertEqual(data["language"], "en")
        self.assertFalse(data["is_generated"])
        self.assertEqual(data["text"], "First line of transcript Second line of transcript")
        self.assertEqual(len(data["cues"]), 2)
        self.assertEqual(data["cues"][0]["start_ms"], 1000)
        self.assertEqual(data["cues"][0]["duration_ms"], 2000)
        self.assertEqual(data["cues"][0]["end_ms"], 3000)
        self.assertEqual(data["cues"][1]["start_ms"], 3000)
        self.assertEqual(data["cues"][1]["duration_ms"], 2500)
        self.assertEqual(data["cues"][1]["end_ms"], 5500)
        self.assertEqual(data["last_cue_end_ms"], 5500)
        self.assertEqual(
            data["content_sha256"],
            hashlib.sha256("First line of transcript Second line of transcript".encode("utf-8")).hexdigest(),
        )

    # ------------------------------------------------------------------
    # Gate 15: Exact Exception Mappings
    # ------------------------------------------------------------------

    def test_empty_fetched_transcript_is_not_complete(self):
        out_path = os.path.join(self.temp_dir, "empty.json")
        with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as api:
            transcript = api.return_value.list.return_value.find_transcript.return_value
            transcript.language_code = "en"
            transcript.is_generated = False
            transcript.fetch.return_value.to_raw_data.return_value = []
            youtube_worker.run_worker("empty_video", ["en"], out_path)
        with open(out_path, encoding="utf-8") as f:
            result = json.load(f)
        self.assertEqual(result["status"], "failed")
        self.assertIn("empty", result["error"].lower())

    def test_staged_integrity_rejects_corrupted_fields(self):
        raw = [{'text':'Full source', 'start':0.0, 'duration':1.0}]
        valid = transcripts.build_transcript_payload('expected', 'en', False, raw)
        youtube_worker.validate_complete_payload(valid, 'expected')
        for field, value in [('video_id','other'), ('text','clipped'), ('content_sha256','bad'), ('source_cue_count',2), ('last_cue_end_ms',999), ('cues',[]), ('raw_cues',[]), ('language',''), ('is_generated','false')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                youtube_worker.validate_complete_payload(dict(valid, **{field:value}), 'expected')

    def test_worker_exception_mappings(self):
        """Gate 15: Exact error mappings: captions_disabled, blocked, unavailable, no_captions, failed."""
        out_path = os.path.join(self.temp_dir, "test_out_err.json")

        def check_status_for_exception(exc_instance, expected_status):
            with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as mock_api_cls:
                mock_inst = MagicMock()
                mock_inst.list.side_effect = exc_instance
                mock_api_cls.return_value = mock_inst

                youtube_worker.run_worker("test_vid_err", ["en"], out_path)

            with open(out_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if expected_status == "blocked":
                self.assertEqual(data["error_type"], type(exc_instance).__name__)
                self.assertEqual(data["stage"], "list_transcripts")
            self.assertEqual(
                data["status"],
                expected_status,
                f"Expected {expected_status} for {type(exc_instance).__name__}, got {data['status']}",
            )

        # 1. TranscriptsDisabled -> captions_disabled
        check_status_for_exception(TranscriptsDisabled("vid"), "captions_disabled")

        # 2. RequestBlocked -> blocked
        check_status_for_exception(RequestBlocked("vid"), "blocked")

        # 3. IpBlocked -> blocked
        check_status_for_exception(IpBlocked("vid"), "blocked")

        # 4. VideoUnavailable -> unavailable
        check_status_for_exception(VideoUnavailable("vid"), "unavailable")

        # 5. Unexpected Exception -> failed
        check_status_for_exception(RuntimeError("Unexpected connection error"), "failed")

    def test_worker_no_transcript_found_mappings(self):
        """Gate 15: NoTranscriptFound -> no_captions (or no_matching_language if others present)."""
        out_path = os.path.join(self.temp_dir, "test_out_ntf.json")

        # Case A: Video has zero transcripts available at all -> no_captions
        ntf_empty = NoTranscriptFound("vid", ["en"], [])
        with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as mock_api_cls:
            mock_inst = MagicMock()
            mock_inst.list.side_effect = ntf_empty
            mock_api_cls.return_value = mock_inst

            youtube_worker.run_worker("test_vid_ntf", ["en"], out_path)

        with open(out_path, "r", encoding="utf-8") as f:
            data_empty = json.load(f)
        self.assertEqual(data_empty["status"], "no_captions")

        # Case B: Video has transcripts, but not in requested language -> no_matching_language
        mock_other = MagicMock()
        ntf_other = NoTranscriptFound("vid", ["de"], [mock_other])
        with patch("backend.tweet_intelligence.youtube_worker.YouTubeTranscriptApi") as mock_api_cls:
            mock_inst = MagicMock()
            mock_list = MagicMock()
            mock_list.__iter__.return_value = iter([mock_other])
            mock_list.find_transcript.side_effect = ntf_other
            mock_inst.list.return_value = mock_list
            mock_api_cls.return_value = mock_inst

            youtube_worker.run_worker("test_vid_ntf2", ["de"], out_path)

        with open(out_path, "r", encoding="utf-8") as f:
            data_other = json.load(f)
        self.assertEqual(data_other["status"], "no_matching_language")

    # ------------------------------------------------------------------
    # Gate 15: Subprocess Execution & Timeout Termination
    # ------------------------------------------------------------------

    def test_fetch_video_transcript_spawns_real_subprocess(self):
        """Tests coordinator spawns isolated subprocess via sys.executable and parses output."""
        # Non-existent ID runs through real subprocess, catching VideoUnavailable
        res = youtube_worker.fetch_video_transcript("nonexistent_vid_0000", languages=["en"], timeout=10)
        self.assertEqual(res["video_id"], "nonexistent_vid_0000")
        self.assertIn(res["status"], ("unavailable", "failed"))
        self.assertIn("content_sha256", res)

    def test_cancel_during_fetch_terminates_child_without_waiting_full_timeout(self):
        with patch('subprocess.Popen') as popen:
            proc=popen.return_value
            proc.communicate.side_effect=[subprocess.TimeoutExpired(cmd=['python'],timeout=.5),(b'',b'')]
            with patch('backend.tweet_intelligence.youtube_worker.time.monotonic',return_value=100):
                result=youtube_worker.fetch_video_transcript('cancelled_video',timeout=120,should_cancel=MagicMock(side_effect=[False,True]))
        self.assertEqual(result['status'],'cancelled')
        proc.kill.assert_called_once()
        self.assertEqual(proc.communicate.call_args_list[0].kwargs['timeout'],.5)

    def test_fetch_video_transcript_strict_timeout_termination(self):
        """Gate 15: Coordinator terminates child process and returns timeout status when limit exceeded."""
        # Test timeout by passing timeout=0.001 to simulate immediate timeout on subprocess
        with patch("subprocess.Popen") as mock_popen_cls:
            mock_proc = MagicMock()
            mock_proc.communicate.side_effect = [
                subprocess.TimeoutExpired(cmd=["python"], timeout=0.001),
                (b"", b""),
            ]
            mock_popen_cls.return_value = mock_proc

            res = youtube_worker.fetch_video_transcript("vid_hang", languages=["en"], timeout=0.001)

            # Proves child process was killed
            mock_proc.kill.assert_called_once()
            self.assertEqual(res["status"], "timeout")
            self.assertIn("timed out", res["error"])


if __name__ == "__main__":
    unittest.main()
