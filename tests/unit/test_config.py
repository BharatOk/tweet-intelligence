"""Unit tests for configuration management in Tweet Intelligence."""

import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest

from backend.tweet_intelligence.config import (
    DEFAULT_SETTINGS,
    ConfigManager,
    load_settings,
    record_automatic_attempt,
    save_settings,
)


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_ti_config_"))
        self.config_path = self.temp_dir / "settings.json"
        self.manager = ConfigManager(self.config_path)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_settings_structure(self):
        """Verify defaults are loaded and written when config file does not exist."""
        self.assertFalse(self.config_path.exists())
        settings = self.manager.load_settings()
        self.assertTrue(self.config_path.exists())

        # Check schedule
        self.assertEqual(settings["schedule"]["x_time"], "09:00")
        self.assertEqual(settings["schedule"]["youtube_time"], "09:30")
        self.assertEqual(settings["schedule"]["timezone"], "America/New_York")
        self.assertTrue(settings["schedule"]["automatic_enabled"])

        # Check x
        self.assertEqual(settings["x"]["expected_account"], "@OverTimeBharat")
        self.assertEqual(settings["x"]["background_policy"], "visible_on_demand")
        self.assertIsNone(settings["x"]["last_automatic_date"])

        # Check youtube
        self.assertIsNone(settings["youtube"]["last_automatic_date"])
        self.assertEqual(settings["youtube"]["default_languages"], ["en"])
        self.assertTrue(settings["youtube"]["include_shorts"])
        self.assertTrue(settings["youtube"]["include_live"])
        self.assertTrue(settings["youtube"]["include_archived_live"])

        # Check storage
        self.assertEqual(settings["storage"]["data_dir"], "data")
        self.assertEqual(settings["storage"]["max_backups"], 7)

    def test_atomic_save_and_read(self):
        """Verify save_settings updates file atomically and temporary files are cleaned up."""
        settings = self.manager.load_settings()
        settings["schedule"]["x_time"] = "10:15"
        settings["storage"]["max_backups"] = 14

        self.manager.save_settings(settings)

        # Reload from disk
        reloaded = self.manager.load_settings()
        self.assertEqual(reloaded["schedule"]["x_time"], "10:15")
        self.assertEqual(reloaded["storage"]["max_backups"], 14)

        # Ensure no leftover temp files
        temp_files = list(self.temp_dir.glob(".tmp_*"))
        self.assertEqual(len(temp_files), 0)

    def test_record_automatic_attempt(self):
        """Verify pre-attempt date persistence for both x and youtube."""
        self.manager.record_automatic_attempt("x", "2026-09-18")
        settings = self.manager.load_settings()
        self.assertEqual(settings["x"]["last_automatic_date"], "2026-09-18")
        self.assertIsNone(settings["youtube"]["last_automatic_date"])

        self.manager.record_automatic_attempt("youtube", "2026-09-18")
        settings = self.manager.load_settings()
        self.assertEqual(settings["youtube"]["last_automatic_date"], "2026-09-18")
        self.assertEqual(settings["x"]["last_automatic_date"], "2026-09-18")

        # Invalid source should raise ValueError
        with self.assertRaises(ValueError):
            self.manager.record_automatic_attempt("invalid_source", "2026-09-18")

    def test_concurrent_recording(self):
        """Verify thread-safety when multiple threads record attempts or update settings."""
        errors = []

        def worker(thread_idx: int):
            try:
                date_str = f"2026-09-{10 + thread_idx:02d}"
                source = "x" if thread_idx % 2 == 0 else "youtube"
                self.manager.record_automatic_attempt(source, date_str)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0)
        settings = self.manager.load_settings()
        self.assertIsNotNone(settings["x"]["last_automatic_date"])
        self.assertIsNotNone(settings["youtube"]["last_automatic_date"])

    def test_corrupted_file_recovery(self):
        """Verify recovery to defaults if settings file contains corrupted JSON."""
        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write("{corrupted json...")

        settings = self.manager.load_settings()
        self.assertEqual(settings["schedule"]["x_time"], "09:00")
        self.assertEqual(settings["x"]["expected_account"], "@OverTimeBharat")

    def test_invalid_timezone_update_preserves_settings_file(self):
        self.manager.load_settings()
        original = self.config_path.read_bytes()
        for key in ("timezone", "time_zone"):
            for value in ("Invalid/Zone", "", None, 42, "../UTC"):
                with self.subTest(key=key, value=value):
                    with self.assertRaisesRegex(ValueError, "IANA timezone"):
                        self.manager.update_settings({"schedule": {key: value}})
                    self.assertEqual(self.config_path.read_bytes(), original)
        updated = self.manager.update_settings({"schedule": {"time_zone": "UTC"}})
        self.assertEqual(updated["schedule"]["timezone"], "UTC")
        self.assertEqual(updated["schedule"]["time_zone"], "UTC")

    def test_update_returns_the_same_shape_as_load(self):
        """PUT must return exactly what GET returns, shipped defaults included.

        The interface writes the PUT response straight back into its own state.
        While PUT returned the raw stored document, every default-only key was
        missing from it - the llm `layers` prompts among them - so saving the
        settings page crashed the page it had just saved.
        """
        self.manager.load_settings()
        saved = self.manager.update_settings({"channels": {"include_live": False}})
        loaded = self.manager.load_settings()
        self.assertEqual(saved, loaded)
        self.assertIn("layers", saved["llm"])
        self.assertEqual(sorted(saved["llm"]["layers"]), sorted(loaded["llm"]["layers"]))


if __name__ == "__main__":
    unittest.main()
