"""Configuration management for Tweet Intelligence.

Handles atomic settings JSON read/write using temporary files and os.replace,
ensuring thread-safety and durability for pre-attempt automatic date persistence.
"""

from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import threading
from typing import Any, Dict, Optional

DEFAULT_SETTINGS: Dict[str, Any] = {
    "schedule": {
        "x_time": "09:00",
        "youtube_time": "09:30",
        "timezone": "America/New_York",
        "automatic_enabled": True,
    },
    "x": {
        "expected_account": "@OverTimeBharat",
        "background_policy": "visible_on_demand",
        "last_automatic_date": None,
        "max_posts_per_run": 200,
    },
    "youtube": {
        "last_automatic_date": None,
        "default_languages": ["en"],
        "include_shorts": True,
        "include_live": True,
        "include_archived_live": True,
        "max_videos_per_channel": 50,
    },
    "storage": {
        "data_dir": "data",
        "max_backups": 7,
    },
    "accounts": {
        "expected_x_handle": "@OverTimeBharat",
        "background_policy": "visible_on_demand",
        "max_posts_per_run": 200,
    },
    "channels": {
        "auto_discovery_days": 7,
        "preferred_languages": ["en"],
        "include_shorts": True,
        "include_live": True,
        "max_videos_per_channel": 50,
    },
    "max_posts_per_run": 200,
    "max_videos_per_channel": 50,
}


