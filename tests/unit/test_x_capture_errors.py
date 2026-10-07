"""Capture errors must be durable and visible before terminalization."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestXCaptureErrors(unittest.TestCase):
    def test_active_errors_survive_partial_commit_and_preserve_later_queue_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb')
            owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock()):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='active', source='x', trigger='manual')
                        path = '/v1/runs/active/capture-errors'
                        failure = {'code': 'X_CAPTURE_FAILED', 'message': 'Thread source end not verified', 'item_id': '101'}
                        self.assertEqual(client.post(path, json=failure).status_code, 200)
                        self.assertTrue(client.post(path, json=failure).json()['data']['duplicate'])
                        records = [{'kind': 'tweet', 'tweet_id': '101', 'raw_text': 'Canonical member', 'embeddings': [[1.0] + [0.0] * 383]},
                                   {'kind': 'thread', 'thread_id': '101', 'root_tweet_id': '101', 'coverage_state': 'partial'}]
                        committed = client.post('/v1/x/batches', json={'run_id': 'active', 'records': records})
                        self.assertEqual(committed.status_code, 200)
                        self.assertEqual(client.post(path, json={'code': 'X_BATCH_QUEUED', 'message': 'Core timed out after 8000ms'}).status_code, 200)
                        live = client.get('/v1/status').json()['data']
                        self.assertEqual(live['active_run']['status'], 'running')
                        self.assertEqual(live['active_run']['items_failed'], 2)
                        self.assertEqual(len(live['sources']['x']['errors']), 2)
                        run = client.get('/v1/runs/active').json()['data']
                        self.assertEqual([e['resolved'] for e in run['errors']], [False, False])
                        receipt = next(iter(run['coverage']['x_batch_receipts'].values()))
                        self.assertGreaterEqual(receipt['timing_ms']['database_lock_wait'], 0)
                        self.assertEqual(live['x_batch_activity']['phase'], 'committed')
                        self.assertGreaterEqual(live['x_batch_activity']['total_ms'], receipt['timing_ms']['embedding'])
                        self.assertEqual(client.post(path, json=[]).status_code, 400)
                        self.assertEqual(client.post(path, json={**failure, 'item_id': 'https://x.com/private?token=secret'}).status_code, 400)
                        self.assertEqual(client.post('/v1/runs/missing/capture-errors', json=failure).status_code, 404)
                        repository.update_run_status(owner, 'active', status='interrupted')
                        self.assertEqual(client.post(path, json=failure).status_code, 409)
            finally:
                owner.close()
