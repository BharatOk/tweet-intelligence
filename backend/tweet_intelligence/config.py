"""Configuration management for Tweet Intelligence.

Handles atomic settings JSON read/write using temporary files and os.replace,
ensuring thread-safety and durability for pre-attempt automatic date persistence.
"""

from copy import deepcopy
from .paths import DATA_DIR
try:
    from .llm import DEFAULT_LLM_SETTINGS
except ImportError:  # pragma: no cover
    DEFAULT_LLM_SETTINGS = {}
import json
import os
import shutil
from datetime import datetime, timezone as utc_timezone
from pathlib import Path
import re
import tempfile
import threading
from typing import Any, Dict, Optional
from pytz import timezone, UnknownTimeZoneError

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
        "build_mode": True,
        "build_target_items": 3000,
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
    "author_weights": {},
    "llm": DEFAULT_LLM_SETTINGS,
}


def _deep_merge(target: Dict[str, Any], source: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge source into target."""
    for key, value in source.items():
        if key in target and isinstance(target[key], dict) and isinstance(value, dict):
            _deep_merge(target[key], value)
        else:
            target[key] = value
    return target


def _schedule_time_parts(value: Any, fallback: str) -> tuple[int, int]:
    """Parse an HH:MM schedule value, returning fallback parts when invalid."""
    try:
        hour_str, minute_str = str(value).split(":", 1)
        hour, minute = int(hour_str), int(minute_str)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute
    except (TypeError, ValueError):
        pass
    fallback_hour, fallback_minute = fallback.split(":", 1)
    return int(fallback_hour), int(fallback_minute)


def _format_schedule_time(hour: Any, minute: Any, fallback: str) -> str:
    fallback_hour, fallback_minute = _schedule_time_parts(fallback, "09:00")
    try:
        hour_value = int(hour)
    except (TypeError, ValueError):
        hour_value = fallback_hour
    try:
        minute_value = int(minute)
    except (TypeError, ValueError):
        minute_value = fallback_minute
    if not 0 <= hour_value <= 23 or not 0 <= minute_value <= 59:
        return f"{fallback_hour:02d}:{fallback_minute:02d}"
    return f"{hour_value:02d}:{minute_value:02d}"


def _validate_schedule_updates(updates: Dict[str, Any]) -> None:
    """Reject invalid explicit schedule inputs before ConfigManager persists them."""
    if "schedule" not in updates:
        return
    source = updates["schedule"]
    if not isinstance(source, dict):
        raise ValueError("schedule must be a JSON object.")
    for key in ("timezone", "time_zone"):
        if key not in source:
            continue
        value = source[key]
        try:
            if not isinstance(value, str) or not value:
                raise ValueError()
            timezone(value)
        except (ValueError, UnknownTimeZoneError):
            raise ValueError(f"schedule.{key} must be a valid IANA timezone, such as America/New_York.") from None
    for key in ("x_time", "youtube_time"):
        if key not in source:
            continue
        value = source[key]
        if not isinstance(value, str) or re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value) is None:
            raise ValueError(f"schedule.{key} must be a valid HH:MM time from 00:00 to 23:59.")

    for key, maximum in (("local_hour", 23), ("local_minute", 59)):
        if key not in source:
            continue
        value = source[key]
        if isinstance(value, bool):
            raise ValueError(f"schedule.{key} must be an integer from 0 to {maximum}.")
        if isinstance(value, int):
            number = value
        elif isinstance(value, str) and value.isdigit():
            number = int(value)
        else:
            raise ValueError(f"schedule.{key} must be an integer from 0 to {maximum}.")
        if not 0 <= number <= maximum:
            raise ValueError(f"schedule.{key} must be an integer from 0 to {maximum}.")


def _normalize_schedule(settings: Dict[str, Any], source: Dict[str, Any], *, updating: bool) -> None:
    """Synchronize Settings UI aliases with the scheduler's canonical fields.

    New callers use x_time/youtube_time/time_zone. Older Settings clients send
    local_hour/local_minute/time_zone for one shared time; keep that input
    mapping to X only so YouTube's independent schedule is preserved.
    """
    schedule = settings.setdefault("schedule", {})
    if not isinstance(schedule, dict):
        schedule = settings["schedule"] = deepcopy(DEFAULT_SETTINGS["schedule"])
    incoming = source if isinstance(source, dict) else {}

    # The old Settings UI exposed only local_hour/local_minute. On load, those
    # persisted aliases represent its X time even when an old x_time default
    # is also present. On update, an explicit canonical x_time wins.
    if updating and "x_time" in incoming:
        x_time = incoming["x_time"]
    elif "local_hour" in incoming or "local_minute" in incoming:
        current_hour, current_minute = _schedule_time_parts(
            schedule.get("x_time", DEFAULT_SETTINGS["schedule"]["x_time"]),
            DEFAULT_SETTINGS["schedule"]["x_time"],
        )
        x_time = _format_schedule_time(
            incoming.get("local_hour", current_hour),
            incoming.get("local_minute", current_minute),
            schedule.get("x_time", DEFAULT_SETTINGS["schedule"]["x_time"]),
        )
    elif "x_time" in incoming:
        x_time = incoming["x_time"]
    else:
        x_time = schedule.get("x_time", DEFAULT_SETTINGS["schedule"]["x_time"])

    youtube_time = incoming.get(
        "youtube_time", schedule.get("youtube_time", DEFAULT_SETTINGS["schedule"]["youtube_time"])
    )
    if "time_zone" in incoming:
        timezone_name = incoming["time_zone"]
    elif "timezone" in incoming:
        timezone_name = incoming["timezone"]
    else:
        timezone_name = schedule.get(
            "timezone", schedule.get("time_zone", DEFAULT_SETTINGS["schedule"]["timezone"])
        )

    if "automatic_enabled" in incoming:
        automatic_enabled = incoming["automatic_enabled"]
    elif "enabled" in incoming:
        automatic_enabled = incoming["enabled"]
    else:
        automatic_enabled = schedule.get(
            "automatic_enabled", schedule.get("enabled", DEFAULT_SETTINGS["schedule"]["automatic_enabled"])
        )

    # Canonical fields are what runtime readers consume. Keep aliases coherent
    # for old extension builds and old settings documents.
    schedule["x_time"] = x_time
    schedule["youtube_time"] = youtube_time
    schedule["timezone"] = timezone_name
    schedule["automatic_enabled"] = automatic_enabled
    schedule["local_hour"], schedule["local_minute"] = _schedule_time_parts(x_time, "09:00")
    schedule["time_zone"] = timezone_name
    schedule["enabled"] = automatic_enabled


class ConfigManager:
    """Thread-safe, atomic configuration manager for Tweet Intelligence."""

    def __init__(self, config_path: Optional[Path | str] = None):
        if config_path is None:
            self.config_path = DATA_DIR / "settings.json"
        else:
            self.config_path = Path(config_path)
        self._lock = threading.Lock()
        self._cache_stat: Optional[tuple[int, int]] = None
        self._cached_effective: Optional[Dict[str, Any]] = None

    def get_settings_path(self) -> Path:
        return self.config_path

    def _read_existing(self) -> Optional[Dict[str, Any]]:
        """Unreadable files raise; preserve corrupt bytes before any replacement."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except (ValueError, UnicodeError):
            data = None
        if isinstance(data, dict):
            return data
        stamp = datetime.now(utc_timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
        # A failed quarantine must prevent overwriting the only original.
        shutil.copy2(self.config_path, self.config_path.with_name(f'{self.config_path.name}.corrupt-{stamp}'))
        return None

    def _existing_or_defaults(self) -> Dict[str, Any]:
        try:
            data = self._read_existing()
        except FileNotFoundError:
            return deepcopy(DEFAULT_SETTINGS)
        if data is not None:
            return data
        settings = deepcopy(DEFAULT_SETTINGS)
        # Unknown consumed dates must not authorize another automatic run.
        settings['schedule']['automatic_enabled'] = False
        return settings

    def _effective(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """The settings a client sees: stored values over the shipped defaults.

        Both GET and PUT return this, so a client can rely on one shape. PUT used
        to return the raw stored document, which omits every default-only key -
        the llm `layers` prompts among them - and the interface crashed rendering
        the settings page it had just saved.
        """
        merged = deepcopy(DEFAULT_SETTINGS)
        _deep_merge(merged, data)
        _normalize_schedule(merged, data.get("schedule", {}), updating=False)
        return merged

    def load_settings(self) -> Dict[str, Any]:
        """Load settings from JSON file (cached by mtime_ns + size).

        If the file does not exist, writes DEFAULT_SETTINGS atomically and returns a copy.
        Missing default keys are merged into the loaded settings.
        """
        with self._lock:
            try:
                st = os.stat(self.config_path)
                sig = (st.st_mtime_ns, st.st_size)
                if self._cache_stat == sig and self._cached_effective is not None:
                    return deepcopy(self._cached_effective)
            except FileNotFoundError:
                sig = None
            try:
                data = self._read_existing()
            except FileNotFoundError:
                settings = deepcopy(DEFAULT_SETTINGS)
                self._write_atomic(settings)
                try:
                    st = os.stat(self.config_path)
                    self._cache_stat = (st.st_mtime_ns, st.st_size)
                except OSError:
                    self._cache_stat = None
                self._cached_effective = deepcopy(settings)
                return settings
            if data is None:
                data = deepcopy(DEFAULT_SETTINGS)
                data['schedule']['automatic_enabled'] = False
                self._write_atomic(data)

            eff = self._effective(data)
            try:
                st = os.stat(self.config_path)
                self._cache_stat = (st.st_mtime_ns, st.st_size)
            except OSError:
                self._cache_stat = None
            self._cached_effective = deepcopy(eff)
            return eff

    def save_settings(self, settings: Dict[str, Any]) -> None:
        """Atomically persist settings dictionary to JSON file."""
        with self._lock:
            self._write_atomic(settings)

    def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Atomically update and return current settings."""
        _validate_schedule_updates(updates)
        with self._lock:
            current = self._existing_or_defaults()

            # Upgrade persisted UI aliases before merging a partial update. This
            # keeps old local_* settings effective without replacing YT's time.
            _normalize_schedule(current, current.get("schedule", {}), updating=False)

            _deep_merge(current, updates)
            if "author_weights" in updates and isinstance(updates["author_weights"], dict):
                current["author_weights"] = deepcopy(updates["author_weights"])
            _normalize_schedule(current, updates.get("schedule", {}), updating=True)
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
                ("include_archived_live", "include_archived_live"),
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
            return self._effective(current)

    def record_automatic_attempt(self, source: str, calendar_date: str) -> None:
        """Record pre-attempt date for source ('x' or 'youtube') atomically."""
        if source not in ("x", "youtube"):
            raise ValueError(f"Invalid source '{source}': expected 'x' or 'youtube'")

        with self._lock:
            settings = self._existing_or_defaults()

            if source not in settings or not isinstance(settings[source], dict):
                settings[source] = deepcopy(DEFAULT_SETTINGS.get(source, {}))

            settings[source]["last_automatic_date"] = calendar_date
            self._write_atomic(settings)

    def _write_atomic(self, settings: Dict[str, Any]) -> None:
        """Write settings using temporary file + flush + fsync + os.replace."""
        self._cache_stat = None
        self._cached_effective = None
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
