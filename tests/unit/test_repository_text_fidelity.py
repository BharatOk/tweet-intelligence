"""Source prose must survive repository projection, even when it is valid JSON."""
from pathlib import Path
import unittest
from unittest.mock import patch

import duckdb

from backend.tweet_intelligence import repository as repo


class RepositoryTextFidelityTests(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect(":memory:")
        schema = Path(repo.__file__).parent / "sql" / "schema.sql"
        self.db.execute(schema.read_text(encoding="utf-8"))
        self.encoder = patch(
            "backend.tweet_intelligence.search.generate_content_embeddings",
            return_value=([[1.0] + [0.0] * 383], [{"start_char": 0, "end_char": 1}], "all-MiniLM-L6-v2"),
        )
        self.encoder.start()
        self.addCleanup(self.encoder.stop)
        self.addCleanup(self.db.close)

    def test_literal_json_prose_round_trips_across_all_eight_tables(self):
        # Both valid JSON and ordinary prose are legitimate source content.
        for i, prose in enumerate(['{"message":"नमस्ते 👋"}', '["first", "second"]', '  {"spacing": true}', '[not JSON]']):
            with self.subTest(prose=prose):
                author = repo.upsert_author(self.db, {"author_id": f"a{i}", "platform": "x", "name": prose, "aliases": [prose]})
                tweet = repo.upsert_tweet(self.db, {"tweet_id": f"t{i}", "raw_text": prose, "clean_text": prose, "author_name": prose,
                    "content_state": "complete", "media": [{"alt": prose}], "links": [prose]})
                thread = repo.upsert_thread(self.db, {"thread_id": f"th{i}", "root_tweet_id": f"t{i}", "tweet_ids": [f"t{i}"],
                    "members": [{"tweet_id": f"t{i}", "text": prose}], "coverage": {"note": prose}, "coverage_state": "complete"})
                article = repo.upsert_article(self.db, {"article_id": f"ar{i}", "title": prose, "raw_text": prose, "text": prose,
                    "content_state": "complete", "blocks": [{"type": "paragraph", "text": prose}]})
                channel = repo.upsert_channel(self.db, {"channel_id": f"c{i}", "name": prose, "rss_url": f"https://example.test/{i}", "preferred_languages": ["en"]})
                video = repo.upsert_video(self.db, {"video_id": f"v{i}", "channel_id": f"c{i}", "url": f"https://www.youtube.com/watch?v=v{i}", "title": prose, "description": prose})
                cues = [{"text": prose, "start_ms": 0, "duration_ms": 1000}]
                transcript = repo.upsert_transcript(self.db, {"video_id": f"v{i}", "language": "en", "is_generated": False,
                    "text": prose, "cues": cues, "raw_cues": cues, "content_state": "complete"})
                run = repo.create_run(self.db, f"r{i}", "x", "manual", stop_reason=prose, counts={"new": i}, coverage={"note": prose})
                for record, fields in [(author, ["name"]), (tweet, ["raw_text", "clean_text", "author_name"]),
                        (article, ["title", "raw_text", "text"]), (channel, ["name"]), (video, ["title", "description"]),
                        (transcript, ["text"]), (run, ["stop_reason"])]:
                    for field in fields:
                        self.assertIsInstance(record[field], str, field)
                        self.assertEqual(record[field], prose)
                self.assertEqual(author["aliases"], [prose])
                self.assertEqual(tweet["media"], [{"alt": prose}])
                self.assertEqual(thread["members"][0]["text"], prose)
                self.assertEqual(thread["coverage"], {"note": prose})
                self.assertEqual(article["blocks"][0]["text"], prose)
                self.assertEqual(channel["preferred_languages"], ["en"])
                self.assertEqual(transcript["cues"], cues)
                self.assertEqual(transcript["raw_cues"], cues)
                self.assertEqual(run["counts"], {"new": i})
                self.assertEqual(repo.get_transcript(self.db, f"v{i}", include_embeddings=False)["text"], prose)
                self.assertEqual(next(c for c in repo.list_channels(self.db) if c["channel_id"] == f"c{i}")["name"], prose)

    def test_json_decoder_matches_schema_and_preserves_non_json_fields(self):
        columns = self.db.execute("SELECT DISTINCT column_name FROM information_schema.columns WHERE data_type = 'JSON'").fetchall()
        names = [name for name, in columns]
        values = ['  {"nested": ["unchanged"]}'] * len(names)
        result = repo._row_to_dict(names + ["raw_text", "name", "content_error"], values + ['[1,2]', '{}', '{"error":true}'])
        for name in names:
            self.assertEqual(result[name], {"nested": ["unchanged"]}, name)
        self.assertEqual(result["raw_text"], '[1,2]')
        self.assertEqual(result["name"], '{}')
        self.assertEqual(result["content_error"], '{"error":true}')
        self.assertIsNone(repo._row_to_dict([], None))
        self.assertEqual(repo._row_to_dict(["coverage"], ("not JSON",)), {"coverage": "not JSON"})
        self.assertEqual(repo._row_to_dict(["coverage"], ({"already": "decoded"},)), {"coverage": {"already": "decoded"}})


if __name__ == "__main__":
    unittest.main()
