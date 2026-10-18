"""Failed storage inspection is unknown, never evidence of an empty archive."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class StatusCountFailure(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.db = DatabaseOwner(root / 'archive.duckdb')
        self.db.init_schema()
        repository.create_run(self.db, run_id='held', source='x', trigger='manual')
        with patch.object(search, 'get_default_engine', return_value=Mock(degraded=True)):
            from backend.tweet_intelligence.core import create_app
            self.app = create_app(db_owner=self.db, config_manager=ConfigManager(root/'settings.json'),
                staging_dir=root/'staging', errors_log_path=root/'errors.log', backup_dir=root/'backups')
        # No lifespan/model/scheduler startup is needed for this injected owner.
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.db.close()
        self.folder.cleanup()

    def fail_tweet_count(self, db, sql, *args, **kwargs):
        if sql == 'SELECT COUNT(*) FROM tweets':
            raise OSError('controlled count read failure')
        return self.execute(db, sql, *args, **kwargs)

    def test_failed_table_count_is_degraded_unknown_and_preserves_run(self):
        self.execute = repository._execute
        with patch.object(repository, '_execute', side_effect=self.fail_tweet_count):
            data = self.client.get('/v1/status').json()['data']
        self.assertEqual(data['db']['status'], 'error')
        self.assertEqual(data['storage_state'], 'degraded')
        self.assertIsNone(data['sources']['x']['items_count'])
        self.assertIsNone(data['sources']['youtube']['items_count'])
        self.assertIsNone(data['counters']['new_saved'])
        self.assertEqual(data['active_run']['run_id'], 'held')
        self.assertEqual(data['sources']['x']['status'], 'running')
        recovered = self.client.get('/v1/status').json()['data']
        self.assertEqual(recovered['db']['status'], 'connected')
        self.assertEqual(recovered['sources']['x']['items_count'], 0)
        self.assertEqual(recovered['counters']['new_saved'], 0)

    def test_failed_error_read_does_not_fabricate_no_attention(self):
        with patch.object(repository, 'list_errors', side_effect=OSError('controlled errors failure')):
            data = self.client.get('/v1/status').json()['data']
        self.assertIsNone(data['counters']['need_attention'])
        self.assertIsNone(data['unresolved_error_count'])

    def test_degraded_status_cannot_replace_last_verified_busy_snapshot(self):
        verified = self.client.get('/v1/status').json()['data']
        with patch.object(repository, 'get_saved_source_count', side_effect=OSError('controlled total failure')):
            self.assertEqual(self.client.get('/v1/status').json()['data']['db']['status'], 'error')
        # Hold in this thread: the HTTP handler runs in a different thread.
        with self.db.lock:
            busy = self.client.get('/v1/status').json()['data']
        self.assertTrue(busy['storage_busy'])
        self.assertEqual(busy['status_observed_at'], verified['timestamp'])
        self.assertEqual(busy['db']['status'], 'connected')

    def test_first_degraded_read_is_not_a_verified_snapshot(self):
        with patch.object(repository, 'get_table_counts', side_effect=OSError('controlled counts failure')):
            self.client.get('/v1/status')
        with self.db.lock:
            response = self.client.get('/v1/status')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['error']['code'], 'STORAGE_BUSY')
