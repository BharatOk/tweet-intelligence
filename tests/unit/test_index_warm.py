"""The startup index warm must never take memory from an active drain."""
from __future__ import annotations

import threading
import unittest
from unittest import mock

from backend.tweet_intelligence import core


class FakeIndex:
    def __init__(self, calls, fail=False):
        self.calls = calls
        self.fail = fail

    def snapshot(self, db, max_age=None):
        self.calls.append(max_age)
        if self.fail:
            raise RuntimeError("build failed")
        return object()


class IndexWarmTests(unittest.TestCase):
    def test_it_waits_instead_of_building_when_memory_is_low(self):
        calls = []
        built = core.warm_chunk_index("db", free_bytes=lambda: 100 * 1024 ** 2, wait_seconds=0)
        self.assertFalse(built)
        self.assertEqual(calls, [])

    def test_unknown_memory_still_builds(self):
        calls = []
        with mock.patch.object(core, "get_chunk_index", lambda db: FakeIndex(calls)):
            built = core.warm_chunk_index("db", free_bytes=lambda: None, wait_seconds=0)
        self.assertTrue(built)
        self.assertEqual(calls, [0])  # max_age=0: a real build, not a cached view

    def test_plenty_of_memory_builds(self):
        calls = []
        with mock.patch.object(core, "get_chunk_index", lambda db: FakeIndex(calls)):
            built = core.warm_chunk_index("db", free_bytes=lambda: 4 * 1024 ** 3, wait_seconds=0)
        self.assertTrue(built)
        self.assertEqual(calls, [0])

    def test_a_failed_build_is_reported_not_raised(self):
        calls = []
        with mock.patch.object(core, "get_chunk_index", lambda db: FakeIndex(calls, fail=True)):
            built = core.warm_chunk_index("db", free_bytes=lambda: None, wait_seconds=0)
        self.assertFalse(built)
        self.assertEqual(calls, [0])

    def test_shutdown_stops_the_wait(self):
        calls = []
        stop = threading.Event()
        stop.set()
        with mock.patch.object(core, "get_chunk_index", lambda db: FakeIndex(calls)):
            built = core.warm_chunk_index("db", stop_event=stop, free_bytes=lambda: 100, wait_seconds=0)
        self.assertFalse(built)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
