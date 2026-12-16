"""Windowless task launcher for Tweet Intelligence scheduled tasks.

Invoked via pythonw.exe (no console of its own). Runs the target command with
CREATE_NO_WINDOW so the target and every console child it spawns stay hidden,
waits for completion, and exits with the child's exit code.

Usage:
    pythonw.exe windowless_run.py <exe> [args...]
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000
MAX_LOG_BYTES = 512 * 1024


def _log_path() -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    log_dir = repo_root / "data" / "task-logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "windowless.log"
    try:
        if log_file.exists() and log_file.stat().st_size > MAX_LOG_BYTES:
            prev = log_dir / "windowless.log.prev"
            if prev.exists():
                prev.unlink()
            log_file.rename(prev)
    except OSError:
        pass
    return log_file


def main() -> int:
    if len(sys.argv) < 2:
        return 2
    cmd = sys.argv[1:]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        proc = subprocess.run(
            cmd,
            creationflags=CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            with _log_path().open("a", encoding="utf-8") as fh:
                out_tail = (proc.stdout or "").strip()[-400:].replace("\n", " ")
                err_tail = (proc.stderr or "").strip()[-400:].replace("\n", " ")
                fh.write(f"[{ts}] rc={proc.returncode} cmd={' '.join(cmd[:4])} out={out_tail} err={err_tail}\n")
        except OSError:
            pass
        return proc.returncode
    except OSError as exc:
        try:
            with _log_path().open("a", encoding="utf-8") as fh:
                fh.write(f"[{ts}] rc=1 OSError={exc} cmd={' '.join(cmd[:4])}\n")
        except OSError:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
