"""Tests: semantic chunking, LLM client/queue, Topic Boxes (stdlib unittest + duckdb)."""
import hashlib, json, random, re, tempfile, threading, unittest
from datetime import datetime, timedelta, timezone
import duckdb, numpy as np
from backend.tweet_intelligence import llm, llm_queue as Q, vector_index as V
from backend.tweet_intelligence.semantic_chunking import semantic_chunk_transcript

NOW = datetime.now(timezone.utc)
SCHEMA = """
CREATE TABLE tweets (tweet_id VARCHAR PRIMARY KEY, url VARCHAR, author_id VARCHAR, author_handle VARCHAR, author_name VARCHAR, raw_text VARCHAR, clean_text VARCHAR, posted_at TIMESTAMPTZ, collected_at TIMESTAMPTZ, thread_id VARCHAR, quote_tweet_id VARCHAR, reply_to_tweet_id VARCHAR, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON);
CREATE TABLE threads (thread_id VARCHAR PRIMARY KEY, root_tweet_id VARCHAR, members JSON, coverage_state VARCHAR, updated_at TIMESTAMPTZ);
CREATE TABLE articles (article_id VARCHAR PRIMARY KEY, url VARCHAR, author_id VARCHAR, author_handle VARCHAR, author_name VARCHAR, title VARCHAR, raw_text VARCHAR, text VARCHAR, preview_text VARCHAR, published_at TIMESTAMPTZ, collected_at TIMESTAMPTZ, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON);
CREATE TABLE youtube_channels (channel_id VARCHAR PRIMARY KEY, author_id VARCHAR, handle VARCHAR, name VARCHAR, enabled BOOLEAN DEFAULT TRUE);
CREATE TABLE videos (video_id VARCHAR PRIMARY KEY, channel_id VARCHAR, url VARCHAR UNIQUE, title VARCHAR, published_at TIMESTAMPTZ, discovered_at TIMESTAMPTZ, transcript_status VARCHAR);
CREATE TABLE transcripts (video_id VARCHAR NOT NULL, language VARCHAR NOT NULL, is_generated BOOLEAN NOT NULL, content_sha256 VARCHAR, text VARCHAR, cues JSON, fetched_at TIMESTAMPTZ, last_cue_end_ms BIGINT, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON, model_name VARCHAR, PRIMARY KEY (video_id, language, is_generated));
"""
TOPICS = {"A": "domain warmup spf dkim dmarc mailbox reputation sending volume inbox placement",
          "B": "pricing offer guarantee risk reversal case study proof social testimonial landing",
          "C": "linkedin connection request profile banner headline voice note video outreach"}

def vec(t):
    v = np.zeros(384, np.float32)
    for w in re.findall(r"\w+", t.lower()): v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 384] += 1
    n = np.linalg.norm(v); return v / n if n else v

class Eng:
    degraded = False; model_name = "all-MiniLM-L6-v2"
    def embed_chunks(self, cs): return [vec(c["text"]).tolist() for c in cs]
    def embed_query(self, q): return vec(q)

def make_video(order=("A", "B", "A", "C", "B"), per=14, seed=1):
    random.seed(seed); cues, labels, t = [], [], 0
    for tp in order:
        ws = TOPICS[tp].split()
        for _ in range(per):
            cues.append({"text": " ".join(random.choice(ws) for _ in range(12)) + ".", "start_ms": t, "end_ms": t + 5000})
            labels.append(tp); t += 5000
    return cues, labels, " ".join(c["text"] for c in cues)

class Resp:
    def __init__(self, status, payload=None, text=""): self.status_code, self._p, self.text, self.headers = status, payload, text, {}
    def json(self): return self._p
def gem(text): return Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})

