"""App-owned YouTube resource selection; no external requests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import channels, core, repository, search, transcripts
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class YouTubeAppResources(unittest.TestCase):
    def test_two_apps_use_only_their_config_engine_and_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            for name, include_live in [('first', False), ('second', True)]:
                with self.subTest(app=name):
                    root = Path(directory) / name
                    config = ConfigManager(str(root / 'settings.json'))
                    config.update_settings({'channels':{'include_live':include_live}})
                    db = DatabaseOwner(':memory:')
                    self.addCleanup(db.close)
                    db.init_schema()
                    channels.add_channel(db, 'UC_owned', name='Owned')
                    repository.upsert_video(db, {'video_id':'source','channel_id':'UC_owned',
                        'title':'Source','url':'https://youtube.com/watch?v=source','content_kind':'regular'})
                    app = core.create_app(db_owner=db, config_manager=config, staging_dir=root/'staging')
                    engine = object()
                    app.state.embedding_engine = engine
                    payload = dict(transcripts.build_transcript_payload('source','en',False,
                        [{'text':'Actual complete source','start':0,'duration':1}]),status='complete')
                    with patch.object(core,'get_config_manager',side_effect=AssertionError('Global config used')), \
                         patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_owned','gap_detected':False}) as feed, \
                         patch.object(core.youtube_worker,'fetch_video_transcript',return_value=payload) as fetch, \
                         patch.object(core.youtube_worker,'acknowledge_staged') as acknowledge, \
                         patch.object(search,'generate_content_embeddings',return_value=([],[],'all-MiniLM-L6-v2')) as encode:
                        response = TestClient(app).post('/v1/youtube/sync',json={})
                    self.assertEqual(response.status_code,200)
                    self.assertEqual(response.json()['data']['transcripts_completed'],1)
                    self.assertEqual(feed.call_args.kwargs['policy']['include_live'],include_live)
                    self.assertEqual(fetch.call_args.kwargs['staging_dir'],root/'staging'/'youtube')
                    self.assertIs(encode.call_args.kwargs['engine'],engine)
                    self.assertEqual(acknowledge.call_args.args[1],root/'staging'/'youtube')

    def test_manual_job_passes_app_pipeline_to_completion_coordinator(self):
        db = DatabaseOwner(':memory:')
        self.addCleanup(db.close)
        db.init_schema()
        pipeline = object()
        with patch.object(core.scheduler,'complete_youtube_run') as complete:
            core._run_manual_youtube_pipeline(db, 'owned', pipeline=pipeline)
        self.assertIs(complete.call_args.args[2],pipeline)
