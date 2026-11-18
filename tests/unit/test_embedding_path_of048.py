"""The embedding path is one atomic tuple and one visible outcome (OF-048/049/065/081).

Four defects, one silence: a complete source stored with no vectors, or with vectors and
spans that disagreed, and nothing saying which had happened. These tests pin the rules the
rebuild makes explicit, and pin that an encoder outage never costs the source.
"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

VECTOR = [[1.0] + [0.0] * 383]
SPANS = [{'text': 'Source words.', 'start_char': 0, 'end_char': 13}]


class EmbeddingPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = DatabaseOwner(self.root / 'test.duckdb')
        self.db.init_schema()

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def outcome(self, text, **data):
        payload = {'tweet_id': 'outcome', 'clean_text': text, **data}
        return repository._auto_embed(payload, text), payload

    def test_outcome_says_which_of_four_things_happened(self):
        self.assertEqual(self.outcome('', )[0], 'empty')
        with patch.object(search, 'generate_content_embeddings', side_effect=RuntimeError('model gone')):
            self.assertEqual(self.outcome('Source words.')[0], 'unavailable')
        with patch.object(search, 'generate_content_embeddings', return_value=([], [], 'all-MiniLM-L6-v2')):
            self.assertEqual(self.outcome('Source words.')[0], 'unavailable')
        with patch.object(search, 'generate_content_embeddings', return_value=(VECTOR, SPANS, 'all-MiniLM-L6-v2')):
            self.assertEqual(self.outcome('Source words.')[0], 'computed')
        self.assertEqual(self.outcome('Source words.', embeddings=VECTOR, chunk_spans=SPANS)[0], 'provided')

    def test_empty_source_never_carries_a_vector_or_a_placeholder_span(self):
        outcome, payload = self.outcome('', embeddings=VECTOR, chunk_spans=SPANS, model_name='all-MiniLM-L6-v2')
        self.assertEqual(outcome, 'empty')
        self.assertIsNone(payload['embeddings'])
        self.assertEqual(payload['chunk_spans'], '[]')
        self.assertIsNone(payload['model_name'])

    def test_vectors_without_spans_are_dropped_and_recomputed_not_stored_half_consistent(self):
        with patch.object(search, 'generate_content_embeddings', return_value=(VECTOR, SPANS, 'all-MiniLM-L6-v2')) as encode:
            outcome, payload = self.outcome('Source words.', embeddings=VECTOR, chunk_spans=[], model_name='stale')
        self.assertEqual(outcome, 'computed')
        encode.assert_called_once()
        self.assertEqual(payload['chunk_spans'], SPANS)
        self.assertEqual(payload['model_name'], 'all-MiniLM-L6-v2')

    def test_encoder_outage_keeps_the_complete_source_and_stores_no_half_tuple(self):
        with patch.object(search, 'generate_content_embeddings', side_effect=RuntimeError('model gone')):
            stored = repository.upsert_tweet(self.db, {'tweet_id': 't1', 'clean_text': 'Full post retained.'})
        self.assertEqual(stored['clean_text'], 'Full post retained.')
        self.assertIsNone(stored['embeddings'])
        self.assertEqual(stored['chunk_spans'], [])
        self.assertIsNone(stored['model_name'])

    def test_x_batch_survives_an_encoder_outage_and_names_the_item(self):
        with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
            from backend.tweet_intelligence.core import create_app
            app = create_app(
                db_owner=self.db,
                config_manager=ConfigManager(self.root / 'settings.json'),
                staging_dir=self.root / 'staging',
                errors_log_path=self.root / 'errors.log',
                backup_dir=self.root / 'backups',
            )
            with TestClient(app) as client:
                repository.create_run(self.db, run_id='outage', source='x', trigger='manual')
                with patch.object(search, 'generate_content_embeddings', side_effect=RuntimeError('model gone')):
                    result = client.post('/v1/x/batches', json={'run_id': 'outage', 'records': [
                        {'kind': 'tweet', 'tweet_id': 'outage-1', 'author_handle': '@outage',
                         'raw_text': 'Full post written while the encoder was down.'},
                    ]})
                self.assertEqual(result.status_code, 200, result.text)
                stored = repository.get_tweet(self.db, 'outage-1')
                self.assertEqual(stored['clean_text'], 'Full post written while the encoder was down.')
                self.assertIsNone(stored['embeddings'])
                errors = repository.get_run(self.db, 'outage')['errors']
                named = [e for e in errors if e.get('code') == 'EMBEDDING_FAILED']
                self.assertEqual([e['item_id'] for e in named], ['outage-1'])
                self.assertTrue(named[0]['retryable'])
                self.assertFalse(named[0]['resolved'])


if __name__ == '__main__':
    unittest.main()
