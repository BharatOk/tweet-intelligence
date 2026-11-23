"""D-101: a silent collector stall must be notified and paused, never left 'running'.

Live case (2026-11-22 run_20261122_224527_614312): 39 records committed, then no
progress for 3+ minutes while Core still reported status=running and errors=[].
The 15s network heartbeat only proves the worker is alive, not that capture is
advancing, so the observer must watch committed progress counters in Core.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import tempfile
import threading
import time
import unittest

from backend.tweet_intelligence import repository, scheduler
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestXProgressStall(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.owner = DatabaseOwner(Path(self.folder.name) / "archive.duckdb")
        self.owner.init_schema()
        self.now = datetime.now(timezone.utc)

    def tearDown(self):
        self.owner.close()
        self.folder.cleanup()

    def _run(self, run_id, **kwargs):
        defaults = dict(run_id=run_id, source='x', trigger='manual',
                        started_at=self.now - timedelta(minutes=10))
        defaults.update(kwargs)
        return repository.create_run(self.owner, **defaults)

    def _watch(self, run_id, records, minutes_ago, reported=False):
        run = repository.get_run(self.owner, run_id)
        coverage = dict(run.get('coverage') or {})
        coverage['progress_watch'] = {
            'records_processed': records,
            'last_progress_at': (self.now - timedelta(minutes=minutes_ago)).isoformat(),
            'stall_reported': reported,
        }
        repository.update_run_status(self.owner, run_id, run['status'], coverage=coverage)

    def test_no_progress_reports_miss_and_pauses_without_stopping(self):
        self._run('stalled', counts={'records_processed': 39, 'saved': 34, 'updated': 5})
        self._watch('stalled', 39, 5)

        flagged = scheduler.detect_stalled_x_runs(self.owner, now=self.now, stall_seconds=180)

        self.assertEqual(flagged, ['stalled'])
        run = repository.get_run(self.owner, 'stalled')
        self.assertEqual(run['status'], 'paused')          # pause, not stop
        self.assertIsNone(run.get('stop_reason'))
        self.assertIsNone(run.get('finished_at'))
        self.assertEqual(run['counts']['records_processed'], 39)  # cursor/counts retained
        pause = run['coverage']['collector_pause']
        self.assertEqual(pause['reason'], 'progress_stalled')
        self.assertNotIn('recovery_required', pause)       # sticky: fixer resumes explicitly
        errors = run['errors']
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['code'], 'X_COLLECTOR_PROGRESS_STALLED')
        self.assertEqual(errors[0]['stage'], 'capture')
        self.assertIn('records_processed stayed at 39', errors[0]['message'])
        self.assertIn('Resume', errors[0]['message'])
        self.assertIn('"records_processed": 39', errors[0]['technical_context'])

    def test_one_notification_per_stall_episode(self):
        self._run('once')
        self._watch('once', 12, 6)
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now), ['once'])
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now + timedelta(minutes=2)), [])
        run = repository.get_run(self.owner, 'once')
        self.assertEqual(len(run['errors']), 1)
        self.assertEqual(run['status'], 'paused')

    def test_new_committed_progress_resets_the_watch(self):
        self._run('advancing', counts={'records_processed': 40, 'saved': 1})
        self._watch('advancing', 39, 10)  # old timestamp, but counts already advanced
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now, stall_seconds=180), [])
        run = repository.get_run(self.owner, 'advancing')
        self.assertEqual(run['status'], 'running')
        self.assertEqual(run['errors'], [])
        self.assertEqual(run['coverage']['progress_watch']['records_processed'], 40)
        self.assertFalse(run['coverage']['progress_watch']['stall_reported'])

    def test_progress_inside_threshold_is_not_a_stall(self):
        self._run('fresh')
        self._watch('fresh', 3, 0)
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now, stall_seconds=180), [])
        self.assertEqual(repository.get_run(self.owner, 'fresh')['status'], 'running')

    def test_first_watch_anchors_at_run_start(self):
        self._run('new-run', started_at=self.now - timedelta(minutes=10))
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now, stall_seconds=180), ['new-run'])
        run = repository.get_run(self.owner, 'new-run')
        self.assertEqual(run['errors'][0]['code'], 'X_COLLECTOR_PROGRESS_STALLED')
        self.assertIn('600s', run['errors'][0]['message'])  # 10 minutes since started_at

    def test_observed_offline_interval_is_exempt(self):
        self._run('offline', coverage={'network_wait': {
            'waiting': True, 'since': (self.now - timedelta(minutes=4)).isoformat(),
            'last_seen': self.now.isoformat(), 'paused_ms': 0,
        }})
        self._watch('offline', 5, 10)
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now), [])
        self.assertEqual(repository.get_run(self.owner, 'offline')['status'], 'running')

    def test_only_running_x_runs_are_observed(self):
        self._run('paused-x', status='paused')
        self._run('done-x', status='success')
        self._run('youtube-running', source='youtube')
        self._watch('paused-x', 1, 10)
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now), [])
        for run_id, status in (('paused-x', 'paused'), ('done-x', 'success'), ('youtube-running', 'running')):
            self.assertEqual(repository.get_run(self.owner, run_id)['status'], status)
            self.assertEqual(repository.get_run(self.owner, run_id)['errors'], [])

    def test_fresh_network_last_seen_counts_as_liveness_even_when_not_waiting(self):
        self._run('heartbeat-alive')
        self._watch('heartbeat-alive', 3, 10)
        with self.owner.transaction() as db:
            db.execute(
                "UPDATE runs SET coverage=? WHERE run_id=?",
                [json.dumps({'network_wait': {'waiting': False, 'last_seen': (self.now - timedelta(seconds=30)).isoformat()},
                              'progress_watch': {'records_processed': 3, 'last_progress_at': (self.now - timedelta(seconds=300)).isoformat(), 'stall_reported': False}}),
                 'heartbeat-alive'],
            )
        self.assertEqual(scheduler.detect_stalled_x_runs(self.owner, now=self.now), [])
        run = repository.get_run(self.owner, 'heartbeat-alive')
        self.assertEqual(run['status'], 'running')

    def test_background_watchdog_runs_the_progress_detector(self):
        self._run('loop-stall')
        self._watch('loop-stall', 7, 10)
        manager = scheduler.SchedulerManager(
            db_owner=self.owner, config=ConfigManager(Path(self.folder.name) / "settings.json")
        )
        original = scheduler.detect_stalled_x_runs
        called = threading.Event()

        def observed(db, *args, **kwargs):
            result = original(db, *args, **kwargs)
            if result:
                called.set()
            return result

        scheduler.detect_stalled_x_runs = observed
        try:
            manager.start_background_runner(lambda: None, poll_interval_seconds=0.01)
            self.assertTrue(called.wait(2))
            run = repository.get_run(self.owner, 'loop-stall')
            self.assertEqual(run['status'], 'paused')
            self.assertEqual(run['errors'][0]['code'], 'X_COLLECTOR_PROGRESS_STALLED')
        finally:
            scheduler.detect_stalled_x_runs = original
            manager.stop_background_runner()


if __name__ == '__main__':
    unittest.main()
