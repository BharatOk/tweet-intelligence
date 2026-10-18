import unittest
from backend.tweet_intelligence import channels
from backend.tweet_intelligence.db_owner import DatabaseOwner


class ChannelPagingContractTests(unittest.TestCase):
    def test_equal_names_have_stable_complete_pages_for_all_and_enabled(self):
        db=DatabaseOwner(':memory:')
        reordered=DatabaseOwner(':memory:')
        try:
            db.init_schema()
            reordered.init_schema()
            for i in reversed(range(31)):
                db.execute("INSERT INTO youtube_channels(channel_id,name,rss_url,enabled) VALUES (?,'Same name',?,?)",[f'UC_{i:03}',f'https://www.youtube.com/feeds/videos.xml?channel_id=UC_{i:03}',i%2==0])
            for i in range(31):
                reordered.execute("INSERT INTO youtube_channels(channel_id,name,rss_url,enabled) VALUES (?,'Same name',?,?)",[f'UC_{i:03}',f'https://www.youtube.com/feeds/videos.xml?channel_id=UC_{i:03}',i%2==0])
            for enabled_only in [False,True]:
                with self.subTest(enabled_only=enabled_only):
                    rows=[]
                    for offset in range(0,35,7):rows+=channels.list_channels(db,limit=7,offset=offset,enabled_only=enabled_only)
                    expected=[f'UC_{i:03}' for i in range(31) if not enabled_only or i%2==0]
                    other=[]
                    for offset in range(0,35,7):other+=channels.list_channels(reordered,limit=7,offset=offset,enabled_only=enabled_only)
                    self.assertEqual(set(row['channel_id'] for row in rows),set(expected))
                    self.assertEqual([row['channel_id'] for row in rows],[row['channel_id'] for row in other])
                    self.assertTrue(all(row['preferred_languages']==['en'] for row in rows))
        finally:
            db.close()
            reordered.close()
