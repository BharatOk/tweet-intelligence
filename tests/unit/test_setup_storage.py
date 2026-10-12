import tempfile
import unittest
from pathlib import Path
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.repository import verify_setup_storage


class SetupStorageCheck(unittest.TestCase):
    def test_roundtrip_leaves_archive_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            db = DatabaseOwner(Path(folder) / 'test.duckdb')
            db.init_schema()
            try:
                db.execute("INSERT INTO authors (author_id, platform, name) VALUES ('real', 'x', 'Real author')")
                before = db.fetchall('SELECT * FROM authors')
                self.assertEqual(verify_setup_storage(db), {'database_write_read': True, 'test_row_removed': True})
                self.assertEqual(db.fetchall('SELECT * FROM authors'), before)
                self.assertEqual(verify_setup_storage(db)['database_write_read'], True)
                self.assertEqual(db.fetchall('SELECT * FROM authors'), before)
            finally:
                db.close()

    def test_read_failure_rolls_back_test_row(self):
        from contextlib import contextmanager
        class BrokenRead:
            @contextmanager
            def transaction(self):
                yield self
            def execute(self, sql, args=None):
                self.last_sql = sql
                if sql.startswith('SELECT'):
                    raise RuntimeError('Read failed')
                return self
        db = BrokenRead()
        with self.assertRaisesRegex(RuntimeError, 'Read failed'):
            verify_setup_storage(db)
        self.assertEqual(db.last_sql, 'ROLLBACK')
