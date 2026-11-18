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
                # Assert against the configured ceiling, not a literal: the pool has to
                # fit the archive-wide index build (docs/INDEX-OOM-EVIDENCE.txt), and this
                # test is about the limits surviving a backup/reopen, not about the number.
                def mib(spec: str) -> float:
                    return int(spec[:-2]) * 1_000_000 / 1024 / 1024

                self.assertEqual(before[1], 2)
                self.assertAlmostEqual(float(before[0].split()[0]),
                                       mib(db._connection_config['memory_limit']), delta=0.2)
                self.assertAlmostEqual(float(before[3].split()[0]),
                                       mib(db._connection_config['max_temp_directory_size']), delta=0.2)
                self.assertEqual(Path(before[2]), Path(folder) / 'tmp')
                db.backup(Path(folder) / 'backups')
                self.assertEqual(db.fetchone(query), before)
            finally:
                db.close()
