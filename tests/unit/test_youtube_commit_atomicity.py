"""YouTube source commit boundaries on a disposable database only."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.tweet_intelligence import channels, core, repository, search, transcripts
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class YouTubeCommitAtomicity(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        self.addCleanup(self.db.close)
        self.config = ConfigManager(str(Path(self.directory.name) / 'settings.json'))
        self.config.update_settings({'storage': {'data_dir': self.directory.name}})
        channels.add_channel(self.db, 'UC_atomic', name='Atomic')
        repository.upsert_video(self.db, {'video_id':'source', 'channel_id':'UC_atomic',
            'title':'Original title', 'url':'https://youtube.com/watch?v=source'})
        self.payload = dict(transcripts.build_transcript_payload('source', 'en', False,
            [{'text':'Complete Unicode source — retained.', 'start':0, 'duration':2}]),
            status='complete', _staging_path=str(Path(self.directory.name) / 'candidate.json'))
        Path(self.payload['_staging_path']).write_text('retained candidate', encoding='utf-8')

    def run_pipeline(self, encode, acknowledge):
        with patch.object(core, 'get_config_manager', return_value=self.config), \
             patch.object(core.rss, 'sync_channel_feed', return_value={'channel_id':'UC_atomic','gap_detected':False}), \
             patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=self.payload), \
             patch.object(search, 'generate_content_embeddings', side_effect=encode), \
             patch.object(core.youtube_worker, 'acknowledge_staged', side_effect=acknowledge):
            return core.run_youtube_pipeline(self.db, video_ids=['source'])

    def test_video_write_failure_rolls_back_parent_and_retains_staging(self):
        original = repository.upsert_video
        acks = []
        def fail_completion(db, data, **kwargs):
            if data.get('transcript_status') == 'complete':
                raise RuntimeError('Injected video completion failure')
            return original(db, data, **kwargs)
        vector = ([[1.0]+[0.0]*383], [{'text':self.payload['text'],'start_char':0,
                   'end_char':len(self.payload['text'])}], 'all-MiniLM-L6-v2')
        with patch.object(repository, 'upsert_video', side_effect=fail_completion):
            with self.assertRaisesRegex(RuntimeError, 'Injected video completion failure'):
                self.run_pipeline(lambda *a, **k: vector, lambda *a: acks.append(a))
        self.assertIsNone(repository.get_transcript(self.db, 'source', 'en', False))
        self.assertNotEqual(repository.get_video(self.db, 'source')['transcript_status'], 'complete')
        self.assertEqual(acks, [])
        self.assertTrue(Path(self.payload['_staging_path']).exists())
        result = self.run_pipeline(lambda *a, **k: vector, lambda *a: acks.append(a))
        self.assertEqual(result['transcripts_completed'], 1)
        self.assertEqual(len(acks), 1)
        self.assertEqual(repository.get_video(self.db, 'source')['transcript_status'], 'complete')
        parent = repository.get_transcript(self.db, 'source', 'en', False)
        for key in ('text','cues','raw_cues','content_sha256'):
            self.assertEqual(parent[key], self.payload[key])
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM transcripts').fetchone()[0], 1)

    def test_empty_prepared_vectors_do_not_retry_encoder_under_commit_lock(self):
        calls = []
        def encode(*args, **kwargs):
            calls.append((args, kwargs))
            return [], [], 'all-MiniLM-L6-v2'
        result = self.run_pipeline(encode, lambda *a: None)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result['transcripts_completed'], 1)
        self.assertTrue(result['errors'])
        self.assertEqual(repository.get_transcript(self.db, 'source', 'en', False)['text'], self.payload['text'])


if __name__ == '__main__':
    unittest.main()
