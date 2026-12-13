"""Authoritative DuckDB database connection owner for Tweet Intelligence.

Ensures single-process ownership, thread-safe query execution, exactly 8 persistent tables,
atomic checkpoints, and verified backup copies with safe pruning rules.
"""

import logging
from contextlib import contextmanager
from datetime import datetime, timezone
import os
import json
from pathlib import Path
import shutil
import threading
import time
from typing import Any, List, Optional, Set, Tuple

import duckdb
from .paths import DB_PATH

logger = logging.getLogger("tweet_intelligence.db_owner")


def record_verified_backup(path: Path) -> None:
    """Persist verification evidence only after the verified copy is finalized."""
    receipt = path.parent / 'last_verified_backup.json'
    temporary = path.parent / f'.{path.stem}.receipt.tmp'
    try:
        temporary.write_text(json.dumps({'path': str(path), 'last_verified_at': datetime.now(timezone.utc).isoformat(),
                                         'size_bytes': path.stat().st_size}), encoding='utf-8')
        os.replace(temporary, receipt)
    except OSError as exc:
        raise DatabaseBackupError(f'Verified backup retained, but could not save its receipt: {exc}') from exc
    finally:
        temporary.unlink(missing_ok=True)


EXPECTED_TABLES = (
    "articles",
    "authors",
    "runs",
    "threads",
    "transcripts",
    "tweets",
    "videos",
    "youtube_channels",
)

# The smallest free space the archive is allowed to operate in (the documented
# resume floor). A backup reserves it rather than spending it.
RESUME_FLOOR_BYTES = 1024 ** 3
# Retained backups are capped at three times the archive they protect, with a
# floor so a small archive still keeps a few copies.
BACKUP_SIZE_FLOOR_BYTES = 2 * 1024 ** 3

# A snapshot and the LLM queue both need most of the 256MB archive budget, and
# the vector-heavy tables are large enough that overlapping them fails the
# allocation. Heavy archive work takes this lock so the two never collide.
HEAVY_WORK = threading.Lock()


class DatabaseError(Exception):
    """Base exception for database errors."""
    pass


class DatabaseLockError(DatabaseError):
    """Exception raised when database is already locked by another owner or process."""
    pass


class DatabaseBackupError(DatabaseError):
    """Exception raised during backup creation, verification, or pruning."""
    pass


class _LockedResult:
    """Thread-safe wrapper around DuckDB cursor maintaining RLock across fetches."""

    def __init__(self, conn: Any, lock: threading.RLock, query: str, parameters: Optional[Any] = None):
        self._conn = conn
        self._lock = lock
        self._closed = False
        with self._lock:
            self._cursor = self._conn.cursor()
            try:
                if parameters is not None:
                    self._cursor.execute(query, parameters)
                else:
                    self._cursor.execute(query)
            except BaseException:
                # The partially built object is still collected by __del__;
                # mark it closed so the failed cursor is released exactly once.
                self._closed = True
                self._cursor.close()
                raise
            self._description = getattr(self._cursor, "description", None)

    def fetchall(self) -> List[Tuple]:
        with self._lock:
            try:
                return self._cursor.fetchall()
            finally:
                # A fetched result is done. Closing it here releases the blocks
                # it pinned in the buffer pool; leaving them pinned made every
                # later read fail to allocate on an archive-sized database.
                self.close()

    def fetchone(self) -> Optional[Tuple]:
        with self._lock:
            return self._cursor.fetchone()

    def fetchmany(self, size: int = 1) -> List[Tuple]:
        with self._lock:
            return self._cursor.fetchmany(size)

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._cursor.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    @property
    def description(self) -> Any:
        return self._description

    def __iter__(self):
        return iter(self.fetchall())

    def __getattr__(self, name: str) -> Any:
        return getattr(self._cursor, name)


