from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import json
import copy

from app.models.game_state import GameState, create_initial_game_state
from app.engines.save_state import save_campaign, load_campaign, delete_campaign, list_saves, get_save_info
from app.engines.city_economy import CityEconomyState
from app.engines.market_economy import (
    decay_market_dynamics,
    update_regional_market_after_purchase,
    calculate_final_market_price,
    market_demand_of,
    market_standing_of,
)
from app.engines.venue_engines import (
    PleasureHouseEngine, StripClubEngine, BeautySalonEngine,
    create_pleasure_house, create_strip_club, create_beauty_salon,
    VENUE_UPGRADE_COSTS, VENUE_MAX_LEVEL,
)
from app.engines.employees import (
    advance_employees_week,
    refresh_employee_candidates,
    get_employee_wages,
    quote_hiring_slot,
    next_hiring_slot_cost,
    hiring_slot_upkeep,
)
from app.engines.game_engine import generate_character
from app.engines.portraits import pick_portrait
from emporium_core.engines.building_materials import (
    consume_materials,
    purchase_materials,
    required_materials,
    warehouse_status,
)


class GameService:
    # Starting capital per difficulty (in ₽).
    DIFFICULTIES: Dict[str, int] = {"easy": 75000, "medium": 150000, "hard": 350000}

    def __init__(self):
        self.current_state: Optional[GameState] = None
        self.current_slot: Optional[int] = None

    def new_game(self, campaign_name: str = "New Campaign", difficulty: str = "medium") -> GameState:
        self.current_state = create_initial_game_state(campaign_name)
        self.current_slot = None
        funds = self.DIFFICULTIES.get(difficulty, self.DIFFICULTIES["medium"])
        city_econ = CityEconomyState(**self.current_state.city_economy)
        city_econ.set_funds(funds)
        self.current_state.city_economy = city_econ.get_state()
        self.current_state.settings["difficulty"] = difficulty
        self.ensure_market_candidates()
        return self.current_state

    def ensure_market_candidates(self, count: int = 12) -> None:
        """Seed the global market with candidate profiles if the pool is empty."""
        if not self.current_state:
            return
        while len(self.current_state.characters) < count:
            char = generate_character()
            char.image = pick_portrait(char.region, char.gender)
            self.current_state.characters.append(char.dict())

    def load_game(self, slot: int) -> Optional[GameState]:
        data = load_campaign(slot)
        if not data:
            return None
        self.current_state = GameState(**data)
        self.current_slot = slot
        return self.current_state

    def save_game(self, slot: Optional[int] = None) -> bool:
        if not self.current_state:
            return False
        save_slot = slot if slot is not None else self.current_slot
        if save_slot is None:
            return False
        self.current_state.updated_at = __import__('datetime').datetime.now().isoformat()
        success = save_campaign(save_slot, self.current_state.model_dump())
        if success:
            self.current_slot = save_slot
        return success

    def delete_game(self, slot: int) -> bool:
        return delete_campaign(slot)

    def list_saves(self) -> List[Dict[str, Any]]:
        slots = list_saves()
        return [get_save_info(s) for s in slots if get_save_info(s)]

    def get_state(self) -> Optional[GameState]:
        return self.current_state

    def advance_week(self) -> Dict[str, Any]:
        if not self.current_state:
            return {"error": "No active game"}

        logs = []
        state = self.current_state

        city_econ = CityEconomyState(**state.city_economy)
        city_econ.advance_week()
        state.city_economy = city_econ.get_state()
        state.week = city_econ.week

        market_decay = decay_market_dynamics(state.market_demand, state.market_standing)
        state.market_demand = market_decay["next_demand"]
        state.market_standing = market_decay["next_standing"]

        wages = get_employee_wages(state.employees)
        if wages > 0:
            city_econ.spend_funds(wages)
            logs.append(f"Paid employee wages: {wages}")
            state.city_economy = city_econ.get_state()

        emp_result = advance_employees_week(state.employees, {}, state.week)
        state.employees = emp_result["employees"]
        logs.extend(emp_result["logs"])

        state.employee_candidates = refresh_employee_candidates(
            state.employee_candidates, state.week
        )

        return {"logs": logs, "week": state.week, "funds": city_econ.funds}

    def hire_employee(self, candidate_index: int) -> Dict[str, Any]:
        if not self.current_state:
            return {"error": "No active game"}
        if candidate_index < 0 or candidate_index >= len(self.current_state.employee_candidates):
            return {"error": "Invalid candidate index"}

        candidate = self.current_state.employee_candidates.pop(candidate_index)
        candidate["status"] = "active"
        candidate["contract_end_week"] = self.current_state.week + 12
        candidate["good_weeks_streak"] = 0
        self.current_state.employees.append(candidate)

        city_econ = CityEconomyState(**self.current_state.city_economy)
        cost = next_hiring_slot_cost(self.current_state.hiring_slots - 1)
        city_econ.spend_funds(cost)
        self.current_state.city_economy = city_econ.get_state()
        self.current_state.hiring_slots += 1

        return {"success": True, "employee": candidate}

    def buy_hiring_slot(self) -> Dict[str, Any]:
        if not self.current_state:
            return {"error": "No active game"}

        city_econ = CityEconomyState(**self.current_state.city_economy)
        quote = quote_hiring_slot(self.current_state.hiring_slots, int(city_econ.funds))
        if not quote["affordable"]:
            return {"error": "Not enough funds"}

        city_econ.spend_funds(quote["cost"])
        self.current_state.city_economy = city_econ.get_state()
        self.current_state.hiring_slots = quote["slots_after"]

        return {"success": True, "new_slots": self.current_state.hiring_slots, "cost": quote["cost"]}

    # -- building materials ---------------------------------------------------
    def buy_materials(self, material_id: str, quantity: int) -> Dict[str, Any]:
        """Buy construction goods; they land in the warehouse."""
        if not self.current_state:
            return {"error": "No active game"}
        funds = float(self.current_state.city_economy.get("funds", 0))
        ok, message, new_funds, units = purchase_materials(
            self.current_state.warehouse, material_id, int(quantity), funds
        )
        if not ok:
            return {"error": message}
        city_econ = CityEconomyState(**self.current_state.city_economy)
        city_econ.spend_funds(funds - new_funds)
        self.current_state.city_economy = city_econ.get_state()
        return {"success": True, "message": message, "warehouse_units": units}

    def can_build(self, building_id: str) -> Tuple[bool, str]:
        """Warehouse gate for construction: empty stock blocks everything but the venues."""
        if not self.current_state:
            return False, "No active game"
        level = int(self.current_state.building_levels.get(building_id, 0)) + 1
        return warehouse_status(self.current_state.warehouse, building_id, level)

    def start_building(self, building_id: str) -> Dict[str, Any]:
        """Start construction/upgrade, writing materials off the warehouse."""
        if not self.current_state:
            return {"error": "No active game"}
        state = self.current_state
        target = int(state.building_levels.get(building_id, 0)) + 1
        allowed, reason = warehouse_status(state.warehouse, building_id, target)
        if not allowed:
            return {"error": f"Нельзя строить: {reason}"}
        if consume_materials(state.warehouse, required_materials(building_id, target)) is None:
            return {"error": "Не хватает материалов на складе"}
        state.building_levels[building_id] = target
        return {"success": True, "level": target}

    def add_character_to_venue(self, venue: str, character_data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.current_state:
            return {"error": "No active game"}

        venue_engines = {
            "pleasure_house": create_pleasure_house,
            "strip_club": create_strip_club,
            "beauty_salon": create_beauty_salon,
        }

        if venue not in venue_engines:
            return {"error": "Invalid venue"}

        engine = venue_engines[venue]()
        venue_state = self.current_state.model_dump().get(venue, {})
        engine.set_state(venue_state)

        profile = engine.add_profile(
            name=character_data.get("name", "Unknown"),
            age=character_data.get("age", 25),
            skill=character_data.get("skill", 50),
            loyalty=character_data.get("loyalty", 50),
            health=character_data.get("health", 100),
            exhaustion=character_data.get("exhaustion", 0),
            image=character_data.get("image", ""),
        )

        if not profile:
            return {"error": "Venue at capacity"}

        state = self.current_state
        current = dict(getattr(state, venue) or {})
        current["profiles"] = engine.get_state()["profiles"]
        current["next_id"] = engine.get_state()["next_id"]
        setattr(state, venue, current)

        # A character moved out of the pool cannot stay in it as well.
        char_id = character_data.get("id")
        if char_id:
            state.characters = [c for c in state.characters if c.get("id") != char_id]

        return {"success": True, "profile": profile.dict()}

    def upgrade_venue(self, venue: str) -> Dict[str, Any]:
        """Уровень заведения +1, вместимость растёт, списываются средства из кассы."""
        if not self.current_state:
            return {"error": "No active game"}

        state = self.current_state
        venue_state = state.model_dump().get(venue, {})
        current_level = int(venue_state.get("level", 1))

        if current_level >= VENUE_MAX_LEVEL:
            return {"error": f"Заведение уже на{max} уровне".replace("{max}", str(VENUE_MAX_LEVEL))}

        target_level = current_level + 1
        costs = VENUE_UPGRADE_COSTS.get(venue, {})
        cost = costs.get(target_level)
        if cost is None:
            return {"error": "Нет цены улучшения для этого уровня"}

        city_econ = CityEconomyState(**state.city_economy)
        if not city_econ.spend_funds(cost):
            return {"error": "Не хватает средств для улучшения"}

        engine = {
            "pleasure_house": create_pleasure_house,
            "strip_club": create_strip_club,
            "beauty_salon": create_beauty_salon,
        }[venue]()
        engine.set_state(venue_state)
        engine.level = target_level
        engine.max_capacity = int(
            VENUE_BASE_CAPACITY[venue] * VENUE_CAPACITY_PER_LEVEL[target_level]
        )

        current = dict(getattr(state, venue) or {})
        current["profiles"] = engine.get_state()["profiles"]
        current["next_id"] = engine.get_state()["next_id"]
        current["level"] = target_level
        setattr(state, venue, current)
        state.city_economy = city_econ.get_state()

        return {"success": True, "venue": venue, "level": target_level, "cost": cost}

    def generate_character(self, region_id: Optional[str] = None) -> Dict[str, Any]:
        char = generate_character(region_id)
        char.image = pick_portrait(char.region, char.gender)
        return char.dict()

    def buy_character(self, character_id: str, venue: str = "pleasure_house") -> Dict[str, Any]:
        if not self.current_state:
            return {"error": "No active game"}

        state = self.current_state
        character = next((c for c in state.characters if c.get("id") == character_id), None)
        if not character:
            return {"error": "Character not found"}

        price = int(character.get("price", 0))
        city_econ = CityEconomyState(**state.city_economy)
        if not city_econ.spend_funds(price):
            return {"error": "Not enough funds"}

        venue_engines = {
            "pleasure_house": create_pleasure_house,
            "strip_club": create_strip_club,
            "beauty_salon": create_beauty_salon,
        }
        if venue not in venue_engines:
            return {"error": "Invalid venue"}

        engine = venue_engines[venue]()
        engine.set_state(getattr(state, venue))
        profile = engine.add_profile(
            name=character.get("name", "Unknown"),
            age=character.get("age", 25),
            skill=character.get("skill", 50),
            loyalty=character.get("loyalty", 50),
            health=100,
            exhaustion=0,
            image=character.get("image", ""),
        )
        if not profile:
            city_econ.add_funds(price)
            return {"error": "Venue at capacity"}

        setattr(state, venue, engine.get_state())
        state.city_economy = city_econ.get_state()
        state.characters = [c for c in state.characters if c.get("id") != character_id]
        return {"success": True, "profile": profile.dict(), "price": price}

    def calculate_market_price(self, base_price: float, region_id: str) -> int:
        if not self.current_state:
            return int(base_price)
        demand = market_demand_of(self.current_state.market_demand, region_id)
        standing = market_standing_of(self.current_state.market_standing, region_id)
        return calculate_final_market_price(base_price, demand, standing)


game_service = GameService()