class Base(unittest.TestCase):
    def setUp(self):
        V._INDEXES.clear(); Q._ENSURED.clear(); Q.clear_provider_gate()
        self.db = duckdb.connect(":memory:"); self.db.execute(SCHEMA); Q.ensure_columns(self.db)
        self.dir = tempfile.mkdtemp(); self.eng = Eng()
        self.cues, self.labels, self.text = make_video()
        self.db.execute("INSERT INTO youtube_channels VALUES ('UC1','a','@c','Chan',TRUE)")
        self.db.execute("INSERT INTO videos VALUES ('v1','UC1','https://youtu.be/v1','Cold email deep dive',?,?,'complete')", [NOW, NOW])
        old = [{"text": self.text[:500], "start_char": 0, "end_char": 500, "start_ms": 0}]  # legacy fixed-size style (no 'method')
        self.db.execute("INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,cues,fetched_at,last_cue_end_ms,content_state,embeddings,chunk_spans,model_name) VALUES ('v1','en',FALSE,'sha1',?,?,?,?, 'complete', ?, ?, 'm')",
                        [self.text, json.dumps(self.cues), NOW, 1800000, [vec("x").tolist()], json.dumps(old)])
        self.cfg = {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "SECRETKEY"}

    def rechunk(self):
        self.assertTrue(Q.rechunk_transcript(self.db, self.eng, ("v1", "en", False)))
        return json.loads(self.db.execute("SELECT chunk_spans FROM transcripts").fetchone()[0])

class ChunkTests(Base):
    def test_semantic_chunks_do_not_mix_topics_and_cover_text(self):
        ch = semantic_chunk_transcript(self.text, self.cues, self.eng)
        self.assertGreaterEqual(len(ch), 5)
        for c in ch:
            ls = {self.labels[i] for i, cu in enumerate(self.cues) if cu["start_ms"] >= c["start_ms"] and cu["end_ms"] <= c["end_ms"]}
            self.assertEqual(len(ls), 1, "chunk spans two topics")
            self.assertLessEqual(len(c["text"].split()), 150)
        self.assertEqual("".join(c["text"] for c in ch).replace(" ", ""), self.text.replace(" ", ""))

    def test_degraded_or_missing_cues_fall_back(self):
        class Dead(Eng): degraded = True
        self.assertIsNone(semantic_chunk_transcript(self.text, self.cues, Dead()))
        self.assertIsNone(semantic_chunk_transcript(self.text, [], self.eng))

    def test_backfill_marks_semantic_and_clears_old_boxes(self):
        self.db.execute("UPDATE transcripts SET box_status='done', topic_boxes='{}'")
        spans = self.rechunk()
        self.assertTrue(all(s["method"] == "semantic" for s in spans))
        self.assertIsNone(self.db.execute("SELECT box_status FROM transcripts").fetchone()[0])
        self.assertIsNone(Q.next_backfill(self.db, set()))

class IndexTests(Base):
    def test_signature_reads_each_aggregate_separately(self):
        # One fused SELECT over the nested vector column exhausts the archive's
        # memory budget; every aggregate must be its own small query.
        class Stingy:
            def __init__(self, con): self.con = con
            def execute(self, sql, parameters=None):
                if sql.upper().count("COUNT(") > 1:
                    raise duckdb.OutOfMemoryException("failed to pin block of size 256.0 KiB")
                return self.con.execute(sql, parameters) if parameters is not None else self.con.execute(sql)
        db = Stingy(self.db)
        V._INDEXES.clear()
        snap = V.get_index(db).snapshot(db)
        self.assertEqual(len([c for c in snap.chunks if c.kind == "youtube"]), 1)
        sig = V.get_index(db)._signature(db, "transcripts")
        self.assertEqual(len(sig), 5)                       # count, embedded, method, re-chunk, max(fetched_at)
        self.assertEqual(sig[-1], NOW)                      # max(timestamp) must stay last

    def test_incremental_refresh_filters_on_the_latest_timestamp(self):
        idx = V.VectorIndex()
        idx.snapshot(self.db)
        later = NOW + timedelta(minutes=1)
        self.db.execute("UPDATE transcripts SET fetched_at = ?", [later])
        seen = []
        class Recording:
            def __init__(self, con, seen): self.con, self.seen = con, seen
            def execute(self, sql, parameters=None):
                self.seen.append((sql, parameters))
                return self.con.execute(sql, parameters) if parameters is not None else self.con.execute(sql)
        self.assertTrue(idx._refresh_table(Recording(self.db, seen), "transcripts"))
        cutoffs = [p[0] for sql, p in seen if ">= ?" in sql and p]
        self.assertEqual(cutoffs, [NOW])                    # the previous max timestamp, not a count

    def test_index_follows_semantic_rechunk(self):
        V._INDEXES.clear()
        before = len(V.get_index(self.db).snapshot(self.db).chunks)
        V.get_index(self.db)._checked = 0
        n = len(self.rechunk())
        V.get_index(self.db)._checked = 0
        snap = V.get_index(self.db).snapshot(self.db)
        self.assertEqual(len([c for c in snap.chunks if c.kind == "youtube"]), n)
        self.assertTrue(all(c.end_ms >= 0 for c in snap.chunks if c.kind == "youtube"))