def _pool_bytes(value: Any) -> Optional[int]:
    """Turn pragma_database_size()'s memory_usage into bytes.

    This DuckDB build reports a formatted string ('66.2 MiB'), so comparing the
    raw value to a byte count would raise instead of measuring the pool.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    parts = str(value).split()
    try:
        number = float(parts[0])
    except (ValueError, IndexError):
        return None
    unit = parts[1] if len(parts) > 1 else 'B'
    return int(number * {'B': 1, 'KiB': 1024, 'MiB': 1024 ** 2, 'GiB': 1024 ** 3}.get(unit, 1))


def _copy_batch(connection: Any, source: str, table: str, first: int, last: int, parquet: str) -> None:
    """Export one rowid range of a table as parquet, keeping nested vectors native.

    A range reads only the rows it covers. Filtering on natural keys instead
    makes DuckDB scan the whole table for every batch, which pins the entire
    vector-heavy table in the buffer pool and runs out of memory at archive
    scale even at one row per batch.

    `parquet` is the already-quoted SQL string literal of the destination file.
    """
    quote = lambda value: '"' + value.replace('"', '""') + '"'
    connection.execute(
        f'COPY (SELECT * FROM {quote(source)}.{quote(table)} WHERE rowid BETWEEN ? AND ?) '
        f'TO {parquet} (FORMAT PARQUET)', [first, last])


class DatabaseOwner:
    """Single authoritative DuckDB connection owner."""

    _registry_lock = threading.Lock()
    _active_db_paths: Set[str] = set()

    def __init__(self, db_path: Path | str = DB_PATH):
        self._lock = threading.RLock()
        self._conn: Optional[duckdb.DuckDBPyConnection] = None

        if str(db_path) == ":memory:":
            self.db_path = Path(":memory:")
            self._canonical_path = ":memory:"
        else:
            self.db_path = Path(db_path)
            self._canonical_path = str(self.db_path.resolve())

        # Guard against multiple DatabaseOwner instances in the same process
        if self._canonical_path != ":memory:":
            with DatabaseOwner._registry_lock:
                if self._canonical_path in DatabaseOwner._active_db_paths:
                    raise DatabaseLockError(
                        f"Database '{self._canonical_path}' is already open by an active DatabaseOwner in this process."
                    )

        # Ensure parent directory exists for file-backed database
        # 512MB restored (Wave 3A step-down measured and rejected): at 256MB
        # live youtube/all search OOMs ("failed to allocate 16.0 MiB
        # (232.2/244.1 MiB used)", 2026-12-13); at 384MB concurrent X+YouTube
        # batch commits OOM ("366.1/366.2 MiB used") because BASE_TABLE cache
        # grows to ~345MB of the 366MiB pool, leaving <20MB working headroom.
        # 512MB is the proven-stable level at this archive size (2026-11-18
        # cold-build OOM history: docs/INDEX-OOM-EVIDENCE.txt). The Wave 3A
        # RAM win comes from float16 vectors + interned tokens instead.
        self._connection_config = {'memory_limit': '512MB', 'threads': 2, 'max_temp_directory_size': '256MB'}
        if self._canonical_path != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection_config['temp_directory'] = str(self.db_path.resolve().parent / 'tmp')

        try:
            # DuckDB opens in read-write mode by default (read_only=False)
            self._conn = duckdb.connect(database=self._canonical_path, read_only=False, config=self._connection_config)
        except (duckdb.IOException, duckdb.Error, Exception) as exc:
            msg = str(exc).lower()
            if "used by another process" in msg or "lock" in msg or "conflict" in msg or isinstance(exc, duckdb.IOException):
                raise DatabaseLockError(
                    f"Database '{self._canonical_path}' is locked by another process: {exc}"
                ) from exc
            raise DatabaseError(f"Failed to connect to database '{self._canonical_path}': {exc}") from exc

        if self._canonical_path != ":memory:":
            with DatabaseOwner._registry_lock:
                DatabaseOwner._active_db_paths.add(self._canonical_path)

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        if self._conn is None:
            raise DatabaseError("Database connection is closed.")
        return self._conn

    @property
    def connection(self) -> duckdb.DuckDBPyConnection:
        return self.conn

    @property
    def lock(self) -> threading.Lock:
        return self._lock

    def execute(self, query: str, parameters: Optional[Any] = None) -> Any:
        """Thread-safe query execution returning _LockedResult maintaining lock during fetch."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            return _LockedResult(self._conn, self._lock, query, parameters)

    def fetchall(self, query: str, parameters: Optional[Any] = None) -> List[Tuple]:
        """Thread-safe query fetchall."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            if parameters is not None:
                return self._conn.execute(query, parameters).fetchall()
            return self._conn.execute(query).fetchall()

    def fetchone(self, query: str, parameters: Optional[Any] = None) -> Optional[Tuple]:
        """Thread-safe query fetchone."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            if parameters is not None:
                return self._conn.execute(query, parameters).fetchone()
            return self._conn.execute(query).fetchone()

    @contextmanager
    def transaction(self):
        """Thread-safe context manager for queries."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            yield self._conn

    def init_schema(self, schema_path: Optional[Path | str] = None) -> None:
        """Execute schema.sql DDL and assert that exactly 8 tables exist."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            tables = self.get_table_names()
            expected = sorted(EXPECTED_TABLES)
            if tables == expected:
                self._conn.execute("ALTER TABLE videos ADD COLUMN IF NOT EXISTS content_kind VARCHAR")
                for table in ("videos", "youtube_channels"):
                    self._conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS retry_attempts INTEGER DEFAULT 0")
                    self._conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS retry_after TIMESTAMPTZ")
                return

        if schema_path is None:
            schema_file = Path(__file__).parent / "sql" / "schema.sql"
        else:
            schema_file = Path(schema_path)

        if not schema_file.exists():
            raise DatabaseError(f"Schema file '{schema_file}' does not exist.")

        with open(schema_file, "r", encoding="utf-8") as f:
            ddl = f.read()

        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            self._conn.execute(ddl)

        tables = self.get_table_names()
        expected = sorted(EXPECTED_TABLES)
        if tables != expected:
            raise DatabaseError(
                f"Schema initialization error: expected exactly 8 tables {expected}, "
                f"but found {len(tables)}: {tables}"
            )

    def get_table_names(self) -> List[str]:
        """Return list of user table names in the 'main' schema, ordered alphabetically."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            rows = self._conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' AND table_catalog = current_database() ORDER BY table_name"
            ).fetchall()
            return [r[0] for r in rows]

    def checkpoint(self) -> None:
        """Execute CHECKPOINT on active connection to flush WAL."""
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            self._conn.execute("CHECKPOINT")

    def release_cached_blocks(self) -> None:
        """Evict cached archive blocks before an archive-wide read.

        This DuckDB build has no shrink pragma; lowering and restoring
        ``memory_limit`` is the supported eviction. It deliberately runs outside
        any transaction: a failed statement aborts a transaction, and an aborted
        restore would leave the live archive on the tiny limit.
        """
        limit = self._connection_config.get('memory_limit', '256MB')
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            try:
                before = _pool_bytes(self._conn.execute(
                    "SELECT memory_usage FROM pragma_database_size()").fetchone()[0])
            except duckdb.Error:
                before = None
            failure = None
            try:
                self._conn.execute("SET memory_limit='32MB'")
            except duckdb.Error as exc:
                failure = exc  # cannot go below current usage; nothing was evicted
            finally:
                # DuckDB can apply the new limit and then fail to evict; the
                # restore must run either way or the archive stays on 32MB.
                self._conn.execute(f"SET memory_limit='{limit}'")
            after = _pool_bytes(self._conn.execute(
                "SELECT memory_usage FROM pragma_database_size()").fetchone()[0])
            if (before is not None and after is not None
                    and before > 96 * 1024 * 1024 and before - after < 8 * 1024 * 1024):
                # A full pool that cannot be freed is what OOMs the archive-wide
                # reads below; at the floor, freeing nothing is the normal case.
                logger.warning("evict could not free the pool (%s -> %s): %s", before, after,
                               str(failure)[:200] if failure else "blocks still pinned")

    def release_cached_blocks_if_full(self, threshold: float = 0.75) -> bool:
        """Evict cached blocks only when the pool is crowding the ceiling.

        Safe to call after heavy ingest/sync batches: below the threshold it is
        a single pragma read and a no-op; at/above it, eviction returns unused
        blocks to DuckDB so the next archive-wide read has headroom. Returns
        True when an eviction ran. Never raises for a measurement failure.
        """
        try:
            with self._lock:
                if self._conn is None:
                    return False
                used_s, limit_s = self._conn.execute(
                    "SELECT memory_usage, memory_limit FROM pragma_database_size()").fetchone()
            used, limit = _pool_bytes(used_s), _pool_bytes(limit_s)
        except Exception:
            return False
        if not used or not limit or used < limit * threshold:
            return False
        self.release_cached_blocks()
        return True

    def _write_snapshot(self, backup_path: Path, temp_backup_file: Path, timestamp: str) -> Dict[str, int]:
        """Write one complete, consistent snapshot into ``temp_backup_file``.

        A statement that cannot allocate aborts the whole read transaction, so a
        batch is never retried in place. The attempt is discarded and restarted
        from a fresh snapshot with half the batch size; failing at one row still
        fails the snapshot, so a copy can never silently lose rows.
        """
        size = 8
        while True:
            self.release_cached_blocks()
            try:
                return self._copy_snapshot(backup_path, temp_backup_file, timestamp, size)
            except duckdb.OutOfMemoryException as exc:
                self._discard_snapshot(backup_path, temp_backup_file, timestamp)
                if size == 1:
                    raise DatabaseBackupError(f'Snapshot failed; prior backups retained: {exc}') from exc
                size //= 2

    def _discard_snapshot(self, backup_path: Path, temp_backup_file: Path, timestamp: str) -> None:
        temp_backup_file.unlink(missing_ok=True)
        Path(str(temp_backup_file) + '.wal').unlink(missing_ok=True)
        for leftover in backup_path.glob(f'.tmp_batch_{timestamp}_*'):
            leftover.unlink(missing_ok=True)

    @staticmethod
    def _remove_stale_attempts(backup_path: Path, older_than_seconds: int = 3600) -> None:
        """Delete abandoned snapshot files from interrupted runs.

        A killed Core leaves a partial copy of the whole archive behind; one
        such leftover per crash eventually fills the disk and then every backup
        fails its space preflight. Only files this module creates are removed,
        and only once they are old enough not to belong to a live attempt.

        DuckDB spills into a directory named after the copy target, so a stale
        attempt can be a directory, not only a file.
        """
        cutoff = time.time() - older_than_seconds
        for pattern in ('.tmp_backup_*', '.tmp_batch_*'):
            for leftover in backup_path.glob(pattern):
                try:
                    if leftover.stat().st_mtime >= cutoff:
                        continue
                    if leftover.is_dir():
                        shutil.rmtree(leftover, ignore_errors=True)
                    else:
                        leftover.unlink(missing_ok=True)
                except OSError:
                    pass

    def _copy_snapshot(self, backup_path: Path, temp_backup_file: Path, timestamp: str, size: int) -> Dict[str, int]:
        quote = lambda value: '"' + value.replace('"', '""') + '"'
        with self._lock:
            if self._conn is None:
                raise DatabaseError("Database connection is closed.")
            snapshot_conn = self._conn.cursor()
        transaction_open = False
        snapshot_complete = False
        expected_counts: Dict[str, int] = {}
        destination = None
        try:
            snapshot_conn.execute('BEGIN TRANSACTION')
            transaction_open = True
            source = snapshot_conn.execute('SELECT current_database()').fetchone()[0]
            keys = snapshot_conn.execute("SELECT table_name,constraint_column_names FROM duckdb_constraints() WHERE database_name=? AND constraint_type='PRIMARY KEY' ORDER BY table_name", [source]).fetchall()
            if [table for table, _ in keys] != sorted(EXPECTED_TABLES):
                raise DatabaseBackupError('Snapshot requires all eight archive natural keys.')
            schema = snapshot_conn.execute("SELECT sql FROM duckdb_tables() WHERE database_name=? AND schema_name='main' ORDER BY table_name", [source]).fetchall()
            # The source transaction is read-only. Destination commits and any
            # rollback failure belong to a separate database instance, so they
            # cannot invalidate the live archive or accumulate one huge write.
            destination = duckdb.connect(str(temp_backup_file), config={
                'memory_limit': self._connection_config['memory_limit'], 'threads': 1, 'max_temp_directory_size': '256MB',
                'wal_autocheckpoint': '1GB'})
            for (ddl,) in schema:
                destination.execute(ddl)
            for table, _columns in keys:
                # rowid bounds bound every read to its own rows: a range copy
                # streams one small slice instead of scanning the whole table.
                low, high = snapshot_conn.execute(
                    f'SELECT min(rowid), max(rowid) FROM {quote(source)}.{quote(table)}').fetchone()
                expected_counts[table] = snapshot_conn.execute(
                    f'SELECT count(*) FROM {quote(source)}.{quote(table)}').fetchone()[0]
                start = low if low is not None else 1
                end_limit = high if high is not None else 0
                while start <= end_limit:
                    stop = min(start + size - 1, end_limit)
                    batch_file = backup_path / f'.tmp_batch_{timestamp}_{table}_{start}.parquet'
                    parquet = "'" + str(batch_file).replace("'", "''") + "'"
                    _copy_batch(snapshot_conn, source, table, start, stop, parquet)
                    destination.execute(f'INSERT INTO {quote(table)} SELECT * FROM read_parquet({parquet})')
                    # Checkpoint after the insert releases its vector buffers,
                    # rather than inside its automatic checkpoint at commit.
                    destination.execute('CHECKPOINT')
                    batch_file.unlink()
                    start = stop + 1
            snapshot_conn.execute('COMMIT')
            transaction_open = False
            destination.execute('CHECKPOINT')
            snapshot_complete = True
            return expected_counts
        finally:
            if transaction_open:
                try: snapshot_conn.execute('ROLLBACK')
                except duckdb.Error: pass
            snapshot_conn.close()
            if destination is not None:
                destination.close()
            if not snapshot_complete:
                self._discard_snapshot(backup_path, temp_backup_file, timestamp)

    def backup(self, backup_dir: Path | str, max_backups: int = 7) -> Path:
        """Create a safe copy of the database file in backup_dir, verify it, and prune older copies.

        - Copies a consistent source transaction without closing the live connection.
        - Checks available disk space before copying.
        - Creates copy in backup_dir.
        - Opens backup copy in read-only mode to verify all 8 tables and SELECT count(*) FROM runs.
        - Prunes older backups beyond max_backups, but NEVER prunes the sole verified backup.
        """
        if self._canonical_path == ":memory:":
            raise DatabaseBackupError("Cannot file-backup an in-memory database.")

        backup_path = Path(backup_dir).resolve()
        backup_path.mkdir(parents=True, exist_ok=True)

        source_file = Path(self._canonical_path)
        if not source_file.exists():
            raise DatabaseBackupError(f"Source database file '{source_file}' does not exist on disk.")

        source_size = source_file.stat().st_size

        # Check disk space in destination directory
        try:
            usage = shutil.disk_usage(backup_path)
            # A backup must never consume the headroom the live archive needs to
            # keep writing: the resume floor is the smallest free space the
            # archive is allowed to operate in, so it is reserved, not spent.
            required_space = source_size + RESUME_FLOOR_BYTES
            if usage.free < required_space:
                raise DatabaseBackupError(
                    f"Insufficient disk space for backup in '{backup_path}': "
                    f"{usage.free} bytes free, {required_space} bytes required."
                )
        except OSError as exc:
            raise DatabaseBackupError(f"Could not determine disk usage for '{backup_path}': {exc}") from exc

        # Create a new candidate snapshot
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        temp_backup_file = backup_path / f".tmp_backup_{timestamp}.duckdb"
        final_backup_file = backup_path / f"backup_{timestamp}.duckdb"
        self._remove_stale_attempts(backup_path)

        # A cursor is a connection owned by this same Core process. Its read
        # transaction preserves one source snapshot while normal owner writes
        # continue; closing/reopening the archive is never necessary.
        try:
            with HEAVY_WORK:
                expected_counts = self._write_snapshot(backup_path, temp_backup_file, timestamp)
        except DatabaseBackupError:
            raise
        except Exception as exc:
            raise DatabaseBackupError(f'Snapshot failed; prior backups retained: {exc}') from exc

        # Verify backup copy in read-only mode
        try:
            chk_conn = duckdb.connect(str(temp_backup_file), read_only=True)
            try:
                rows = chk_conn.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' AND table_catalog = current_database() ORDER BY table_name"
                ).fetchall()
                chk_tables = [r[0] for r in rows]
                expected = sorted(EXPECTED_TABLES)
                if chk_tables != expected:
                    raise DatabaseBackupError(
                        f"Backup verification failed: expected tables {expected}, got {chk_tables}"
                    )
                for table in EXPECTED_TABLES:
                    actual_count = chk_conn.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
                    if actual_count != expected_counts[table]:
                        raise DatabaseBackupError(
                            f"Backup verification row count mismatch for {table}: "
                            f"expected {expected_counts[table]}, got {actual_count}"
                        )
            finally:
                chk_conn.close()
        except Exception as exc:
            if temp_backup_file.exists():
                try:
                    temp_backup_file.unlink()
                except OSError:
                    pass
            raise DatabaseBackupError(f"Backup verification failed: {exc}") from exc

        # Move temporary backup to final filename
        try:
            os.replace(temp_backup_file, final_backup_file)
        except OSError as exc:
            if temp_backup_file.exists():
                try:
                    temp_backup_file.unlink()
                except OSError:
                    pass
            raise DatabaseBackupError(f"Failed to finalize backup file: {exc}") from exc

        record_verified_backup(final_backup_file)

        # Prune older backups. Retention is bounded by count AND by total size.
        # The archive grows, so a count-only limit silently becomes gigabytes of
        # copies on a laptop that must keep room for the live database; the new
        # backup is never a candidate, so at least one verified copy always stays.
        all_backups = sorted(
            [p for p in backup_path.glob("*.duckdb") if not p.name.startswith(".tmp_") and p != final_backup_file],
            key=lambda p: p.stat().st_mtime,
        )

        keep_limit = max(1, max_backups)
        size_budget = max(source_size * 3, BACKUP_SIZE_FLOOR_BYTES)
        retained_bytes = final_backup_file.stat().st_size + sum(p.stat().st_size for p in all_backups)
        while all_backups and (len(all_backups) + 1 > keep_limit or retained_bytes > size_budget):
            oldest = all_backups.pop(0)
            try:
                retained_bytes -= oldest.stat().st_size
            except OSError:
                pass
            try:
                oldest.unlink(missing_ok=True)
            except OSError:
                pass

        return final_backup_file

    def close(self) -> None:
        """Close connection and release process lock."""
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None

        if self._canonical_path != ":memory:":
            with DatabaseOwner._registry_lock:
                DatabaseOwner._active_db_paths.discard(self._canonical_path)

    def __enter__(self) -> "DatabaseOwner":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
