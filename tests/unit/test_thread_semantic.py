import unittest
import numpy as np
from unittest.mock import Mock
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.db_owner import DatabaseOwner

class TestThreadSemantic(unittest.TestCase):
    def test_thread_search_reads_only_retained_member_vectors(self):
        db = DatabaseOwner(':memory:'); db.init_schema()
        try:
            members = []
            for index in range(11):
                identity = f'member-{index}'
                text = f'Parent passage {index}'
                vector = [1.0] + [0.0] * 383 if index == 10 else [0.0, 1.0] + [0.0] * 382
                repository.upsert_tweet(db, {'tweet_id': identity, 'thread_id': None if index == 10 else 'root', 'clean_text': text,
                    'embeddings': [vector], 'model_name': 'test-model',
                    'chunk_spans': [{'text': text, 'start_char': 0, 'end_char': len(text)}]})
                members.append({'tweet_id': identity, 'text': text, 'ordinal': index})
            repository.upsert_thread(db, {'thread_id': 'root', 'members': members,
                'tweet_ids': [m['tweet_id'] for m in members], 'coverage_state': 'partial'})
            execute = db.execute; reads = []
            def record(sql, parameters=None):
                if 'SELECT tweet_id, embeddings, chunk_spans FROM tweets' in sql:
                    reads.append((sql, parameters))
                return execute(sql, parameters)
            db.execute = record
            engine = Mock(degraded=False, model_name='test-model')
            engine.embed_query.return_value = np.array([1.0] + [0.0] * 383, dtype=np.float32)
            result = search.search_content(db, 'semantic query', kind='thread', engine=engine, historical=True)
            self.assertEqual(result['items'][0]['matched_spans'], ['Parent passage 10'])
            self.assertEqual(len(result['items'][0]['thread_nodes']), 11)
            self.assertTrue(reads)
            for sql, parameters in reads:
                self.assertIn('WHERE tweet_id IN', sql)
                self.assertLessEqual(len(parameters) - 1, 8)
            self.assertEqual({identity for _, args in reads for identity in args[:-1]}, {m['tweet_id'] for m in members})
        finally:
            db.close()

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
