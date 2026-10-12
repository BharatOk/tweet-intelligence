import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner

class DurableErrorContract(unittest.TestCase):
    def test_recovery_resolves_old_errors_without_crossing_kind_or_code(self):
        db = DatabaseOwner(':memory:'); db.init_schema()
        try:
            repository.create_run(db, run_id='old', source='x', trigger='manual',
                                  started_at=datetime(2020, 1, 1, tzinfo=timezone.utc))
            for kind, code in [('tweet', 'EMBEDDING_FAILED'), ('article', 'EMBEDDING_FAILED'),
                               ('tweet', 'DB_COMMIT_FAILED')]:
                repository.append_run_error(db, 'old', {
                    'source': 'x', 'item_id': '123', 'item_kind': kind,
                    'code': code, 'message': 'Retained source needs recovery',
                })
            for index in range(51):
                repository.create_run(db, run_id=f'new_{index}', source='x', trigger='manual')
            self.assertEqual(repository.resolve_matching_errors(
                db, item_id='123', item_kind='tweet', error_code='EMBEDDING_FAILED'), 1)
            errors = repository.get_run(db, 'old')['errors']
            self.assertTrue(errors[0]['resolved'])
            self.assertIn('resolved_at', errors[0])
            self.assertFalse(errors[1]['resolved'])
            self.assertFalse(errors[2]['resolved'])
            self.assertEqual(repository.resolve_matching_errors(
                db, item_id='123', item_kind='tweet', error_code='EMBEDDING_FAILED'), 0)
        finally:
            db.close()

    def test_error_api_returns_newest_unresolved_before_legacy_and_resolved(self):
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from backend.tweet_intelligence.core import create_app
        from backend.tweet_intelligence.config import ConfigManager
        with tempfile.TemporaryDirectory() as folder:
            db = DatabaseOwner(':memory:'); db.init_schema()
            try:
                app = create_app(db_owner=db, config_manager=ConfigManager(Path(folder)/'settings.json'))
                errors = [
                    {'code':'legacy','resolved':False},
                    {'code':'older','last_seen_at':'2026-10-12T03:00:00Z'},
                    {'code':'newest','last_seen_at':'2026-10-12T00:25:51-04:00'},
                    {'code':'resolved','last_seen_at':'2026-10-12T05:00:00Z','resolved':True},
                    {'code':'invalid','timestamp':'bad date'},
                ]
                with patch.object(repository,'list_errors',return_value=errors):
                    result=TestClient(app).get('/v1/errors?limit=3').json()['data']
                self.assertEqual([e['code'] for e in result['items']],['newest','older','legacy'])
                self.assertEqual(result['total'],5)
                self.assertTrue(result['has_more'])
                self.assertNotIn('timestamp',result['items'][2])
            finally: db.close()

    def test_duplicate_observations_update_occurrence_without_losing_item_kind(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                repository.create_run(db,run_id='r',source='x',trigger='manual')
                error={'source':'x','code':'X_BATCH_QUEUED','message':'Actual batch not acknowledged','item_id':'123','item_kind':'tweet','retryable':True}
                repository.append_run_error(db,'r',error)
                first=repository.get_run(db,'r')['errors'][0]
                for key in ['action','technical_context','first_seen_at','last_seen_at','resolved']:self.assertIn(key,first)
                datetime.fromisoformat(first['first_seen_at'])
                repository.append_run_error(db,'r',error)
                errors=repository.get_run(db,'r')['errors'];self.assertEqual(len(errors),1)
                self.assertEqual(errors[0]['first_seen_at'],first['first_seen_at'])
                self.assertGreaterEqual(errors[0]['last_seen_at'],first['last_seen_at'])
                repository.append_run_error(db,'r',{**error,'item_kind':'article'})
                self.assertEqual(len(repository.get_run(db,'r')['errors']),2)
            finally:db.close()

    def test_terminal_error_has_same_complete_durable_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                repository.create_run(db,run_id='r',source='x',trigger='manual')
                repository.finish_manual_run(db,'r','partial',datetime.now(timezone.utc),{'saved':0,'failed':1},error={'source':'x','code':'MANUAL_RUN_FAILED','message':'Source failure'})
                error=repository.get_run(db,'r')['errors'][0]
                for key in ['action','technical_context','retryable','first_seen_at','last_seen_at','resolved']:self.assertIn(key,error)
            finally:db.close()
