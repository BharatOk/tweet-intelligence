"""Default runtime paths belong to this installation, never the launch cwd."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / 'data'
DB_PATH = DATA_DIR / 'tweet_intelligence.duckdb'


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path
