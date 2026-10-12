import unittest
from unittest.mock import patch
import numpy as np
from backend.tweet_intelligence.minilm import MiniLM, model_file
from backend.tweet_intelligence.search import EmbeddingEngine


class MiniLMRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = MiniLM()

    def test_batch_order_normalization_and_unicode_offsets(self):
        texts = ['A different sentence number ' + str(index) for index in range(9)]
        actual = self.model.encode(texts)
        self.assertEqual(actual.shape, (9, 384))
        np.testing.assert_allclose(np.linalg.norm(actual, axis=1), 1, atol=1e-6)
        np.testing.assert_allclose(actual[8], self.model.encode([texts[8]])[0], atol=2e-6)
        self.assertEqual(self.model.encode([]).shape, (0, 384))
        engine = EmbeddingEngine(lazy=True); engine.tokenizer = self.model.tokenizer
        source = ('नमस्ते world 👋 — outreach résumé! ' * 80)
        chunks = engine.chunk_text(source, max_tokens=224, overlap=32)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[-1]['end_char'], len(source.rstrip()))
        for chunk in chunks:
            self.assertEqual(chunk['text'], source[chunk['start_char']:chunk['end_char']])

    def test_cached_file_does_not_request_network(self):
        with patch('backend.tweet_intelligence.minilm.hf_hub_download', return_value='cached') as download:
            self.assertEqual(model_file('tokenizer.json'), 'cached')
            self.assertTrue(download.call_args.kwargs['local_files_only'])
            download.assert_called_once()
