"""Regression tests for the D-082 retrieval fixes (OF-191/192/194).

Pins the exact substitutions landed 2026-11-20 into protected research.py:
  - OF-191: x / x_post are accepted kind aliases (with a clearer error message).
  - OF-194: a weak best semantic similarity produces a caveat; strong does not.
  - OF-192: read_source('...youtube...', '@box:bN') resolves the box's chunk span,
    returns only cues inside the box, and stops cleanly at the box boundary
    (no post-box leak, NO empty timestamp lines). The boundary guard on the
    OUTER loop is what prevents a context-flooding infinite-timestamp bug.
OF-193 lives in the async MCP wrapper and is verified live, not here.
"""
import json
import re
import unittest

from backend.tweet_intelligence import research as R
from backend.tweet_intelligence import manifest as M


# ----------------------------------------------------------------------
# synthetic DB for read_source youtube branch
class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class _FakeDB:
    """Minimal duckdb-shaped stub: only the queries read_source() issues."""

    def __init__(self):
        self.cues = [
            {"start_ms": 0, "text": "intro at zero"},
            {"start_ms": 30000, "text": "thirty seconds in"},
            {"start_ms": 354000, "text": "BOX_CONTENT_START"},
            {"start_ms": 380000, "text": "BOX_MID"},
            {"start_ms": 420000, "text": "BOX_END"},
            {"start_ms": 450000, "text": "AFTER_BOX_LEAK"},
        ]
        # Real chunk_spans rows carry text; manifest._render() reads it (pull by
        # timestamp goes through _render, unlike read_source which reads cues).
        self.spans = [
            {"idx": 0, "start_ms": 0, "end_ms": 29000, "text": "intro at zero"},
            {"idx": 1, "start_ms": 30000, "end_ms": 353000, "text": "thirty seconds in"},
            {"idx": 2, "start_ms": 354000, "end_ms": 379000, "text": "BOX_CONTENT_START"},
            {"idx": 3, "start_ms": 380000, "end_ms": 419000, "text": "BOX_MID"},
            {"idx": 4, "start_ms": 420000, "end_ms": 449000, "text": "BOX_END"},
            {"idx": 5, "start_ms": 450000, "end_ms": 500000, "text": "AFTER_BOX_LEAK"},
        ]
        self.boxes = [{"id": "b10", "chunks": [2, 3, 4], "description": "a topic box"}]

    def execute(self, sql, params=None):
        # manifest._video_row (9 cols) vs manifest.list_boxes (9 cols, different order) vs
        # research.read_source box query (1 col) vs research.read_source main query (5 cols).
        if "t.chunk_spans" in sql and "FROM transcripts t" in sql:
            if "t.content_state" in sql:  # list_boxes
                return _Rows([("en", False, "complete", json.dumps(self.spans), json.dumps({"boxes": self.boxes}),
                               True, "Test Video", "http://x", "Test Channel")])
            return _Rows([("en", False, json.dumps(self.spans), json.dumps({"boxes": self.boxes}),
                           True, "Test Video", "http://x", "Test Channel", "2026-01-01")])  # _video_row
        if "topic_boxes" in sql and "FROM transcripts" in sql:
            return _Rows([(json.dumps({"boxes": self.boxes}),)])
        if "FROM transcripts" in sql:
            return _Rows([("en", 0, "complete", json.dumps(self.cues), json.dumps(self.spans))])
        if "FROM videos v JOIN youtube_channels" in sql:
            return _Rows([("Test Video", "http://x", "2026-01-01", "Test Channel")])
        return _Rows([])


