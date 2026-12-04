from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import random
import time

VENUE_BASE_CAPACITY = {
    "pleasure_house": 20,
    "strip_club": 16,
    "beauty_salon": 12,
}

VENUE_CAPACITY_PER_LEVEL = {
    1: 1.0,
    2: 1.5,
    3: 2.0,
}

VENUE_UPGRADE_COSTS = {
    "pleasure_house": {2: 50000, 3: 100000},
    "strip_club": {2: 40000, 3: 80000},
    "beauty_salon": {2: 30000, 3: 60000},
}

VENUE_MAX_LEVEL = 3


class Profile:
    def __init__(
        self,
        id: int,
        name: str,
        age: int,
        skill: int,
        loyalty: int,
        health: int,
        exhaustion: int,
        venue: str,
        image: str = "",
        added_at: float = 0.0,
    ):
        self.id = id
        self.name = name
        self.age = age
        self.skill = skill
        self.loyalty = loyalty
        self.health = health
        self.exhaustion = exhaustion
        self.venue = venue
        self.image = image
        self.added_at = added_at

    def copy(self) -> "Profile":
        return Profile(
            id=self.id,
            name=self.name,
            age=self.age,
            skill=self.skill,
            loyalty=self.loyalty,
            health=self.health,
            exhaustion=self.exhaustion,
            venue=self.venue,
            image=self.image,
            added_at=self.added_at,
        )

    def dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "skill": self.skill,
            "loyalty": self.loyalty,
            "health": self.health,
            "exhaustion": self.exhaustion,
            "venue": self.venue,
            "image": self.image,
            "added_at": self.added_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Profile":
        return cls(
            id=data["id"],
            name=data["name"],
            age=data["age"],
            skill=data["skill"],
            loyalty=data["loyalty"],
            health=data["health"],
            exhaustion=data["exhaustion"],
            venue=data["venue"],
            image=data.get("image", ""),
            added_at=data.get("added_at", 0.0),
        )


class VenueEngine:
    def __init__(
        self,
        profiles: List[Profile] = None,
        next_id: int = 1,
        max_capacity: int = 20,
        venue_name: str = "venue",
        level: int = 1,
    ):
        self.profiles = profiles or []
        self.next_id = next_id
        self.level = level
        self.max_capacity = max_capacity
        self.venue_name = venue_name

    def add_profile(
        self,
        name: str,
        age: int,
        skill: int,
        loyalty: int,
        health: int,
        exhaustion: int,
        image: str = "",
    ) -> Optional[Profile]:
        if len(self.profiles) >= self.max_capacity:
            return None
        profile = Profile(
            id=self.next_id,
            name=name,
            age=age,
            skill=max(0, min(100, skill)),
            loyalty=max(0, min(100, loyalty)),
            health=max(0, min(100, health)),
            exhaustion=max(0, min(100, exhaustion)),
            image=image,
            venue=self.venue_name,
            added_at=time.time(),
        )
        self.next_id += 1
        self.profiles.append(profile)
        return profile

    def remove_profile(self, profile_id: int) -> bool:
        for i, p in enumerate(self.profiles):
            if p.id == profile_id:
                self.profiles.pop(i)
                return True
        return False

    def get_profile(self, profile_id: int) -> Optional[Profile]:
        for p in self.profiles:
            if p.id == profile_id:
                return p.copy()
        return None

    def get_profiles(self) -> List[Profile]:
        return [p.copy() for p in self.profiles]

    def update_profile(self, profile_id: int, updates: Dict[str, Any]) -> bool:
        for p in self.profiles:
            if p.id == profile_id:
                for key, value in updates.items():
                    if hasattr(p, key):
                        setattr(p, key, value)
                return True
        return False

    def get_count(self) -> int:
        return len(self.profiles)

    def get_free_slots(self) -> int:
        return self.max_capacity - len(self.profiles)

    def get_state(self) -> Dict[str, Any]:
        return {
            "profiles": [p.dict() for p in self.profiles],
            "next_id": self.next_id,
            "level": self.level,
        }

    def set_state(self, state: Dict[str, Any]) -> None:
        self.profiles = [Profile.from_dict(p) for p in state.get("profiles", [])]
        self.next_id = state.get("next_id", 1)
        self.level = state.get("level", 1)


class PleasureHouseEngine(VenueEngine):
    def __init__(self, level: int = 1, **kwargs):
        kwargs.setdefault("max_capacity", int(VENUE_BASE_CAPACITY["pleasure_house"] * VENUE_CAPACITY_PER_LEVEL[level]))
        kwargs.setdefault("venue_name", "pleasure_house")
        kwargs.setdefault("level", level)
        super().__init__(**kwargs)


class StripClubEngine(VenueEngine):
    def __init__(self, level: int = 1, **kwargs):
        kwargs.setdefault("max_capacity", int(VENUE_BASE_CAPACITY["strip_club"] * VENUE_CAPACITY_PER_LEVEL[level]))
        kwargs.setdefault("venue_name", "strip_club")
        kwargs.setdefault("level", level)
        super().__init__(**kwargs)


class BeautySalonEngine(VenueEngine):
    def __init__(self, level: int = 1, **kwargs):
        kwargs.setdefault("max_capacity", int(VENUE_BASE_CAPACITY["beauty_salon"] * VENUE_CAPACITY_PER_LEVEL[level]))
        kwargs.setdefault("venue_name", "beauty_salon")
        kwargs.setdefault("level", level)
        super().__init__(**kwargs)


def create_pleasure_house(level: int = 1) -> PleasureHouseEngine:
    return PleasureHouseEngine(level=level)


def create_strip_club(level: int = 1) -> StripClubEngine:
    return StripClubEngine(level=level)


def create_beauty_salon(level: int = 1) -> BeautySalonEngine:
    return BeautySalonEngine(level=level)