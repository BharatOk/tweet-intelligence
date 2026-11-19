"""A setting that is saved must also be consumed.

The Settings page writes aliases (`channels.*`, `accounts.*`) while the runtime
reads the legacy keys (`youtube.*`, `x.*`). A saved key that no code reads is a
lie in the interface: the user turns something off and nothing changes. These
tests pin the two halves of that contract - the mirror, and the consumer.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.core import archived_live_allowed, shorts_allowed


class TestAliasMirroring(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_consumers_"))
        self.manager = ConfigManager(self.temp_dir / "settings.json")
        self.manager.load_settings()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _both(self, saved, ui_key):
        return saved["channels"][ui_key], saved["youtube"][ui_key]

    def test_include_archived_live_mirrors_in_both_directions(self):
        saved = self.manager.update_settings({"channels": {"include_archived_live": False}})
        self.assertEqual(self._both(saved, "include_archived_live"), (False, False))
        self.assertFalse(self.manager.load_settings()["youtube"]["include_archived_live"])

        saved = self.manager.update_settings({"youtube": {"include_archived_live": True}})
        self.assertEqual(self._both(saved, "include_archived_live"), (True, True))

    def test_every_ui_alias_reaches_the_legacy_key(self):
        saved = self.manager.update_settings({"channels": {
            "preferred_languages": ["de"],
            "include_shorts": False,
            "include_live": False,
            "max_videos_per_channel": 12,
        }})
        self.assertEqual(saved["youtube"]["default_languages"], ["de"])
        self.assertEqual(saved["youtube"]["include_shorts"], False)
        self.assertEqual(saved["youtube"]["include_live"], False)
        self.assertEqual(saved["youtube"]["max_videos_per_channel"], 12)
        self.assertEqual(saved["channels"]["max_videos_per_channel"], 12)

    def test_account_aliases_reach_the_legacy_key(self):
        saved = self.manager.update_settings({"accounts": {
            "expected_x_handle": "@someone",
            "max_posts_per_run": 75,
        }})
        self.assertEqual(saved["x"]["expected_account"], "@someone")
        self.assertEqual(saved["x"]["max_posts_per_run"], 75)
        self.assertEqual(saved["max_posts_per_run"], 75)


class TestPolicyGates(unittest.TestCase):
    def test_archived_live_needs_every_switch_on(self):
        channel_on = {"include_live": True, "include_archived_live": True}
        policy_on = {"include_live": True, "include_archived_live": True}
        self.assertTrue(archived_live_allowed(channel_on, policy_on))

    def test_policy_archived_switch_is_consumed(self):
        channel_on = {"include_live": True, "include_archived_live": True}
        policy_off = {"include_live": True, "include_archived_live": False}
        self.assertFalse(archived_live_allowed(channel_on, policy_off))

    def test_channel_archived_switch_is_consumed(self):
        channel_off = {"include_live": True, "include_archived_live": False}
        policy_on = {"include_live": True, "include_archived_live": True}
        self.assertFalse(archived_live_allowed(channel_off, policy_on))

    def test_policy_live_switch_still_covers_archived_live(self):
        channel_on = {"include_live": True, "include_archived_live": True}
        policy_live_off = {"include_live": False, "include_archived_live": True}
        self.assertFalse(archived_live_allowed(channel_on, policy_live_off))

    def test_missing_keys_default_to_allowed(self):
        self.assertTrue(archived_live_allowed({}, {}))
        self.assertTrue(shorts_allowed({}, {}))

    def test_shorts_needs_both_levels(self):
        self.assertFalse(shorts_allowed({"include_shorts": False}, {}))
        self.assertFalse(shorts_allowed({}, {"include_shorts": False}))
        self.assertTrue(shorts_allowed({"include_shorts": True}, {"include_shorts": True}))


if __name__ == "__main__":
    unittest.main()