class BoxTests(Base):
    def box_reply(self, n):
        half = n // 2
        return gem(json.dumps({"topics": [
            {"description": "Domain warmup and SPF/DKIM setup", "chunk_ids": list(range(0, 3)) + list(range(half, half + 2))},
            {"description": "Offer and proof on landing pages", "chunk_ids": [1, 3, 4]}]}))

    def test_box_build_multilabel_unclassified_and_rebuild(self):
        spans = self.rechunk(); n = len(spans)
        calls = []
        def post(url, headers, json, timeout):
            calls.append((url, headers, json)); return self.box_reply(n)
        self.assertEqual(Q.next_llm_job(self.db, self.cfg)[0], "box")
        self.assertTrue(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post))
        url, headers, body = calls[0]
        self.assertIn("gemini-2.5-flash:generateContent", url); self.assertEqual(headers["x-goog-api-key"], "SECRETKEY")
        self.assertIn("[0]", body["contents"][0]["parts"][0]["text"])
        doc = json.loads(self.db.execute("SELECT topic_boxes FROM transcripts").fetchone()[0])
        boxes = {b["id"]: b for b in doc["boxes"]}
        self.assertIn(1, boxes["b1"]["chunks"]); self.assertIn(1, boxes["b2"]["chunks"])  # shade chunk in both boxes
        covered = set().union(*[set(b["chunks"]) for b in doc["boxes"]])
        self.assertEqual(covered, set(range(n)))                                          # nothing dropped
        self.assertTrue(any(b["unclassified"] for b in doc["boxes"]))
        self.assertNotIn("text", json.dumps(doc))                                          # derived: no chunk text copied
        self.assertIsNone(Q.next_llm_job(self.db, self.cfg))
        before = self.db.execute("SELECT text, chunk_spans FROM transcripts").fetchone()
        self.assertEqual(Q.wipe_boxes(self.db), 1)                                         # wipe ...
        self.assertEqual(self.db.execute("SELECT text, chunk_spans FROM transcripts").fetchone(), before)  # zero transcript loss
        self.assertEqual(Q.next_llm_job(self.db, self.cfg)[0], "box")                      # ... and it rebuilds
        Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post)
        self.assertEqual(json.loads(self.db.execute("SELECT topic_boxes FROM transcripts").fetchone()[0])["boxes"], doc["boxes"])

    def test_a_provider_limit_is_one_gate_and_leaves_the_row_pending(self):
        # OF-177: a 429 is the provider's condition, not the row's. Parking the row would
        # materialise one global limit as one park per item - 1,282 of them, audited.
        self.rechunk()
        post = lambda url, **k: Resp(429, text="quota exceeded SECRETKEY")
        self.cfg["retry_minutes"] = 7
        self.assertFalse(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post))
        st, after, err = self.db.execute("SELECT box_status, box_retry_after, box_error FROM transcripts").fetchone()
        self.assertIsNone(st)                                                              # not the row's fault: no per-row park
        self.assertIsNone(after)
        self.assertIn("429", err)                                                          # the reason is on the row
        gate = Q.provider_gate()
        self.assertTrue(gate["paused"]); self.assertEqual(gate["status"], 429)             # one limit, one fact
        self.assertEqual(Q.queue_status(self.db, self.cfg)["boxes"]["pending"], 1)
        log = Q.tail_errors(self.dir)
        self.assertEqual(log[0]["status"], 429); self.assertNotIn("SECRETKEY", json.dumps(log))

    def test_provider_retry_delay_sets_the_gate_deadline_not_a_row_park(self):
        self.rechunk()
        body = ('{"error": {"code": 429, "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", '
                '"retryDelay": "20h42m43.774127957s"}], "message": "quota exceeded"}}')
        self.cfg["retry_minutes"] = 7
        post = lambda url, **k: Resp(429, text=body)
        self.assertFalse(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post))
        gate = Q.provider_gate()
        self.assertTrue(gate["paused"])
        self.assertGreaterEqual(gate["seconds_remaining"], int(timedelta(hours=20).total_seconds()))
        self.assertIsNone(self.db.execute("SELECT box_retry_after FROM transcripts").fetchone()[0])
        self.assertEqual(Q.queue_status(self.db, self.cfg)["boxes"]["waiting"], 0)          # waiting is per-row, and this is not one

    def test_bad_json_and_short_videos(self):
        self.rechunk()
        self.assertFalse(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, lambda url, **k: gem("not json")))
        self.assertEqual(self.db.execute("SELECT box_status FROM transcripts").fetchone()[0], "failed")
        self.db.execute("UPDATE transcripts SET box_status=NULL, last_cue_end_ms=600000")   # 10 min < 15 min threshold
        self.assertIsNone(Q.next_llm_job(self.db, self.cfg))

    def test_chunks_changed_mid_pass_discards_boxes(self):
        n = len(self.rechunk())
        def post(url, **k):
            self.db.execute("UPDATE transcripts SET chunk_spans='[]'::JSON"); return self.box_reply(n)
        self.assertFalse(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post))
        self.assertIsNone(self.db.execute("SELECT topic_boxes FROM transcripts").fetchone()[0])

    def test_worker_prefers_llm_jobs_and_survives_unconfigured(self):
        class Cfg:
            def __init__(s, llm_cfg): s.c = llm_cfg
            def load_settings(s): return {"llm": s.c}
        w = Q.QueueWorker(self.db, lambda: Cfg({"enabled": False}), self.dir, lambda: self.eng)
        self.assertTrue(w.step())                                   # unconfigured: still backfills semantic chunks
        self.assertFalse(w.step())                                  # nothing else to do, no LLM calls
        self.assertEqual(Q.queue_status(self.db, self.cfg)["boxes"]["pending"], 1)

    def test_worker_db_work_still_waits_while_a_snapshot_holds_the_heavy_work_lock(self):
        class Cfg:
            def load_settings(s): return {"llm": {"enabled": False}}
        reached = threading.Event()
        w = Q.QueueWorker(self.db, lambda: Cfg(), self.dir, lambda: None)
        def stubbed_step():
            Q._HeavyDb(self.db).execute("SELECT 1").fetchone()
            reached.set()
            return False
        w.step = stubbed_step
        Q.HEAVY_WORK.acquire()
        try:
            w.start()
            self.assertFalse(reached.wait(0.3), "worker touched the archive while a snapshot held the lock")
        finally:
            Q.HEAVY_WORK.release()
        try:
            self.assertTrue(reached.wait(5), "worker never resumed after the snapshot released the lock")
        finally:
            w.stop(); w.join(5)

    def test_a_step_never_holds_the_heavy_work_lock_across_an_llm_call(self):
        """The defect this pins: one LLM call (timeout 180s) held the backup window shut."""
        class Cfg:
            def load_settings(s): return {"llm": {"enabled": True, "api_key": "K", "short_tweet_batch": 1}}
        self.db.execute("INSERT INTO tweets (tweet_id,clean_text,content_state,posted_at,thread_id) VALUES ('t1','buy my course','complete',?,NULL)", [NOW])
        inside, release = threading.Event(), threading.Event()
        real_call = llm.call_llm
        def blocking_call(*a, **k):
            inside.set()
            release.wait(5)
            return '{"results":[{"id":"t1","verdict":"ad","description":"Promo."}]}'
        llm.call_llm = blocking_call
        w = Q.QueueWorker(self.db, lambda: Cfg(), self.dir, lambda: self.eng)
        worker = threading.Thread(target=w.step)
        try:
            worker.start()
            self.assertTrue(inside.wait(5), "the worker never reached the LLM call")
            self.assertTrue(Q.HEAVY_WORK.acquire(timeout=1),
                            "the worker held the backup window shut while waiting on the network")
            Q.HEAVY_WORK.release()
        finally:
            release.set(); worker.join(10); llm.call_llm = real_call
        self.assertFalse(worker.is_alive())

