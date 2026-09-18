"""Unit tests for DatabaseOwner, schema verification, file locking, and backup safety."""

from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import duckdb

from backend.tweet_intelligence.db_owner import (
    EXPECTED_TABLES,
    DatabaseBackupError,
    DatabaseError,
    DatabaseLockError,
    DatabaseOwner,
)
from backend.tweet_intelligence.repository import create_run


class TestSchemaAndOwner(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_db_"))
        self.db_path = self.temp_dir / "test.duckdb"
        self.backup_dir = self.temp_dir / "backups"

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_schema_creation_exact_eight_tables(self):
        """Acceptance Gate 1: fresh database creates exactly the eight agreed persistent tables."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            tables = owner.get_table_names()

            expected = sorted(
                [
                    "articles",
                    "authors",
                    "runs",
                    "threads",
                    "transcripts",
                    "tweets",
                    "videos",
                    "youtube_channels",
                ]
            )
            self.assertEqual(len(tables), 8)
            self.assertEqual(tables, expected)
            self.assertEqual(tables, sorted(list(EXPECTED_TABLES)))

            # Verify no receipt, migration, or internal FTS tables exist
            for table in tables:
                self.assertIn(table, EXPECTED_TABLES)
                self.assertFalse(table.startswith("__"))

    def test_second_owner_refused_same_process(self):
        """Verify that opening a second DatabaseOwner in the same process is cleanly refused."""
        owner1 = DatabaseOwner(self.db_path)
        try:
            with self.assertRaises(DatabaseLockError) as ctx:
                _ = DatabaseOwner(self.db_path)
            self.assertIn("already open by an active DatabaseOwner", str(ctx.exception))
        finally:
            owner1.close()

        # After owner1 is closed, opening again should succeed
        owner2 = DatabaseOwner(self.db_path)
        owner2.close()

    def test_second_owner_refused_cross_process(self):
        """Verify that another process attempting to open the database file is refused by file lock."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()

            # Launch a child process attempting to open the same database file
            code = (
                "from backend.tweet_intelligence.db_owner import DatabaseOwner, DatabaseLockError\n"
                "import sys\n"
                "try:\n"
                f"    owner = DatabaseOwner(r'{self.db_path.resolve()}')\n"
                "    print('OPENED_SUCCESS')\n"
                "    sys.exit(0)\n"
                "except DatabaseLockError as e:\n"
                "    print(f'LOCK_REFUSED: {e}')\n"
                "    sys.exit(42)\n"
                "except Exception as e:\n"
                "    print(f'OTHER_ERROR: {e}')\n"
                "    sys.exit(99)\n"
            )

            proc = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                proc.returncode,
                42,
                msg=f"Subprocess stdout: {proc.stdout}\nSubprocess stderr: {proc.stderr}",
            )
            self.assertIn("LOCK_REFUSED", proc.stdout)

    def test_checkpoint_execution(self):
        """Verify checkpoint executes without errors."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            owner.checkpoint()

    def test_backup_verification(self):
        """Verify backup creates a verified copy that opens in read-only mode and passes checks."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            create_run(owner, run_id="r_init_001", source="x")

            backup_file = owner.backup(self.backup_dir)
            self.assertTrue(backup_file.exists())

            # Read-only verification of the backup copy
            chk = duckdb.connect(str(backup_file), read_only=True)
            try:
                tables = [
                    r[0]
                    for r in chk.execute(
                        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
                    ).fetchall()
                ]
                self.assertEqual(len(tables), 8)
                runs_count = chk.execute("SELECT count(*) FROM runs").fetchone()[0]
                self.assertEqual(runs_count, 1)
            finally:
                chk.close()

    def test_backup_pruning_respects_max_backups(self):
        """Verify older backups beyond max_backups are pruned."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()

            created = []
            for i in range(5):
                # Ensure different timestamps for backup filenames
                time.sleep(0.01)
                b = owner.backup(self.backup_dir, max_backups=3)
                created.append(b)

            backups_on_disk = sorted(
                [p for p in self.backup_dir.glob("*.duckdb") if not p.name.startswith(".tmp_")],
                key=lambda p: p.stat().st_mtime,
            )
            self.assertEqual(len(backups_on_disk), 3)
            # Retained backups should be the newest three
            self.assertEqual(backups_on_disk, created[-3:])

    def test_sole_verified_backup_never_pruned(self):
        """Verify that pruning NEVER removes the sole verified backup even if max_backups is 0."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()

            b = owner.backup(self.backup_dir, max_backups=0)
            self.assertTrue(b.exists())

            backups_on_disk = list(self.backup_dir.glob("*.duckdb"))
            self.assertEqual(len(backups_on_disk), 1)
            self.assertEqual(backups_on_disk[0], b)

    def test_insufficient_disk_space_raises_cleanly(self):
        """Verify that insufficient disk space surfaces DatabaseBackupError cleanly."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()

            # Mock disk_usage returning insufficient free space (100 bytes)
            fake_usage = shutil._ntuple_diskusage(total=10**9, used=10**9, free=100)
            with patch("shutil.disk_usage", return_value=fake_usage):
                with self.assertRaises(DatabaseBackupError) as ctx:
                    owner.backup(self.backup_dir)
                self.assertIn("Insufficient disk space", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
