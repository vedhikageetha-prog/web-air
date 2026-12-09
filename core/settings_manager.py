"""Application settings and preferences persistence with strict validation."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


VALID_THEMES = {"light", "dark", "system"}
VALID_KEY_SIZES = {"small", "medium", "large"}
VALID_LAYOUTS = {"alpha", "symbols"}


def default_app_data_dir() -> Path:
    """Return the local user application data directory for AirType."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "AirType"
    return Path.home() / ".airtype"


@dataclass
class AppSettings:
    """Validated user preferences and persistent state for AirType."""

    # Appearance
    theme: str = "system"

    # Editor
    font_family: str = "Segoe UI Variable"
    font_size: int = 13
    line_spacing: float = 1.45
    word_wrap: bool = True

    # Keyboard
    keyboard_visible: bool = True
    key_size: str = "medium"
    keyboard_layout: str = "alpha"
    gesture_input_enabled: bool = True

    # Webcam
    camera_index: int = 0
    tracking_sensitivity: float = 0.55
    gesture_debounce_ms: int = 350
    pinch_sensitivity: float = 0.55
    webcam_preview_visible: bool = True
    camera_permission_granted: bool = False

    # Storage
    autosave_enabled: bool = True
    default_save_dir: str = ""
    last_used_dir: str = ""
    confirm_discard: bool = True

    # User-opened/saved recent files & emoji usage state
    recent_files: list[str] = field(default_factory=list)
    recent_emojis: list[str] = field(default_factory=list)
    emoji_usage: dict[str, int] = field(default_factory=dict)

    # Window geometry (optional persistence)
    window_width: int = 1140
    window_height: int = 780

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> tuple["AppSettings", list[str]]:
        """Build validated AppSettings from a dict, returning warnings for invalid fields."""
        defaults = cls()
        warnings: list[str] = []

        if not isinstance(raw, dict):
            return defaults, ["Settings file root must be a JSON object; restored defaults."]

        def pick_str(key: str, allowed: set[str] | None = None) -> str:
            val = raw.get(key, getattr(defaults, key))
            if not isinstance(val, str):
                warnings.append(f"Invalid type for '{key}'; using default.")
                return getattr(defaults, key)
            if allowed is not None and val not in allowed:
                warnings.append(f"Unsupported value '{val}' for '{key}'; using default.")
                return getattr(defaults, key)
            return val

        def pick_bool(key: str) -> bool:
            val = raw.get(key, getattr(defaults, key))
            if not isinstance(val, bool):
                warnings.append(f"Invalid boolean for '{key}'; using default.")
                return getattr(defaults, key)
            return val

        def pick_int(key: str, minimum: int, maximum: int) -> int:
            val = raw.get(key, getattr(defaults, key))
            if isinstance(val, bool) or not isinstance(val, int):
                warnings.append(f"Invalid integer for '{key}'; using default.")
                return getattr(defaults, key)
            if val < minimum or val > maximum:
                warnings.append(f"Out-of-range value for '{key}'; clamped to [{minimum}, {maximum}].")
                return max(minimum, min(maximum, val))
            return val

        def pick_float(key: str, minimum: float, maximum: float) -> float:
            val = raw.get(key, getattr(defaults, key))
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                warnings.append(f"Invalid number for '{key}'; using default.")
                return getattr(defaults, key)
            fval = float(val)
            if fval < minimum or fval > maximum:
                warnings.append(f"Out-of-range value for '{key}'; clamped to [{minimum}, {maximum}].")
                return max(minimum, min(maximum, fval))
            return round(fval, 2)

        font_family = raw.get("font_family", defaults.font_family)
        if not isinstance(font_family, str) or not font_family.strip():
            if "font_family" in raw:
                warnings.append("Invalid 'font_family'; using default.")
            font_family = defaults.font_family

        default_save_dir = raw.get("default_save_dir", defaults.default_save_dir)
        if not isinstance(default_save_dir, str):
            warnings.append("Invalid 'default_save_dir'; cleared.")
            default_save_dir = ""

        last_used_dir = raw.get("last_used_dir", defaults.last_used_dir)
        if not isinstance(last_used_dir, str):
            last_used_dir = ""

        recent_files_raw = raw.get("recent_files", defaults.recent_files)
        recent_files: list[str] = []
        if isinstance(recent_files_raw, list):
            for item in recent_files_raw[:10]:
                if isinstance(item, str) and item:
                    recent_files.append(item)

        recent_raw = raw.get("recent_emojis", defaults.recent_emojis)
        recent_emojis: list[str] = []
        if isinstance(recent_raw, list):
            for item in recent_raw[:24]:
                if isinstance(item, str) and item:
                    recent_emojis.append(item)
        elif "recent_emojis" in raw:
            warnings.append("Invalid 'recent_emojis'; reset to empty.")

        usage_raw = raw.get("emoji_usage", defaults.emoji_usage)
        emoji_usage: dict[str, int] = {}
        if isinstance(usage_raw, dict):
            for k, v in usage_raw.items():
                if isinstance(k, str) and k and isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                    emoji_usage[k] = v
        elif "emoji_usage" in raw:
            warnings.append("Invalid 'emoji_usage'; reset to empty.")

        settings = cls(
            theme=pick_str("theme", VALID_THEMES),
            font_family=font_family.strip(),
            font_size=pick_int("font_size", 8, 48),
            line_spacing=pick_float("line_spacing", 1.0, 2.5),
            word_wrap=pick_bool("word_wrap"),
            keyboard_visible=pick_bool("keyboard_visible"),
            key_size=pick_str("key_size", VALID_KEY_SIZES),
            keyboard_layout=pick_str("keyboard_layout", VALID_LAYOUTS),
            gesture_input_enabled=pick_bool("gesture_input_enabled"),
            camera_index=pick_int("camera_index", 0, 10),
            tracking_sensitivity=pick_float("tracking_sensitivity", 0.1, 1.0),
            gesture_debounce_ms=pick_int("gesture_debounce_ms", 100, 1200),
            pinch_sensitivity=pick_float("pinch_sensitivity", 0.1, 1.0),
            webcam_preview_visible=pick_bool("webcam_preview_visible"),
            camera_permission_granted=pick_bool("camera_permission_granted"),
            autosave_enabled=pick_bool("autosave_enabled"),
            default_save_dir=default_save_dir,
            last_used_dir=last_used_dir,
            confirm_discard=pick_bool("confirm_discard"),
            recent_files=recent_files,
            recent_emojis=recent_emojis,
            emoji_usage=emoji_usage,
            window_width=pick_int("window_width", 760, 3840),
            window_height=pick_int("window_height", 560, 2160),
        )
        return settings, warnings

    def to_dict(self) -> dict[str, Any]:
        """Serialize settings to a JSON-compatible dictionary."""
        return asdict(self)