def _short_post(verdicts):
    import json as j
    def post(url, headers, json, timeout):
        prompt = json["contents"][0]["parts"][0]["text"]
        ids = [j.loads(l)["id"] for l in prompt.split("POSTS (one JSON object per line):\n")[1].splitlines() if l.strip()]
        return gem(j.dumps({"results": [{"id": i, **verdicts[i]} for i in ids if i in verdicts]}))
    return post

def _detail_post(desc="Detailed description of tactics.", **facets):
    import json as j
    return lambda url, **k: gem(j.dumps({"description": desc, "topics": [], "problems": [], "solutions": [], "tools": [], "numbers": [], **facets}))

class AIDescriptionTests(Base):
    def park(self):  # take the fixture video out of the queue (box pass failed, retry far in the future)
        self.db.execute("UPDATE transcripts SET box_status='failed', box_retry_after=?", [NOW + timedelta(days=30)])

    def tweet(self, tid, text, thread=None):
        self.db.execute("INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,collected_at,thread_id,content_state) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?, 'complete')", [tid, f"https://x.com/a/status/{tid}", "au", "@a", "a", text, text, NOW, NOW, thread])

    def test_short_batch_rejects_ads_and_stories_keeps_the_rest_with_vectors(self):
        self.tweet("1", "We send it with MillionVerifier after pulling exhibitor lists"); self.tweet("2", "Buy my course now, 50% off!"); self.tweet("3", "lol my dog ate my laptop")
        self.tweet("4", "x" * 400)                                       # long: not part of the short batch
        self.rechunk()
        self.assertEqual(Q.next_llm_job(self.db, self.cfg)[0], "short")  # text first: 150 posts per request vs one video per request
        kind, rows = Q.next_llm_job(self.db, self.cfg)
        self.assertEqual(kind, "short"); self.assertEqual({r[0] for r in rows}, {"1", "2", "3"})
        post = _short_post({"1": {"verdict": "keep", "description": "Verifies scraped exhibitor-list contacts with MillionVerifier before sending", "tools": ["MillionVerifier"], "problems": ["bounce rate"]},
                            "2": {"verdict": "ad", "description": "Pure course promotion."}, "3": {"verdict": "story", "description": "Joke with no tactic."}})
        self.assertEqual(Q.process_short_batch(self.db, self.cfg, rows, self.dir, self.eng, post), 3)
        got = {r[0]: r for r in self.db.execute("SELECT tweet_id, ai_class, ai_summary, ai_embeddings IS NOT NULL, ai_status FROM tweets").fetchall()}
        self.assertEqual((got["1"][1], got["1"][3]), ("keep", True)); self.assertIn("MillionVerifier", got["1"][2])
        self.assertEqual((got["2"][1], got["2"][3]), ("ad", False)); self.assertEqual(got["3"][1], "story")
        spans = json.loads(self.db.execute("SELECT ai_spans FROM tweets WHERE tweet_id='1'").fetchone()[0])
        self.assertIn("Tool: MillionVerifier", [x["text"] for x in spans]); self.assertIn("Problem: bounce rate", [x["text"] for x in spans])
        self.assertEqual(Q.next_llm_job(self.db, self.cfg), ("long", [("tweet", "4")]))
        self.assertEqual(Q.queue_status(self.db, self.cfg)["rejected_posts"], {"ad": 1, "story": 1})

    def test_omitted_or_garbled_posts_are_retried_not_guessed(self):
        self.park()
        self.tweet("1", "first"); self.tweet("2", "second")
        post = _short_post({"1": {"verdict": "keep", "description": "ok"}, "2": {"verdict": "maybe", "description": "bad verdict"}})
        self.assertEqual(Q.process_short_batch(self.db, self.cfg, [("1", "first"), ("2", "second")], self.dir, None, post), 1)
        st = dict(self.db.execute("SELECT tweet_id, ai_status FROM tweets").fetchall())
        self.assertEqual(st, {"1": "done", "2": "failed"})

    def test_thread_members_are_described_via_the_thread_not_one_by_one(self):
        self.park()
        self.tweet("10", "start", "t1"); self.tweet("11", "second", "t1")
        mem = [{"tweet_id": "10", "text": "start"}, {"tweet_id": "11", "text": "second"}]
        self.db.execute("INSERT INTO threads (thread_id,root_tweet_id,members,coverage_state,updated_at) VALUES ('t1','10',?, 'complete', ?)", [json.dumps(mem), NOW])
        self.assertEqual(Q.next_llm_job(self.db, self.cfg), ("long", [("thread", "t1")]))
        self.assertTrue(Q.process_long(self.db, self.cfg, "thread", "t1", self.dir, self.eng, _detail_post("Walks through a 5-step outbound sequence.", solutions=["5-step sequence"])))
        self.assertIsNone(Q.next_llm_job(self.db, self.cfg))             # members are NOT queued individually
        self.assertIsNotNone(self.db.execute("SELECT ai_embeddings FROM threads").fetchone()[0])

    def test_article_and_long_tweet_get_detailed_description(self):
        self.park()
        self.db.execute("INSERT INTO articles (article_id,url,author_id,author_handle,author_name,title,raw_text,text,collected_at,content_state,chunk_spans) VALUES ('a1','u','x','@x','x','T','',?,?, 'complete','[]')", ["body " * 100, NOW])
        seen = []
        def post(url, **k): seen.append(k["json"]["contents"][0]["parts"][0]["text"]); return _detail_post("About inbox placement.", tools=["Instantly"])(url)
        self.assertTrue(Q.process_long(self.db, self.cfg, "article", "a1", self.dir, self.eng, post))
        self.assertIn("X article", seen[0]); self.assertIn("TITLE: T", seen[0])
        self.assertIn("Tool: Instantly", [x["text"] for x in json.loads(self.db.execute("SELECT ai_spans FROM articles").fetchone()[0])])

    def test_vectors_added_later_when_embedder_was_unavailable(self):
        self.park(); self.tweet("1", "some tactic text")
        post = _short_post({"1": {"verdict": "keep", "description": "A specific tactic.", "tools": ["Clay"]}})
        Q.process_short_batch(self.db, self.cfg, [("1", "some tactic text")], self.dir, None, post)
        self.assertIsNone(self.db.execute("SELECT ai_embeddings FROM tweets").fetchone()[0])
        job = Q.next_catchup(self.db, set()); self.assertEqual(job, ("tweets", "1"))
        self.assertTrue(Q.embed_catchup(self.db, self.eng, *job))
        self.assertIsNone(Q.next_catchup(self.db, set()))

    def test_box_descriptions_get_vectors_and_wipe_clears_them(self):
        n = len(self.rechunk())
        post = lambda url, **k: gem(json.dumps({"topics": [{"description": "Warmup and authentication", "chunk_ids": list(range(n))}]}))
        self.assertTrue(Q.process_box(self.db, self.cfg, ("v1", "en", False), self.dir, post, self.eng))
        self.assertIsNotNone(self.db.execute("SELECT ai_embeddings FROM transcripts").fetchone()[0])
        Q.wipe_boxes(self.db)
        self.assertIsNone(self.db.execute("SELECT ai_embeddings FROM transcripts").fetchone()[0])

    def test_short_batch_packs_to_the_character_budget(self):
        """One request carries as many posts as the window allows, not a fixed ten."""
        self.park()
        for i in range(5):
            self.tweet(str(i), "t" * 300)
        kind, rows = Q.next_llm_job(self.db, {**self.cfg, "short_tweet_batch": 100, "short_batch_chars": 1000})
        self.assertEqual(kind, "short")
        self.assertEqual(len(rows), 2, "each post costs 340 characters, so the 1000-character floor fits two")
        self.assertEqual(len(Q.next_llm_job(self.db, {**self.cfg, "short_tweet_batch": 100, "short_batch_chars": 400000})[1]), 5)

    def test_long_batch_packs_many_items_and_accounts_for_every_id(self):
        self.park()
        self.tweet("4", "x" * 400); self.tweet("5", "y" * 400)
        kind, keys = Q.next_llm_job(self.db, self.cfg)
        self.assertEqual(kind, "long")
        self.assertEqual(sorted(keys), [("tweet", "4"), ("tweet", "5")])

        def post(url, headers=None, json=None, timeout=None):
            import json as _j
            prompt = json["contents"][0]["parts"][0]["text"]
            items = [_j.loads(l) for l in prompt.split("ITEMS (one JSON object per line):\n")[1].splitlines() if l.strip()]
            return gem(_j.dumps({"results": [{"id": it["id"], "description": f"About {it['id']}", "tools": ["Instantly"]}
                                               for it in items]}))

        self.assertEqual(Q.process_long_batch(self.db, self.cfg, keys, self.dir, self.eng, post), 2)
        self.assertEqual(dict(self.db.execute("SELECT tweet_id, ai_status FROM tweets").fetchall()), {"4": "done", "5": "done"})
        spans = json.loads(self.db.execute("SELECT ai_spans FROM tweets WHERE tweet_id='4'").fetchone()[0])
        self.assertIn("Tool: Instantly", [x["text"] for x in spans])

    def test_long_batch_missing_id_is_retried_not_guessed(self):
        self.park()
        self.tweet("4", "x" * 400); self.tweet("5", "y" * 400)

        def post(url, headers=None, json=None, timeout=None):
            return gem('{"results": [{"id": "tweet:4", "description": "only this one"}]}')

        self.assertEqual(Q.process_long_batch(self.db, self.cfg, [("tweet", "4"), ("tweet", "5")], self.dir, None, post), 1)
        self.assertEqual(dict(self.db.execute("SELECT tweet_id, ai_status FROM tweets").fetchall()), {"4": "done", "5": "failed"})

