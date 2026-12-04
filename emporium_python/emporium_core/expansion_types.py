"""Expansion shared types — headless port of ``src/expansionTypes.ts``.

Only the employee model is needed by the deterministic core engines ported so far
(psychologist, chief_doctor, ...). Building / effects interfaces are added when the
expansion engine itself is ported.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BuildingId = str
EmployeeSpecialty = str
EmployeeGender = str
EmployeeStatus = str


@dataclass(slots=True)
class EmployeeCandidate:
    id: str
    name: str
    specialty: EmployeeSpecialty
    gender: EmployeeGender
    skill: int
    experience: int
    morale: int
    weeklyWage: float
    image: str | None = None
    model3d: str | None = None


@dataclass(slots=True)
class Employee(EmployeeCandidate):
    status: EmployeeStatus = "active"
    assignedBuildingId: BuildingId | None = None  # noqa: N815
    hiredWeek: int = 0
    contractEndWeek: int | None = None  # noqa: N815
    goodWeeksStreak: int | None = None  # noqa: N815


@dataclass(slots=True)
class AuxiliaryBuildingState:
    id: BuildingId
    level: int = 0
    assignedEmployeeIds: list[str | None] = field(default_factory=list)  # noqa: N815
    upgradeWeeksRemaining: int | None = None  # noqa: N815
    upgradeTargetLevel: int | None = None  # noqa: N815