def _deep_merge(target: Dict[str, Any], source: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge source into target."""
    for key, value in source.items():
        if key in target and isinstance(target[key], dict) and isinstance(value, dict):
            _deep_merge(target[key], value)
        else:
            target[key] = value
    return target


class ConfigManager:
    """Thread-safe, atomic configuration manager for Tweet Intelligence."""

    def __init__(self, config_path: Optional[Path | str] = None):
        if config_path is None:
            self.config_path = Path("data") / "settings.json"
        else:
            self.config_path = Path(config_path)
        self._lock = threading.Lock()

    def get_settings_path(self) -> Path:
        return self.config_path

    def load_settings(self) -> Dict[str, Any]:
        """Load settings from JSON file.

        If the file does not exist, writes DEFAULT_SETTINGS atomically and returns a copy.
        Missing default keys are merged into the loaded settings.
        """
        with self._lock:
            if not self.config_path.exists():
                settings = deepcopy(DEFAULT_SETTINGS)
                self._write_atomic(settings)
                return settings

            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                # If corrupted or partial read, fall back to defaults
                settings = deepcopy(DEFAULT_SETTINGS)
                self._write_atomic(settings)
                return settings

            merged = deepcopy(DEFAULT_SETTINGS)
            _deep_merge(merged, data)
            return merged

    def save_settings(self, settings: Dict[str, Any]) -> None:
        """Atomically persist settings dictionary to JSON file."""
        with self._lock:
            self._write_atomic(settings)

    def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Atomically update and return current settings."""
        with self._lock:
            if self.config_path.exists():
                try:
                    with open(self.config_path, "r", encoding="utf-8") as f:
                        current = json.load(f)
                except Exception:
                    current = deepcopy(DEFAULT_SETTINGS)
            else:
                current = deepcopy(DEFAULT_SETTINGS)

            _deep_merge(current, updates)
            # SettingsView edits the accounts/channels names, while older
            # consumers and stored configurations still use x/youtube names.
            # Resolve aliases from the explicitly updated side so stale copies
            # from a previous save cannot win after the deep merge above.
            accounts_update = updates.get("accounts")
            x_update = updates.get("x")
            for ui_key, legacy_key in (
                ("expected_x_handle", "expected_account"),
                ("background_policy", "background_policy"),
                ("max_posts_per_run", "max_posts_per_run"),
            ):
                if isinstance(accounts_update, dict) and ui_key in accounts_update:
                    value = accounts_update[ui_key]
                elif isinstance(x_update, dict) and legacy_key in x_update:
                    value = x_update[legacy_key]
                elif ui_key == "max_posts_per_run" and "max_posts_per_run" in updates:
                    value = updates["max_posts_per_run"]
                else:
                    continue
                current.setdefault("accounts", {})[ui_key] = value
                current.setdefault("x", {})[legacy_key] = value
                if ui_key == "max_posts_per_run":
                    current["max_posts_per_run"] = value

            channels_update = updates.get("channels")
            youtube_update = updates.get("youtube")
            for ui_key, legacy_key in (
                ("preferred_languages", "default_languages"),
                ("include_shorts", "include_shorts"),
                ("include_live", "include_live"),
                ("max_videos_per_channel", "max_videos_per_channel"),
            ):
                if isinstance(channels_update, dict) and ui_key in channels_update:
                    value = channels_update[ui_key]
                elif isinstance(youtube_update, dict) and legacy_key in youtube_update:
                    value = youtube_update[legacy_key]
                elif ui_key == "max_videos_per_channel" and "max_videos_per_channel" in updates:
                    value = updates["max_videos_per_channel"]
                else:
                    continue
                current.setdefault("channels", {})[ui_key] = value
                current.setdefault("youtube", {})[legacy_key] = value
                if ui_key == "max_videos_per_channel":
                    current["max_videos_per_channel"] = value
            self._write_atomic(current)
            return current

    def record_automatic_attempt(self, source: str, calendar_date: str) -> None:
        """Record pre-attempt date for source ('x' or 'youtube') atomically."""
        if source not in ("x", "youtube"):
            raise ValueError(f"Invalid source '{source}': expected 'x' or 'youtube'")

        with self._lock:
            if self.config_path.exists():
                try:
                    with open(self.config_path, "r", encoding="utf-8") as f:
                        settings = json.load(f)
                except Exception:
                    settings = deepcopy(DEFAULT_SETTINGS)
            else:
                settings = deepcopy(DEFAULT_SETTINGS)

            if source not in settings or not isinstance(settings[source], dict):
                settings[source] = deepcopy(DEFAULT_SETTINGS.get(source, {}))

            settings[source]["last_automatic_date"] = calendar_date
            self._write_atomic(settings)

    def _write_atomic(self, settings: Dict[str, Any]) -> None:
        """Write settings using temporary file + flush + fsync + os.replace."""
        parent_dir = self.config_path.parent
        parent_dir.mkdir(parents=True, exist_ok=True)

        prefix = f".tmp_{self.config_path.stem}_"
        temp_file = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=parent_dir,
            prefix=prefix,
            suffix=".tmp",
            delete=False,
        )
        temp_path = Path(temp_file.name)
        try:
            json.dump(settings, temp_file, indent=2, ensure_ascii=False)
            temp_file.flush()
            os.fsync(temp_file.fileno())
            temp_file.close()

            # Atomically replace destination file
            os.replace(temp_path, self.config_path)
        except Exception:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            raise


# Module-level singletons and helpers
_default_manager: Optional[ConfigManager] = None
_default_manager_lock = threading.Lock()


def get_config_manager(config_path: Optional[Path | str] = None) -> ConfigManager:
    """Get or create ConfigManager instance."""
    global _default_manager
    if config_path is not None:
        return ConfigManager(config_path)
    with _default_manager_lock:
        if _default_manager is None:
            _default_manager = ConfigManager()
        return _default_manager


def load_settings(config_path: Optional[Path | str] = None) -> Dict[str, Any]:
    """Load settings from configuration file."""
    return get_config_manager(config_path).load_settings()


def save_settings(settings: Dict[str, Any], config_path: Optional[Path | str] = None) -> None:
    """Save settings to configuration file atomically."""
    get_config_manager(config_path).save_settings(settings)


def record_automatic_attempt(source: str, calendar_date: str, config_path: Optional[Path | str] = None) -> None:
    """Record pre-attempt date for source ('x' or 'youtube') atomically."""
    get_config_manager(config_path).record_automatic_attempt(source, calendar_date)
