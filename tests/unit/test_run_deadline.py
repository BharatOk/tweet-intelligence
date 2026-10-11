"""Core-side recovery stays independent of browser worker lifetime."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
import threading
import time
from backend.tweet_intelligence import scheduler, repository
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.config import ConfigManager

class TestRunDeadline(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.owner = DatabaseOwner(Path(self.folder.name) / "archive.duckdb")
        self.owner.init_schema()

    def tearDown(self):
        self.owner.close()
        self.folder.cleanup()

    def test_expired_x_run_fails_without_overwriting_other_runs(self):
        now = datetime.now(timezone.utc)
        for run_id, source, state, age in (
            ('lost-worker', 'x', 'running', 36),
            ('recent', 'x', 'running', 10),
            ('paused-x', 'x', 'paused', 60),
            ('completed-x', 'x', 'success', 60),
            ('youtube-running', 'youtube', 'running', 60),
        ):
            repository.create_run(self.owner, run_id=run_id, source=source, status=state)
            self.owner.execute('UPDATE runs SET started_at = ? WHERE run_id = ?', [now - timedelta(minutes=age), run_id])
        expired = scheduler.expire_overdue_x_runs(self.owner, now=now)
        self.assertEqual(expired, ['lost-worker'])
        run = repository.get_run(self.owner, 'lost-worker')
        self.assertEqual(run['status'], 'failed')
        self.assertEqual(run['stop_reason'], 'collector_deadline_exceeded')
        self.assertEqual(run['errors'][0]['code'], 'X_COLLECTOR_LOST')
        self.assertEqual(scheduler.expire_overdue_x_runs(self.owner, now=now), [])
        self.assertEqual(repository.get_run(self.owner, 'recent')['status'], 'running')
        self.assertEqual(repository.get_run(self.owner, 'paused-x')['status'], 'paused')
        self.assertEqual(repository.get_run(self.owner, 'completed-x')['status'], 'success')
        self.assertEqual(repository.get_run(self.owner, 'youtube-running')['status'], 'running')

    def test_watchdog_recovers_while_youtube_scheduler_is_busy(self):
        repository.create_run(self.owner, run_id='orphan', source='x', trigger='scheduled')
        self.owner.execute('UPDATE runs SET started_at = ? WHERE run_id = ?', [datetime.now(timezone.utc) - timedelta(minutes=36), 'orphan'])
        manager = scheduler.SchedulerManager(db_owner=self.owner, config=ConfigManager(Path(self.folder.name) / "settings.json"))
        busy = threading.Event()
        release = threading.Event()
        def blocked_youtube(_pipeline):
            busy.set()
            release.wait(3)
        manager.trigger_scheduled_youtube_if_due = blocked_youtube
        try:
            manager.start_background_runner(lambda: None, poll_interval_seconds=0.01)
            self.assertTrue(busy.wait(1))
            deadline = time.monotonic() + 1
            while repository.get_run(self.owner, 'orphan')['status'] == 'running' and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(repository.get_run(self.owner, 'orphan')['status'], 'failed')
            self.assertFalse(release.is_set())
        finally:
            release.set()
            manager.stop_background_runner()

