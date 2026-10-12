"""Tweet Intelligence package."""

import os

# Match the two-core runtime budget before NumPy initializes its BLAS pool.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

__version__ = "0.1.0"
