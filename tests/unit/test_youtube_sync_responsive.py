"""A slow explicit sync must not prevent independent Core readiness reads."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestYoutubeSyncResponsive(unittest.TestCase):
    def test_health_responds_while_source_fetch_waits(self):
        from backend.tweet_intelligence import core
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);owner=DatabaseOwner(root/'test.duckdb');owner.init_schema()
            entered=threading.Event();release=threading.Event()
            def slow_sync(*args,**kwargs):
                entered.set();release.wait(5)
                return {'transcripts_completed':0,'transcripts_failed':0}
            try:
                with patch.object(search,'get_default_engine',return_value=Mock(degraded=False)), patch.object(core,'run_youtube_pipeline',side_effect=slow_sync):
                    app=core.create_app(db_owner=owner,config_manager=ConfigManager(root/'settings.json'),
                        staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                    with TestClient(app) as client, ThreadPoolExecutor(max_workers=2) as pool:
                        pending=pool.submit(client.post,'/v1/youtube/sync',json={'channel_ids':[]})
                        self.assertTrue(entered.wait(2))
                        health=pool.submit(client.get,'/health')
                        try:
                            response=health.result(timeout=1)
                            self.assertEqual(response.status_code,200)
                            self.assertTrue(response.json()['data']['ready'])
                        except TimeoutError:
                            self.fail('Health blocked behind the explicit YouTube sync')
                        finally:
                            release.set()
                        self.assertEqual(pending.result(timeout=2).status_code,200)
            finally:
                release.set();owner.close()
