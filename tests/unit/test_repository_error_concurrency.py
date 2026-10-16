"""Force competing run-error writes at the read/merge/write boundary."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository as repo


class RunErrorConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="ti-error-contract-")
        self.owner = DatabaseOwner(Path(self.directory.name) / "test.duckdb")
        self.owner.init_schema()
        repo.create_run(self.owner, "run", "x", "manual")
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(self.owner.close)

    @staticmethod
    def error(item):
        return {"source": "x", "stage": "capture", "code": "CAPTURE_FAILED", "item_id": item, "message": item}

    def overlap_after_read(self, read_name, first, second):
        original = getattr(repo, read_name)
        read_done = threading.Event()
        release_read = threading.Event()
        competing_done = threading.Event()
        first_thread = []

        def delayed_read(*args, **kwargs):
            result = original(*args, **kwargs)
            if threading.get_ident() == first_thread[0]:
                read_done.set()
                if not release_read.wait(5):
                    raise TimeoutError("test did not release first reader")
            return result

        def run_first():
            first_thread.append(threading.get_ident())
            return first()

        def run_second():
            try:
                return second()
            finally:
                competing_done.set()

        with patch.object(repo, read_name, side_effect=delayed_read), ThreadPoolExecutor(max_workers=2) as pool:
            future = pool.submit(run_first)
            try:
                self.assertTrue(read_done.wait(3), "first operation never read its snapshot")
                competitor = pool.submit(run_second)
                # Before repair this writer completes against the same old snapshot.
                # After repair it waits for the first operation's owner lock.
                competing_done.wait(0.5)
            finally:
                release_read.set()
            first_result = future.result(timeout=5)
            competitor.result(timeout=5)
        return first_result

    def test_concurrent_appends_preserve_both_errors_and_deduplication(self):
        self.overlap_after_read("_fetchone",
            lambda: repo.append_run_error(self.owner, "run", self.error("first")),
            lambda: repo.append_run_error(self.owner, "run", self.error("second")))
        errors = repo.get_run(self.owner, "run")["errors"]
        self.assertEqual({e["item_id"] for e in errors}, {"first", "second"})
        repo.append_run_error(self.owner, "run", self.error("first"))
        self.assertEqual(len(repo.get_run(self.owner, "run")["errors"]), 2)

    def test_resolution_does_not_erase_concurrent_unrelated_error(self):
        repo.append_run_error(self.owner, "run", self.error("first"))
        resolved = self.overlap_after_read("_fetchall",
            lambda: repo.resolve_matching_errors(self.owner, run_id="run", item_id="first"),
            lambda: repo.append_run_error(self.owner, "run", self.error("second")))
        self.assertEqual(resolved, 1)
        errors = {e["item_id"]: e for e in repo.get_run(self.owner, "run")["errors"]}
        self.assertEqual(set(errors), {"first", "second"})
        self.assertTrue(errors["first"]["resolved"])
        self.assertFalse(errors["second"]["resolved"])

    def test_error_operations_inside_an_existing_transaction_do_not_nest_sql_transactions(self):
        with self.owner.transaction() as connection:
            connection.execute("BEGIN TRANSACTION")
            repo.append_run_error(self.owner, "run", self.error("first"))
            self.assertEqual(repo.resolve_matching_errors(self.owner, run_id="run", item_id="first"), 1)
            connection.execute("ROLLBACK")
        self.assertEqual(repo.get_run(self.owner, "run")["errors"], [])


if __name__ == "__main__":
    unittest.main()
