import json
from pathlib import Path
import tempfile
import unittest

from backend.tweet_intelligence.mcp_server import merge_claude_desktop_config


class TestAssistantConfigPreservation(unittest.TestCase):
    def test_invalid_existing_configuration_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'assistant.json'
            for content in ('{broken', '[]', '{"mcpServers": []}'):
                with self.subTest(content=content):
                    path.write_text(content, encoding='utf-8')
                    original = path.read_bytes()
                    with self.assertRaises(ValueError):
                        merge_claude_desktop_config(path)
                    self.assertEqual(path.read_bytes(), original)
                    self.assertFalse(path.with_suffix('.tmp').exists())

    def test_repeat_merge_preserves_every_other_entry_and_top_level_setting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Bharat's assistant.json"
            original = {'preferences': {'theme': 'dark'}, 'mcpServers': {
                'YourMemory': {'command': 'memory', 'args': ['3000'], 'env': {'MODE': 'local'}},
                'other': {'url': 'http://127.0.0.1:9999'},
            }}
            path.write_text(json.dumps(original), encoding='utf-8')
            first = merge_claude_desktop_config(path)
            second = merge_claude_desktop_config(path)
            self.assertEqual(first, second)
            self.assertEqual(second['preferences'], original['preferences'])
            for name, value in original['mcpServers'].items():
                self.assertEqual(second['mcpServers'][name], value)
