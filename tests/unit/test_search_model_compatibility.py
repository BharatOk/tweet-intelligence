"""Embedding provenance applies to every source, without hiding literal text."""
import json
import unittest
from unittest.mock import Mock

import numpy as np

from backend.tweet_intelligence import search
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestSearchModelCompatibility(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        self.engine = Mock(degraded=False, model_name='all-MiniLM-L6-v2')
        self.engine.embed_query.return_value = np.array([1.] + [0.] * 383, dtype=np.float32)
        vector = [[1.] + [0.] * 383]
        text = 'Literal archive passage'
        spans = json.dumps([{'text': text, 'start_char': 0, 'end_char': len(text)}])
        self.db.execute("INSERT INTO tweets (tweet_id,url,collected_at,clean_text,raw_text,content_state,embeddings,chunk_spans,model_name) VALUES ('post','https://x.com/i/status/1',current_timestamp,?,?,'complete',?,?,?)",
                        [text, text, vector, spans, self.engine.model_name])
        self.db.execute("INSERT INTO articles (article_id,url,collected_at,text,raw_text,content_state,embeddings,chunk_spans,model_name) VALUES ('article','https://x.com/i/article/1',current_timestamp,?,?,'complete',?,?,?)",
                        [text, text, vector, spans, self.engine.model_name])
        self.db.execute("INSERT INTO youtube_channels (channel_id,name,rss_url) VALUES ('channel','Channel','https://www.youtube.com/feeds/videos.xml?channel_id=channel')")
        self.db.execute("INSERT INTO videos (video_id,channel_id,url,title,discovered_at,transcript_status) VALUES ('video','channel','https://www.youtube.com/watch?v=video','Saved video',current_timestamp,'complete')")
        self.db.execute("INSERT INTO transcripts (video_id,language,is_generated,content_sha256,cues,raw_cues,fetched_at,text,content_state,embeddings,chunk_spans,model_name) VALUES ('video','en',false,'fixture-hash','[]','[]',current_timestamp,?,'complete',?,?,?)",
                        [text, vector, spans, self.engine.model_name])

    def tearDown(self):
        self.db.close()

    def set_models(self, name):
        for table in ('tweets', 'articles', 'transcripts'):
            self.db.execute(f'UPDATE {table} SET model_name=?', [name])

    def test_only_matching_model_vectors_participate_in_semantic_ranking(self):
        for model in ('foreign-model', None, self.engine.model_name):
            with self.subTest(model=model):
                self.set_models(model)
                result = search.search_content(self.db, 'Independent meaning', engine=self.engine, historical=True)
                expected = {'tweet', 'article', 'youtube'} if model == self.engine.model_name else set()
                self.assertEqual({item['kind'] for item in result['items']}, expected)

    def test_incompatible_vectors_keep_keyword_and_listing_without_semantic_rank(self):
        self.set_models('foreign-model')
        result = search.search_content(self.db, 'Literal archive', engine=self.engine)
        self.assertEqual({item['kind'] for item in result['items']}, {'tweet', 'article', 'youtube'})
        for item in result['items']:
            self.assertIsNone(item['rank_components']['semantic_rank'])
            self.assertIsNotNone(item['rank_components']['keyword_rank'])
        listing = search.search_content(self.db, '', allow_empty=True, engine=self.engine)
        self.assertEqual(listing['total'], 3)
        transcript = next(item for item in listing['items'] if item['kind'] == 'youtube')
        self.assertEqual((transcript['language'], transcript['is_generated']), ('en', False))
        for table in ('tweets', 'articles', 'transcripts'):
            self.assertEqual(self.db.execute(f'SELECT model_name FROM {table}').fetchone()[0], 'foreign-model')
