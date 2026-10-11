"""An encoder outage must not lose valid vectors or retain stale ones."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner


class EmbeddingRecapture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DatabaseOwner(Path(self.tmp.name) / 'test.duckdb')
        self.db.init_schema()

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def check_recapture(self, kind, changed=False, cue_change=False, missing=None):
        field = 'clean_text' if kind == 'tweet' else 'text'
        key = 'video_id' if kind == 'transcript' else kind + '_id'
        upsert = getattr(repository, 'upsert_' + kind)
        original = {key: 'outage_' + kind, field: 'Original complete source.',
                    'content_state': 'complete', 'embeddings': [[1.0] + [0.0] * 383],
                    'chunk_spans': [{'text': 'Original complete source.', 'start_char': 0, 'end_char': 25}],
                    'model_name': 'all-MiniLM-L6-v2'}
        if kind == 'transcript':
            original['cues'] = [{'text': original[field], 'start_ms': 0, 'duration_ms': 1000}]
        before = upsert(self.db, original.copy())
        incoming = {**original, 'embeddings': [], 'chunk_spans': []}
        if missing:
            incoming.pop('embeddings')
        if changed:
            incoming[field] = 'Changed complete source.'
        if cue_change:
            incoming['cues'] = [{'text': original[field], 'start_ms': 9000, 'duration_ms': 1000}]
        # Actual repository SQL and typed vectors; only model acquisition is unavailable.
        with patch('backend.tweet_intelligence.search.generate_content_embeddings', return_value=([], [], 'all-MiniLM-L6-v2')):
            after = upsert(self.db, incoming)
        self.assertEqual(after[field], incoming[field])
        if changed or cue_change:
            self.assertFalse(after['embeddings'], 'Changed source must never retain old vectors')
            self.assertEqual(after['chunk_spans'], [])
        else:
            self.assertEqual(after['embeddings'], before['embeddings'])
            self.assertEqual(after['chunk_spans'], before['chunk_spans'])
        return upsert, incoming

    def test_unchanged_source_retains_matching_vectors_during_outage(self):
        for kind in ('tweet', 'article', 'transcript'):
            with self.subTest(kind=kind):
                self.check_recapture(kind)

    def test_changed_source_invalidates_old_vectors_and_spans(self):
        for kind in ('tweet', 'article', 'transcript'):
            with self.subTest(kind=kind):
                self.check_recapture(kind, changed=True)

    def test_changed_transcript_timing_invalidates_old_chunk_alignment(self):
        self.check_recapture('transcript', cue_change=True)

    def test_null_vectors_follow_the_same_source_identity_rule(self):
        for kind in ('tweet', 'article', 'transcript'):
            for changed in (False, True):
                with self.subTest(kind=kind, changed=changed):
                    self.check_recapture(kind, changed=changed, missing=True)

    def test_recovered_encoder_replaces_vectors_for_current_source(self):
        upsert, incoming = self.check_recapture('tweet', changed=True)
        vectors = [[0.0, 1.0] + [0.0] * 382]
        spans = [{'text': incoming['clean_text'], 'start_char': 0, 'end_char': len(incoming['clean_text'])}]
        with patch('backend.tweet_intelligence.search.generate_content_embeddings', return_value=(vectors, spans, 'all-MiniLM-L6-v2')):
            row = upsert(self.db, incoming)
        self.assertEqual([list(vector) for vector in row['embeddings']], vectors)
        self.assertEqual(row['chunk_spans'], spans)