class ParseTests(unittest.TestCase):
    def test_a_model_that_rejects_the_ceiling_steps_down_instead_of_failing_every_row(self):
        """A 400 on maxOutputTokens is content-shaped, so it would terminalise every row. Learn a smaller ceiling instead."""
        saved = llm._CEILING["value"]
        llm._CEILING["value"] = None
        try:
            seen = []

            def post(url, headers=None, json=None, timeout=None):
                ceiling = json["generationConfig"]["maxOutputTokens"]
                seen.append(ceiling)
                if ceiling > 16384:
                    return Resp(400, None, '{"error":{"message":"maxOutputTokens must be <= 16384"}}')
                return gem('{"results":[{"id":"1","verdict":"keep","description":"Authenticate SPF and DKIM before ramping"}]}')

            cfg = {**llm.DEFAULT_LLM_SETTINGS, "api_key": "K"}
            got = llm.parse_short_batch(llm.call_llm(cfg, "short_tweet", {"posts": "x"}, post=post), {"1"})
            self.assertEqual(seen, [65535, 32768, 16384], "the ladder stops at the first ceiling the model accepts")
            self.assertEqual(list(got), ["1"])
            self.assertEqual(llm._CEILING["value"], 16384, "the accepted ceiling is remembered for every later call")
        finally:
            llm._CEILING["value"] = saved

    def test_a_truncated_batch_keeps_the_objects_that_arrived(self):
        """A batch cut off by the output ceiling must not park every row in it."""
        full = json.dumps({"results": [
            {"id": "1", "verdict": "keep", "description": "Authenticate SPF, DKIM and DMARC before ramping volume"},
            {"id": "2", "verdict": "keep", "description": "Trade-show exhibitor lists make a warm cold-email list"}]})
        truncated = full[:full.index('{"id": "2"') + 30]  # cut mid second object, no closing brackets
        got = llm.parse_short_batch(truncated, {"1", "2"})
        self.assertEqual(list(got), ["1"], "the complete object survives; the cut one is retried on its own row")
        with self.assertRaises(llm.LLMError):
            llm._strip_json("not json at all")

    def test_batch_descriptions_are_keyed_by_the_id_we_sent(self):
        got = llm.parse_detailed_batch(json.dumps({"results": [
            {"id": "thread:t1", "description": "A sequence.", "solutions": ["5-step"]},
            {"id": "not-requested", "description": "ignored"}]}), ["thread:t1"])
        self.assertEqual(list(got), ["thread:t1"])
        self.assertEqual(got["thread:t1"]["facets"]["solutions"], ["5-step"])
        with self.assertRaises(llm.LLMError):
            llm.parse_detailed_batch(json.dumps({"results": [{"id": "other", "description": "x"}]}), ["thread:t1"])

    def test_every_call_raises_the_output_ceiling(self):
        """The 8k default would truncate a batch mid-array and lose every item in it."""
        seen = {}

        def post(url, headers=None, json=None, timeout=None):
            seen["body"] = json
            return gem('{"results":[]}')

        cfg = {"enabled": True, "api_key": "k", "model": "m",
               "layers": {"detailed_batch": {"prompt": "P {items}", "request_json": '{"contents":[{"parts":[{"text":"{prompt}"}]}]}'}}}
        llm.call_llm(cfg, "detailed_batch", {"items": "x"}, post=post)
        self.assertEqual(seen["body"]["generationConfig"]["maxOutputTokens"], 65535)
    def test_a_box_description_is_never_cut_mid_word(self):
        """A hard 300-char cut left 5 of 14 measured boxes ending mid-word ("...and the")."""
        long_topic = ("Antiviral fungal mechanisms including Bioshield's 2,265 assays, an Agarikon extract that healed "
                      "COVID-plaqued cells, more than 500 PBMC genes, UCSD and UCLA Agarikon plus rice-fermented "
                      "Turkey Tail trials, tripling of six-month COVID antibodies, a 5.1 day cut in symptom duration, "
                      "marine fungi from a mile and a half deep, gene expression ten to a hundred times higher than "
                      "fruiting bodies, and an unfinished thought that ran straight past the limit without stopping")
        self.assertGreater(len(long_topic), llm.BOX_DESC_MAX, "the fixture must actually exceed the cap")
        boxes = llm.parse_topics(json.dumps({"topics": [{"description": long_topic, "chunk_ids": [0]}]}), 1)
        desc = boxes[0]["description"]
        self.assertLessEqual(len(desc), llm.BOX_DESC_MAX)
        self.assertFalse(desc.endswith(("the", "and", "regu")), desc)
        self.assertTrue(desc.endswith("..."), "a cut is marked as a cut, not left looking finished")

        # A sentence end inside the window wins over a word cut.
        sentence = ("Fungal evolutionary split from animals, mycelial architecture and bacterial density. " * 8)
        got = llm.parse_topics(json.dumps({"topics": [{"description": sentence, "chunk_ids": [0]}]}), 1)[0]["description"]
        self.assertTrue(got.endswith("."), got)
        self.assertLessEqual(len(got), llm.BOX_DESC_MAX)

        # Under the limit, nothing changes at all.
        short = "Paul Stamets on Agarikon's antiviral assays."
        self.assertEqual(llm.parse_topics(json.dumps({"topics": [{"description": short, "chunk_ids": [0]}]}), 1)[0]["description"], short)

        # A whole-word description that never got its full stop is closed off
        # rather than left reading as an unfinished fragment.
        fragment = "Hermeticism, Jung's alchemy, the KYBALION and three initiatory orders"
        got = llm.parse_topics(json.dumps({"topics": [{"description": fragment, "chunk_ids": [0]}]}), 1)[0]["description"]
        self.assertEqual(got, fragment + ".")
        # ... but a closing quote or bracket already carrying punctuation is left alone.
        quoted = 'He said "the door is the path."'
        self.assertEqual(llm.parse_topics(json.dumps({"topics": [{"description": quoted, "chunk_ids": [0]}]}), 1)[0]["description"], quoted)

    def test_strict_parsing(self):
        with self.assertRaises(llm.LLMError): llm.parse_short_batch("nope", {"1"})
        with self.assertRaises(llm.LLMError): llm.parse_short_batch(json.dumps({"results": [{"id": "9", "verdict": "keep", "description": "x"}]}), {"1"})
        with self.assertRaises(llm.LLMError): llm.parse_detailed(json.dumps({"description": ""}))
        r = llm.parse_short_batch("```json\n" + json.dumps({"results": [{"id": "1", "verdict": "KEEP", "description": "d", "tools": ["A", "", "B"]}]}) + "\n```", {"1"})
        self.assertEqual(r["1"]["facets"]["tools"], ["A", "B"])

