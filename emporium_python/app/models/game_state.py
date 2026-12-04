from typing import Dict, List, Any, Optional
from pydantic import BaseModel, ConfigDict
from datetime import datetime


class GameState(BaseModel):
    version: str = "1.0"
    campaign_name: str = "New Campaign"
    created_at: str = ""
    updated_at: str = ""
    
    week: int = 1
    day: int = 1
    
    city_economy: Dict[str, Any] = {}
    market_demand: Dict[str, float] = {}
    market_standing: Dict[str, float] = {}
    
    pleasure_house: Dict[str, Any] = {}
    strip_club: Dict[str, Any] = {}
    beauty_salon: Dict[str, Any] = {}    
    employees: List[Dict[str, Any]] = []
    employee_candidates: List[Dict[str, Any]] = []
    hiring_slots: int = 12
    
    characters: List[Dict[str, Any]] = []
    
    # Building materials bought in the store, kept in the warehouse:
    # material_id -> units. Empty warehouse blocks construction of houses,
    # rest zones and other facilities; the three venues never need materials.
    warehouse: Dict[str, int] = {}
    building_levels: Dict[str, int] = {}
    
    events: List[Dict[str, Any]] = []
    notifications: List[Dict[str, Any]] = []
    
    settings: Dict[str, Any] = {}

    model_config = ConfigDict(arbitrary_types_allowed=True)


def create_initial_game_state(campaign_name: str = "New Campaign") -> GameState:
    from app.engines.market_economy import create_initial_market_demand, create_initial_regional_standing
    from app.engines.city_economy import create_initial_city_economy
    from app.engines.employees import create_employee_candidates
    
    city_econ = create_initial_city_economy()
    now = datetime.now().isoformat()
    
    return GameState(
        campaign_name=campaign_name,
        created_at=now,
        updated_at=now,
        city_economy=city_econ.get_state(),
        market_demand=create_initial_market_demand(),
        market_standing=create_initial_regional_standing(),
        pleasure_house={"profiles": [], "next_id": 1, "level": 1},
        strip_club={"profiles": [], "next_id": 1, "level": 1},
        beauty_salon={"profiles": [], "next_id": 1, "level": 1},
        employees=[],
        employee_candidates=create_employee_candidates(),
        hiring_slots=12,
        characters=[],
        warehouse={},
        building_levels={},
        settings={},
    )