"""Buildings & weekly effects — port of ``src/buildingsEngine.ts``."""

from __future__ import annotations

from dataclasses import dataclass, replace

from emporium_core.engines.employees import (
    fits_specialty,
    required_gender_for_specialty,
    specialization_weekly_effects,
    specialty_definition_of,
)
from emporium_core.game_types import Character, ExhaustionLevel, HealthLevel
from emporium_core.types import (
    AuxiliaryBuildingState,
    BuildingId,
    BuildingOperationalStatus,
    BuildingWeeklyEffects,
    Employee,
    EmployeeGender,
    EmployeeSpecialty,
    EscortContribution,
)


@dataclass(frozen=True, slots=True)
class BuildingWeeklyEffect:
    employee_training_bonus: float | None = None
    employee_morale_bonus: float | None = None
    roster_health_recovery: float | None = None
    escort_slots: int | None = None
    raid_risk_reduction: float | None = None
    raid_victory_bonus: float | None = None
    guard_posts: int | None = None
    leadership_relief: float | None = None
    scandal_risk_reduction: float | None = None
    auctioneer_sale_bonus: float | None = None
    nurse_bonus: float | None = None
    midwife_bonus: float | None = None
    bdsm_escape_reduction: float | None = None
    bdsm_training: float | None = None
    upkeep: float | None = None
    venue_revenue_bonus_percent: float | None = None
    quality_bonus_percent: float | None = None
    speed_bonus_percent: float | None = None
    risk_reduction_bonus_percent: float | None = None


@dataclass(frozen=True, slots=True)
class BuildingDefinition:
    id: BuildingId
    name: str
    short_description: str
    compatible_specialties: list[EmployeeSpecialty]
    required_employees: int
    construction_cost: float
    upgrade_costs: list[float]
    max_level: int
    effect_descriptions: list[str]
    weekly_effects_by_level: dict[int, BuildingWeeklyEffect]
    optional_specialties: list[EmployeeSpecialty] | None = None
    construction_weeks: int | None = None
    upgrade_weeks: int | None = None


