"""Source offsets must describe preserved text, never placeholder metadata."""
import json
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestEmbeddingSourceSpans(unittest.TestCase):
    def test_degraded_empty_vector_is_repairable_and_not_counted_as_success(self):
        db = DatabaseOwner(':memory:'); db.init_schema()
        try:
            db.execute("INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, content_state, embeddings) VALUES ('deferred', 'https://x.com/i/status/deferred', 'Preserved source', 'Preserved source', CURRENT_TIMESTAMP, 'complete', []::FLOAT[384][])")
            engine = search.EmbeddingEngine(lazy=True)
            with patch.object(search, 'get_default_engine', return_value=engine):
                app = create_app(db_owner=db)
            app.state.embedding_engine = engine
            client = TestClient(app)
            first = client.post('/v1/maintenance/backfill-embeddings').json()['data']
            self.assertEqual(first['total_backfilled'], 0)
            self.assertEqual(len(first['errors']), 1)
            self.assertEqual(repository.get_tweet(db, 'deferred')['raw_text'], 'Preserved source')
            engine.embed_chunks = Mock(side_effect=lambda chunks: [[1.0] + [0.0] * 383 for _ in chunks])
            second = client.post('/v1/maintenance/backfill-embeddings').json()['data']
            self.assertEqual(second['total_backfilled'], 1)
            self.assertEqual(second['errors'], [])
            self.assertEqual(len(repository.get_tweet(db, 'deferred')['embeddings']), 1)
        finally:
            db.close()

    def test_empty_source_does_not_encode_metadata_or_load_model(self):
        with patch.object(search, 'get_default_engine') as load:
            for text in ['', '  \n ']:
                vectors, spans, _ = search.generate_content_embeddings(text, fallback_text='Invented metadata')
                self.assertEqual((vectors, spans), ([], []))
            load.assert_not_called()

    def test_whitespace_preserves_offsets_into_exact_parent(self):
        engine = search.EmbeddingEngine(lazy=True)
        engine.embed_chunks = Mock(side_effect=lambda chunks: [[1.0] + [0.0] * 383 for _ in chunks])
        text = '  Original source words.  \n'
        vectors, spans, _ = search.generate_content_embeddings(text, engine=engine)
        self.assertEqual(len(vectors), len(spans))
        for span in spans:
            self.assertEqual(span['text'], text[span['start_char']:span['end_char']])
        self.assertEqual(spans[0]['start_char'], 2)

    def test_owner_maintenance_clears_only_empty_parent_vectors_and_is_idempotent(self):
        db = DatabaseOwner(':memory:'); db.init_schema()
        try:
            vector = [[1.0] + [0.0] * 383]
            stale = [{'text': '[empty content]', 'start_char': 0, 'end_char': 15}]
            # Legacy rows: written before the write path refused to store a vector for a
            # source with no text, so they are seeded directly rather than through upsert.
            db.execute(
                "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, content_state, embeddings, chunk_spans) "
                "VALUES ('empty', 'u', '', '', CURRENT_TIMESTAMP, 'complete', ?::FLOAT[384][], ?::JSON)",
                [json.dumps(vector), json.dumps(stale)],
            )
            db.execute(
                "INSERT INTO articles (article_id, url, raw_text, text, collected_at, content_state, embeddings, chunk_spans) "
                "VALUES ('empty_article', 'u', '', '', CURRENT_TIMESTAMP, 'complete', ?::FLOAT[384][], ?::JSON)",
                [json.dumps(vector), json.dumps(stale)],
            )
            repository.upsert_tweet(db, {'tweet_id': 'retained', 'raw_text': 'Real source', 'embeddings': vector, 'chunk_spans': [{'text': 'Real source', 'start_char': 0, 'end_char': 11}]})
            before = repository.get_tweet(db, 'retained')
            with patch.object(search, 'get_default_engine', return_value=search.EmbeddingEngine(lazy=True)):
                app = create_app(db_owner=db)
            client = TestClient(app)
            result = client.post('/v1/maintenance/backfill-embeddings')
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()['data']['empty_parents_cleared'], 2)
            empty = repository.get_tweet(db, 'empty')
            self.assertEqual(empty['raw_text'], '')
            self.assertEqual(empty['chunk_spans'], [])
            self.assertIsNone(empty['embeddings'])
            self.assertEqual(repository.get_tweet(db, 'retained'), before)
            second = client.post('/v1/maintenance/backfill-embeddings').json()['data']
            self.assertEqual(second['empty_parents_cleared'], 0)
            self.assertEqual(second['total_backfilled'], 0)
        finally:
            db.close()
