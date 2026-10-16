"""X batches must commit atomically and timed-out retries must not recount."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

class TestXBatchAtomic(unittest.TestCase):
    def test_complete_thirty_member_root_is_one_atomic_delivery(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'),
                        staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='long-thread', source='x', trigger='manual')
                        ids = [f'member-{i}' for i in range(30)]
                        records = [{'kind': 'tweet', 'tweet_id': item, 'raw_text': f'Full member {i}',
                                    'embeddings': [[1.0] + [0.0] * 383]} for i, item in enumerate(ids)]
                        records.append({'kind': 'thread', 'thread_id': ids[0], 'root_tweet_id': ids[0],
                                        'tweet_ids': ids, 'coverage_state': 'complete'})
                        payload = {'run_id': 'long-thread', 'records': records}
                        response = client.post('/v1/x/batches', json=payload)
                        self.assertEqual(response.status_code, 200, response.text)
                        self.assertEqual(response.json()['data']['accepted'], 31)
                        self.assertEqual(repository.get_thread(owner, ids[0])['tweet_ids'], ids)
                        before = repository.get_run(owner, 'long-thread')
                        self.assertEqual(before['counts']['records_processed'], 31)
                        self.assertEqual(len(before['coverage']['x_batch_receipts']), 1)
                        self.assertTrue(client.post('/v1/x/batches', json=payload).json()['data']['replayed'])
                        self.assertEqual(repository.get_run(owner, 'long-thread')['counts'], before['counts'])
            finally:
                owner.close()

    def test_cancelled_run_retains_new_delivery_until_explicit_manual_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'),
                        staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='stopped', source='x', trigger='manual')
                        self.assertEqual(client.post('/v1/runs/stopped/cancel').status_code, 200)
                        records = [{'kind':'tweet','tweet_id':'late','raw_text':'Full source retained',
                                    'embeddings':[[1.0]+[0.0]*383]}]
                        payload = {'run_id':'stopped','records':records}
                        rejected = client.post('/v1/x/batches', json=payload)
                        self.assertEqual(rejected.status_code, 409, rejected.text)
                        self.assertEqual(rejected.json()['error']['code'], 'RUN_CANCELLED')
                        self.assertIsNone(repository.get_tweet(owner, 'late'))
                        self.assertEqual(repository.get_run(owner, 'stopped')['counts'], {})
                        recovered = client.post('/v1/x/batches', json={**payload,'manual_retry':True})
                        self.assertEqual(recovered.status_code, 200, recovered.text)
                        before = repository.get_run(owner, 'stopped')
                        self.assertEqual(before['status'], 'interrupted')
                        self.assertEqual(before['counts']['saved'], 1)
                        # A committed receipt remains readable without renewed consent.
                        self.assertEqual(client.post('/v1/x/batches', json={**payload,'manual_retry':'true'}).status_code,400)
                        receipt = client.post('/v1/x/batches', json=payload)
                        self.assertTrue(receipt.json()['data']['replayed'])
                        self.assertEqual(repository.get_run(owner, 'stopped')['counts'], before['counts'])
            finally:
                owner.close()

    def test_stop_during_embedding_fences_the_pending_transaction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'),
                        staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='pending', source='x', trigger='manual')
                        def cancelled_while_encoding(*args, **kwargs):
                            self.assertEqual(client.post('/v1/runs/pending/cancel').status_code, 200)
                            return [[1.0]+[0.0]*383], [], 'all-MiniLM-L6-v2'
                        with patch.object(search, 'generate_content_embeddings', side_effect=cancelled_while_encoding):
                            result = client.post('/v1/x/batches', json={'run_id':'pending','records':[
                                {'kind':'tweet','tweet_id':'late','author_handle':'@late','raw_text':'Full source'}]})
                        self.assertEqual(result.status_code,409,result.text)
                        self.assertIsNone(repository.get_tweet(owner,'late'))
                        self.assertIsNone(repository.get_author(owner,'author_late'))
                        self.assertEqual(repository.get_run(owner,'pending')['counts'],{})
            finally:
                owner.close()

    def test_retry_receipt_and_failed_batch_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='batch', source='x', trigger='manual')
                        records = [{'kind':'tweet','tweet_id':str(i),'author_handle':'@author','raw_text':f'Full post {i}','embeddings':[[1.0]+[0.0]*383]} for i in range(2)]
                        original = repository.upsert_tweet
                        def poisoned(db, record, **kwargs):
                            if record['tweet_id'] == '1': raise RuntimeError('injected commit failure')
                            return original(db, record, **kwargs)
                        with patch.object(repository, 'upsert_tweet', side_effect=poisoned):
                            self.assertEqual(client.post('/v1/x/batches', json={'run_id':'batch','records':records}).status_code, 500)
                        self.assertIsNone(repository.get_tweet(owner,'0'))
                        self.assertIsNone(repository.get_author(owner,'author_author'))
                        self.assertEqual(repository.get_run(owner,'batch')['counts'], {})
                        first = client.post('/v1/x/batches', json={'run_id':'batch','records':records}).json()
                        self.assertTrue(first['ok']); self.assertEqual(first['data']['saved'],2)
                        before = repository.get_run(owner,'batch')['counts']
                        replay = client.post('/v1/x/batches', json={'run_id':'batch','records':records}).json()
                        self.assertTrue(replay['data']['replayed'])
                        self.assertEqual(repository.get_run(owner,'batch')['counts'],before)
                        self.assertEqual(before['records_processed'],2)
                        self.assertEqual(before['saved'],2)
                        self.assertEqual(client.post('/v1/x/batches', json={'run_id':'batch','records':[{'kind':'unknown'}]}).status_code,400)
            finally: owner.close()
