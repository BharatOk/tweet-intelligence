import tempfile
import unittest
from pathlib import Path
from backend.tweet_intelligence.db_owner import DatabaseOwner


class DatabaseResourceBounds(unittest.TestCase):
    def test_limits_survive_backup_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            db = DatabaseOwner(Path(folder) / 'test.duckdb'); db.init_schema()
            try:
                query = "SELECT current_setting('memory_limit'), current_setting('threads'), current_setting('temp_directory'), current_setting('max_temp_directory_size')"
                before = db.fetchone(query)
                self.assertEqual(before[1], 2)
                self.assertEqual(before[0], '244.1 MiB')
                self.assertEqual(before[3], '244.1 MiB')
                self.assertEqual(Path(before[2]), Path(folder) / 'tmp')
                db.backup(Path(folder) / 'backups')
                self.assertEqual(db.fetchone(query), before)
            finally:
                db.close()
