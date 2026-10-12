"""Safe database backup and resource maintenance module for Tweet Intelligence.

Implements Gate 22:
- Safe daily backup runner with read-only verification before pruning.
- Strict preservation of the sole verified backup (never pruned under any setting).
- Disk space preflight check with plain English reporting.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional

import duckdb

from backend.tweet_intelligence.db_owner import EXPECTED_TABLES, DatabaseBackupError, DatabaseOwner, record_verified_backup

logger = logging.getLogger(__name__)


class MaintenanceError(Exception):
    """Base exception for maintenance and resource safety errors."""
    pass


class InsufficientDiskSpaceError(MaintenanceError):
    """Raised when available disk space is below required threshold."""
    pass


class BackupVerificationError(MaintenanceError):
    """Raised when a backup database file fails read-only verification."""
    pass


def check_disk_space(
    target_path: Path | str,
    min_bytes: int = 50 * 1024 * 1024,  # 50 MB default safety buffer
) -> Dict[str, int]:
    """Check free disk space on the target path's drive.

    Args:
        target_path: Path to inspect.
        min_bytes: Minimum free bytes required.

    Returns:
        Dict with total, used, and free bytes.

    Raises:
        InsufficientDiskSpaceError: When available space is less than min_bytes.
    """
    path = Path(target_path).resolve()
    # If path doesn't exist yet, inspect its parent
    check_dir = path if path.exists() else path.parent
    if not check_dir.exists():
        check_dir = Path.cwd()

    try:
        usage = shutil.disk_usage(check_dir)
    except OSError as exc:
        raise MaintenanceError(f"Could not determine disk usage for '{check_dir}': {exc}") from exc

    disk_info = {
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
    }

    if usage.free < min_bytes:
        free_mb = usage.free / (1024 * 1024)
        min_mb = min_bytes / (1024 * 1024)
        raise InsufficientDiskSpaceError(
            f"Insufficient disk space on target drive '{check_dir}': "
            f"{usage.free} bytes free ({free_mb:.1f} MB), "
            f"{min_bytes} bytes required ({min_mb:.1f} MB)."
        )

    return disk_info


def verify_backup_file(backup_file: Path | str) -> bool:
    """Verify that a backup DuckDB file opens cleanly in read-only mode and has all 8 tables.

    Args:
        backup_file: Path to backup DuckDB file.

    Returns:
        True if backup passes verification.

    Raises:
        BackupVerificationError: If file is corrupted, unreadable, or missing expected tables.
    """
    path = Path(backup_file).resolve()
    if not path.is_file():
        raise BackupVerificationError(f"Backup file does not exist: '{path}'")

    try:
        conn = duckdb.connect(str(path), read_only=True)
        try:
            rows = conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
            ).fetchall()
            found_tables = [r[0] for r in rows]
            expected = sorted(EXPECTED_TABLES)

            if found_tables != expected:
                raise BackupVerificationError(
                    f"Backup verification failed for '{path}': "
                    f"expected 8 tables {expected}, got {len(found_tables)}: {found_tables}"
                )

            # Check that runs table is queryable
            conn.execute("SELECT count(*) FROM runs").fetchone()
            return True
        finally:
            conn.close()
    except Exception as exc:
        if isinstance(exc, BackupVerificationError):
            raise
        raise BackupVerificationError(f"Failed to verify backup file '{path}': {exc}") from exc


def prune_backups(
    backup_dir: Path | str,
    max_backups: int = 7,
    protected_backup: Path | None = None,
) -> List[Path]:
    """Prune older backups beyond max_backups, strictly preserving the sole verified backup.

    Gate 22 Rule: NEVER prunes the sole verified backup.
    If only one verified backup exists, it will NEVER be deleted even if max_backups <= 0.

    Args:
        backup_dir: Directory containing backups.
        max_backups: Number of recent backups to keep (clamped to >= 1).

    Returns:
        List of pruned backup file paths.
    """
    dir_path = Path(backup_dir).resolve()
    if not dir_path.is_dir():
        return []

    all_backups = [
        p for p in dir_path.glob("*.duckdb")
        if not p.name.startswith(".tmp_")
    ]
    if not all_backups:
        return []

    # Sort backups by mtime ascending (oldest first)
    all_backups.sort(key=lambda p: p.stat().st_mtime)

    # Gate 22 / X-014: keep_limit must be at least 1, never prune sole verified backup
    keep_limit = max(1, max_backups)
    if len(all_backups) <= keep_limit:
        return []

    verified = []
    for backup in all_backups:
        try:
            if verify_backup_file(backup):
                verified.append(backup)
        except BackupVerificationError as exc:
            logger.warning("Backup is not usable for retention: %s", exc)
    # File count and timestamps alone cannot prove a usable recovery copy.
    protected_backup = (protected_backup if protected_backup in verified
                        else verified[-1] if verified else None)
    candidates = [p for p in all_backups if p != protected_backup]
    to_prune = candidates[: len(all_backups) - keep_limit]
    pruned: List[Path] = []
    for old_backup in to_prune:
        try:
            old_backup.unlink(missing_ok=True)
            pruned.append(old_backup)
            logger.info("Pruned old backup: %s", old_backup.name)
        except OSError as exc:
            logger.warning("Failed to prune backup '%s': %s", old_backup, exc)

    return pruned


def run_daily_backup(
    target: DatabaseOwner | Path | str,
    backup_dir: Path | str = "data/backups",
    max_backups: int = 7,
    min_free_space: int = 50 * 1024 * 1024,
) -> Path:
    """Execute safe daily backup:
    1. Preflight disk space check.
    2. Checkpoint and safely copy database.
    3. Verify backup file opens read-only with full table integrity.
    4. Move to final backup destination.
    5. Prune older backups while strictly preserving sole verified backup.

    Args:
        target: DatabaseOwner instance, or Path/str to database file.
        backup_dir: Directory to store backup.
        max_backups: Maximum number of backups to keep (minimum 1).
        min_free_space: Minimum required free disk space in bytes.

    Returns:
        Path to newly created, verified backup file.
    """
    backup_path = Path(backup_dir).resolve()
    backup_path.mkdir(parents=True, exist_ok=True)

    # If DatabaseOwner instance provided, check disk space then delegate or run
    if isinstance(target, DatabaseOwner):
        canonical = getattr(target, "_canonical_path", str(getattr(target, "db_path", "")))
        source_path = Path(canonical)
        source_size = source_path.stat().st_size if source_path.exists() else 0
        required_space = max(min_free_space, source_size + (10 * 1024 * 1024))
        check_disk_space(backup_path, min_bytes=required_space)

        # DatabaseOwner.backup handles checkpoint, safe copy, read-only verification,
        # atomic finalize, and pruning with max(1, max_backups)
        try:
            return target.backup(backup_dir=backup_path, max_backups=max_backups)
        except DatabaseBackupError as exc:
            raise MaintenanceError(str(exc)) from exc

    # If Path / str provided
    source_path = Path(target).resolve()
    if not source_path.is_file():
        raise MaintenanceError(f"Database file does not exist: '{source_path}'")

    source_size = source_path.stat().st_size
    required_space = max(min_free_space, source_size + (10 * 1024 * 1024))
    check_disk_space(backup_path, min_bytes=required_space)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    temp_file = backup_path / f".tmp_backup_{timestamp}.duckdb"
    final_file = backup_path / f"backup_{timestamp}.duckdb"

    # Copy to temporary file
    try:
        shutil.copy2(source_path, temp_file)
    except OSError as exc:
        if temp_file.exists():
            temp_file.unlink(missing_ok=True)
        raise MaintenanceError(f"Failed to copy database file to '{temp_file}': {exc}") from exc

    # Verify temporary backup
    try:
        verify_backup_file(temp_file)
    except BackupVerificationError as exc:
        if temp_file.exists():
            temp_file.unlink(missing_ok=True)
        raise

    # Finalize backup atomically
    try:
        os.replace(temp_file, final_file)
    except OSError as exc:
        if temp_file.exists():
            temp_file.unlink(missing_ok=True)
        raise MaintenanceError(f"Failed to finalize backup to '{final_file}': {exc}") from exc

    record_verified_backup(final_file)

    # Prune older backups
    prune_backups(backup_path, max_backups=max_backups, protected_backup=final_file)

    return final_file
