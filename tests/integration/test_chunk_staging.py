"""Integration tests for oversized long content staging and verification (Gate 5 & Gate 7).

Tests:
- 3-chunk staging of an oversized article
- Contiguous ordinal sorting and SHA-256 verification on final chunk
- Exact text match in DuckDB articles table upon atomic commit
- Staging file cleanup upon successful commit
- Missing ordinal sequence failure handling (marks partial, logs actionable error)
- Mismatched SHA-256 failure handling (marks partial, logs actionable error)
- Out-of-order chunk arrival reassembly resilience
"""

import base64
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository


class TestChunkStagingIntegration(unittest.TestCase):
    """Integration test suite for chunk staging pipeline."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_chunk_staging_")
        self.db_path = Path(self.temp_dir) / "test.duckdb"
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
        self.client = TestClient(self.app)

        # Create active run for staging
        self.run = repository.create_run(
            self.db,
            run_id="run_staging_test",
            source="x",
            trigger="manual",
            status="running",
        )

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_successful_three_chunk_article_staging_and_assembly(self):
        """Send 3 chunks of a long article. Final triggers SHA-256 verify, atomic commit, and staging cleanup."""
        item_key = "article_long_123"
        source_url = "https://x.com/i/article/123456789"
        title = "Long Form Architecture Review"
        author_handle = "bharat_outreach"
        author_name = "Bharat"

        chunk0_text = "Part 1: The foundational architecture of Tweet Intelligence begins with local single-owner DuckDB. " * 50
        chunk1_text = "Part 2: The loopback HTTP API binds strictly to 127.0.0.1:3010 without external dependencies. " * 50
        chunk2_text = "Part 3: SHA-256 cryptographic verification guarantees absolute zero content corruption at scale. " * 50

        full_text = chunk0_text + chunk1_text + chunk2_text
        full_bytes = full_text.encode("utf-8")
        full_sha256 = hashlib.sha256(full_bytes).hexdigest()

        b64_0 = base64.b64encode(chunk0_text.encode("utf-8")).decode("ascii")
        b64_1 = base64.b64encode(chunk1_text.encode("utf-8")).decode("ascii")
        b64_2 = base64.b64encode(chunk2_text.encode("utf-8")).decode("ascii")

        # 1. Send Chunk 0 (ordinal=0, final=False)
        payload0 = {
            "run_id": "run_staging_test",
            "item_key": item_key,
            "kind": "article",
            "source_url": source_url,
            "ordinal": 0,
            "final": False,
            "bytes_b64": b64_0,
            "title": title,
            "author_handle": author_handle,
            "author_name": author_name,
        }
        resp0 = self.client.post("/v1/x/content-chunks", json=payload0)
        self.assertEqual(resp0.status_code, 200)
        body0 = resp0.json()
        self.assertTrue(body0["ok"])
        self.assertTrue(body0["data"]["staged"])
        self.assertFalse(body0["data"]["final"])

        # Verify staging file exists and article is NOT in DB yet
        staging_file = self.staging_dir / f"{item_key}.staged"
        self.assertTrue(staging_file.exists())
        self.assertIsNone(repository.get_article(self.db, item_key))

        # 2. Send Chunk 1 (ordinal=1, final=False)
        payload1 = {
            "run_id": "run_staging_test",
            "item_key": item_key,
            "kind": "article",
            "source_url": source_url,
            "ordinal": 1,
            "final": False,
            "bytes_b64": b64_1,
        }
        resp1 = self.client.post("/v1/x/content-chunks", json=payload1)
        self.assertEqual(resp1.status_code, 200)
        self.assertTrue(resp1.json()["ok"])
        self.assertIsNone(repository.get_article(self.db, item_key))

        # 3. Send Chunk 2 (ordinal=2, final=True, with correct full SHA-256)
        payload2 = {
            "run_id": "run_staging_test",
            "item_key": item_key,
            "kind": "article",
            "source_url": source_url,
            "ordinal": 2,
            "final": True,
            "bytes_b64": b64_2,
            "final_sha256": full_sha256,
        }
        resp2 = self.client.post("/v1/x/content-chunks", json=payload2)
        self.assertEqual(resp2.status_code, 200)
        body2 = resp2.json()
        self.assertTrue(body2["ok"])
        self.assertTrue(body2["data"]["committed"])
        self.assertEqual(body2["data"]["sha256"], full_sha256)

        # Staging file must be cleaned up on commit acknowledgement
        self.assertFalse(staging_file.exists())

        # Full article must now exist in DB with content_state='complete' and exact text
        article = repository.get_article(self.db, item_key)
        self.assertIsNotNone(article)
        self.assertEqual(article["content_state"], "complete")
        self.assertIsNone(article["content_error"])
        self.assertEqual(article["title"], title)
        self.assertEqual(article["author_handle"], author_handle)
        self.assertEqual(article["text"], full_text)
        self.assertEqual(article["raw_text"], full_text)

        # GET /v1/articles/{id} retrieves complete article
        resp_get = self.client.get(f"/v1/articles/{item_key}")
        self.assertEqual(resp_get.status_code, 200)
        self.assertEqual(resp_get.json()["data"]["text"], full_text)

    def test_corrupt_chunk_sequence_missing_ordinal(self):
        """Missing ordinal in chunk sequence fails verification, does not commit complete, logs error."""
        item_key = "article_gap_ordinals"
        source_url = "https://x.com/i/article/gap"
        b64 = base64.b64encode(b"Some partial segment").decode("ascii")

        # Send ordinal 0
        resp0 = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 0,
                "final": False,
                "bytes_b64": b64,
            },
        )
        self.assertEqual(resp0.status_code, 200)

        # Skip ordinal 1, send ordinal 2 as final!
        resp2 = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 2,
                "final": True,
                "bytes_b64": b64,
                "final_sha256": "a" * 64,
            },
        )
        self.assertEqual(resp2.status_code, 400)
        body = resp2.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "CHUNK_SEQUENCE_CORRUPT")
        self.assertIn("contiguous", body["error"]["message"].lower())

        # Verify DB does NOT have complete article; content_state is partial
        article = repository.get_article(self.db, item_key)
        self.assertIsNotNone(article)
        self.assertEqual(article["content_state"], "partial")
        self.assertIn("ordinal", article["content_error"].lower())

        # Verify actionable error logged in runs.errors
        run = repository.get_run(self.db, "run_staging_test")
        errors = run.get("errors", [])
        self.assertTrue(any(e.get("code") == "CHUNK_SEQUENCE_CORRUPT" for e in errors))

    def test_corrupt_chunk_mismatched_sha256(self):
        """Mismatched SHA-256 fails verification, leaves content partial, and logs actionable error."""
        item_key = "article_bad_hash"
        source_url = "https://x.com/i/article/badhash"
        real_text = "Authentic full article text"
        b64 = base64.b64encode(real_text.encode("utf-8")).decode("ascii")

        bogus_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"

        resp = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 0,
                "final": True,
                "bytes_b64": b64,
                "final_sha256": bogus_sha256,
            },
        )
        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "CHUNK_SHA256_MISMATCH")

        # Verify DB content_state is partial
        article = repository.get_article(self.db, item_key)
        self.assertIsNotNone(article)
        self.assertEqual(article["content_state"], "partial")
        self.assertIn("SHA-256", article["content_error"])

        # Verify error logged in runs.errors
        run = repository.get_run(self.db, "run_staging_test")
        errors = run.get("errors", [])
        self.assertTrue(any(e.get("code") == "CHUNK_SHA256_MISMATCH" for e in errors))

    def test_out_of_order_arrival_reassembles_correctly(self):
        """Chunks arriving out of order (1 then 0 then 2) reassemble in ordinal order."""
        item_key = "article_out_of_order"
        source_url = "https://x.com/i/article/ooo"

        p0 = "First Section: Intro. "
        p1 = "Second Section: Body. "
        p2 = "Third Section: Conclusion. "
        full_text = p0 + p1 + p2
        full_sha256 = hashlib.sha256(full_text.encode("utf-8")).hexdigest()

        # Send chunk 1 first
        self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 1,
                "final": False,
                "bytes_b64": base64.b64encode(p1.encode("utf-8")).decode("ascii"),
            },
        )

        # Send chunk 0 second
        self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 0,
                "final": False,
                "bytes_b64": base64.b64encode(p0.encode("utf-8")).decode("ascii"),
            },
        )

        # Send chunk 2 third (final=True)
        resp = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 2,
                "final": True,
                "bytes_b64": base64.b64encode(p2.encode("utf-8")).decode("ascii"),
                "final_sha256": full_sha256,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["ok"])
        self.assertTrue(resp.json()["data"]["committed"])

        # Verify DB article matches full ordered text
        art = repository.get_article(self.db, item_key)
        self.assertIsNotNone(art)
        self.assertEqual(art["text"], full_text)
        self.assertEqual(art["content_state"], "complete")

    def test_chunk_staging_for_tweet_kind(self):
        """Chunk staging for a long tweet reassembles, verifies, and commits into tweets table."""
        item_key = "tweet_long_999"
        source_url = "https://x.com/user/status/999"
        part0 = "Long tweet segment 1: First thoughts on engineering rigor. "
        part1 = "Long tweet segment 2: Second thoughts on distributed verification. "
        full_text = part0 + part1
        full_sha256 = hashlib.sha256(full_text.encode("utf-8")).hexdigest()

        # Send chunk 0
        self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "tweet",
                "source_url": source_url,
                "ordinal": 0,
                "final": False,
                "bytes_b64": base64.b64encode(part0.encode("utf-8")).decode("ascii"),
            },
        )

        # Send chunk 1 (final)
        resp = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "tweet",
                "source_url": source_url,
                "ordinal": 1,
                "final": True,
                "bytes_b64": base64.b64encode(part1.encode("utf-8")).decode("ascii"),
                "final_sha256": full_sha256,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["data"]["committed"])

        tw = repository.get_tweet(self.db, item_key)
        self.assertIsNotNone(tw)
        self.assertEqual(tw["raw_text"], full_text)
        self.assertEqual(tw["clean_text"], full_text)
        self.assertEqual(tw["content_state"], "complete")

    def test_final_chunk_missing_sha256_rejected(self):
        """Final chunk sent without a valid final_sha256 is rejected with 400 and logged as error."""
        item_key = "article_no_hash"
        source_url = "https://x.com/i/article/nohash"

        resp = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 0,
                "final": True,
                "bytes_b64": base64.b64encode(b"Some text").decode("ascii"),
                # final_sha256 intentionally omitted!
            },
        )
        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "MISSING_FINAL_SHA256")

        # Verify DB marks partial
        art = repository.get_article(self.db, item_key)
        self.assertIsNotNone(art)
        self.assertEqual(art["content_state"], "partial")

        # Verify error logged in runs.errors
        run = repository.get_run(self.db, "run_staging_test")
        errors = run.get("errors", [])
        self.assertTrue(any(e.get("code") == "MISSING_FINAL_SHA256" for e in errors))

    def test_chunk_staging_resolves_prior_error(self):
        """When an item that previously failed chunk verification is re-uploaded and commits, error is resolved."""
        item_key = "article_retry_success"
        source_url = "https://x.com/i/article/retry1"

        # Log an error for this article
        err_obj = {
            "source": "x",
            "code": "CHUNK_SEQUENCE_CORRUPT",
            "message": "Missing chunks during previous attempt",
            "action": "Re-upload chunks",
            "item_key": item_key,
            "item_url": source_url,
            "resolved": False,
        }
        repository.append_run_error(self.db, "run_staging_test", err_obj)

        text = "Complete verified re-uploaded article text."
        b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
        sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

        # Upload single chunk with final=True and valid sha
        resp = self.client.post(
            "/v1/x/content-chunks",
            json={
                "run_id": "run_staging_test",
                "item_key": item_key,
                "kind": "article",
                "source_url": source_url,
                "ordinal": 0,
                "final": True,
                "bytes_b64": b64,
                "final_sha256": sha256,
            },
        )
        self.assertEqual(resp.status_code, 200)

        # Verify error in runs.errors is now resolved
        run = repository.get_run(self.db, "run_staging_test")
        resolved_errs = [e for e in run.get("errors", []) if e.get("item_key") == item_key]
        self.assertTrue(len(resolved_errs) > 0)
        self.assertTrue(resolved_errs[0]["resolved"])


if __name__ == "__main__":
    unittest.main()
