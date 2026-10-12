import json
import unittest
from unittest.mock import Mock

import numpy as np

from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.search import EmbeddingEngine, search_content


class TestSearchStreaming(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        self.engine = EmbeddingEngine(lazy=True)
        self.engine.model = Mock()
        self.engine.model.encode.return_value = np.array([[1.0] + [0.0] * 383], dtype=np.float32)

    def tearDown(self):
        self.db.close()

    def test_later_batch_best_chunk_preserves_ranking_and_span(self):
        unrelated = [0.0, 1.0] + [0.0] * 382
        relevant = [1.0] + [0.0] * 383
        for index in range(25):
            vectors = [unrelated, relevant] if index == 24 else [unrelated]
            spans = [{'text': 'first'}, {'text': 'the matching second chunk'}]
            self.db.execute(
                "INSERT INTO tweets (tweet_id, url, clean_text, raw_text, embeddings, chunk_spans, collected_at, content_state) VALUES (?, ?, ?, ?, ?, ?, current_timestamp, 'complete')",
                [str(index), f'https://x.com/i/status/{index}', 'parent source text', 'parent source text', vectors, json.dumps(spans)],
            )
        execute = self.db.execute
        fetched, closed = [], []

        class BoundedResult:
            def __init__(self, result):
                self.result = result

            def fetchmany(self, size):
                rows = self.result.fetchmany(size)
                fetched.append(len(rows))
                return rows

            def close(self):
                closed.append(True)
                self.result.close()

        self.db.execute = lambda sql, parameters=None: BoundedResult(execute(sql, parameters))
        result = search_content(self.db, 'semantic question', kind='tweet', historical=True, engine=self.engine)
        self.assertEqual(result['total'], 1)
        self.assertEqual(result['items'][0]['id'], '24')
        self.assertEqual(result['items'][0]['matched_spans'], ['the matching second chunk'])
        self.assertEqual(fetched, [8, 8, 8, 1, 0])
        self.assertEqual(closed, [True])

    def test_empty_listing_all_kinds_never_encodes_query(self):
        result = search_content(self.db, '', kind='all', allow_empty=True, engine=self.engine)
        self.assertEqual(result['total'], 0)
        self.engine.model.encode.assert_not_called()

    def test_degraded_all_kind_search_accepts_vector_free_projection(self):
        self.engine.model = None
        result = search_content(self.db, 'keyword', kind='all', engine=self.engine)
        self.assertEqual(result['total'], 0)
        self.assertTrue(result['degraded'])
