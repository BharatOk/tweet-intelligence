from pathlib import Path
import tempfile
import unittest
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository

class TestThreadClaimRepair(unittest.TestCase):
    def test_only_known_invalid_revision_is_downgraded_without_text_loss(self):
        with tempfile.TemporaryDirectory() as folder:
            db=DatabaseOwner(Path(folder)/'test.duckdb');db.init_schema()
            try:
                reason='Authored prefix retained across viewport traversal, settled at source bottom, and each member verified on its canonical page.'
                for id,revision in [('invalid',1),('new',2)]:
                    repository.upsert_thread(db,{'thread_id':id,'tweet_ids':[id], 'members':[{'tweet_id':id,'text':'Retained text','verification':'observed'}], 'coverage_state':'complete','coverage':{'reason':reason,'verification_revision':revision}})
                self.assertEqual(repository.invalidate_insertion_order_thread_claims(db),['invalid'])
                invalid=repository.get_thread(db,'invalid')
                self.assertEqual(invalid['coverage_state'],'partial')
                self.assertEqual(invalid['members'][0]['text'],'Retained text')
                self.assertEqual(invalid['members'][0]['verification'],'uncertain')
                self.assertEqual(repository.get_thread(db,'new')['coverage_state'],'complete')
                self.assertEqual(repository.invalidate_insertion_order_thread_claims(db),[])
            finally:db.close()
