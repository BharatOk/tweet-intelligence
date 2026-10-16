"""Legacy staged-item clients must share atomic acknowledgement with envelopes."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner


class StagedItemAtomicityTests(unittest.TestCase):
    def setUp(self):
        self.directory = self.enterContext(tempfile.TemporaryDirectory(prefix="ti-staged-contract-"))
        self.root = Path(self.directory)
        self.owner = DatabaseOwner(self.root / "test.duckdb")
        self.owner.init_schema()
        self.addCleanup(self.owner.close)
        self.enterContext(patch.object(search, "get_default_engine", return_value=Mock(degraded=False)))
        self.enterContext(patch.object(search, "generate_content_embeddings", return_value=([[1.0] + [0.0] * 383], [], "all-MiniLM-L6-v2")))
        self.client = self.enterContext(TestClient(create_app(db_owner=self.owner,
            config_manager=ConfigManager(self.root / "settings.json"), staging_dir=self.root / "staging",
            errors_log_path=self.root / "errors.log", backup_dir=self.root / "backups")))
        repository.create_run(self.owner, "run", "x", "manual")

    def send(self, kind="article", raw=None, **extra):
        raw = raw if raw is not None else 'Full source नमस्ते 👋'.encode("utf-8")
        return self.client.post("/v1/x/content-chunks", json={"run_id": "run", "item_key": "source", "kind": kind,
            "source_url": "https://x.com/i/article/123" if kind == "article" else "https://x.com/person/status/123",
            "author_id": "author", "author_handle": "person", "author_name": "Original author",
            "title": "Original title", "ordinal": 0, "final": True,
            "bytes_b64": base64.b64encode(raw).decode(), "final_sha256": hashlib.sha256(raw).hexdigest(), **extra})

    def test_counter_failure_rolls_back_source_author_and_retains_staging(self):
        with patch.object(repository, "update_run_status", side_effect=RuntimeError("counter write fault")):
            result = self.send()
        self.assertEqual(result.status_code, 500)
        self.assertIsNone(repository.get_article(self.owner, "source"))
        self.assertIsNone(repository.get_author(self.owner, "author"))
        self.assertTrue(list((self.root / "staging").glob("*.staged")))
        self.assertEqual(self.send().status_code, 200)
        self.assertEqual(repository.get_run(self.owner, "run")["counts"]["records_processed"], 1)

    def test_replay_does_not_recount_and_preserves_legacy_receipt_and_metadata(self):
        blocks = [{"type": "paragraph", "text": "Full article block"}]
        first = self.send(blocks=blocks).json()
        self.assertTrue(first["data"]["committed"])
        self.assertEqual(first["data"]["item_key"], "source")
        self.assertEqual(first["data"]["sha256"], hashlib.sha256('Full source नमस्ते 👋'.encode()).hexdigest())
        before = repository.get_run(self.owner, "run")["counts"]
        second = self.send(blocks=blocks).json()
        self.assertEqual(repository.get_run(self.owner, "run")["counts"], before)
        self.assertTrue(second["data"]["replayed"])
        article = repository.get_article(self.owner, "source")
        self.assertEqual(article["blocks"], blocks)
        self.assertEqual(article["title"], "Original title")
        self.assertIsNotNone(article["full_body_checked_at"])
        self.assertEqual(list((self.root / "staging").glob("*.staged")), [])

    def test_stop_rejects_new_content_but_explicit_manual_retry_commits_once(self):
        self.client.post("/v1/runs/run/cancel")
        self.assertEqual(self.send(kind="tweet").status_code, 409)
        self.assertIsNone(repository.get_tweet(self.owner, "source"))
        self.assertTrue(list((self.root / "staging").glob("*.staged")))
        self.assertEqual(self.send(kind="tweet", manual_retry=True).status_code, 200)
        self.assertEqual(repository.get_tweet(self.owner, "source")["raw_text"], 'Full source नमस्ते 👋')
        self.assertEqual(repository.get_run(self.owner, "run")["counts"]["records_processed"], 1)

    def test_invalid_utf8_is_retained_and_never_replaced_with_invented_text(self):
        result = self.send(raw=b"full source\xffinvalid")
        self.assertEqual(result.status_code, 400)
        self.assertIsNone(repository.get_article(self.owner, "source"))
        self.assertTrue(list((self.root / "staging").glob("*.staged")))

    def test_prepared_model_outage_is_not_retried_inside_commit(self):
        for kind in ("tweet", "article"):
            with self.subTest(kind=kind), patch.object(search, "generate_content_embeddings", return_value=([], [], "all-MiniLM-L6-v2")) as encoder:
                result = self.send(kind=kind)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(encoder.call_count, 1, "prepared outage must not invoke a different/global engine under the database lock")
                errors = repository.get_run(self.owner, "run")["errors"]
                self.assertTrue(any(e["code"] == "EMBEDDING_FAILED" and e["item_kind"] == kind and not e["resolved"] for e in errors))

    def test_malformed_envelopes_return_explicit_client_errors(self):
        for endpoint in ("/v1/x/batches", "/v1/x/content-chunks"):
            for value in ([], None, "not an object"):
                with self.subTest(endpoint=endpoint, value=value):
                    self.assertEqual(self.client.post(endpoint, content=json.dumps(value), headers={"Content-Type": "application/json"}).status_code, 400)
        self.assertEqual(self.send(final="false").status_code, 400)


if __name__ == "__main__":
    unittest.main()
