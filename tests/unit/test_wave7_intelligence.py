"""Unit tests for Wave 7 product intelligence upgrades (Features 1-5 + OF-189)."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest

import duckdb
from fastapi.testclient import TestClient

from backend.tweet_intelligence import (
    config as cfg_mod,
    core,
    llm_queue as Q,
    manifest as M,
    research as R,
    search as S,
    vector_index as V,
)
from backend.tweet_intelligence.db_owner import DatabaseOwner
from tests.test_topics import Eng, vec


NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def _norm_vec(values):
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


class Wave7Tests(unittest.TestCase):
    def setUp(self):
        V._INDEXES.clear()
        Q._ENSURED.clear()
        M._CACHE.clear()
        self.owner = DatabaseOwner(":memory:")
        self.owner.init_schema()
        Q.ensure_columns(self.owner)
        self.db = self.owner
        self.eng = Eng()

        self.db.execute("INSERT INTO authors (author_id, platform, handle, name) VALUES ('author_alice','x','@alice','Alice')")
        self.db.execute("INSERT INTO authors (author_id, platform, handle, name) VALUES ('author_bob','x','@bob','Bob')")
        self.db.execute("INSERT INTO authors (author_id, platform, handle, name) VALUES ('author_carol','x','@carol','Carol')")
        self.db.execute("INSERT INTO authors (author_id, platform, handle, name) VALUES ('author_dan','x','@dan','Dan')")

        t_alice = "cold email deliverability warmup domain setup"
        t_bob = "cold email deliverability subject line split test"
        self.db.execute(
            "INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,"
            "posted_at,collected_at,content_state,embeddings,chunk_spans,model_name,ai_summary,ai_class) "
            "VALUES (?,?,?,?,?,?,?,?,?, 'complete', ?, ?, ?, ?, ?)",
            [
                "101",
                "https://x.com/alice/status/101",
                "author_alice",
                "@alice",
                "Alice",
                t_alice,
                t_alice,
                NOW,
                NOW,
                [vec(t_alice).tolist()],
                json.dumps([{"text": t_alice, "start_char": 0, "end_char": len(t_alice)}]),
                self.eng.model_name,
                "Alice AI summary on warmup domain setup",
                "keep",
            ],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,"
            "posted_at,collected_at,content_state,embeddings,chunk_spans,model_name,ai_summary,ai_class) "
            "VALUES (?,?,?,?,?,?,?,?,?, 'complete', ?, ?, ?, ?, ?)",
            [
                "102",
                "https://x.com/bob/status/102",
                "author_bob",
                "@bob",
                "Bob",
                t_bob,
                t_bob,
                NOW,
                NOW,
                [vec(t_bob).tolist()],
                json.dumps([{"text": t_bob, "start_char": 0, "end_char": len(t_bob)}]),
                self.eng.model_name,
                None,  # explicitly unclassified
                None,
            ],
        )
        self.db.execute(
            "INSERT INTO tweets (tweet_id,url,author_id,author_handle,author_name,raw_text,clean_text,"
            "posted_at,collected_at,thread_id,content_state,embeddings,chunk_spans,model_name) "
            "VALUES (?,?,?,?,?,?,?,?,?,?, 'complete', ?, ?, ?)",
            [
                "103",
                "https://x.com/carol/status/103",
                "author_carol",
                "@carol",
                "Carol",
                t_alice + " root",
                t_alice + " root",
                NOW,
                NOW,
                "thr_1",
                [vec(t_alice).tolist()],
                json.dumps([{"text": t_alice + " root", "start_char": 0, "end_char": len(t_alice) + 5}]),
                self.eng.model_name,
            ],
        )
        members = [
            {"tweet_id": "103", "author_handle": "@carol", "text": t_alice + " root"},
            {"tweet_id": "104", "author_handle": "@carol", "text": "follow up reply"},
        ]
        self.db.execute(
            "INSERT INTO threads (thread_id, root_tweet_id, members, coverage_state, updated_at, ai_summary) "
            "VALUES (?, ?, ?, 'complete', ?, ?)",
            ["thr_1", "103", json.dumps(members), NOW, "Carol AI thread summary"],
        )

        art_p0 = "Cold email list building intro chunk zero."
        art_p1 = "Specific cold email deliverability benchmark section one."
        art_text = art_p0 + "\n\n" + art_p1
        art_spans = [
            {"text": art_p0, "start_char": 0, "end_char": len(art_p0)},
            {"text": art_p1, "start_char": len(art_p0) + 2, "end_char": len(art_text)},
        ]
        self.db.execute(
            "INSERT INTO articles (article_id,url,author_id,author_handle,author_name,title,raw_text,text,"
            "published_at,collected_at,content_state,embeddings,chunk_spans,model_name,ai_summary) "
            "VALUES (?,?,?,?,?,?,?,?,?,?, 'complete', ?, ?, ?, ?)",
            [
                "art_1",
                "https://x.com/i/article/art_1",
                "author_dan",
                "@dan",
                "Dan",
                "Deliverability Guide",
                art_text,
                art_text,
                NOW,
                NOW,
                [vec(art_p0).tolist(), vec(art_p1).tolist()],
                json.dumps(art_spans),
                self.eng.model_name,
                "Dan AI article summary",
            ],
        )

    def tearDown(self):
        self.owner.close()

    # 1. REST /v1/search ai_summary parity
    def test_rest_search_ai_summary_and_unclassified_none(self):
        res = S.search_content(self.db, "cold email deliverability", engine=self.eng, historical=True)
        by_id = {(it["kind"], it["id"]): it for it in res["items"]}
        self.assertEqual(by_id[("tweet", "101")]["ai_summary"], "Alice AI summary on warmup domain setup")
        self.assertEqual(by_id[("tweet", "101")]["ai_class"], "keep")
        self.assertIsNone(by_id[("tweet", "102")]["ai_summary"])
        self.assertNotIn("ai_class", by_id[("tweet", "102")])
        self.assertEqual(by_id[("thread", "thr_1")]["ai_summary"], "Carol AI thread summary")
        self.assertEqual(by_id[("article", "art_1")]["ai_summary"], "Dan AI article summary")

        # Empty-query listing preserves ai_summary parity without snippet substitution
        listing = S.search_content(self.db, "", allow_empty=True, engine=self.eng)
        lmap = {(it["kind"], it["id"]): it for it in listing["items"]}
        self.assertEqual(lmap[("tweet", "101")]["ai_summary"], "Alice AI summary on warmup domain setup")
        self.assertIsNone(lmap[("tweet", "102")]["ai_summary"])

    # 2. Opt-in author_weights multiplier & clamping & settings plumbing
    def test_author_weight_helper_precedence_and_clamping(self):
        self.assertEqual(S._author_weight(None, "author_alice", "@alice"), 1.0)
        self.assertEqual(S._author_weight({}, "author_alice", "@alice"), 1.0)
        # author_id wins over handle
        w = {"author_alice": 9.0, "alice": 0.5, "@Bob": 0.05, "neg": -3.0, "bad": "nan", "str": "oops", "flag": True}
        self.assertEqual(S._author_weight(w, "author_alice", "@alice"), 4.0)
        self.assertEqual(S._author_weight(w, "other", "@bob"), 0.25)
        self.assertEqual(S._author_weight(w, "other", "bob"), 0.25)
        self.assertEqual(S._author_weight(w, None, "@neg"), 1.0)
        self.assertEqual(S._author_weight(w, None, "@bad"), 1.0)
        self.assertEqual(S._author_weight(w, None, "@str"), 1.0)
        self.assertEqual(S._author_weight(w, None, "@flag"), 1.0)

    def test_author_weights_default_neutral_and_boosts_across_surfaces(self):
        # Default-neutral check across search_content, research, manifest.search
        base_sc = S.search_content(self.db, "cold email deliverability", kind="tweet", engine=self.eng, historical=True)
        empty_sc = S.search_content(self.db, "cold email deliverability", kind="tweet", engine=self.eng, historical=True, author_weights={})
        self.assertEqual(
            [(it["id"], it["final_score"]) for it in base_sc["items"]],
            [(it["id"], it["final_score"]) for it in empty_sc["items"]],
        )

        base_res = R.research(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng)
        empty_res = R.research(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng, author_weights={})
        self.assertEqual(
            [(p["ref"], p["score"]) for p in base_res["passages"]],
            [(p["ref"], p["score"]) for p in empty_res["passages"]],
        )

        base_man = M.search(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng)
        empty_man = M.search(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng, author_weights={})
        self.assertEqual(base_man, empty_man)

        # Boosting @bob cleanly changes rank/scores in all three
        boosted_sc = S.search_content(
            self.db, "cold email deliverability", kind="tweet", engine=self.eng, historical=True, author_weights={"@bob": 4.0}
        )
        bob_item = next(it for it in boosted_sc["items"] if it["id"] == "102")
        self.assertEqual(bob_item["rank_components"]["author_weight"], 4.0)
        self.assertEqual(boosted_sc["items"][0]["id"], "102")

        boosted_res = R.research(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng, author_weights={"@bob": 4.0})
        self.assertEqual(boosted_res["passages"][0]["author"], "@bob")

        boosted_man = M.search(self.db, ["cold email deliverability"], kind="tweet", engine=self.eng, author_weights={"@bob": 4.0})
        self.assertIn("Q1.1 |", boosted_man)
        first_row = [line for line in boosted_man.splitlines() if line.strip().startswith("Q1.1 |")][0]
        self.assertIn("@bob", first_row)

    def test_settings_put_validates_replaces_and_plumbs_author_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = DatabaseOwner(":memory:")
            owner.init_schema()
            try:
                cfg = cfg_mod.ConfigManager(Path(tmp) / "settings.json")
                cfg.load_settings()
                app = core.create_app(db_owner=owner, config_manager=cfg)
                with TestClient(app) as client:
                    bad = client.put("/v1/settings", json={"author_weights": ["invalid"]})
                    self.assertEqual(bad.status_code, 400)

                    ok = client.put("/v1/settings", json={"author_weights": {"@alice": 12.0, "@bob": 0.1, "@neg": -1, "@bad": "x"}})
                    self.assertEqual(ok.status_code, 200)
                    saved = ok.json()["data"]["author_weights"]
                    self.assertEqual(saved, {"@alice": 4.0, "@bob": 0.25})

                    # Atomic replace on {} clears old entries instead of merging them back
                    cleared = client.put("/v1/settings", json={"author_weights": {}})
                    self.assertEqual(cleared.status_code, 200)
                    self.assertEqual(cleared.json()["data"]["author_weights"], {})
            finally:
                owner.close()

    # 3. Deterministic topic clustering
    def test_cluster_topics_deterministic_and_grouped_rendering(self):
        v1 = _norm_vec([1.0, 0.0, 0.0, 0.0])
        v2 = _norm_vec([0.92, 0.39, 0.0, 0.0])  # cosine ~0.92 (in cluster with v1 at thresh 0.82)
        v3 = _norm_vec([0.0, 0.0, 1.0, 0.0])   # distinct topic

        c0 = V.Chunk(); c0.source, c0.idx, c0.kind, c0.text, c0.start_ms, c0.ai, c0.date, c0.state = "tweet:1", 0, "tweet", "warmup deliverability tips", -1, False, 0.0, "complete"
        c0.tokens, c0.author, c0.author_id = frozenset({"warmup", "deliverability", "tips"}), "@alice", "a1"
        c1 = V.Chunk(); c1.source, c1.idx, c1.kind, c1.text, c1.start_ms, c1.ai, c1.date, c1.state = "tweet:2", 0, "tweet", "deliverability domain warmup", -1, False, 0.0, "complete"
        c1.tokens, c1.author, c1.author_id = frozenset({"warmup", "deliverability", "domain"}), "@alice", "a1"
        c2 = V.Chunk(); c2.source, c2.idx, c2.kind, c2.text, c2.start_ms, c2.ai, c2.date, c2.state = "tweet:3", 0, "tweet", "pricing guarantee offer", -1, False, 0.0, "complete"
        c2.tokens, c2.author, c2.author_id = frozenset({"pricing", "guarantee", "offer"}), "@bob", "b1"
        c3 = V.Chunk(); c3.source, c3.idx, c3.kind, c3.text, c3.start_ms, c3.ai, c3.date, c3.state = "tweet:4", 0, "tweet", "unembedded keyword note", -1, False, 0.0, "complete"
        c3.tokens, c3.author, c3.author_id = frozenset({"unembedded", "keyword"}), "@carol", "c1"

        snap = V.Snapshot({
            "tweet:1": {"chunks": [c0], "vecs": [v1]},
            "tweet:2": {"chunks": [c1], "vecs": [v2]},
            "tweet:3": {"chunks": [c2], "vecs": [v3]},
            "tweet:4": {"chunks": [c3], "vecs": [[0.0, 0.0, 0.0, 0.0]]},
        })
        snap.vecs = snap.vecs[:, :4]  # match 4-dim toy vectors
        scores = {0: 0.9, 1: 0.8, 2: 0.85, 3: 0.5}
        clusters1 = R._cluster_topics([3, 2, 0, 1], snap, thresh=0.82, scores=scores)
        clusters2 = R._cluster_topics([1, 0, 2, 3], snap, thresh=0.82, scores=scores)
        self.assertEqual(clusters1, clusters2)
        self.assertEqual(len(clusters1), 3)
        self.assertEqual(clusters1[0]["members"], [0, 1])
        self.assertIn("deliverability", clusters1[0]["label"])
        self.assertIn("warmup", clusters1[0]["label"])
        self.assertIn("(@alice \u00d72)", clusters1[0]["label"])
        # Singleton vectorless row stays separate
        self.assertEqual(clusters1[2]["members"], [3])

    # 4. OF-189 unboxed bounded +-120s window & longest-first picker
    def test_of189_unboxed_bounded_window_and_longest_first_box_queue(self):
        cues = []
        spans = []
        parts = []
        for idx in range(6):
            start_ms = idx * 60_000
            end_ms = start_ms + 55_000
            txt = f"chunk_{idx} unboxed outbound cold email scaling metric value_{idx}"
            cues.append({"start_ms": start_ms, "end_ms": end_ms, "text": txt})
            spans.append({"start_ms": start_ms, "end_ms": end_ms, "text": txt, "method": "semantic"})
            parts.append(txt)
        full_text = " ".join(parts)
        embs = [vec(sp["text"]).tolist() for sp in spans]

        self.db.execute("INSERT INTO youtube_channels (channel_id, author_id, handle, name, rss_url, enabled) VALUES ('UC_W7','youtube:UC_W7','@w7','Wave7Chan','https://www.youtube.com/feeds/videos.xml?channel_id=UC_W7',TRUE)")
        self.db.execute("INSERT INTO videos (video_id, channel_id, url, title, published_at, discovered_at, transcript_status) VALUES ('vid_short','UC_W7','https://youtu.be/vid_short','Short Video',?,?, 'complete')", [NOW, NOW])
        self.db.execute("INSERT INTO videos (video_id, channel_id, url, title, published_at, discovered_at, transcript_status) VALUES ('vid_long','UC_W7','https://youtu.be/vid_long','Long Interview',?,?, 'complete')", [NOW - timedelta(days=2), NOW - timedelta(days=2)])

        self.db.execute(
            "INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,raw_cues,cues,fetched_at,last_cue_end_ms,content_state,embeddings,chunk_spans,model_name) "
            "VALUES ('vid_short','en',FALSE,'s1',?,?,?,?,1800000,'complete',?,?,?)",
            ["short text", json.dumps(cues), json.dumps(cues), NOW, embs, json.dumps(spans), self.eng.model_name],
        )
        self.db.execute(
            "INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,raw_cues,cues,fetched_at,last_cue_end_ms,content_state,embeddings,chunk_spans,model_name) "
            "VALUES ('vid_long','en',FALSE,'s2',?,?,?,?,1800000,'complete',?,?,?)",
            [full_text * 5, json.dumps(cues), json.dumps(cues), NOW - timedelta(days=2), embs, json.dumps(spans), self.eng.model_name],
        )

        # Mark text backlog done so box stage runs next (short/long work stays prioritized)
        self.db.execute("UPDATE tweets SET ai_status='done'")
        self.db.execute("UPDATE threads SET ai_status='done'")
        self.db.execute("UPDATE articles SET ai_status='done'")

        # (b) Longest-first even though vid_short has a newer fetched_at
        cfg = {"box_min_minutes": 15}
        job = Q.next_llm_job(self.db, cfg, NOW)
        self.assertEqual(job, ("box", ("vid_long", "en", False)))

        # (a) Bounded +-120s window for unboxed vid_long segment
        out = M.search(self.db, ["unboxed outbound cold email scaling metric"], kind="youtube", engine=self.eng)
        self.assertIn("bounded \u00b12min window", out)
        refs = [line.split("ref: ")[1].strip() for line in out.splitlines() if "ref: youtube:vid_long" in line]
        self.assertTrue(refs and "@" in refs[0] and "#" in refs[0])
        it = M._CACHE[refs[0]]
        self.assertTrue(it.get("boxes_pending"))
        self.assertGreater(len(it["chunk_keys"]), 1)

        pulled = M.pull(self.db, [refs[0]], budget=8000)
        self.assertIn("chunk_1", pulled)
        self.assertIn("chunk_2", pulled)

    # 5. Stable chunk-ref anchors survive re-chunk index shifts
    def test_stable_chunk_ref_anchors_survive_index_shift(self):
        # YouTube anchor: start_ms match survives chunk shift from #1 to #2
        cues = [
            {"start_ms": 0, "end_ms": 50000, "text": "intro words"},
            {"start_ms": 60000, "end_ms": 110000, "text": "target sixty second insight"},
            {"start_ms": 120000, "end_ms": 170000, "text": "closing words"},
        ]
        spans = [{"start_ms": c["start_ms"], "end_ms": c["end_ms"], "text": c["text"]} for c in cues]
        self.db.execute("INSERT INTO youtube_channels (channel_id, author_id, handle, name, rss_url, enabled) VALUES ('UC_ANC','youtube:UC_ANC','@anc','AnchorChan','https://www.youtube.com/feeds/videos.xml?channel_id=UC_ANC',TRUE)")
        self.db.execute("INSERT INTO videos (video_id, channel_id, url, title, published_at, discovered_at, transcript_status) VALUES ('vid_anc','UC_ANC','https://youtu.be/vid_anc','Anchor Vid',?,?, 'complete')", [NOW, NOW])
        self.db.execute(
            "INSERT INTO transcripts (video_id,language,is_generated,content_sha256,text,raw_cues,cues,fetched_at,last_cue_end_ms,content_state,embeddings,chunk_spans,model_name) "
            "VALUES ('vid_anc','en',FALSE,'sa',?,?,?,?,180000,'complete',?,?,?)",
            ["intro words target sixty second insight closing words", json.dumps(cues), json.dumps(cues), NOW, [vec(s["text"]).tolist() for s in spans], json.dumps(spans), self.eng.model_name],
        )

        # Simulate shifted spans after prepending a new span at index 0 (start_ms=60000 moves from #1 to #2)
        shifted_cues = [{"start_ms": 0, "end_ms": 20000, "text": "prefixed zero"}] + [
            {"start_ms": 30000, "end_ms": 55000, "text": "intro words"},
            {"start_ms": 60000, "end_ms": 110000, "text": "target sixty second insight"},
            {"start_ms": 120000, "end_ms": 170000, "text": "closing words"},
        ]
        shifted_spans = [{"start_ms": c["start_ms"], "end_ms": c["end_ms"], "text": c["text"]} for c in shifted_cues]
        self.db.execute(
            "UPDATE transcripts SET cues=?, chunk_spans=? WHERE video_id='vid_anc'",
            [json.dumps(shifted_cues), json.dumps(shifted_spans)],
        )
        # Old ref pointed to #1@60000; span #1 is now 30000ms, anchor @60000 resolves to #2!
        self.assertIn("[1:00]", R.read_source(self.db, "youtube:vid_anc:en:False#1@60000", max_tokens=200))
        self.assertIn("target sixty second insight", M.pull(self.db, ["youtube:vid_anc:en:False#1@60000"], budget=4000))

        # Stale anchor falls back cleanly to #chunk idx
        self.assertIn("[0:30]", R.read_source(self.db, "youtube:vid_anc:en:False#1@999999", max_tokens=200))

        # Article sha1[:8] anchor survives chunk prepend shift from #1 to #2
        p1 = "Specific cold email deliverability benchmark section one."
        sha_p1 = hashlib.sha1(p1.encode("utf-8")).hexdigest()[:8]
        art_shifted = "New prefix chunk.\n\nCold email list building intro chunk zero.\n\n" + p1
        shifted_art_spans = [
            {"text": "New prefix chunk.", "start_char": 0, "end_char": 17},
            {"text": "Cold email list building intro chunk zero.", "start_char": 19, "end_char": 61},
            {"text": p1, "start_char": 63, "end_char": len(art_shifted)},
        ]
        self.db.execute(
            "UPDATE articles SET text=?, raw_text=?, chunk_spans=? WHERE article_id='art_1'",
            [art_shifted, art_shifted, json.dumps(shifted_art_spans)],
        )
        rs_art = R.read_source(self.db, f"article:art_1#1@{sha_p1}", max_tokens=200)
        self.assertTrue(p1 in rs_art and "New prefix chunk." not in rs_art)
        pull_art = M.pull(self.db, [f"article:art_1#1@{sha_p1}"], budget=4000)
        self.assertIn(p1, pull_art)
        self.assertNotIn("New prefix chunk.", pull_art)


if __name__ == "__main__":
    unittest.main()
