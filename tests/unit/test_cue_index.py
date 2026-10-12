"""Cue indexing must preserve existing source offsets without repeated scans."""
import unittest
from backend.tweet_intelligence.search import EmbeddingEngine


class CountedText(str):
    def __new__(cls, value):
        obj = super().__new__(cls, value)
        obj.find_calls = 0
        return obj

    def find(self, *args):
        self.find_calls += 1
        return super().find(*args)


class CharacterTokenizer:
    def __call__(self, text, **kwargs):
        return {'input_ids': list(range(len(text))),
                'offset_mapping': [(i, i + 1) for i in range(len(text))]}


class CueIndexTests(unittest.TestCase):
    def test_cue_positions_are_scanned_once_for_both_chunking_paths(self):
        cues = [{'text':word, 'start_ms':i * 1000, 'end_ms':i * 1000 + 500}
                for i, word in enumerate(['alpha', '', 'alpha', 'missing', 'βeta'] * 80)]
        for tokenizer in (None, CharacterTokenizer()):
            with self.subTest(tokenizer=type(tokenizer).__name__):
                engine = EmbeddingEngine(lazy=True)
                engine.tokenizer = tokenizer
                text = CountedText(' '.join(c['text'] for c in cues if c['text'] != 'missing'))
                chunks = engine.chunk_text(text, cues=cues, max_tokens=20, overlap=5)
                self.assertGreater(len(chunks), 10)
                self.assertEqual(text.find_calls, len(cues))
                # Independent replay of the existing cue-position contract.
                positions, cursor = [], 0
                for cue in cues:
                    found = str(text).find(cue['text'], cursor)
                    start = found if found != -1 else cursor
                    end = start + len(cue['text'])
                    cursor = end if found != -1 else end + 1
                    positions.append((start, end, cue))
                for chunk in chunks:
                    expected = [cue for start, end, cue in positions
                                if end > chunk['start_char'] and start < chunk['end_char']]
                    if expected:
                        self.assertEqual(chunk['start_ms'], min(c['start_ms'] for c in expected))
                        self.assertEqual(chunk['end_ms'], max(c['end_ms'] for c in expected))
                    else:
                        self.assertNotIn('start_ms', chunk)
                        self.assertNotIn('end_ms', chunk)


if __name__ == '__main__':
    unittest.main()
