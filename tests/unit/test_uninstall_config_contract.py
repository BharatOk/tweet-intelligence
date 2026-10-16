import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


class UninstallConfigContractTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[2]
        source = (self.root / 'scripts/uninstall.ps1').read_text(encoding='utf-8')
        self.script = re.search(r"\$RemoveConfig=@'\n(.*?)\n'@", source, re.S).group(1)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / "assistant config's.json"

    def invoke(self, prefix=''):
        env = dict(os.environ, PYTHONPATH=str(self.root / 'backend'))
        return subprocess.run([sys.executable, '-c', prefix + self.script, str(self.config)],
                              cwd=self.temp.name, env=env, capture_output=True, text=True, timeout=30)

    def test_removes_only_owned_entry_and_preserves_other_settings(self):
        source = {'theme':'dark','mcpServers':{'tweet-intelligence':{'command':'npx'},'YourMemory':{'command':'memory','env':{'key':'value'}},'other':{'args':['a']}}}
        self.config.write_text(json.dumps(source), encoding='utf-8')
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        del source['mcpServers']['tweet-intelligence']
        self.assertEqual(json.loads(self.config.read_text(encoding='utf-8')), source)

    def test_invalid_configuration_is_unchanged_and_fails(self):
        for original in ['{broken', '[]', '{"mcpServers": "invalid"}']:
            with self.subTest(original=original):
                self.config.write_text(original, encoding='utf-8')
                result = self.invoke()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.config.read_text(encoding='utf-8'), original)

    def test_write_failure_cannot_claim_success(self):
        original = '{"mcpServers": {"tweet-intelligence": {"command":"npx"}, "other":{}}}'
        self.config.write_text(original, encoding='utf-8')
        prefix = "from unittest.mock import patch\npatch('tweet_intelligence.mcp_server.os.replace', side_effect=PermissionError('controlled denial')).start()\n"
        result = self.invoke(prefix)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('removal did not verify', result.stderr)
        self.assertEqual(self.config.read_text(encoding='utf-8'), original)

    def test_absent_entry_preserves_exact_configuration_bytes(self):
        original = '{ "mcpServers": { "other": {} }, "theme": "dark" }'
        self.config.write_text(original, encoding='utf-8')
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.config.read_text(encoding='utf-8'), original)
