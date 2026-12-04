"""Service wiring for the mobile client.

Storage is prepared *before* `emporium_core.project.desktop.service` is imported:
that module resolves `%APPDATA%\\Emporium\\saves` lazily, and on Android the
variable has to point at the app's private files directory.
"""
from __future__ import annotations

from mobile.storage import prepare_storage, saves_dir

STORAGE_ROOT = prepare_storage()

from emporium_core.project.desktop.service import (  # noqa: E402  (after storage)
    DIFFICULTIES,
    VENUES,
    CampaignService,
    WeeklyReport,
    money as service_money,
)

VENUE_ORDER = ("pleasure_house", "strip_club", "beauty_salon")

GENDER_LABELS = {"women": "женщина", "men": "мужчина", "trans": "транс"}

REVENUE_LABELS = {
    "contracts": "Контракты",
    "venues": "Заведения",
    "trade": "Торговля",
}

EXPENSE_LABELS = {
    "wages": "Зарплаты",
    "upkeep": "Содержание",
    "scale": "Масштаб",
    "maintenance": "Обслуживание",
}


def create_service() -> CampaignService:
    return CampaignService()


def venue_name(key: str) -> str:
    return VENUES.get(key, (key, 0))[0]


def venue_capacity(key: str) -> int:
    return VENUES.get(key, (key, 0))[1]


def difficulty_label(key: str) -> str:
    entry = DIFFICULTIES.get(key)
    return entry[0] if entry else "Средняя"


def difficulty_capital(key: str) -> float:
    entry = DIFFICULTIES.get(key)
    return float(entry[1]) if entry else float(DIFFICULTIES["medium"][1])


def venue_member_count(campaign, venue: str) -> int:
    return len(campaign.venue_members(venue)) if campaign else 0


def revenue_rows(report: WeeklyReport | None) -> list[tuple[str, float]]:
    """Income lines that add up to the engine's weekly total.

    The tick writes each venue twice: ``venues.<id>`` for the per-venue
    breakdown and ``venues`` for the amount credited to the treasury. The
    report shows the credited figure once, so the rows always sum to ``net``.
    """
    if report is None:
        return []
    rows: list[tuple[str, float]] = []
    venue_total = 0.0
    for key, value in report.revenue.items():
        if not value:
            continue
        if key == "venues":
            venue_total += float(value)
        elif key.startswith("venues."):
            venue_total += float(value)
        else:
            rows.append((REVENUE_LABELS.get(key, key), float(value)))
    if venue_total:
        rows.insert(0, ("Заведения", venue_total))
    return rows


def venue_shares(report: WeeklyReport | None) -> list[tuple[str, float]]:
    """Share of each venue in the venue turnover, in percent (sums to 100)."""
    if report is None:
        return []
    values = {
        key.split(".", 1)[1]: float(value)
        for key, value in report.revenue.items()
        if key.startswith("venues.") and value
    }
    total = sum(values.values())
    if total <= 0:
        return []
    raw = [
        (venue_name(key), value / total * 100.0)
        for key, value in sorted(values.items(), key=lambda item: -item[1])
    ]
    # Largest-remainder rounding, so the percentages add up to 100.
    rounded = [[name, int(value), value - int(value)] for name, value in raw]
    missing = 100 - sum(item[1] for item in rounded)
    for index in sorted(range(len(rounded)), key=lambda i: -rounded[i][2])[:max(0, missing)]:
        rounded[index][1] += 1
    return [(name, int(value)) for name, value, _ in rounded]


def revenue_total(report: WeeklyReport | None) -> float:
    if report is None:
        return 0.0
    return sum(value for _, value in revenue_rows(report))


def expense_rows(report: WeeklyReport | None) -> list[tuple[str, float]]:
    if report is None:
        return []
    return [
        (EXPENSE_LABELS.get(key, key), float(value))
        for key, value in report.expenses.items()
        if value
    ]


def expense_total(report: WeeklyReport | None) -> float:
    if report is None:
        return 0.0
    return sum(value for _, value in expense_rows(report))


def employee_wage(employee) -> float:
    if isinstance(employee, dict):
        value = employee.get("weekly_wage", employee.get("weeklywage", 0))
    else:
        value = getattr(employee, "weekly_wage", 0)
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def employee_name(employee) -> str:
    if isinstance(employee, dict):
        return str(employee.get("name") or "Без имени")
    return str(getattr(employee, "name", "Без имени"))


def weekly_wage_bill(campaign) -> float:
    if campaign is None:
        return 0.0
    return sum(employee_wage(employee) for employee in campaign.employees)


def storage_label() -> str:
    return str(saves_dir())


__all__ = [
    "STORAGE_ROOT", "VENUE_ORDER", "GENDER_LABELS", "DIFFICULTIES", "VENUES",
    "CampaignService", "WeeklyReport", "create_service", "venue_name",
    "venue_capacity", "difficulty_label", "difficulty_capital", "venue_member_count",
    "revenue_rows", "revenue_total", "venue_shares", "expense_rows", "expense_total",
    "employee_wage", "employee_name", "weekly_wage_bill", "storage_label",
    "service_money",
]
