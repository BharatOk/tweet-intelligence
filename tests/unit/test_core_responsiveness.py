"""Health must remain available while a batch waits for CPU embedding work."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import search, repository, channels, diagnostics
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


@contextmanager
def _temp_dir():
    """Create a temp directory with bounded Windows file-lock retry on cleanup."""
    path = Path(tempfile.mkdtemp())
    try:
        yield str(path)
    finally:
        for attempt in range(20):
            try:
                shutil.rmtree(path)
                break
            except OSError:
                if attempt == 19:
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    time.sleep(0.05)


class TestCoreResponsiveness(unittest.TestCase):
    def test_search_failure_keeps_traceback_and_error_response(self):
        with _temp_dir() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb')
            owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock()):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                with TestClient(app) as client, patch.object(search, 'search_content', side_effect=RuntimeError('search allocation probe')):
                    for verb in ('GET', 'POST'):
                        with self.subTest(verb=verb), self.assertLogs('tweet_intelligence.core', level='ERROR') as captured:
                            response = client.request(verb, '/v1/search', **({'json': {'query': 'private-query'}} if verb == 'POST' else {'params': {'query': 'private-query'}}))
                        self.assertEqual(response.status_code, 500)
                        self.assertEqual(response.json()['error']['code'], 'SEARCH_ERROR')
                        record = captured.records[0]
                        self.assertEqual(record.getMessage(), f'{verb} search failed')
                        self.assertIsInstance(record.exc_info[1], RuntimeError)
                        self.assertNotIn('private-query', record.getMessage())
                        self.assertEqual(client.get('/health').status_code, 200)
            finally:
                owner.close()

    def test_health_responds_while_search_computation_is_blocked(self):
        for verb in ('GET', 'POST'):
            with self.subTest(verb=verb), _temp_dir() as folder:
                root = Path(folder); owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
                entered, release, healthy = threading.Event(), threading.Event(), threading.Event()
                def slow_search(*args, **kwargs):
                    entered.set(); release.wait(12.0)
                    return {'items': [], 'total': 0}
                try:
                    with patch.object(search, 'get_default_engine', return_value=Mock()):
                        from backend.tweet_intelligence.core import create_app
                        app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'))
                    with TestClient(app) as client, patch.object(search, 'search_content', side_effect=slow_search):
                        worker = threading.Thread(target=lambda: client.request(verb, '/v1/search', **({'json': {'query': 'probe'}} if verb == 'POST' else {})))
                        health = threading.Thread(target=lambda: healthy.set() if client.get('/health').status_code == 200 else None)
                        try:
                            worker.start(); self.assertTrue(entered.wait(10.0)); health.start()
                            self.assertTrue(healthy.wait(3.0), 'Search blocked the health endpoint')
                        finally:
                            release.set(); worker.join(10.0); health.join(10.0)
                finally:
                    owner.close()

    def test_run_receipt_reports_busy_then_returns_verified_record(self):
        with _temp_dir() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb')
            owner.init_schema()
            entered, release, responded = threading.Event(), threading.Event(), threading.Event()
            responses = []
            def hold_transaction():
                with owner.transaction():
                    entered.set()
                    release.wait(12.0)
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock()):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='receipt-busy', source='x', trigger='manual')
                        writer = threading.Thread(target=hold_transaction)
                        def read_run():
                            responses.append(client.get('/v1/runs/receipt-busy'))
                            responded.set()
                        reader = threading.Thread(target=read_run)
                        try:
                            writer.start()
                            self.assertTrue(entered.wait(10.0))
                            reader.start()
                            self.assertTrue(responded.wait(3.0), 'Receipt read waited on the transaction')
                            self.assertEqual(responses[0].status_code, 503)
                            self.assertEqual(responses[0].json()['error']['code'], 'STORAGE_BUSY')
                            self.assertTrue(responses[0].json()['error']['retryable'])
                        finally:
                            release.set()
                            writer.join(10.0)
                            if reader.ident is not None:
                                reader.join(10.0)
                        self.assertEqual(client.get('/v1/runs/receipt-busy').json()['data']['run_id'], 'receipt-busy')
                        self.assertEqual(client.get('/v1/runs/missing').status_code, 404)
            finally:
                owner.close()

    def test_health_responds_while_x_read_waits_for_storage(self):
        cases = [('/v1/runs/missing', 'get_run'), ('/v1/tweets/missing', 'get_tweet'),
                 ('/v1/threads/missing', 'get_thread'), ('/v1/articles/missing', 'get_article'),
                 ('/v1/articles/by-url?url=https%3A%2F%2Fx.com%2Fi%2Farticle%2Fmissing', 'get_article_by_url'),
                 ('/v1/runs/missing/cancel', 'get_run'), ('/v1/runs/missing/pause', 'get_run'),
                 ('/v1/runs/missing/resume', 'get_run'),
                 ('/v1/channels', 'list_channels'), ('/v1/errors', 'list_errors'),
                 ('/v1/videos/missing', 'get_video'),
                 ('/v1/transcripts/missing?language=en&is_generated=true', 'get_transcript'),
                 ('/v1/channels/missing/videos', 'get_channel'),
                 ('/v1/diagnostics', 'collect_diagnostic_report'), ('/v1/diagnostics/export', 'collect_diagnostic_report')]
        for path, method in cases:
            with self.subTest(path=path), _temp_dir() as folder:
                root = Path(folder)
                owner = DatabaseOwner(root / 'test.duckdb')
                owner.init_schema()
                entered, release, healthy = threading.Event(), threading.Event(), threading.Event()
                def waiting_read(*args, **kwargs):
                    entered.set()
                    release.wait(12.0)
                    return {} if method == 'collect_diagnostic_report' else [] if method in ('list_channels', 'list_errors') else None
                try:
                    with patch.object(search, 'get_default_engine', return_value=Mock()):
                        from backend.tweet_intelligence.core import create_app
                        app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                        with TestClient(app) as client, patch.object(channels if method == 'list_channels' else diagnostics if method == 'collect_diagnostic_report' else repository, method, side_effect=waiting_read):
                            verb = 'POST' if path.endswith(('/cancel', '/pause', '/resume', '/export')) else 'GET'
                            read = threading.Thread(target=lambda: client.request(verb, path))
                            health = threading.Thread(target=lambda: healthy.set() if client.get('/health').status_code == 200 else None)
                            try:
                                read.start()
                                self.assertTrue(entered.wait(10.0))
                                health.start()
                                self.assertTrue(healthy.wait(3.0), f'{path} storage wait blocked health')
                            finally:
                                release.set()
                                read.join(10.0)
                                if health.ident is not None:
                                    health.join(10.0)
                finally:
                    owner.close()

    def test_status_reports_busy_without_waiting_for_transaction(self):
        for warm_snapshot in (False, True):
            with self.subTest(warm_snapshot=warm_snapshot), _temp_dir() as folder:
                root = Path(folder)
                owner = DatabaseOwner(root / 'test.duckdb')
                owner.init_schema()
                entered, release, responded = threading.Event(), threading.Event(), threading.Event()
                responses = []
                def hold_transaction():
                    with owner.transaction():
                        entered.set()
                        release.wait(12.0)
                try:
                    with patch.object(search, 'get_default_engine', return_value=Mock()):
                        from backend.tweet_intelligence.core import create_app
                        app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                        with TestClient(app) as client:
                            repository.create_run(owner, run_id='busy', source='x', trigger='manual')
                            if warm_snapshot:
                                before = client.get('/v1/status').json()['data']
                            app.state.x_batch_activity = {'run_id': 'busy', 'phase': 'committing'}
                            writer = threading.Thread(target=hold_transaction)
                            def read_status():
                                responses.append(client.get('/v1/status'))
                                responded.set()
                            reader = threading.Thread(target=read_status)
                            try:
                                writer.start()
                                self.assertTrue(entered.wait(10.0))
                                reader.start()
                                self.assertTrue(responded.wait(3.0), 'Status waited for the transaction lock')
                                response = responses[0]
                                if warm_snapshot:
                                    self.assertEqual(response.status_code, 200)
                                    data = response.json()['data']
                                    self.assertTrue(data['storage_busy'])
                                    self.assertEqual(data['status_observed_at'], before['timestamp'])
                                    self.assertEqual(data['active_runs'], before['active_runs'])
                                    self.assertEqual(data['x_batch_activity']['phase'], 'committing')
                                else:
                                    self.assertEqual(response.status_code, 503)
                                    self.assertEqual(response.json()['error']['code'], 'STORAGE_BUSY')
                                    self.assertTrue(response.json()['error']['retryable'])
                            finally:
                                release.set()
                                writer.join(10.0)
                                if reader.ident is not None:
                                    reader.join(10.0)
                            fresh = client.get('/v1/status').json()['data']
                            self.assertFalse(fresh.get('storage_busy', False))
                            self.assertEqual(fresh['active_runs'][0]['run_id'], 'busy')
                finally:
                    owner.close()

    def test_health_responds_during_batch_embedding(self):
        with _temp_dir() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb')
            owner.init_schema()
            entered, release, healthy = threading.Event(), threading.Event(), threading.Event()
            responses = []
            def slow_embeddings(*args, **kwargs):
                entered.set()
                release.wait(12.0)
                return [[1.0] + [0.0] * 383], [], 'test-model'
            try:
                # This lifecycle test needs no real model download or inference.
                with patch.object(search, 'get_default_engine', return_value=Mock()), patch.object(search, 'generate_content_embeddings', side_effect=slow_embeddings):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='batch', source='x', trigger='manual')
                        def send_batch():
                            responses.append(client.post('/v1/x/batches', json={'run_id':'batch', 'records':[{'kind':'tweet', 'tweet_id':'one', 'raw_text':'Stored text'}]}))
                        def get_health():
                            response = client.get('/health')
                            if response.status_code == 200 and response.json()['data']['ready']:
                                healthy.set()
                        batch = threading.Thread(target=send_batch)
                        health = threading.Thread(target=get_health)
                        try:
                            batch.start()
                            self.assertTrue(entered.wait(10.0), 'Batch did not reach embedding calculation')
                            health.start()
                            self.assertTrue(healthy.wait(3.0), 'Embedding work blocked the health endpoint')
                        finally:
                            release.set()
                            batch.join(10.0)
                            if health.ident is not None:
                                health.join(10.0)
                        self.assertEqual(responses[0].status_code, 200)
                        self.assertIsNotNone(repository.get_tweet(owner, 'one'))
            finally:
                owner.close()

    def test_health_responds_while_x_finish_waits_for_storage(self):
        with _temp_dir() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb')
            owner.init_schema()
            entered, release, healthy = threading.Event(), threading.Event(), threading.Event()
            responses = []
            original_finish = repository.finish_manual_run
            def waiting_finish(*args, **kwargs):
                entered.set()
                release.wait(12.0)
                return original_finish(*args, **kwargs)
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock()):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'), staging_dir=root / 'staging', errors_log_path=root / 'errors.log', backup_dir=root / 'backups')
                    with TestClient(app) as client, patch.object(repository, 'finish_manual_run', side_effect=waiting_finish):
                        repository.create_run(owner, run_id='finish-wait', source='x', trigger='manual')
                        finish = threading.Thread(target=lambda: responses.append(client.post('/v1/runs/finish-wait/finish', json={'status':'failed','counts':{'saved':0,'failed':1},'error':'Source capture failed'})))
                        def read_health():
                            if client.get('/health').status_code == 200:
                                healthy.set()
                        health = threading.Thread(target=read_health)
                        try:
                            finish.start()
                            self.assertTrue(entered.wait(10.0))
                            health.start()
                            self.assertTrue(healthy.wait(3.0), 'X finish storage wait blocked the health endpoint')
                        finally:
                            release.set()
                            finish.join(10.0)
                            health.join(10.0)
                        self.assertEqual(responses[0].status_code, 200)
                        self.assertEqual(repository.get_run(owner, 'finish-wait')['status'], 'failed')
            finally:
                owner.close()
