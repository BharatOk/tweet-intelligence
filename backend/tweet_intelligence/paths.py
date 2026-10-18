"""One installation selects one archive, independent of the launch cwd."""
import json
import os
from pathlib import Path
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
def installation_data_dir(project_root=None):
    root = Path(project_root) if project_root is not None else PROJECT_ROOT
    pointer = root / 'config' / 'installation.json'
    try:
        value = json.loads(pointer.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return root / 'data'
    if not isinstance(value, dict) or not isinstance(value.get('data_dir'), str) or not value['data_dir'].strip():
        raise ValueError(f'Invalid installation data directory in {pointer}; no default archive was selected.')
    target = Path(value['data_dir'])
    target = (target if target.is_absolute() else root / target).resolve()
    if not (target / 'tweet_intelligence.duckdb').is_file():
        raise ValueError(f'Configured archive is unavailable at {target}; no default archive was selected.')
    return target


def configure_data_directory(data_dir, project_root=None):
    """Select an already initialized archive without modifying its data/settings."""
    root = Path(project_root) if project_root is not None else PROJECT_ROOT
    target = Path(data_dir)
    target = (target if target.is_absolute() else root / target).resolve()
    if not (target / 'tweet_intelligence.duckdb').is_file():
        raise ValueError('Initialize the requested archive before selecting it.')
    directory = root / 'config'
    directory.mkdir(parents=True, exist_ok=True)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory,
                                         prefix='.installation-', suffix='.tmp', delete=False) as stream:
            pending = Path(stream.name)
            json.dump({'data_dir': str(target)}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, directory / 'installation.json')
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    return target


DATA_DIR = installation_data_dir()
DB_PATH = DATA_DIR / 'tweet_intelligence.duckdb'


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path
