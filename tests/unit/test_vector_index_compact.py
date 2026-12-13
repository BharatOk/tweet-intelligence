"""Wave 3A RAM compaction pins: float16 vector storage + interned chunk tokens.

The Snapshot stores vecs as float16 (halving the in-RAM matrix). These tests
prove ranking-relevant scores stay within <1e-3 of the float32 reference and
top-K is unchanged, and that token sets share interned string objects without
changing membership semantics (the only way consumers read Chunk.tokens).
"""
import unittest

import numpy as np

from backend.tweet_intelligence import vector_index as VI


def _normalized(rng, rows, dim=384):
    v = rng.standard_normal((rows, dim)).astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v


def _chunk(i, text="cold email reply rate"):
    c = VI.Chunk()
    c.source, c.idx, c.kind, c.text = f"tweet:t{i}", i, "tweet", text
    c.tokens = VI._interned_tokens(text)
    c.author_id, c.author, c.url, c.title = "a1", "auth", "", ""
    c.date, c.state, c.thread = 0.0, "complete", None
    c.start_ms = c.end_ms = -1
    c.parent, c.ai, c.box = None, False, None
    return c


class TestFloat16Snapshot(unittest.TestCase):
    def test_scores_and_topk_match_float32_reference(self):
        rng = np.random.default_rng(7)
        vecs32 = _normalized(rng, 500)
        queries = _normalized(rng, 25)
        chunks = [_chunk(i) for i in range(500)]
        snap = VI.Snapshot({"tweet:x": {"chunks": chunks, "vecs": vecs32}})

        self.assertEqual(snap.vecs.dtype, np.float16)
        self.assertEqual(snap.vecs.shape, (500, 384))

        ref = vecs32 @ queries.T
        got = snap.vecs @ queries.T
        max_diff = float(np.max(np.abs(ref.astype(np.float64) - got.astype(np.float64))))
        self.assertLess(max_diff, 1e-3, f"float16 score drift too large: {max_diff}")
        for qi in range(queries.shape[0]):
            ref_top = list(np.argsort(-ref[:, qi])[:5])
            got_top = list(np.argsort(-got[:, qi])[:5])
            self.assertEqual(ref_top, got_top, f"top-5 diverged on query {qi}")

    def test_empty_snapshot_is_float16(self):
        snap = VI.Snapshot({})
        self.assertEqual(snap.vecs.dtype, np.float16)
        self.assertEqual(snap.vecs.shape, (0, VI.DIM))


class TestInternedTokens(unittest.TestCase):
    def test_shared_words_are_the_same_object(self):
        t1 = VI._interned_tokens("Cold email reply rate")
        t2 = VI._interned_tokens("email cold offer strategy")
        e1 = next(t for t in t1 if t == "email")
        e2 = next(t for t in t2 if t == "email")
        self.assertIs(e1, e2)
        self.assertIn("cold", t1)
        self.assertNotIn("missing", t1)
        self.assertIsInstance(t1, frozenset)

    def test_entry_chunks_use_interned_tokens(self):
        e1 = VI.VectorIndex._entry("tweet:1", "tweet", "a", "", "", "", 0.0, "complete", None, "cold email reply", None, None)
        e2 = VI.VectorIndex._entry("tweet:2", "tweet", "a", "", "", "", 0.0, "complete", None, "email offer cold", None, None)
        w1 = next(t for t in e1["chunks"][0].tokens if t == "email")
        w2 = next(t for t in e2["chunks"][0].tokens if t == "email")
        self.assertIs(w1, w2)


if __name__ == "__main__":
    unittest.main()
