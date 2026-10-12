import unittest
from backend.tweet_intelligence.rss import parse_channel_rss


class TestRssCanonicalIdentity(unittest.TestCase):
    def test_shortened_feed_id_requires_canonical_author_agreement(self):
        channel='UCCGG9j6abrpdKNgKlMBh6Ag'
        url='https://www.youtube.com/channel/'+channel
        xml=f'''<feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:yt="http://www.youtube.com/xml/schemas/2015">
          <id>yt:channel:{channel[2:]}</id><yt:channelId>{channel[2:]}</yt:channelId>
          <link rel="alternate" href="{url}"/><author><uri>{url}</uri></author>
          <entry><id>yt:video:CVQm9a_RMT4</id><yt:videoId>CVQm9a_RMT4</yt:videoId>
          <yt:channelId>{channel}</yt:channelId><title>Original source</title></entry></feed>'''
        result=parse_channel_rss(xml)
        self.assertEqual(result['channel_id'],channel)
        self.assertEqual([r['video_id'] for r in result['entries']],['CVQm9a_RMT4'])
        foreign=xml.replace('<uri>'+url+'</uri>','<uri>https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa</uri>')
        self.assertEqual(parse_channel_rss(foreign)['entries'],[])
        foreign_entry=xml.replace(f'<yt:channelId>{channel}</yt:channelId>',
            '<yt:channelId>UCaaaaaaaaaaaaaaaaaaaaaa</yt:channelId>')
        self.assertEqual(parse_channel_rss(foreign_entry)['entries'],[])
        missing_link=xml.replace(f'<link rel="alternate" href="{url}"/>','')
        self.assertEqual(parse_channel_rss(missing_link)['entries'],[])
