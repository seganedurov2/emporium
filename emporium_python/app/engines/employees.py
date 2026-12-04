from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
import random
import math


BASE_EMPLOYEE_SLOTS = 12
HIRING_SLOT_BASE_COST = 6000
HIRING_SLOT_COST_GROWTH = 0.10
HIRING_SLOT_UPKEEP = 150
EMPLOYEE_CANDIDATE_CAP = 5
EXPERIENCE_PER_SKILL_POINT = 100
DEFAULT_CONTRACT_WEEKS = 12
CONTRACT_RENEWAL_MORALE = 60
CONTRACT_RENEWAL_WEEKS = 12


EMPLOYEE_SPECIALTIES: Dict[str, Dict[str, Any]] = {
    "teacher": {"id": "teacher", "label": "Преподавание", "role": "Преподаватель", "wage_range": [650, 1250]},
    "coach": {"id": "coach", "label": "Саморазвитие", "role": "Коуч", "wage_range": [700, 1350]},
    "clinician": {"id": "clinician", "label": "Медицина", "role": "Медицинский специалист", "wage_range": [850, 1600]},
    "nurse": {"id": "nurse", "label": "Медсестра", "role": "Медсестра", "wage_range": [900, 1750]},
    "midwife": {"id": "midwife", "label": "Акушерство", "role": "Акушерка", "wage_range": [1150, 2150]},
    "psychologist": {"id": "psychologist", "label": "Психология", "role": "Психолог", "wage_range": [1000, 1900]},
    "escort": {"id": "escort", "label": "Сопровождение", "role": "Сопровождающий каравана", "wage_range": [900, 1700]},
    "guard": {"id": "guard", "label": "Охрана", "role": "Охранник", "wage_range": [750, 1450]},
    "secretary": {"id": "secretary", "label": "Секретариат", "role": "Секретарь", "wage_range": [800, 1500]},
    "lawyer": {"id": "lawyer", "label": "Право", "role": "Юрист", "wage_range": [1200, 2400]},
    "attendant": {"id": "attendant", "label": "Зона отдыха", "role": "Смотритель зоны отдыха", "wage_range": [600, 1200]},
    "mistress": {"id": "mistress", "label": "Госпожа", "role": "Госпожа (БДСМ-комната)", "wage_range": [1100, 2200], "required_gender": "women"},
    "master": {"id": "master", "label": "Мастер", "role": "Мастер (БДСМ-комната)", "wage_range": [1100, 2200], "required_gender": "men"},
    "janitor": {"id": "janitor", "label": "Уборка", "role": "Уборщик (БДСМ-комната)", "wage_range": [500, 950]},
    "auctioneer": {"id": "auctioneer", "label": "Аукционный дом", "role": "Аукционист", "wage_range": [1000, 2000]},
    "appraiser": {"id": "appraiser", "label": "Оценка товаров", "role": "Оценщик товаров", "wage_range": [900, 1800]},
    "dj": {"id": "dj", "label": "Диджей", "role": "Диджей (стрип-клуб)", "wage_range": [850, 1650]},
    "administrator": {"id": "administrator", "label": "Администрирование", "role": "Администратор (стрип-клуб)", "wage_range": [950, 1850]},
    "financier": {"id": "financier", "label": "Финансы", "role": "Финансист рынка", "wage_range": [1100, 2100]},
    "trainer": {"id": "trainer", "label": "Тренер арены", "role": "Тренер (Тренировочные площадки)", "wage_range": [1200, 2300]},
}

EMPLOYEE_SPECIALTY_IDS = [
    "teacher", "coach", "clinician", "nurse", "midwife", "psychologist", "escort",
    "guard", "secretary", "lawyer", "attendant", "mistress", "master", "janitor",
    "auctioneer", "appraiser", "dj", "administrator", "financier", "trainer"
]

