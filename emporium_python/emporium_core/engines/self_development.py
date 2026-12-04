"""Self-Development Centre — port of ``src/selfDevelopmentEngine.ts``.

Pure trait management: strengthen, remove or replace a character's psychological
traits. Adding a conflicting trait removes its counterparts. Works on the
``traits`` list carried by the character.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from emporium_core.game_types import Character

TraitId = str
TraitOperation = str


@dataclass(frozen=True, slots=True)
class TraitDefinition:
    id: TraitId
    name: str
    description: str
    conflictsWith: list[TraitId] = field(default_factory=list)  # noqa: N815
    ceoBackgroundOnly: bool = False  # noqa: N815


TRAIT_DEFINITIONS: list[TraitDefinition] = [
    TraitDefinition("docile", "Покладистый", "Легко подчиняется, быстрее принимает правила дома.", ["defiant"]),
    TraitDefinition("defiant", "Строптивый", "Сопротивляется давлению, дольше держит волю.", ["docile"]),
    TraitDefinition("ambitious", "Амбициозный", "Стремится к росту и берёт больше ответственности."),
    TraitDefinition("loyal", "Преданный", "Слабо поддаётся внешнему влиянию, крепко держится компании."),
    TraitDefinition("cold", "Холодный", "Слабо реагирует на эмоциональные рычаги.", ["passionate"]),
    TraitDefinition("passionate", "Страстный", "Острее реагирует на удовольствие и внимание.", ["cold"]),
    TraitDefinition("cunning", "Хитрый", "Находит обходные пути и умеет торговаться.", ["naive"]),
    TraitDefinition("naive", "Наивный", "Легко ведёт за собой тот, кто обещает лучшее.", ["cunning"]),
    TraitDefinition("resilient", "Стойкий", "Быстрее восстанавливается после тяжёлых недель.", ["fragile"]),
    TraitDefinition("fragile", "Хрупкий", "Тяжелее переносит страх и наказания.", ["resilient"]),
    TraitDefinition("arena_veteran", "Ветеран арены", "Выжил в 50+ матчах: −30% недельному истощению, иммунитет к страху в бою.", ["fragile"]),
    TraitDefinition("binding_master", "Мастер связывания", "Длительность связываний +25%, шанс успешного связывания +15%.", []),
    TraitDefinition("escape_artist", "Мастер побега", "Скорость освобождения от связок +30%, один раз за матч может сбросить связки мгновенно.", ["binding_master"]),
    TraitDefinition("tactical_genius", "Тактический гений", "Раскрывает позиции врагов каждые 60 сек, координация команды +20%.", ["naive"]),
]

TRAIT_BY_ID: dict[TraitId, TraitDefinition] = {t.id: t for t in TRAIT_DEFINITIONS}

TRAIT_OPERATION_COSTS: dict[TraitOperation, int] = {
    "strengthen": 3200,
    "remove": 4800,
    "replace": 7600,
}


@dataclass(slots=True)
class TraitPlan:
    operation: TraitOperation
    traitId: TraitId  # noqa: N815
    replacementId: TraitId | None = None  # noqa: N815


@dataclass(slots=True)
class TraitResult:
    character: Character
    success: bool
    cost: int
    log: str


def _ensure_traits(character: Character) -> list[TraitId]:
    return list(character.traits) if isinstance(character.traits, list) else []


def applyTraitOperation(character: Character, plan: TraitPlan) -> TraitResult:  # noqa: N802
    traits = _ensure_traits(character)
    cost = TRAIT_OPERATION_COSTS.get(plan.operation, 0)
    definition = TRAIT_BY_ID.get(plan.traitId)

    if definition is None:
        return TraitResult(character, False, 0, f"Неизвестная черта: {plan.traitId}.")

    if plan.operation == "strengthen":
        next_traits = traits if plan.traitId in traits else [*traits, plan.traitId]
        return TraitResult(
            replace(character, traits=next_traits), True, cost,
            f"{character.name} закрепил(а) черту «{definition.name}».",
        )

    if plan.operation == "remove":
        if plan.traitId not in traits:
            return TraitResult(character, False, 0, f"{character.name} не обладает чертой «{definition.name}».")
        return TraitResult(
            replace(character, traits=[i for i in traits if i != plan.traitId]), True, cost,
            f"{character.name} избавился(ась) от черты «{definition.name}».",
        )

    replacement = TRAIT_BY_ID.get(plan.replacementId) if plan.replacementId else None
    if replacement is None:
        return TraitResult(character, False, 0, "Не указана черта для замены.")
    if plan.traitId in replacement.conflictsWith or replacement.id in definition.conflictsWith:
        return TraitResult(character, False, 0, f"«{replacement.name}» несовместима с «{definition.name}».")
    without_conflicts = [
        i for i in traits
        if i != plan.traitId and i not in replacement.conflictsWith
    ]
    return TraitResult(
        replace(character, traits=[*without_conflicts, replacement.id]), True, cost,
        f"{character.name} заменил(а) черту «{definition.name}» на «{replacement.name}».",
    )


def availableTraits(character: Character) -> list[TraitDefinition]:  # noqa: N802
    traits = _ensure_traits(character)
    return [d for d in TRAIT_DEFINITIONS if d.id not in traits]


def describeTraits(character: Character) -> str:  # noqa: N802
    traits = _ensure_traits(character)
    if not traits:
        return "Черты не заданы"
    return ", ".join(TRAIT_BY_ID[i].name if i in TRAIT_BY_ID else i for i in traits)