BUILDING_DEFINITIONS: list[BuildingDefinition] = [
    BuildingDefinition(
        id="school",
        name="Школа",
        short_description="Повышает скорость профессионального обучения сотрудников.",
        compatible_specialties=["teacher"],
        required_employees=1,
        construction_cost=18000,
        upgrade_costs=[0, 12000, 22000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "+3 опыта в неделю сотрудникам компании.",
            "+5 опыта в неделю сотрудникам компании.",
            "+7 опыта в неделю сотрудникам компании.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(employee_training_bonus=3, speed_bonus_percent=5, upkeep=100),
            2: BuildingWeeklyEffect(employee_training_bonus=5, speed_bonus_percent=10, upkeep=200),
            3: BuildingWeeklyEffect(employee_training_bonus=7, speed_bonus_percent=15, upkeep=300),
        },
    ),
    BuildingDefinition(
        id="self_development_center",
        name="Центр саморазвития",
        short_description="Поддерживает мораль сотрудников и их профессиональный рост.",
        compatible_specialties=["coach"],
        required_employees=1,
        construction_cost=24000,
        upgrade_costs=[0, 15000, 26000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построен.",
            "+1 к недельному изменению морали сотрудников.",
            "+2 к недельному изменению морали сотрудников.",
            "+3 к недельному изменению морали сотрудников.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(employee_morale_bonus=1, speed_bonus_percent=5, upkeep=150),
            2: BuildingWeeklyEffect(employee_morale_bonus=2, speed_bonus_percent=10, upkeep=250),
            3: BuildingWeeklyEffect(employee_morale_bonus=3, speed_bonus_percent=15, upkeep=350),
        },
    ),
    BuildingDefinition(
        id="clinic",
        name="Клиника",
        short_description="Восстанавливает здоровье персонажей компании.",
        compatible_specialties=["clinician"],
        required_employees=1,
        construction_cost=28000,
        upgrade_costs=[0, 18000, 30000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "+2 здоровья в неделю персонажам компании.",
            "+4 здоровья в неделю персонажам компании.",
            "+6 здоровья в неделю персонажам компании.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(roster_health_recovery=2, quality_bonus_percent=5, upkeep=200),
            2: BuildingWeeklyEffect(roster_health_recovery=4, quality_bonus_percent=10, upkeep=300),
            3: BuildingWeeklyEffect(roster_health_recovery=6, quality_bonus_percent=15, upkeep=400),
        },
    ),
    BuildingDefinition(
        id="hospital",
        name="Больница",
        short_description="Медсёстры и акушерки принимают роды и лечат пациенток, психолог разбирается с персоналом.",
        compatible_specialties=["nurse", "midwife"],
        optional_specialties=["psychologist"],
        required_employees=2,
        construction_cost=45000,
        upgrade_costs=[0, 30000, 52000],
        construction_weeks=3,
        upgrade_weeks=3,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "Уход +10 очков качества, восстановление после родов 2 недели.",
            "Уход +20 очков качества, открыта операционная палата, восстановление 2–3 недели.",
            "Уход +32 очка качества, открыта реанимационная палата, восстановление 2–4 недели.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(nurse_bonus=4, midwife_bonus=6, quality_bonus_percent=10, upkeep=300),
            2: BuildingWeeklyEffect(nurse_bonus=8, midwife_bonus=12, quality_bonus_percent=20, upkeep=500),
            3: BuildingWeeklyEffect(nurse_bonus=12, midwife_bonus=20, quality_bonus_percent=32, upkeep=700),
        },
    ),
    BuildingDefinition(
        id="caravan_depot",
        name="Караванная станция",
        short_description="Сопровождающие выходят на маршруты и усиливают экипаж караванов и отрядов при нападениях.",
        compatible_specialties=["escort"],
        required_employees=1,
        construction_cost=22000,
        upgrade_costs=[0, 16000, 28000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "1 сопровождающий в экипаже каждой поездки.",
            "2 сопровождающих в экипаже каждой поездки; риск нападения −12 п.п., шанс победы в бою +6 п.п.",
            "3 сопровождающих в экипаже каждой поездки; риск нападения −25 п.п., шанс победы в бою +12 п.п.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(escort_slots=1, risk_reduction_bonus_percent=4, upkeep=150),
            2: BuildingWeeklyEffect(escort_slots=2, raid_risk_reduction=12, raid_victory_bonus=6, risk_reduction_bonus_percent=8, upkeep=250),
            3: BuildingWeeklyEffect(escort_slots=3, raid_risk_reduction=25, raid_victory_bonus=12, risk_reduction_bonus_percent=12, upkeep=350),
        },
    ),
    BuildingDefinition(
        id="guard_post",
        name="Охранный пост",
        short_description="Охранники усиливают режим содержания и снижают вероятность побега пленных.",
        compatible_specialties=["guard"],
        required_employees=1,
        construction_cost=20000,
        upgrade_costs=[0, 14000, 26000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "1 охранник на смене: шанс побега −8 п.п.",
            "2 охранника на смене: шанс побега −16 п.п.",
            "3 охранника на смене: шанс побега −24 п.п.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(guard_posts=1, risk_reduction_bonus_percent=4, upkeep=120),
            2: BuildingWeeklyEffect(guard_posts=2, risk_reduction_bonus_percent=8, upkeep=240),
            3: BuildingWeeklyEffect(guard_posts=3, risk_reduction_bonus_percent=12, upkeep=360),
        },
    ),
    BuildingDefinition(
        id="bdsm_room",
        name="БДСМ-комната",
        short_description="Госпожа и мастер работают с рабынями дома удовольствия: воспитывают покорность и исключают побег.",
        compatible_specialties=["mistress", "master"],
        optional_specialties=["janitor"],
        required_employees=2,
        construction_cost=34000,
        upgrade_costs=[0, 20000, 36000],
        construction_weeks=3,
        upgrade_weeks=3,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "Воспитание рабынь: +2 покорности в неделю, риск побега −8 п.п.",
            "Углублённое воспитание: +4 покорности в неделю, риск побега −15 п.п.",
            "Полный режим: +6 покорности в неделю, риск побега −22 п.п.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(bdsm_escape_reduction=8, bdsm_training=2, risk_reduction_bonus_percent=6, upkeep=180),
            2: BuildingWeeklyEffect(bdsm_escape_reduction=15, bdsm_training=4, risk_reduction_bonus_percent=12, upkeep=320),
            3: BuildingWeeklyEffect(bdsm_escape_reduction=22, bdsm_training=6, risk_reduction_bonus_percent=18, upkeep=460),
        },
    ),
    BuildingDefinition(
        id="ceo_office",
        name="Канцелярия CEO",
        short_description="Секретарь разгружает главного героя, отводя часть накопленного истощения.",
        compatible_specialties=["secretary"],
        required_employees=1,
        construction_cost=26000,
        upgrade_costs=[0, 17000, 30000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "Главный герой теряет на 3 очка истощения меньше в неделю.",
            "Главный герой теряет на 6 очков истощения меньше в неделю.",
            "Главный герой теряет на 10 очков истощения меньше в неделю.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(leadership_relief=3, speed_bonus_percent=5, upkeep=140),
            2: BuildingWeeklyEffect(leadership_relief=6, speed_bonus_percent=10, upkeep=260),
            3: BuildingWeeklyEffect(leadership_relief=10, speed_bonus_percent=15, upkeep=380),
        },
    ),
    BuildingDefinition(
        id="auction_house",
        name="Аукционный дом",
        short_description="Аукционист повышает выручку с продажи товаров; оценщик — дополнительный пост. Автооценка работает всегда.",
        compatible_specialties=["auctioneer"],
        optional_specialties=["appraiser"],
        required_employees=1,
        construction_cost=32000,
        upgrade_costs=[0, 21000, 36000],
        construction_weeks=3,
        upgrade_weeks=3,
        max_level=3,
        effect_descriptions=[
            "Не построен.",
            "Аукционист: +5% к выручке от продажи товаров.",
            "Аукционист: +10% к выручке от продажи товаров.",
            "Аукционист: +15% к выручке от продажи товаров.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(auctioneer_sale_bonus=5, venue_revenue_bonus_percent=5, upkeep=200),
            2: BuildingWeeklyEffect(auctioneer_sale_bonus=10, venue_revenue_bonus_percent=10, upkeep=350),
            3: BuildingWeeklyEffect(auctioneer_sale_bonus=15, venue_revenue_bonus_percent=15, upkeep=500),
        },
    ),
    BuildingDefinition(
        id="legal_dept",
        name="Юридический отдел",
        short_description="Юрист готовит сделки так, чтобы они реже заканчивались скандалом.",
        compatible_specialties=["lawyer"],
        required_employees=1,
        construction_cost=30000,
        upgrade_costs=[0, 19000, 34000],
        construction_weeks=2,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построена.",
            "Риск скандала по сделкам с пленными −5 п.п.",
            "Риск скандала по сделкам с пленными −10 п.п.",
            "Риск скандала по сделкам с пленными −18 п.п.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(scandal_risk_reduction=5, risk_reduction_bonus_percent=6, upkeep=160),
            2: BuildingWeeklyEffect(scandal_risk_reduction=10, risk_reduction_bonus_percent=12, upkeep=280),
            3: BuildingWeeklyEffect(scandal_risk_reduction=18, risk_reduction_bonus_percent=18, upkeep=400),
        },
    ),
    BuildingDefinition(
        id="training_grounds",
        name="Тренировочные площадки",
        short_description="Тренеры готовят оперативников к аренным боям: снижают истощение, повышают успех связывания, открывают тактики.",
        compatible_specialties=["trainer"],
        required_employees=1,
        construction_cost=40000,
        upgrade_costs=[0, 25000, 45000],
        construction_weeks=3,
        upgrade_weeks=2,
        max_level=3,
        effect_descriptions=[
            "Не построены.",
            "Тренер на посту: аренное истощение −15%, успех связывания +10%, доступна тактика «Удерживающий огонь».",
            "Два тренера: истощение −25%, успех связывания +20%, открыта тактика «Тактический переброс».",
            "Штаб-квартира тренеров: истощение −35%, успех связывания +30%, открыта тактика «Командирский вызов», бонус к спонсорским контрактам +15%.",
        ],
        weekly_effects_by_level={
            1: BuildingWeeklyEffect(quality_bonus_percent=5, risk_reduction_bonus_percent=5, speed_bonus_percent=3, upkeep=300),
            2: BuildingWeeklyEffect(quality_bonus_percent=10, risk_reduction_bonus_percent=10, speed_bonus_percent=6, upkeep=500),
            3: BuildingWeeklyEffect(quality_bonus_percent=15, risk_reduction_bonus_percent=15, speed_bonus_percent=10, venue_revenue_bonus_percent=5, upkeep=700),
        },
    ),
]


