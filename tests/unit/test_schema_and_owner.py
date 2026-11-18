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

    def test_backup_destination_oom_preserves_live_owner_and_cursor(self):
        """A failed backup write must not share the live source transaction."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            create_run(owner, run_id="retained", source="x")
            prior = owner.backup(self.backup_dir)
            cursor = owner.execute("SELECT run_id FROM runs ORDER BY run_id")
            original_connection = owner.conn
            real_connect = duckdb.connect

            class FailingDestination:
                def __init__(self, connection):
                    self.connection = connection

                def execute(self, query, *args, **kwargs):
                    if query.startswith("INSERT INTO"):
                        raise duckdb.OutOfMemoryException("injected destination write OOM")
                    return self.connection.execute(query, *args, **kwargs)

                def close(self):
                    self.connection.close()

            with patch("backend.tweet_intelligence.db_owner.duckdb.connect",
                       side_effect=lambda *a, **k: FailingDestination(real_connect(*a, **k))):
                with self.assertRaisesRegex(DatabaseBackupError, "destination write OOM"):
                    owner.backup(self.backup_dir)
            self.assertIs(owner.conn, original_connection)
            self.assertEqual(cursor.fetchall(), [("retained",)])
            self.assertEqual(owner.fetchone("SELECT count(*) FROM runs")[0], 1)
            create_run(owner, run_id="after-failure", source="x")
            self.assertEqual(owner.fetchone("SELECT count(*) FROM runs")[0], 2)
            self.assertTrue(prior.exists())
            self.assertEqual(list(self.backup_dir.glob(".tmp_backup_*")), [])
            recovered = owner.backup(self.backup_dir)
            self.assertTrue(recovered.exists())

    def test_stale_backup_attempt_directories_are_removed(self):
        """A killed attempt leaves a DuckDB spill directory, not just a file."""
        import os as _os
        from backend.tweet_intelligence.db_owner import DatabaseOwner as Owner

        stale_dir = self.backup_dir / ".tmp_backup_20200101_000000_000000.duckdb.tmp"
        stale_dir.mkdir(parents=True)
        (stale_dir / "block").write_bytes(b"spill")
        stale_file = self.backup_dir / ".tmp_batch_20200101_000000_000000_tweets_0.parquet"
        stale_file.write_bytes(b"batch")
        live_dir = self.backup_dir / ".tmp_backup_29990101_000000_000000.duckdb.tmp"
        live_dir.mkdir(parents=True)
        old = 1_000_000_000
        _os.utime(stale_dir, (old, old))
        _os.utime(stale_file, (old, old))

        Owner._remove_stale_attempts(self.backup_dir)

        self.assertFalse(stale_dir.exists())
        self.assertFalse(stale_file.exists())
        self.assertTrue(live_dir.exists())  # a live attempt must survive

    def test_backup_halves_batches_after_vector_oom_and_still_verifies(self):
        """A batch that cannot allocate halves instead of failing the whole snapshot."""
        from backend.tweet_intelligence import db_owner

        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            for index in range(20):
                owner.execute("INSERT INTO authors(author_id,platform,name) VALUES (?,?,?)",
                              [f"a{index:02d}", "x", f"Author {index}"])
            real_copy = db_owner._copy_batch
            sizes = []

            def flaky(connection, source, table, first, last, parquet):
                sizes.append((table, last - first + 1))
                if table == "authors" and len(sizes) == 1:
                    raise duckdb.OutOfMemoryException("injected vector allocation OOM")
                return real_copy(connection, source, table, first, last, parquet)

            with patch.object(db_owner, "_copy_batch", side_effect=flaky):
                backup = owner.backup(self.backup_dir)
            authors = [size for table, size in sizes if table == "authors"]
            self.assertEqual(authors[0], 8)
            self.assertEqual(authors[1], 4, "the failed 8-row batch must retry at half size")
            self.assertEqual(sum(authors), 28, "8 attempted + 20 rows retried as 5 batches of 4")
            with duckdb.connect(str(backup), read_only=True) as snapshot:
                self.assertEqual(snapshot.execute("SELECT count(*) FROM authors").fetchone()[0], 20)

    def test_backup_restores_the_memory_limit_after_a_failed_attempt(self):
        """A failed snapshot must never leave the live archive on the eviction limit."""
        from backend.tweet_intelligence import db_owner

        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            owner.execute("INSERT INTO authors(author_id,platform,name) VALUES ('a0','x','A')")

            def always_oom(connection, source, table, first, last, parquet):
                raise duckdb.OutOfMemoryException("injected vector allocation OOM")

            with patch.object(db_owner, "_copy_batch", side_effect=always_oom):
                with self.assertRaises(db_owner.DatabaseBackupError):
                    owner.backup(self.backup_dir)
            reported = owner.execute("SELECT current_setting('memory_limit')").fetchone()[0]
            self.assertGreater(float(reported.split()[0]), 100, f"archive left on {reported}")
            self.assertEqual([p.name for p in Path(self.backup_dir).iterdir()], [])

    def test_eviction_that_cannot_evict_still_restores_the_memory_limit(self):
        """DuckDB can apply the small limit and then fail to evict; the restore must still run."""
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()

            class LoweringFails:
                def __init__(self, connection):
                    self.connection = connection

                def execute(self, query, *args, **kwargs):
                    result = self.connection.execute(query, *args, **kwargs)
                    if "memory_limit='32MB'" in query:
                        raise duckdb.OutOfMemoryException("cannot evict pinned blocks")
                    return result

            real = owner._conn
            owner._conn = LoweringFails(real)
            try:
                owner.release_cached_blocks()
            finally:
                owner._conn = real
            reported = owner.execute("SELECT current_setting('memory_limit')").fetchone()[0]
            self.assertGreater(float(reported.split()[0]), 100, f"archive left on {reported}")

    def test_backup_keeps_one_source_snapshot_while_owner_writes(self):
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            owner.execute("INSERT INTO authors(author_id,platform,name) VALUES ('before','x','Before')")
            create_run(owner, run_id="before", source="x")
            real_connect = duckdb.connect
            wrote = []

            class ConcurrentDestination:
                def __init__(self, connection):
                    self.connection = connection

                def execute(self, query, *args, **kwargs):
                    if query.startswith("INSERT INTO") and not wrote:
                        create_run(owner, run_id="during-copy", source="x")
                        wrote.append(True)
                    return self.connection.execute(query, *args, **kwargs)

                def close(self):
                    self.connection.close()

            with patch("backend.tweet_intelligence.db_owner.duckdb.connect",
                       side_effect=lambda *a, **k: ConcurrentDestination(real_connect(*a, **k))):
                backup = owner.backup(self.backup_dir)
            self.assertTrue(wrote)
            self.assertEqual(owner.fetchone("SELECT count(*) FROM runs")[0], 2)
            with duckdb.connect(str(backup), read_only=True) as snapshot:
                self.assertEqual(snapshot.execute("SELECT run_id FROM runs").fetchall(), [("before",)])

    def test_backup_rejects_missing_source_rows_before_finalize(self):
        with DatabaseOwner(self.db_path) as owner:
            owner.init_schema()
            from backend.tweet_intelligence import repository, transcripts
            repository.upsert_transcript(owner, transcripts.build_transcript_payload(
                'source','en',False,[{'text':'Complete source','start':0,'duration':1}]), embed_if_missing=False)
            real_connect = duckdb.connect

            class MissingTranscriptDestination:
                def __init__(self, connection):
                    self.connection = connection

                def execute(self, query, *args, **kwargs):
                    if query.startswith('INSERT INTO "transcripts"'):
                        return self.connection
                    return self.connection.execute(query, *args, **kwargs)

                def close(self):
                    self.connection.close()

            def connect(*args, **kwargs):
                connection = real_connect(*args, **kwargs)
                if args and '.tmp_backup_' in str(args[0]) and not kwargs.get('read_only'):
                    return MissingTranscriptDestination(connection)
                return connection

            with patch('backend.tweet_intelligence.db_owner.duckdb.connect',side_effect=connect):
                with self.assertRaisesRegex(DatabaseBackupError, 'row count'):
                    owner.backup(self.backup_dir)
            self.assertEqual(owner.execute('SELECT COUNT(*) FROM transcripts').fetchone()[0],1)
            self.assertEqual(list(self.backup_dir.glob('backup_*.duckdb')),[])
            self.assertFalse((self.backup_dir/'last_verified_backup.json').exists())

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
