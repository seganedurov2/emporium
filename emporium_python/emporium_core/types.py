"""Game types — port of ``src/expansionTypes.ts``.

TS type aliases -> ``Literal``; interfaces -> ``@dataclass`` (mutable) or
``frozen=True`` for value objects. Discriminated unions (``ExpansionEventEffect``)
become a ``Union`` of frozen dataclasses carrying the same ``type`` field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypeAlias

BuildingId = Literal[
    "school",
    "self_development_center",
    "clinic",
    "hospital",
    "caravan_depot",
    "guard_post",
    "ceo_office",
    "legal_dept",
    "bdsm_room",
    "auction_house",
    "training_grounds",
]

EmployeeSpecialty = Literal[
    "teacher",
    "coach",
    "clinician",
    "nurse",
    "midwife",
    "psychologist",
    "escort",
    "guard",
    "secretary",
    "lawyer",
    "attendant",
    "mistress",
    "master",
    "janitor",
    "auctioneer",
    "appraiser",
    "dj",
    "administrator",
    "financier",
    "trainer",
]

EmployeeGender = Literal["women", "men"]
EmployeeStatus = Literal["active", "leave"]
BuildingOperationalStatus = Literal["unbuilt", "unstaffed", "operating"]
ExpansionEventCategory = Literal["education", "wellness", "operations", "opportunity"]

CampaignActCondition: TypeAlias = Literal[
    "founding", "expansion", "syndicate", "reckoning", 1, 2, 3, 4
]


@dataclass(slots=True)
class EmployeeCandidate:
    id: str
    name: str
    specialty: EmployeeSpecialty
    gender: EmployeeGender
    skill: int  # 1-100
    experience: int  # progress toward the next skill point, 0-99
    morale: int  # 0-100
    weekly_wage: float
    image: str | None = None
    model3d: str | None = None


@dataclass(slots=True)
class Employee(EmployeeCandidate):
    status: EmployeeStatus = "active"
    assigned_building_id: BuildingId | None = None
    hired_week: int = 0
    contract_end_week: int | None = None
    good_weeks_streak: int | None = None


@dataclass(slots=True)
class AuxiliaryBuildingState:
    id: BuildingId
    level: int  # 0 means not built
    assigned_employee_ids: list[str | None]
    upgrade_weeks_remaining: int | None = None
    upgrade_target_level: int | None = None


@dataclass(slots=True)
class EscortContribution:
    name: str
    skill: int
    loyalty: int  # employee morale, reused as crew loyalty for raid resolution


@dataclass(slots=True)
class BuildingWeeklyEffects:
    employee_training_bonus: float = 0
    employee_morale_bonus: float = 0
    roster_health_recovery: float = 0
    guard_strength: float = 0
    escort_crew: list[EscortContribution] = field(default_factory=list)
    leadership_relief: float = 0
    scandal_risk_reduction: float = 0
    auctioneer_sale_bonus: float = 0
    raid_risk_reduction: float = 0
    raid_victory_bonus: float = 0
    nurse_bonus: float = 0
    midwife_bonus: float = 0
    bdsm_escape_reduction: float = 0
    bdsm_training: float = 0
    buildings_upkeep: float = 0
    venue_revenue_bonus_percent: float = 0
    quality_bonus_percent: float = 0
    speed_bonus_percent: float = 0
    risk_reduction_bonus_percent: float = 0
    operational_building_ids: list[BuildingId] = field(default_factory=list)


# --- ExpansionEventEffect discriminated union ---------------------------------


@dataclass(frozen=True, slots=True)
class FundsEffect:
    type: Literal["funds"]
    delta: float


@dataclass(frozen=True, slots=True)
class ReputationEffect:
    type: Literal["reputation"]
    delta: float


@dataclass(frozen=True, slots=True)
class EmployeeMoraleEffect:
    type: Literal["employeeMorale"]
    delta: float
    specialty: EmployeeSpecialty | None = None


@dataclass(frozen=True, slots=True)
class EmployeeExperienceEffect:
    type: Literal["employeeExperience"]
    delta: float
    specialty: EmployeeSpecialty | None = None


@dataclass(frozen=True, slots=True)
class BuildingLevelEffect:
    type: Literal["buildingLevel"]
    building_id: BuildingId
    delta: int


ExpansionEventEffect: TypeAlias = (
    FundsEffect
    | ReputationEffect
    | EmployeeMoraleEffect
    | EmployeeExperienceEffect
    | BuildingLevelEffect
)


@dataclass(slots=True)
class ExpansionEventCondition:
    min_week: int | None = None
    max_week: int | None = None
    min_funds: float | None = None
    max_funds: float | None = None
    min_reputation: float | None = None
    max_reputation: float | None = None
    acts: list[CampaignActCondition] | None = None
    building_id: BuildingId | None = None
    min_building_level: int | None = None
    employee_specialty: EmployeeSpecialty | None = None
    min_employees: int | None = None
    min_active_employees: int | None = None


@dataclass(slots=True)
class DeferredExpansionEventEffect:
    id: str
    source_event_id: str
    source_choice_id: str
    trigger_week: int
    label: str
    effects: list[ExpansionEventEffect]


@dataclass(slots=True)
class ExpansionEventChoice:
    id: str
    text: str
    result_message: str
    effects: list[ExpansionEventEffect]
    deferred_effects: list[DeferredExpansionEventEffect] | None = None
    risk_hint: str | None = None
    disabled_reason: str | None = None
    requires_funds: float | None = None
    requires_reputation: float | None = None


@dataclass(slots=True)
class ExpansionEvent:
    kind: Literal["expansion"]
    id: str
    title: str
    description: str
    category: ExpansionEventCategory
    conditions: list[ExpansionEventCondition]
    choices: list[ExpansionEventChoice]
    weight: float | None = None
    cooldown_weeks: int | None = None


@dataclass(slots=True)
class ExpansionEventHistoryEntry:
    id: str
    week: int
    kind: Literal["expansion", "legacy", "auction"]
    choice_id: str | None = None


@dataclass(slots=True)
class ExpansionEventContext:
    week: int
    funds: float
    reputation: float
    employees: list[Employee]
    auxiliary_buildings: list[AuxiliaryBuildingState]
    act_id: CampaignActCondition | None = None
    recent_event_ids: list[str] | None = None
    event_cooldowns: dict[str, int] | None = None