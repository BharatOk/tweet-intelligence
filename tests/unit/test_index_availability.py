"""The index must never answer "your archive is empty" because it could not build.

Measured defect (docs/EMPTY-INDEX-WINDOW-EVIDENCE.md): a cold `snapshot()` returned
0 sources while a backup held `HEAVY_WORK`, and the same build without the lock
finished in 17 s with 2,089 sources while the backup still completed and verified.

So: build without the heavy lock (option 1), and never hand back an empty index
silently - serve the last good build marked stale, or fail loudly (option 3).
"""
import unittest
from unittest import mock

from backend.tweet_intelligence.db_owner import HEAVY_WORK
from backend.tweet_intelligence.vector_index import IndexUnavailable, VectorIndex


class TestIndexAvailability(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch("backend.tweet_intelligence.llm_queue.ensure_columns", lambda db: None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.db = object()  # never read: _refresh is replaced in every test

    def test_build_does_not_wait_for_the_heavy_lock(self):
        idx = VectorIndex()
        idx._refresh = mock.Mock(return_value=True)
        HEAVY_WORK.acquire()
        try:
            snap = idx.snapshot(self.db, max_age=0)
        finally:
            HEAVY_WORK.release()
        idx._refresh.assert_called_once()
        self.assertIsNotNone(snap)
        self.assertFalse(snap.stale)

    def test_a_failed_build_with_no_history_fails_loudly(self):
        idx = VectorIndex()
        idx._refresh = mock.Mock(side_effect=RuntimeError("archive copy holds the budget"))
        with self.assertRaises(IndexUnavailable):
            idx.snapshot(self.db, max_age=0)

    def test_a_failed_rebuild_serves_the_previous_build_marked_stale(self):
        idx = VectorIndex()
        idx._refresh = mock.Mock(return_value=True)
        first = idx.snapshot(self.db, max_age=0)
        self.assertFalse(first.stale)

        idx._refresh = mock.Mock(side_effect=RuntimeError("archive copy holds the budget"))
        second = idx.snapshot(self.db, max_age=0)
        self.assertIs(second, first)
        self.assertTrue(second.stale)

    def test_a_successful_refresh_clears_stale(self):
        idx = VectorIndex()
        idx._refresh = mock.Mock(return_value=True)
        first = idx.snapshot(self.db, max_age=0)
        idx._refresh = mock.Mock(side_effect=RuntimeError("transient"))
        idx.snapshot(self.db, max_age=0)
        self.assertTrue(first.stale)

        idx._refresh = mock.Mock(return_value=False)  # nothing new to load, but the build worked
        idx.snapshot(self.db, max_age=0)
        self.assertFalse(first.stale)


if __name__ == "__main__":
    unittest.main()
