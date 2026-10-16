import unittest
from unittest.mock import Mock
import numpy as np
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.db_owner import DatabaseOwner


class StableSearchTies(unittest.TestCase):
    def test_branch_ranks_are_independent_of_physical_insertion_order(self):
        vector = [1.0]+[0.0]*383
        engine = Mock(degraded=False,model_name='same-model')
        engine.embed_query.return_value=np.array(vector,dtype=np.float32)
        results=[]
        for order in [('b','a','c'),('c','a','b')]:
            with DatabaseOwner(':memory:') as db:
                db.init_schema()
                for identity in order:
                    repository.upsert_tweet(db,{'tweet_id':identity,'clean_text':'workflow offer',
                        'model_name':engine.model_name,'embeddings':[vector],'chunk_spans':[{'text':'workflow offer','start_char':0,'end_char':14}]})
                results.append(search.search_content(db,'workflow',historical=True,engine=engine))
        self.assertEqual(results[0],results[1])
        self.assertEqual([r['id'] for r in results[0]['items']],['a','b','c'])


if __name__=='__main__': unittest.main()
