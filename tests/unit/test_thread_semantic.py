import unittest
import numpy as np
from unittest.mock import Mock
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.db_owner import DatabaseOwner

class TestThreadSemantic(unittest.TestCase):
    def test_member_vectors_rank_thread_without_keyword_overlap_and_exclude_negative(self):
        db=DatabaseOwner(':memory:');db.init_schema()
        try:
            for id,vector,text in [('positive',[1.0]+[0.0]*383,'Persuasive commercial proposition'),('negative',[0.0,1.0]+[0.0]*382,'Frozen Antarctic geology')]:
                repository.upsert_tweet(db,{'tweet_id':id,'thread_id':id,'clean_text':text,'embeddings':[vector],'model_name':'test-model','chunk_spans':[{'text':text,'start_char':0,'end_char':len(text)}]})
                repository.upsert_thread(db,{'thread_id':id,'members':[{'tweet_id':id,'text':text,'ordinal':0}],'tweet_ids':[id],'coverage_state':'partial'})
            engine=Mock(degraded=False,model_name='test-model')
            engine.embed_query.return_value=np.array([1.0]+[0.0]*383,dtype=np.float32)
            result=search.search_content(db,'irresistible business offer',kind='thread',engine=engine,historical=True)
            self.assertEqual([x['id'] for x in result['items']],['positive'])
            item=result['items'][0]
            self.assertEqual(item['kind'],'thread')
            self.assertIsNotNone(item['rank_components']['semantic_rank'])
            self.assertIsNone(item['rank_components']['keyword_rank'])
            self.assertEqual(item['matched_spans'],['Persuasive commercial proposition'])
            engine.model_name='incompatible-model'
            self.assertEqual(search.search_content(db,'irresistible business offer',kind='thread',engine=engine)['total'],0)
        finally:db.close()
