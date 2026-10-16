"""Backfill must retain sole ownership and bind every vector to current source."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.tweet_intelligence import indexing, repository, search, transcripts
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner


spec = importlib.util.spec_from_file_location('backfill_script', Path(__file__).resolve().parents[2] / 'scripts/backfill_embeddings.py')
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


class TestBackfillContract(unittest.TestCase):
    @staticmethod
    def vectors(text, **kwargs):
        return [[1.] + [0.] * 383], [{'text': text, 'start_char': 0, 'end_char': len(text)}], 'all-MiniLM-L6-v2'

    def test_failed_http_probe_never_authorizes_direct_archive_access(self):
        with patch.object(script, 'check_server_running', return_value=False), patch.object(script, 'run_direct_backfill') as direct, patch('duckdb.connect', side_effect=AssertionError('unexpected database open')) as opened:
            with patch.object(script, 'run_http_backfill', side_effect=RuntimeError('Core unavailable')):
                with patch('sys.argv', ['backfill_embeddings.py']):
                    self.assertEqual(script.main(), 1)
            direct.assert_not_called()
            opened.assert_not_called()

    def test_direct_mode_refuses_any_listener_before_opening_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'test.duckdb'
            target.touch()
            with patch.object(script, 'check_server_running', return_value=True), patch.object(script, 'run_direct_backfill') as direct:
                with patch('sys.argv', ['backfill_embeddings.py', '--direct', '--db-path', str(target)]):
                    self.assertEqual(script.main(), 1)
            direct.assert_not_called()

    def test_source_change_during_generation_cannot_receive_stale_vectors(self):
        with DatabaseOwner(':memory:') as db:
            db.init_schema()
            repository.upsert_tweet(db, {'tweet_id': 'race', 'raw_text': 'Original source'}, embed_if_missing=False)
            app = create_app(db_owner=db)
            def mutate(text, **kwargs):
                db.execute("UPDATE tweets SET raw_text='Replacement source',clean_text='Replacement source' WHERE tweet_id='race'")
                return [[1.] + [0.] * 383], [{'text': text, 'start_char': 0, 'end_char': len(text)}], 'all-MiniLM-L6-v2'
            with patch.object(search, 'generate_content_embeddings', side_effect=mutate):
                result = TestClient(app).post('/v1/maintenance/backfill-embeddings').json()['data']
            row = repository.get_tweet(db, 'race')
            self.assertEqual(row['raw_text'], 'Replacement source')
            self.assertFalse(row['embeddings'])
            self.assertEqual(result['total_backfilled'], 0)
            self.assertTrue(any('changed' in error.lower() for error in result['errors']))

    def test_foreign_model_is_repaired_without_rewriting_source(self):
        with DatabaseOwner(':memory:') as db:
            db.init_schema()
            source = 'Exact retained source'
            repository.upsert_tweet(db, {'tweet_id': 'foreign', 'raw_text': source,
                'embeddings': [[0., 1.] + [0.] * 382], 'chunk_spans': [{'text': source}], 'model_name': 'foreign'})
            app = create_app(db_owner=db)
            with patch.object(search, 'generate_content_embeddings', return_value=(
                [[1.] + [0.] * 383], [{'text': source, 'start_char': 0, 'end_char': len(source)}], 'all-MiniLM-L6-v2')):
                result = TestClient(app).post('/v1/maintenance/backfill-embeddings').json()['data']
            self.assertEqual(result['tweets_backfilled'], 1)
            row = repository.get_tweet(db, 'foreign')
            self.assertEqual(row['raw_text'], source)
            self.assertEqual(row['model_name'], 'all-MiniLM-L6-v2')

    def test_error_update_failure_rolls_back_vector_tuple(self):
        with DatabaseOwner(':memory:') as db:
            db.init_schema()
            repository.upsert_tweet(db, {'tweet_id': 'rollback', 'raw_text': 'Retained source'}, embed_if_missing=False)
            with patch.object(search, 'generate_content_embeddings', side_effect=self.vectors), patch.object(repository, 'resolve_matching_errors', side_effect=RuntimeError('injected error-update failure')):
                result = indexing.backfill_embeddings(db)
            self.assertEqual(result['tweets_backfilled'], 0)
            self.assertEqual(result['remaining']['tweets'], 1)
            self.assertFalse(repository.get_tweet(db, 'rollback')['embeddings'])

    def test_transcript_cue_change_fences_commit_and_multi_track_error_resolution(self):
        with DatabaseOwner(':memory:') as db:
            db.init_schema()
            repository.create_run(db, run_id='tracks', source='youtube', trigger='manual')
            repository.append_run_error(db, 'tracks', {'code': 'EMBEDDING_FAILED', 'item_id': 'video', 'item_kind': 'video', 'resolved': False})
            for language in ('en', 'hi'):
                payload = transcripts.build_transcript_payload('video', language, False,
                    [{'text': f'{language} retained parent', 'start': 0, 'duration': 1}])
                repository.upsert_transcript(db, payload, embed_if_missing=False)
            def change_cues(text, **kwargs):
                if text.startswith('hi'):
                    db.execute("UPDATE transcripts SET cues='[{\"text\":\"hi retained parent\",\"start_ms\":2000,\"end_ms\":3000}]' WHERE language='hi'")
                return self.vectors(text)
            with patch.object(search, 'generate_content_embeddings', side_effect=change_cues):
                result = indexing.backfill_embeddings(db)
            self.assertEqual(result['transcripts_backfilled'], 1)
            self.assertEqual(result['remaining']['transcripts'], 1)
            self.assertTrue(any('changed' in error for error in result['errors']))
            self.assertFalse(repository.get_run(db, 'tracks')['errors'][0]['resolved'])
            with patch.object(search, 'generate_content_embeddings', side_effect=self.vectors):
                recovered = indexing.backfill_embeddings(db)
            self.assertEqual(recovered['transcripts_backfilled'], 1)
            self.assertTrue(repository.get_run(db, 'tracks')['errors'][0]['resolved'])

    def test_offline_script_shares_source_aware_verification_and_preserves_tracks(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'archive.duckdb'
            with DatabaseOwner(target) as db:
                db.init_schema()
                repository.upsert_tweet(db, {'tweet_id': 'empty', 'raw_text': ''}, embed_if_missing=False)
                repository.upsert_article(db, {'article_id': 'article', 'text': 'Full article'}, embed_if_missing=False)
                before = {}
                for language, generated in [('en', False), ('hi', True)]:
                    payload = transcripts.build_transcript_payload('video', language, generated,
                        [{'text': f'Full {language} caption', 'start': 0, 'duration': 1}])
                    repository.upsert_transcript(db, payload, embed_if_missing=False)
                    before[(language, generated)] = repository.get_transcript(db, 'video', language, generated)
            with patch.object(script, 'check_server_running', return_value=False), patch.object(search, 'generate_content_embeddings', side_effect=self.vectors):
                result = script.run_direct_backfill(target)
            self.assertEqual(result['total_backfilled'], 3)
            self.assertEqual(sum(result['remaining'].values()), 0)
            with DatabaseOwner(target) as db:
                self.assertFalse(repository.get_tweet(db, 'empty')['embeddings'])
                for (language, generated), original in before.items():
                    current = repository.get_transcript(db, 'video', language, generated)
                    for field in ('embeddings', 'chunk_spans', 'model_name'):
                        original.pop(field, None)
                        current.pop(field, None)
                    self.assertEqual(current, original)

    def test_cli_exit_requires_verified_remaining_counts_and_no_item_errors(self):
        for errors, remaining, expected in [([], 0, 0), (['failure'], 0, 1), ([], 1, 1)]:
            with self.subTest(errors=errors, remaining=remaining), patch.object(script, 'run_http_backfill', return_value={
                'errors': errors, 'remaining': {'tweets': remaining, 'articles': 0, 'transcripts': 0}}), patch('builtins.print'):
                with patch('sys.argv', ['backfill_embeddings.py']):
                    self.assertEqual(script.main(), expected)
