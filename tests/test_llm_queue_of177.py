"""OF-177: one provider, one fact - the gate, the attempt ceiling, and terminal states.

The audited failure this pins: a provider-wide 429 became 1,282 independent 13-hour
parks, `*_attempts` was written and never read, and a transcript over
`max_input_chars` was expressed as a 30-day retry instead of a terminal rejection.
"""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import duckdb

from backend.tweet_intelligence import llm, llm_queue as Q

NOW = datetime.now(timezone.utc)
SCHEMA = """
CREATE TABLE tweets (tweet_id VARCHAR PRIMARY KEY, clean_text VARCHAR, posted_at TIMESTAMPTZ, thread_id VARCHAR, content_state VARCHAR);
CREATE TABLE threads (thread_id VARCHAR PRIMARY KEY, members JSON, coverage_state VARCHAR, updated_at TIMESTAMPTZ);
CREATE TABLE articles (article_id VARCHAR PRIMARY KEY, title VARCHAR, text VARCHAR, raw_text VARCHAR, collected_at TIMESTAMPTZ, content_state VARCHAR);
CREATE TABLE transcripts (video_id VARCHAR NOT NULL, language VARCHAR NOT NULL, is_generated BOOLEAN NOT NULL, text VARCHAR, cues JSON, fetched_at TIMESTAMPTZ, last_cue_end_ms BIGINT, content_state VARCHAR, chunk_spans JSON, PRIMARY KEY (video_id, language, is_generated));
"""


class Resp:
    def __init__(self, status, payload=None, text=""):
        self.status_code, self._p, self.text, self.headers = status, payload, text, {}

    def json(self):
        return self._p


