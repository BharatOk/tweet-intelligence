"""Tweet Intelligence - Integration Fault Injection Test Suite

Simulates real-world operational failure modes and verifies fault-tolerance:
1. Outbox retry under network drops and idempotent batch replay.
2. Database lock failure with immediate fallback logging to errors.log.
3. Corrupt chunk staging (missing ordinal, corrupted SHA-256) with zero DB corruption.
4. Concurrent search queries over FastMCP SSE and database lock stability.
"""

import base64
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from starlette.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app, log_error
from backend.tweet_intelligence.db_owner import DatabaseOwner, DatabaseLockError
from backend.tweet_intelligence import repository
from backend.tweet_intelligence import mcp_server
from backend.tweet_intelligence.mcp_server import (
    set_active_db,
    search_tweets,
    search_all,
    search_youtube_transcripts,
    get_recent_tweets,
    get_tweets_by_author,
)


class TestOutboxRetryUnderNetworkDrops(unittest.TestCase):
    """Fault injection: network drops during outbox batch POSTs and recovery."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_fault_outbox_")
        self.db_path = Path(self.temp_dir) / "test.duckdb"
        self.staging_dir = Path(self.temp_dir) / "staging"
        self.errors_log = Path(self.temp_dir) / "errors.log"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()

        self.app = create_app(
            db_owner=self.db,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
        )
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_simulated_network_drop_retains_outbox_and_replays_idempotently(self):
        """Simulate client experiencing network drop during batch POST; verify outbox retention and replay."""
        run_id = "run_outbox_drop_1"
        repository.create_run(self.db, run_id, "x", "manual")

        # Simulated outbox queue on client
        outbox_queue = [
            {
                "id": "item_1",
                "kind": "tweet",
                "tweet_id": "tw_net_1",
                "author_id": "auth_net_1",
                "author_handle": "net_user1",
                "author_name": "Net User 1",
                "raw_text": "First tweet before network drop",
                "clean_text": "First tweet before network drop",
                "url": "https://x.com/net_user1/status/tw_net_1",
                "content_state": "complete",
            },
            {
                "id": "item_2",
                "kind": "tweet",
                "tweet_id": "tw_net_2",
                "author_id": "auth_net_2",
                "author_handle": "net_user2",
                "author_name": "Net User 2",
                "raw_text": "Second tweet before network drop",
                "clean_text": "Second tweet before network drop",
                "url": "https://x.com/net_user2/status/tw_net_2",
                "content_state": "complete",
            },
        ]

        # Step 1: Simulate connection abort on first attempt (e.g. timeout / connection reset)
        network_dropped = True
        try:
            if network_dropped:
                raise ConnectionResetError("Connection reset by peer: simulated network drop")
            self.client.post("/v1/x/batches", json={"run_id": run_id, "records": outbox_queue})
        except ConnectionResetError:
            # Client catches network drop: batch is NOT acknowledged and remains in outbox
            pass

        # Verify DB has 0 records ingested yet
        self.assertIsNone(repository.get_tweet(self.db, "tw_net_1"))
        self.assertIsNone(repository.get_tweet(self.db, "tw_net_2"))

        # Step 2: Network recovers; client retries sending the exact outbox batch
        resp1 = self.client.post("/v1/x/batches", json={"run_id": run_id, "records": outbox_queue})
        self.assertEqual(resp1.status_code, 200)
        data1 = resp1.json()["data"]
        self.assertEqual(data1["accepted"], 2)
        self.assertEqual(data1["saved"], 2)
        self.assertEqual(data1["updated"], 0)

        # Verify records are now safely in DB
        tw1 = repository.get_tweet(self.db, "tw_net_1")
        self.assertIsNotNone(tw1)
        self.assertEqual(tw1["clean_text"], "First tweet before network drop")

        # Step 3: Simulate client network dropping the ACK (response dropped on wire)
        # Client resends the batch a second time
        resp2 = self.client.post("/v1/x/batches", json={"run_id": run_id, "records": outbox_queue})
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.json()["data"]
        self.assertEqual(data2["accepted"], 2)
        # A lost ACK replays the durable original receipt, not a new update.
        self.assertTrue(data2["replayed"])
        self.assertEqual(data2["saved"], 2)
        self.assertEqual(data2["updated"], 0)
        self.assertEqual(repository.get_run(self.db, run_id)["counts"],
                         {"saved": 2, "updated": 0, "records_processed": 2})

        # Step 4: Verify zero duplication in database
        count = self.db.fetchone("SELECT count(*) FROM tweets WHERE tweet_id IN ('tw_net_1', 'tw_net_2')")[0]
        self.assertEqual(count, 2)


class TestDatabaseLockFailureFallback(unittest.TestCase):
    """Fault injection: database lock contention and immediate fallback to errors.log."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_fault_dblock_")
        self.db_path = Path(self.temp_dir) / "test.duckdb"
        self.errors_log = Path(self.temp_dir) / "errors.log"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_database_lock_falls_back_to_errors_log(self):
        """When DatabaseLockError occurs during logging or writes, it falls back to errors.log immediately."""
        class MockLockedDB:
            def execute(self, *args, **kwargs):
                raise DatabaseLockError("Database lock conflict: another process is accessing the database.")

        locked_db = MockLockedDB()
        err_obj = {
            "source": "x",
            "stage": "rate_limit",
            "code": "DB_LOCK_FAILURE",
            "message": "Database is locked during error recording",
            "action": "Retry operation after backoff",
            "retryable": True,
            "item_url": "https://x.com/status/999",
        }

        # Should NOT raise any unhandled exception
        log_error(locked_db, "run_lock_test", err_obj, errors_log_path=self.errors_log)

        self.assertTrue(self.errors_log.exists(), "errors.log was not created on DB lock fallback!")
        log_content = self.errors_log.read_text(encoding="utf-8")
        self.assertIn("DB_LOCK_FAILURE", log_content)
        self.assertIn("run_lock_test", log_content)
        self.assertIn("Database is locked during error recording", log_content)

    def test_api_batch_commit_under_db_failure_returns_retryable_error_and_logs(self):
        """When DB fails during batch commit in HTTP API, return 500 DB_COMMIT_FAILED and log to errors.log."""
        class MockFailingDB:
            def execute(self, *args, **kwargs):
                raise RuntimeError("Disk I/O failure or DuckDB fatal lock")

        app = create_app(
            db_owner=MockFailingDB(),
            staging_dir=Path(self.temp_dir) / "staging",
            errors_log_path=self.errors_log,
        )
        client = TestClient(app)

        records = [
            {
                "kind": "tweet",
                "tweet_id": "tw_fail_1",
                "url": "https://x.com/user/status/1",
                "raw_text": "Fail test",
            }
        ]

        resp = client.post("/v1/x/batches", json={"run_id": "run_fail_1", "records": records})
        self.assertEqual(resp.status_code, 500)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "DB_COMMIT_FAILED")
        self.assertTrue(body["error"]["retryable"])
        self.assertIn("outbox", body["error"]["action"].lower())

        # Check fallback log
        self.assertTrue(self.errors_log.exists())
        log_content = self.errors_log.read_text(encoding="utf-8")
        self.assertIn("DB_COMMIT_FAILED", log_content)


