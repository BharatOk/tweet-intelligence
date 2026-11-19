"""Unit tests for maintenance and safe backup operations in Tweet Intelligence.

Verifies Gate 22:
- Safe daily backup copy verified open in read-only mode before pruning.
- Strictly preserves the sole verified backup (never prunes sole backup under any setting).
- Disk space preflight check with plain error on shortage.
- Temporary file cleanup on verification failure.
"""

from datetime import datetime, timezone
import os
import json
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

import duckdb

from backend.tweet_intelligence.db_owner import DatabaseOwner, EXPECTED_TABLES
from backend.tweet_intelligence.maintenance import (
    BackupVerificationError,
    InsufficientDiskSpaceError,
    check_disk_space,
    free_memory_bytes,
    prune_backups,
    run_daily_backup,
    verify_backup_file,
)


class TestMaintenance(unittest.TestCase):
    """Test suite for backup and resource safety maintenance."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_maint_")
        self.temp_path = Path(self.temp_dir)
        self.db_path = self.temp_path / "tweet_intelligence.duckdb"
        self.backup_dir = self.temp_path / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        # Create and initialize source database
        db = DatabaseOwner(self.db_path)
        db.init_schema()
        db.close()
        self.db = None

    def tearDown(self):
        if hasattr(self, "db") and self.db is not None:
            try:
                self.db.close()
            except Exception:
                pass
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_new_verified_backup_survives_source_mtime_older_than_existing_backup(self):
        future = self.backup_dir / 'old_but_future_mtime.duckdb'
        shutil.copy2(self.db_path, future)
        os.utime(future, (time.time()+1000, time.time()+1000))
        self.db = DatabaseOwner(self.db_path)
        fresh = run_daily_backup(self.db, self.backup_dir, max_backups=1)
        self.assertTrue(fresh.exists())
        self.assertFalse(future.exists())
        receipt=json.loads((self.backup_dir/'last_verified_backup.json').read_text(encoding='utf-8'))
        self.assertEqual(receipt['path'],str(fresh))
        self.assertEqual(receipt['size_bytes'],fresh.stat().st_size)
        self.assertTrue(verify_backup_file(fresh))

    def test_disk_space_check_sufficient(self):
        """Disk check passes when available space exceeds required threshold."""
        info = check_disk_space(self.temp_path, min_bytes=1024)
        self.assertIn("total", info)
        self.assertIn("used", info)
        self.assertIn("free", info)
        self.assertGreater(info["free"], 1024)

    def test_disk_space_check_insufficient_raises_error(self):
        """Disk check raises InsufficientDiskSpaceError with plain English message."""
        # Require an impossibly large amount of free space (1 Petabyte)
        huge_bytes = 1024 * 1024 * 1024 * 1024 * 1024  # 1 PB
        with self.assertRaises(InsufficientDiskSpaceError) as ctx:
            check_disk_space(self.temp_path, min_bytes=huge_bytes)

        msg = str(ctx.exception)
        self.assertIn("Insufficient disk space on target drive", msg)
        self.assertIn("bytes required", msg)

    def test_free_memory_is_readable(self):
        """The startup warm needs a memory figure, and 'unknown' must be distinguishable from zero."""
        free = free_memory_bytes()
        self.assertTrue(free is None or free > 0)

    def test_verify_backup_file_valid(self):
        """Valid DuckDB file passes read-only verification."""
        self.assertTrue(verify_backup_file(self.db_path))

    def test_verify_backup_file_corrupt_fails(self):
        """Corrupted file raises BackupVerificationError."""
        bad_file = self.temp_path / "bad.duckdb"
        bad_file.write_text("NOT A REAL DUCKDB FILE", encoding="utf-8")
        with self.assertRaises(BackupVerificationError):
            verify_backup_file(bad_file)

    def test_verify_backup_file_missing_tables_fails(self):
        """DuckDB file missing required tables fails verification."""
        partial_db_path = self.temp_path / "partial.duckdb"
        p_conn = duckdb.connect(str(partial_db_path))
        p_conn.execute("CREATE TABLE tweets (tweet_id VARCHAR PRIMARY KEY)")
        p_conn.close()

        with self.assertRaises(BackupVerificationError) as ctx:
            verify_backup_file(partial_db_path)
        self.assertIn("expected 8 tables", str(ctx.exception))

    def test_safe_daily_backup_creates_verified_backup(self):
        """run_daily_backup creates and verifies backup copy."""
        db = DatabaseOwner(self.db_path)
        try:
            backup_file = run_daily_backup(
                db,
                backup_dir=self.backup_dir,
                max_backups=5,
            )
        finally:
            db.close()

        self.assertTrue(backup_file.exists())
        self.assertTrue(backup_file.name.endswith(".duckdb"))
        self.assertFalse(backup_file.name.startswith(".tmp_"))

        # Verify backup opens read-only and has 8 tables
        self.assertTrue(verify_backup_file(backup_file))

    def test_retention_is_bounded_by_total_size_not_only_count(self):
        """A count limit is not a disk budget: the archive grows and so do its copies.

        The size floor is lowered so the size cap, not the floor, is what binds: six
        copies of one archive must not all survive just because max_backups is seven.
        """
        self.db = DatabaseOwner(self.db_path)
        source_size = self.db_path.stat().st_size
        with patch("backend.tweet_intelligence.db_owner.BACKUP_SIZE_FLOOR_BYTES", 1):
            for _ in range(6):
                run_daily_backup(self.db, self.backup_dir, max_backups=7)

        backups = sorted(self.backup_dir.glob("*.duckdb"))
        total = sum(p.stat().st_size for p in backups)

        self.assertLessEqual(len(backups), 3, [p.name for p in backups])
        self.assertLessEqual(total, source_size * 3)

        receipt = json.loads((self.backup_dir / "last_verified_backup.json").read_text(encoding="utf-8"))
        self.assertTrue(Path(receipt["path"]).exists(), "the newest verified copy was pruned")
        self.assertEqual(receipt["size_bytes"], Path(receipt["path"]).stat().st_size)

    def test_safe_backup_cleans_temp_file_on_verification_failure(self):
        """If verification fails, temporary file is deleted and error raised."""
        with patch("backend.tweet_intelligence.maintenance.verify_backup_file", side_effect=BackupVerificationError("Synthetic verification error")):
            with self.assertRaises(Exception):
                run_daily_backup(self.db_path, backup_dir=self.backup_dir, max_backups=5)

            # Assert no temporary files remained
            tmp_files = list(self.backup_dir.glob(".tmp_*"))
            self.assertEqual(len(tmp_files), 0)

    def test_prune_older_backups_beyond_limit(self):
        """Older backups are pruned when count exceeds max_backups."""
        backup_files = []
        for i in range(5):
            # Create a valid verified backup file
            b_path = self.backup_dir / f"backup_20260918_00000{i}.duckdb"
            shutil.copy2(self.db_path, b_path)
            # Set sequential mtime
            os.utime(b_path, (time.time() + i * 10, time.time() + i * 10))
            backup_files.append(b_path)

        self.assertEqual(len(list(self.backup_dir.glob("*.duckdb"))), 5)

        # Prune keeping 2
        pruned = prune_backups(self.backup_dir, max_backups=2)
        self.assertEqual(len(pruned), 3)

        remaining = sorted(list(self.backup_dir.glob("*.duckdb")))
        self.assertEqual(len(remaining), 2)
        # Oldest 3 should have been deleted
        self.assertNotIn(backup_files[0], remaining)
        self.assertNotIn(backup_files[1], remaining)
        self.assertNotIn(backup_files[2], remaining)
        # Newest 2 should remain
        self.assertIn(backup_files[3], remaining)
        self.assertIn(backup_files[4], remaining)

    def test_never_prunes_sole_verified_backup(self):
        """Gate 22 / X-014: strictly NEVER prunes the sole verified backup."""
        single_backup = self.backup_dir / "backup_sole_verified.duckdb"
        shutil.copy2(self.db_path, single_backup)

        self.assertEqual(len(list(self.backup_dir.glob("*.duckdb"))), 1)

        # Attempt to prune with max_backups=0
        pruned_zero = prune_backups(self.backup_dir, max_backups=0)
        self.assertEqual(len(pruned_zero), 0)
        self.assertTrue(single_backup.exists(), "Sole backup must NEVER be pruned when max_backups=0")

        # Attempt to prune with max_backups=1
        pruned_one = prune_backups(self.backup_dir, max_backups=1)
        self.assertEqual(len(pruned_one), 0)
        self.assertTrue(single_backup.exists(), "Sole backup must NEVER be pruned when max_backups=1")

    def test_newer_corrupt_copy_cannot_displace_sole_verified_backup(self):
        good = self.backup_dir / 'older_verified.duckdb'
        bad = self.backup_dir / 'newer_corrupt.duckdb'
        shutil.copy2(self.db_path, good)
        bad.write_bytes(b'not a DuckDB database')
        os.utime(good, (time.time()-100, time.time()-100))
        os.utime(bad, (time.time(), time.time()))
        prune_backups(self.backup_dir, max_backups=1)
        self.assertTrue(good.exists(), 'A corrupt file cannot replace the only usable backup')
        self.assertTrue(verify_backup_file(good))

    def test_run_daily_backup_refuses_when_disk_shortage(self):
        """Backup halts cleanly before writing if available disk space is insufficient."""
        with self.assertRaises(InsufficientDiskSpaceError):
            run_daily_backup(
                self.db_path,
                backup_dir=self.backup_dir,
                min_free_space=1024 * 1024 * 1024 * 1024 * 1024,  # 1 PB
            )


if __name__ == "__main__":
    unittest.main()
