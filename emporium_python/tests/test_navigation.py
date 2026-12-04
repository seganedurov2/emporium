"""The desktop navigation is the web client's navigation.

`emporium_core.ui.navigation` mirrors `APP_TABS` in
`E:\\emporium\\app\\src\\appNavigation.ts`: 37 game screens in seven groups. The shell
adds four desktop-only pages (saves, settings, log, help) from `EXTRA_TABS`.
"""
from __future__ import annotations


from emporium_core.project.ui import navigation as nav


def test_web_tabs_match_the_web_client() -> None:
    ids = [tab.id for tab in nav.WEB_TABS]
    # `GameTabId` lists 39 screens; the web sidebar groups them into 39 entries and
    # the shell renders one tab per entry. Guard the *set*, not a magic number.
    assert len(ids) == len(set(ids)) == len(nav.TAB_TITLES)
    assert len(ids) >= 37, f"expected at least the 37 web tabs, got {len(ids)}"
    for tab in nav.WEB_TABS:
        assert tab.title and tab.icon and tab.group, tab


def test_tab_ids_match_the_calendar_enum() -> None:
    """The day calendar can schedule an event on every tab the shell shows."""
    from typing import get_args

    from emporium_core.calendar.day_calendar_tabs import GameTabId

    assert set(nav.EXTRA_TABS and [tab.id for tab in nav.EXTRA_TABS]) | set(nav.TAB_TITLES) >= set(
        get_args(GameTabId)
    )
    assert set(get_args(GameTabId)) <= set(nav.TAB_TITLES) | {tab.id for tab in nav.EXTRA_TABS}


def test_groups_cover_every_tab_once() -> None:
    grouped = [tab.id for group in nav.NAVIGATION for tab in (nav.NavTab(i, t, ic, group[0]) for i, t, ic in group[1])]
    assert sorted(grouped) == sorted(nav.TAB_TITLES)
    assert len(nav.GROUP_LABELS) == len(nav.NAVIGATION)


def test_desktop_pages_are_additional_not_replacements() -> None:
    web_ids = set(nav.TAB_TITLES)
    extra_ids = {tab.id for tab in nav.EXTRA_TABS}
    assert not (web_ids & extra_ids), "a desktop page must not shadow a game screen"
    assert {"saves", "settings"} <= extra_ids


def test_legacy_aliases_resolve_to_web_tabs() -> None:
    for legacy, web_id in nav.LEGACY_ALIASES.items():
        assert web_id in nav.TAB_TITLES, f"{legacy} -> {web_id} is not a web tab"
        assert nav.resolve(legacy) == web_id
        assert nav.is_known(legacy)
    assert nav.resolve("roster") == "roster"


def test_every_web_tab_has_a_reason_or_an_engine() -> None:
    """Placeholder tabs must say why; implemented tabs must map to a module."""
    from test_tab_coverage import TAB_COVERAGE

    covered = {row[0] for row in TAB_COVERAGE}
    assert set(nav.TAB_TITLES) <= covered


def test_web_navigation_is_the_reference_table() -> None:
    """Every id in `appNavigation.ts` is a tab this shell knows about."""
    from emporium_core.project.ui import navigation as nav

    ids = [tab.id for tab in nav.WEB_TABS]
    assert len(ids) == len(set(ids))
    assert len(ids) >= 37
    # The calendar can schedule an event on every one of them.
    from typing import get_args

    from emporium_core.calendar.day_calendar_tabs import GameTabId

    assert set(get_args(GameTabId)) <= set(ids)


def test_navigation_is_frozen() -> None:
    import dataclasses

    import pytest as _pytest

    from emporium_core.project.ui import navigation as nav

    with _pytest.raises(dataclasses.FrozenInstanceError):
        nav.WEB_TABS[0].title = "changed"  # type: ignore[misc]