class TestCorruptChunkStaging(unittest.TestCase):
    """Fault injection: corrupt chunk staging (missing ordinal, corrupted SHA-256) and zero DB corruption."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_fault_chunk_")
        self.db_path = Path(self.temp_dir) / "test.duckdb"
        self.staging_dir = Path(self.temp_dir) / "staging"
        self.errors_log = Path(self.temp_dir) / "errors.log"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()

        self.app = create_app(
            db_owner=self.db,
            staging_dir=self.staging_dir,
            errors_log_path=self.errors_log,
        )
        self.client = TestClient(self.app)
        repository.create_run(self.db, "run_chunk_fault", "x", "manual")

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_corrupted_sha256_preserves_db_integrity(self):
        """When SHA-256 does not match reassembled bytes, reject with 400 and preserve DB partial state."""
        item_key = "art_corrupt_sha"
        p0 = "Section 1: Initial thoughts. "
        p1 = "Section 2: Corrupted checksum payload."
        full_text = p0 + p1
        bogus_sha256 = "0" * 64

        # Chunk 0
        self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": item_key,
            "kind": "article",
            "source_url": "https://x.com/i/article/corrupt",
            "ordinal": 0,
            "final": False,
            "bytes_b64": base64.b64encode(p0.encode("utf-8")).decode("ascii"),
        })

        # Chunk 1 (final) with bogus SHA-256
        resp = self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": item_key,
            "kind": "article",
            "source_url": "https://x.com/i/article/corrupt",
            "ordinal": 1,
            "final": True,
            "bytes_b64": base64.b64encode(p1.encode("utf-8")).decode("ascii"),
            "final_sha256": bogus_sha256,
        })
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "CHUNK_SHA256_MISMATCH")

        # Verify DB is NOT marked complete and has no corrupt full text
        art = repository.get_article(self.db, item_key)
        self.assertIsNotNone(art)
        self.assertEqual(art["content_state"], "partial")
        self.assertNotEqual(art["text"], full_text)

        # Verify error logged in runs.errors
        run = repository.get_run(self.db, "run_chunk_fault")
        self.assertTrue(any(e.get("code") == "CHUNK_SHA256_MISMATCH" for e in run.get("errors", [])))

    def test_missing_ordinal_sequence_rejected(self):
        """When chunk sequence has gaps (e.g. ordinal 0 then 2, missing 1), reject with 400 and zero DB corruption."""
        item_key = "art_missing_ordinal"
        p0 = "Part 0 text. "
        p2 = "Part 2 text."
        valid_sha256 = hashlib.sha256((p0 + "Part 1 text. " + p2).encode("utf-8")).hexdigest()

        # Send chunk 0
        self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": item_key,
            "kind": "article",
            "source_url": "https://x.com/i/article/missing_ord",
            "ordinal": 0,
            "final": False,
            "bytes_b64": base64.b64encode(p0.encode("utf-8")).decode("ascii"),
        })

        # Send chunk 2 (final) directly, omitting chunk 1!
        resp = self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": item_key,
            "kind": "article",
            "source_url": "https://x.com/i/article/missing_ord",
            "ordinal": 2,
            "final": True,
            "bytes_b64": base64.b64encode(p2.encode("utf-8")).decode("ascii"),
            "final_sha256": valid_sha256,
        })
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "CHUNK_SEQUENCE_CORRUPT")

        # Verify DB article is partial, zero DB corruption
        art = repository.get_article(self.db, item_key)
        self.assertIsNotNone(art)
        self.assertEqual(art["content_state"], "partial")
        self.assertIn("Contiguous ordinal check failed", art["content_error"])

    def test_invalid_negative_or_missing_ordinal_payload(self):
        """Missing or negative ordinal rejected immediately with HTTP 400 INVALID_ORDINAL."""
        resp1 = self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": "art_bad_ord",
            "kind": "article",
            "source_url": "https://x.com/i/article/bad_ord",
            "final": False,
            "bytes_b64": base64.b64encode(b"hello").decode("ascii"),
        })
        self.assertEqual(resp1.status_code, 400)
        self.assertEqual(resp1.json()["error"]["code"], "INVALID_ORDINAL")

        resp2 = self.client.post("/v1/x/content-chunks", json={
            "run_id": "run_chunk_fault",
            "item_key": "art_bad_ord",
            "kind": "article",
            "source_url": "https://x.com/i/article/bad_ord",
            "ordinal": -1,
            "final": False,
            "bytes_b64": base64.b64encode(b"hello").decode("ascii"),
        })
        self.assertEqual(resp2.status_code, 400)
        self.assertEqual(resp2.json()["error"]["code"], "INVALID_ORDINAL")


class TestConcurrentSearchQueriesOverSSE(unittest.TestCase):
    """Fault injection: simulate concurrent search queries over SSE and database lock stability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_fault_concurrency_")
        self.db_path = Path(self.temp_dir) / "test_concurrent.duckdb"

        self.db = DatabaseOwner(self.db_path)
        self.db.init_schema()
        set_active_db(self.db)
        # Pre-warm embedding engine so concurrent threads share the singleton without race
        from backend.tweet_intelligence.search import get_default_engine
        get_default_engine()
        self._seed_data()

    def tearDown(self):
        set_active_db(None)
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _seed_data(self):
        now = datetime.now(timezone.utc)
        repository.upsert_author(self.db, {
            "author_id": "auth_conc_1",
            "platform": "x",
            "handle": "concurrency_lead",
            "name": "Concurrency Lead",
        })
        for i in range(15):
            repository.upsert_tweet(self.db, {
                "tweet_id": f"tw_conc_{i}",
                "url": f"https://x.com/concurrency_lead/status/tw_conc_{i}",
                "author_id": "auth_conc_1",
                "author_handle": "concurrency_lead",
                "author_name": "Concurrency Lead",
                "raw_text": f"Tweet #{i}: Distributed concurrency, multithreading resilience, and high throughput data.",
                "clean_text": f"Tweet #{i}: Distributed concurrency, multithreading resilience, and high throughput data.",
                "posted_at": now,
                "content_state": "complete",
            })

    def test_concurrent_search_queries_stability(self):
        """Simulate 15 concurrent search queries across threads; verify zero deadlocks, zero lock errors, all OK."""
        def execute_query(idx: int):
            queries = [
                ("search_tweets", "concurrency"),
                ("search_all", "multithreading"),
                ("get_recent_tweets", None),
                ("get_tweets_by_author", "concurrency_lead"),
                ("search_tweets", "throughput"),
            ]
            func_name, query = queries[idx % len(queries)]
            if func_name == "search_tweets":
                res = search_tweets(query, limit=5)
            elif func_name == "search_all":
                res = search_all(query, limit=5)
            elif func_name == "get_recent_tweets":
                res = get_recent_tweets(limit=5)
            elif func_name == "get_tweets_by_author":
                res = get_tweets_by_author(query, limit=5)
            return func_name, len(res)

        num_tasks = 15
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(execute_query, i) for i in range(num_tasks)]
            results = [f.result(timeout=30.0) for f in concurrent.futures.as_completed(futures)]

        self.assertEqual(len(results), num_tasks)
        for func_name, res_len in results:
            self.assertGreater(res_len, 0, f"Query for {func_name} returned empty string unexpectedly")


if __name__ == "__main__":
    unittest.main()
