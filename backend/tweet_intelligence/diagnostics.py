"""Diagnostics module for Tweet Intelligence.

Implements Gate 19:
- Collects comprehensive diagnostic report (environment, disk space, port 3010 status,
  DuckDB tables with row counts, active runs, recent errors from runs and errors.log, outbox size).
- Sanitizes sensitive tokens, cookies, auth headers, and secrets before display or export.
- Exports diagnostics report to a clean local JSON file.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import platform
import re
import socket
import sys
from typing import Any, Dict, List, Optional

import duckdb

from backend.tweet_intelligence.db_owner import EXPECTED_TABLES, DatabaseOwner
from backend.tweet_intelligence.maintenance import check_disk_space
from backend.tweet_intelligence import repository

logger = logging.getLogger(__name__)

# Patterns for sanitizing sensitive credentials, cookies, and tokens
SENSITIVE_KEY_PATTERN = re.compile(
    r"(?i)(token|cookie|secret|password|auth|key|credential|session|bearer|api_key|ct0|twid)"
)
BEARER_PATTERN = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9_\-\.]+")
COOKIE_PATTERN = re.compile(r"(?i)(auth_token|ct0|twid|sessionid|kdt|token)=([^;\s&]+)")


def sanitize_value(val: Any) -> Any:
    """Recursively sanitize strings, dictionaries, and lists, redacting secrets."""
    if isinstance(val, str):
        # Redact Bearer tokens
        sanitized = BEARER_PATTERN.sub(r"\1[REDACTED]", val)
        # Redact known cookie patterns
        sanitized = COOKIE_PATTERN.sub(r"\1=[REDACTED]", sanitized)
        return sanitized
    elif isinstance(val, dict):
        sanitized_dict = {}
        for k, v in val.items():
            if SENSITIVE_KEY_PATTERN.search(str(k)):
                sanitized_dict[k] = "[REDACTED]"
            else:
                sanitized_dict[k] = sanitize_value(v)
        return sanitized_dict
    elif isinstance(val, list):
        return [sanitize_value(item) for item in val]
    return val


def check_port_status(host: str = "127.0.0.1", port: int = 3010) -> Dict[str, Any]:
    """Check if the given host/port is currently in use / listening."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.5)
    try:
        result = sock.connect_ex((host, port))
        is_listening = (result == 0)
        return {
            "host": host,
            "port": port,
            "is_listening": is_listening,
            "status": "listening" if is_listening else "free",
        }
    except Exception as exc:
        return {
            "host": host,
            "port": port,
            "is_listening": False,
            "status": f"error checking port: {exc}",
        }
    finally:
        sock.close()