class ClientTests(unittest.TestCase):
    def test_custom_request_and_response_path(self):
        cfg = {**llm.DEFAULT_LLM_SETTINGS, "api_key": "K", "model": "m", "endpoint": "https://x/{model}?k={api_key}",
               "response_text_path": "out.0.t", "layers": {"detailed_description": {"prompt": "P {title}", "request_json": '{"in": "{prompt}"}'}}}
        got = {}
        def post(url, headers, json, timeout): got.update(url=url, body=json); return Resp(200, {"out": [{"t": "ok"}]})
        self.assertEqual(llm.call_llm(cfg, "detailed_description", {"title": "hi"}, post=post), "ok")
        self.assertEqual(got["url"], "https://x/m?k=K")
        self.assertEqual(got["body"]["in"], "P hi", "the stored request body is preserved")
        self.assertEqual(got["body"]["generationConfig"]["maxOutputTokens"], 65535, "and the output ceiling is raised")
        with self.assertRaises(llm.LLMError): llm.call_llm({**cfg, "response_text_path": "nope.1"}, "detailed_description", {}, post=post)

    def test_connection_test_layer_sends_a_real_request_body(self):
        # The Settings "Test connection" button must use a layer that exists; a
        # missing layer used to send {} and Gemini answered 400 "contents is not
        # specified", so a valid key could never be proven from the UI.
        cfg = {**llm.DEFAULT_LLM_SETTINGS, "api_key": "K", "model": "m"}
        got = {}
        def post(url, headers, json, timeout):
            got.update(url=url, body=json)
            return Resp(200, {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]})
        self.assertEqual(llm.call_llm(cfg, "test", {}, prompt_override="Reply with the single word OK.", post=post), "OK")
        self.assertEqual(got["body"]["contents"][0]["parts"][0]["text"], "Reply with the single word OK.")
        self.assertTrue(got["url"].endswith("/models/m:generateContent"))

if __name__ == "__main__":
    unittest.main()
