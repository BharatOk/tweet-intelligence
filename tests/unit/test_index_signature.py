"""Index freshness: a change is either noticed or the index says it is stale.

Two mechanisms live here.

1. Divergence 1 from docs/MERGE-PROPOSAL-llm-index.md, as Littlebird ruled: keep
   the explicit `invalidate("transcripts")` call and add the zip's
   `json_exists(chunk_spans, '$[0].method')` count as a cheap backstop, so a
   re-chunk is noticed even if a future writer forgets to invalidate.

2. The NULL-cutoff loss: an incremental refresh filters `>= max(ts)`. When the
   previous build saw an empty table, that cutoff is NULL, `>= NULL` selects
   nothing, and the new signature is stored anyway - so rows that arrive between
   builds stay invisible until the next full rebuild (30 min). Reproduced in 19 of
   25 trials before the fix; the concurrent-writer test is the gate Littlebird set
   on accepting the per-term signature (divergence 2).
"""
import json
import threading
import unittest

from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.vector_index import VectorIndex


def _payload(video_id: str, text: str, spans) -> dict:
    return {"video_id": video_id, "text": text, "embeddings": [[0.5] * 384],
            "chunk_spans": spans, "model_name": "all-MiniLM-L6-v2"}


class TestRechunkBackstop(unittest.TestCase):
    def test_a_rechunk_is_noticed_without_an_explicit_invalidate(self):
        with DatabaseOwner(":memory:") as db:
            db.init_schema()
            repository.upsert_transcript(db, _payload("v1", "first chunking", [{"start_char": 0, "end_char": 14}]))
            idx = VectorIndex()
            before = idx._signature(db, "transcripts")

            # A semantic re-chunk rewrites chunk_spans and nothing else: no new row,
            # no new timestamp, and no invalidate() call from this writer.
            db.execute("UPDATE transcripts SET chunk_spans = ?",
                       [json.dumps([{"start_char": 0, "end_char": 14, "method": "semantic"}])])
            after = idx._signature(db, "transcripts")

            self.assertNotEqual(before, after)


class TestNoLostWrites(unittest.TestCase):
    def test_a_row_arriving_after_an_empty_build_is_loaded(self):
        with DatabaseOwner(":memory:") as db:
            db.init_schema()
            idx = VectorIndex()
            empty = idx.snapshot(db, max_age=0)
            self.assertEqual(len(empty.chunks), 0)
            self.assertIsNone(idx._sig["tweets"][-1])  # the cutoff that used to lose rows

            repository.upsert_tweet(db, {"tweet_id": "first", "raw_text": "the first post"},
                                    embed_if_missing=False)
            snap = idx.snapshot(db, max_age=0)
            self.assertEqual(len(snap.chunks), 1)
            self.assertIn("tweet:first", snap.by_source)

    def test_a_write_landing_between_signature_reads_is_never_lost(self):
        with DatabaseOwner(":memory:") as db:
            db.init_schema()
            idx = VectorIndex()
            idx.snapshot(db, max_age=0)  # warm the index before the writer starts

            done = threading.Event()

            def writer():
                try:
                    for n in range(20):
                        repository.upsert_tweet(db, {"tweet_id": f"t{n}", "raw_text": f"post {n}"},
                                                embed_if_missing=False)
                finally:
                    done.set()

            thread = threading.Thread(target=writer, name="index-writer")
            thread.start()
            reads = 0
            while not done.is_set():
                idx.snapshot(db, max_age=0)  # each call re-reads every signature term
                reads += 1
            thread.join()

            final = idx.snapshot(db, max_age=0)
            self.assertEqual(len(final.chunks), 20)
            self.assertGreater(reads, 0)


if __name__ == "__main__":
    unittest.main()