def collect_diagnostic_report(
    db_owner: Optional[DatabaseOwner] = None,
    data_dir: Path | str = "data",
    errors_log_path: Path | str = "data/errors.log",
    staging_dir: Path | str = "data/staging",
    backup_dir: Path | str | None = None,
) -> Dict[str, Any]:
    """Collect full diagnostic report across environment, disk, port, database, and logs.

    Args:
        db_owner: Optional DatabaseOwner instance to query tables and runs.
        data_dir: Data directory path for disk and staging checks.
        errors_log_path: Path to emergency errors.log file.
        staging_dir: Directory used for staged batches / outbox items.

    Returns:
        Structured dictionary containing all diagnostic sections.
    """
    data_path = Path(data_dir).resolve()
    errors_path = Path(errors_log_path).resolve()
    staging_path = Path(staging_dir).resolve()

    # 1. Environment Details
    is_venv = (sys.prefix != getattr(sys, "base_prefix", sys.prefix))
    environment = {
        "os": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "architecture": platform.architecture()[0],
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "virtual_env": is_venv,
        "venv_path": sys.prefix if is_venv else None,
        "cwd": str(Path.cwd()),
    }

    # 2. Disk Space
    disk_info: Dict[str, Any] = {}
    try:
        disk_raw = check_disk_space(data_path, min_bytes=0)
        disk_info = {
            "target_dir": str(data_path),
            "total_bytes": disk_raw["total"],
            "used_bytes": disk_raw["used"],
            "free_bytes": disk_raw["free"],
            "free_mb": round(disk_raw["free"] / (1024 * 1024), 2),
            "free_gb": round(disk_raw["free"] / (1024 * 1024 * 1024), 2),
            "status": "ok" if disk_raw["free"] >= 50 * 1024 * 1024 else "low_disk_space",
        }
    except Exception as exc:
        disk_info = {
            "target_dir": str(data_path),
            "error": str(exc),
            "status": "error",
        }

    # 3. Port 3010 Status
    port_info = check_port_status("127.0.0.1", 3010)

    # 4. DuckDB Tables & Row Counts
    duckdb_tables: Dict[str, Any] = {}
    duckdb_resources: Dict[str, Any] = {}
    active_runs: List[Dict[str, Any]] = []
    latest_runs: List[Dict[str, Any]] = []
    recent_runs_errors: List[Dict[str, Any]] = []

    if db_owner is not None:
        try:
            names = ['memory_limit', 'threads', 'temp_directory', 'max_temp_directory_size']
            settings_row = db_owner.execute("SELECT current_setting('memory_limit'), current_setting('threads'), current_setting('temp_directory'), current_setting('max_temp_directory_size')").fetchone()
            duckdb_resources = dict(zip(names, settings_row))
            duckdb_resources['memory_by_tag'] = [
                {'tag': tag, 'memory_bytes': memory, 'temporary_bytes': temporary}
                for tag, memory, temporary in db_owner.execute(
                    'SELECT tag, memory_usage_bytes, temporary_storage_bytes FROM duckdb_memory()'
                ).fetchall()
                if memory or temporary
            ]
            for source in ('x', 'youtube'):
                latest = repository.get_latest_run(db_owner, source)
                if latest and not any(row['run_id'] == latest['run_id'] for row in latest_runs):
                    latest_runs.append({key: str(latest[key]) if isinstance(latest.get(key), datetime) else latest.get(key)
                                        for key in ('run_id', 'source', 'status', 'started_at', 'finished_at')})
            # Count rows in each table
            for tbl in sorted(EXPECTED_TABLES):
                try:
                    count_res = db_owner.execute(f"SELECT count(*) FROM {tbl}").fetchone()
                    duckdb_tables[tbl] = count_res[0] if count_res else 0
                except Exception as exc:
                    duckdb_tables[tbl] = f"error: {exc}"

            # Physical layout: updates append row groups, so a table can hold
            # several copies of its live rows. That is invisible in row counts
            # but it is what makes scans and snapshots run out of memory.
            duckdb_layout: Dict[str, Any] = {}
            for tbl in sorted(EXPECTED_TABLES):
                try:
                    row = db_owner.execute(
                        f"SELECT count(DISTINCT row_group_id), sum(count) FROM pragma_storage_info('{tbl}') "
                        "WHERE column_id = 0"
                    ).fetchone()
                    duckdb_layout[tbl] = {'row_groups': int(row[0] or 0), 'stored_rows': int(row[1] or 0)}
                except Exception as exc:
                    duckdb_layout[tbl] = f'error: {exc}'
            duckdb_resources['layout'] = duckdb_layout
            # The buffer pool's own usage is what an archive-wide read must fit
            # into; duckdb_memory() alone hides how close the pool is to its cap.
            try:
                used, limit = db_owner.execute(
                    "SELECT memory_usage, memory_limit FROM pragma_database_size()").fetchone()
                duckdb_resources['buffer_pool'] = {'used': used, 'limit': limit}
            except Exception as exc:
                duckdb_resources['buffer_pool'] = f'error: {exc}'

            # Query active / running jobs
            try:
                active_res = db_owner.execute(
                    "SELECT run_id, source, relevant_date, status, started_at, finished_at "
                    "FROM runs WHERE status IN ('running', 'needs_user') "
                    "OR (status = 'paused' AND json_exists(coverage, '$.collector_pause')) ORDER BY started_at DESC"
                ).fetchall()
                for r in active_res:
                    active_runs.append({
                        "run_id": r[0],
                        "source": r[1],
                        "relevant_date": str(r[2]),
                        "status": r[3],
                        "started_at": str(r[4]) if r[4] else None,
                        "finished_at": str(r[5]) if r[5] else None,
                    })
            except Exception as exc:
                logger.debug("Failed querying active runs: %s", exc)

            # Query recent errors from runs.errors JSON column
            try:
                err_res = db_owner.execute(
                    "SELECT run_id, source, relevant_date, errors, finished_at "
                    "FROM runs WHERE errors IS NOT NULL AND json_array_length(errors) > 0 "
                    "ORDER BY finished_at DESC NULLS LAST LIMIT 20"
                ).fetchall()
                for r in err_res:
                    errors_json = r[3]
                    parsed_errs = json.loads(errors_json) if isinstance(errors_json, str) else errors_json
                    recent_runs_errors.append({
                        "run_id": r[0],
                        "source": r[1],
                        "relevant_date": str(r[2]),
                        "errors": parsed_errs,
                        "finished_at": str(r[4]) if r[4] else None,
                    })
            except Exception as exc:
                logger.debug("Failed querying runs errors: %s", exc)
        except Exception as exc:
            duckdb_tables["_error"] = str(exc)
    else:
        duckdb_tables["_note"] = "DatabaseOwner not attached"

    # 5. Recent Errors from errors.log
    log_errors: List[str] = []
    if errors_path.is_file():
        try:
            with open(errors_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
                log_errors = [line.strip() for line in lines[-30:] if line.strip()]
        except Exception as exc:
            log_errors.append(f"Failed reading errors.log: {exc}")

    # 6. Outbox / Staging Size
    outbox_count = 0
    if staging_path.is_dir():
        try:
            outbox_count = len(list(staging_path.glob("*.json")))
        except Exception:
            outbox_count = 0

    backup_info = {'last_verified_at': None, 'path': None}
    backup_path = Path(backup_dir) if backup_dir is not None else data_path / 'backups'
    try:
        receipt = json.loads((backup_path / 'last_verified_backup.json').read_text(encoding='utf-8'))
        retained = Path(receipt['path'])
        if retained.parent.resolve() == backup_path.resolve() and retained.is_file() and retained.stat().st_size == receipt['size_bytes']:
            backup_info = {'last_verified_at': receipt['last_verified_at'], 'path': str(retained)}
    except (OSError, ValueError, KeyError, TypeError):
        pass

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": environment,
        "disk_space": disk_info,
        "backup": backup_info,
        "port_3010": port_info,
        "duckdb_tables": duckdb_tables,
        "duckdb_resources": duckdb_resources,
        "active_runs": active_runs,
        "latest_runs": latest_runs,
        "recent_errors": {
            "from_runs": recent_runs_errors,
            "from_errors_log": log_errors,
        },
        "outbox": {
            "staging_dir": str(staging_path),
            "pending_batches_count": outbox_count,
        },
    }

    return sanitize_value(report)


def export_diagnostics(
    report: Dict[str, Any],
    export_dir: Path | str = "data",
) -> Path:
    """Sanitize and write diagnostic report to a timestamped JSON file.

    Args:
        report: Diagnostic report dict.
        export_dir: Destination directory.

    Returns:
        Path to exported JSON file.
    """
    export_path = Path(export_dir).resolve()
    export_path.mkdir(parents=True, exist_ok=True)

    sanitized = sanitize_value(report)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    file_path = export_path / f"diagnostics_export_{timestamp}.json"

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(sanitized, f, indent=2, ensure_ascii=False)

    return file_path