def create_initial_buildings() -> list[AuxiliaryBuildingState]:
    return [AuxiliaryBuildingState(id=d.id, level=0, assigned_employee_ids=[]) for d in BUILDING_DEFINITIONS]


def get_building_definition(building_id: BuildingId) -> BuildingDefinition:
    definition = next((b for b in BUILDING_DEFINITIONS if b.id == building_id), None)
    if not definition:
        raise ValueError(f"Unknown building id: {building_id}")
    return definition


def optional_post_count(definition: BuildingDefinition) -> int:
    return len(definition.optional_specialties) if definition.optional_specialties else 0


def total_post_count(definition: BuildingDefinition) -> int:
    return definition.required_employees + optional_post_count(definition)


def specialties_for_slot(definition: BuildingDefinition, slot_index: int) -> list[EmployeeSpecialty]:
    if slot_index < definition.required_employees:
        return definition.compatible_specialties
    optional = definition.optional_specialties or []
    item = optional[slot_index - definition.required_employees] if 0 <= slot_index - definition.required_employees < len(optional) else None
    return [item] if item else []


def get_building_status(
    building: AuxiliaryBuildingState,
    employees: list[Employee],
) -> BuildingOperationalStatus:
    if building.level <= 0:
        return "unbuilt"
    definition = get_building_definition(building.id)
    assigned = [
        employee
        for employee in employees
        if employee.id in building.assigned_employee_ids
        and employee.status == "active"
        and employee.assigned_building_id == building.id
        and employee.specialty in definition.compatible_specialties
        and fits_specialty(employee.specialty, employee.gender)
    ]
    return "unstaffed" if len(assigned) < definition.required_employees else "operating"


