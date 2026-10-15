"""Ingestion free-space hysteresis; source retries stay outside the archive."""
from shutil import disk_usage
import threading
from pathlib import Path

STOP_BYTES = 512 * 1024 ** 2
RESUME_BYTES = 1024 ** 3
WARNING_BYTES = 5 * 1024 ** 3


class IngestionDiskUnavailable(RuntimeError):
    code = 'DISK_SPACE_UNAVAILABLE'


class LowDiskSpace(IngestionDiskUnavailable):
    code = 'LOW_DISK_SPACE'


class IngestionDiskGuard:
    def __init__(self, data_dir, config):
        self.data_dir = Path(data_dir)
        self.config = config
        self._lock = threading.Lock()

    def inspect(self):
        with self._lock:
            target = self.data_dir
            # Check the destination volume even before its directory exists.
            while not target.exists() and target != target.parent:
                target = target.parent
            try:
                free = disk_usage(target).free
            except OSError as exc:
                raise IngestionDiskUnavailable(f'Cannot measure archive free space: {exc}') from exc
            paused = self.config.load_settings().get('storage', {}).get('ingestion_paused_low_disk', False) is True
            blocked = free < (RESUME_BYTES if paused else STOP_BYTES)
            if blocked != paused:
                self.config.update_settings({'storage': {'ingestion_paused_low_disk': blocked}})
            return {'free_bytes': free, 'target_dir': str(self.data_dir),
                    'ingestion_paused': blocked,
                    'status': 'low_disk_space' if blocked else ('warning' if free < WARNING_BYTES else 'ok'),
                    'message': ('Ingestion paused: free at least 1 GiB, then retry retained source.' if blocked else
                                'Less than 5 GiB free on the archive drive.' if free < WARNING_BYTES else None)}

    def require_space(self):
        snapshot = self.inspect()
        if snapshot['ingestion_paused']:
            raise LowDiskSpace(snapshot['message'])
        return snapshot
