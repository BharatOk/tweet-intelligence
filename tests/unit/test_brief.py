"""The daily brief must always ship, and must never invent a source."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from backend.tweet_intelligence import brief, repository
from backend.tweet_intelligence.db_owner import DatabaseOwner


def _seed(db):
    now = datetime.now(timezone.utc)
    repository.upsert_tweet(db, {
        "tweet_id": "t1", "url": "https://x.com/a/status/t1", "author_id": "author_a",
        "author_handle": "@a", "author_name": "A", "raw_text": "x" * 400, "clean_text": "x" * 400,
        "posted_at": now, "collected_at": now, "content_state": "complete",
    })
    repository.upsert_tweet(db, {
        "tweet_id": "t2", "url": "https://x.com/b/status/t2", "author_id": "author_b",
        "author_handle": "@b", "author_name": "B", "raw_text": "y" * 400, "clean_text": "y" * 400,
        "posted_at": now, "collected_at": now, "content_state": "partial",
    })
    # A short one-liner must not pad the brief.
    repository.upsert_tweet(db, {
        "tweet_id": "t3", "url": "https://x.com/c/status/t3", "author_id": "author_c",
        "author_handle": "@c", "author_name": "C", "raw_text": "nice", "clean_text": "nice",
        "posted_at": now, "collected_at": now, "content_state": "complete",
    })
    # A thread is worth a line only because its opening post can be quoted.
    repository.upsert_thread(db, {
        "thread_id": "th1", "root_tweet_id": "t1", "tweet_ids": ["t1", "t2"],
        "members": [{"tweet_id": "t1"}, {"tweet_id": "t2"}],
        "coverage_state": "complete", "updated_at": now,
    })


class BriefGatherTests(unittest.TestCase):
    def test_gather_splits_long_form_from_the_short_column_and_reports_gaps(self):
        with tempfile.TemporaryDirectory() as folder:
            with DatabaseOwner(Path(folder) / "a.duckdb") as db:
                db.init_schema()
                _seed(db)
                got = brief.gather(db, 24)
                posts = {it["ref"] for it in got["sections"]["posts"]}
                quick = {it["ref"] for it in got["sections"]["quick"]}
                self.assertEqual(posts, {"tweet:t1", "tweet:t2"})
                # A one-liner still reaches the brief, just not as a long post.
                self.assertEqual(quick, {"tweet:t3"})
                threads = got["sections"]["threads"]
                self.assertEqual([t["ref"] for t in threads], ["thread:th1"])
                self.assertEqual(threads[0]["members"], 2)
                self.assertTrue(threads[0]["excerpt"].startswith("xxx"), threads[0]["excerpt"])
                self.assertTrue(any("1 tweets stored partial" in g for g in got["gaps"]), got["gaps"])

    def test_thread_roots_are_not_repeated_in_the_post_sections(self):
        with tempfile.TemporaryDirectory() as folder:
            with DatabaseOwner(Path(folder) / "a.duckdb") as db:
                db.init_schema()
                _seed(db)
                db.execute("UPDATE tweets SET thread_id = 'th1', is_thread_root = TRUE WHERE tweet_id = 't1'")
                got = brief.gather(db, 24)
                posts = {it["ref"] for it in got["sections"]["posts"]}
                quick = {it["ref"] for it in got["sections"]["quick"]}
                # t1 is the thread's opening post; it is told once, in THREADS.
                self.assertNotIn("tweet:t1", posts | quick)
                self.assertIn("thread:th1", {t["ref"] for t in got["sections"]["threads"]})

    def test_empty_archive_still_produces_a_brief(self):
        with tempfile.TemporaryDirectory() as folder:
            with DatabaseOwner(Path(folder) / "a.duckdb") as db:
                db.init_schema()
                text = brief.compose(db, None, 24)["text"]
                self.assertIn("THE BRIEF", text)
                self.assertIn("0 articles", text)


class BriefComposeTests(unittest.TestCase):
    CFG = {"enabled": True, "api_key": "k", "model": "m"}

    def _db(self, folder):
        db = DatabaseOwner(Path(folder) / "a.duckdb")
        db.init_schema()
        _seed(db)
        return db

    def test_invented_citations_are_dropped_not_shown(self):
        payload = json.dumps({"headline": "Head", "sections": [
            {"title": "Real", "items": [{"text": "A real claim.", "refs": ["tweet:t1"]}]},
            {"title": "Fabricated", "items": [{"text": "Made up.", "refs": ["tweet:999"]}]},
            {"title": "Mixed", "items": [{"text": "Partly real.", "refs": ["tweet:t2", "article:ghost"]}]},
        ]})
        with tempfile.TemporaryDirectory() as folder:
            db = self._db(folder)
            try:
                with patch("backend.tweet_intelligence.llm.call_llm", return_value=payload):
                    got = brief.compose(db, self.CFG, 24)
            finally:
                db.close()
        self.assertEqual(got["mode"], "llm")
        titles = [s["title"] for s in got["edition"]["sections"]]
        self.assertEqual(titles, ["Real", "Mixed"])
        self.assertEqual(got["edition"]["sections"][1]["items"][0]["refs"], ["tweet:t2"])
        self.assertNotIn("Made up.", got["text"])

    def test_provider_failure_downgrades_to_the_plain_edition(self):
        with tempfile.TemporaryDirectory() as folder:
            db = self._db(folder)
            try:
                with patch("backend.tweet_intelligence.llm.call_llm", side_effect=RuntimeError("quota gone")):
                    got = brief.compose(db, self.CFG, 24)
            finally:
                db.close()
        self.assertEqual(got["mode"], "plain")
        self.assertIn("plain edition", got["text"])
        self.assertIn("tweet:t1", got["text"])

    def test_uncited_edition_falls_back_instead_of_shipping_empty_prose(self):
        payload = json.dumps({"headline": "H", "sections": [{"title": "S", "items": [{"text": "No refs.", "refs": []}]}]})
        with tempfile.TemporaryDirectory() as folder:
            db = self._db(folder)
            try:
                with patch("backend.tweet_intelligence.llm.call_llm", return_value=payload):
                    got = brief.compose(db, self.CFG, 24)
            finally:
                db.close()
        self.assertEqual(got["mode"], "plain")
        self.assertNotIn("edition", got)


class BriefRouteTests(unittest.TestCase):
    def test_route_serves_the_plain_edition_and_honours_write_false(self):
        from fastapi.testclient import TestClient
        from backend.tweet_intelligence.config import ConfigManager
        from backend.tweet_intelligence.core import create_app

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with DatabaseOwner(root / "a.duckdb") as db:
                db.init_schema()
                _seed(db)
                app = create_app(db_owner=db, config_manager=ConfigManager(root / "settings.json"),
                                 staging_dir=root / "staging", errors_log_path=root / "errors.log",
                                 backup_dir=root / "backups")
                with TestClient(app) as client:
                    plain = client.get("/v1/brief?hours=24&write=false")
                    self.assertEqual(plain.status_code, 200)
                    body = plain.json()["data"]
                    self.assertEqual(body["mode"], "plain")
                    self.assertIn("tweet:t1", body["text"])
                    self.assertEqual(body["counts"]["posts"], 2)
                    self.assertTrue(body["gaps"])

    def test_route_reports_failure_as_a_json_error_not_a_500_page(self):
        from fastapi.testclient import TestClient
        from backend.tweet_intelligence.config import ConfigManager
        from backend.tweet_intelligence.core import create_app

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with DatabaseOwner(root / "a.duckdb") as db:
                db.init_schema()
                app = create_app(db_owner=db, config_manager=ConfigManager(root / "settings.json"),
                                 staging_dir=root / "staging", errors_log_path=root / "errors.log",
                                 backup_dir=root / "backups")
                with TestClient(app) as client:
                    with patch("backend.tweet_intelligence.brief.compose", side_effect=RuntimeError("boom")):
                        got = client.get("/v1/brief")
        self.assertEqual(got.status_code, 500)
        payload = got.json()
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], "BRIEF_FAILED")


if __name__ == "__main__":
    unittest.main()
