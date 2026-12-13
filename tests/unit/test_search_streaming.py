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
                "INSERT INTO tweets (tweet_id, url, clean_text, raw_text, embeddings, chunk_spans, model_name, collected_at, content_state) VALUES (?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2', current_timestamp, 'complete')",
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

    def test_scored_sources_release_nonwinning_chunk_spans(self):
        import gc
        import weakref
        from unittest.mock import patch
        relevant = [1.0] + [0.0] * 383
        unrelated = [0.0, 1.0] + [0.0] * 382
        for identity in ('first', 'second', 'third'):
            self.db.execute(
                "INSERT INTO tweets (tweet_id,url,clean_text,raw_text,embeddings,chunk_spans,model_name,collected_at,content_state) VALUES (?,?,'parent','parent',?,?,'all-MiniLM-L6-v2',current_timestamp,'complete')",
                [identity, 'https://x.com/i/status/' + identity,
                 [unrelated] * 16 + [relevant],
                 json.dumps([{'text': f'{identity} span {index}'} for index in range(17)])],
            )
        class Span(dict):
            pass
        references, decoded = [], []
        original_loads = json.loads
        def track(value, *args, **kwargs):
            result = original_loads(value, *args, **kwargs)
            if isinstance(result, list) and result and isinstance(result[0], dict) and 'text' in result[0]:
                gc.collect()
                self.assertLessEqual(sum(ref() is not None for ref in references), len(decoded))
                result = [Span(item) for item in result]
                references.extend(weakref.ref(item) for item in result)
                decoded.append(True)
            return result
        with patch('backend.tweet_intelligence.search.json.loads', side_effect=track):
            result = search_content(self.db, 'semantic question', kind='tweet', historical=True,
                                    engine=self.engine)
        self.assertEqual(len(decoded), 3)
        self.assertEqual(result['total'], 3)
        for item in result['items']:
            self.assertEqual(item['matched_spans'], [item['id'] + ' span 16'])
            self.assertEqual(item['rank_components']['semantic_similarity'], 1.0)
        gc.collect()
        self.assertFalse(any(ref() is not None for ref in references))

    def test_scored_parent_text_released_before_later_batches(self):
        import weakref
        from unittest.mock import patch
        source = 'Full Unicode source ' * 1000 + ' late_tail_keyword'
        for index in range(17):
            self.db.execute(
                "INSERT INTO tweets (tweet_id,url,clean_text,raw_text,embeddings,chunk_spans,model_name,collected_at,content_state) VALUES (?,?,?,?,?,?,'all-MiniLM-L6-v2',current_timestamp,'complete')",
                [str(index), 'https://x.com/i/status/' + str(index), source, source,
                 [[0.0, 1.0] + [0.0] * 382], json.dumps([{'text': str(index)}])],
            )
        class Parent(str):
            pass
        references, observed = [], []
        execute, loads = self.db.execute, json.loads
        class Result:
            def __init__(self, result): self.result = result
            def fetchmany(self, size):
                rows = self.result.fetchmany(size)
                copied = []
                for row in rows:
                    row = list(row)
                    for column in (5, 6):
                        row[column] = Parent(row[column])
                        references.append(weakref.ref(row[column]))
                    copied.append(tuple(row))
                return copied
            def close(self): self.result.close()
        self.db.execute = lambda sql, parameters=None: Result(execute(sql, parameters))
        def observe(value, *args, **kwargs):
            result = loads(value, *args, **kwargs)
            if result == [{'text': '8'}]:
                observed.append(sum(ref() is not None for ref in references[:16]))
            return result
        with patch('backend.tweet_intelligence.search.json.loads', side_effect=observe):
            result = search_content(self.db, 'late_tail_keyword', kind='tweet', historical=True,
                                    engine=self.engine)
        self.assertEqual(observed, [0])
        self.assertEqual(result['total'], 17)
        self.assertTrue(all('late_tail_keyword' in item['clean_text'] for item in result['items']))
        self.db.execute = execute
        self.assertEqual(self.db.execute("SELECT clean_text FROM tweets WHERE tweet_id='0'").fetchone()[0], source)

    def test_empty_listing_all_kinds_never_encodes_query(self):
        result = search_content(self.db, '', kind='all', allow_empty=True, engine=self.engine)
        self.assertEqual(result['total'], 0)
        self.engine.model.encode.assert_not_called()

    def test_listing_bounds_long_parent_projection_but_late_keyword_stays_searchable(self):
        from backend.tweet_intelligence import channels, repository, transcripts
        channels.add_channel(self.db, 'UC_long', handle='long', name='Long')
        repository.upsert_video(self.db, {'video_id':'long','channel_id':'UC_long',
            'url':'https://youtube.com/watch?v=long','title':'Long parent','transcript_status':'complete'})
        source='Full Unicode हिन्दी 😀 source. ' * 10000 + ' unique_tail_keyword'
        payload=transcripts.build_transcript_payload('long','en',False,
            [{'text':source,'start':0,'duration':1}])
        repository.upsert_transcript(self.db,{**payload,'model_name':self.engine.model_name, 'embeddings':[[1.0]+[0.0]*383],
            'chunk_spans':[{'text':payload['text'],'start_char':0,'end_char':len(payload['text'])}]})
        execute=self.db.execute
        observed=[]
        class ListingResult:
            def __init__(self,result):self.result=result
            def fetchmany(self,size):
                rows=self.result.fetchmany(size)
                for row in rows:
                    self_outer.assertLessEqual(len(row[6]),200)
                    # Projection: ... text(6), published_at(7), content_state(8), chunk_spans(9)
                    self_outer.assertIsNone(row[9], 'chunk_spans must not be deserialized for a listing')
                    observed.append(row[0])
                return rows
            def close(self):self.result.close()
        self_outer=self
        def bounded(sql,parameters=None):
            result=execute(sql,parameters)
            return ListingResult(result) if 'FROM transcripts t' in sql else result
        self.db.execute=bounded
        listing=search_content(self.db,'',kind='video',allow_empty=True,engine=self.engine)
        self.assertEqual(observed,['long'])
        self.assertEqual(listing['items'][0]['clean_text'],payload['text'][:200])
        self.db.execute=execute
        self.engine.model=None
        result=search_content(self.db,'unique_tail_keyword',kind='video',engine=self.engine)
        self.assertEqual(result['total'],1)
        self.assertIn('unique_tail_keyword',result['items'][0]['clean_text'])
        self.assertEqual(repository.get_transcript(self.db,'long','en',False)['text'],payload['text'])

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
        repository.upsert_transcript(self.db, {**payload, 'model_name':self.engine.model_name, 'embeddings':[[1.0] + [0.0] * 383],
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
                repository.upsert_transcript(self.db, {**payload, 'model_name':self.engine.model_name, 'embeddings':[[1.0] + [0.0] * 383],
                    'chunk_spans':[{'text':f'Matched {language} span {index}'}]})
        expected = search_content(self.db, 'bounded', kind='youtube', historical=True, limit=100, engine=self.engine)
        execute = self.db.execute
        batches = []
        transcript_sql = []
        def bounded_execute(sql, parameters=None):
            if 'FROM transcripts t' in sql:
                transcript_sql.append(sql)
                if parameters is not None:
                    self.assertEqual(len(parameters) % 3, 0)
                    batches.append(tuple(parameters))
            return execute(sql, parameters)
        self.db.execute = bounded_execute
        actual = search_content(self.db, 'bounded', kind='youtube', historical=True, limit=100, engine=self.engine)
        self.assertEqual(actual, expected)
        self.assertEqual(actual['total'], 17)
        # The nested vector column is never projected, so the allocation that used
        # to fail cannot happen: there is no oversized first attempt to recover from.
        # Wave 3A: with indexed scores the projection is one streaming scan
        # (iter_rows fetchmany bounds live rows); the old 8-row OR-clause batches
        # measured 4.57s vs 0.08s single-scan on the live archive shape.
        self.assertTrue(transcript_sql)
        self.assertFalse([sql for sql in transcript_sql if 'embeddings' in sql])
        self.assertEqual(len(transcript_sql), 1)
        self.assertEqual(batches, [])

    def test_transcript_track_keeps_its_own_semantic_score_and_span(self):
        from backend.tweet_intelligence import channels, repository, transcripts
        channels.add_channel(self.db, 'UC_tracks', handle='tracks', name='Tracks')
        repository.upsert_video(self.db, {'video_id':'tracks', 'channel_id':'UC_tracks',
            'url':'https://youtube.com/watch?v=tracks', 'title':'Two saved languages', 'transcript_status':'complete'})
        for language, text, vector in [('en', 'Relevant English parent', [1.0] + [0.0] * 383),
                                       ('hi', 'Unrelated Hindi parent', [0.0, 1.0] + [0.0] * 382)]:
            payload = transcripts.build_transcript_payload('tracks', language, False,
                [{'text':text, 'start':0.0, 'duration':1.0}])
            repository.upsert_transcript(self.db, {**payload, 'model_name':self.engine.model_name, 'embeddings':[vector],
                'chunk_spans':[{'text':text}]})
        result = search_content(self.db, 'question without keyword overlap', kind='youtube', historical=True, engine=self.engine)
        self.assertEqual(result['total'], 1)
        item = result['items'][0]
        self.assertEqual(item['language'], 'en')
        self.assertEqual(item['matched_spans'], ['Relevant English parent'])
        self.assertEqual(item['rank_components']['semantic_similarity'], 1.0)

    def test_alternate_tracks_do_not_consume_canonical_top100_slots(self):
        from backend.tweet_intelligence import channels, repository, transcripts
        channels.add_channel(self.db, 'UC_limit', handle='limit', name='Limit')
        for index in range(102):
            vid = f'limit-{index:03}'
            repository.upsert_video(self.db, {'video_id':vid, 'channel_id':'UC_limit',
                'url':f'https://youtube.com/watch?v={vid}', 'title':'Bounded retrieval', 'transcript_status':'complete'})
            for generated, vector, state in [(False, [1.0] + [0.0] * 383, 'complete'),
                                              (True, [0.8, 0.6] + [0.0] * 382, 'partial')]:
                payload = transcripts.build_transcript_payload(vid, 'en', generated,
                    [{'text':f'Parent {index} generated={generated}', 'start':0, 'duration':1}])
                repository.upsert_transcript(self.db, {**payload, 'content_state':state, 'model_name':self.engine.model_name, 'embeddings':[vector],
                    'chunk_spans':[{'text':payload['text']}]})
        result = search_content(self.db, 'bounded retrieval', kind='youtube', historical=True, limit=100, engine=self.engine)
        self.assertEqual(result['total'], 100)
        self.assertEqual(len({item['id'] for item in result['items']}), 100)
        for item in result['items']:
            self.assertFalse(item['is_generated'])
            self.assertFalse(item['unread_media'])
            self.assertEqual(item['capture_status'], 'complete')
            self.assertEqual(item['rank_components']['semantic_similarity'], 1.0)

    def test_storage_read_errors_are_not_retried_as_memory_pressure(self):
        import duckdb
        failure = duckdb.IOException('source read failed')
        queries = []
        class UnreadableSource:
            def execute(self, sql, parameters=None):
                if parameters is None:
                    return Mock(fetchall=lambda: [('video', 'en', False)])
                queries.append(parameters)
                raise failure
        with self.assertRaises(duckdb.IOException) as raised:
            search_content(UnreadableSource(), 'question', kind='video', engine=self.engine)
        self.assertIs(raised.exception, failure)
        self.assertEqual(len(queries), 1)
