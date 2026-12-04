"""Emporium — Android 15 entry point (Kivy).

Buildozer packages this file as the app entry point. It also runs on a desktop
for development:

    python main.py

The storage folder is redirected to the app's private directory on Android
before the campaign service is imported (see `mobile/storage.py`).
"""
from __future__ import annotations

from mobile.storage import prepare_storage

prepare_storage()

from mobile.app import EmporiumApp  # noqa: E402  (import after storage setup)


def main() -> int:
    EmporiumApp().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
