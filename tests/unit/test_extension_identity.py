"""Installed unpacked identity must survive folder moves and match sole host trust."""
import base64, hashlib, json, unittest
from pathlib import Path

class ExtensionIdentity(unittest.TestCase):
    def test_manifest_identity_is_fixed_and_all_native_guards_match(self):
        root=Path(__file__).resolve().parents[2]
        manifest=json.loads((root/'extension/manifest.json').read_text(encoding='utf-8'))
        seed=base64.b64decode(manifest['key'],validate=True)
        identity=''.join(chr(97+int(c,16)) for c in hashlib.sha256(seed).hexdigest()[:32])
        self.assertEqual(identity,'abcckjflghfoiodbijgppbkfbojalidk')
        origin='chrome-extension://'+identity
        native=json.loads((root/'native_host/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(native['allowed_origins'],[origin+'/'])
        self.assertIn(origin,(root/'backend/tweet_intelligence/core.py').read_text(encoding='utf-8'))
        self.assertIn(origin+'/',(root/'native_host/TweetIntelligenceNativeHost.cs').read_text(encoding='utf-8'))
        self.assertIn(identity,(root/'scripts/install-startup.ps1').read_text(encoding='utf-8'))
