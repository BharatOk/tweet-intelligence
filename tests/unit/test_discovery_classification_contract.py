from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from backend.tweet_intelligence import repository, rss, core, search, transcripts
from backend.tweet_intelligence.db_owner import DatabaseOwner


class DiscoveryClassificationContract(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = DatabaseOwner(Path(self.folder.name) / 'archive.duckdb')
        self.db.init_schema()
        self.channel = repository.upsert_channel(self.db, {'channel_id': 'UC_test', 'name': 'Test',
            'rss_url': 'https://www.youtube.com/feeds/videos.xml?channel_id=UC_test',
            'include_shorts': False, 'include_live': True, 'last_checked_at': datetime.now(timezone.utc)})

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def test_one_failed_surface_does_not_discard_verified_other_pages(self):
        def page(*args, surface, **kwargs):
            if surface == 'shorts':
                raise OSError('shorts transport unavailable')
            return {'entries': [{'video_id': surface, 'content_kind': 'regular' if surface == 'videos' else 'archived_live'}]}
        with patch.object(rss, 'parse_channel_videos_html', side_effect=page):
            result = rss.discover_channel_surfaces(dict(self.channel, include_shorts=True), set(), 45)
        self.assertEqual({row['video_id'] for row in result['entries']}, {'videos', 'streams'})
        self.assertTrue(result['warnings'])

    def test_valid_feed_is_stored_with_warning_when_classification_unavailable(self):
        xml = '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>UC_test</yt:channelId><entry><yt:videoId>abcdefghijk</yt:videoId><title>Authentic feed title</title></entry></feed>'
        with patch.object(rss, 'fetch_channel_feed', return_value=(xml.encode(), {'rss_etag': 'etag'}, 200)), patch.object(rss, 'discover_channel_surfaces', side_effect=OSError('classification unavailable')):
            result = rss.sync_channel_feed(self.db, 'UC_test')
        self.assertEqual(result['videos_found'], 1)
        self.assertEqual(repository.get_video(self.db, 'abcdefghijk')['title'], 'Authentic feed title')
        self.assertTrue(result['warnings'])
        self.assertIn('DISCOVERY_PARTIAL', repository.get_channel(self.db, 'UC_test')['last_error'])

    def test_partial_discovery_does_not_send_validator_that_skips_classification_retry(self):
        response = Mock(status_code=200, headers={}, content=b'feed')
        with patch.object(rss.requests, 'get', return_value=response) as request:
            rss.fetch_channel_feed({'channel_id': 'UC_test', 'rss_etag':'old', 'rss_last_modified':'old',
                                    'last_error': 'DISCOVERY_PARTIAL: type unknown'})
        self.assertNotIn('If-None-Match', request.call_args.kwargs['headers'])
        self.assertNotIn('If-Modified-Since', request.call_args.kwargs['headers'])

    def test_all_surface_failures_still_fail_without_a_verified_feed(self):
        with patch.object(rss, 'parse_channel_videos_html', side_effect=OSError('offline')):
            with self.assertRaises(ValueError):
                rss.discover_channel_surfaces(self.channel, set(), 45)

    def test_direct_sync_reports_discovery_failure_without_a_run_record(self):
        config = Mock()
        config.load_settings.return_value = {'channels': {}}
        with patch.object(rss, 'sync_channel_feed', side_effect=OSError('feed unavailable')):
            result = core.run_youtube_pipeline(self.db, config_manager=config, max_videos_per_channel=45)
        self.assertEqual([error['code'] for error in result['errors']], ['RSS_SYNC_FAILED'])

    def test_optional_unknown_date_does_not_discard_dated_feed_at_bootstrap(self):
        self.db.execute("UPDATE youtube_channels SET last_checked_at=NULL WHERE channel_id='UC_test'")
        xml = f'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>UC_test</yt:channelId><entry><yt:videoId>abcdefghijk</yt:videoId><title>Dated source</title><published>{datetime.now(timezone.utc).isoformat()}</published></entry></feed>'
        grid = {'entries': [{'video_id':'abcdefghijk', 'content_kind':'regular'},
            {'video_id':'dateunknown', 'title':'Date unverified', 'url':'https://www.youtube.com/watch?v=dateunknown', 'content_kind':'regular'}]}
        with patch.object(rss, 'fetch_channel_feed', return_value=(xml.encode(), {}, 200)), patch.object(rss, 'discover_channel_surfaces', return_value=grid), patch.object(rss, 'video_publication_date', side_effect=OSError('date unavailable')):
            result = rss.sync_channel_feed(self.db, 'UC_test')
        self.assertEqual([item['video_id'] for item in result['videos']], ['abcdefghijk'])
        self.assertTrue(any('dateunknown' in warning for warning in result['warnings']))

    def test_unknown_kind_cannot_bypass_disabled_shorts_and_claim_channel_success(self):
        repository.upsert_video(self.db, {'video_id': 'unknown', 'channel_id': 'UC_test', 'title': 'Unknown type', 'url': 'https://www.youtube.com/watch?v=unknown'})
        config = Mock()
        config.load_settings.return_value = {'channels': {'include_shorts': False, 'include_live': True}}
        with patch.object(rss, 'sync_channel_feed', return_value={'channel_id': 'UC_test', 'videos': [], 'gap_detected': False}), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value={'status': 'failed', 'error': 'fixture'}) as fetch:
            result = core.run_youtube_pipeline(self.db, channel_ids=['UC_test'], config_manager=config, max_videos_per_channel=45)
        fetch.assert_not_called()
        self.assertEqual(repository.get_video(self.db, 'unknown')['transcript_status'], 'pending')
        self.assertTrue(result['errors'])
        self.assertEqual(repository.get_channel(self.db, 'UC_test')['status'], 'partial')

    def test_all_kinds_allowed_clears_stale_classification_unknown_without_blocking(self):
        repository.upsert_video(self.db, {'video_id': 'unkok', 'channel_id': 'UC_test', 'title': 'Unknown kind allowed',
            'url': 'https://www.youtube.com/watch?v=unkok'})
        repository.upsert_channel(self.db, {
            **(repository.get_channel(self.db, 'UC_test') or {}),
            'channel_id': 'UC_test',
            'include_shorts': True,
            'include_live': True,
            'include_archived_live': True,
            'status': 'partial',
            'last_error': 'YOUTUBE_CLASSIFICATION_UNKNOWN: Video type is unverified; pending sources retained until Shorts/live policy can be enforced.',
        })
        repository.create_run(self.db, run_id='stale-class', source='youtube', trigger='manual')
        repository.append_run_error(self.db, 'stale-class', {
            'source': 'youtube', 'code': 'YOUTUBE_CLASSIFICATION_UNKNOWN',
            'message': 'Video type is unverified; pending sources retained until Shorts/live policy can be enforced.',
            'item_id': 'UC_test', 'resolved': False,
        })
        config = Mock()
        config.load_settings.return_value = {'channels': {'include_shorts': True, 'include_live': True, 'include_archived_live': True}}
        feed = {'channel_id': 'UC_test', 'videos': [], 'gap_detected': False}
        payload = dict(transcripts.build_transcript_payload('unkok', 'en', False,
            [{'text': 'Unknown kind can be ingested when policy allows all kinds', 'start': 0, 'duration': 1}]), status='complete')
        with patch.object(rss, 'sync_channel_feed', return_value=feed), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=payload) as fetch, patch.object(search, 'generate_content_embeddings', return_value=(
                [[1.] + [0.] * 383], [{'text': payload['text'], 'start_char': 0, 'end_char': len(payload['text'])}], 'all-MiniLM-L6-v2')):
            result = core.run_youtube_pipeline(self.db, run_id='stale-class', channel_ids=['UC_test'], config_manager=config, max_videos_per_channel=45)
        fetch.assert_called_once()
        self.assertEqual(repository.get_video(self.db, 'unkok')['transcript_status'], 'complete')
        codes = [error['code'] for error in result['errors']]
        self.assertNotIn('YOUTUBE_CLASSIFICATION_UNKNOWN', codes)
        run_codes = {error['code']: error['resolved'] for error in repository.get_run(self.db, 'stale-class')['errors'] if error.get('item_id') == 'UC_test'}
        self.assertTrue(run_codes.get('YOUTUBE_CLASSIFICATION_UNKNOWN', False))
        channel = repository.get_channel(self.db, 'UC_test')
        self.assertEqual(channel['status'], 'idle')
        self.assertIsNone(channel.get('last_error'))

    def test_classification_recovery_clears_only_its_errors_without_refetching_completed_source(self):
        repository.upsert_video(self.db, {'video_id':'recover', 'channel_id':'UC_test', 'title':'Retained title',
            'url':'https://www.youtube.com/watch?v=recover'})
        repository.create_run(self.db, run_id='recovery', source='youtube', trigger='manual')
        config = Mock()
        config.load_settings.return_value = {'channels': {'include_shorts':False, 'include_live':True}}
        feed = {'channel_id':'UC_test', 'videos':[], 'gap_detected':False}
        with patch.object(rss, 'sync_channel_feed', return_value=feed), patch.object(core.youtube_worker, 'fetch_video_transcript') as fetch:
            core.run_youtube_pipeline(self.db, run_id='recovery', config_manager=config, max_videos_per_channel=45)
        fetch.assert_not_called()
        repository.upsert_video(self.db, {'video_id':'recover', 'channel_id':'UC_test', 'title':'Retained title',
            'url':'https://www.youtube.com/watch?v=recover', 'content_kind':'regular'})
        payload = dict(transcripts.build_transcript_payload('recover', 'en', False,
            [{'text':'Exact recovered caption', 'start':0, 'duration':1}]), status='complete')
        with patch.object(rss, 'sync_channel_feed', return_value={**feed, 'warnings':['Ancillary surface still unavailable']}), patch.object(core.youtube_worker, 'fetch_video_transcript', return_value=payload), patch.object(search, 'generate_content_embeddings', return_value=(
                [[1.] + [0.] * 383], [{'text':payload['text'], 'start_char':0, 'end_char':len(payload['text'])}], 'all-MiniLM-L6-v2')):
            result = core.run_youtube_pipeline(self.db, run_id='recovery', config_manager=config, max_videos_per_channel=45)
        self.assertEqual(result['transcripts_completed'], 1)
        self.assertEqual(repository.get_channel(self.db, 'UC_test')['status'], 'partial')
        codes = {error['code']:error['resolved'] for error in repository.get_run(self.db, 'recovery')['errors']}
        self.assertTrue(codes['YOUTUBE_CLASSIFICATION_UNKNOWN'])
        self.assertFalse(codes['DISCOVERY_PARTIAL'])
        with patch.object(rss, 'sync_channel_feed', return_value=feed), patch.object(core.youtube_worker, 'fetch_video_transcript') as fetch:
            core.run_youtube_pipeline(self.db, run_id='recovery', config_manager=config, max_videos_per_channel=45)
        fetch.assert_not_called()
        self.assertEqual(repository.get_channel(self.db, 'UC_test')['status'], 'idle')
        self.assertTrue(all(error['resolved'] for error in repository.get_run(self.db, 'recovery')['errors']))
