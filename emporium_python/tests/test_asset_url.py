"""Asset URL stub is identity in headless mode."""

from __future__ import annotations

from emporium_core.asset_url import asset_url


def test_identity() -> None:
    assert asset_url("portraits/foo.png") == "portraits/foo.png"
    assert asset_url("/bar/baz.webp") == "/bar/baz.webp"
    assert asset_url("") == ""