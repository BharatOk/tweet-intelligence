import json
import unittest
from backend.tweet_intelligence import channels


class ChannelResolutionIdentity(unittest.TestCase):
    own = 'UC' + 'a' * 22
    foreign = 'UC' + 'b' * 22

    def test_recommendation_metadata_cannot_resolve_requested_channel(self):
        html = '<script>var ytInitialData=' + json.dumps({'recommendations': [{'channelId': self.foreign}]}) + ';</script>'
        with self.assertRaises(ValueError):
            channels.resolve_channel_input('@requested', html_fetcher=lambda _: html)

    def test_typed_channel_metadata_wins_over_unrelated_nested_values(self):
        data = {'recommendations': [{'channelId': self.foreign, 'canonicalBaseUrl': '/@foreign'}],
                'metadata': {'channelMetadataRenderer': {'externalId': self.own,
                    'title': 'Authentic source', 'vanityChannelUrl': 'https://www.youtube.com/@requested'}}}
        html = '<script>var ytInitialData=' + json.dumps(data) + ';</script>'
        result = channels.resolve_channel_input('@requested', html_fetcher=lambda _: html)
        self.assertEqual(result['channel_id'], self.own)
        self.assertEqual(result['name'], 'Authentic source')
        self.assertEqual(result['handle'], '@requested')

    def test_explicit_canonical_id_cannot_be_replaced_by_other_page(self):
        html = f'<head><meta itemprop="identifier" content="{self.foreign}"></head>'
        with self.assertRaisesRegex(ValueError, 'identity'):
            channels.resolve_channel_input(self.own, html_fetcher=lambda _: html)

    def test_head_metadata_accepts_attribute_order_entities_and_ignores_body(self):
        html = f'<head><meta content="{self.own}" itemprop="identifier"><meta content="Author &amp; Co" property="og:title"><meta content="https://www.youtube.com/@requested" property="og:url"></head><body><meta itemprop="identifier" content="{self.foreign}"></body>'
        result = channels.resolve_channel_input('@requested', html_fetcher=lambda _: html)
        self.assertEqual(result['channel_id'], self.own)
        self.assertEqual(result['name'], 'Author & Co')
