"""The queue's status must describe work that can actually happen.

Measured on the live archive 2026-11-18: `articles` reported one item pending for
hours while nothing was ever picked. `queue_status` counted `content_state='complete'`
alone, but `_long_candidates` also requires 200 characters, so a short complete
article was permanently visible as outstanding work that no worker would take.

The contract these tests pin: `pending + waiting + needs_attention + done` counts the
eligible set, and `pending` reaches zero when the eligible work is done.
"""
import unittest
from datetime import datetime, timezone

import duckdb

from backend.tweet_intelligence import llm_queue as Q

NOW = datetime.now(timezone.utc)
SCHEMA = """
CREATE TABLE tweets (tweet_id VARCHAR PRIMARY KEY, clean_text VARCHAR, posted_at TIMESTAMPTZ, thread_id VARCHAR, content_state VARCHAR);
CREATE TABLE threads (thread_id VARCHAR PRIMARY KEY, members JSON, coverage_state VARCHAR, updated_at TIMESTAMPTZ);
CREATE TABLE articles (article_id VARCHAR PRIMARY KEY, title VARCHAR, text VARCHAR, raw_text VARCHAR, collected_at TIMESTAMPTZ, content_state VARCHAR);
CREATE TABLE transcripts (video_id VARCHAR NOT NULL, language VARCHAR NOT NULL, is_generated BOOLEAN NOT NULL, text VARCHAR, cues JSON, fetched_at TIMESTAMPTZ, last_cue_end_ms BIGINT, content_state VARCHAR, chunk_spans JSON, PRIMARY KEY (video_id, language, is_generated));
"""


class ArticleEligibilityTests(unittest.TestCase):
    def setUp(self):
        Q._ENSURED.clear()
        Q.clear_provider_gate()
        self.db = duckdb.connect(":memory:")
        self.db.execute(SCHEMA)
        Q.ensure_columns(self.db)
        self.cfg = {"enabled": True, "provider": "agy", "model": "gemini-3.8-flash-medium",
                    "box_min_minutes": 15, "long_batch_items": 60, "long_batch_chars": 500000}

    def tearDown(self):
        self.db.close()

    def _article(self, article_id, chars, state="complete"):
        self.db.execute(
            "INSERT INTO articles (article_id, title, text, collected_at, content_state) VALUES (?,?,?,?,?)",
            [article_id, "title", "x" * chars, NOW, state])

    def test_a_short_complete_article_is_not_counted_as_pending_work(self):
        self._article("a-short", 100)
        self._article("a-long", 400)
        buckets = Q.queue_status(self.db, self.cfg)["articles"]
        self.assertEqual(buckets["pending"], 1)
        self.assertEqual(sum(buckets.values()), 1)
        picked = [key for kind, key in Q._long_candidates(self.db, self.cfg, NOW) if kind == "article"]
        self.assertEqual(picked, ["a-long"])

    def test_pending_reaches_zero_when_the_eligible_work_is_done(self):
        self._article("a-short", 100)
        self._article("a-long", 400)
        self.db.execute("UPDATE articles SET ai_status='done' WHERE article_id='a-long'")
        buckets = Q.queue_status(self.db, self.cfg)["articles"]
        self.assertEqual(buckets["pending"], 0)
        self.assertEqual(buckets["done"], 1)

    def test_an_incomplete_article_is_never_offered(self):
        self._article("a-partial", 900, state="partial")
        buckets = Q.queue_status(self.db, self.cfg)["articles"]
        self.assertEqual(sum(buckets.values()), 0)
        self.assertEqual(Q._long_candidates(self.db, self.cfg, NOW), [])


if __name__ == "__main__":
    unittest.main()
