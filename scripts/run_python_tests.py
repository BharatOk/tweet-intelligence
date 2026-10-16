"""Run the repository Python suite from any working directory; zero tests is failure."""
from pathlib import Path
import sys
import unittest


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    suite = unittest.TestLoader().discover(str(root / 'tests'), top_level_dir=str(root))
    count = suite.countTestCases()
    if not count:
        print('FAIL: No Python tests were discovered.', file=sys.stderr)
        return 2
    print(f'Collected {count} Python tests.', flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
