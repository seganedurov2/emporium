"""Random weekly events — port of ``src/eventEngine.ts``."""

from __future__ import annotations

import math
import random as _random
from collections.abc import Callable
from dataclasses import dataclass, replace

from emporium_core.currency import format_money
from emporium_core.game_types import CampaignState

RandomFn = Callable[[], float]


@dataclass(frozen=True, slots=True)
class EventChoice:
    text: str
    effect: Callable[[CampaignState], tuple[CampaignState, str]]


@dataclass(frozen=True, slots=True)
class GameEvent:
    id: str
    title: str
    description: str
    choices: list[EventChoice]
    requirements: Callable[[CampaignState], bool] | None = None


def _escape_punish(state: CampaignState) -> tuple[CampaignState, str]:
    target = next(c for c in state.roster if c.isSlave and c.submission < 40)
    new_roster = [
        replace(c, submission=min(100, c.submission + 15), exactHealth=max(0, c.exactHealth - 20)) if c.id == target.id else c
        for c in state.roster
    ]
    return replace(state, roster=new_roster), "Персонаж был жестоко наказан. Его воля сломлена, но здоровье ухудшилось."


def _escape_bribe(state: CampaignState) -> tuple[CampaignState, str]:
    if state.funds < 1000:
        return state, "Недостаточно средств для подкупа."
    target = next(c for c in state.roster if c.isSlave and c.submission < 40)
    new_roster = [replace(c, loyalty=min(100, c.loyalty + 20)) if c.id == target.id else c for c in state.roster]
    return replace(state, funds=state.funds - 1000, roster=new_roster), "Вы потратили $1,000 на поощрения. Лояльность персонажа выросла."


def _collector_sell(state: CampaignState) -> tuple[CampaignState, str]:
    target = state.roster[0]
    price = target.price * 3
    new_roster = [c for c in state.roster if c.id != target.id]
    return (
        replace(state, funds=state.funds + price, reputation=max(0, state.reputation - 20), roster=new_roster),
        f"Вы продали {target.name} за {format_money(price)}. Репутация синдиката пострадала из-за секретности сделки.",
    )


def _collector_decline(state: CampaignState) -> tuple[CampaignState, str]:
    return state, "Вы отказались от сделки, сохранив ценного персонажа в ростере."


def _inspector_bribe(state: CampaignState) -> tuple[CampaignState, str]:
    if state.funds < 5000:
        return state, "Денег на взятку не хватило!"
    return replace(state, funds=state.funds - 5000), "Инспектор принял деньги и закрыл глаза на все нарушения."


def _inspector_documents(state: CampaignState) -> tuple[CampaignState, str]:
    if _random.random() > 0.5:
        return state, "Инспектор не нашел ничего подозрительного. Вам повезло."
    return (
        replace(state, funds=state.funds - 15000, reputation=max(0, state.reputation - 10)),
        "Проверка провалилась! Вы заплатили огромный штраф и потеряли репутацию.",
    )


EVENT_DATABASE: list[GameEvent] = [
    GameEvent(
        id="escape_attempt",
        title="Попытка побега",
        description="Один из ваших наиболее строптивых персонажей попытался сбежать, используя самодельный ключ. Охрана перехватила его в коридоре.",
        choices=[
            EventChoice("Применить суровое наказание (Повышает покорность, снижает здоровье)", _escape_punish),
            EventChoice("Провести беседу и предложить бонусы (Повышает лояльность, стоит денег)", _escape_bribe),
        ],
        requirements=lambda state: any(c.isSlave and c.submission < 40 for c in state.roster),
    ),
    GameEvent(
        id="secret_collector",
        title="Секретный Коллекционер",
        description="Анонимный покупатель из премиум-региона прислал предложение: он готов выкупить вашего самого красивого персонажа за тройную цену, но требует полной конфиденциальности.",
        choices=[
            EventChoice("Согласиться на сделку (Много денег, удар по репутации)", _collector_sell),
            EventChoice("Отказать (Сохранить актив)", _collector_decline),
        ],
        requirements=lambda state: len(state.roster) > 0,
    ),
    GameEvent(
        id="inspector_visit",
        title="Внезапная проверка",
        description="В ваше заведение прибыл инспектор из местного управления. Он проверяет условия содержания и документы.",
        choices=[
            EventChoice("Попытаться дать взятку ($5,000)", _inspector_bribe),
            EventChoice("Надеяться на чистоту документов", _inspector_documents),
        ],
    ),
]


def roll_weekly_event(state: CampaignState, random: RandomFn = _random.random) -> GameEvent | None:
    if random() > 0.3:
        return None
    eligible = [e for e in EVENT_DATABASE if e.requirements is None or e.requirements(state)]
    if not eligible:
        return None
    return eligible[math.floor(random() * len(eligible))]


def resolve_event_choice(state: CampaignState, event_id: str, choice_index: int) -> tuple[CampaignState, str]:
    event = next((e for e in EVENT_DATABASE if e.id == event_id), None)
    if not event:
        raise ValueError("Event not found")
    if choice_index < 0 or choice_index >= len(event.choices):
        raise ValueError("Choice index out of range")
    return event.choices[choice_index].effect(state)