class D082Fixes(unittest.TestCase):
    # ---- OF-191 -------------------------------------------------------
    def test_of191_x_aliases_are_tweet_kinds(self):
        self.assertEqual(R.KINDS.get("x"), "tweet")
        self.assertEqual(R.KINDS.get("x_post"), "tweet")
        self.assertIn("x/x_post", R.KIND_VALUES)

    # ---- OF-194 -------------------------------------------------------
    @staticmethod
    def _synthetic_pack(best_sem):
        return {
            "queries": ["cold email reply rate"], "ambiguous": None,
            "author_not_found": None, "degraded": False, "tokens": 100,
            "max_tokens": 2000, "not_shown": 3, "index_chunks": 1000,
            "best_sem": best_sem,
            "passages": [{
                "ref": "tweet:1", "source": "tweet:1", "kind": "tweet",
                "author": "@x", "date": "2026-01-01", "title": "", "url": "",
                "text": "some sweet potato passage", "start_ms": -1,
                "state": "complete", "thread": None, "score": 1.0,
            }],
        }

    def test_of194_weak_coverage_caveat_appears(self):
        out = R.format_pack(dict(self._synthetic_pack(0.41)))
        self.assertIn("WEAK COVERAGE", out)
        self.assertIn("0.41", out)
        self.assertIn("0.55", out)

    def test_of194_high_coverage_stays_silent(self):
        out = R.format_pack(dict(self._synthetic_pack(0.90)))
        self.assertNotIn("WEAK COVERAGE", out)

    def test_of194_no_query_seed_pack_has_no_false_caveat(self):
        """related_content(): no query, best_sem=0.00. 'reword before trusting'
        with queries: [] is a confidently-wrong statement - must stay silent."""
        pack = self._synthetic_pack(0.0)
        pack["queries"] = []
        out = R.format_pack(pack)
        self.assertNotIn("WEAK COVERAGE", out)

    def test_of194_degraded_pack_has_no_false_caveat(self):
        """Keyword-only (degraded) packs have no semantic score; 0.00 is false
        precision - the existing [DEGRADED] line explains it, not WEAK COVERAGE."""
        pack = self._synthetic_pack(0.0)
        pack["degraded"] = True
        out = R.format_pack(pack)
        self.assertNotIn("WEAK COVERAGE", out)

    # ---- OF-192 -------------------------------------------------------
    def test_of192_box_ref_returns_only_box_span(self):
        out = R.read_source(_FakeDB(), "youtube:VID123:en:False@box:b10", max_tokens=2000)
        self.assertIn("BOX_CONTENT_START", out)
        self.assertIn("BOX_MID", out)
        self.assertIn("BOX_END", out)
        self.assertNotIn("AFTER_BOX_LEAK", out)
        self.assertNotIn("intro at zero", out)

    def test_of192_box_ref_has_no_empty_timestamp_flood(self):
        """Regression: t1 must guard the OUTER cue loop, else a box ending on a
        cue boundary emits ~1000 empty '[m:ss] ' lines and floods agent context."""
        out = R.read_source(_FakeDB(), "youtube:VID123:en:False@box:b10", max_tokens=2000)
        lines = out.splitlines()
        empty_ts = [ln for ln in lines if re.fullmatch(r"\[\d+:\d+\]\s*", ln)]
        self.assertEqual(empty_ts, [], "empty timestamp lines: %r" % empty_ts[:5])
        self.assertLess(len(lines), 20, "output flooded with %d lines" % len(lines))

    def test_of192_plain_ref_unchanged(self):
        db = _FakeDB()
        ref = "youtube:VID123:en:False"
        out = R.read_source(db, ref, max_tokens=2000)
        self.assertIn("intro at zero", out)
        self.assertIn("BOX_MID", out)
        self.assertIn("AFTER_BOX_LEAK", out)


class D082BatchFixes(unittest.TestCase):
    """The four Littlebird-endorsed, counsel-cleared citation-integrity fixes
    landed as one series: OF-191 (kind vocabulary), OF-187 (provenance),
    OF-190 (full range in narrow), OF-186 (list_boxes + @MM:SS containment)."""

    # ---- OF-191 -------------------------------------------------------
    def test_of191_all_is_no_filter(self):
        wanted, err = R.normalize_kind("all")
        self.assertIsNone(wanted)
        self.assertIsNone(err)

    def test_of191_alias_x_maps_to_tweet(self):
        self.assertEqual(R.normalize_kind("x")[0], "tweet")

    def test_of191_bad_kind_names_vocabulary(self):
        wanted, err = R.normalize_kind("banana")
        self.assertIsNone(wanted)
        for token in ("tweet", "article", "youtube", "all"):
            self.assertIn(token, err)

    # ---- OF-187 -------------------------------------------------------
    def test_of187_by_construction(self):
        self.assertEqual(M._provenance("box", True), "AI-summary")
        self.assertEqual(M._provenance("thread", True), "AI-summary")
        self.assertEqual(M._provenance("article", True), "AI-summary")
        self.assertEqual(M._provenance("tweet", True), "AI-summary")
        self.assertEqual(M._provenance("tweet", False), "verbatim")

    # ---- OF-190 -------------------------------------------------------
    def test_of190_range_label_full(self):
        self.assertEqual(M._range_label([(354000, 379000), (909000, 1054000)]),
                         "5:54-6:19, 15:09-17:34")

    # ---- OF-186 -------------------------------------------------------
    def test_of186_parse_timestamp(self):
        p = M._parse("youtube:VID:en:True@5:54")
        self.assertEqual(p["parts"][0], "VID")
        self.assertIsNone(p.get("box"))
        self.assertEqual(p["ts"], 354000)

    def test_of186_parse_hhmmss(self):
        p = M._parse("youtube:VID:en:True@1:05:54")
        self.assertEqual(p["ts"], 3954000)

    def test_of186_parse_box_unaffected(self):
        p = M._parse("youtube:VID:en:True@box:b9")
        self.assertEqual(p["box"], "b9")
        self.assertIsNone(p.get("ts"))

    def test_of186_timestamp_hits_box_containment(self):
        db = _FakeDB()
        hit = M._timestamp_hit(db.spans, db.boxes, 380000)  # inside b10 chunk 3
        self.assertEqual(hit[0], "box")
        self.assertEqual(hit[1], "b10")

    def test_of186_timestamp_deadzone_hits_chunk(self):
        db = _FakeDB()
        hit = M._timestamp_hit(db.spans, db.boxes, 460000)  # chunk 5, no box
        self.assertEqual(hit[0], "chunk")
        self.assertEqual(hit[1], 5)

    def test_of186_pull_by_timestamp_returns_whole_box(self):
        out = M.pull(_FakeDB(), ["youtube:VID123:en:False@6:20"], budget=2000)
        self.assertIn("BOX_CONTENT_START", out)
        self.assertIn("BOX_MID", out)
        self.assertIn("at 6:20-6:59", out)

    def test_of186_list_boxes(self):
        out = M.list_boxes(_FakeDB(), "VID123")
        self.assertIn("@box:b10", out)
        self.assertIn("a topic box", out)
        self.assertIn("5:54-6:19", out)


if __name__ == "__main__":
    unittest.main()
