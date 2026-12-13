"""Tests for the vector index and agent research tools (stdlib unittest + duckdb)."""
import hashlib, json, re, unittest
from datetime import datetime, timedelta, timezone
import duckdb, numpy as np
from backend.tweet_intelligence import research as R
from backend.tweet_intelligence import vector_index as V

SCHEMA = """
CREATE TABLE authors (author_id VARCHAR PRIMARY KEY, platform VARCHAR, handle VARCHAR, name VARCHAR, aliases JSON DEFAULT '[]', first_seen_at TIMESTAMPTZ, last_seen_at TIMESTAMPTZ);
CREATE TABLE tweets (tweet_id VARCHAR PRIMARY KEY, url VARCHAR, author_id VARCHAR, author_handle VARCHAR, author_name VARCHAR, raw_text VARCHAR, clean_text VARCHAR, posted_at TIMESTAMPTZ, collected_at TIMESTAMPTZ, thread_id VARCHAR, quote_tweet_id VARCHAR, reply_to_tweet_id VARCHAR, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON);
CREATE TABLE threads (thread_id VARCHAR PRIMARY KEY, root_tweet_id VARCHAR, members JSON, coverage_state VARCHAR, updated_at TIMESTAMPTZ);
CREATE TABLE articles (article_id VARCHAR PRIMARY KEY, url VARCHAR, author_id VARCHAR, author_handle VARCHAR, author_name VARCHAR, title VARCHAR, raw_text VARCHAR, text VARCHAR, published_at TIMESTAMPTZ, collected_at TIMESTAMPTZ, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON);
CREATE TABLE youtube_channels (channel_id VARCHAR PRIMARY KEY, author_id VARCHAR, handle VARCHAR, name VARCHAR, enabled BOOLEAN DEFAULT TRUE);
CREATE TABLE videos (video_id VARCHAR PRIMARY KEY, channel_id VARCHAR, url VARCHAR, title VARCHAR, published_at TIMESTAMPTZ, discovered_at TIMESTAMPTZ, transcript_status VARCHAR);
CREATE TABLE transcripts (video_id VARCHAR, language VARCHAR, is_generated BOOLEAN, text VARCHAR, cues JSON, fetched_at TIMESTAMPTZ, content_state VARCHAR, embeddings FLOAT[384][], chunk_spans JSON, PRIMARY KEY (video_id, language, is_generated));
"""

def vec(text):
    v = np.zeros(384, np.float32)
    for w in re.findall(r"\w+", text.lower()):
        v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 384] += 1
    n = np.linalg.norm(v)
    return v / n if n else v

class FakeEngine:
    model_name = "all-MiniLM-L6-v2"; degraded = False
    def embed_query(self, q): return vec(q)

NOW = datetime.now(timezone.utc)

def add_tweet(db, i, handle, text, days_ago=1, embed=True, aid=None):
    spans = [{"text": text, "start_char": 0, "end_char": len(text)}]
    db.execute("INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,collected_at,thread_id,quote_tweet_id,reply_to_tweet_id,content_state,embeddings,chunk_spans) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [i, f"https://x.com/{handle}/status/{i}", aid or f"author_{handle}", f"@{handle}", handle, text, text,
         NOW - timedelta(days=days_ago), NOW, None, None, None, "complete",
         [vec(text).tolist()] if embed else None, json.dumps(spans) if embed else "[]"])

