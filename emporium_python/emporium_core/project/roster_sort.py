"""Единая сортировка ростера персонала — порт ``src/rosterSort.ts``.

Тот же порядок опций, направления по умолчанию и алгоритм (ключ → имя), что и
во вкладке «Дом удовольствий»: салон, стрип-клуб, охрана, отдел кадров и прочие
используют этот модуль.

Порядок полей в селекторе:
  none → value → pregnancy → health → earnings → purchase
       → name → gender → age → exhaustion → idle
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal, Sequence, TypeVar

RosterSortId = Literal[
    "none",
    "name",
    "age",
    "gender",
    "health",
    "exhaustion",
    "earnings",
    "pregnancy",
    "idle",
    "purchase",
    "value",
]

#: Порядок групп при сортировке по полу: женщины, мужчины, трансгендеры.
GENDER_SORT_ORDER: tuple[str, str, str] = ("women", "men", "trans")


@dataclass(frozen=True, slots=True)
class RosterSortOption:
    id: RosterSortId
    label: str
    descending: bool


def gender_sort_rank(gender: str) -> int:
    try:
        return GENDER_SORT_ORDER.index(gender)
    except ValueError:
        return len(GENDER_SORT_ORDER)


#: Порядок опций в селекторе; ``descending`` — направление по умолчанию.
ROSTER_SORT_OPTIONS: tuple[RosterSortOption, ...] = (
    RosterSortOption("none", "Без сортировки", False),
    RosterSortOption("value", "Стоимость на рынке", True),
    RosterSortOption("pregnancy", "Беременность", True),
    RosterSortOption("health", "Здоровье", True),
    RosterSortOption("earnings", "Заработок", True),
    RosterSortOption("purchase", "Неделя покупки", True),
    RosterSortOption("name", "Имя по алфавиту", False),
    RosterSortOption("gender", "Пол", False),
    RosterSortOption("age", "Возраст", False),
    RosterSortOption("exhaustion", "Усталость", True),
    RosterSortOption("idle", "Без работы", True),
)

ROSTER_SORT_CONTROL_LABEL = "Сменить направление сортировки"


def roster_sort_by_id(sort_id: str) -> RosterSortOption:
    return next((option for option in ROSTER_SORT_OPTIONS if option.id == sort_id), ROSTER_SORT_OPTIONS[0])


def works_venue(venue: str | None) -> bool:
    """True, если персонал занят на какой-либо площадке (не «без работы»)."""
    return bool(venue) and venue != "unassigned"


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(name, default)
    return getattr(value, name, default)


def roster_sort_value(character: Any, mode: str) -> float:
    """Числовой ключ сортировки для персонажей (пленники/сотрудники ростера).

    Для «беременность» — срок (ближе к родам — выше), для «без работы» — флаг
    отсутствия назначения (такие остаются наверху при убывании), для «неделя
    покупки» — неделя присоединения (свежие покупки выше), для «стоимость на
    рынке» — оценка на премиальном рынке сбыта, для «пол» — ранг группы.
    """
    if mode == "age":
        return _get(character, "age", 0) or 0
    if mode == "gender":
        return gender_sort_rank(_get(character, "gender", ""))
    if mode == "health":
        return _get(character, "exactHealth", 0) or 0
    if mode == "exhaustion":
        return _get(character, "exactExhaustion", 0) or 0
    if mode == "earnings":
        stats = _get(character, "pleasureStats") or {}
        return _get(stats, "totalEarnings", 0) or 0
    if mode == "pregnancy":
        pregnancy = _get(character, "pregnancy")
        return (_get(pregnancy, "daysPregnant", -1) if pregnancy else -1) or 0
    if mode == "idle":
        return 0 if works_venue(_get(character, "assignedVenue")) else 1
    if mode == "purchase":
        return _get(character, "acquiredWeek", 0) or 0
    if mode == "value":
        from emporium_core.engines.slave_contracts import marketValueOf

        return marketValueOf(character)  # noqa: F821 - camelCase is the canonical name
    return 0


T = TypeVar("T")


def sort_roster(
    roster: Sequence[T],
    mode: str,
    descending: bool,
    get_sort_value: Callable[[T, str], float],
) -> list[T]:
    """Стабильная сортировка любого ростера: сначала по ключу режима, затем по имени.

    ``get_sort_value`` реализуется на каждый тип ростера (персонажи, сотрудники).
    """
    if mode == "none":
        return list(roster)
    direction = -1 if descending else 1

    def name_of(item: T) -> str:
        return str(_get(item, "name", ""))

    if mode == "name":
        return sorted(roster, key=lambda item: name_of(item).casefold())
    return sorted(
        roster,
        key=lambda item: (direction * get_sort_value(item, mode), name_of(item).casefold()),
    )


def character_sort_value(character: Any, mode: str) -> float:
    """Ключ сортировки для персонажей — готов к использованию везде."""
    return roster_sort_value(character, mode)
