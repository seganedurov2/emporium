"""Beauty salon data — port of ``src/beautySalonEngine.ts`` (data-only module)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TreatmentCategory = Literal[
    "hair_color", "hair_length", "hairstyle", "facial_hair", "body_hair", "tanning", "skin"
]


@dataclass(frozen=True, slots=True)
class TreatmentType:
    id: str
    name: str
    category: TreatmentCategory
    base_cost: float
    time_hours: float
    supplies_consumed: float
    description: str


TREATMENTS: list[TreatmentType] = [
    TreatmentType("t_hair_color", "Профессиональное окрашивание волос", "hair_color", 150, 2, 3, "Премиальное окрашивание в яркие или естественные оттенки."),
    TreatmentType("t_hair_length", "Наращивание и укладка волос", "hair_length", 200, 3, 4, "Наращивание длины и структурная укладка."),
    TreatmentType("t_hairstyle", "Стрижка и укладка от дизайнера", "hairstyle", 120, 1.5, 2, "Современная стрижка и укладка."),
    TreatmentType("t_facial_hair", "Уход за бородой и лицом", "facial_hair", 90, 1, 1, "Точное подстригание, бритьё и уход за кожей."),
    TreatmentType("t_body_hair", "Уход за телом и интимной зоной", "body_hair", 180, 2.5, 4, "Полное гладкое удаление волос и уход за кожей."),
    TreatmentType("t_tanning", "Загар в солярии / spray-тан", "tanning", 110, 1, 2, "Золотисто-бронзовый загар."),
    TreatmentType("t_skin_condition", "Омолаживающий уход за лицом", "skin", 220, 2, 3, "Глубокая очистка, пилинг и увлажнение."),
]


@dataclass(frozen=True, slots=True)
class ManagerTrait:
    id: str
    name: str
    effect_description: str
    capacity_bonus: float
    client_bonus: float
    tip_bonus: float
    cost_modifier: float


MANAGER_TRAITS: list[ManagerTrait] = [
    ManagerTrait("mt_master_stylist", "Мастер-стилист", "+25% к удовлетворённости клиентов и чаевым", 0, 0.15, 0.25, 1.0),
    ManagerTrait("mt_efficient_supply", "Оптимизатор расходников", "-20% к стоимости расходников для процедур", 0, 0, 0, 0.8),
    ManagerTrait("mt_high_capacity", "Руководитель по потоку", "+2 рабочих места", 2, 0.2, 0, 1.1),
    ManagerTrait("mt_charisma", "Обаятельный хозяин", "+30% к притоку внешних клиентов", 0, 0.3, 0.1, 1.05),
    ManagerTrait("mt_frugal", "Строгий бухгалтер", "-15% к операционным расходам салона", 0, -0.05, 0, 0.85),
    ManagerTrait("mt_perfectionist", "Стандарты перфекциониста", "+40% к чаевым, +10% к расходу расходников", 0, 0.1, 0.4, 1.1),
    ManagerTrait("mt_fast_paced", "Мастер скорости", "-30% к времени проведения процедур", 1, 0.1, 0, 1.0),
    ManagerTrait("mt_networker", "VIP-контакты", "Привлекает состоятельных клиентов из селебрити", 0, 0.25, 0.2, 1.15),
]


@dataclass(frozen=True, slots=True)
class SalonLevel:
    level: int
    name: str
    workstations: int
    upgrade_cost: float
    supply_capacity: float


SALON_LEVELS: list[SalonLevel] = [
    SalonLevel(1, "Бутик-студия", 2, 0, 100),
    SalonLevel(2, "Стандартный салон красоты", 4, 35000, 250),
    SalonLevel(3, "Люксовый велнес-центр", 8, 85000, 600),
    SalonLevel(4, "Имперский спа и салон", 15, 200000, 1500),
]


@dataclass(slots=True)
class ScheduledTreatment:
    id: str
    character_id: str
    character_name: str
    treatment_id: str
    treatment_name: str
    is_automatic: bool
    interval_weeks: int
    next_run_week: int
    status: str  # 'queued' | 'in_progress' | 'completed'


@dataclass(slots=True)
class BeautySalonState:
    level: int = 1
    manager_id: str | None = None
    manager_trait_id: str | None = None
    supplies: float = 0
    scheduled_treatments: list[ScheduledTreatment] | None = None
    total_revenue: float = 0