SPECIALIZATION_WEEKLY_EFFECTS = {
    "teacher": {"speed_bonus_percent": 5},
    "coach": {"quality_bonus_percent": 4},
    "clinician": {"quality_bonus_percent": 8},
    "nurse": {"quality_bonus_percent": 5},
    "midwife": {"quality_bonus_percent": 5},
    "psychologist": {"risk_reduction_bonus_percent": 4},
    "escort": {"risk_reduction_bonus_percent": 6},
    "guard": {"risk_reduction_bonus_percent": 4},
    "secretary": {"speed_bonus_percent": 6},
    "lawyer": {"risk_reduction_bonus_percent": 7},
    "attendant": {"quality_bonus_percent": 3},
    "mistress": {"risk_reduction_bonus_percent": 8},
    "master": {"risk_reduction_bonus_percent": 8},
    "janitor": {"quality_bonus_percent": 2},
    "auctioneer": {"venue_revenue_bonus_percent": 7},
    "appraiser": {"venue_revenue_bonus_percent": 5},
    "dj": {"venue_revenue_bonus_percent": 6},
    "administrator": {"venue_revenue_bonus_percent": 5, "quality_bonus_percent": 3},
    "financier": {"venue_revenue_bonus_percent": 9},
    "trainer": {"quality_bonus_percent": 5, "risk_reduction_bonus_percent": 5, "speed_bonus_percent": 3},
}


def next_hiring_slot_cost(hiring_slots: int) -> int:
    extra_slots = max(0, hiring_slots - BASE_EMPLOYEE_SLOTS)
    return int(round(HIRING_SLOT_BASE_COST * math.pow(1.0 + HIRING_SLOT_COST_GROWTH, float(extra_slots))))


def hiring_slot_upkeep(hiring_slots: int) -> int:
    return max(0, hiring_slots - BASE_EMPLOYEE_SLOTS) * HIRING_SLOT_UPKEEP


def quote_hiring_slot(hiring_slots: int, funds: int) -> Dict[str, Any]:
    cost = next_hiring_slot_cost(hiring_slots)
    return {
        "cost": cost,
        "affordable": funds >= cost,
        "slots_after": hiring_slots + 1,
        "upkeep": HIRING_SLOT_UPKEEP,
    }


def specialty_definition_of(specialty: str) -> Dict[str, Any]:
    return EMPLOYEE_SPECIALTIES.get(specialty, {})


def required_gender_for_specialty(specialty: str) -> Optional[str]:
    defn = EMPLOYEE_SPECIALTIES.get(specialty, {})
    return defn.get("required_gender")


def fits_specialty(specialty: str, gender: str) -> bool:
    required = required_gender_for_specialty(specialty)
    if required is None:
        return True
    return gender == required


def specialty_wage_range(specialty: str) -> List[int]:
    defn = EMPLOYEE_SPECIALTIES.get(specialty, {})
    return defn.get("wage_range", [0, 0])


def mid_specialty_wage(specialty: str) -> int:
    range_ = specialty_wage_range(specialty)
    min_val, max_val = range_[0], range_[1]
    return int(round(((min_val + max_val) / 2.0) / 50.0) * 50)


def specialization_weekly_effects(specialty: str) -> Dict[str, int]:
    effects = SPECIALIZATION_WEEKLY_EFFECTS.get(specialty, {})
    return {
        "venue_revenue_bonus_percent": effects.get("venue_revenue_bonus_percent", 0),
        "quality_bonus_percent": effects.get("quality_bonus_percent", 0),
        "speed_bonus_percent": effects.get("speed_bonus_percent", 0),
        "risk_reduction_bonus_percent": effects.get("risk_reduction_bonus_percent", 0),
    }


FEMALE_NAMES = ["Мария", "София", "Анна", "Ирина", "Елена", "Ольга", "Дарья", "Ксения", "Вера", "Полина"]
MALE_NAMES = ["Алексей", "Даниил", "Михаил", "Тимур", "Давид", "Игорь", "Пётр", "Артём", "Роман", "Никита"]
LAST_NAMES_EMP = ["Орлов", "Волков", "Морозова", "Соколова", "Власов", "Ким", "Новак", "Ковалёв", "Сантос", "Феррейра"]


