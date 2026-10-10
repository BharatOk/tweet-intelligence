"""Pause preserves the run and does not resurrect a terminal collector."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, scheduler
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

class TestXPause(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        root=Path(self.folder.name)
        self.db=DatabaseOwner(root/'pause.duckdb'); self.db.init_schema()
        self.client=TestClient(create_app(db_owner=self.db,config_manager=ConfigManager(root/'settings.json'),staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups'))
        repository.create_run(self.db,run_id='same-run',source='x',status='running',counts={'saved':86})
    def tearDown(self):
        self.client.close();self.db.close();self.folder.cleanup()
    def test_pause_resume_retains_identity_counts_start_and_deadline(self):
        original=repository.get_run(self.db,'same-run')
        paused=self.client.post('/v1/runs/same-run/pause');self.assertEqual(paused.status_code,200)
        self.assertEqual(repository.get_run(self.db,'same-run')['status'],'paused')
        self.assertEqual(self.client.post('/v1/runs/same-run/pause').status_code,200)
        now=datetime.now(timezone.utc)
        coverage=repository.get_run(self.db,'same-run')['coverage']
        coverage['collector_pause']['since']=(now-timedelta(minutes=60)).isoformat()
        repository.update_run_status(self.db,'same-run','paused',coverage=coverage)
        self.db.execute('UPDATE runs SET started_at=? WHERE run_id=?',[now-timedelta(minutes=70),'same-run'])
        resumed=self.client.post('/v1/runs/same-run/resume');self.assertEqual(resumed.status_code,200)
        record=repository.get_run(self.db,'same-run')
        self.assertEqual(record['counts'],original['counts']);self.assertGreaterEqual(record['coverage']['collector_pause']['paused_ms'],60*60_000)
        self.assertEqual(scheduler.expire_overdue_x_runs(self.db,now),[])
    def test_terminal_runs_cannot_be_paused_or_resumed(self):
        for state in ['success','partial','failed','interrupted','needs_user']:
            repository.update_run_status(self.db,'same-run',state)
            self.assertEqual(self.client.post('/v1/runs/same-run/pause').status_code,409)
            self.assertEqual(self.client.post('/v1/runs/same-run/resume').status_code,409)
            self.assertEqual(repository.get_run(self.db,'same-run')['status'],state)
    def test_paused_run_remains_visible_and_coalesces_manual_requests(self):
        scheduler.pause_run(self.db, 'same-run')
        status=self.client.get('/v1/status').json()['data']
        self.assertEqual(status['active_run']['run_id'], 'same-run')
        self.assertEqual(status['active_run']['status'], 'paused')
        self.assertEqual(status['sources']['x']['status'], 'paused')
        response=self.client.post('/v1/runs', json={'scope':'x','trigger':'manual'}).json()['data']
        self.assertEqual(response['run_id'], 'same-run')
        self.assertEqual(response['status'], 'paused')
        self.assertEqual(self.db.fetchone('SELECT count(*) FROM runs')[0], 1)
    def test_network_interval_closes_before_manual_pause(self):
        repository.record_x_network_state(self.db,'same-run',True,datetime.now(timezone.utc)-timedelta(seconds=10))
        scheduler.pause_run(self.db,'same-run')
        network=repository.get_run(self.db,'same-run')['coverage']['network_wait']
        self.assertFalse(network['waiting']);self.assertGreaterEqual(network['paused_ms'],10_000)
    def test_legacy_pause_without_collector_checkpoint_does_not_block_current_run(self):
        repository.update_run_status(self.db, 'same-run', 'paused', coverage={})
        self.assertIsNone(repository.get_active_run(self.db, 'x'))
        self.assertEqual(repository.get_active_runs(self.db), [])
        self.assertEqual(repository.get_run(self.db, 'same-run')['status'], 'paused')
