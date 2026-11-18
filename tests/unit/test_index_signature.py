"""Divergence 1 from docs/MERGE-PROPOSAL-llm-index.md, as Littlebird ruled.

Keep the explicit `invalidate("transcripts")` call and add the zip's
`json_exists(chunk_spans, '$[0].method')` count as a cheap backstop, so a re-chunk
is noticed even if a future writer forgets to invalidate.
"""
import json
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


if __name__ == "__main__":
    unittest.main()
