"""Retain typed vectors and full transcript while avoiding nested Python binding."""
import json
import unittest
from unittest.mock import patch

from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner


class TranscriptVectorBinding(unittest.TestCase):
    def test_typed_vectors_bound_as_json_and_parent_preserved(self):
        with DatabaseOwner(':memory:') as db:
            db.init_schema()
            values = [[float(i % 17) / 17 for i in range(384)] for _ in range(2)]
            payload = {'video_id': 'video', 'text': 'Entire transcript source, not a retrieval chunk.',
                       'embeddings': values, 'chunk_spans': [{'start_char': 0, 'end_char': 47}],
                       'model_name': 'test-model'}
            with patch.object(repository, '_execute', wraps=repository._execute) as execute:
                row = repository.upsert_transcript(db, payload)
            binding = execute.call_args_list[0].args[2][12]
            self.assertIsInstance(binding, str)
            self.assertEqual(json.loads(binding), values)
            self.assertEqual(row['text'], payload['text'])
            self.assertEqual(len(row['embeddings']), 2)
            self.assertEqual(len(row['embeddings'][0]), 384)
            for actual, expected in zip(row['embeddings'][0], values[0]):
                self.assertAlmostEqual(actual, expected, places=6)


if __name__ == '__main__':
    unittest.main()
