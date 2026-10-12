import unittest
from unittest.mock import Mock
import numpy as np
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TestCanonicalSearch(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(":memory:"); self.db.init_schema()
        vector = [1.0] + [0.0] * 383
        span = [{"text": "workflow offer", "start_char": 0, "end_char": 14}]
        repository.upsert_tweet(self.db, {"tweet_id": "shared", "thread_id": "shared",
            "clean_text": "workflow offer", "media": [{"type": "image"}],
            "embeddings": [vector], "chunk_spans": span, "model_name": "test-model"})
        repository.upsert_thread(self.db, {"thread_id": "shared", "root_tweet_id": "shared",
            "members": [{"tweet_id": "shared", "text": "workflow offer", "ordinal": 0}],
            "tweet_ids": ["shared"], "coverage_state": "complete"})
        repository.upsert_article(self.db, {"article_id": "shared", "url": "https://x.com/i/article/shared",
            "title": "workflow", "text": "workflow offer", "embeddings": [vector], "chunk_spans": span})
        self.engine = Mock(degraded=False, model_name="test-model")
        self.engine.embed_query.return_value = np.array(vector, dtype=np.float32)

    def tearDown(self):
        self.db.close()

    def test_root_and_thread_deduplicate_before_pagination_without_losing_article(self):
        result = search.search_content(self.db, "workflow", historical=True, engine=self.engine)
        self.assertEqual(result["total"], 2)
        self.assertEqual(sum(x["kind"] in ("tweet", "thread") for x in result["items"]), 1)
        self.assertTrue(next(x for x in result["items"] if x["kind"] != "article")["unread_media"])
        pages = [search.search_content(self.db, "workflow", historical=True, engine=self.engine, limit=1, offset=i) for i in range(3)]
        self.assertEqual([p["total"] for p in pages], [2, 2, 2])
        self.assertEqual([len(p["items"]) for p in pages], [1, 1, 0])
        self.assertEqual([p["items"][0] for p in pages[:2]], result["items"])
        self.assertEqual(search.search_content(self.db, "workflow", kind="thread", engine=self.engine)["total"], 1)

    def test_empty_listing_deduplicates_and_preserves_media_notice(self):
        result = search.search_content(self.db, "", allow_empty=True, historical=True, engine=self.engine)
        self.assertEqual(result["total"], 2)
        self.assertTrue(next(x for x in result["items"] if x["kind"] != "article")["unread_media"])
        self.engine.embed_query.assert_not_called()

    def test_thread_only_search_preserves_root_media_notice(self):
        result = search.search_content(self.db, 'workflow', kind='thread', engine=self.engine)
        self.assertEqual(result['total'], 1)
        self.assertTrue(result['items'][0]['unread_media'])

    def test_member_media_notice_does_not_depend_on_root_media(self):
        self.db.execute("UPDATE tweets SET media='[]' WHERE tweet_id='shared'")
        repository.upsert_thread(self.db, {'thread_id': 'shared', 'root_tweet_id': 'shared',
            'members': [{'tweet_id': 'shared', 'text': 'workflow offer', 'media': ['image-url']}],
            'tweet_ids': ['shared'], 'coverage_state': 'complete'})
        result = search.search_content(self.db, 'workflow', kind='thread', engine=self.engine)
        self.assertTrue(result['items'][0]['unread_media'])