def gender_lock_note(specialty: EmployeeSpecialty) -> str | None:
    required: EmployeeGender | None = required_gender_for_specialty(specialty)
    if not required:
        return None
    return "только женщина" if required == "women" else "только мужчина"


@dataclass(frozen=True, slots=True)
class PostCompatibility:
    compatible: bool
    reason: str | None


def check_post_compatibility(
    employee: Employee,
    building: AuxiliaryBuildingState,
    slot_index: int,
) -> PostCompatibility:
    definition = get_building_definition(building.id)
    accepted = specialties_for_slot(definition, slot_index)
    if employee.specialty not in accepted:
        labels = " / ".join(specialty_definition_of(s).label for s in accepted)
        return PostCompatibility(False, f"Требуется специальность: {labels}.")
    if not fits_specialty(employee.specialty, employee.gender):
        return PostCompatibility(False, f"Пост «{specialty_definition_of(employee.specialty).role}» {gender_lock_note(employee.specialty)}.")
    return PostCompatibility(True, None)


def get_compatible_employees(
    building: AuxiliaryBuildingState,
    employees: list[Employee],
    slot_index: int | None = None,
) -> list[Employee]:
    definition = get_building_definition(building.id)
    has_open_slots = len(building.assigned_employee_ids) < total_post_count(definition)
    accepted = definition.compatible_specialties if slot_index is None else specialties_for_slot(definition, slot_index)
    return [
        employee
        for employee in employees
        if employee.status == "active"
        and employee.specialty in accepted
        and fits_specialty(employee.specialty, employee.gender)
        and (not employee.assigned_building_id or employee.assigned_building_id == building.id)
        and (employee.id in building.assigned_employee_ids or has_open_slots)
    ]


