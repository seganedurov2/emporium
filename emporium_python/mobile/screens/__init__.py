"""Screens of the Android client (MVP: six working screens + placeholders)."""

from mobile.screens.dashboard import DashboardScreen
from mobile.screens.finances import FinancesScreen
from mobile.screens.more import MoreScreen
from mobile.screens.new_game import NewGameScreen
from mobile.screens.roster import RosterScreen
from mobile.screens.saves import SavesScreen
from mobile.screens.venues import VenuesScreen
from mobile.screens.week_report import WeekReportScreen

ALL_SCREENS = (
    DashboardScreen,
    WeekReportScreen,
    RosterScreen,
    VenuesScreen,
    FinancesScreen,
    SavesScreen,
    MoreScreen,
    NewGameScreen,
)

__all__ = [screen.__name__ for screen in ALL_SCREENS] + ["ALL_SCREENS"]
