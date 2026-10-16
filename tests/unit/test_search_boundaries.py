import math
import unittest
from unittest.mock import Mock

import numpy as np
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestSearchBoundaries(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:'); self.db.init_schema()
        self.engine = Mock(degraded=False, model_name='all-MiniLM-L6-v2')
        self.engine.embed_query.return_value = np.array([1.0] + [0.0] * 383, dtype=np.float32)

    def tearDown(self):
        self.db.close()

    def add(self, ident, text, cosine):
        vector = [[cosine, math.sqrt(1 - cosine**2)] + [0.0] * 382]
        repository.upsert_tweet(self.db, {'tweet_id': ident, 'clean_text': text, 'raw_text': text,
            'embeddings': vector, 'model_name': self.engine.model_name, 'chunk_spans': [{'text': text, 'start_char': 0, 'end_char': len(text)}]})

    def test_noise_is_excluded_but_paraphrase_and_keyword_fallback_survive(self):
        self.add('noise', 'Cold email workflow', .148)
        self.add('meaning', 'Unfamiliar vocabulary', .272)
        self.add('keyword', 'Antarctic stratigraphy', .01)
        result = search.search_content(self.db, 'Antarctic stratigraphy', kind='tweet', engine=self.engine)
        self.assertEqual({x['id'] for x in result['items']}, {'meaning', 'keyword'})
        meaning = next(x for x in result['items'] if x['id'] == 'meaning')
        self.assertIsNone(meaning['rank_components']['keyword_rank'])
        keyword = next(x for x in result['items'] if x['id'] == 'keyword')
        self.assertIsNone(keyword['rank_components']['semantic_rank'])

    def test_whole_word_keyword_and_strict_unknown_date_filter(self):
        self.add('partial_word', 'Category theory', .01)
        self.add('exact_word', 'The cat rests', .01)
        result = search.search_content(self.db, 'cat', kind='tweet', engine=self.engine)
        self.assertEqual([x['id'] for x in result['items']], ['exact_word'])
        dated = search.search_content(self.db, 'cat', kind='tweet', days=7, engine=self.engine)
        self.assertEqual(dated['total'], 0)

    def test_all_includes_stored_threads_without_inventing_publication_date(self):
        repository.upsert_thread(self.db, {'thread_id': 'missing_root', 'root_tweet_id': 'missing_root',
            'members': [{'tweet_id': 'missing_root', 'text': 'Canonical authored thread'}], 'coverage_state': 'partial'})
        result = search.search_content(self.db, '', kind='all', engine=self.engine, allow_empty=True)
        self.assertEqual([(x['kind'], x['date']) for x in result['items']], [('thread', 'unknown')])
        dated = search.search_content(self.db, '', kind='all', days=7, engine=self.engine, allow_empty=True)
        self.assertEqual(dated['total'], 0)

    def test_search_excerpt_does_not_replace_full_parent_or_merge_distinct_kinds(self):
        text = 'Canonical phrase ' + 'source ' * 500
        self.add('same', text, .3)
        repository.upsert_article(self.db, {'article_id': 'same', 'text': text, 'model_name': self.engine.model_name, 'embeddings': [[1.0] + [0.0] * 383],
            'chunk_spans': [{'text': text, 'start_char': 0, 'end_char': len(text)}]})
        result = search.search_content(self.db, 'Canonical phrase', kind='all', engine=self.engine)
        self.assertEqual({x['kind'] for x in result['items']}, {'tweet', 'article'})
        self.assertTrue(all(len(x['clean_text']) <= 280 for x in result['items']))
        self.assertEqual(repository.get_tweet(self.db, 'same')['raw_text'], text)
        self.assertEqual(repository.get_article(self.db, 'same')['text'], text)
