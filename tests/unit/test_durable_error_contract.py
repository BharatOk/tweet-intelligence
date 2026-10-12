import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner

class DurableErrorContract(unittest.TestCase):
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