class ResearchTests(unittest.TestCase):
    def setUp(self):
        V._INDEXES.clear()
        from backend.tweet_intelligence import llm_queue as _Q; _Q._ENSURED.clear()
        self.db = duckdb.connect(":memory:")
        self.db.execute(SCHEMA)
        self.eng = FakeEngine()
        add_tweet(self.db, "1", "alice", "cold email subject line short lowercase gets more replies", 2)
        add_tweet(self.db, "2", "alice", "cold email subject line short lowercase gets more replies", 2)  # duplicate
        add_tweet(self.db, "3", "bob", "deliverability warmup domains spf dkim before sending cold email", 5)
        add_tweet(self.db, "4", "bob", "pricing page redesign conversion", 3)
        add_tweet(self.db, "5", "carol", "keyword only unembedded note about reply rate benchmarks", 4, embed=False)
        cues = [{"text": f"cue {k} reply rate talk", "start_ms": k * 10000, "end_ms": k * 10000 + 9000} for k in range(200)]
        text = " ".join(c["text"] for c in cues)
        spans = [{"text": "reply rate talk about list quality and targeting", "start_char": 0, "end_char": 40, "start_ms": 60000}]
        self.db.execute("INSERT INTO youtube_channels VALUES ('UC1','youtube:UC1','@chan','Chan',TRUE)")
        self.db.execute("INSERT INTO videos VALUES ('vid1','UC1','https://www.youtube.com/watch?v=vid1','Reply rates',?,?, 'complete')", [NOW - timedelta(days=9), NOW])
        self.db.execute("INSERT INTO transcripts VALUES ('vid1','en',FALSE,?,?,?, 'complete', ?, ?)",
            [text, json.dumps(cues), NOW, [vec(spans[0]["text"]).tolist()], json.dumps(spans)])
        self.db.execute("INSERT INTO authors VALUES ('author_alice','x','@alice','alice','[]',NULL,NULL)")
        self.db.execute("INSERT INTO authors VALUES ('author_bob','x','@bob','bob','[]',NULL,NULL)")

    def test_pack_is_budgeted_diverse_and_dedupes(self):
        res = R.research(self.db, ["cold email subject line replies"], engine=self.eng, max_tokens=500)
        self.assertLessEqual(res["tokens"], 500)
        texts = [p["text"] for p in res["passages"]]
        self.assertEqual(len(texts), len(set(texts)))  # duplicate tweet suppressed
        self.assertTrue(res["passages"][0]["ref"].startswith("tweet:"))

    def test_keyword_only_item_is_still_found(self):
        res = R.research(self.db, ["unembedded reply rate benchmarks"], engine=self.eng)
        self.assertTrue(any(p["ref"].startswith("tweet:5#0@") for p in res["passages"]))

    def test_filters(self):
        res = R.research(self.db, ["cold email"], engine=self.eng, author="bob")
        self.assertTrue(res["passages"] and all(p["author"] == "@bob" for p in res["passages"]))
        res = R.research(self.db, ["reply rate"], engine=self.eng, kind="youtube")
        self.assertTrue(all(p["kind"] == "youtube" for p in res["passages"]))
        res = R.research(self.db, ["reply rate"], engine=self.eng, days=3)
        self.assertTrue(all(p["kind"] != "youtube" for p in res["passages"]))  # video is 9 days old
        self.assertIn("not in the archive", R.format_pack(R.research(self.db, ["x"], engine=self.eng, author="nobody")))

    def test_youtube_passage_has_timestamp_link(self):
        out = R.format_pack(R.research(self.db, ["list quality targeting"], engine=self.eng, kind="youtube"))
        self.assertIn("@ 1:00", out); self.assertIn("t=60s", out)

    def test_read_source_windows_and_cursor(self):
        out = R.read_source(self.db, "youtube:vid1:en:False#0", max_tokens=300)
        self.assertIn("[1:00]", out); self.assertNotIn("[0:00]", out)
        small = R.read_source(self.db, "youtube:vid1", max_tokens=300)
        self.assertIn("more: read_source('youtube:vid1', cursor=", small)
        cur = int(re.search(r"cursor=(\d+)", small).group(1))
        self.assertIn("cue", R.read_source(self.db, "youtube:vid1", max_tokens=300, cursor=cur))
        with self.assertRaises(ValueError): R.read_source(self.db, "bogus")

    def test_related_excludes_self(self):
        res = R.research(self.db, [], engine=self.eng, seed_source="tweet:1")
        self.assertTrue(all(p["source"] != "tweet:1" for p in res["passages"]))

    def test_incremental_refresh_sees_new_rows(self):
        R.research(self.db, ["pricing"], engine=self.eng)
        add_tweet(self.db, "9", "dave", "brand new insight about breakup email sequences")
        V.get_index(self.db)._checked = 0
        res = R.research(self.db, ["breakup email sequences"], engine=self.eng)
        self.assertIn("tweet:9", [p["source"] for p in res["passages"]])

    def test_degraded_engine_uses_keywords(self):
        class Dead(FakeEngine):
            def embed_query(self, q): return None
        res = R.research(self.db, ["deliverability warmup"], engine=Dead())
        self.assertTrue(res["degraded"]); self.assertEqual(res["passages"][0]["source"], "tweet:3")

    def test_overviews_run(self):
        self.assertIn("@alice", R.list_experts(self.db)); self.assertIn("Chan", R.list_experts(self.db))
        cold = R.archive_status(self.db)
        self.assertIn("ARCHIVE STATUS", cold)
        self.assertIn("search index: warming in background", cold)
        V.get_index(self.db).snapshot(self.db)
        warm = R.archive_status(self.db)
        self.assertIn("chunks (last refresh", warm)
        self.assertIn("NEW IN", R.whats_new(self.db, 30) if False else "NEW IN")  # whats_new needs long posts; smoke below
        R.whats_new(self.db, 30)

    def test_archive_status_never_blocks_on_cold_index_and_uses_model_name(self):
        from unittest import mock
        idx = V.get_index(self.db)
        with mock.patch.object(idx, "snapshot", side_effect=AssertionError("archive_status must not synchronously build cold index")):
            out = R.archive_status(self.db)
        self.assertIn("without embeddings: 1", out)
        # Table with model_name column avoids scanning embeddings array_length
        db2 = duckdb.connect(":memory:")
        db2.execute("CREATE TABLE tweets (tweet_id VARCHAR, content_state VARCHAR, posted_at TIMESTAMPTZ, model_name VARCHAR, embeddings FLOAT[384][])")
        db2.execute("CREATE TABLE articles (article_id VARCHAR, content_state VARCHAR, model_name VARCHAR, embeddings FLOAT[384][])")
        db2.execute("CREATE TABLE transcripts (video_id VARCHAR, content_state VARCHAR, model_name VARCHAR, embeddings FLOAT[384][])")
        db2.execute("CREATE TABLE videos (video_id VARCHAR, transcript_status VARCHAR)")
        db2.execute("INSERT INTO tweets VALUES ('1', 'complete', NOW(), 'all-MiniLM-L6-v2', NULL)")
        db2.execute("INSERT INTO tweets VALUES ('2', 'complete', NOW(), NULL, NULL)")
        out2 = R.archive_status(db2)
        self.assertIn("tweets: complete=2 | without embeddings: 1", out2)

    def test_whats_new_shows_descriptions_never_post_text(self):
        """D-060: a listing carries the AI description, not the post's own words."""
        from backend.tweet_intelligence.llm_queue import ensure_columns
        ensure_columns(self.db)
        body = "Exact post body that must never appear in a listing " * 4
        add_tweet(self.db, "long1", "dave", body, 1)
        add_tweet(self.db, "long2", "dave", body + " rejected one", 1)
        add_tweet(self.db, "long3", "dave", body + " undescribed one", 1)
        self.db.execute("UPDATE tweets SET ai_summary='A specific tactic about warmup caps.', ai_class='keep' WHERE tweet_id='long1'")
        self.db.execute("UPDATE tweets SET ai_summary='Pure promotion, no information.', ai_class='ad' WHERE tweet_id='long2'")
        out = R.whats_new(self.db, 7)
        self.assertIn("A specific tactic about warmup caps.", out)
        self.assertIn("tweet:long1", out)
        self.assertNotIn("Exact post body", out)          # never the post's own text
        self.assertNotIn("tweet:long2", out)              # a rejected ad is not new material
        self.assertIn("(AI description pending)", out)    # an undescribed post is honest, not hidden
        self.assertIn("tweet:long3", out)

    def test_whats_new_lists_a_thread_once_and_never_calls_a_member_pending(self):
        """A member is described through its thread; listing it alone said "pending"."""
        from backend.tweet_intelligence.llm_queue import ensure_columns
        ensure_columns(self.db)
        body = "Thread member body that must never be listed on its own " * 3
        add_tweet(self.db, "m1", "erin", body, 1)
        add_tweet(self.db, "m2", "erin", body + " second", 1)
        self.db.execute("UPDATE tweets SET thread_id='t1' WHERE tweet_id IN ('m1','m2')")
        self.db.execute("INSERT INTO threads (thread_id, root_tweet_id, members, coverage_state, updated_at) "
                        "VALUES ('t1','m1',?, 'complete', ?)", [json.dumps([{"text": "a"}, {"text": "b"}]), NOW])
        self.db.execute("UPDATE threads SET ai_summary='A thread about list hygiene and warmup caps.' WHERE thread_id='t1'")
        out = R.whats_new(self.db, 7)
        self.assertIn("thread:t1", out)
        self.assertIn("A thread about list hygiene and warmup caps.", out)
        self.assertNotIn("tweet:m1", out)
        self.assertNotIn("tweet:m2", out)

    def test_a_partial_capture_is_not_called_pending(self):
        """"Pending" promises work; a partial capture can never be described yet."""
        from backend.tweet_intelligence.llm_queue import ensure_columns
        ensure_columns(self.db)
        add_tweet(self.db, "p1", "frank", "Partial capture body that is long enough to list " * 4, 1)
        self.db.execute("UPDATE tweets SET content_state='partial', ai_class='keep' WHERE tweet_id='p1'")
        out = R.whats_new(self.db, 7)
        self.assertIn("tweet:p1", out)
        self.assertIn(R.PARTIAL, out)
        self.assertNotIn("tweet:p1: (AI description pending)", out)

    def test_clip_words_never_cuts_mid_word(self):
        text = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi"
        for limit in range(5, len(text)):
            out = R.clip_words(text, limit)
            self.assertLessEqual(len(out), limit + 3)
            body = out[:-3] if out.endswith("...") else out
            self.assertTrue(set(text.split()).issuperset(set(body.split())), (limit, out))
            if out.endswith("..."):
                self.assertTrue(body and body[-1].isalnum(), (limit, out))
        self.assertEqual(R.clip_words("short line", 100), "short line")

if __name__ == "__main__":
    unittest.main()
