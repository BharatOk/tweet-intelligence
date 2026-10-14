"""A Core-only X retry cannot run a browser or resolve uncaptured source errors."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository,search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

class XRetryDispatch(unittest.TestCase):
    def test_core_rejects_driverless_retry_without_run_or_error_mutation(self):
        from backend.tweet_intelligence.core import create_app
        for active in (False,True):
            with self.subTest(active=active),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);owner=DatabaseOwner(':memory:');owner.init_schema()
                try:
                    with patch.object(search,'get_default_engine',return_value=Mock(degraded=True)):
                        app=create_app(db_owner=owner,config_manager=ConfigManager(root/'settings.json'),staging_dir=root/'stage',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner,run_id='original',source='x',status='running' if active else 'failed')
                        repository.append_run_error(owner,'original',{'source':'x','code':'X_CAPTURE_FAILED','item_url':'https://x.com/i/status/123','resolved':False})
                        before=repository.get_run(owner,'original')
                        response=client.post('/v1/errors/retry',json={'source':'x','item_url':'https://x.com/i/status/123'})
                        self.assertEqual(response.status_code,409)
                        self.assertEqual(response.json()['error']['code'],'X_EXTENSION_REQUIRED')
                        self.assertEqual(owner.execute('SELECT COUNT(*) FROM runs').fetchone()[0],1)
                        self.assertEqual(repository.get_run(owner,'original'),before)
                finally:owner.close()
