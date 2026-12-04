"""User settings and window geometry — `%APPDATA%\\Emporium\\settings.json`.

The desktop app keeps four things outside the campaign save: the theme, the language,
the autosave interval and the portrait quality, plus the last window geometry. They
used to live in `EmporiumApp.settings` (memory only), so every restart lost them.

This module owns the file: one JSON object, atomic write, tolerant read. A broken or
missing file yields the defaults instead of an exception — a corrupted settings file
must never keep the game from starting.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

APP_DIR_NAME = "Emporium"

PORTRAIT_QUALITIES = ("мини", "средне", "полный")
THEMES = ("dark", "light")
LANGUAGES = ("ru", "en")


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = Path(base) / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return app_data_dir() / "settings.json"


def window_path() -> Path:
    return app_data_dir() / "window.json"


@dataclass
class Settings:
    """Everything the Settings tab edits. Defaults are the shipped configuration."""

    theme: str = "dark"
    language: str = "ru"
    autosave: bool = True
    autosave_every_weeks: int = 1
    portrait_quality: str = "средне"
    sidebar_collapsed: bool = False
    show_week_report: bool = True
    updated_at: float = field(default_factory=time.time)

    def normalized(self) -> "Settings":
        """Clamp every field to a known value; unknown strings fall back to default."""
        theme = self.theme if self.theme in THEMES else "dark"
        language = self.language if self.language in LANGUAGES else "ru"
        quality = self.portrait_quality if self.portrait_quality in PORTRAIT_QUALITIES else "средне"
        weeks = self.autosave_every_weeks if 1 <= int(self.autosave_every_weeks) <= 52 else 1
        return Settings(
            theme=theme,
            language=language,
            autosave=bool(self.autosave),
            autosave_every_weeks=int(weeks),
            portrait_quality=quality,
            sidebar_collapsed=bool(self.sidebar_collapsed),
            show_week_report=bool(self.show_week_report),
            updated_at=float(self.updated_at),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self.normalized())

    @classmethod
    def from_dict(cls, data: Any) -> "Settings":
        if not isinstance(data, dict):
            return cls()
        known = {field_name for field_name in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{key: value for key, value in data.items() if key in known}).normalized()


@dataclass
class WindowState:
    """Last window geometry, remembered across restarts."""

    width: int = 1440
    height: int = 900
    x: int | None = None
    y: int | None = None
    maximized: bool = False

    def normalized(self) -> "WindowState":
        return WindowState(
            width=max(1120, min(7680, int(self.width or 1440))),
            height=max(720, min(4320, int(self.height or 900))),
            x=None if self.x is None else int(self.x),
            y=None if self.y is None else int(self.y),
            maximized=bool(self.maximized),
        )

    def geometry(self) -> str:
        """`tkinter` geometry string: `WxH+X+Y` (or `WxH` when the position is unknown)."""
        state = self.normalized()
        if state.x is None or state.y is None:
            return f"{state.width}x{state.height}"
        return f"{state.width}x{state.height}+{state.x}+{state.y}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self.normalized())

    @classmethod
    def from_dict(cls, data: Any) -> "WindowState":
        if not isinstance(data, dict):
            return cls()
        known = {field_name for field_name in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        try:
            return cls(**{key: value for key, value in data.items() if key in known}).normalized()
        except (TypeError, ValueError):
            return cls()


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_json(path: Path, payload: Any) -> bool:
    """Atomic write: `.tmp` then replace, so a crash never truncates the file."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def load_settings() -> Settings:
    return Settings.from_dict(_read_json(settings_path()))


def save_settings(settings: Settings) -> bool:
    settings.updated_at = time.time()
    return _write_json(settings_path(), settings.to_dict())


def load_window() -> WindowState:
    return WindowState.from_dict(_read_json(window_path()))


def save_window(state: WindowState) -> bool:
    return _write_json(window_path(), state.to_dict())
