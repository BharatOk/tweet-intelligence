"""Offline intervals cannot kill a live collector or exempt a dead one forever."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, scheduler
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestXNetworkWait(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.db = DatabaseOwner(root / 'test.duckdb')
        self.db.init_schema()
        self.client = TestClient(create_app(db_owner=self.db, config_manager=ConfigManager(root / 'settings.json'),
                                            staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups'))
        self.now = datetime.now(timezone.utc)
        repository.create_run(self.db, run_id='x-run', source='x', status='running')
        self.db.execute('UPDATE runs SET started_at = ? WHERE run_id = ?', [self.now - timedelta(minutes=120), 'x-run'])

    def tearDown(self):
        self.client.close()
        self.db.close()
        self.folder.cleanup()

    def test_live_long_outage_resume_and_online_deadline(self):
        since = self.now - timedelta(minutes=110)
        repository.record_x_network_state(self.db, 'x-run', True, since)
        repository.record_x_network_state(self.db, 'x-run', True, self.now)
        self.assertEqual(scheduler.expire_overdue_x_runs(self.db, self.now), [])
        repository.record_x_network_state(self.db, 'x-run', False, self.now)
        self.assertEqual(repository.get_run(self.db, 'x-run')['coverage']['network_wait']['paused_ms'], 110 * 60_000)
        self.assertEqual(scheduler.expire_overdue_x_runs(self.db, self.now + timedelta(minutes=24)), [])
        self.assertEqual(scheduler.expire_overdue_x_runs(self.db, self.now + timedelta(minutes=26)), ['x-run'])

    def test_lost_offline_worker_expires_without_overwriting_counts(self):
        repository.update_run_status(self.db, 'x-run', 'running', counts={'saved': 12})
        repository.record_x_network_state(self.db, 'x-run', True, self.now - timedelta(minutes=110))
        repository.record_x_network_state(self.db, 'x-run', True, self.now - timedelta(minutes=40))
        self.assertEqual(scheduler.expire_overdue_x_runs(self.db, self.now), ['x-run'])
        self.assertEqual(repository.get_run(self.db, 'x-run')['counts']['saved'], 12)

    def test_http_validation_and_terminal_run_cannot_be_revived(self):
        url = '/v1/runs/x-run/x-network'
        self.assertEqual(self.client.post(url, json={'waiting': 'yes'}).status_code, 400)
        self.assertEqual(self.client.post(url, json={'waiting': True}).status_code, 200)
        self.assertTrue(repository.get_run(self.db, 'x-run')['coverage']['network_wait']['waiting'])
        self.assertEqual(self.client.post(url, json={'waiting': False}).status_code, 200)
        repository.update_run_status(self.db, 'x-run', 'interrupted')
        self.assertEqual(self.client.post(url, json={'waiting': True}).status_code, 409)
        self.assertEqual(repository.get_run(self.db, 'x-run')['status'], 'interrupted')
        self.assertEqual(self.client.post('/v1/runs/missing/x-network', json={'waiting': True}).status_code, 404)
