"""Writable storage for the Android build.

`emporium_core.project.desktop.service` resolves its save folder from the
``APPDATA`` environment variable (``%APPDATA%\\Emporium\\saves`` on Windows).
Android has no ``APPDATA`` and the home directory is not writable, so the
variable is pointed at the app's private files directory before the service is
imported for the first time.

On a desktop (development) the platform default is left untouched unless
``EMPORIUM_APP_DATA`` is set, so the mobile client and the Tk client share saves.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def is_android() -> bool:
    """True inside a python-for-android build."""
    return bool(os.environ.get("ANDROID_ARGUMENT")) or sys.platform == "android"


def _android_private_dir() -> Path | None:
    """The app-private files directory, or None when the bridge is missing."""
    try:
        from android.storage import app_storage_path  # type: ignore[import-not-found]

        return Path(app_storage_path())
    except Exception:
        pass
    private = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH")
    return Path(private) if private else None


def app_data_root() -> Path:
    """Folder that contains the ``Emporium`` save directory."""
    override = os.environ.get("EMPORIUM_APP_DATA")
    if override:
        return Path(override)
    if is_android():
        private = _android_private_dir()
        if private is not None:
            return private
        return Path("/data/data/org.emporium.emporium/files")
    return Path(os.environ.get("APPDATA") or Path.home())


def prepare_storage() -> Path:
    """Make the save folder writable and export it as APPDATA. Idempotent."""
    root = app_data_root()
    try:
        (root / "Emporium" / "saves").mkdir(parents=True, exist_ok=True)
    except OSError:
        # last resort: the interpreter's temp dir is always writable
        import tempfile

        root = Path(tempfile.mkdtemp(prefix="emporium-"))
        (root / "Emporium" / "saves").mkdir(parents=True, exist_ok=True)
    os.environ["APPDATA"] = str(root)
    return root


def saves_dir() -> Path:
    return app_data_root() / "Emporium" / "saves"
