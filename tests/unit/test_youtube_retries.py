"""Durable retry budgets and real scheduler dispatch using isolated storage."""
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import Mock,patch,MagicMock
from backend.tweet_intelligence import repository,channels,youtube_retries,core
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

class YouTubeRetries(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=DatabaseOwner(self.tmp.name+'/archive.duckdb');self.db.init_schema()
        self.config=ConfigManager(self.tmp.name+'/settings.json')
        channels.add_channel(self.db,'UC_retry',name='Retry')
        repository.upsert_video(self.db,{'video_id':'retry','channel_id':'UC_retry','title':'Retry','url':'https://www.youtube.com/watch?v=retry','transcript_status':'failed','content_kind':'regular'})
        self.now=datetime(2026,10,11,tzinfo=timezone.utc)
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def test_transient_budget_is_exact_and_exhausts(self):
        for attempt,minutes in enumerate([1,10,60]):
            self.db.execute('UPDATE videos SET retry_attempts=? WHERE video_id=?',[attempt,'retry'])
            self.assertEqual(youtube_retries.schedule_retry(self.db,'retry','timeout',now=self.now),self.now+timedelta(minutes=minutes))
        self.db.execute("UPDATE videos SET retry_attempts=3 WHERE video_id='retry'")
        self.assertIsNone(youtube_retries.schedule_retry(self.db,'retry','timeout',now=self.now))
    def test_missing_caption_and_feed_budgets(self):
        for attempt,hours in enumerate([6,24,72]):
            self.db.execute("UPDATE videos SET retry_attempts=? WHERE video_id='retry'",[attempt])
            self.assertEqual(youtube_retries.schedule_retry(self.db,'retry','no_captions',now=self.now),self.now+timedelta(hours=hours))
        for attempt,minutes in enumerate([1,5,15]):
            self.db.execute("UPDATE youtube_channels SET retry_attempts=? WHERE channel_id='UC_retry'",[attempt])
            self.assertEqual(youtube_retries.schedule_retry(self.db,'UC_retry','failed',channel=True,now=self.now),self.now+timedelta(minutes=minutes))
    def test_not_due_or_disabled_does_not_dispatch(self):
        youtube_retries.schedule_retry(self.db,'retry','failed',now=self.now)
        worker=Mock()
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now))
        self.db.execute("UPDATE youtube_channels SET enabled=FALSE WHERE channel_id='UC_retry'")
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(hours=2)))
        worker.assert_not_called()
    def test_retry_claim_persists_across_reopen_and_does_not_consume_daily_date(self):
        youtube_retries.schedule_retry(self.db,'retry','failed',now=self.now)
        self.db.close();self.db=DatabaseOwner(self.tmp.name+'/archive.duckdb');self.db.init_schema()
        before=self.config.load_settings()['youtube'].get('last_automatic_date')
        worker=Mock(return_value={'channels_synced':1,'transcripts_completed':1,'transcripts_failed':0,'gaps_detected':[]})
        run=youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(minutes=2))
        self.assertIsNotNone(run);self.assertEqual(worker.call_args.kwargs['video_ids'],['retry'])
        self.assertEqual(repository.get_run(self.db,run)['coverage']['launch_origin'],'automatic_retry')
        self.assertEqual(repository.get_video(self.db,'retry')['retry_attempts'],1)
        self.assertEqual(self.config.load_settings()['youtube'].get('last_automatic_date'),before)
        # Simulate a restart before this claimed pending video finishes.
        self.db.close();self.db=DatabaseOwner(self.tmp.name+'/archive.duckdb');self.db.init_schema()
        youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(minutes=2))
        self.assertEqual(repository.get_video(self.db,'retry')['retry_attempts'],1)
    def test_active_run_and_source_cooldown_prevent_claim(self):
        youtube_retries.schedule_retry(self.db,'retry','failed',now=self.now)
        repository.create_run(self.db,'active','youtube','manual')
        worker=Mock()
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(minutes=2)))
        repository.update_run_status(self.db,'active','failed',retry_after=self.now+timedelta(hours=1))
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(minutes=2)))
        worker.assert_not_called()
    def test_exact_retry_scope_is_applied_before_limit(self):
        self.db.execute("UPDATE videos SET transcript_status='pending' WHERE video_id='retry'")
        repository.upsert_video(self.db,{'video_id':'newer','channel_id':'UC_retry','title':'Newer','url':'https://www.youtube.com/watch?v=newer','content_kind':'regular'})
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_retry','gap_detected':False}),patch.object(core.youtube_worker,'fetch_video_transcript',return_value={'status':'failed','error':'controlled source failure'}) as fetch:
            core.run_youtube_pipeline(self.db,channel_ids=['UC_retry'],video_ids=['retry'],max_videos_per_channel=1)
        self.assertEqual(fetch.call_args.args[0],'retry');fetch.assert_called_once()

    def test_manual_alias_retry_resets_only_exact_failed_video(self):
        self.db.execute("UPDATE videos SET retry_attempts=3 WHERE video_id='retry'")
        videos,channels_=youtube_retries.requeue_manual(self.db,'https://youtu.be/retry?t=25')
        self.assertEqual(videos,['retry']);self.assertEqual(channels_,['UC_retry'])
        self.assertEqual(repository.get_video(self.db,'retry')['retry_attempts'],0)
        with self.assertRaises(ValueError):youtube_retries.requeue_manual(self.db,'https://evil.test/watch?v=retry')

    def test_retry_arriving_during_pipeline_is_drained(self):
        from backend.tweet_intelligence import scheduler
        repository.create_run(self.db,'queued_retry','youtube','manual')
        calls=[]
        def pipeline(db,run_id,**kwargs):
            calls.append(kwargs)
            if len(calls)==1:
                repository.update_run_status(db,run_id,'running',coverage={'youtube_retry_pending':{'channel_ids':['UC_retry'],'video_ids':['retry'],'all_videos':False}})
            return {'channels_synced':1,'transcripts_completed':1,'transcripts_failed':0,'gaps_detected':[]}
        result=scheduler.complete_youtube_run(self.db,'queued_retry',pipeline)
        self.assertEqual(len(calls),2);self.assertEqual(calls[1]['video_ids'],['retry'])
        self.assertEqual(result['transcripts_completed'],2)
        self.assertNotIn('youtube_retry_pending',repository.get_run(self.db,'queued_retry')['coverage'])

    def test_interrupted_add_queue_transfers_once_after_owner_restart(self):
        from backend.tweet_intelligence import scheduler
        repository.create_run(self.db,'orphan_add','youtube','manual',coverage={'youtube_channels':{'requested':['UC_retry'],'processed':[]}})
        scheduler.recover_interrupted_runs(self.db)
        self.db.close();self.db=DatabaseOwner(self.tmp.name+'/archive.duckdb');self.db.init_schema()
        worker=Mock(return_value={'channels_synced':1,'transcripts_completed':0,'transcripts_failed':0,'gaps_detected':[]})
        new=youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now)
        self.assertIsNotNone(new);self.assertEqual(worker.call_args.kwargs['channel_ids'],['UC_retry'])
        self.assertEqual(repository.get_run(self.db,'orphan_add')['coverage']['youtube_channels']['forwarded_to'],new)
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now))

    def test_stop_clears_claimed_retry_without_restarting_it(self):
        from backend.tweet_intelligence import scheduler
        youtube_retries.schedule_retry(self.db,'retry','failed',now=self.now)
        repository.create_run(self.db,'retry_stopped','youtube','manual',coverage={'youtube_retry':{'video_ids':['retry']}})
        scheduler.cancel_run(self.db,'retry_stopped')
        self.assertIsNone(repository.get_video(self.db,'retry')['retry_after'])
        worker=Mock();self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now+timedelta(hours=2)));worker.assert_not_called()

    def test_explicit_stop_does_not_restart_an_add_queue(self):
        from backend.tweet_intelligence import scheduler
        repository.create_run(self.db,'user_stopped_add','youtube','manual',coverage={'youtube_channels':{'requested':['UC_retry'],'processed':[]}})
        scheduler.cancel_run(self.db,'user_stopped_add')
        worker=Mock();self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now));worker.assert_not_called()

    def test_stop_clears_claimed_channel_retry(self):
        from backend.tweet_intelligence import scheduler
        youtube_retries.schedule_retry(self.db,'UC_retry','failed',channel=True,now=self.now)
        repository.create_run(self.db,'feed_stopped','youtube','manual',coverage={'youtube_retry':{'channel_ids':['UC_retry']}})
        scheduler.cancel_run(self.db,'feed_stopped')
        self.assertIsNone(repository.get_channel(self.db,'UC_retry')['retry_after'])

    def test_restart_preserves_manual_hold_and_blocks_automatic_successor(self):
        from backend.tweet_intelligence import scheduler
        repository.create_run(self.db,'held','youtube','manual',coverage={'youtube_channels':{'requested':['UC_retry'],'processed':[]}})
        scheduler.pause_run(self.db,'held')
        scheduler.recover_interrupted_runs(self.db)
        self.assertEqual(repository.get_run(self.db,'held')['status'],'paused')
        worker=Mock()
        self.assertIsNone(youtube_retries.dispatch_due(self.db,self.config,worker,now=self.now))
        worker.assert_not_called()
        self.assertEqual(repository.get_run(self.db,'held')['coverage']['collector_pause']['worker_lost'],True)

    def test_recovered_held_job_waits_for_explicit_resume_and_retains_counts(self):
        import threading,time
        from backend.tweet_intelligence import scheduler
        repository.create_run(self.db,'held','youtube','manual',coverage={'youtube_channels':{'requested':['UC_retry'],'processed':[]}},counts={'channels_synced':2,'transcripts_completed':3})
        scheduler.pause_run(self.db,'held');scheduler.recover_interrupted_runs(self.db)
        pipeline=Mock(return_value={'channels_synced':1,'transcripts_completed':1})
        manager=scheduler.SchedulerManager(self.db,self.config)
        with patch.object(manager,'trigger_scheduled_youtube_if_due'):
            manager.start_background_runner(pipeline,poll_interval_seconds=.02)
            try:
                time.sleep(.12);pipeline.assert_not_called()
                scheduler.resume_run(self.db,'held')
                until=time.monotonic()+3
                while repository.get_run(self.db,'held')['status']=='running' and time.monotonic()<until:time.sleep(.02)
            finally:manager.stop_background_runner()
        pipeline.assert_called_once()
        row=repository.get_run(self.db,'held')
        self.assertEqual(row['status'],'success')
        self.assertEqual(row['counts']['transcripts_completed'],4)
        self.assertEqual(pipeline.call_args.kwargs['channel_ids'],['UC_retry'])