def create_employee_candidates(
    count: int = EMPLOYEE_CANDIDATE_CAP,
    priority_specialties: Optional[List[str]] = None,
    rotation_offset: int = 0
) -> List[Dict[str, Any]]:
    if priority_specialties is None:
        priority_specialties = []
    total = len(EMPLOYEE_SPECIALTY_IDS)
    offset = ((rotation_offset % total) + total) % total
    rotation = EMPLOYEE_SPECIALTY_IDS.copy()
    rotation = rotation[-offset:] + rotation[:-offset] if offset else rotation
    sequence = priority_specialties + rotation
    result = []
    for i in range(max(0, count)):
        specialty = sequence[i % len(sequence)]
        defn = specialty_definition_of(specialty)
        gender = defn.get("required_gender", "")
        if not gender:
            gender = "women" if random.random() < 0.5 else "men"
        skill = random.randint(35, 70)
        wage_span = defn.get("wage_range", [0, 0])[1] - defn.get("wage_range", [0, 0])[0]
        weekly_wage = int(round((defn.get("wage_range", [0, 0])[0] + float(skill - 35) / 65.0 * wage_span) / 50.0) * 50)
        first_names = FEMALE_NAMES if gender == "women" else MALE_NAMES
        name = f"{random.choice(first_names)} {random.choice(LAST_NAMES_EMP)}"
        result.append({
            "id": f"emp_{random.randint(10000000, 99999999)}",
            "name": name,
            "specialty": specialty,
            "gender": gender,
            "skill": skill,
            "experience": random.randint(0, 59),
            "morale": random.randint(70, 90),
            "weekly_wage": weekly_wage,
            "image": "",
            "model3d": "",
        })
    return result


def refresh_employee_candidates(
    candidates: List[Dict[str, Any]],
    week: int,
    cap: int = EMPLOYEE_CANDIDATE_CAP,
    priority_specialties: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    if priority_specialties is None:
        priority_specialties = []
    missing = max(0, cap - len(candidates))
    if missing == 0:
        return candidates
    new_candidates = create_employee_candidates(missing, priority_specialties, abs(week))
    return candidates + new_candidates


def get_employee_wages(employees: List[Dict[str, Any]]) -> int:
    return sum(emp.get("weekly_wage", 0) for emp in employees if emp.get("status") == "active")


def advance_employees_week(
    employees: List[Dict[str, Any]],
    effects: Dict[str, Any],
    week: int = 0
) -> Dict[str, Any]:
    wages_paid = 0
    logs = []
    expired_employee_ids = []
    renewed_contracts = 0
    expired_contracts = 0
    advanced = []

    for emp in employees:
        if emp.get("status") != "active":
            advanced.append(emp)
            continue
        wages_paid += emp.get("weekly_wage", 0)
        assigned_bonus = 2 if emp.get("assigned_building_id") else 0
        gained_experience = assigned_bonus + effects.get("employee_training_bonus", 0)
        experience = emp.get("experience", 0) + gained_experience
        skill = emp.get("skill", 0)
        skill_increased = False
        while experience >= EXPERIENCE_PER_SKILL_POINT and skill < 100:
            experience -= EXPERIENCE_PER_SKILL_POINT
            skill += 1
            skill_increased = True
        if skill >= 100:
            experience = 0
        if skill_increased:
            logs.append(f"{emp['name']} improved {emp['specialty']} skill to {skill}.")
        morale_delta = (1 if emp.get("assigned_building_id") else -1) + effects.get("employee_morale_bonus", 0)
        morale = max(0, min(100, emp.get("morale", 0) + morale_delta))
        good_weeks_streak = 0
        if morale >= CONTRACT_RENEWAL_MORALE:
            good_weeks_streak = min(100, (emp.get("good_weeks_streak", 0) or 0) + 1)
        advanced.append({
            **emp,
            "experience": experience,
            "skill": skill,
            "morale": morale,
            "good_weeks_streak": good_weeks_streak,
        })

    updated = []
    for emp in advanced:
        if emp.get("status") != "active":
            updated.append(emp)
            continue
        contract_end = emp.get("contract_end_week", 0)
        if contract_end > 0 and contract_end <= week:
            if emp.get("morale", 0) >= CONTRACT_RENEWAL_MORALE:
                new_emp = emp.copy()
                new_emp["contract_end_week"] = week + CONTRACT_RENEWAL_WEEKS
                logs.append(f"{emp['name']} продлил(а) контракт на {CONTRACT_RENEWAL_WEEKS} недель (мораль {emp['morale']}).")
                renewed_contracts += 1
                updated.append(new_emp)
            else:
                expired_contracts += 1
                expired_employee_ids.append(emp["id"])
        else:
            updated.append(emp)

    return {
        "employees": updated,
        "wages_paid": wages_paid,
        "logs": logs,
        "expired_employee_ids": expired_employee_ids,
        "renewed_contracts": renewed_contracts,
        "expired_contracts": expired_contracts,
    }