"""Actual pipeline boundaries for disabled channels, cancellation and Add runs."""
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import channels, core, repository, scheduler
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.config import ConfigManager


class YouTubeRunControls(unittest.TestCase):
    def test_completed_source_and_vectors_are_released_before_next_fetch(self):
        import gc, weakref
        from backend.tweet_intelligence import transcripts, search
        class TrackedList(list):
            pass
        references={};fetched=[]
        def fetch(vid,**kwargs):
            if fetched:
                gc.collect()
                self.assertEqual([key for key,ref in references.items() if ref() is not None],[],
                    'Previous committed item remains in memory during next source fetch')
            fetched.append(vid)
            payload=dict(transcripts.build_transcript_payload(vid,'en',False,
                [{'text':'Complete source '+vid,'start':0.0,'duration':1.0}]),status='complete')
            for key in ('cues','raw_cues'):
                payload[key]=TrackedList(payload[key]);references[key]=weakref.ref(payload[key])
            return payload
        def encode(text,**kwargs):
            vectors=TrackedList([[1.0]+[0.0]*383])
            spans=TrackedList([{'text':text,'start_char':0,'end_char':len(text)}])
            references['vectors']=weakref.ref(vectors);references['spans']=weakref.ref(spans)
            return vectors,spans,'all-MiniLM-L6-v2'
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}), \
             patch.object(core.youtube_worker,'fetch_video_transcript',new=fetch), \
             patch.object(search,'generate_content_embeddings',new=encode):
            result=core.run_youtube_pipeline(self.db)
        self.assertEqual(result['transcripts_completed'],2)
        for vid in fetched:
            stored=repository.get_transcript(self.db,vid,'en',False)
            self.assertEqual(stored['text'],'Complete source '+vid)
            self.assertEqual([list(vector) for vector in stored['embeddings']],[[1.0]+[0.0]*383])

    def test_commit_readback_does_not_materialize_vectors(self):
        from backend.tweet_intelligence import transcripts, search
        def fetch(vid,**kwargs):
            return dict(transcripts.build_transcript_payload(vid,'en',False,
                [{'text':'Complete source','start':0,'duration':1}]),status='complete')
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}), \
             patch.object(core.youtube_worker,'fetch_video_transcript',new=fetch), \
             patch.object(search,'generate_content_embeddings',return_value=([],[],'all-MiniLM-L6-v2')), \
             patch.object(repository,'get_transcript',wraps=repository.get_transcript) as readback:
            core.run_youtube_pipeline(self.db)
        self.assertEqual(readback.call_count,2,'One source readback per committed item')
        self.assertTrue(all(call.kwargs.get('include_embeddings') is False for call in readback.call_args_list))

    def test_pause_during_embedding_holds_commit_until_same_run_resumes(self):
        import threading
        from backend.tweet_intelligence import transcripts, search
        repository.create_run(self.db, run_id='embedding_pause', source='youtube', trigger='manual')
        payload = dict(transcripts.build_transcript_payload('first', 'en', False,
            [{'text':'Complete staged source', 'start':0.0, 'duration':1.0}]), status='complete')
        held, release = threading.Event(), threading.Event()
        results, failures = [], []
        def encode(*args, **kwargs):
            scheduler.pause_run(self.db, 'embedding_pause')
            return [], [], 'all-MiniLM-L6-v2'
        def wait_for_resume(seconds):
            held.set()
            if not release.wait(5):
                raise TimeoutError('Test did not release paused pipeline')
        def run():
            try:
                results.append(core.run_youtube_pipeline(self.db, run_id='embedding_pause', video_ids=['first']))
            except Exception as exc:
                failures.append(exc)
        with patch.object(core.rss, 'sync_channel_feed', return_value={'channel_id':'UC_test','gap_detected':False}), \
             patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=payload) as fetch, \
             patch.object(search, 'generate_content_embeddings', side_effect=encode), \
             patch.object(core.youtube_worker, 'acknowledge_staged') as acknowledge, \
             patch.object(core.time, 'sleep', side_effect=wait_for_resume):
            worker = threading.Thread(target=run)
            worker.start()
            try:
                self.assertTrue(held.wait(5))
                self.assertEqual(repository.get_run(self.db, 'embedding_pause')['status'], 'paused')
                self.assertEqual(repository.get_video(self.db, 'first')['transcript_status'], 'fetching')
                self.assertIsNone(repository.get_transcript(self.db, 'first', 'en', False))
                acknowledge.assert_not_called()
                scheduler.resume_run(self.db, 'embedding_pause')
            finally:
                release.set()
                worker.join(5)
            self.assertFalse(worker.is_alive())
            self.assertEqual(failures, [])
            fetch.assert_called_once()
            acknowledge.assert_called_once()
        self.assertEqual(results[0]['transcripts_completed'], 1)
        self.assertEqual(repository.get_transcript(self.db, 'first', 'en', False)['text'], payload['text'])

    def test_stop_or_disable_during_embedding_preserves_pending_source(self):
        from backend.tweet_intelligence import transcripts, search
        for action in ('stop', 'disable'):
            with self.subTest(action=action):
                channels.update_channel(self.db, 'UC_test', enabled=True)
                for vid in ('first', 'second'):
                    self.db.execute("UPDATE videos SET transcript_status='pending' WHERE video_id=?", [vid])
                run_id = 'embedding_' + action
                repository.create_run(self.db, run_id=run_id, source='youtube', trigger='manual')
                old = transcripts.build_transcript_payload('first', 'en', False,
                    [{'text':'Existing archived source', 'start':0.0, 'duration':1.0}])
                repository.upsert_transcript(self.db, old)
                before = repository.get_transcript(self.db, 'first', 'en', False)
                payload = dict(transcripts.build_transcript_payload('first', 'en', False,
                    [{'text':'Fetched replacement retained in staging', 'start':0.0, 'duration':1.0}]),
                    status='complete', _staging_path='retained-candidate.json')
                def encode(*args, **kwargs):
                    if action == 'stop':
                        scheduler.cancel_run(self.db, run_id)
                    else:
                        channels.update_channel(self.db, 'UC_test', enabled=False)
                    return [], [], 'all-MiniLM-L6-v2'
                with patch.object(core.rss, 'sync_channel_feed', return_value={'channel_id':'UC_test','gap_detected':False}), \
                     patch.object(core.youtube_worker, 'fetch_video_transcript', side_effect=lambda vid, **kw: {**payload, 'video_id':vid}) as fetch, \
                     patch.object(search, 'generate_content_embeddings', side_effect=encode), \
                     patch.object(core.youtube_worker, 'acknowledge_staged') as acknowledge:
                    result = core.run_youtube_pipeline(self.db, run_id=run_id)
                fetch.assert_called_once()
                acknowledge.assert_not_called()
                self.assertEqual(result['transcripts_completed'], 0)
                self.assertEqual(result['transcripts_failed'], 0)
                self.assertEqual(repository.get_transcript(self.db, 'first', 'en', False), before)
                self.assertIsNone(repository.get_transcript(self.db, 'second', 'en', False))
                for vid in ('first', 'second'):
                    self.assertEqual(repository.get_video(self.db, vid)['transcript_status'], 'pending')
                self.assertIsNone(repository.get_channel(self.db, 'UC_test')['last_full_success_at'])

    def test_model_outage_preserves_parent_but_reports_partial_indexing(self):
        from backend.tweet_intelligence import transcripts, search
        repository.create_run(self.db, run_id='model_outage', source='youtube', trigger='manual')
        payload = dict(transcripts.build_transcript_payload('first', 'en', False,
            [{'text': 'Whole source survives encoder failure.', 'start': 0.0, 'duration': 2.0}]), status='complete')
        with patch.object(core.rss, 'sync_channel_feed', return_value={'channel_id':'UC_test','gap_detected':False}), \
             patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=payload), \
             patch.object(search, 'generate_content_embeddings', return_value=([], [], 'all-MiniLM-L6-v2')):
            core._run_manual_youtube_pipeline(self.db, 'model_outage', video_ids=['first'])
        stored = repository.get_transcript(self.db, 'first', 'en', False)
        for field in ('text', 'cues', 'raw_cues', 'content_sha256'):
            self.assertEqual(stored[field], payload[field])
        self.assertFalse(stored['embeddings'])
        self.assertEqual(repository.get_video(self.db, 'first')['transcript_status'], 'complete')
        run = repository.get_run(self.db, 'model_outage')
        self.assertEqual(run['status'], 'partial')
        error = next(e for e in run['errors'] if e['code'] == 'EMBEDDING_FAILED')
        self.assertEqual(error['item_kind'], 'video')
        self.assertFalse(error['resolved'])
        self.assertTrue(error['retryable'])

    def test_model_outage_recapture_retains_matching_vectors_without_false_error(self):
        from backend.tweet_intelligence import transcripts, search
        payload = dict(transcripts.build_transcript_payload('first', 'en', False,
            [{'text': 'Unchanged complete source.', 'start': 0.0, 'duration': 2.0}]), status='complete')
        vectors = [[1.0] + [0.0] * 383]
        repository.upsert_transcript(self.db, {**payload, 'embeddings':vectors,
            'chunk_spans':[{'text':payload['text'],'start_char':0,'end_char':len(payload['text'])}],
            'model_name':'all-MiniLM-L6-v2'})
        before = repository.get_transcript(self.db, 'first', 'en', False)
        repository.create_run(self.db, run_id='model_recapture', source='youtube', trigger='manual')
        with patch.object(core.rss, 'sync_channel_feed', return_value={'channel_id':'UC_test','gap_detected':False}), \
             patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=payload), \
             patch.object(search, 'generate_content_embeddings', return_value=([], [], 'all-MiniLM-L6-v2')):
            core._run_manual_youtube_pipeline(self.db, 'model_recapture', video_ids=['first'])
        stored = repository.get_transcript(self.db, 'first', 'en', False)
        self.assertEqual(stored['embeddings'], before['embeddings'])
        self.assertEqual(stored['chunk_spans'], before['chunk_spans'])
        self.assertEqual(repository.get_run(self.db, 'model_recapture')['status'], 'success')

    def test_network_outage_stops_after_one_fetch_and_retains_remaining_queue(self):
        repository.create_run(self.db, run_id='network_outage', source='youtube', trigger='manual')
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript',return_value={'status':'failed','error_code':'NETWORK_UNAVAILABLE','error':'temporary DNS outage'}) as fetch:
            result=core.run_youtube_pipeline(self.db,run_id='network_outage')
        fetch.assert_called_once()
        self.assertEqual(result['transcripts_failed'],1)
        statuses = sorted(repository.get_video(self.db, vid)['transcript_status'] for vid in ('first','second'))
        self.assertEqual(statuses, ['failed','pending'])
        self.assertIsNotNone(repository.get_run(self.db,'network_outage')['retry_after'])
        self.assertEqual(repository.get_run(self.db,'network_outage')['coverage']['youtube_retry_pending']['channel_ids'], ['UC_test'])
        self.assertEqual(repository.get_run(self.db,'network_outage')['errors'][0]['code'],'NETWORK_UNAVAILABLE')

    def test_network_queue_recovers_after_deadline_without_refetching_complete_parent(self):
        from datetime import timedelta
        from backend.tweet_intelligence import transcripts, youtube_retries
        repository.upsert_video(self.db, {'video_id':'archived','channel_id':'UC_test','title':'Archived','url':'https://youtube.com/watch?v=archived','transcript_status':'complete'})
        repository.upsert_transcript(self.db, transcripts.build_transcript_payload('archived','en',False,[{'text':'Existing complete parent','start':0.0,'duration':1.0}]))
        repository.create_run(self.db, run_id='network_recovery', source='youtube', trigger='manual')
        with tempfile.TemporaryDirectory() as directory:
            config = ConfigManager(directory+'/settings.json')
            with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript',return_value={'status':'failed','error_code':'NETWORK_UNAVAILABLE','error':'temporary outage'}):
                core._run_manual_youtube_pipeline(self.db,'network_recovery')
            deadline = repository.get_run(self.db,'network_recovery')['retry_after']
            before = config.load_settings()['youtube'].get('last_automatic_date')
            fetches = []
            def fetch(vid, **kwargs):
                fetches.append(vid)
                return dict(transcripts.build_transcript_payload(vid,'en',False,[{'text':'Recovered full source','start':0.0,'duration':1.0}]),status='complete')
            with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript',side_effect=fetch), patch.object(core,'_youtube_cooldown',return_value=None):
                recovered = youtube_retries.dispatch_due(self.db,config,core.run_youtube_pipeline,now=deadline+timedelta(seconds=1))
            self.assertCountEqual(fetches,['first','second'])
            self.assertEqual(repository.get_run(self.db,recovered)['status'],'success')
            self.assertEqual(repository.get_run(self.db,'network_recovery')['coverage']['youtube_channels']['forwarded_to'],recovered)
            self.assertEqual(config.load_settings()['youtube'].get('last_automatic_date'),before)
            self.assertEqual(repository.get_transcript(self.db,'first','en',False)['text'],'Recovered full source')
            self.assertEqual(repository.get_transcript(self.db,'second','en',False)['text'],'Recovered full source')
            self.assertEqual(repository.get_transcript(self.db,'archived','en',False)['text'],'Existing complete parent')

    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        channels.add_channel(self.db, 'UC_test', name='Test')
        for vid in ('first', 'second'):
            repository.upsert_video(self.db, {'video_id': vid, 'channel_id': 'UC_test',
                                             'title': vid, 'url': 'https://youtube.com/watch?v='+vid, 'content_kind':'regular'})

    def tearDown(self):
        self.db.close()

    def test_discovery_does_not_claim_transcript_completion(self):
        from backend.tweet_intelligence import rss
        self.db.execute("UPDATE youtube_channels SET last_checked_at=CURRENT_TIMESTAMP WHERE channel_id='UC_test'")
        xml='<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>UC_test</yt:channelId></feed>'
        rss.sync_channel_feed(self.db, 'UC_test', xml_content=xml)
        channel=repository.get_channel(self.db,'UC_test')
        self.assertIsNotNone(channel['last_checked_at'])
        self.assertIsNone(channel['last_full_success_at'])

    def test_channel_status_tracks_fetch_and_failure_without_full_success(self):
        repository.create_run(self.db,run_id='channel_failure',source='youtube',trigger='manual')
        def fetch(*args,**kwargs):
            self.assertEqual(repository.get_channel(self.db,'UC_test')['status'],'running')
            return {'status':'failed','error':'source unavailable'}
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}),patch.object(core.youtube_worker,'fetch_video_transcript',side_effect=fetch):
            core.run_youtube_pipeline(self.db,run_id='channel_failure')
        channel=repository.get_channel(self.db,'UC_test')
        self.assertEqual(channel['status'],'partial')
        self.assertIsNone(channel['last_full_success_at'])

    def test_exact_video_success_does_not_claim_full_channel_recovery(self):
        from backend.tweet_intelligence import transcripts
        self.db.execute("UPDATE youtube_channels SET status='partial',last_error='Other transcript work remains pending.' WHERE channel_id='UC_test'")
        repository.create_run(self.db, run_id='targeted_success', source='youtube', trigger='manual')
        payload = dict(transcripts.build_transcript_payload('first','en',False,
            [{'text':'Full requested source','start':0.0,'duration':1.0}]),status='complete')
        def refresh_feed(*args, **kwargs):
            # Real successful discovery clears its feed error before fetching.
            self.db.execute("UPDATE youtube_channels SET last_error=NULL WHERE channel_id='UC_test'")
            return {'channel_id':'UC_test','gap_detected':False}
        with patch.object(core.rss,'sync_channel_feed',side_effect=refresh_feed), patch.object(core.youtube_worker,'fetch_video_transcript',return_value=payload):
            core._run_manual_youtube_pipeline(self.db,'targeted_success',video_ids=['first'])
        self.assertEqual(repository.get_run(self.db,'targeted_success')['status'],'success')
        channel=repository.get_channel(self.db,'UC_test')
        self.assertIsNone(channel['last_full_success_at'])
        self.assertEqual(channel['status'],'partial')
        self.assertEqual(channel['last_error'],'Other transcript work remains pending.')
        self.assertEqual(repository.get_video(self.db,'second')['transcript_status'],'pending')

    def test_success_timestamp_only_after_valid_selected_transcripts(self):
        from backend.tweet_intelligence import transcripts
        repository.create_run(self.db,run_id='channel_success',source='youtube',trigger='manual')
        def fetch(vid,**kwargs):
            self.assertIsNone(repository.get_channel(self.db,'UC_test')['last_full_success_at'])
            return dict(transcripts.build_transcript_payload(vid,'en',False,[{'text':'Actual fixture cues','start':0.0,'duration':1.0}]),status='complete')
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}),patch.object(core.youtube_worker,'fetch_video_transcript',side_effect=fetch):
            core.run_youtube_pipeline(self.db,run_id='channel_success')
        channel=repository.get_channel(self.db,'UC_test')
        self.assertEqual(channel['status'],'idle')
        self.assertIsNotNone(channel['last_full_success_at'])

    def test_language_update_validates_and_preserves_archived_parent(self):
        from backend.tweet_intelligence import transcripts
        repository.upsert_transcript(self.db,transcripts.build_transcript_payload('first','en',False,[{'text':'Existing English parent','start':0.0,'duration':1.0}]))
        self.db.execute("UPDATE videos SET transcript_status='complete' WHERE video_id='first'")
        with tempfile.TemporaryDirectory() as directory:
            client=TestClient(core.create_app(db_owner=self.db,staging_dir=directory))
            for languages in [[],[''],['English'],'en']:
                self.assertEqual(client.patch('/v1/channels/UC_test',json={'preferred_languages':languages}).status_code,400)
                self.assertEqual(client.post('/v1/channels',json={'channel_id':'UC_invalid','preferred_languages':languages}).status_code,400)
            self.assertEqual(client.patch('/v1/channels/UC_test',json={'enabled':'false'}).status_code,400)
            self.assertEqual(client.patch('/v1/channels/UC_test',json={'include_shorts':'false'}).status_code,400)
            self.assertEqual(client.patch('/v1/channels/UC_test',json={'include_shorts':True,'include_live':True}).status_code,200)
            self.assertEqual(client.patch('/v1/channels/UC_test',json={'preferred_languages':['es','en']}).status_code,200)
        self.assertEqual(repository.get_channel(self.db,'UC_test')['preferred_languages'],['es','en'])
        self.assertEqual(repository.get_transcript(self.db,'first','en',False)['text'],'Existing English parent')
        self.assertEqual(repository.get_video(self.db,'first')['transcript_status'],'pending')

    def test_language_change_during_fetch_keeps_old_parent_and_new_request_pending(self):
        from backend.tweet_intelligence import transcripts
        def fetch(vid,**kwargs):
            channels.update_channel(self.db,'UC_test',preferred_languages=['es'])
            return dict(transcripts.build_transcript_payload(vid,'en',False,[{'text':'Source during language change','start':0.0,'duration':1.0}]),status='complete')
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','gap_detected':False}),patch.object(core.youtube_worker,'fetch_video_transcript',side_effect=fetch):
            core.run_youtube_pipeline(self.db,video_ids=['first'])
        self.assertEqual(repository.get_video(self.db,'first')['transcript_status'],'pending')
        self.assertIsNotNone(repository.get_transcript(self.db,'first','en',False))

    def test_disabled_channel_never_discovered_or_fetched(self):
        channels.soft_remove_channel(self.db, 'UC_test')
        with patch.object(core.rss, 'sync_channel_feed') as discover, patch.object(core.youtube_worker, 'fetch_video_transcript', return_value={'status':'failed','error':'should not be called'}) as fetch:
            core.run_youtube_pipeline(self.db)
            core.run_youtube_pipeline(self.db, channel_ids=['UC_test'])
        discover.assert_not_called()
        fetch.assert_not_called()

    def test_cancel_during_fetch_preserves_pending_and_stops_next_video(self):
        repository.create_run(self.db, run_id='run_cancel', source='youtube', trigger='manual')
        def fetch(*args, **kwargs):
            scheduler.cancel_run(self.db, 'run_cancel')
            return {'status': 'failed', 'error': 'not a source failure'}
        with patch.object(core.rss, 'sync_channel_feed', return_value={'gap_detected': False}), patch.object(core.youtube_worker, 'fetch_video_transcript', side_effect=fetch) as worker:
            core.run_youtube_pipeline(self.db, run_id='run_cancel')
        self.assertEqual(worker.call_count, 1)
        self.assertEqual(repository.get_run(self.db, 'run_cancel')['status'], 'interrupted')
        for vid in ('first', 'second'):
            self.assertEqual(repository.get_video(self.db, vid)['transcript_status'], 'pending')

    def test_add_creates_observable_run_and_coalesces_repeated_add(self):
        with tempfile.TemporaryDirectory() as directory:
            app = core.create_app(db_owner=self.db, staging_dir=directory)
            with patch.object(core, '_run_manual_youtube_pipeline') as task, patch.object(core, 'run_youtube_pipeline') as untracked:
                client = TestClient(app)
                self.assertEqual(client.post('/v1/channels', json={'channel_id':'UC_test'}).status_code, 201)
                active = repository.get_active_run(self.db, 'youtube')
                self.assertIsNotNone(active)
                self.assertEqual(client.post('/v1/channels', json={'channel_id':'UC_test'}).status_code, 201)
            task.assert_called_once()
            untracked.assert_not_called()

    def test_scheduled_failed_transcripts_are_not_reported_success(self):
        def prepare(*args, **kwargs):
            repository.create_run(self.db, run_id='run_scheduled', source='youtube', trigger='scheduled')
            return 'run_scheduled'
        with tempfile.TemporaryDirectory() as directory:
            manager = scheduler.SchedulerManager(self.db, ConfigManager(directory+'/settings.json'))
            with patch.object(manager, 'is_source_due', return_value=True), patch.object(manager, 'prepare_automatic_attempt', side_effect=prepare):
                manager.trigger_scheduled_youtube_if_due(lambda *a, **k: {
                    'channels_synced': 1, 'transcripts_completed': 1, 'transcripts_failed': 1, 'gaps_detected': []})
        run = repository.get_run(self.db, 'run_scheduled')
        self.assertEqual(run['status'], 'partial')
        self.assertEqual(run['counts']['transcripts_completed'], 1)

    def test_blocked_source_stops_batch_and_preserves_remaining_pending(self):
        repository.create_run(self.db, run_id='run_blocked', source='youtube', trigger='manual')
        with patch.object(core.rss, 'sync_channel_feed', return_value={'gap_detected': False}), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value={'status':'blocked', 'error':'source rejected this request'}) as worker:
            result = core.run_youtube_pipeline(self.db, run_id='run_blocked')
        self.assertEqual(worker.call_count, 1)
        self.assertEqual(result['transcripts_failed'], 1)
        statuses = sorted(repository.get_video(self.db, v)['transcript_status'] for v in ('first','second'))
        self.assertEqual(statuses, ['blocked', 'pending'])
        errors = repository.get_run(self.db, 'run_blocked')['errors']
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['code'], 'BLOCKED')

    def test_scheduled_exception_cannot_overwrite_cancelled_run(self):
        def prepare(*args, **kwargs):
            repository.create_run(self.db, run_id='run_exception', source='youtube', trigger='scheduled')
            return 'run_exception'
        def pipeline(*args, **kwargs):
            scheduler.cancel_run(self.db, 'run_exception')
            raise RuntimeError('late source error after cancellation')
        with tempfile.TemporaryDirectory() as directory:
            manager = scheduler.SchedulerManager(self.db, ConfigManager(directory+'/settings.json'))
            with patch.object(manager, 'is_source_due', return_value=True), patch.object(manager, 'prepare_automatic_attempt', side_effect=prepare):
                manager.trigger_scheduled_youtube_if_due(pipeline)
        self.assertEqual(repository.get_run(self.db, 'run_exception')['status'], 'interrupted')

    def test_manual_zero_success_is_failed_not_partial(self):
        repository.create_run(self.db, run_id='run_zero', source='youtube', trigger='manual')
        with patch.object(core, 'run_youtube_pipeline', return_value={'transcripts_completed':0, 'transcripts_failed':1}):
            core._run_manual_youtube_pipeline(self.db, 'run_zero')
        self.assertEqual(repository.get_run(self.db, 'run_zero')['status'], 'failed')

    def test_terminal_youtube_error_stays_visible_in_status(self):
        repository.create_run(self.db, run_id='run_visible', source='youtube', trigger='manual')
        repository.append_run_error(self.db, 'run_visible', {'code':'BLOCKED','source':'youtube','message':'source block','resolved':False})
        repository.update_run_status(self.db, run_id='run_visible', status='failed')
        with tempfile.TemporaryDirectory() as directory:
            client = TestClient(core.create_app(db_owner=self.db, staging_dir=directory))
            status = client.get('/v1/status').json()['data']
        self.assertEqual(status['sources']['youtube']['status'], 'error')
        self.assertEqual(status['sources']['youtube']['errors'][0]['code'], 'BLOCKED')

    def test_youtube_retry_dispatches_once_without_premature_resolution(self):
        repository.create_run(self.db, run_id='old_retry', source='youtube', trigger='manual', status='failed')
        repository.append_run_error(self.db, 'old_retry', {'code':'BLOCKED','source':'youtube','item_url':'https://youtube.com/watch?v=first','message':'blocked','resolved':False})
        with tempfile.TemporaryDirectory() as directory:
            client = TestClient(core.create_app(db_owner=self.db, staging_dir=directory))
            with patch.object(core, '_run_manual_youtube_pipeline') as task:
                response = client.post('/v1/errors/retry', json={'source':'youtube','item_url':'https://youtube.com/watch?v=first'})
                self.assertEqual(response.status_code, 200)
                client.post('/v1/errors/retry', json={'source':'youtube'})
            task.assert_called_once()
        self.assertFalse(repository.get_run(self.db, 'old_retry')['errors'][0]['resolved'])

    def test_restart_recovers_youtube_paused_fetching_without_touching_x_pause(self):
        repository.create_run(self.db, run_id='yt_pause', source='youtube', trigger='manual', status='paused')
        repository.create_run(self.db, run_id='x_pause', source='x', trigger='manual', status='paused')
        self.db.execute("UPDATE videos SET transcript_status='fetching' WHERE video_id='first'")
        self.db.execute("UPDATE videos SET transcript_status='complete' WHERE video_id='second'")
        scheduler.recover_interrupted_runs(self.db)
        self.assertEqual(repository.get_run(self.db, 'yt_pause')['status'], 'paused')
        self.assertTrue(repository.get_run(self.db, 'yt_pause')['coverage']['collector_pause']['worker_lost'])
        self.assertEqual(repository.get_run(self.db, 'x_pause')['status'], 'paused')
        self.assertEqual(repository.get_video(self.db, 'first')['transcript_status'], 'pending')
        self.assertEqual(repository.get_video(self.db, 'second')['transcript_status'], 'complete')

    def test_new_channel_inherits_configured_languages_existing_keeps_override(self):
        with tempfile.TemporaryDirectory() as directory:
            cfg=ConfigManager(directory+'/settings.json');cfg.update_settings({'channels':{'preferred_languages':['es','en']}})
            app=core.create_app(db_owner=self.db, staging_dir=directory);app.state.config=cfg
            client=TestClient(app)
            client.post('/v1/channels', json={'channel_id':'UC_new_language','enabled':False})
            client.post('/v1/channels', json={'channel_id':'UC_test','enabled':False})
        self.assertEqual(repository.get_channel(self.db,'UC_new_language')['preferred_languages'], ['es','en'])
        self.assertEqual(repository.get_channel(self.db,'UC_test')['preferred_languages'], ['en'])

    def test_channel_toggle_reports_paused_then_idle(self):
        self.assertEqual(channels.update_channel(self.db, 'UC_test', enabled=False)['status'], 'paused')
        self.assertEqual(channels.update_channel(self.db, 'UC_test', enabled=True)['status'], 'idle')

    def test_add_different_channel_is_persisted_on_coalesced_run(self):
        with tempfile.TemporaryDirectory() as directory:
            client = TestClient(core.create_app(db_owner=self.db, staging_dir=directory))
            with patch.object(core, '_run_manual_youtube_pipeline') as task:
                client.post('/v1/channels', json={'channel_id':'UC_test'})
                active = repository.get_active_run(self.db, 'youtube')
                client.post('/v1/channels', json={'channel_id':'UC_second'})
                client.post('/v1/channels', json={'channel_id':'UC_second'})
            task.assert_called_once()
        queue = repository.get_run(self.db, active['run_id'])['coverage']['youtube_channels']
        self.assertEqual(queue['requested'], ['UC_test', 'UC_second'])

    def test_channel_added_during_fetch_is_drained_before_terminal(self):
        repository.create_run(self.db, run_id='run_queue', source='youtube', trigger='manual')
        scheduler.queue_youtube_channel(self.db, 'run_queue', 'UC_test')
        calls = []
        def pipeline(db, run_id, channel_ids=None, **kwargs):
            calls.append(channel_ids)
            if len(calls) == 1:
                scheduler.queue_youtube_channel(db, run_id, 'UC_second')
            return {'channels_synced':1, 'transcripts_completed':1, 'transcripts_failed':0, 'gaps_detected':[]}
        result = scheduler.complete_youtube_run(self.db, 'run_queue', pipeline, channel_ids=['UC_test'])
        self.assertEqual(calls, [['UC_test'], ['UC_second']])
        self.assertEqual(result['transcripts_completed'], 2)
        run = repository.get_run(self.db, 'run_queue')
        self.assertEqual(run['status'], 'success')
        self.assertEqual(run['coverage']['youtube_channels']['processed'], ['UC_test', 'UC_second'])

    def test_blocked_queue_does_not_dispatch_next_channel(self):
        repository.create_run(self.db, run_id='run_queue_block', source='youtube', trigger='manual')
        scheduler.queue_youtube_channel(self.db, 'run_queue_block', 'UC_test')
        def pipeline(db, run_id, **kwargs):
            scheduler.queue_youtube_channel(db, run_id, 'UC_second')
            repository.append_run_error(db, run_id, {'code':'BLOCKED','resolved':False})
            return {'transcripts_completed':0, 'transcripts_failed':1}
        with patch.object(core, 'run_youtube_pipeline', side_effect=pipeline) as work:
            core._run_manual_youtube_pipeline(self.db, 'run_queue_block', channel_ids=['UC_test'])
        work.assert_called_once()
        run = repository.get_run(self.db, 'run_queue_block')
        self.assertEqual(run['status'], 'failed')
        self.assertIn('UC_second', run['coverage']['youtube_channels']['requested'])

    def test_network_outage_does_not_dispatch_queued_channel(self):
        repository.create_run(self.db, run_id='queued_network', source='youtube', trigger='manual')
        scheduler.queue_youtube_channel(self.db, 'queued_network', 'UC_test')
        def pipeline(db, run_id, **kwargs):
            scheduler.queue_youtube_channel(db, run_id, 'UC_second')
            repository.append_run_error(db, run_id, {'code':'NETWORK_UNAVAILABLE','resolved':False})
            return {'transcripts_completed':0, 'transcripts_failed':1}
        with patch.object(core, 'run_youtube_pipeline', side_effect=pipeline) as work:
            core._run_manual_youtube_pipeline(self.db, 'queued_network', channel_ids=['UC_test'])
        work.assert_called_once()
        run = repository.get_run(self.db, 'queued_network')
        self.assertEqual(run['status'], 'failed')
        self.assertNotIn('UC_second', run['coverage']['youtube_channels']['processed'])
        self.assertIn('UC_second', run['coverage']['youtube_channels']['requested'])

    def test_corrupt_complete_payload_never_commits_parent(self):
        repository.create_run(self.db, run_id='run_corrupt', source='youtube', trigger='manual')
        with patch.object(core.rss, 'sync_channel_feed', return_value={'gap_detected':False}), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value={'status':'complete','video_id':'wrong','text':'mismatched source','cues':[],'raw_cues':[]}):
            core.run_youtube_pipeline(self.db, run_id='run_corrupt')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM transcripts').fetchone()[0], 0)
        self.assertEqual(repository.get_video(self.db, 'first')['transcript_status'], 'failed')
        self.assertEqual(repository.get_run(self.db, 'run_corrupt')['errors'][0]['code'], 'INVALID_TRANSCRIPT_PAYLOAD')

    def test_queued_batch_progress_preserves_prior_commits(self):
        repository.create_run(self.db, run_id='run_progress_queue', source='youtube', trigger='manual')
        with patch.object(core.rss, 'sync_channel_feed', return_value={'gap_detected':False}), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value={'status':'failed','error':'source error'}):
            core.run_youtube_pipeline(self.db, run_id='run_progress_queue', _progress_base={'channels_synced':1,'transcripts_completed':15,'transcripts_failed':0})
        counts = repository.get_run(self.db, 'run_progress_queue')['counts']
        self.assertEqual(counts['transcripts_completed'], 15)
        self.assertEqual(counts['channels_synced'], 2)
        self.assertEqual(counts['transcripts_failed'], 2)

    def test_proven_excluded_short_and_pending_live_are_not_fetched(self):
        for video,kind in [('first','short'),('second','live_pending')]:
            self.db.execute('UPDATE videos SET content_kind=? WHERE video_id=?',[kind,video])
        self.db.execute("UPDATE youtube_channels SET include_shorts=false WHERE channel_id='UC_test'")
        with patch.object(core.rss,'sync_channel_feed',return_value={'gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript') as fetch:
            core.run_youtube_pipeline(self.db)
        fetch.assert_not_called()
        self.assertEqual(repository.get_video(self.db,'second')['transcript_status'],'pending')

    def test_saved_global_policy_reaches_discovery_and_pending_fetch(self):
        self.db.execute("UPDATE videos SET content_kind='archived_live'")
        with tempfile.TemporaryDirectory() as directory:
            cfg=ConfigManager(directory+'/settings.json')
            cfg.update_settings({'channels':{'include_live':False}})
            with patch.object(core,'get_config_manager',return_value=cfg), patch.object(core.rss,'sync_channel_feed',return_value={'gap_detected':False}) as discover, patch.object(core.youtube_worker,'fetch_video_transcript') as fetch:
                core.run_youtube_pipeline(self.db)
        self.assertFalse(discover.call_args.kwargs['policy']['include_live'])
        fetch.assert_not_called()

    def test_explicit_retry_requeues_failed_item_without_touching_complete(self):
        self.db.execute("UPDATE videos SET transcript_status='blocked' WHERE video_id='first'")
        self.db.execute("UPDATE videos SET transcript_status='complete' WHERE video_id='second'")
        with tempfile.TemporaryDirectory() as directory:
            client=TestClient(core.create_app(db_owner=self.db,staging_dir=directory))
            with patch.object(core,'_run_manual_youtube_pipeline'):
                response=client.post('/v1/errors/retry',json={'source':'youtube','item_url':'https://youtube.com/watch?v=first'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(repository.get_video(self.db,'first')['transcript_status'],'pending')
        self.assertEqual(repository.get_video(self.db,'second')['transcript_status'],'complete')

    def test_source_block_persists_cooldown_and_rejects_early_retry(self):
        repository.create_run(self.db,run_id='run_cooldown',source='youtube',trigger='manual')
        with patch.object(core.rss,'sync_channel_feed',return_value={'gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript',return_value={'status':'blocked','error':'429 source block'}):
            core._run_manual_youtube_pipeline(self.db,'run_cooldown')
        self.assertIsNotNone(repository.get_run(self.db,'run_cooldown')['retry_after'])
        status_client=TestClient(core.create_app(db_owner=self.db))
        error=status_client.get('/v1/status').json()['data']['sources']['youtube']['errors'][0]
        self.assertEqual(error['retry_after'],repository.get_run(self.db,'run_cooldown')['retry_after'].isoformat())
        self.assertTrue(error['retryable'])
        with tempfile.TemporaryDirectory() as directory:
            client=TestClient(core.create_app(db_owner=self.db,staging_dir=directory))
            with patch.object(core,'_run_manual_youtube_pipeline') as task:
                response=client.post('/v1/errors/retry',json={'source':'youtube'})
        self.assertEqual(response.status_code,409)
        self.assertEqual(response.json()['error']['code'],'YOUTUBE_SOURCE_COOLDOWN')
        task.assert_not_called()

    def test_youtube_status_active_summary_uses_transcript_counts(self):
        repository.create_run(self.db,run_id='run_summary',source='youtube',trigger='manual')
        repository.update_manual_youtube_progress(self.db,'run_summary',{'transcripts_completed':3,'transcripts_failed':1})
        with tempfile.TemporaryDirectory() as directory:
            client=TestClient(core.create_app(db_owner=self.db,staging_dir=directory))
            summary=client.get('/v1/status').json()['data']['active_run']
        self.assertEqual(summary['items_saved'],3)
        self.assertEqual(summary['items_total'],4)

    def test_discovered_candidate_gets_priority_over_older_pending_backlog(self):
        with patch.object(core.rss,'sync_channel_feed',return_value={'channel_id':'UC_test','videos':[{'video_id':'second'}],'gap_detected':False}), patch.object(core.youtube_worker,'fetch_video_transcript',return_value={'status':'failed','error':'test failure'}) as fetch:
            core.run_youtube_pipeline(self.db,max_videos_per_channel=1)
        self.assertEqual(fetch.call_args.args[0],'second')
        self.assertEqual(fetch.call_count,1)

    def test_owned_core_starts_its_schedule_runner(self):
        with tempfile.TemporaryDirectory() as directory:
            app = core.create_app(db_owner=self.db, staging_dir=directory)
            app.state.owns_db = True
            with patch.object(scheduler.SchedulerManager, 'start_background_runner') as start:
                with TestClient(app):
                    start.assert_called_once()
                    self.assertEqual(start.call_args.args, (app.state.youtube_pipeline,))
                    self.assertTrue(callable(start.call_args.kwargs["backup_func"]))

    def test_scheduled_progress_is_persisted_only_while_running(self):
        repository.create_run(self.db, run_id='run_progress', source='youtube', trigger='scheduled')
        self.assertTrue(repository.update_manual_youtube_progress(self.db, 'run_progress', {'transcripts_completed':2}))
        self.assertEqual(repository.get_run(self.db, 'run_progress')['counts']['transcripts_completed'], 2)
        scheduler.cancel_run(self.db, 'run_progress')
        self.assertFalse(repository.update_manual_youtube_progress(self.db, 'run_progress', {'transcripts_completed':3}))


if __name__ == '__main__':
    unittest.main()
