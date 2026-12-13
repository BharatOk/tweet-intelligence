"""Core cloud sync: /v1/x/sync-cloud ingestion + /v1/x/watchlist persistence."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository, x_cloud_sync

FAKE_EMBED = ([[0.01] * 384], [{"text": "x"}], "fake-model")


def _record(tid, text="cloud collected post"):
    return {
        "kind": "tweet",
        "tweet_id": tid,
        "url": f"https://x.com/coldemailchris/status/{tid}",
        "author_id": "1453116713759772676",
        "author_handle": "coldemailchris",
        "author_name": "Christian",
        "raw_text": text,
        "clean_text": text,
        "posted_at": "2026-11-23T19:14:05+00:00",
        "likes": 5,
        "replies": 1,
        "reposts": 2,
        "quote_tweet_id": None,
        "media": [],
        "hashtags": [],
        "links": [],
        "content_state": "complete",
    }


class TestCloudSyncCore(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_x_cloud_"))
        self.db = DatabaseOwner(self.temp_dir / "test.duckdb")
        self.db.init_schema()
        self.app = create_app(
            db_owner=self.db,
            config_manager=ConfigManager(self.temp_dir / "settings.json"),
            staging_dir=self.temp_dir / "staging",
            errors_log_path=self.temp_dir / "errors.log",
            backup_dir=self.temp_dir / "backups",
        )
        self.client = TestClient(self.app)
        embed_patch = patch(
            "backend.tweet_intelligence.search.generate_content_embeddings",
            return_value=FAKE_EMBED,
        )
        embed_patch.start()
        self.addCleanup(embed_patch.stop)
        data_patch = patch.object(x_cloud_sync, "_data_dir", return_value=self.temp_dir)
        data_patch.start()
        self.addCleanup(data_patch.stop)

    def tearDown(self):
        self.client.close()
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _write_feed(self, records):
        feed = self.temp_dir / "feed.json"
        feed.write_text(json.dumps({"generated_at": "2026-11-23T20:00:00+00:00",
                                    "handles_polled": 1, "records": records}), encoding="utf-8")
        return str(feed)

    def test_sync_cloud_ingests_only_new_and_reports_stats(self):
        repository.upsert_tweet(self.db, _record("2000000000000000001"))
        feed_path = self._write_feed([
            _record("2000000000000000001"),
            _record("2000000000000000002"),
            _record("2000000000000000003"),
        ])
        resp = self.client.post("/v1/x/sync-cloud", json={"feed_path": feed_path})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["fetched"], 3)
        self.assertEqual(data["skipped_existing"], 1)
        self.assertEqual(data["saved"], 2)
        self.assertIn("elapsed_ms", data)
        self.assertIsNotNone(repository.get_tweet(self.db, "2000000000000000002"))
        self.assertIsNotNone(repository.get_tweet(self.db, "2000000000000000003"))

        # Second sync is a no-op: everything already captured.
        resp2 = self.client.post("/v1/x/sync-cloud", json={"feed_path": feed_path})
        self.assertEqual(resp2.json()["data"]["saved"], 0)
        self.assertEqual(resp2.json()["data"]["skipped_existing"], 3)

    def test_sync_cloud_missing_feed_is_contained(self):
        stats = x_cloud_sync.sync_cloud_feed(self.db, feed_path=str(self.temp_dir / "nope.json"))
        self.assertEqual(stats["saved"], 0)
        self.assertIn("error", stats)

    def test_watchlist_round_trip_merges_and_persists(self):
        before = self.client.get("/v1/x/watchlist")
        self.assertEqual(before.status_code, 200)
        before_handles = before.json()["data"]["handles"]

        resp = self.client.post("/v1/x/watchlist", json={"handles": ["@NewHandleX", "newhandlex"]})
        self.assertEqual(resp.status_code, 200)
        merged = resp.json()["data"]["handles"]
        self.assertIn("newhandlex", merged)
        self.assertEqual(len(merged), len(set(merged)))
        self.assertTrue(set(before_handles) <= set(merged))
        self.assertTrue((self.temp_dir / "x_watchlist.json").exists())

    def test_watchlist_rejects_bad_body(self):
        resp = self.client.post("/v1/x/watchlist", json={"nope": 1})
        self.assertEqual(resp.status_code, 400)


if __name__ == "__main__":
    unittest.main()
