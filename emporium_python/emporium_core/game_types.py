"""Shared game types (Character, CampaignState, ...).

Mirrors the subset of ``gameEngine.ts`` types the engines reference. Extended as
more engines are ported; Phase 3 fills in the full aggregator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

HealthLevel = Literal["Pristine", "Good", "Fair", "Poor", "Critical"]
ExhaustionLevel = Literal["Rested", "Tired", "Exhausted", "Burned Out"]
ManagerialRole = Literal["none", "overseer", "administrator"]
PregnancyStatus = Literal["pregnant", "hospitalized"]


@dataclass(slots=True)
class PleasureStats:
    vaginalCount: int = 0


@dataclass(slots=True)
class PregnancyState:
    status: PregnancyStatus = "pregnant"
    daysPregnant: int = 0
    hospitalWeeksRemaining: int = 0
    wardId: str | None = None
    hospitalAdmission: str | None = None


@dataclass(slots=True)
class Character:
    id: str = ""
    name: str = ""
    age: int = 18
    gender: str = "women"
    region: str = ""
    regionName: str = ""
    country: str = ""
    exactHealth: float = 100.0
    healthLevel: HealthLevel = "Pristine"
    exactExhaustion: float = 0.0
    exhaustionLevel: ExhaustionLevel = "Rested"
    skinCondition: str = "Flawless"
    assignedVenue: str = "unassigned"
    assignedTask: str | None = None
    managerialRole: ManagerialRole = "none"
    managedBy: str | None = None
    skill: int = 50
    charisma: int | None = None
    intelligence: int | None = None
    loyalty: float = 50.0
    isSlave: bool = False
    submission: float = 50.0
    fear: float = 0.0
    assimilation: float = 0.0
    price: float = 0.0
    role: str = ""
    slaveOrigin: str | None = None
    acquiredWeek: int | None = None
    pregnancy: PregnancyState | None = None
    pleasureStats: PleasureStats | None = None
    wounds: list[object] = field(default_factory=list)
    traits: list[str] = field(default_factory=list)
    infertile: bool = False
    trainedAtEmporium: bool = False
    headHairStyle: str = ""
    headHairLength: float = 0.0
    facialHairStyle: str = "None"
    pubicHairStyle: str = ""
    tanningLevel: float = 0.0
    acquired: bool = False
    image: str = ""


@dataclass(slots=True)
class Dependent:
    id: str
    name: str
    gender: Literal["female", "male"]
    regionId: str
    ageDays: int
    guardianName: str
    guardianCharacterId: str


@dataclass(slots=True)
class CampaignState:
    roster: list[Character] = field(default_factory=list)
    dependents: list[Dependent] = field(default_factory=list)
    funds: float = 0.0
    reputation: float = 0.0
    week: int = 0


@dataclass(slots=True)
class WeeklyFinanceReport:
    week: int = 0
    revenue: dict[str, float] = field(default_factory=dict)
    expenses: dict[str, float] = field(default_factory=dict)
    netIncome: float = 0.0
    treasuryAfter: float = 0.0


@dataclass(slots=True)
class CaravanIncident:
    week: int
    kind: str
    summary: str
    fundsDelta: float | None = None  # noqa: N815
    insurancePayout: float | None = None  # noqa: N815


@dataclass(slots=True)
class Caravan:
    id: str
    name: str
    originRegion: str  # noqa: N815
    destRegion: str  # noqa: N815
    leaderName: str  # noqa: N815
    investment: float
    potentialProfit: float  # noqa: N815
    weeksTotal: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    status: str
    leaderId: str | None = None  # noqa: N815
    raidsTriggered: int | None = None  # noqa: N815
    dispatchedWeek: int | None = None  # noqa: N815
    endWeek: int | None = None  # noqa: N815
    insurancePlan: str | None = None  # noqa: N815
    insurancePremium: float | None = None  # noqa: N815
    incidentHistory: list[CaravanIncident] | None = None  # noqa: N815