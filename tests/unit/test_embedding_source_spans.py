"""Source offsets must describe preserved text, never placeholder metadata."""
import json
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestEmbeddingSourceSpans(unittest.TestCase):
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
            repository.upsert_tweet(db, {'tweet_id': 'empty', 'raw_text': '', 'embeddings': vector, 'chunk_spans': stale})
            repository.upsert_article(db, {'article_id': 'empty_article', 'text': '', 'embeddings': vector, 'chunk_spans': stale})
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
