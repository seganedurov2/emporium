"""Asset URL resolution — identity stub for the headless core.

In the browser ``assetUrl`` prefixes runtime-assembled paths with the deploy
base URL (``import.meta.env.BASE_URL``). Headless there are no assets, so this
is the identity function (see plan §2.2 / §4).
"""

from __future__ import annotations


def asset_url(path: str) -> str:
    """Return ``path`` unchanged (no deploy base in headless mode)."""
    return path