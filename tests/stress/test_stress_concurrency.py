"""Tweet Intelligence - Vector 1: Core Daemon & Concurrency Stress Test.

Simulates 50+ concurrent HTTP requests hitting the FastAPI application:
- Multi-record batch ingestion (POST /v1/x/ingest)
- Multi-chunk article staging (POST /v1/x/content-chunks)
- Search queries (GET /v1/search and POST /v1/search)
- Diagnostics and status polling (GET /v1/status, GET /v1/diagnostics)
- Channel mutations (POST /v1/channels, DELETE /v1/channels/{channel_id})
- Injected database checkpoint locks and thread contention
- Verifies: 0 unhandled 500 crashes, 0 DB corruptions, immediate fallback to errors.log, clean recovery.
"""

import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app, log_error
from backend.tweet_intelligence.db_owner import DatabaseOwner, DatabaseLockError
from backend.tweet_intelligence import repository


class TestCoreDaemonConcurrencyStress(unittest.TestCase):
    """Vector 1 Concurrency & Daemon Stress Test Suite."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="stress_concurrency_")
        self.db_path = Path(self.temp_dir) / "stress.duckdb"
        self.config_path = Path(self.temp_dir) / "settings.json"
        self.staging_dir = Path(self.temp_dir) / "staging"
        self.errors_log = Path(self.temp_dir) / "errors.log"
        self.backup_dir = Path(self.temp_dir) / "backups"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()
        self.cfg = ConfigManager(self.config_path)

        self.app = create_app(
            db_owner=self.db,
            config_manager=self.cfg,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
            backup_dir=self.backup_dir,
        )
        self.client = TestClient(self.app, raise_server_exceptions=False)

        # Pre-seed run and author for queries
        self.run_id = "run_stress_daemon_1"
        repository.create_run(self.db, self.run_id, source="x", trigger="manual")
        repository.upsert_author(
            self.db,
            {
                "author_id": "auth_stress_1",
                "platform": "x",
                "handle": "StressTester",
                "name": "Stress Tester",
            },
        )
        repository.upsert_tweet(
            self.db,
            {
                "tweet_id": "tw_seed_1",
                "author_id": "auth_stress_1",
                "author_handle": "StressTester",
                "author_name": "Stress Tester",
                "raw_text": "Ground truth tweet for concurrency search verification.",
                "clean_text": "Ground truth tweet for concurrency search verification.",
                "url": "https://x.com/StressTester/status/tw_seed_1",
                "content_state": "complete",
            },
        )

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_50_plus_concurrent_mixed_requests(self):
        """Simulate 60 concurrent mixed HTTP requests across all key API routes."""
        req_types = [
            "ingest",
            "chunk_0",
            "chunk_final",
            "search_get",
            "search_post",
            "status",
            "diagnostics",
            "channel_add",
            "channel_delete",
        ]

        results = []

        def execute_request(idx: int):
            rtype = req_types[idx % len(req_types)]
            try:
                if rtype == "ingest":
                    payload = {
                        "run_id": self.run_id,
                        "records": [
                            {
                                "id": f"rec_{idx}",
                                "kind": "tweet",
                                "tweet_id": f"tw_stress_{idx}",
                                "author_id": "auth_stress_1",
                                "author_handle": "StressTester",
                                "author_name": "Stress Tester",
                                "raw_text": f"Concurrent tweet ingest payload {idx}",
                                "clean_text": f"Concurrent tweet ingest payload {idx}",
                                "url": f"https://x.com/StressTester/status/tw_stress_{idx}",
                                "content_state": "complete",
                            }
                        ],
                    }
                    res = self.client.post("/v1/x/ingest", json=payload)
                    return ("ingest", res.status_code, res.json())

                elif rtype == "chunk_0":
                    content = f"Part zero content for article {idx}".encode("utf-8")
                    payload = {
                        "run_id": self.run_id,
                        "item_key": f"art_chunk_{idx}",
                        "kind": "article",
                        "ordinal": 0,
                        "final": False,
                        "bytes_b64": base64.b64encode(content).decode("ascii"),
                        "source_url": f"https://x.com/article/{idx}",
                    }
                    res = self.client.post("/v1/x/content-chunks", json=payload)
                    return ("chunk_0", res.status_code, res.json())

                elif rtype == "chunk_final":
                    # Standalone single-chunk final article
                    body_text = f"Full standalone stress article {idx}"
                    content = body_text.encode("utf-8")
                    sha = hashlib.sha256(content).hexdigest()
                    payload = {
                        "run_id": self.run_id,
                        "item_key": f"art_final_{idx}",
                        "kind": "article",
                        "ordinal": 0,
                        "final": True,
                        "bytes_b64": base64.b64encode(content).decode("ascii"),
                        "final_sha256": sha,
                        "source_url": f"https://x.com/article_final/{idx}",
                        "title": f"Stress Title {idx}",
                        "author_id": "auth_stress_1",
                        "author_handle": "StressTester",
                        "author_name": "Stress Tester",
                    }
                    res = self.client.post("/v1/x/content-chunks", json=payload)
                    return ("chunk_final", res.status_code, res.json())

                elif rtype == "search_get":
                    res = self.client.get("/v1/search?query=concurrency&limit=10")
                    return ("search_get", res.status_code, res.json())

                elif rtype == "search_post":
                    res = self.client.post("/v1/search", json={"query": "ground truth", "limit": 5})
                    return ("search_post", res.status_code, res.json())

                elif rtype == "status":
                    res = self.client.get("/v1/status")
                    return ("status", res.status_code, res.json())

                elif rtype == "diagnostics":
                    res = self.client.get("/v1/diagnostics")
                    return ("diagnostics", res.status_code, res.json())

                elif rtype == "channel_add":
                    payload = {
                        "channel_id": f"UC_stress_{idx}",
                        "name": f"Channel {idx}",
                        "handle": f"channel_{idx}",
                        "preferred_languages": ["en"],
                    }
                    res = self.client.post("/v1/channels", json=payload)
                    return ("channel_add", res.status_code, res.json())

                elif rtype == "channel_delete":
                    res = self.client.delete(f"/v1/channels/UC_stress_{idx}")
                    return ("channel_delete", res.status_code, res.json())

            except Exception as exc:
                return ("exception", 500, {"unhandled_exception": str(exc)})

        total_requests = 60
        # Exercise real channel writes/automatic dispatch with a deterministic
        # empty upstream feed; this storage gate must never contact YouTube.
        def empty_feed(db, channel_id, **kwargs):
            return {'channel_id': channel_id, 'gap_detected': False, 'videos': []}

        with patch('backend.tweet_intelligence.rss.sync_channel_feed', side_effect=empty_feed) as feed, \
                patch('backend.tweet_intelligence.rss.requests.get', side_effect=AssertionError('Live acquisition in offline storage test')), \
                ThreadPoolExecutor(max_workers=16) as executor:
            futures = [executor.submit(execute_request, i) for i in range(total_requests)]
            for fut in as_completed(futures):
                results.append(fut.result())
        feed.assert_called()

        self.assertEqual(len(results), total_requests)

        # Verify zero unhandled exceptions or crashes
        for rtype, code, data in results:
            self.assertNotEqual(rtype, "exception", f"Unhandled client exception on {rtype}: {data}")
            self.assertIn(
                code,
                [200, 201, 400, 404, 503],
                f"Unexpected status code {code} for request {rtype}: {data}",
            )
            self.assertIn("ok", data, f"Response missing 'ok' envelope key: {data}")
            if rtype == 'channel_add':
                self.assertEqual(code, 201, f'Channel storage failed: {data}')

        # Verify database consistency and no corruption
        tables = self.db.get_table_names()
        self.assertEqual(len(tables), 8)
        tweets_count = self.db.fetchone("SELECT count(*) FROM tweets")[0]
        self.assertGreater(tweets_count, 1)

    def test_database_checkpoint_lock_contention_and_clean_recovery(self):
        """Inject simulated database lock contention, verify fallback to errors.log, and clean recovery."""
        class MockLockedDB:
            def execute(self, *args, **kwargs):
                raise DatabaseLockError("Simulated checkpoint write lock conflict on DuckDB file.")

        locked_db = MockLockedDB()
        test_err = {
            "source": "core",
            "code": "TEST_LOCK_CONTENTION",
            "message": "Simulated lock contention event during checkpoint",
            "action": "Immediate fallback to errors.log",
            "technical_context": "Thread contention injected during checkpoint",
        }

        # Verify immediate clean fallback to errors.log
        log_error(locked_db, run_id=self.run_id, error_obj=test_err, errors_log_path=self.errors_log)

        self.assertTrue(self.errors_log.exists(), "errors.log should exist after lock contention fallback")
        log_content = self.errors_log.read_text(encoding="utf-8")
        self.assertIn("TEST_LOCK_CONTENTION", log_content)
        self.assertIn("Simulated lock contention event", log_content)

        # Verify clean recovery: live db operations succeed
        res = self.client.get("/v1/status")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["ok"])

        # Checkpoint directly to ensure WAL is clean and schema remains intact
        self.db.checkpoint()
        self.assertEqual(len(self.db.get_table_names()), 8)


if __name__ == "__main__":
    unittest.main()