class SettingsManager:
    """Manages loading, validating, updating, and saving local JSON settings."""

    def __init__(self, settings_path: Path | None = None) -> None:
        base_dir = default_app_data_dir()
        self.settings_path = settings_path or (base_dir / "settings.json")
        self.settings = AppSettings()
        self.last_warnings: list[str] = []

    def load(self) -> AppSettings:
        """Load settings from JSON, falling back cleanly if missing or corrupted."""
        self.last_warnings = []
        if not self.settings_path.exists():
            self.settings = AppSettings()
            return self.settings

        try:
            content = self.settings_path.read_text(encoding="utf-8")
            raw = json.loads(content)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.last_warnings = [f"Could not read settings ({exc}); using default settings."]
            self.settings = AppSettings()
            return self.settings

        settings, warnings = AppSettings.from_dict(raw)
        self.settings = settings
        self.last_warnings = warnings
        return self.settings

    def save(self, settings: AppSettings | None = None) -> tuple[bool, str | None]:
        """Persist settings atomically to disk. Returns (success, error_message)."""
        if settings is not None:
            self.settings = settings

        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.settings_path.with_suffix(".json.tmp")
            payload = json.dumps(self.settings.to_dict(), indent=2, ensure_ascii=False)
            tmp_path.write_text(payload, encoding="utf-8")
            os.replace(tmp_path, self.settings_path)
            return True, None
        except OSError as exc:
            return False, f"Failed to save settings: {exc}"

    def record_emoji_use(self, emoji: str) -> None:
        """Track recently and frequently used emojis."""
        if not emoji:
            return
        recent = [e for e in self.settings.recent_emojis if e != emoji]
        recent.insert(0, emoji)
        self.settings.recent_emojis = recent[:24]
        self.settings.emoji_usage[emoji] = self.settings.emoji_usage.get(emoji, 0) + 1
        self.save()

    def record_recent_file(self, path: Path | str) -> None:
        """Record a user-opened or user-saved file path and its folder."""
        p_str = str(Path(path))
        recent = [item for item in self.settings.recent_files if item != p_str]
        recent.insert(0, p_str)
        self.settings.recent_files = recent[:8]
        self.settings.last_used_dir = str(Path(path).parent)
        self.save()
