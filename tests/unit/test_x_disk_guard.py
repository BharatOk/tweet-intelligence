"""Free-space thresholds protect complete X deliveries before new writes."""
import base64
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

MIB = 1024 ** 2


def test_low_disk_retains_delivery_until_resume_threshold_and_receipt_is_idempotent(tmp_path):
    owner = DatabaseOwner(tmp_path / 'test.duckdb')
    owner.init_schema()
    config = ConfigManager(tmp_path / 'settings.json')
    try:
        with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
            from backend.tweet_intelligence.core import create_app
            app = create_app(db_owner=owner, config_manager=config, staging_dir=tmp_path/'staging',
                             errors_log_path=tmp_path/'errors.log', backup_dir=tmp_path/'backups')
            with TestClient(app) as client:
                repository.create_run(owner, run_id='disk', source='x', trigger='manual')
                payload = {'run_id':'disk', 'records':[{'kind':'tweet','tweet_id':'disk-root',
                    'raw_text':'Full retained source', 'embeddings':[[1.0]+[0.0]*383]}]}
                with patch('backend.tweet_intelligence.storage_guard.disk_usage', return_value=SimpleNamespace(free=511*MIB)):
                    response = client.post('/v1/x/batches', json=payload)
                    assert response.status_code == 503, response.text
                    assert response.json()['error']['code'] == 'LOW_DISK_SPACE'
                    assert repository.get_tweet(owner,'disk-root') is None
                    assert repository.get_run(owner,'disk')['counts'] == {}
                    chunk = client.post('/v1/x/content-chunks',json={'run_id':'disk','item_key':'retained',
                        'ordinal':0,'bytes_b64':base64.b64encode(b'full source').decode()})
                    assert chunk.status_code == 503
                    assert not (tmp_path/'staging'/'retained.staged').exists()
                # Persist the latch across a new guard, not just one request.
                from backend.tweet_intelligence.storage_guard import IngestionDiskGuard
                app.state.ingestion_disk_guard = IngestionDiskGuard(tmp_path,config)
                with patch('backend.tweet_intelligence.storage_guard.disk_usage',return_value=SimpleNamespace(free=1023*MIB)):
                    assert client.post('/v1/x/batches',json=payload).status_code == 503
                with patch('backend.tweet_intelligence.storage_guard.disk_usage',return_value=SimpleNamespace(free=1024*MIB)):
                    response=client.post('/v1/x/batches',json=payload)
                    assert response.status_code == 200,response.text
                    assert repository.get_tweet(owner,'disk-root')['raw_text']=='Full retained source'
                counts=repository.get_run(owner,'disk')['counts']
                with patch('backend.tweet_intelligence.storage_guard.disk_usage',return_value=SimpleNamespace(free=1)):
                    assert client.post('/v1/x/batches',json=payload).json()['data']['replayed']
                    assert repository.get_run(owner,'disk')['counts']==counts
    finally:
        owner.close()


import tempfile
import unittest

class TestXDiskGuard(unittest.TestCase):
    def test_retention_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            test_low_disk_retains_delivery_until_resume_threshold_and_receipt_is_idempotent(Path(folder))


class TestDiskThresholds(unittest.TestCase):
    def test_thresholds_persisted_hysteresis_and_warning(self):
        from backend.tweet_intelligence.storage_guard import IngestionDiskGuard
        with tempfile.TemporaryDirectory() as folder:
            config=ConfigManager(Path(folder)/'settings.json')
            guard=IngestionDiskGuard(folder,config)
            for free, paused, status in [(512*MIB,False,'warning'), (511*MIB,True,'low_disk_space'),
                                          (512*MIB,True,'low_disk_space'), (1023*MIB,True,'low_disk_space'),
                                          (1024*MIB,False,'warning'), (5120*MIB,False,'ok')]:
                with self.subTest(free=free), patch('backend.tweet_intelligence.storage_guard.disk_usage',return_value=SimpleNamespace(free=free)):
                    snapshot=guard.inspect()
                    self.assertEqual(snapshot['ingestion_paused'],paused)
                    self.assertEqual(snapshot['status'],status)
            self.assertEqual(config.load_settings()['storage']['ingestion_paused_low_disk'],False)

    def test_failed_measurement_cannot_authorize_ingestion(self):
        from backend.tweet_intelligence.storage_guard import IngestionDiskGuard, IngestionDiskUnavailable
        with tempfile.TemporaryDirectory() as folder:
            guard=IngestionDiskGuard(folder,ConfigManager(Path(folder)/'settings.json'))
            with patch('backend.tweet_intelligence.storage_guard.disk_usage',side_effect=OSError('measurement unavailable')):
                with self.assertRaises(IngestionDiskUnavailable): guard.require_space()


    def test_space_drop_before_transaction_writes_rolls_back_every_record(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);owner=DatabaseOwner(root/'test.duckdb');owner.init_schema()
            try:
                with patch.object(search,'get_default_engine',return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app=create_app(db_owner=owner,config_manager=ConfigManager(root/'settings.json'),
                        staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner,run_id='drop',source='x',trigger='manual')
                        with patch('backend.tweet_intelligence.storage_guard.disk_usage',side_effect=[SimpleNamespace(free=2048*MIB),SimpleNamespace(free=511*MIB)]):
                            response=client.post('/v1/x/batches',json={'run_id':'drop','records':[
                                {'kind':'tweet','tweet_id':'must-not-write','author_handle':'@retained',
                                 'raw_text':'Preserve the entire source','embeddings':[[1.0]+[0.0]*383]}]})
                        self.assertEqual(response.status_code,503,response.text)
                        self.assertIsNone(repository.get_tweet(owner,'must-not-write'))
                        self.assertIsNone(repository.get_author(owner,'author_retained'))
                        self.assertEqual(repository.get_run(owner,'drop')['counts'],{})
            finally: owner.close()


    def test_youtube_space_drop_retains_staged_source_and_pending_video(self):
        from backend.tweet_intelligence import channels, core, transcripts
        from backend.tweet_intelligence.storage_guard import LowDiskSpace
        with tempfile.TemporaryDirectory() as folder:
            config=ConfigManager(Path(folder)/'settings.json')
            owner=DatabaseOwner(Path(folder)/'test.duckdb');owner.init_schema()
            try:
                channels.add_channel(owner,'UC_disk',name='Disk test')
                repository.upsert_video(owner,{'video_id':'first','channel_id':'UC_disk','title':'Source',
                    'url':'https://youtube.com/watch?v=first'})
                payload=dict(transcripts.build_transcript_payload('first','en',False,
                    [{'text':'Full staged source','start':0,'duration':1}]),status='complete',_staging_path='retained.json')
                free=[2048*MIB]
                def encode(*args,**kwargs):
                    free[0]=511*MIB
                    return [],[],'all-MiniLM-L6-v2'
                with patch.object(core,'get_config_manager',return_value=config), \
                     patch('backend.tweet_intelligence.storage_guard.disk_usage',side_effect=lambda target:SimpleNamespace(free=free[0])), \
                     patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_disk','gap_detected':False}), \
                     patch.object(core.youtube_worker,'fetch_video_transcript',return_value=payload), \
                     patch.object(search,'generate_content_embeddings',side_effect=encode), \
                     patch.object(core.youtube_worker,'acknowledge_staged') as acknowledge:
                    with self.assertRaises(LowDiskSpace):core.run_youtube_pipeline(owner)
                acknowledge.assert_not_called()
                self.assertIsNone(repository.get_transcript(owner,'first','en',False))
                self.assertEqual(repository.get_video(owner,'first')['transcript_status'],'pending')
            finally:owner.close()
