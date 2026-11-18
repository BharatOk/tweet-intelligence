"""Tweet Intelligence package."""

import importlib.util
import os
import sys

# Match the two-core runtime budget before NumPy initializes its BLAS pool.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

# duckdb-python probes `import pandas` (and `pyarrow`) while converting every
# parameter value it binds. Neither is a dependency here, so each probe walks
# sys.path and stats the filesystem: a 384-dimension embedding write spent
# ~200 ms failing to import a library it never uses, and one test fixture cost
# 20 s. A None entry in sys.modules is CPython's own negative import cache - the
# same ImportError, without the search. Only set when the module is really
# absent, so installing pandas later still just works.
for _absent in ("pandas", "pyarrow"):
    if _absent not in sys.modules:
        try:
            _missing = importlib.util.find_spec(_absent) is None
        except (ImportError, ValueError):  # a half-initialized parent package
            _missing = False
        if _missing:
            sys.modules[_absent] = None
del _absent

__version__ = "0.1.0"
