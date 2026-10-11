import unittest
from backend.tweet_intelligence import channels, repository
from backend.tweet_intelligence.db_owner import DatabaseOwner

class ChannelErrorStatus(unittest.TestCase):
    def test_toggle_and_readd_keep_unresolved_error_visible(self):
        db = DatabaseOwner(":memory:")
        try:
            db.init_schema()
            original = channels.add_channel(db, "UCerror", name="Error channel")
            repository.upsert_channel(db, {**original, "status": "partial", "last_error": "IP blocked"})
            channels.update_channel(db, "UCerror", enabled=False)
            restored = channels.update_channel(db, "UCerror", enabled=True)
            self.assertEqual(restored["status"], "partial")
            self.assertEqual(restored["last_error"], "IP blocked")
            channels.soft_remove_channel(db, "UCerror")
            restored = channels.add_channel(db, "UCerror")
            self.assertEqual(restored["status"], "partial")
            self.assertEqual(restored["last_error"], "IP blocked")
        finally:
            db.close()
