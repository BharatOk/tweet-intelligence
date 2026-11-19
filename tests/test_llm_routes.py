"""Endpoints + worker lifecycle for the AI understanding passes."""
import json, tempfile, unittest
from unittest import mock
import duckdb
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.tweet_intelligence import llm, llm_queue as Q, llm_routes
from backend.tweet_intelligence.config import ConfigManager
from tests.test_topics import SCHEMA, vec, make_video, gem, NOW

class DB:  # thread-safe stand-in for DatabaseOwner
    def __init__(self, c): self.c = c
    def execute(self, q, p=None):
        cur = self.c.cursor(); return cur.execute(q, p) if p is not None else cur.execute(q)

class RouteTests(unittest.TestCase):
    def setUp(self):
        Q._ENSURED.clear()
        raw = duckdb.connect(":memory:"); raw.execute(SCHEMA); self.db = DB(raw); Q.ensure_columns(self.db)
        cues, _, text = make_video()
        raw.execute("INSERT INTO youtube_channels VALUES ('UC1','a','@c','Chan',TRUE)")
        raw.execute("INSERT INTO videos VALUES ('v1','UC1','https://youtu.be/v1','T',?,?, 'complete')", [NOW, NOW])
        spans = [{"text": "alpha", "start_ms": 0, "end_ms": 1000, "method": "semantic"}, {"text": "beta", "start_ms": 1000, "end_ms": 2000, "method": "semantic"}]
        raw.execute("INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,cues,fetched_at,last_cue_end_ms,content_state,chunk_spans) VALUES ('v1','en',FALSE,'s',?,?,?,1800000,'complete',?)",
                    [text, json.dumps(cues), NOW, json.dumps(spans)])
        self.dir = tempfile.mkdtemp()
        app = FastAPI(); app.state.db = self.db; app.state.config = ConfigManager(self.dir + "/settings.json")
        app.state.data_dir = self.dir; app.state.embedding_engine = None
        llm_routes.register(app); self.app = app

    def test_status_errors_test_rebuild_and_boxes(self):
        with TestClient(self.app) as c:
            self.assertTrue(self.app.state.llm_worker.is_alive())
            st = c.get("/v1/llm/status").json()["data"]
            self.assertFalse(st["configured"]); self.assertEqual(st["queue"]["boxes"]["pending"], 1)
            self.assertEqual(c.post("/v1/llm/test").json()["error"]["code"], "LLM_NOT_CONFIGURED")
            self.app.state.config.update_settings({"llm": {"enabled": True, "api_key": "K", "retry_minutes": 5}})
            with mock.patch.object(llm, "call_llm", return_value="OK"):
                self.assertTrue(c.post("/v1/llm/test").json()["data"]["success"])
            with mock.patch.object(llm, "call_llm", side_effect=llm.LLMError("HTTP 429: quota", status=429)):
                res = c.post("/v1/llm/test").json()["data"]
            self.assertFalse(res["success"]); self.assertEqual(res["status"], 429)
            errs = c.get("/v1/llm/errors?limit=5").json()["data"]["items"]
            self.assertEqual(errs[0]["status"], 429); self.assertEqual(c.get("/v1/llm/status").json()["data"]["last_error"]["status"], 429)
            doc = {"version": 1, "boxes": [{"id": "b1", "description": "Topic one", "chunks": [0, 1], "unclassified": False}]}
            self.db.execute("UPDATE transcripts SET topic_boxes=?::JSON, box_status='done', box_sig=md5(CAST(chunk_spans AS VARCHAR))", [json.dumps(doc)])
            box = c.get("/v1/videos/v1/topic-boxes").json()["data"]["tracks"][0]["boxes"][0]
            self.assertEqual(box["ranges_ms"], [[0, 2000]]); self.assertEqual(box["description"], "Topic one")
            self.assertEqual(c.post("/v1/topic-boxes/rebuild").json()["data"]["boxes_wiped_for_transcripts"], 1)
            self.assertEqual(c.get("/v1/videos/v1/topic-boxes").json()["data"]["tracks"][0]["boxes"], [])
            self.assertEqual(c.get("/v1/videos/nope/topic-boxes").status_code, 404)
            self.db.execute("INSERT INTO tweets (tweet_id,url,author_handle,author_name,clean_text,posted_at,content_state,ai_class,ai_summary,ai_status,ai_done_at) VALUES "
                            "('r1','https://x.com/a/status/r1','@a','a','Buy now!!',?, 'complete','ad','Pure promotion.','done',?), "
                            "('r2','https://x.com/b/status/r2','@b','b','lol',?, 'complete','story','Joke.','done',?)", [NOW, NOW, NOW, NOW])
            rej = c.get("/v1/rejected-posts").json()["data"]
            self.assertEqual(rej["total"], 2); self.assertEqual({i["verdict"] for i in rej["items"]}, {"ad", "story"})
            self.assertEqual(c.get("/v1/rejected-posts?verdict=ad").json()["data"]["items"][0]["reason"], "Pure promotion.")
            self.assertEqual(c.get("/v1/rejected-posts?verdict=bogus").json()["error"]["code"], "INVALID_VERDICT")
            self.assertTrue(c.post("/v1/rejected-posts/r1/restore").json()["data"]["restored"])
            self.assertEqual(c.post("/v1/rejected-posts/r1/restore").status_code, 404)
            self.assertEqual(c.get("/v1/rejected-posts").json()["data"]["total"], 1)
            self.assertEqual(c.get("/v1/llm/status").json()["data"]["queue"]["rejected_posts"], {"ad": 0, "story": 1})
        self.assertTrue(self.app.state.llm_worker.stop_event.is_set())

    def test_rebuild_can_target_one_track(self):
        """Repairing an old track must not re-ask the model for the whole archive."""
        doc = {"version": 1, "boxes": [{"id": "b1", "description": "Topic one", "chunks": [0, 1], "unclassified": False}]}
        self.db.execute("UPDATE transcripts SET topic_boxes=?::JSON, box_status='done', box_sig=md5(CAST(chunk_spans AS VARCHAR))", [json.dumps(doc)])
        cues, _, text = make_video()
        spans = [{"text": "alpha", "start_ms": 0, "end_ms": 1000, "method": "semantic"}]
        self.db.execute("INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,cues,fetched_at,last_cue_end_ms,content_state,chunk_spans) "
                        "VALUES ('v2','en',FALSE,'s2',?,?,?,1800000,'complete',?)",
                        [text, json.dumps(cues), NOW, json.dumps(spans)])
        self.db.execute("UPDATE transcripts SET topic_boxes=?::JSON, box_status='done', box_sig=md5(CAST(chunk_spans AS VARCHAR)) WHERE video_id='v2'", [json.dumps(doc)])
        with TestClient(self.app) as c:
            got = c.post("/v1/topic-boxes/rebuild", json={"video_ids": ["v1", "missing"]}).json()["data"]
            self.assertEqual(got["boxes_wiped_for_transcripts"], 1)
            self.assertEqual(got["video_ids"], ["v1"])
            self.assertEqual(c.get("/v1/videos/v1/topic-boxes").json()["data"]["tracks"][0]["boxes"], [])
            left = self.db.execute("SELECT topic_boxes IS NOT NULL FROM transcripts WHERE video_id='v2'").fetchone()[0]
            self.assertTrue(left)

    def test_unpark_makes_parked_rows_due(self):
        from datetime import datetime, timedelta, timezone
        future = datetime.now(timezone.utc) + timedelta(hours=8)
        self.db.execute("INSERT INTO tweets (tweet_id,url,author_handle,author_name,clean_text,posted_at,content_state,ai_status,ai_retry_after) VALUES "
                        "('p1','https://x.com/a/status/p1','@a','a','Parked post',?, 'complete','failed',?)", [NOW, future])
        self.db.execute("UPDATE transcripts SET box_status='failed', box_retry_after=?", [future])
        with TestClient(self.app) as c:
            st = c.get("/v1/llm/status").json()["data"]["queue"]
            self.assertEqual(st["short_posts"]["waiting"], 1)
            self.assertEqual(st["boxes"]["waiting"], 1)
            got = c.post("/v1/llm/unpark").json()["data"]["unparked"]
            self.assertEqual(got["tweets"], 1)
            self.assertEqual(got["transcripts"], 1)
            st = c.get("/v1/llm/status").json()["data"]["queue"]
            self.assertEqual(st["short_posts"]["waiting"], 0)
            self.assertEqual(st["short_posts"]["pending"], 1)
            self.assertEqual(st["boxes"]["pending"], 1)

if __name__ == "__main__":
    unittest.main()
