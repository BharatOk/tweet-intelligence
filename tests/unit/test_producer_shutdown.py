"""Producer shutdown must precede storage ownership release."""
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import core, repository, scheduler
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class ProducerShutdown(unittest.TestCase):
    def test_timed_out_producer_handle_is_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = scheduler.SchedulerManager(None, ConfigManager(str(Path(directory)/'settings.json')))
            producer = Mock()
            producer.is_alive.return_value = True
            manager._runner_thread = producer
            self.assertFalse(manager.stop_background_runner())
            self.assertIs(manager._runner_thread,producer)
            self.assertTrue(manager._stop_event.is_set())
            with self.assertRaisesRegex(RuntimeError,'still stopping'):
                manager.start_background_runner(Mock())
            producer.is_alive.return_value = False
            self.assertTrue(manager.stop_background_runner())
            self.assertIsNone(manager._runner_thread)

    def test_lifespan_never_closes_owner_when_producer_failed_to_drain(self):
        with tempfile.TemporaryDirectory() as directory:
            db = DatabaseOwner(':memory:')
            self.addCleanup(db.close)
            db.init_schema()
            app = core.create_app(db_owner=db,staging_dir=Path(directory)/'staging',
                config_manager=ConfigManager(str(Path(directory)/'settings.json')))
            app.state.owns_db = True
            manager = scheduler.SchedulerManager(db,app.state.config)
            app.state.scheduler = manager
            with patch.object(manager,'start_background_runner'), \
                 patch.object(manager,'stop_background_runner',return_value=False), \
                 patch.object(db,'close',wraps=db.close) as close:
                with self.assertRaisesRegex(RuntimeError,'producers'):
                    with TestClient(app):
                        pass
                close.assert_not_called()
            self.assertEqual(db.execute('SELECT 1').fetchone()[0],1)

    def test_paused_pipeline_exits_on_shutdown_without_terminal_relabel(self):
        from backend.tweet_intelligence import channels
        with tempfile.TemporaryDirectory() as directory:
            db = DatabaseOwner(':memory:')
            self.addCleanup(db.close)
            db.init_schema()
            channels.add_channel(db,'UC_shutdown',name='Shutdown')
            repository.create_run(db,run_id='paused',source='youtube',trigger='manual',status='paused')
            config = ConfigManager(str(Path(directory)/'settings.json'))
            stop = threading.Event()
            entered = threading.Event()
            failures = []
            def wait(_seconds):
                entered.set()
                stop.wait(2)
            def work():
                try:
                    core._run_manual_youtube_pipeline(db,'paused',should_stop=stop.is_set,
                        pipeline=lambda owner, **kwargs: core.run_youtube_pipeline(owner,
                            config_manager=config,should_stop=stop.is_set,**kwargs))
                except BaseException as exc:
                    failures.append(exc)
            with patch.object(core.time,'sleep',side_effect=wait), \
                 patch.object(core.rss,'sync_channel_feed') as discover:
                producer = threading.Thread(target=work)
                producer.start()
                try:
                    self.assertTrue(entered.wait(2))
                finally:
                    stop.set()
                    producer.join(3)
            self.assertFalse(producer.is_alive())
            self.assertEqual(failures,[])
            self.assertEqual(repository.get_run(db,'paused')['status'],'paused')
            discover.assert_not_called()

    def test_completion_coordinator_exits_if_shutdown_arrives_after_pipeline(self):
        db = DatabaseOwner(':memory:')
        self.addCleanup(db.close)
        db.init_schema()
        repository.create_run(db,run_id='late_shutdown',source='youtube',trigger='manual',status='paused')
        stop = threading.Event()
        def pipeline(*args, **kwargs):
            stop.set()
            return {'transcripts_completed':0}
        with self.assertRaises(scheduler.RunShutdown):
            scheduler.complete_youtube_run(db,'late_shutdown',pipeline,should_stop=stop.is_set)
        self.assertEqual(repository.get_run(db,'late_shutdown')['status'],'paused')

    def test_shutdown_during_fetch_retains_candidate_and_staging(self):
        from backend.tweet_intelligence import channels
        with tempfile.TemporaryDirectory() as directory:
            db = DatabaseOwner(':memory:')
            self.addCleanup(db.close)
            db.init_schema()
            channels.add_channel(db,'UC_fetch',name='Fetch')
            repository.upsert_video(db,{'video_id':'source','channel_id':'UC_fetch','title':'Source',
                'url':'https://youtube.com/watch?v=source'})
            repository.create_run(db,run_id='fetch_shutdown',source='youtube',trigger='manual')
            stop = threading.Event()
            def fetch(*args, **kwargs):
                stop.set()
                self.assertTrue(kwargs['should_cancel']())
                return {'status':'cancelled'}
            config=ConfigManager(str(Path(directory)/'settings.json'))
            with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_fetch','gap_detected':False}), \
                 patch.object(core.youtube_worker,'fetch_video_transcript',side_effect=fetch), \
                 patch.object(core.youtube_worker,'acknowledge_staged') as acknowledge:
                with self.assertRaises(scheduler.RunShutdown):
                    core.run_youtube_pipeline(db,run_id='fetch_shutdown',config_manager=config,should_stop=stop.is_set)
            self.assertEqual(repository.get_run(db,'fetch_shutdown')['status'],'running')
            self.assertIsNone(repository.get_transcript(db,'source','en',False))
            acknowledge.assert_not_called()
            # Restart recovery must recover the original pending identity.
            scheduler.recover_interrupted_runs(db)
            self.assertEqual(repository.get_video(db,'source')['transcript_status'],'pending')

    def test_manual_coordinator_remains_owned_after_inner_pipeline_returns(self):
        with tempfile.TemporaryDirectory() as directory:
            db = DatabaseOwner(':memory:')
            self.addCleanup(db.close)
            db.init_schema()
            app = core.create_app(db_owner=db,staging_dir=Path(directory)/'staging')
            entered, release = threading.Event(), threading.Event()
            failures = []
            def manual(*args, **kwargs):
                # The inner pipeline can be finished while queue/finalization
                # still owns storage. The entire manual job must be counted.
                entered.set()
                if not release.wait(3):
                    raise TimeoutError('Manual coordinator not released')
            def work():
                try:
                    app.state.manual_youtube_job(db,'manual')
                except BaseException as exc:
                    failures.append(exc)
            with patch.object(core,'_run_manual_youtube_pipeline',side_effect=manual):
                producer = threading.Thread(target=work)
                producer.start()
                try:
                    self.assertTrue(entered.wait(2))
                    self.assertEqual(app.state.active_youtube_jobs,1)
                    app.state.shutdown_event.set()
                    with self.assertRaises(scheduler.RunShutdown):
                        app.state.youtube_pipeline(db)
                    self.assertEqual(app.state.active_youtube_jobs,1)
                finally:
                    release.set()
                    producer.join(3)
            self.assertFalse(producer.is_alive())
            self.assertEqual(failures,[])
            self.assertEqual(app.state.active_youtube_jobs,0)


if __name__ == '__main__':
    unittest.main()
