import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class IndexingFailureStatus(unittest.TestCase):
    def test_delivery_resolution_matches_structured_cause_without_message_prefix(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                for index,code in enumerate(('X_BATCH_QUEUED','X_BATCH_REJECTED')):
                    with self.subTest(code=code):
                        run_id=f'delivery-wording-{index}'
                        message='X records retained; Core did not acknowledge storage: rejected.'
                        if index:message='Delivery response wording changed; source is retained.'
                        repository.create_run(db,run_id=run_id,source='x',trigger='manual')
                        for error_code,text in ((code,message),('MANUAL_RUN_FAILED',message),('MANUAL_RUN_FAILED','A separate capture failed.')):
                            repository.append_run_error(db,run_id,{'source':'x','code':error_code,'message':text,'resolved':False})
                        repository.update_run_status(db,run_id,status='partial',counts={'queued_at_finish':8},coverage={'x_batch_receipts':{'a':{'accepted':8}}})
                        repository.resolve_committed_delivery(db,run_id,'a')
                        run=repository.get_run(db,run_id)
                        self.assertEqual([e['resolved'] for e in run['errors']],[True,True,False])
                        self.assertEqual(run['status'],'partial')
                        self.assertEqual(run['counts']['queued_at_finish'],8)
            finally:db.close()

    def test_delivery_resolution_requires_distinct_committed_receipts(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                repository.create_run(db,run_id='delivery',source='x',trigger='manual')
                for code,message in [('DB_COMMIT_FAILED','write failed'),('X_BATCH_QUEUED','queued'),('MANUAL_RUN_FAILED','X records retained for retry; no ACK'),('X_THREAD_FAILED','missing child')]:
                    repository.append_run_error(db,'delivery',{'source':'x','code':code,'message':message,'resolved':False})
                repository.update_run_status(db,'delivery',status='partial',counts={'queued_at_finish':2},coverage={'x_batch_receipts':{'a':{'accepted':1},'b':{'accepted':1}}})
                repository.resolve_committed_delivery(db,'delivery','unknown')
                for _ in range(2):repository.resolve_committed_delivery(db,'delivery','a')
                self.assertFalse(any(e['resolved'] for e in repository.get_run(db,'delivery')['errors']))
                repository.resolve_committed_delivery(db,'delivery','b')
                run=repository.get_run(db,'delivery')
                self.assertEqual([e['resolved'] for e in run['errors']],[True,True,True,False])
                self.assertEqual(run['status'],'partial');self.assertEqual(run['counts']['queued_at_finish'],2)
            finally:db.close()

    def test_same_id_tweet_and_article_errors_resolve_independently(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                repository.create_run(db,run_id='same-id',source='x',trigger='manual')
                for kind in ('tweet','article'):
                    repository.append_run_error(db,'same-id',{'code':'EMBEDDING_FAILED','item_id':'123','item_kind':kind,'resolved':False})
                self.assertEqual(repository.resolve_matching_errors(db,item_id='123',error_code='EMBEDDING_FAILED',item_kind='tweet'),1)
                errors=repository.get_run(db,'same-id')['errors']
                self.assertTrue(errors[0]['resolved']);self.assertFalse(errors[1]['resolved'])
            finally:db.close()

    def test_committed_source_without_vectors_is_partial_and_backfill_resolves_only_index_error(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);db=DatabaseOwner(root/'test.duckdb');db.init_schema()
            try:
                with patch.object(search,'get_default_engine',return_value=Mock(degraded=True)), patch.object(search,'generate_content_embeddings',return_value=([], [], 'all-MiniLM-L6-v2')):
                    from backend.tweet_intelligence.core import create_app
                    app=create_app(db_owner=db,config_manager=ConfigManager(root/'settings.json'),staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                    with TestClient(app) as client:
                        repository.create_run(db,run_id='indexing',source='x',trigger='manual')
                        payload={'run_id':'indexing','records':[{'kind':'tweet','tweet_id':'123','raw_text':'Full preserved source.'}]}
                        self.assertTrue(client.post('/v1/x/batches',json=payload).json()['ok'])
                        row=repository.get_tweet(db,'123');self.assertEqual(row['raw_text'],'Full preserved source.')
                        self.assertFalse(row['embeddings'])
                        errors=repository.get_run(db,'indexing')['errors']
                        self.assertEqual([e['code'] for e in errors],['EMBEDDING_FAILED'])
                        self.assertFalse(errors[0]['resolved'])
                        # Lost ACK repeats the original durable receipt, not an error or count.
                        client.post('/v1/x/batches',json=payload)
                        self.assertEqual(len(repository.get_run(db,'indexing')['errors']),1)
                        finish=client.post('/v1/runs/indexing/finish',json={'status':'completed','counts':{'saved':1,'failed':0}}).json()
                        self.assertEqual(finish['data']['status'],'partial')
                        self.assertEqual(finish['data']['counts']['saved'],1)
                        repository.append_run_error(db,'indexing',{'code':'CAPTURE_FAILED','item_id':'123','resolved':False})
                        vectors=[[1.0]+[0.0]*383];spans=[{'text':row['raw_text'],'start_char':0,'end_char':len(row['raw_text'])}]
                        with patch.object(search,'generate_content_embeddings',return_value=(vectors,spans,'all-MiniLM-L6-v2')):
                            result=client.post('/v1/maintenance/backfill-embeddings').json()
                        self.assertEqual(result['data']['tweets_backfilled'],1)
                        final=repository.get_run(db,'indexing')
                        self.assertTrue(final['errors'][0]['resolved'])
                        self.assertFalse(final['errors'][1]['resolved'])
                        self.assertEqual(final['status'],'partial') # Preserve the actual historical outcome.
                        self.assertEqual(repository.get_tweet(db,'123')['raw_text'],row['raw_text'])
            finally:db.close()
