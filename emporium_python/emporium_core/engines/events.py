"""Random events + weighted selection — port of ``src/eventsEngine.ts``.

The legacy event API: a pool of data-driven events, structured + predicate
conditions, cooldown/history de-duplication and a weighted draw. The recurring
slave-auction event is handled by :func:`get_random_event_with_auction`.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from random import random as _default_random
from typing import Any

RandomFn = Callable[[], float]


@dataclass(slots=True)
class EventChoice:
    text: str
    resultMessage: str
    fundsDelta: int | None = None
    reputationDelta: int | None = None
    capturedSlaves: int | None = None
    slaveQuality: str | None = None
    caravanDamage: int | None = None
    effect: Callable[[object], object] | None = None
    startsAuction: bool | None = None
    cooldownWeeks: int | None = None
    riskHint: str | None = None
    requiresFunds: int | None = None
    requiresReputation: int | None = None


@dataclass(slots=True)
class EventConditions:
    minWeek: int | None = None
    maxWeek: int | None = None
    minFunds: int | None = None
    maxFunds: int | None = None
    minReputation: int | None = None
    maxReputation: int | None = None
    acts: list[str] | None = None
    buildingId: str | None = None
    minBuildingLevel: int | None = None
    employeeSpecialty: str | None = None
    minEmployees: int | None = None


@dataclass(slots=True)
class GameEvent:
    id: str
    title: str
    description: str
    category: str
    choices: list[EventChoice]
    condition: Callable[[object], bool] | None = None
    conditions: list[EventConditions] | None = None
    weight: int | None = None
    cooldownWeeks: int | None = None


@dataclass(slots=True)
class CaravanEventChoice:
    text: str
    successChance: float
    fundsDelta: int
    reputationDelta: int
    resultMessage: str
    failureMessage: str
    capturedSlaves: int | None = None
    slaveQuality: str | None = None
    caravanDamage: int | None = None
    crewCasualties: int | None = None


@dataclass(slots=True)
class CaravanEvent:
    id: str
    title: str
    description: str
    type: str
    severity: str
    choices: list[CaravanEventChoice]


RANDOM_EVENTS: list[GameEvent] = [
    GameEvent(
        id="event_customs_crackdown",
        title="Облава таможенной службы",
        description="Имперские таможенники в крупном региональном порту проводят проверку торговых манифестов. Они угрожают конфисковать непроверенный груз, если не будет уплачен значительный сбор или взятка.",
        category="security",
        weight=5,
        choices=[
            EventChoice("Заплатить взятку ($10,000)", "Взятка принята. Таможенники пропустили ваш груз без задержек.", fundsDelta=-10000, reputationDelta=0),
            EventChoice("Отказаться и апеллировать законным путём (-5 Репутации)", "Апелляции вызвали недельные задержки в порту, нанеся ущерб вашей региональной репутации.", fundsDelta=0, reputationDelta=-5),
        ],
    ),
    GameEvent(
        id="event_market_boom",
        title="Внезапный товарный бум",
        description="Беспрецедентный рыночный спрос на предметы роскоши прорвался по всей Западной Европе и Средиземноморью. Ваша торговая сеть занимает уникальное положение для извлечения выгоды.",
        category="economy",
        weight=3,
        choices=[
            EventChoice("Масштабно инвестировать в транспорт роскоши (+$25,000)", "Товарный бум реализован! Ваши торговые сети принесли огромную прибыль в $25,000.", fundsDelta=25000, reputationDelta=3),
            EventChoice("Играть безопасно и получить стандартные дивиденды (+$8,000)", "Получен скромный доход в $8,000 без риска.", fundsDelta=8000, reputationDelta=1),
        ],
    ),
    GameEvent(
        id="event_smuggler_offer",
        title="Предложение теневого контрабандиста",
        description="Подпольный синдикат обращается к вашим агентам с предложением использовать секретные морские маршруты, минуя все пошлины ценой потенциальной юридической ответственности.",
        category="opportunity",
        weight=4,
        choices=[
            EventChoice("Принять подпольное партнерство (+$18,000, -4 Реп)", "Контрабандный маршрут оказался выгодным (+$18,000), но слухи о синдикате снизили вашу репутацию (-4%).", fundsDelta=18000, reputationDelta=-4),
            EventChoice("Отказаться и сообщить о них властям (+5 Реп)", "Предложение отклонено. Местные власти похвалили вашу законопослушную позицию (+5% Репутации).", fundsDelta=0, reputationDelta=5),
        ],
    ),
    GameEvent(
        id="event_diplomatic_summit",
        title="Региональный торговый саммит",
        description="Вы получили приглашение на эксклюзивный торговый саммит среди мировых торговых лидеров. Ваше присутствие может закрепить долгосрочные коммерческие соглашения.",
        category="diplomacy",
        weight=2,
        choices=[
            EventChoice("Спонсировать банкет и принять делегатов (-$15,000, +8 Реп)", "Роскошный прием впечатлил делегатов, повысив Репутацию Синдиката на +8%!", fundsDelta=-15000, reputationDelta=8),
            EventChoice("Посетить с минимальными расходами (-$3,000, +2 Реп)", "Скромное участие поддерживало базовые связи.", fundsDelta=-3000, reputationDelta=2),
        ],
    ),
    GameEvent(
        id="event_internal_leak",
        title="Внутренняя утечка данных",
        description="Один из ваших бухгалтеров был замечен в общении с налоговой инспекцией. Похоже, часть ваших финансовых схем стала известна властям.",
        category="crisis",
        weight=3,
        condition=lambda state: _read(state, "funds", 0) > 500000,
        choices=[
            EventChoice("Заглушить скандал деньгами (-$40,000)", "Крупная сумма «пожертвований» заставила инспекторов закрыть глаза на несостыковки.", fundsDelta=-40000, reputationDelta=0),
            EventChoice("Попытаться скрыть следы (-10 Репутации)", "Попытка скрыть данные провалилась, что вызвало волну подозрений в деловых кругах.", fundsDelta=0, reputationDelta=-10),
            EventChoice("Сдать бухгалтера властям (+$5,000, -5 Реп)", "Вы представили бухгалтера как «одинкого предателя», получив небольшую награду, но потеряв лицо.", fundsDelta=5000, reputationDelta=-5),
        ],
    ),
    GameEvent(
        id="event_rare_talent",
        title="Обнаружение редкого таланта",
        description="Ваши агенты нашли оперативника с уникальным сочетанием навыков, который ищет покровительства. Он готов присоединиться к Синдикату при условии достойной оплаты.",
        category="opportunity",
        weight=2,
        choices=[
            EventChoice("Выплатить премиальный контракт (-$20,000)", "Талант привлечён! В ростер добавлен высококвалифицированный оперативник.", fundsDelta=-20000, reputationDelta=2, effect=lambda state: state),
            EventChoice("Игнорировать предложение", "Вы решили не рисковать бюджетом.", fundsDelta=0, reputationDelta=0),
        ],
    ),
    GameEvent(
        id="event_police_raid",
        title="Полицейский рейд",
        description="Местные власти провели внезапную проверку одного из ваших филиалов. Они требуют «компенсацию» за нарушение санитарных норм и лицензий.",
        category="security",
        weight=4,
        choices=[
            EventChoice("Заплатить штраф ($15,000)", "Штраф уплачен. Полиция покидает здание, но оставила пометку о проверке.", fundsDelta=-15000, reputationDelta=-2),
            EventChoice("Использовать связи в мэрии (-5 Реп)", "Звонок влиятельному другу помог избежать штрафа, но ваша репутация среди честных бизнесменов упала.", fundsDelta=0, reputationDelta=-5),
        ],
    ),
    GameEvent(
        id="event_regional_conflict",
        title="Региональный конфликт",
        description="В одном из ваших ключевых регионов разразились беспорядки. Логистика нарушена, а риски для караванов резко возросли.",
        category="crisis",
        weight=3,
        choices=[
            EventChoice("Усилить охрану маршрутов (-$10,000)", "Дополнительные конвои обеспечили безопасность грузов.", fundsDelta=-10000, reputationDelta=0),
            EventChoice("Приостановить торговлю в регионе (-5,000 доход)", "Вы временно вывели активы из зоны конфликта, избежав потерь.", fundsDelta=-5000, reputationDelta=0),
        ],
    ),
]


def _read(state: object, key: str, default: Any) -> Any:
    if isinstance(state, dict):
        return state.get(key, default)
    return getattr(state, key, default)


@dataclass(slots=True)
class LegacyEventContext:
    week: int
    funds: float
    reputation: float
    actId: str | None = None
    employees: list[object] = field(default_factory=list)
    auxiliaryBuildings: list[object] = field(default_factory=list)
    recentEventIds: list[str] = field(default_factory=list)
    eventCooldowns: dict[str, int] | None = None


def _legacy_condition_matches(event: GameEvent, context: LegacyEventContext) -> bool:
    if event.condition is not None and not event.condition(context):
        return False
    conditions = event.conditions
    if not conditions:
        return True
    for condition in conditions:
        if condition.minWeek is not None and context.week < condition.minWeek:
            continue
        if condition.maxWeek is not None and context.week > condition.maxWeek:
            continue
        if condition.minFunds is not None and context.funds < condition.minFunds:
            continue
        if condition.maxFunds is not None and context.funds > condition.maxFunds:
            continue
        if condition.minReputation is not None and context.reputation < condition.minReputation:
            continue
        if condition.maxReputation is not None and context.reputation > condition.maxReputation:
            continue
        if condition.acts and (not context.actId or context.actId not in condition.acts):
            continue
        if condition.employeeSpecialty:
            employees = context.employees
            if not any(
                _read(e, "specialty", None) == condition.employeeSpecialty
                and (_read(e, "status", "active") or "active") == "active"
                for e in employees
            ):
                continue
        if condition.buildingId:
            building = next((b for b in context.auxiliaryBuildings if _read(b, "id", None) == condition.buildingId), None)
            if building is None or _read(building, "level", 0) < (condition.minBuildingLevel or 1):
                continue
        if condition.minEmployees is not None and len(context.employees) < condition.minEmployees:
            continue
        return True
    return False


def _is_legacy_event_on_cooldown(event: GameEvent, context: LegacyEventContext) -> bool:
    available_at = context.eventCooldowns.get(event.id) if context.eventCooldowns else None
    if available_at is not None and available_at > context.week:
        return True
    cooldown = event.cooldownWeeks or 0
    if cooldown <= 0 or not context.recentEventIds:
        return False
    recent = context.recentEventIds[-cooldown:]
    return event.id in recent


def _pick_weighted_legacy_event(events: list[GameEvent], random: RandomFn) -> GameEvent:
    total_weight = sum(max(0, e.weight or 1) for e in events)
    if total_weight <= 0:
        index = math.floor(random() * len(events))
        return events[index] if index < len(events) else events[0]
    roll = random() * total_weight
    for event in events:
        roll -= max(0, event.weight or 1)
        if roll <= 0:
            return event
    return events[-1] if events else events[0]


def _build_context(state: object) -> LegacyEventContext:
    week = int(_read(state, "week", 1) or 1)
    funds = float(_read(state, "funds", 0) or 0)
    reputation = float(_read(state, "reputation", 0) or 0)
    campaign_script = _read(state, "campaignScript", None)
    act_id = _read(campaign_script, "actId", None) if campaign_script is not None else None
    employees = _read(state, "employees", [])
    employees = employees if isinstance(employees, list) else []
    buildings = _read(state, "auxiliaryBuildings", [])
    buildings = buildings if isinstance(buildings, list) else []
    history = _read(state, "eventHistory", None)
    recent: list[str] = []
    if isinstance(history, list):
        for entry in history:
            if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                recent.append(entry["id"])
    else:
        recent_raw = _read(state, "recentEventIds", [])
        if isinstance(recent_raw, list):
            recent = [str(item) for item in recent_raw]
    cooldowns = _read(state, "eventCooldowns", None)
    cooldowns = cooldowns if isinstance(cooldowns, dict) else None
    return LegacyEventContext(
        week=week,
        funds=funds,
        reputation=reputation,
        actId=act_id if isinstance(act_id, str) else None,
        employees=employees,
        auxiliaryBuildings=buildings,
        recentEventIds=recent,
        eventCooldowns=cooldowns,
    )


def get_random_event(state: object, random: RandomFn = _default_random) -> GameEvent:
    context = _build_context(state)
    eligible = [e for e in RANDOM_EVENTS if _legacy_condition_matches(e, context)]
    pool = eligible if eligible else RANDOM_EVENTS
    off_cooldown = [e for e in pool if not _is_legacy_event_on_cooldown(e, context)]
    final_pool = off_cooldown if off_cooldown else pool
    return _pick_weighted_legacy_event(final_pool, random)


AUCTION_EVENT = GameEvent(
    id="event_slave_auction",
    title="Подпольный рабский аукцион",
    description="Теневой аукционный дом ликвидирует конфискованную партию пленников тому, кто предложит больше. Покупатели-NPC уже кружат. Вы можете войти в торги — выиграете, и элитный пленник пополнит ваш состав; проиграете, и ваше время и залог будут потрачены впустую.",
    category="opportunity",
    choices=[
        EventChoice("Войти на подпольный рабский аукцион", "Вы входите в аукционный дом и делаете ставку.", fundsDelta=0, reputationDelta=0, startsAuction=True),
        EventChoice("Уйти с аукциона (-0 Репутации)", "Вы отказываетесь делать ставку. Лот уходит другому покупателю.", fundsDelta=0, reputationDelta=0),
    ],
)


def get_random_event_with_auction(week_or_state: object, random: RandomFn = _default_random) -> GameEvent:
    week = week_or_state if isinstance(week_or_state, int) else int(_read(week_or_state, "week", 1) or 1)
    if week % 4 == 0:
        return AUCTION_EVENT
    state = {"week": week} if isinstance(week_or_state, int) else week_or_state
    return get_random_event(state, random)