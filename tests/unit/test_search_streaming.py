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

    def test_saved_transcript_status_is_independent_of_next_fetch(self):
        from backend.tweet_intelligence import channels, repository, transcripts
        channels.add_channel(self.db, 'UC_saved', handle='@saved', name='Saved')
        repository.upsert_video(self.db, {'video_id':'saved', 'channel_id':'UC_saved',
            'url':'https://youtube.com/watch?v=saved', 'title':'Retained caption', 'transcript_status':'pending'})
        payload = transcripts.build_transcript_payload('saved','en',False,
            [{'text':'Whole retained source','start':0.0,'duration':1.0}])
        repository.upsert_transcript(self.db, {**payload, 'embeddings':[[1.0] + [0.0] * 383],
            'chunk_spans':[{'text':'Whole retained source'}]})
        for fetch_status, state in [('pending', 'complete'), ('failed', 'complete'), ('complete', 'partial')]:
            with self.subTest(fetch_status=fetch_status, state=state):
                self.db.execute('UPDATE videos SET transcript_status=?', [fetch_status])
                self.db.execute('UPDATE transcripts SET content_state=?', [state])
                for query in ('', 'retained'):
                    result = search_content(self.db, query, kind='youtube', historical=True,
                                            allow_empty=True, engine=self.engine)
                    row = result['items'][0]
                    self.assertEqual(row['capture_status'], state)
                    self.assertEqual(row['unread_media'], state != 'complete')
                    if fetch_status != 'complete':
                        self.assertTrue(any(fetch_status in warning for warning in row['coverage_warnings']))

    def test_transcript_projection_is_bounded_before_execution(self):
        from backend.tweet_intelligence import channels, repository, transcripts
        channels.add_channel(self.db, 'UC_batch', handle='batch', name='Batch')
        for index in range(17):
            vid = f'video-{index:02}'
            repository.upsert_video(self.db, {'video_id':vid, 'channel_id':'UC_batch',
                'url':f'https://youtube.com/watch?v={vid}', 'title':'Bounded search', 'transcript_status':'complete'})
            for language in ('en', 'hi'):
                payload = transcripts.build_transcript_payload(vid, language, False,
                    [{'text':f'Full {language} source {index}', 'start':0.0, 'duration':1.0}])
                repository.upsert_transcript(self.db, {**payload, 'embeddings':[[1.0] + [0.0] * 383],
                    'chunk_spans':[{'text':f'Matched {language} span {index}'}]})
        expected = search_content(self.db, 'bounded', kind='youtube', historical=True, limit=100, engine=self.engine)
        execute = self.db.execute
        batches = []
        def bounded_execute(sql, parameters=None):
            if 't.embeddings' in sql:
                self.assertIn('WHERE (t.video_id, t.language, t.is_generated) IN', sql)
                self.assertLessEqual(len(parameters), 24)
                batches.append(len(parameters) // 3)
            return execute(sql, parameters)
        self.db.execute = bounded_execute
        actual = search_content(self.db, 'bounded', kind='youtube', historical=True, limit=100, engine=self.engine)
        self.assertEqual(actual, expected)
        self.assertEqual(actual['total'], 17)
        self.assertEqual(sum(batches), 34)
        self.assertGreater(len(batches), 1)
