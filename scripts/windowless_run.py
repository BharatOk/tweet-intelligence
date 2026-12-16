"""Windowless task launcher for Tweet Intelligence scheduled tasks.

Invoked via pythonw.exe (no console of its own). Runs the target command with
CREATE_NO_WINDOW so the target and every console child it spawns stay hidden,
waits for completion, and exits with the child's exit code.

Usage:
    pythonw.exe windowless_run.py <exe> [args...]
"""
from __future__ import annotations

import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000


def main() -> int:
    if len(sys.argv) < 2:
        return 2
    cmd = sys.argv[1:]
    try:
        proc = subprocess.run(
            cmd,
            creationflags=CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return proc.returncode
    except OSError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
