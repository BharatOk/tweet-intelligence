"""Run actual local tests without claiming installed release acceptance.

Live evidence and unfinished features/gates are maintained in docs/RELEASE-GATES.md
and docs/LIVE-INTERACTION-CHECKS.md. This command never overwrites that evidence or
ACCEPTANCE_REPORT.md, and never opens the production archive.
"""
from pathlib import Path
import argparse
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("backend", "frontend", "all"),
                        help="Execute the selected local test suite; not a live release gate.")
    args = parser.parse_args(argv)
    if not args.suite:
        print("NOTRUN: no tests were executed. Select --suite backend, frontend, or all.")
        print("Release scope: docs/RELEASE-GATES.md; installed evidence: docs/LIVE-INTERACTION-CHECKS.md")
        return 2

    commands = []
    if args.suite in ("backend", "all"):
        for group in ("unit", "stress"):
            commands.append((f"backend {group}", [sys.executable, "-m", "unittest", "discover", "-s", f"tests/{group}", "-t", ".", "-p", "test_*.py"]))
        # Root tests run separately; avoid carrying model/native allocations
        # across the unit, stress and source-boundary suites on this 8GB machine.
        root_tests = [f"tests.{path.stem}" for path in sorted((PROJECT_ROOT / "tests").glob("test_*.py"))]
        if root_tests:
            commands.append(("backend root", [sys.executable, "-m", "unittest", *root_tests]))
    if args.suite in ("frontend", "all"):
        commands.append(("frontend", ["node", "node_modules/vitest/vitest.mjs", "run", "--config", "config/vite.config.ts", "--maxWorkers", "1", "--no-file-parallelism"]))
    failed = False
    for name, command in commands:
        print(f"RUNNING local {name} tests: {command}", flush=True)
        try:
            result = subprocess.run(command, cwd=PROJECT_ROOT, check=False)
        except OSError as exc:
            print(f"NOTRUN local {name}: {exc}", flush=True)
            failed = True
            continue
        status = "PASS" if result.returncode == 0 else "FAIL"
        print(f"{status} local {name}; actual exit={result.returncode}", flush=True)
        failed = failed or result.returncode != 0
    print("Installed behavior, reboot, source exceptions and remaining release gates are not certified by local tests.", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
