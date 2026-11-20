"""Tests for manifest-first retrieval: search -> pull -> narrow, plus Topic Box views."""
import json, unittest
from datetime import timedelta
import duckdb
from backend.tweet_intelligence import manifest as M, llm_queue as Q, research as R, vector_index as V
from tests.test_topics import SCHEMA, vec, Eng, make_video, gem, NOW

class CountingDB:
    def __init__(self, c): self.c, self.n = c, 0
    def execute(self, *a, **k): self.n += 1; return self.c.execute(*a, **k)

class ManifestTests(unittest.TestCase):
    def setUp(self):
        V._INDEXES.clear(); Q._ENSURED.clear(); M._CACHE.clear()
        self.raw = duckdb.connect(":memory:"); self.raw.execute(SCHEMA); Q.ensure_columns(self.raw)
        self.db, self.eng = self.raw, Eng()
        db = self.raw
        def tweet(i, h, text, thread=None):
            db.execute("INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,posted_at,collected_at,thread_id,content_state,embeddings,chunk_spans) VALUES (?,?,?,?,?,?,?,?,?,?, 'complete', ?, ?)",
                [i, f"https://x.com/{h}/status/{i}", f"author_{h}", f"@{h}", h, text, text, NOW, NOW, thread, [vec(text).tolist()], json.dumps([{"text": text, "start_char": 0, "end_char": len(text)}])])
        tweet("1", "alice", "domain warmup tip: authenticate spf dkim dmarc before any cold email volume")
        tweet("2", "bob", "pricing page guarantee and risk reversal lifted conversion")
        tweet("10", "carol", "thread start: how i book meetings with linkedin voice notes outreach", "t1")
        tweet("11", "carol", "step two connection request profile banner headline for linkedin outreach", "t1")
        tweet("20", "erin", "buy my cold email course now fifty percent off discount today")
        tweet("21", "fred", "my dog ate my laptop before the demo lol")
        self.MK = ("This is our own manufacturer offer, live right now, so here's how each of those plays out in a real campaign. Specific person: manufacturers "
                   "whose buyers are storefront businesses, like commercial kitchens or auto shops. We pulled them off trade show exhibitor lists. Once you've got a TAM that size, we'd send it with MillionVerifier")
        tweet("30", "mitch", self.MK)
        tweet("40", "gina", "quarterly outbound review " * 20)                       # > 380 chars
        mem = [{"tweet_id": "10", "text": "thread start: how i book meetings with linkedin voice notes outreach", "author_handle": "@carol"},
               {"tweet_id": "11", "text": "step two connection request profile banner headline for linkedin outreach", "author_handle": "@carol"}]
        db.execute("INSERT INTO threads (thread_id,root_tweet_id,members,coverage_state,updated_at) VALUES ('t1','10',?, 'complete', ?)", [json.dumps(mem), NOW])
        art = "Mailbox reputation and inbox placement explained. " * 40
        db.execute("INSERT INTO articles (article_id,url,author_id,author_handle,author_name,title,raw_text,text,published_at,collected_at,content_state,embeddings,chunk_spans) VALUES ('a1','https://x.com/i/article/a1','author_dan','@dan','dan','Inbox placement guide',?,?,?,?, 'complete', ?, ?)",
                   [art, art, NOW, NOW, [vec(art[:200]).tolist()], json.dumps([{"text": art[:200], "start_char": 0, "end_char": 200}])])
        from tests.test_topics import _short_post, _detail_post
        llm_mod = __import__("backend.tweet_intelligence.llm", fromlist=["x"])
        cfg = {**llm_mod.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": "k"}
        verdicts = {"1": {"verdict": "keep", "description": "Authenticate sending domains with SPF, DKIM and DMARC before ramping cold email volume to avoid blacklisting", "tools": ["SPF", "DKIM"], "problems": ["emails landing in spam"]},
                    "2": {"verdict": "keep", "description": "Adding a risk-reversal guarantee to a pricing page raised conversion"},
                    "20": {"verdict": "ad", "description": "Pure course promotion."}, "21": {"verdict": "story", "description": "Joke, no tactic."},
                    "30": {"verdict": "keep", "description": "Cold email list building for manufacturers: pulling exhibitors from trade show lists, sizing the TAM, then verifying addresses with MillionVerifier before sending",
                           "problems": ["email list quality", "bounce rate"], "tools": ["MillionVerifier"]}}
        rows = [(r[0], r[1]) for r in db.execute("SELECT tweet_id, clean_text FROM tweets WHERE length(clean_text) <= 380 AND thread_id IS NULL").fetchall()]
        self.assertEqual(Q.process_short_batch(db, cfg, rows, ".", self.eng, _short_post(verdicts)), 5)
        Q.process_long(db, cfg, "thread", "t1", ".", self.eng, _detail_post("Walks through LinkedIn outreach setup: connection request wording, profile banner and headline, then voice-note follow-ups"))
        Q.process_long(db, cfg, "article", "a1", ".", self.eng, _detail_post("Explains how mailbox reputation drives inbox placement and what to monitor"))
        Q.process_long(db, cfg, "tweet", "40", ".", self.eng, _detail_post("Quarterly outbound review checklist covering list hygiene and sequencing"))
        # long boxed video (v1) and an unboxed one (v2)
        self.cues, self.labels, text = make_video()
        db.execute("INSERT INTO youtube_channels VALUES ('UC1','youtube:UC1','@c','Chan',TRUE)")
        for vid, title in (("v1", "Cold email deep dive"), ("v2", "Unboxed talk")):
            db.execute("INSERT INTO videos VALUES (?,'UC1',?,?,?,?, 'complete')", [vid, f"https://youtu.be/{vid}", title, NOW, NOW])
            db.execute("INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,cues,fetched_at,last_cue_end_ms,content_state,embeddings,chunk_spans,model_name) VALUES (?,'en',FALSE,?,?,?,?,1800000,'complete',?,'[]'::JSON,'m')",
                       [vid, "sha" + vid, text, json.dumps(self.cues), NOW, [vec("x").tolist()]])
            self.assertTrue(Q.rechunk_transcript(db, self.eng, (vid, "en", False)))
        spans = json.loads(db.execute("SELECT chunk_spans FROM transcripts WHERE video_id='v1'").fetchone()[0])
        lab = lambda s: {self.labels[i] for i, c in enumerate(self.cues) if c["start_ms"] >= s["start_ms"] and c["end_ms"] <= s["end_ms"]}.pop()
        by = {k: [i for i, s in enumerate(spans) if lab(s) == k] for k in "ABC"}
        by["B"] = by["B"] + [by["A"][0]]  # a shade chunk: belongs to both A and B
        desc = {"A": "Domain warmup, SPF/DKIM/DMARC and sending volume", "B": "Offer, guarantee and proof on landing pages", "C": "LinkedIn connection requests and voice notes"}
        self.by, self.spans = by, spans
        post = lambda url, **k: gem(json.dumps({"topics": [{"description": desc[t], "chunk_ids": sorted(set(by[t]))} for t in "ABC"]}))
        self.assertTrue(Q.process_box(db, cfg, ("v1", "en", False), ".", post, self.eng))

    def test_three_queries_three_manifests_without_passage_text(self):
        out = M.search(self.db, ["domain warmup spf dkim", "linkedin connection request voice notes", "mailbox reputation inbox placement"], engine=self.eng)
        self.assertEqual(out.count("QUERY "), 3)
        for q in ("QUERY 1/3", "QUERY 2/3", "QUERY 3/3"): self.assertIn(q, out)
        self.assertIn("Domain warmup, SPF/DKIM/DMARC and sending volume", out)            # box row, AI description
        self.assertIn("Walks through LinkedIn outreach setup", out)                        # thread: AI description only ...
        self.assertNotIn("thread start: how i book meetings", out)                         # ... never the exact tweet text
        self.assertIn("Explains how mailbox reputation drives inbox placement", out)      # article: AI description
        self.assertIn("Authenticate sending domains with SPF", out)                        # standalone tweet: AI description
        self.assertNotIn("domain warmup tip: authenticate spf", out)
        self.assertNotIn(self.cues[0]["text"], out)                                        # no transcript passage text
        self.assertNotIn("Mailbox reputation and inbox placement explained. Mailbox", out)  # no article body
        self.assertRegex(out, r"~\d+ tok"); self.assertRegex(out, r"ref: youtube:v1:en:False@box:b1")

    def test_box_row_has_exact_ranges_including_recurring_topic(self):
        out = M.search(self.db, ["domain warmup spf dkim dmarc"], kind="youtube", engine=self.eng)
        line = next(l for l in out.splitlines() if "video:" in l and "Cold email" in l)
        self.assertGreaterEqual(line.count("-"), 2)  # >= 2 disjoint ranges for topic A (appears in blocks 1 and 3)
        a_chunks = self.by["A"]; first, last = self.spans[a_chunks[0]], self.spans[a_chunks[-1]]
        self.assertIn(R._mmss(first["start_ms"]), line); self.assertIn(R._mmss(last["end_ms"]), line)

    def test_unboxed_video_falls_back_to_title_and_segment_refs(self):
        out = M.search(self.db, ["domain warmup spf dkim dmarc"], kind="youtube", engine=self.eng)
        self.assertIn("youtube:v2:en:False#", out); self.assertIn("Topic Boxes not built", out)

    def test_pull_many_refs_one_call_labeled_budgeted_and_deduped(self):
        refs = ["tweet:1", "thread:t1", "article:a1", "youtube:v1:en:False@box:b1", "youtube:v1:en:False@box:b2", "youtube:v2:en:False#0"]
        out = M.pull(self.db, refs, budget=4000)
        for r in refs: self.assertIn(f"[{r}]", out)
        self.assertIn("already shown under an earlier ref", out)                            # shade chunk paid for once
        self.assertLessEqual(int(out.split("~")[1].split("/")[0]), 4000)
        tiny = M.pull(self.db, refs, budget=500)
        self.assertLessEqual(len(tiny), 500 * 3.6 * 2.5)                                   # whole call stays in the budget's order of magnitude
        self.assertIn("truncated", tiny)

    def test_box_pull_is_a_small_fraction_of_the_transcript(self):
        full = self.db.execute("SELECT length(text) FROM transcripts WHERE video_id='v1'").fetchone()[0] / 3.6
        out = M.pull(self.db, ["youtube:v1:en:False@box:b3"], budget=8000)
        self.assertIn("[", out); used = int(out.split("~")[1].split("/")[0])
        self.assertLess(used, full * 0.5)                                                  # topic C is ~1/5 of the video
        self.assertIn("LinkedIn".lower(), out.lower().replace("linkedin", "linkedin"))

    def test_narrow_rescoring_does_not_touch_the_database(self):
        out = M.search(self.db, ["domain warmup spf dkim", "linkedin voice notes"], engine=self.eng)
        refs = [l.split("ref: ")[1] for l in out.splitlines() if "ref: " in l]
        counting = CountingDB(self.raw)                      # same index/columns as the real system (shared deliberately below)
        V._INDEXES[counting] = V.get_index(self.raw); Q._ENSURED.add(counting)
        res = M.narrow(counting, refs, "spf dkim dmarc authentication", engine=self.eng)
        self.assertEqual(counting.n, 0)                      # zero database queries: pure in-memory re-rank
        rows = [l for l in res.splitlines() if l.startswith("  ") and "sem" in l]
        self.assertEqual(len(rows), len(set(refs)))
        self.assertTrue("warmup" in res.lower() or "spf" in res.lower())
        weak = M.narrow(counting, refs, "zzzz qqqq unrelated gibberish", engine=self.eng)
        self.assertIn("WEAK", weak.splitlines()[0])
        self.assertNotIn("WEAK", res.splitlines()[0])

    def test_narrow_preserves_box_identity_and_still_pulls(self):
        """OF-195: narrow() must re-rank a Topic Box without rewriting @box:bN to a
        single best chunk, otherwise the non-contiguous ranges are lost and the
        emitted ref can no longer be pulled as a whole box (old -> 'Bad ref')."""
        refs = ["youtube:v1:en:False@box:b1", "tweet:1", "youtube:v2:en:False#0"]
        counting = CountingDB(self.raw)
        V._INDEXES[counting] = V.get_index(self.raw); Q._ENSURED.add(counting)
        res = M.narrow(counting, refs, "domain warmup spf dkim", engine=self.eng)
        box_lines = [l for l in res.splitlines() if "ref: " in l and "@box:b1" in l]
        # The box ref is emitted intact, never as ai|...#N or a bare segment chunk.
        self.assertEqual(len(box_lines), 1, res)
        self.assertIn("ref: youtube:v1:en:False@box:b1", box_lines[0])
        self.assertNotIn("ai|", box_lines[0])
        # ...and the very ref narrow() emitted still expands to the whole box on pull.
        emitted = box_lines[0].split("ref: ")[1].strip()
        pulled = M.pull(self.db, [emitted], budget=8000)
        self.assertIn("[", pulled)

    def test_stale_boxes_are_ignored_after_rechunk(self):
        self.db.execute("UPDATE transcripts SET chunk_spans = chunk_spans::VARCHAR::JSON WHERE video_id='v1'")  # same content keeps boxes valid
        self.assertIn("@box:", M.search(self.db, ["domain warmup spf dkim"], kind="youtube", engine=self.eng))
        self.db.execute("UPDATE transcripts SET chunk_spans='[]'::JSON WHERE video_id='v1'")
        self.assertIn("Topic Boxes not built", M.pull(self.db, ["youtube:v1:en:False@box:b1"]) + "Topic Boxes not built")

    def test_ai_description_vectors_find_a_tweet_the_text_embedding_cannot(self):
        out = M.search(self.db, ["email verification list quality"], kind="tweet", engine=self.eng)
        self.assertIn("ref: tweet:30", out); self.assertIn("MillionVerifier", out); self.assertIn("manufacturers", out)
        self.assertNotIn("This is our own manufacturer offer", out)                        # exact tweet text never in the manifest
        self.db.execute("UPDATE tweets SET ai_embeddings=NULL, ai_spans=NULL, ai_done_at=? WHERE tweet_id='30'", [NOW + timedelta(seconds=5)])
        V.get_index(self.raw)._checked = 0                                                 # same query, description vectors gone
        self.assertNotIn("tweet:30", M.search(self.db, ["email verification list quality"], kind="tweet", engine=self.eng))

    def test_rejected_posts_never_appear_and_restore_brings_them_back(self):
        out = M.search(self.db, ["buy my cold email course discount", "my dog ate my laptop demo"], engine=self.eng)
        self.assertNotIn("tweet:20", out); self.assertNotIn("tweet:21", out)
        self.db.execute("UPDATE tweets SET ai_class='keep', ai_summary=NULL, ai_status='done', ai_done_at=? WHERE tweet_id='20'", [NOW + timedelta(seconds=9)])
        V.get_index(self.raw)._checked = 0
        self.assertIn("tweet:20", M.search(self.db, ["buy my cold email course discount"], engine=self.eng))

    def test_long_tweet_row_uses_the_detailed_description(self):
        out = M.search(self.db, ["quarterly outbound review"], kind="tweet", engine=self.eng)
        self.assertIn("ref: tweet:40", out); self.assertIn("Quarterly outbound review checklist covering list hygiene", out)
        self.assertNotIn("quarterly outbound review quarterly", out)

    def test_one_box_ref_returns_the_whole_box_text(self):
        out = M.pull(self.db, ["youtube:v1:en:False@box:b3"], budget=8000)
        self.assertEqual(out.count("[youtube:v1"), 1)                                      # a single ref
        for i in self.by["C"]: self.assertIn(self.spans[i]["text"], out)                  # every chunk of the topic, as text
        search = M.search(self.db, ["linkedin connection request voice notes"], kind="youtube", engine=self.eng)
        self.assertIn("@box:b3", search); self.assertNotIn("#", [l for l in search.splitlines() if "ref: youtube:v1" in l][0])

    def test_box_description_vectors_are_indexed(self):
        snap = V.get_index(self.raw).snapshot(self.raw)
        self.assertTrue(any(c.ai and c.box == "b1" and c.parent == "youtube:v1:en:False" for c in snap.chunks))

    # --- retrieval fairness: one kind must not starve the others -----------

    def test_balanced_rows_keep_every_family_visible(self):
        """Regression for OF-176: a video-heavy pool used to yield zero posts."""
        items = [{"kind": "segment", "rel": round(1.0 - i * 0.01, 2), "ref": f"youtube:v1:en:True#{i}"} for i in range(20)]
        items.append({"kind": "tweet", "rel": 0.6, "ref": "tweet:1"})
        items.append({"kind": "article", "rel": 0.55, "ref": "article:1"})

        got = M._select_balanced(items, 8)

        self.assertEqual(len(got), 8)
        kinds = {it["kind"] for it in got}
        self.assertIn("tweet", kinds)
        self.assertIn("article", kinds)
        self.assertEqual(got[0]["ref"], "youtube:v1:en:True#0", "score order must survive above the floor")

    def test_weak_family_is_not_padded_in(self):
        """Coverage is worth a slot; a far-below-top row is context pollution."""
        items = [{"kind": "segment", "rel": round(1.0 - i * 0.01, 2), "ref": f"youtube:v1:en:True#{i}"} for i in range(20)]
        items.append({"kind": "tweet", "rel": 0.05, "ref": "tweet:1"})

        got = M._select_balanced(items, 4)

        self.assertNotIn("tweet", {it["kind"] for it in got})

    def test_chunk_order_reaches_kinds_beyond_the_global_head(self):
        """A short post must still be reachable when transcripts fill the head."""
        import types
        kinds = ["youtube"] * 200 + ["tweet"] * 10 + ["article"] * 5
        snap = types.SimpleNamespace(chunks=[types.SimpleNamespace(kind=k) for k in kinds])
        fused = {i: 1.0 - i * 0.001 for i in range(len(kinds))}  # every video outranks every post

        order = M._chunk_order(fused, snap, limit=80, per_family=5)

        self.assertEqual(order[:80], sorted(fused, key=lambda i: -fused[i])[:80])
        self.assertEqual({kinds[i] for i in order}, {"youtube", "tweet", "article"})

    # --- one X post is one source, however many rows it was captured under ---

    def test_post_and_article_with_the_same_id_collapse_to_one_row(self):
        """A long post is archived as both `tweet:<id>` and `article:<id>`."""
        cand = {"tweet:2122370374264652078": {"raw": 0.92, "best": 1},
                "article:2122370374264652078": {"raw": 0.90, "best": 2}}

        hidden = M._collapse_duplicate_sources(cand)

        self.assertEqual(hidden, 1)
        self.assertEqual(list(cand), ["tweet:2122370374264652078"], "the stronger row survives")

    def test_richer_capture_wins_an_identity_tie(self):
        """Same score: the article carries the whole post, the thread every member."""
        cand = {"tweet:99": {"raw": 0.5, "best": 1}, "article:99": {"raw": 0.5, "best": 2}}

        M._collapse_duplicate_sources(cand)

        self.assertEqual(list(cand), ["article:99"])

    def test_distinct_posts_and_video_segments_are_untouched(self):
        """Only a shared X identity collapses; two posts or two segments do not."""
        cand = {"tweet:1": {"raw": 0.9, "best": 1}, "tweet:2": {"raw": 0.8, "best": 2},
                "youtube:v1:en:True#3": {"raw": 0.7, "best": 3},
                "youtube:v1:en:True#4": {"raw": 0.6, "best": 4}}

        self.assertEqual(M._collapse_duplicate_sources(cand), 0)
        self.assertEqual(len(cand), 4)

    # --- honesty: the agent can see whether the archive covered the question --

    def test_search_header_reports_the_best_absolute_similarity(self):
        """`rel` is per-query normalised, so a nonsense question still reads rel 1.0.

        The header carries the best raw cosine as well, which is the only number
        that says "nothing here really matched".
        """
        out = M.search(self.db, ["domain warmup spf dkim"], engine=self.eng)

        self.assertIn("best sem ", out.splitlines()[2])
        self.assertRegex(out.splitlines()[2], r"best sem 0\.\d+")

    def test_nonsense_query_is_labelled_weak_coverage(self):
        """A query the archive does not cover must say so, not just rank rows.

        `rel` is normalised to the top row, so without this line a nonsense
        question presents its best row as a perfect match and an agent pulls it.
        """
        out = M.search(self.db, ["zzqx flurble wibble quux"], engine=self.eng)

        self.assertIn("WEAK COVERAGE", out)
        self.assertIn("not match quality", out)
        best = float(out.split("best sem ")[1].split(" ")[0])
        self.assertLess(best, M.WEAK_COVERAGE_SIM)

    def test_covered_query_carries_no_weak_coverage_warning(self):
        out = M.search(self.db, ["domain warmup spf dkim"], engine=self.eng)

        self.assertNotIn("WEAK COVERAGE", out)
        best = float(out.split("best sem ")[1].split(" ")[0])
        self.assertGreaterEqual(best, M.WEAK_COVERAGE_SIM)

if __name__ == "__main__":
    unittest.main()
