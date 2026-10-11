"""Discovery must not turn failed requests or unscoped HTML into success."""
import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from backend.tweet_intelligence import repository, rss
from backend.tweet_intelligence.db_owner import DatabaseOwner


class YouTubeDiscoveryFailures(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:')
        self.db.init_schema()
        repository.upsert_channel(self.db, {'channel_id': 'UC_test', 'handle': '@test', 'name': 'Test',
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

    def test_404_fallback_uses_scoped_source_title_without_inventing_date(self):
        data = self.data()
        data['unrelated'] = {'videoId': 'zyxwvutsrqp'}
        with patch.object(rss.urllib.request, 'urlopen', return_value=self.html_response(data)):
            result = rss.sync_channel_feed(self.db, 'UC_test', http_fetcher=MagicMock(
                side_effect=HTTPError('rss', 404, 'Not Found', {}, None)))
        self.assertEqual(result['videos_found'], 1)
        video = repository.get_video(self.db, 'abcdefghijk')
        self.assertEqual(video['title'], 'Authentic source title')
        self.assertIsNone(video['published_at'])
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


if __name__ == '__main__':
    unittest.main()