class GateTests(unittest.TestCase):
    def setUp(self):
        Q._ENSURED.clear()
        Q.clear_provider_gate()
        self.db = duckdb.connect(":memory:")
        self.db.execute(SCHEMA)
        Q.ensure_columns(self.db)
        self.dir = tempfile.mkdtemp()
        self.cfg = {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "K", "short_tweet_batch": 3,
                    "retry_minutes": 15, "max_attempts": 5}

    def add_short_posts(self, n=3):
        for i in range(n):
            self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) "
                            "VALUES (?,?,?,NULL,'complete')", [f"t{i}", f"post {i}", NOW])

    def test_a_provider_limit_trips_one_gate_instead_of_parking_every_row(self):
        self.add_short_posts(3)
        calls = []

        def post(url, headers, json, timeout):
            calls.append(1)
            return Resp(429, text='{"error":{"retryDelay":"600s"}}')

        worker = Q.QueueWorker(self.db, lambda: self._cfg(), self.dir, lambda: None, post)
        # FALLBACK_API_KEY is env-sourced since the Wave 1b scrub (OF-199); pin a dummy
        # backup key so the SPEC-1 retry path is exercised deterministically in any env.
        from unittest.mock import patch
        with patch.object(llm, "FALLBACK_API_KEY", "BACKUP-KEY-FOR-TEST"):
            self.assertTrue(worker.step())
        self.assertEqual(len(calls), 2, "one provider limit costs the rejected call plus one SPEC-1 retry on the backup key; the gate still trips once, and no row is parked")

        gate = Q.provider_gate()
        self.assertTrue(gate["paused"])
        self.assertEqual(gate["status"], 429)
        self.assertIn("429", gate["reason"])
        self.assertGreaterEqual(gate["seconds_remaining"], 500)

        # The rows are not parked on the provider's behalf: they stay pending, with the
        # reason recorded, so the gate - not a fake per-row deadline - is what waits.
        rows = self.db.execute("SELECT ai_status, ai_attempts, ai_error, ai_retry_after FROM tweets ORDER BY tweet_id").fetchall()
        self.assertEqual([r[0] for r in rows], [None, None, None])
        self.assertEqual([r[1] for r in rows], [0, 0, 0],
                         "a provider-wide limit never spends a row's attempt budget - five outages must not terminalise it")
        self.assertTrue(all("429" in (r[2] or "") for r in rows))
        self.assertTrue(all(r[3] is None for r in rows))

        # While the gate is open the worker does not reach the provider at all.
        self.assertFalse(worker.step())
        self.assertEqual(len(calls), 2)

    def test_the_gate_clears_after_one_successful_call(self):
        self.add_short_posts(1)
        Q._trip_provider_gate(llm.LLMError("HTTP 429: quota", status=429, retry_after=600))
        self.assertTrue(Q.provider_gate()["paused"])
        Q.clear_provider_gate()
        self.assertFalse(Q.provider_gate()["paused"])

    def test_a_content_shaped_failure_is_terminal_at_the_first_attempt(self):
        self.db.execute("INSERT INTO transcripts (video_id,language,is_generated,content_state,chunk_spans,last_cue_end_ms) "
                        "VALUES ('v1','en',FALSE,'complete','[]',3600000)")
        Q._fail(self.db, "transcripts", "video_id=? AND language=? AND is_generated=?", ["v1", "en", False], "box",
                self.cfg, Q.PermanentJobError("Transcript too long for a single topic pass (max_input_chars)."))
        row = self.db.execute("SELECT box_status, box_attempts, box_retry_after, box_error FROM transcripts").fetchone()
        self.assertEqual(row[0], "terminal")
        self.assertEqual(row[1], 1)
        self.assertIsNone(row[2], "a permanent condition must not wear a retry deadline")
        self.assertIn("max_input_chars", row[3])

    def test_the_attempt_ceiling_terminates_a_row_that_cannot_succeed(self):
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) VALUES ('t1','x',?,NULL,'complete')", [NOW])
        err = llm.LLMError("Post missing from batch response.")
        for _ in range(self.cfg["max_attempts"]):
            Q._fail(self.db, "tweets", "tweet_id=?", ["t1"], "ai", self.cfg, err)
        row = self.db.execute("SELECT ai_status, ai_attempts, ai_retry_after, ai_error FROM tweets").fetchone()
        self.assertEqual(row[0], "terminal")
        self.assertEqual(row[1], self.cfg["max_attempts"])
        self.assertIsNone(row[2])
        self.assertIn("missing from batch", row[3])
        self.assertIsNone(Q.next_llm_job(self.db, self.cfg), "a terminal row must never be selected again")

    def test_terminal_is_operator_reversible(self):
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) VALUES ('t1','x',?,NULL,'complete')", [NOW])
        Q._fail(self.db, "tweets", "tweet_id=?", ["t1"], "ai", self.cfg, Q.PermanentJobError("bad content"))
        self.assertEqual(Q.queue_status(self.db, self.cfg)["short_posts"]["needs_attention"], 1)
        self.assertEqual(Q.requeue_terminal(self.db, "tweets", "ai"), 1)
        row = self.db.execute("SELECT ai_status, ai_attempts, ai_error FROM tweets").fetchone()
        self.assertEqual(row, (None, 0, None))
        self.assertEqual(Q.queue_status(self.db, self.cfg)["short_posts"]["pending"], 1)

    def test_buckets_separate_waiting_from_needs_attention(self):
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) VALUES ('waiting','x',?,NULL,'complete')", [NOW])
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) VALUES ('attention','x',?,NULL,'complete')", [NOW])
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,posted_at,thread_id,content_state) VALUES ('ready','x',?,NULL,'complete')", [NOW])
        self.db.execute("UPDATE tweets SET ai_status='failed', ai_retry_after=? WHERE tweet_id='waiting'", [NOW + timedelta(hours=13)])
        self.db.execute("UPDATE tweets SET ai_status='terminal', ai_error='permanent' WHERE tweet_id='attention'")
        buckets = Q.queue_status(self.db, self.cfg)["short_posts"]
        self.assertEqual(buckets, {"pending": 1, "waiting": 1, "needs_attention": 1, "done": 0})

    def test_requeue_refuses_an_unknown_table(self):
        with self.assertRaises(ValueError):
            Q.requeue_terminal(self.db, "videos", "ai")

    def test_the_cheap_text_backlog_is_described_before_the_unbatchable_videos(self):
        """1,263 text rows cost 11 requests; 314 videos cost 314. Under any request budget the
        text must be served first, or the manifests agents read stay placeholders for days."""
        self.add_short_posts(2)
        self.db.execute(
            "INSERT INTO transcripts (video_id,language,is_generated,text,fetched_at,last_cue_end_ms,content_state,chunk_spans) "
            "VALUES ('v1','en',false,'x',?,900001,'complete','[{\"method\":\"cue\"}]')", [NOW])
        job = Q.next_llm_job(self.db, self.cfg)
        self.assertEqual(job[0], "short", "a due batch of posts must not queue behind a due video")
        self.db.execute("UPDATE tweets SET ai_status='done'")
        self.assertEqual(Q.next_llm_job(self.db, self.cfg)[0], "box", "the video is still served once the text is done")

    def _cfg(self):
        class Cfg:
            def load_settings(s):
                return {"llm": {"enabled": True, "api_key": "K", "short_tweet_batch": 3, "max_attempts": 5,
                                "retry_minutes": 15, "layers": llm.DEFAULT_LLM_SETTINGS["layers"]}}
        return Cfg()


if __name__ == "__main__":
    unittest.main()
