from pathlib import Path
import tempfile
import unittest
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository


class TestThreadMembershipReconciliation(unittest.TestCase):
    def check_replacement(self, replacement_state):
        with tempfile.TemporaryDirectory() as folder:
            db = DatabaseOwner(Path(folder) / "test.duckdb")
            db.init_schema()
            try:
                for identity, thread in [("root", "root"), ("kept", "root"), ("removed", "root"), ("other", "other")]:
                    repository.upsert_tweet(db, {
                        "tweet_id": identity, "raw_text": "Retained " + identity,
                        "thread_id": thread, "is_thread_root": identity == thread,
                        "embeddings": [[1.0] + [0.0] * 383],
                    })
                repository.upsert_thread(db, {"thread_id": "root", "tweet_ids": ["root", "kept", "removed"], "coverage_state": "complete"})
                repository.upsert_thread(db, {"thread_id": "root", "tweet_ids": ["root", "kept"], "coverage_state": replacement_state})
                removed = repository.get_tweet(db, "removed")
                self.assertEqual(removed["raw_text"], "Retained removed")
                self.assertEqual(removed["thread_id"], None if replacement_state == "complete" else "root")
                self.assertFalse(removed["is_thread_root"])
                self.assertEqual(repository.get_tweet(db, "kept")["thread_id"], "root")
                self.assertEqual(repository.get_tweet(db, "other")["thread_id"], "other")
                self.assertTrue(repository.get_tweet(db, "root")["is_thread_root"])
                self.assertEqual(repository.get_thread(db, "root")["tweet_ids"],
                                 ["root", "kept"] if replacement_state == "complete" else ["root", "kept", "removed"])
            finally:
                db.close()

    def test_complete_replacement_clears_only_removed_membership_and_preserves_text(self):
        self.check_replacement("complete")

    def test_partial_capture_does_not_clear_previous_complete_membership(self):
        self.check_replacement("partial")
