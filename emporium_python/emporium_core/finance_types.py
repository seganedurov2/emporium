"""Finance report types — headless port of ``WeeklyFinanceReport`` from
``src/gameEngine.ts``.

All optional (post-launch) revenue/expense streams default to 0 so older saves and
partial reports keep working.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class WeeklyRevenue:
    venue: float = 0.0
    caravans: float = 0.0
    captureOps: float = 0.0  # noqa: N815
    contracts: float = 0.0
    salon: float = 0.0
    city: float | None = None
    arena: float | None = None
    sponsorships: float | None = None
    arenaSeason: float | None = None  # noqa: N815
    race: float | None = None


@dataclass(slots=True)
class WeeklyExpenses:
    wages: float = 0.0
    hospital: float = 0.0
    restZone: float = 0.0  # noqa: N815
    staffSlots: float = 0.0  # noqa: N815
    loanPayment: float = 0.0  # noqa: N815
    city: float | None = None
    buildings: float | None = None
    arena: float | None = None
    race: float | None = None


@dataclass(slots=True)
class WeeklyFinanceReport:
    week: int
    revenue: WeeklyRevenue
    expenses: WeeklyExpenses
    netIncome: float = 0.0
    treasuryAfter: float = 0.0