def building_action_weeks(building: AuxiliaryBuildingState) -> int:
    definition = get_building_definition(building.id)
    if building.level <= 0:
        return max(0, int(definition.construction_weeks or 0))
    if building.level >= definition.max_level:
        return 0
    return max(0, int(definition.upgrade_weeks or 0))


def get_building_action_cost(building: AuxiliaryBuildingState) -> float | None:
    definition = get_building_definition(building.id)
    if building.level <= 0:
        return definition.construction_cost
    if building.level >= definition.max_level:
        return None
    return definition.upgrade_costs[building.level] if building.level < len(definition.upgrade_costs) else None


@dataclass(frozen=True, slots=True)
class BuildingUpgradeStartResult:
    buildings: list[AuxiliaryBuildingState]
    cost: float
    started: bool
    completed: bool
    weeks: int
    target_level: int


def start_building_upgrade(
    buildings: list[AuxiliaryBuildingState],
    building_id: BuildingId,
) -> BuildingUpgradeStartResult | None:
    building = next((item for item in buildings if item.id == building_id), None)
    if not building:
        return None
    if (building.upgrade_weeks_remaining or 0) > 0:
        return None
    cost = get_building_action_cost(building)
    if cost is None:
        return None
    target_level = building.level + 1
    weeks = building_action_weeks(building)
    if weeks <= 0:
        return BuildingUpgradeStartResult(
            buildings=[replace(item, level=target_level, upgrade_weeks_remaining=0, upgrade_target_level=None) if item.id == building_id else item for item in buildings],
            cost=cost,
            started=False,
            completed=True,
            weeks=0,
            target_level=target_level,
        )
    return BuildingUpgradeStartResult(
        buildings=[replace(item, upgrade_weeks_remaining=weeks, upgrade_target_level=target_level) if item.id == building_id else item for item in buildings],
        cost=cost,
        started=True,
        completed=False,
        weeks=weeks,
        target_level=target_level,
    )


@dataclass(frozen=True, slots=True)
class BuildingUpgradeAdvanceResult:
    buildings: list[AuxiliaryBuildingState]
    completed_ids: list[BuildingId]


def advance_building_upgrades(buildings: list[AuxiliaryBuildingState]) -> BuildingUpgradeAdvanceResult:
    completed_ids: list[BuildingId] = []
    next_buildings: list[AuxiliaryBuildingState] = []
    for item in buildings:
        remaining = max(0, int(item.upgrade_weeks_remaining or 0))
        if remaining <= 0:
            if item.upgrade_weeks_remaining:
                next_buildings.append(replace(item, upgrade_weeks_remaining=0, upgrade_target_level=None))
            else:
                next_buildings.append(item)
            continue
        if remaining <= 1:
            definition = get_building_definition(item.id)
            target = min(definition.max_level, max(item.level + 1, int(item.upgrade_target_level if item.upgrade_target_level is not None else item.level + 1)))
            completed_ids.append(item.id)
            next_buildings.append(replace(item, level=target, upgrade_weeks_remaining=0, upgrade_target_level=None))
            continue
        next_buildings.append(replace(item, upgrade_weeks_remaining=remaining - 1))
    return BuildingUpgradeAdvanceResult(buildings=next_buildings, completed_ids=completed_ids)


