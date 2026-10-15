"""Oversized envelopes retain atomicity, source metadata and retry receipts."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestStagedBatches(unittest.TestCase):
    def test_interrupted_out_of_order_duplicate_and_unknown_ack(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'test.duckdb'); owner.init_schema()
            try:
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app = create_app(db_owner=owner, config_manager=ConfigManager(root/'settings.json'),
                        staging_dir=root/'staging', errors_log_path=root/'errors.log', backup_dir=root/'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner, run_id='large', source='x', trigger='manual')
                        text = 'Full Unicode source ðŸš€ à¤­à¤¾à¤°à¤¤. ' * 6000
                        record = {'kind':'tweet','tweet_id':'large_source', 'raw_text':text,
                            'clean_text':text,'author_handle':'@original','content_state':'complete',
                            'embeddings':[[1.0]+[0.0]*383]}
                        ids = ['large_source'] + [f'member_{i}' for i in range(29)]
                        records = [record] + [dict(record, tweet_id=item, raw_text='Complete member', clean_text='Complete member') for item in ids[1:]]
                        records.append({'kind':'thread','thread_id':'large_source','root_tweet_id':'large_source',
                                        'tweet_ids':ids,'coverage_state':'complete'})
                        raw = json.dumps({'run_id':'large','records':records},ensure_ascii=False).encode()
                        digest = hashlib.sha256(raw).hexdigest()
                        parts = [raw[i:i+65536] for i in range(0,len(raw),65536)]
                        def send(i, **overrides):
                            payload = dict(run_id='large',item_key='batch_'+digest,kind='batch',
                                ordinal=i,final=i==len(parts)-1, bytes_b64=base64.b64encode(parts[i]).decode())
                            if payload['final']: payload['final_sha256']=digest
                            payload.update(overrides)
                            return client.post('/v1/x/content-chunks',json=payload)
                        self.assertEqual(client.post('/v1/x/batches',content=raw).status_code,413)
                        self.assertTrue(send(1).json()['ok'])
                        self.assertTrue(send(1).json()['ok'])
                        self.assertIsNone(repository.get_tweet(owner,'large_source'))
                        self.assertEqual(send(len(parts)-1).status_code,400)
                        self.assertIsNone(repository.get_tweet(owner,'large_source'))
                        self.assertTrue((root/'staging'/f'batch_{digest}.batch.staged').exists())
                        for i in range(len(parts)-1): self.assertTrue(send(i).json()['ok'])
                        with patch.object(repository,'upsert_tweet',side_effect=RuntimeError('commit fault')):
                            self.assertEqual(send(len(parts)-1).status_code,500)
                        self.assertIsNone(repository.get_tweet(owner,'large_source'))
                        first = send(len(parts)-1).json()
                        self.assertTrue(first['ok']); self.assertEqual(first['data']['saved'],31)
                        stored = repository.get_tweet(owner,'large_source')
                        self.assertEqual(stored['raw_text'],text)
                        self.assertEqual(stored['clean_text'],text)
                        self.assertEqual(stored['author_handle'],'@original')
                        self.assertFalse((root/'staging'/f'batch_{digest}.batch.staged').exists())
                        before=repository.get_run(owner,'large')['counts']
                        for i in range(len(parts)): result=send(i).json()
                        self.assertTrue(result['data']['replayed'])
                        self.assertEqual(repository.get_run(owner,'large')['counts'],before)
                        self.assertEqual(before['records_processed'],31)
                        self.assertEqual(repository.get_thread(owner,'large_source')['tweet_ids'],ids)
                        self.assertEqual(send(0,kind='unsupported').status_code,400)
                        self.assertEqual(send(0,bytes_b64='!!!').status_code,400)
                        self.assertEqual(send(0,ordinal=True).status_code,400)
            finally:
                owner.close()

    def test_cancelled_staged_source_reuses_same_key_for_manual_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);owner=DatabaseOwner(root/'test.duckdb');owner.init_schema()
            try:
                with patch.object(search,'get_default_engine',return_value=Mock(degraded=False)):
                    from backend.tweet_intelligence.core import create_app
                    app=create_app(db_owner=owner,config_manager=ConfigManager(root/'settings.json'),
                        staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                    with TestClient(app) as client:
                        repository.create_run(owner,run_id='cancelled',source='x',trigger='manual')
                        text='Original full source. '*10000
                        raw=json.dumps({'run_id':'cancelled','records':[{'kind':'tweet','tweet_id':'held','raw_text':text,
                            'embeddings':[[1.0]+[0.0]*383]}]}).encode()
                        digest=hashlib.sha256(raw).hexdigest();parts=[raw[i:i+65536] for i in range(0,len(raw),65536)]
                        def send(i,manual=False):
                            final=i==len(parts)-1
                            return client.post('/v1/x/content-chunks',json={'run_id':'cancelled','kind':'batch',
                                'item_key':'batch_'+digest,'ordinal':i,'final':final,'bytes_b64':base64.b64encode(parts[i]).decode(),
                                **({'final_sha256':digest,**({'manual_retry':True} if manual else {})} if final else {})})
                        for i in range(len(parts)-1):self.assertEqual(send(i).status_code,200)
                        self.assertEqual(client.post('/v1/runs/cancelled/cancel').status_code,200)
                        self.assertEqual(send(len(parts)-1).status_code,409)
                        self.assertIsNone(repository.get_tweet(owner,'held'))
                        staged=root/'staging'/f'batch_{digest}.batch.staged';self.assertTrue(staged.exists())
                        self.assertEqual(send(len(parts)-1,True).status_code,200)
                        self.assertEqual(repository.get_tweet(owner,'held')['raw_text'],text)
                        self.assertFalse(staged.exists())
                        self.assertEqual(list((root/'staging').glob('*.batch.staged')),[])
                        self.assertEqual(repository.get_run(owner,'cancelled')['counts']['records_processed'],1)
            finally:owner.close()
