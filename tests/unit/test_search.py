"""Unit tests for Hybrid Semantic + Keyword Retrieval (Packet 8).

Verifies Acceptance Gate 4:
- EmbeddingEngine chunking (224 word pieces, 32 overlap) and normalized 384-dim embeddings.
- Author fuzzy match (exact vs fuzzy difflib >= 0.85 vs ambiguous candidates).
- Paraphrase ranking outranking unrelated content.
- Exact keyword fallback finding matches semantic misses.
- 0.7 / 0.3 rank fusion and 90-day exponential recency decay.
- historical=True exemption from recency decay.
- Degraded keyword-only mode when model is disabled/unavailable.
- Query and date parameter boundary validations.
"""

from datetime import datetime, timedelta, timezone
import json
import math
import unittest

import numpy as np

from fastapi.testclient import TestClient

from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.search import (
    EmbeddingEngine,
    _branch_ranks,
    resolve_author_filter,
    search_content,
    set_default_engine,
)


class TestSearchRetrieval(unittest.TestCase):
    """Test suite for search, ranking, and author resolution."""

    @classmethod
    def setUpClass(cls):
        # Initialize singleton engine once for test suite
        cls.engine = EmbeddingEngine()

    def setUp(self):
        self.db = DatabaseOwner(":memory:")
        self.db.init_schema()

    def tearDown(self):
        self.db.close()

    # -----------------------------------------------------------------
    # 1. EmbeddingEngine & Chunking Tests
    # -----------------------------------------------------------------

    def test_embedding_engine_chunking_and_normalization(self):
        """Test that chunks are produced with character spans and embeddings are 384-dim unit vectors."""
        text = "Deep learning and transformer architectures have revolutionized artificial intelligence and natural language understanding across many domains."
        chunks = self.engine.chunk_text(text, max_tokens=20, overlap=5)
        self.assertGreater(len(chunks), 0)
        self.assertIn("start_char", chunks[0])
        self.assertIn("end_char", chunks[0])
        self.assertIn("text", chunks[0])

        embs = self.engine.embed_chunks(chunks)
        self.assertEqual(len(embs), len(chunks))
        for emb in embs:
            self.assertEqual(len(emb), 384)
            norm = sum(x * x for x in emb)
            self.assertAlmostEqual(norm, 1.0, places=4)

    def test_chunking_with_transcript_cues(self):
        """Test that chunking retains cue timings (start_ms and end_ms)."""
        cues = [
            {"start": 0.0, "duration": 5.0, "text": "Welcome to the system.", "start_ms": 0, "end_ms": 5000},
            {"start": 5.0, "duration": 6.0, "text": "Today we discuss autonomous agents.", "start_ms": 5000, "end_ms": 11000},
        ]
        full_text = "Welcome to the system. Today we discuss autonomous agents."
        chunks = self.engine.chunk_text(full_text, cues=cues, max_tokens=224, overlap=32)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]["start_ms"], 0)
        self.assertEqual(chunks[0]["end_ms"], 11000)

    # -----------------------------------------------------------------
    # 2. Author Fuzzy Match & Ambiguity Tests
    # -----------------------------------------------------------------

    def test_resolve_author_filter_exact_match(self):
        """Test exact match on handle, name, and aliases."""
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_sama", "x", "sama", "Sam Altman", json.dumps(["@sam_altman", "samaltman"]), now, now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_karpathy", "x", "karpathy", "Andrej Karpathy", "[]", now, now],
        )

        # Exact handle
        res = resolve_author_filter(self.db, "@sama")
        self.assertFalse(res["ambiguous"])
        self.assertEqual(res["author_id"], "auth_sama")

        # Exact name
        res = resolve_author_filter(self.db, "Sam Altman")
        self.assertFalse(res["ambiguous"])
        self.assertEqual(res["author_id"], "auth_sama")

        # Exact alias
        res = resolve_author_filter(self.db, "samaltman")
        self.assertFalse(res["ambiguous"])
        self.assertEqual(res["author_id"], "auth_sama")

    def test_resolve_author_filter_fuzzy_match(self):
        """Test difflib SequenceMatcher >= 0.85 on input >= 4 chars."""
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_karpathy", "x", "karpathy", "Andrej Karpathy", "[]", now, now],
        )

        # Typo: karparthy (ratio > 0.9)
        res = resolve_author_filter(self.db, "karparthy")
        self.assertFalse(res["ambiguous"])
        self.assertEqual(res["author_id"], "auth_karpathy")

        # Input < 4 characters without exact match should not fuzzy match
        res_short = resolve_author_filter(self.db, "karp")
        self.assertFalse(res_short["ambiguous"])
        self.assertIsNone(res_short["author_id"])

    def test_resolve_author_filter_ambiguous_candidates(self):
        """Test that multiple fuzzy matches return ambiguous candidates."""
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_1", "x", "karpathy", "Andrej Karpathy", "[]", now, now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_2", "x", "karparthy_ai", "Karpathy AI", "[]", now, now],
        )

        # 'karparthy' matches both karpathy (0.94) and karparthy_ai (0.88)
        res = resolve_author_filter(self.db, "karparthy")
        self.assertTrue(res["ambiguous"])
        self.assertEqual(res.get("error"), "AMBIGUOUS_AUTHOR")
        self.assertIn("karpathy", res["candidates"])
        self.assertIn("karparthy_ai", res["candidates"])

    def test_resolve_author_filter_exact_duplicate_handle_collapses(self):
        """Multiple rows sharing one handle are the same person - exact input must resolve."""
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_dup_a", "x", "coldemailchris", "Chris", "[]", now, now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["auth_dup_b", "x", "coldemailchris", "Chris", "[]", now, now],
        )

        res = resolve_author_filter(self.db, "@coldemailchris")
        self.assertFalse(res["ambiguous"])
        self.assertIn(res["author_id"], {"auth_dup_a", "auth_dup_b"})

    # -----------------------------------------------------------------
    # 3. Paraphrase Ranking vs Unrelated Content
    # -----------------------------------------------------------------

    def test_paraphrase_ranking_outranks_unrelated_content(self):
        """Test that semantic retrieval correctly scores conceptually matching paraphrase higher."""
        now = datetime.now(timezone.utc)

        # Text 1: semantic paraphrase of computer-use agents without using exact query keywords
        p1 = "We created autonomous intelligence that navigates desktop screens and clicks buttons to complete office tasks."
        chunks1 = self.engine.chunk_text(p1)
        embs1 = self.engine.embed_chunks(chunks1)

        # Text 2: shares no conceptual relationship
        p2 = "Delicious italian pasta recipes including creamy garlic parmesan sauce and fresh basil leaves."
        chunks2 = self.engine.chunk_text(p2)
        embs2 = self.engine.embed_chunks(chunks2)

        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t1", "https://x.com/1", p1, p1, now, now, "complete", embs1, json.dumps(chunks1)],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t2", "https://x.com/2", p2, p2, now, now, "complete", embs2, json.dumps(chunks2)],
        )

        query = "software bots operating computer desktop via visual interface"
        res = search_content(self.db, query, kind="tweet", engine=self.engine)

        self.assertGreater(res["total"], 0)
        top_item = res["items"][0]
        self.assertEqual(top_item["id"], "t1")
        self.assertGreater(top_item["rank_components"]["final_score"], 0.5)

    # -----------------------------------------------------------------
    # 4. Per-kind branch floor (a video-heavy branch must not hide every post)
    # -----------------------------------------------------------------

    def test_branch_ranks_keeps_every_kind_visible(self):
        """Long transcripts must not consume every branch slot before fusion.

        Regression: a deliverability question returned 20 videos and zero posts
        against 1,293 stored tweets, because the top 100 sources by score were
        all videos and no post ever reached the fusion step.
        """
        candidates, keys = {}, []
        for i in range(200):
            candidates[f"y{i}"] = {"kind": "youtube", "canonical_id": f"v{i}"}
            keys.append(f"y{i}")
        for i in range(10):
            candidates[f"t{i}"] = {"kind": "tweet", "canonical_id": f"t{i}"}
            keys.append(f"t{i}")

        ranks = _branch_ranks(keys, candidates)

        self.assertIn("t0", ranks, "a tweet got no rank at all: fusion can never surface it")
        self.assertEqual(len(ranks), 100)
        self.assertEqual(max(ranks.values()), 100)
        self.assertLessEqual(min(ranks[f"t{i}"] for i in range(10)), 20)

    def test_branch_ranks_collapses_alternate_caption_tracks(self):
        """Two caption tracks for one video share a single slot."""
        candidates = {
            "v1:en:true": {"kind": "youtube", "canonical_id": "v1"},
            "v1:en:false": {"kind": "youtube", "canonical_id": "v1"},
            "t1": {"kind": "tweet", "canonical_id": "t1"},
        }
        ranks = _branch_ranks(list(candidates), candidates)

        self.assertEqual(ranks["v1:en:true"], ranks["v1:en:false"])
        self.assertIn("t1", ranks)

    # -----------------------------------------------------------------
    # 5. Exact Keyword Fallback
    # -----------------------------------------------------------------
    def test_exact_keyword_fallback_finds_rare_identifier(self):
        """Test that exact keyword fallback matches a rare code/identifier even if semantic similarity is low."""
        now = datetime.now(timezone.utc)
        unique_token = "ZX9_QUANTO_2026"

        p1 = f"Security advisory issued regarding patch {unique_token} for internal server configurations."
        chunks1 = self.engine.chunk_text(p1)
        embs1 = self.engine.embed_chunks(chunks1)

        p2 = "General cybersecurity best practices for cloud infrastructure and authentication."
        chunks2 = self.engine.chunk_text(p2)
        embs2 = self.engine.embed_chunks(chunks2)

        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_sec", "https://x.com/sec", p1, p1, now, now, "complete", embs1, json.dumps(chunks1)],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_gen", "https://x.com/gen", p2, p2, now, now, "complete", embs2, json.dumps(chunks2)],
        )

        res = search_content(self.db, unique_token, kind="tweet", engine=self.engine)
        self.assertGreater(res["total"], 0)
        self.assertEqual(res["items"][0]["id"], "t_sec")
        self.assertEqual(res["items"][0]["rank_components"]["keyword_rank"], 1)

    def test_a_long_query_still_counts_every_word(self):
        """One scan per source, not one per word: the counts must not change.

        A 20-word query over every transcript took 28.4 s live because each word
        re-scanned the whole corpus. The counts are now collected in one pass, so a
        document that carries more of the query's words must still rank first.
        """
        now = datetime.now(timezone.utc)
        words = ("cold email campaign replies staffing agencies ohio follow ups "
                 "decision makers offer list apollo contacts weeks sequenced inbox").split()
        strong = " ".join(words) + " and nothing else"
        weak = " ".join(words[:3]) + " only"

        for key, body in (("t_many", strong), ("t_few", weak)):
            chunks = self.engine.chunk_text(body)
            self.db.execute(
                "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
                [key, f"https://x.com/{key}", body, body, now, now, "complete",
                 self.engine.embed_chunks(chunks), json.dumps(chunks)],
            )

        res = search_content(self.db, " ".join(words), kind="tweet", engine=self.engine)
        self.assertEqual(res["items"][0]["id"], "t_many")
        self.assertEqual(res["items"][0]["rank_components"]["keyword_rank"], 1)

    # -----------------------------------------------------------------
    # 5. Rank Fusion (0.7 / 0.3) and Recency Weighting
    # -----------------------------------------------------------------

    def test_rank_fusion_and_90_day_recency_decay(self):
        """Test 0.7/0.3 reciprocal rank fusion and exact 90-day exponential recency decay."""
        now = datetime.now(timezone.utc)
        date_recent = now - timedelta(hours=1)
        date_90d = now - timedelta(days=90)
        date_180d = now - timedelta(days=180)

        content = "Agent architecture for structured information extraction and tool invocation."
        chunks = self.engine.chunk_text(content)
        embs = self.engine.embed_chunks(chunks)

        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_recent", "https://x.com/recent", content, content, now, date_recent, "complete", embs, json.dumps(chunks)],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_90d", "https://x.com/90d", content, content, now, date_90d, "complete", embs, json.dumps(chunks)],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_180d", "https://x.com/180d", content, content, now, date_180d, "complete", embs, json.dumps(chunks)],
        )

        res = search_content(self.db, "Agent architecture structured information", kind="tweet", engine=self.engine)
        items = res["items"]
        self.assertEqual(len(items), 3)

        # All 3 have identical content, so identical fusion score
        # Recent must outrank 90d, and 90d must outrank 180d
        self.assertEqual(items[0]["id"], "t_recent")
        self.assertEqual(items[1]["id"], "t_90d")
        self.assertEqual(items[2]["id"], "t_180d")

        # Check recency math
        rec_recent = items[0]["rank_components"]["recency_decay"]
        rec_90d = items[1]["rank_components"]["recency_decay"]
        rec_180d = items[2]["rank_components"]["recency_decay"]

        self.assertAlmostEqual(rec_recent, 1.0, delta=0.05)
        self.assertAlmostEqual(rec_90d, 0.5, delta=0.05)
        self.assertAlmostEqual(rec_180d, 0.25, delta=0.05)

    def test_historical_flag_exempts_from_recency_decay(self):
        """Test that historical=True disables recency decay so older and newer items with equal fusion tie."""
        now = datetime.now(timezone.utc)
        date_recent = now - timedelta(hours=1)
        date_old = now - timedelta(days=200)

        content = "Distributed database consensus protocols Paxos and Raft."
        chunks = self.engine.chunk_text(content)
        embs = self.engine.embed_chunks(chunks)

        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_old", "https://x.com/old", content, content, now, date_old, "complete", embs, json.dumps(chunks)],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_new", "https://x.com/new", content, content, now, date_recent, "complete", embs, json.dumps(chunks)],
        )

        res = search_content(
            self.db,
            "Paxos and Raft consensus",
            kind="tweet",
            historical=True,
            engine=self.engine,
        )
        items = res["items"]
        self.assertEqual(len(items), 2)
        # Recency decay should be None
        self.assertIsNone(items[0]["rank_components"]["recency_decay"])
        self.assertIsNone(items[1]["rank_components"]["recency_decay"])
        self.assertEqual(
            items[0]["rank_components"]["final_score"],
            items[0]["rank_components"]["normalized_fusion"],
        )

    # -----------------------------------------------------------------
    # 6. Degraded Keyword-Only Search
    # -----------------------------------------------------------------

    def test_degraded_keyword_only_search_when_model_missing(self):
        """Test that degraded mode labels output degraded=True and executes keyword scan."""
        degraded_engine = EmbeddingEngine(lazy=True)
        degraded_engine.degraded = True

        now = datetime.now(timezone.utc)
        p = "Building reliable LLM applications with prompt engineering and caching."
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_deg", "https://x.com/deg", p, p, now, now, "complete", None, "[]"],
        )

        res = search_content(self.db, "prompt engineering caching", kind="tweet", engine=degraded_engine)
        self.assertTrue(res["degraded"])
        self.assertEqual(res["total"], 1)
        self.assertEqual(res["items"][0]["id"], "t_deg")
        self.assertEqual(res["items"][0]["rank_components"]["keyword_rank"], 1)
        self.assertIsNone(res["items"][0]["rank_components"]["semantic_rank"])

    # -----------------------------------------------------------------
    # 7. Query Validation & Acceptance Gate 4 Verification
    # -----------------------------------------------------------------

    def test_runtime_content_encode_failure_retains_spans_then_recovers(self):
        from unittest.mock import Mock
        from backend.tweet_intelligence.search import generate_content_embeddings
        engine = EmbeddingEngine(lazy=True)
        engine.model = Mock()
        engine.model.encode.side_effect = [RuntimeError("temporary content failure"),
                                          np.ones((1, 384), dtype=np.float32) / math.sqrt(384)]
        text = "Full source survives temporary encoding failure."
        vectors, spans, _ = generate_content_embeddings(text, engine=engine)
        self.assertEqual(vectors, [])
        self.assertEqual(spans[0]["text"], text)
        self.assertTrue(engine.degraded)
        vectors, spans, _ = generate_content_embeddings(text, engine=engine)
        self.assertEqual(len(vectors), 1)
        self.assertEqual(len(vectors[0]), 384)
        self.assertEqual(spans[0]["text"], text)
        self.assertFalse(engine.degraded)

    def test_runtime_encode_failure_falls_back_and_next_query_recovers(self):
        from unittest.mock import Mock
        engine = EmbeddingEngine(lazy=True)
        engine.model = Mock()
        engine.model.encode.side_effect = [RuntimeError("temporary model failure"),
                                          np.ones((1, 384), dtype=np.float32) / math.sqrt(384)]
        now = datetime.now(timezone.utc)
        self.db.execute("INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        ["runtime_fail", "https://x.com/test/status/runtime_fail", "keyword survives model failure", "keyword survives model failure", now, now, "complete"])
        result = search_content(self.db, "keyword", kind="tweet", engine=engine)
        self.assertTrue(result["degraded"])
        self.assertEqual(result["items"][0]["id"], "runtime_fail")
        self.assertIsNone(result["items"][0]["rank_components"]["semantic_rank"])
        recovered = search_content(self.db, "keyword", kind="tweet", engine=engine)
        self.assertFalse(recovered["degraded"])
        self.assertEqual(engine.model.encode.call_count, 2)

    def test_query_and_days_validation(self):
        """Test query length and days boundary checks."""
        # Empty query
        with self.assertRaises(ValueError):
            search_content(self.db, "")

        # Query > 1000 chars
        with self.assertRaises(ValueError):
            search_content(self.db, "a" * 1001)

        # Invalid days (< 1 or > 36500)
        with self.assertRaises(ValueError):
            search_content(self.db, "test", days=0)
        with self.assertRaises(ValueError):
            search_content(self.db, "test", days=40000)

    # -----------------------------------------------------------------
    # 8. POST /v1/search HTTP Endpoint Tests
    # -----------------------------------------------------------------

    def test_post_search_endpoint_success(self):
        """Test POST /v1/search returns HTTP 200 with result structure."""
        now = datetime.now(timezone.utc)
        p = "Building production grade AI agent pipelines with evaluation benchmarks."
        self.db.execute(
            "INSERT INTO tweets (tweet_id, url, raw_text, clean_text, collected_at, posted_at, content_state, embeddings, chunk_spans, model_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'all-MiniLM-L6-v2')",
            ["t_http", "https://x.com/http", p, p, now, now, "complete", None, "[]"],
        )

        app = create_app(db_owner=self.db)
        client = TestClient(app)

        resp = client.post("/v1/search", json={"query": "AI agent pipelines", "kind": "tweet"})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["ok"])
        data = body["data"]
        self.assertIn("items", data)
        self.assertGreaterEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["id"], "t_http")

    def test_post_search_endpoint_ambiguous_author(self):
        """Test POST /v1/search returns HTTP 400 when author filter is ambiguous."""
        now = datetime.now(timezone.utc)
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_dupe1", "x", "alex_ai", "Alex AI", "[]", now, now],
        )
        self.db.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?, ?, ?, ?)",
            ["a_dupe2", "x", "alex_ais", "Alex AIs", "[]", now, now],
        )

        app = create_app(db_owner=self.db)
        client = TestClient(app)

        resp = client.post("/v1/search", json={"query": "test query", "author": "alex_ai"})
        # "alex_ai" exact matches a_dupe1
        self.assertEqual(resp.status_code, 200)

        # Ambiguous typo "alex_a" matches both
        resp_amb = client.post("/v1/search", json={"query": "test query", "author": "alex_a"})
        self.assertEqual(resp_amb.status_code, 400)
        body = resp_amb.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "AMBIGUOUS_AUTHOR")
        self.assertIn("candidates", body["error"]["details"])


if __name__ == "__main__":
    unittest.main()
