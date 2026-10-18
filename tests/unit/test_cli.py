"""Unit tests for Tweet Intelligence CLI entry point (__main__.py).

Verifies:
- doctor command (preflight checks)
- init-db command (DuckDB 8 tables & default settings)
- test-x-fixture command (X fixtures validation)
- test-rss command (YouTube RSS feed parsing)
- test-transcript command (subprocess transcript fetch, preview, cues & hash)
- test-db command (temporary DB lifecycle)
- main() CLI dispatch and argument parsing
"""

import hashlib
import io
import json
from contextlib import redirect_stdout
import numpy as np
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import backend.tweet_intelligence.__main__ as cli
from backend.tweet_intelligence.db_owner import EXPECTED_TABLES, DatabaseOwner


class TestCLI(unittest.TestCase):
    """Test suite for Tweet Intelligence CLI commands."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_cli_")
        self.temp_path = Path(self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_doctor_runs(self):
        """Exercise preflight outcomes without probing the live owner/model."""
        with patch.object(cli.socket, 'socket') as socket_factory, \
             patch.object(cli.requests, 'get') as http, \
             patch.object(cli, 'check_disk_space', return_value={'free':1024**3}), \
             patch('backend.tweet_intelligence.minilm.MiniLM') as model, \
             redirect_stdout(io.StringIO()):
            socket_factory.return_value.connect_ex.return_value = 1
            model.return_value.encode.return_value = np.ones((1,384)) / np.sqrt(384)
            self.assertEqual(cli.run_doctor(), 0)
            model.side_effect = RuntimeError('controlled model unavailable')
            self.assertEqual(cli.run_doctor(), 1)
            http.assert_not_called()

    def test_init_db_creates_tables_and_settings(self):
        """init-db creates 8 tables and settings.json."""
        ret = cli.init_db(self.temp_path)
        self.assertEqual(ret, 0)

        db_path = self.temp_path / "tweet_intelligence.duckdb"
        self.assertTrue(db_path.is_file())
        settings_path = self.temp_path / "settings.json"
        self.assertTrue(settings_path.is_file())

        # Verify 8 tables
        db = DatabaseOwner(db_path)
        try:
            rows = db.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
            ).fetchall()
            tables = [r[0] for r in rows]
            self.assertEqual(tables, sorted(EXPECTED_TABLES))
        finally:
            db.close()

    def test_test_x_fixture(self):
        """test-x-fixture validates tests/fixtures/x/ files."""
        ret = cli.test_x_fixture("tests/fixtures/x")
        self.assertEqual(ret, 0)

    def test_test_x_fixture_missing_directory(self):
        """test-x-fixture returns 1 when directory is missing."""
        ret = cli.test_x_fixture(self.temp_path / "non_existent")
        self.assertEqual(ret, 1)

    def test_test_rss_mock(self):
        """test-rss parses channel feed successfully."""
        mock_atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
  <title>Test Tech Channel</title>
  <entry>
    <id>yt:video:test_v1</id>
    <yt:videoId>test_v1</yt:videoId>
    <yt:channelId>UC_mock_123</yt:channelId>
    <title>Video Title 1</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=test_v1"/>
    <published>2026-09-18T00:00:00+00:00</published>
    <updated>2026-09-18T00:00:00+00:00</updated>
  </entry>
</feed>"""

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = mock_atom_xml.encode("utf-8")

        with patch("requests.get", return_value=mock_resp):
            ret = cli.test_rss("UC_mock_123")
            self.assertEqual(ret, 0)

    def test_test_transcript_mock(self):
        """test-transcript verifies cue count, preview, and SHA-256 hash."""
        sample_text = "This is a test transcript for video verification."
        sample_hash = hashlib.sha256(sample_text.encode("utf-8")).hexdigest()
        mock_result = {
            "status": "complete",
            "full_text": sample_text,
            "cues": [{"text": sample_text, "start": 0.0, "duration": 2.5}],
            "content_sha256": sample_hash,
            "language": "en",
            "is_generated": False,
        }

        with patch("backend.tweet_intelligence.__main__.fetch_video_transcript", return_value=mock_result):
            ret = cli.test_transcript("test_vid_123")
            self.assertEqual(ret, 0)

    def test_test_transcript_no_captions(self):
        """test-transcript handles no_captions cleanly."""
        mock_result = {
            "status": "no_captions",
            "error_code": "NoTranscriptFound",
            "full_text": "",
            "cues": [],
        }

        with patch("backend.tweet_intelligence.__main__.fetch_video_transcript", return_value=mock_result):
            ret = cli.test_transcript("test_vid_nocaps")
            self.assertEqual(ret, 0)

    def test_test_db_temporary(self):
        """test-db --temporary creates, tests, and cleans temporary DuckDB."""
        ret = cli.test_db_temporary()
        self.assertEqual(ret, 0)

    def test_test_mcp_mock(self):
        """test-mcp connects to SSE and executes tool call."""
        with patch("backend.tweet_intelligence.__main__._async_test_mcp_sse", return_value=0) as mock_sse:
            ret = cli.test_mcp(sse=True, port=3010)
            self.assertEqual(ret, 0)
            mock_sse.assert_called_once_with("http://127.0.0.1:3010/sse")

    def test_run_server_mock(self):
        """run-server creates app and runs uvicorn."""
        with patch("uvicorn.run") as mock_uvicorn:
            with patch("backend.tweet_intelligence.core.create_app") as mock_create:
                ret = cli.run_server(port=3010)
                self.assertEqual(ret, 0)
                mock_create.assert_called_once()
                mock_uvicorn.assert_called_once()

    def test_main_dispatch(self):
        """main() dispatches subcommands properly."""
        with patch("sys.argv", ["tweet_intelligence", "test-x-fixture"]):
            ret = cli.main()
            self.assertEqual(ret, 0)

        with patch("sys.argv", ["tweet_intelligence", "test-db", "--temporary"]):
            ret = cli.main()
            self.assertEqual(ret, 0)

        with patch("backend.tweet_intelligence.__main__.test_mcp", return_value=0) as mock_m:
            with patch("sys.argv", ["tweet_intelligence", "test-mcp", "--port", "3010"]):
                ret = cli.main()
                self.assertEqual(ret, 0)
                mock_m.assert_called_once_with(sse=True, port=3010)

        with patch("backend.tweet_intelligence.__main__.run_server", return_value=0) as mock_s:
            with patch("sys.argv", ["tweet_intelligence", "run-server", "--port", "3010"]):
                ret = cli.main()
                self.assertEqual(ret, 0)
                mock_s.assert_called_once_with(port=3010)

        with patch("sys.argv", ["tweet_intelligence", "--help"]):
            with self.assertRaises(SystemExit) as ctx:
                cli.main()
            self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
