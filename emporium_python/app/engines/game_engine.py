from typing import Any, Optional, List, Dict
from pydantic import BaseModel
from datetime import datetime
import random


# Use plain dicts for regions to avoid pydantic v1 issues
REGIONS: List[Dict[str, str]] = [
    {"id": "01_north_america", "name": "Северная Америка и Карибы", "code": "01"},
    {"id": "02_south_america", "name": "Южная Америка", "code": "02"},
    {"id": "03_western_europe", "name": "Западная Европа и Скандинавия", "code": "03"},
    {"id": "04_eastern_europe", "name": "Восточная Европа и Балканы", "code": "04"},
    {"id": "05_middle_east", "name": "Ближний Восток и Кавказ", "code": "05"},
    {"id": "06_north_africa", "name": "Северная Африка и Сахель", "code": "06"},
    {"id": "07_west_africa", "name": "Западная Африка", "code": "07"},
    {"id": "08_central_africa", "name": "Центральная Африка", "code": "08"},
    {"id": "09_east_south_africa", "name": "Восточная и Южная Африка", "code": "09"},
    {"id": "10_central_asia", "name": "Центральная Азия и Сибирь", "code": "10"},
    {"id": "11_east_asia", "name": "Восточная Азия", "code": "11"},
    {"id": "12_south_asia", "name": "Южная Азия", "code": "12"},
    {"id": "13_southeast_asia", "name": "Юго-Восточная Азия", "code": "13"},
    {"id": "14_australia_oceania", "name": "Австралия и Океания", "code": "14"},
    {"id": "15_roma", "name": "Диаспора рома", "code": "15"},
    {"id": "16_jewish_diaspora", "name": "Еврейская диаспора", "code": "16"},
    {"id": "17_pacific_islands", "name": "Тихоокеанские острова", "code": "17"},
    {"id": "99_ceo", "name": "Исполнительный совет (CEO)", "code": "99"},
]


FIRST_NAMES = {
    "men": ["Александр", "Маркус", "Дмитрий", "Тарик", "Матео", "Кэндзи", "Кваме", "Лиам", "Сантьяго", "Ибрагим"],
    "women": ["Елена", "Амина", "Мэй", "София", "Фатима", "Изабелла", "Зара", "Шанталь", "Юки", "Ниа"],
    "trans": ["Алекс", "Джордан", "Тейлор", "Морган", "Кейси", "Сэм", "Райли", "Эйвери"],
}

LAST_NAMES = ["Вэнс", "Стерлинг", "Куросава", "Аль-Хасан", "Новак", "Сильва", "О'Коннор", "Дюбуа", "Мендоса", "Танака"]

ROLES = [
    "Master Operative", "Senior Agent", "Logistics Expert",
    "Negotiator", "Security Chief", "Accountant"
]

HEALTH_LEVELS = ["Pristine", "Healthy", "Wounded", "Critical"]
EXHAUSTION_LEVELS = ["Rested", "Tired", "Exhausted", "Burnout"]


class Character:
    def __init__(
        self,
        id: str,
        name: str,
        gender: str,
        region: str,
        region_name: str,
        country: str,
        city: str,
        age: int,
        role: str,
        price: int,
        skill: int,
        loyalty: int,
        image: str = "",
        model3d: str = "",
        assigned_venue: str = "trade",
        managerial_role: str = "none",
        health_level: str = "Pristine",
        exhaustion_level: str = "Rested",
        exact_health: int = 95,
        exact_exhaustion: int = 15,
        submission: int = 50,
        pleasure_stats: dict = None,
    ):
        self.id = id
        self.name = name
        self.gender = gender
        self.region = region
        self.region_name = region_name
        self.country = country
        self.city = city
        self.age = age
        self.role = role
        self.price = price
        self.skill = skill
        self.loyalty = loyalty
        self.image = image
        self.model3d = model3d
        self.assigned_venue = assigned_venue
        self.managerial_role = managerial_role
        self.health_level = health_level
        self.exhaustion_level = exhaustion_level
        self.exact_health = exact_health
        self.exact_exhaustion = exact_exhaustion
        self.submission = submission
        self.pleasure_stats = pleasure_stats or {"vaginal_count": 0, "anal_count": 0, "total_earnings": 0}

    def dict(self) -> Dict[str, Any]:
        return self.__dict__.copy()


def get_region_by_id(region_id: str) -> Optional[Dict[str, str]]:
    for r in REGIONS:
        if r["id"] == region_id:
            return r
    return None


def generate_character(region_id: Optional[str] = None, gender_override: Optional[str] = None) -> Character:
    reg = None
    if region_id:
        reg = get_region_by_id(region_id)
    if not reg:
        reg = random.choice(REGIONS)

    gender_rand = random.random()
    gender = gender_override
    if not gender:
        if gender_rand < 0.48:
            gender = "women"
        elif gender_rand < 0.96:
            gender = "men"
        else:
            gender = "trans"

    name_list = FIRST_NAMES.get(gender, FIRST_NAMES["men"])
    name = f"{random.choice(name_list)} {random.choice(LAST_NAMES)}"

    skill = random.randint(30, 89)
    price = int(skill * 250 + random.uniform(0, 5000))
    role = random.choice(ROLES)

    return Character(
        id=f"char_{random.randint(1000000, 9999999)}",
        name=name,
        gender=gender,
        region=reg["id"],
        region_name=reg["name"],
        country=reg["name"],
        city=reg["name"],
        age=random.randint(18, 60),
        role=role,
        price=price,
        skill=skill,
        loyalty=random.randint(60, 99),
        submission=random.randint(40, 89),
    )