def calculate_building_weekly_effects(
    buildings: list[AuxiliaryBuildingState],
    employees: list[Employee],
) -> BuildingWeeklyEffects:
    effects = BuildingWeeklyEffects()
    for building in buildings:
        if get_building_status(building, employees) != "operating":
            continue
        definition = get_building_definition(building.id)
        level_effects = definition.weekly_effects_by_level.get(building.level, BuildingWeeklyEffect())
        effects.operational_building_ids.append(building.id)
        effects.employee_training_bonus += level_effects.employee_training_bonus or 0
        effects.employee_morale_bonus += level_effects.employee_morale_bonus or 0
        effects.roster_health_recovery += level_effects.roster_health_recovery or 0
        effects.guard_strength += level_effects.guard_posts or 0
        effects.leadership_relief += level_effects.leadership_relief or 0
        effects.scandal_risk_reduction += level_effects.scandal_risk_reduction or 0
        effects.auctioneer_sale_bonus += level_effects.auctioneer_sale_bonus or 0
        effects.raid_risk_reduction += level_effects.raid_risk_reduction or 0
        effects.raid_victory_bonus += level_effects.raid_victory_bonus or 0
        effects.nurse_bonus += level_effects.nurse_bonus or 0
        effects.midwife_bonus += level_effects.midwife_bonus or 0
        effects.bdsm_escape_reduction += level_effects.bdsm_escape_reduction or 0
        effects.bdsm_training += level_effects.bdsm_training or 0
        effects.buildings_upkeep += level_effects.upkeep or 0
        effects.venue_revenue_bonus_percent += level_effects.venue_revenue_bonus_percent or 0
        effects.quality_bonus_percent += level_effects.quality_bonus_percent or 0
        effects.speed_bonus_percent += level_effects.speed_bonus_percent or 0
        effects.risk_reduction_bonus_percent += level_effects.risk_reduction_bonus_percent or 0

        escorts = [
            employee
            for employee in employees
            if employee.id in building.assigned_employee_ids and employee.status == "active"
        ]
        for escort in escorts:
            for _ in range(level_effects.escort_slots or 0):
                effects.escort_crew.append(EscortContribution(name=escort.name, skill=escort.skill, loyalty=escort.morale))

        for employee in escorts:
            spec_effects = specialization_weekly_effects(employee.specialty)
            effects.venue_revenue_bonus_percent += spec_effects.venue_revenue_bonus_percent
            effects.quality_bonus_percent += spec_effects.quality_bonus_percent
            effects.speed_bonus_percent += spec_effects.speed_bonus_percent
            effects.risk_reduction_bonus_percent += spec_effects.risk_reduction_bonus_percent

    return effects


def health_from_exact(health: float) -> HealthLevel:
    if health > 90:
        return "Pristine"
    if health > 75:
        return "Good"
    if health > 55:
        return "Fair"
    if health > 30:
        return "Poor"
    return "Critical"


def exhaustion_from_exact(exhaustion: float) -> ExhaustionLevel:
    if exhaustion > 75:
        return "Burned Out"
    if exhaustion > 50:
        return "Exhausted"
    if exhaustion > 25:
        return "Tired"
    return "Rested"


def apply_clinic_recovery(roster: list[Character], recovery: float) -> list[Character]:
    if recovery <= 0:
        return roster
    result: list[Character] = []
    for character in roster:
        exact_health = min(100, character.exactHealth + recovery)
        result.append(replace(character, exactHealth=exact_health, healthLevel=health_from_exact(exact_health)))
    return result