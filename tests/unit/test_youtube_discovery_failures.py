"""Discovery must not turn failed requests or unscoped HTML into success."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from backend.tweet_intelligence import repository, rss
from backend.tweet_intelligence.db_owner import DatabaseOwner


class YouTubeDiscoveryFailures(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        repository.upsert_channel(self.db, {'channel_id': 'UC_test', 'handle': '@test', 'name': 'Test',
                                          'include_shorts':False, 'include_live':False,
                                          'rss_url': 'https://www.youtube.com/feeds/videos.xml?channel_id=UC_test'})

    def tearDown(self):
        self.db.close()

    def test_network_failure_does_not_fallback_or_advance_success(self):
        with patch.object(rss, 'parse_channel_videos_html', return_value={'entries': [], 'gap_detected': False}) as fallback:
            with self.assertRaisesRegex(OSError, 'offline'):
                rss.sync_channel_feed(self.db, 'UC_test', http_fetcher=MagicMock(side_effect=OSError('offline')))
            fallback.assert_not_called()
        channel = repository.get_channel(self.db, 'UC_test')
        self.assertIsNone(channel['last_checked_at'])
        self.assertIsNone(channel['last_full_success_at'])
        self.assertIn('offline', channel['last_error'])

    def test_rediscovery_requeues_unavailable_premiere_without_downgrading_saved_video(self):
        self.db.execute("UPDATE youtube_channels SET last_checked_at=CURRENT_TIMESTAMP WHERE channel_id='UC_test'")
        for vid, status in [('premiere', 'unavailable'), ('saved', 'complete')]:
            repository.upsert_video(self.db, {'video_id':vid, 'channel_id':'UC_test',
                'title':vid, 'url':f'https://www.youtube.com/watch?v={vid}',
                'transcript_status':status,
                'transcript_error':'Premieres in 22 hours' if status == 'unavailable' else None})
        xml = '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>UC_test</yt:channelId>' + ''.join(
            f'<entry><yt:videoId>{vid}</yt:videoId><title>{vid}</title></entry>'
            for vid in ['premiere', 'saved']) + '</feed>'
        result = rss.sync_channel_feed(self.db, 'UC_test', xml_content=xml)
        self.assertEqual(result['videos_found'], 2)
        premiere = repository.get_video(self.db, 'premiere')
        self.assertEqual(premiere['transcript_status'], 'pending')
        self.assertIsNone(premiere['transcript_error'])
        self.assertEqual(repository.get_video(self.db, 'saved')['transcript_status'], 'complete')

    def test_rediscovery_updates_pending_broadcast_to_archived_live(self):
        self.db.execute("UPDATE youtube_channels SET last_checked_at=CURRENT_TIMESTAMP WHERE channel_id='UC_test'")
        repository.upsert_video(self.db, {'video_id':'broadcast', 'channel_id':'UC_test',
            'title':'Broadcast', 'url':'https://www.youtube.com/watch?v=broadcast',
            'content_kind':'live_pending'})
        with patch.object(rss, 'fetch_channel_feed', return_value=(None, {}, 404)), patch.object(
                rss, 'discover_channel_surfaces', return_value={'gap_detected':False, 'entries':[
                    {'video_id':'broadcast', 'title':'Replay', 'url':'https://www.youtube.com/watch?v=broadcast',
                     'content_kind':'archived_live'}]}):
            rss.sync_channel_feed(self.db, 'UC_test')
        video = repository.get_video(self.db, 'broadcast')
        self.assertEqual(video['content_kind'], 'archived_live')
        self.assertEqual(video['transcript_status'], 'pending')

    def html_response(self, data):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = ('<script>var ytInitialData = ' + json.dumps(data) + ';</script>').encode()
        return response

    def data(self):
        return {'metadata': {'channelMetadataRenderer': {'externalId': 'UC_test'}}, 'contents': {
            'twoColumnBrowseResultsRenderer': {'tabs': [{'tabRenderer': {'selected': True, 'content': {
                'richGridRenderer': {'contents': [{'richItemRenderer': {'content': {'lockupViewModel': {
                    'contentType': 'LOCKUP_CONTENT_TYPE_VIDEO', 'contentId': 'abcdefghijk',
                    'metadata': {'lockupMetadataViewModel': {'title': {'content': 'Authentic source title'}}}
                }}}}]}}}}]}}}

    def test_404_fallback_uses_scoped_source_title_and_verified_bootstrap_date(self):
        data = self.data()
        data['unrelated'] = {'videoId': 'zyxwvutsrqp'}
        date = datetime.now(timezone.utc) - timedelta(days=1)
        player = MagicMock()
        player.__enter__.return_value = player
        player.read.return_value = ('<script>var ytInitialPlayerResponse = ' + json.dumps({
            'videoDetails': {'videoId': 'abcdefghijk', 'channelId': 'UC_test'},
            'microformat': {'playerMicroformatRenderer': {'publishDate': date.isoformat()}}
        }) + ';</script>').encode()
        with patch.object(rss.urllib.request, 'urlopen', side_effect=[self.html_response(data), player]):
            result = rss.sync_channel_feed(self.db, 'UC_test', http_fetcher=MagicMock(
                side_effect=HTTPError('rss', 404, 'Not Found', {}, None)))
        self.assertEqual(result['videos_found'], 1)
        video = repository.get_video(self.db, 'abcdefghijk')
        self.assertEqual(video['title'], 'Authentic source title')
        self.assertEqual(video['published_at'], date)
        self.assertIsNone(repository.get_video(self.db, 'zyxwvutsrqp'))

    def test_unrecognized_html_is_failure_not_empty_success(self):
        with patch.object(rss.urllib.request, 'urlopen', return_value=self.html_response({})):
            with self.assertRaises(ValueError):
                rss.sync_channel_feed(self.db, 'UC_test', http_fetcher=MagicMock(
                    side_effect=HTTPError('rss', 404, 'Not Found', {}, None)))
        self.assertIsNone(repository.get_channel(self.db, 'UC_test')['last_full_success_at'])

    def test_wrong_channel_html_is_rejected(self):
        data = self.data()
        data['metadata']['channelMetadataRenderer']['externalId'] = 'UC_other'
        with patch.object(rss.urllib.request, 'urlopen', return_value=self.html_response(data)):
            with self.assertRaises(ValueError):
                rss.parse_channel_videos_html(repository.get_channel(self.db, 'UC_test'))

    def test_bootstrap_excludes_verified_old_video(self):
        with patch.object(rss, 'discover_channel_surfaces', return_value={'gap_detected':False, 'entries':[
            {'video_id':'old', 'title':'Old', 'url':'https://youtube.com/watch?v=old'}]}), patch.object(
                rss, 'video_publication_date', return_value=datetime.now(timezone.utc)-timedelta(days=14)):
            result = rss.sync_channel_feed(self.db, 'UC_test', http_fetcher=MagicMock(
                side_effect=HTTPError('rss',404,'Not Found',{},None)))
        self.assertEqual(result['videos_found'], 0)
        self.assertIsNone(repository.get_video(self.db, 'old'))

    def test_publication_source_identity_mismatch_is_rejected(self):
        player = MagicMock()
        player.__enter__.return_value = player
        player.read.return_value = b'<script>var ytInitialPlayerResponse={"videoDetails":{"videoId":"other","channelId":"UC_test"}};</script>'
        with patch.object(rss.urllib.request, 'urlopen', return_value=player):
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                rss.video_publication_date('abcdefghijk','UC_test')

    def test_current_short_card_preserves_proven_type(self):
        data=self.data()
        grid=data['contents']['twoColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['richGridRenderer']
        grid['contents']=[{'richItemRenderer':{'content':{'shortsLockupViewModel':{
            'onTap':{'innertubeCommand':{'reelWatchEndpoint':{'videoId':'abcdefghijk'}}},
            'overlayMetadata':{'primaryText':{'content':'Real Short title'}}}}}}]
        with patch.object(rss.urllib.request,'urlopen',return_value=self.html_response(data)):
            item=rss.parse_channel_videos_html(repository.get_channel(self.db,'UC_test'),surface='shorts')['entries'][0]
        self.assertEqual(item['content_kind'],'short')
        self.assertEqual(item['title'],'Real Short title')

    def test_surface_merge_honors_flags_cap_and_deduplicates(self):
        channel=repository.get_channel(self.db,'UC_test')
        channel.update(include_shorts=True,include_live=True)
        def page(*args, surface, **kwargs):
            return {'entries':[{'video_id':surface+'1'},{'video_id':'shared'}]}
        with patch.object(rss,'parse_channel_videos_html',side_effect=page) as fetch:
            items=rss.discover_channel_surfaces(channel,set(),4)['entries']
            self.assertEqual([v['video_id'] for v in items],['videos1','shorts1','streams1','shared'])
            self.assertEqual(fetch.call_count,3)
        channel.update(include_shorts=False,include_live=False)
        with patch.object(rss,'parse_channel_videos_html',side_effect=page) as fetch:
            rss.discover_channel_surfaces(channel,set(),4)
            self.assertEqual(fetch.call_count,1)

    def test_stream_badges_prove_pending_replay_or_leave_unknown(self):
        data=self.data()
        content=data['contents']['twoColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['richGridRenderer']['contents'][0]['richItemRenderer']['content']
        card=content['lockupViewModel']
        for text,expected in [('Upcoming','live_pending'),('LIVE','live_pending'),('1:05:12','archived_live'),('unrecognized',None)]:
            card['contentImage']={'thumbnailViewModel':{'overlays':[{'thumbnailBottomOverlayViewModel':{'badges':[{'thumbnailBadgeViewModel':{'text':text}}]}}]}}
            with self.subTest(text=text), patch.object(rss.urllib.request,'urlopen',return_value=self.html_response(data)):
                item=rss.parse_channel_videos_html(repository.get_channel(self.db,'UC_test'),surface='streams')['entries'][0]
                self.assertEqual(item['content_kind'],expected)

    def test_regular_kind_requires_positive_selected_videos_surface(self):
        data = self.data()
        tab = data['contents']['twoColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']
        for route, expected in [('/@test/videos', 'regular'), ('', None)]:
            tab['endpoint'] = {'commandMetadata': {'webCommandMetadata': {'url': route}}}
            with self.subTest(route=route), patch.object(rss.urllib.request, 'urlopen', return_value=self.html_response(data)):
                item = rss.parse_channel_videos_html(repository.get_channel(self.db, 'UC_test'))['entries'][0]
                self.assertEqual(item['content_kind'], expected)

    def test_mismatched_rss_is_discarded_for_independently_verified_channel(self):
        self.db.execute("UPDATE youtube_channels SET last_checked_at=CURRENT_TIMESTAMP WHERE channel_id='UC_test'")
        xml='<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><yt:channelId>UC_other</yt:channelId><entry><yt:videoId>wrong_video</yt:videoId><title>Wrong source</title></entry></feed>'
        with patch.object(rss.urllib.request,'urlopen',return_value=self.html_response(self.data())):
            result=rss.sync_channel_feed(self.db,'UC_test',xml_content=xml)
        self.assertEqual(result['videos_found'],1)
        self.assertIsNone(repository.get_video(self.db,'wrong_video'))
        self.assertIsNotNone(repository.get_video(self.db,'abcdefghijk'))

    def test_pagination_reaches_limit_using_only_verified_grid_cards(self):
        data = self.data()
        grid = data['contents']['twoColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['richGridRenderer']['contents']
        grid.append({'continuationItemRenderer': {'continuationEndpoint': {'continuationCommand': {'token': 'next'}}}})
        initial = self.html_response(data)
        initial.read.return_value += b'<script>ytcfg.set(configVariable);ytcfg.set({"INNERTUBE_CONTEXT":{"client":{"clientName":"WEB","clientVersion":"test"}}});</script>'
        next_item = self.data()['contents']['twoColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['richGridRenderer']['contents'][0]
        next_item['richItemRenderer']['content']['lockupViewModel']['contentId'] = '12345678901'
        page = MagicMock()
        page.__enter__.return_value = page
        page.read.return_value = json.dumps({'onResponseReceivedActions':[{'appendContinuationItemsAction':{'continuationItems':[next_item]}}]}).encode()
        with patch.object(rss.urllib.request, 'urlopen', side_effect=[initial, page]) as request:
            result = rss.parse_channel_videos_html(repository.get_channel(self.db, 'UC_test'), max_videos=2)
        self.assertEqual([e['video_id'] for e in result['entries']], ['abcdefghijk', '12345678901'])
        self.assertEqual(request.call_count, 2)


if __name__ == '__main__':
    unittest.main()
