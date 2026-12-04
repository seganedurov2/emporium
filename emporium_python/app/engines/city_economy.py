from typing import Dict, List, Any
from pydantic import BaseModel


class CityEconomyState(BaseModel):
    level: int = 1
    funds: float = 10000.0
    treasury_delta: float = 0.0
    week: int = 1
    events: List[Dict[str, Any]] = []
    mezzanine_buildings_count: int = 0
    mezzanine_monthly_cost: float = 0.0
    mezzanine_monthly_income: float = 0.0

    LEVEL_THRESHOLDS: List[float] = [0, 5000, 15000, 40000, 90000, 160000]

    class Config:
        arbitrary_types_allowed = True

    def set_funds(self, amount: float) -> None:
        self.funds = max(0.0, amount)
        self._recalculate_level()

    def add_funds(self, amount: float, reason: str = "income") -> None:
        self.funds += amount
        self._recalculate_level()

    def spend_funds(self, amount: float) -> bool:
        if self.funds < amount:
            return False
        self.funds -= amount
        self._recalculate_level()
        return True

    def _recalculate_level(self) -> None:
        new_level = 1
        for i, threshold in enumerate(self.LEVEL_THRESHOLDS):
            if self.funds >= threshold:
                new_level = i + 1
        self.level = new_level

    def set_treasury_delta(self, delta: float) -> None:
        self.treasury_delta = delta

    def add_event(self, event: Dict[str, Any]) -> None:
        self.events.append(event)
        if len(self.events) > 100:
            self.events.pop(0)

    def set_mezzanine_stats(self, count: int, monthly_cost: float, monthly_income: float) -> None:
        self.mezzanine_buildings_count = count
        self.mezzanine_monthly_cost = monthly_cost
        self.mezzanine_monthly_income = monthly_income
        self._recalculate_treasury_delta()

    def _recalculate_treasury_delta(self) -> None:
        self.treasury_delta = self.mezzanine_monthly_income - self.mezzanine_monthly_cost

    def advance_week(self) -> None:
        self.week += 1
        self.funds += self.treasury_delta
        if self.funds < 0:
            self.funds = 0
        self._recalculate_level()

    def get_mezzanine_stats(self) -> Dict[str, Any]:
        return {
            "buildings_count": self.mezzanine_buildings_count,
            "monthly_cost": self.mezzanine_monthly_cost,
            "monthly_income": self.mezzanine_monthly_income,
        }

    def get_state(self) -> Dict[str, Any]:
        return self.dict()

    def set_state(self, state: Dict[str, Any]) -> None:
        self.level = state.get("level", 1)
        self.funds = state.get("funds", 10000.0)
        self.treasury_delta = state.get("treasury_delta", 0.0)
        self.week = state.get("week", 1)
        self.events = state.get("events", [])
        self.mezzanine_buildings_count = state.get("mezzanine_buildings_count", 0)
        self.mezzanine_monthly_cost = state.get("mezzanine_monthly_cost", 0.0)
        self.mezzanine_monthly_income = state.get("mezzanine_monthly_income", 0.0)


def create_initial_city_economy() -> CityEconomyState:
    return CityEconomyState()