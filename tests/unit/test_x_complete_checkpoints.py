import unittest
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository

class CompleteCheckpointTests(unittest.TestCase):
    def test_only_complete_capture_bundles_can_stop_future_collection(self):
        with DatabaseOwner(":memory:") as owner:
            owner.init_schema()
            for identity, state, thread in [("101","complete",None),("102","partial",None),("103","preview",None),("104","complete","partial-thread"),("105","complete",None),("106","complete",None),("107","unavailable",None),("108","complete","full-thread"),("109","complete","full-thread"),("110","complete",None)]:
                owner.execute("INSERT INTO tweets(tweet_id,url,content_state,thread_id,raw_text,clean_text,collected_at) VALUES (?,?,?,?,'Full source','Full source',current_timestamp)",[identity,"https://x.com/a/status/"+identity,state,thread])
            owner.execute("INSERT INTO threads(thread_id,root_tweet_id,coverage_state,updated_at) VALUES ('partial-thread','105','partial',current_timestamp),('full-thread','108','complete',current_timestamp)")
            owner.execute("INSERT INTO articles(article_id,url,linked_tweet_id,content_state,raw_text,text,collected_at) VALUES ('partial-article','https://x.com/i/article/106','106','partial','Partial','Partial',current_timestamp),('full-article','https://x.com/i/article/110','110','complete','Full','Full',current_timestamp)")
            self.assertEqual(set(repository.get_recent_tweet_ids(owner)),{"101","108","109","110"})
            self.assertEqual(len(repository.get_recent_tweet_ids(owner,limit=2)),2)
