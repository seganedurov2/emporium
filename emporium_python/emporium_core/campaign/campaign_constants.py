"""Constants of the weekly cycle — port of ``src/campaignWeekConstants.ts``.

They used to live at the top of App.tsx; the cycle itself moved to
``campaignWeek.ts``, so the labels and the off-duty recovery moved here.
"""
from __future__ import annotations

from typing import Literal

ExhaustionLevel = Literal["Rested", "Tired", "Exhausted", "Burned Out"]
HealthLevel = Literal["Pristine", "Good", "Fair", "Poor", "Critical"]

OFF_DUTY_EXHAUSTION_RECOVERY = 8

EXHAUSTION_LABELS: dict[ExhaustionLevel, str] = {
    "Rested": "Отдохнувший",
    "Tired": "Уставший",
    "Exhausted": "Истощён",
    "Burned Out": "Выгоревший",
}

HEALTH_LABELS: dict[HealthLevel, str] = {
    "Pristine": "Отличное",
    "Good": "Хорошее",
    "Fair": "Среднее",
    "Poor": "Плохое",
    "Critical": "Критическое",
}


def exhaustionLabel(level: str) -> str:
    return EXHAUSTION_LABELS.get(level, level)  # type: ignore[call-overload,no-any-return]


def healthLabel(level: str) -> str:
    return HEALTH_LABELS.get(level, level)  # type: ignore[call-overload,no-any-return]
