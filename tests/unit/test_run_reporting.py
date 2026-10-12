"""Run reporting must preserve archive counts and use real schedules/timestamps."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestRunReporting(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.owner = DatabaseOwner(self.root / 'archive.duckdb')
        self.owner.init_schema()

    def tearDown(self):
        self.owner.close()
        self.folder.cleanup()

    def test_terminal_acknowledgments_do_not_replace_committed_new_update_counts(self):
        repository.create_run(self.owner, run_id='replay', source='x', trigger='manual', counts={'records_processed': 3, 'saved': 1, 'updated': 2})
        outcome, run = repository.finish_manual_run(self.owner, 'replay', status='success', finished_at=datetime.now(timezone.utc), counts={'saved': 3, 'failed': 0})
        self.assertEqual(outcome, 'finished')
        self.assertEqual(run['counts'], {'records_processed': 3, 'saved': 1, 'updated': 2, 'failed': 0})

    def test_last_complete_accepts_success_but_not_partial(self):
        now = datetime.now(timezone.utc)
        repository.create_run(self.owner, run_id='complete', source='youtube', status='success', finished_at=now - timedelta(minutes=1))
        repository.create_run(self.owner, run_id='partial', source='youtube', status='partial', finished_at=now)
        self.assertEqual(repository.get_last_completed_run(self.owner, 'youtube')['run_id'], 'complete')

    def test_status_uses_both_runs_real_attempt_time_and_configured_due_time(self):
        cfg = ConfigManager(self.root / 'settings.json')
        cfg.update_settings({'schedule': {'x_time':'07:00', 'youtube_time':'09:30', 'timezone':'America/New_York'}, 'x':{'last_automatic_date':'2026-10-06'}, 'youtube':{'last_automatic_date':'2026-10-06'}})
        now = datetime(2026, 10, 6, 22, 0, tzinfo=timezone.utc)
        x_started = now - timedelta(minutes=2)
        with patch.object(search, 'get_default_engine', return_value=Mock()):
            from backend.tweet_intelligence.core import create_app
            app = create_app(db_owner=self.owner, config_manager=cfg, staging_dir=self.root/'staging', errors_log_path=self.root/'errors.log', backup_dir=self.root/'backups')
        class FixedDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return now.astimezone(tz) if tz is not None else now.replace(tzinfo=None)
        with patch('backend.tweet_intelligence.core.datetime', FixedDateTime):
            with TestClient(app) as client:
                repository.create_run(self.owner, run_id='x-active', source='x', started_at=x_started)
                repository.create_run(self.owner, run_id='yt-active', source='youtube', started_at=now)
                data = client.get('/v1/status').json()['data']
        self.assertEqual({r['run_id'] for r in data['active_runs']}, {'x-active','yt-active'})
        self.assertEqual(datetime.fromisoformat(data['sources']['x']['last_attempted_at']), x_started)
        self.assertEqual(datetime.fromisoformat(data['schedule']['next_due_time']), datetime.fromisoformat('2026-10-07T07:00:00-04:00'))
        self.assertEqual(data['schedule']['time_zone'], 'America/New_York')

    def test_pending_only_finish_cannot_fabricate_committed_archive_counts(self):
        repository.create_run(self.owner, run_id='pending', source='x', trigger='manual')
        outcome, run = repository.finish_manual_run(self.owner, 'pending', status='partial', finished_at=datetime.now(timezone.utc), counts={'saved':7,'failed':0,'queued_at_finish':7})
        self.assertEqual(outcome,'finished')
        self.assertEqual(run['status'],'partial')
        self.assertEqual(run['counts']['saved'],0)
        self.assertEqual(run['counts']['updated'],0)
        self.assertEqual(run['counts']['records_processed'],0)
        self.assertEqual(run['counts']['queued_at_finish'],7)

    def test_saved_total_matches_library_canonical_sources_not_storage_rows(self):
        now = datetime.now(timezone.utc)
        for identity in ('root', 'standalone'):
            self.owner.execute('INSERT INTO tweets(tweet_id,url,raw_text,clean_text,collected_at,content_state) VALUES (?,?,?,?,?,?)', [identity,'https://x.com/i/status/'+identity,'saved text','saved text',now,'complete'])
        for identity in ('root', 'thread-only'):
            repository.upsert_thread(self.owner, {'thread_id':identity, 'members':[{'tweet_id':identity,'text':'saved thread'}], 'coverage_state':'partial'})
        self.owner.execute('INSERT INTO articles(article_id,url,text,raw_text,collected_at,content_state) VALUES (?,?,?,?,?,?)', ['root','https://x.com/i/article/root','saved article','saved article',now,'complete'])
        repository.upsert_channel(self.owner, {'channel_id':'UC_test','name':'Test','rss_url':'https://www.youtube.com/feeds/videos.xml?channel_id=UC_test'})
        repository.upsert_video(self.owner, {'video_id':'video','channel_id':'UC_test','title':'Saved video','url':'https://www.youtube.com/watch?v=video'})
        from backend.tweet_intelligence.transcripts import build_transcript_payload
        for language, generated in [('en',False),('en',True),('es',False)]:
            repository.upsert_transcript(self.owner, build_transcript_payload('video',language,generated,[{'text':'full source','start':0,'duration':1}]))
        # An orphan track cannot be listed; the aggregate must use the same joins.
        repository.upsert_transcript(self.owner, build_transcript_payload('missing-video','en',False,[{'text':'retained orphan','start':0,'duration':1}]))
        engine = Mock(degraded=True)
        with patch.object(search,'get_default_engine',return_value=engine):
            from backend.tweet_intelligence.core import create_app
            app = create_app(db_owner=self.owner,config_manager=ConfigManager(self.root/'settings.json'),staging_dir=self.root/'staging',errors_log_path=self.root/'errors.log',backup_dir=self.root/'backups')
            with TestClient(app) as client:
                listing = client.get('/v1/search').json()['data']
                status = client.get('/v1/status').json()['data']
        self.assertEqual(listing['total'],5)
        self.assertEqual(status['counters']['new_saved'],listing['total'])
        # Raw source counts keep their separate reporting semantics.
        self.assertEqual(status['sources']['x']['items_count'],2)
        self.assertEqual(status['sources']['youtube']['items_count'],4)
