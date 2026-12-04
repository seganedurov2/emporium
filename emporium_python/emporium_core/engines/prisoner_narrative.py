"""Prisoner narrative — port of ``src/prisonerNarrativeEngine.ts``.

Deterministic biography / chat generator for slaves. Seeded by character id via an
FNV-1a hash + mulberry32 PRNG so the same prisoner always gets the same story,
traits and family. ``respondToPrisonerMessage`` is the only non-deterministic part
(keyword-matched replies use ``random``).
"""

from __future__ import annotations

import random as _random
from collections.abc import Callable
from dataclasses import dataclass

from emporium_core.character_factory import REGIONS
from emporium_core.currency import format_money
from emporium_core.game_types import Character, Dependent
from emporium_core.names import FIRST_NAMES, LAST_NAMES

RandomFn = Callable[[], float]


def _imul(a: int, b: int) -> int:
    return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF


def hashSeed(text: str) -> int:  # noqa: N802
    h = 2166136261
    for ch in text:
        h ^= ord(ch) & 0xFFFF
        h = _imul(h, 16777619)
    return h & 0xFFFFFFFF


def mulberry32(seed: int) -> RandomFn:  # noqa: N802
    state = seed & 0xFFFFFFFF

    def rng() -> float:
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t1 = _imul(state ^ (state >> 15), 1 | state)
        t2 = (t1 + _imul(t1 ^ (t1 >> 7), 61 | t1)) & 0xFFFFFFFF
        t3 = t2 ^ t1
        return ((t3 ^ (t3 >> 14)) & 0xFFFFFFFF) / 4294967296

    return rng


def _pick(rng: RandomFn, pool: list[str]) -> str:
    import math
    return pool[math.floor(rng() * len(pool))]


@dataclass(frozen=True, slots=True)
class Pronouns:
    subject: str
    object: str


def pronounsFor(gender: str) -> Pronouns:  # noqa: N802
    if gender == "women":
        return Pronouns("она", "её")
    if gender == "men":
        return Pronouns("он", "его")
    return Pronouns("они", "их")


def verbEndFor(gender: str) -> str:  # noqa: N802
    if gender == "women":
        return "а"
    if gender == "men":
        return ""
    return "и"


OCCUPATIONS: dict[str, dict[str, list[str]]] = {
    "women": {
        "low": ["деревенская девушка", "служанка", "подёнщица", "сельская труженица"],
        "mid": ["торговка на базаре", "ученица ремесленника", "сельская учительница", "помощница аптекаря"],
        "high": ["купчиха", "офицер гарнизона", "учёная", "наставница при дворе"],
        "elite": ["знатная особа", "военачальница", "придворная советница"],
    },
    "men": {
        "low": ["подёнщик", "сельский работник", "пастух", "слуги"],
        "mid": ["ремесленник", "торговец", "наёмный стражник", "погонщик каравана"],
        "high": ["офицер гарнизона", "учёный", "купец", "картограф"],
        "elite": ["знатный вельможа", "военачальник", "придворный советник", "капитан дальнего плавания"],
    },
    "trans": {
        "low": ["подёнщик", "сельский работник", "пастух", "слуги"],
        "mid": ["ремесленник", "торговец", "наёмный стражник", "погонщик каравана"],
        "high": ["офицер гарнизона", "учёный", "купец", "картограф"],
        "elite": ["знатный вельможа", "военачальник", "придворный советник", "капитан дальнего плавания"],
    },
}


def formerOccupation(rng: RandomFn, char: Character) -> str:  # noqa: N802
    skill = char.skill if char.skill is not None else 30
    tier = "elite" if skill >= 85 else "high" if skill >= 60 else "mid" if skill >= 30 else "low"
    return _pick(rng, OCCUPATIONS[char.gender][tier])


def slaveOriginLabel(origin: str | None) -> str:  # noqa: N802
    if not origin:
        return "Неизвестно"
    parts = origin.split(":")
    kind = parts[0]
    arg = parts[1] if len(parts) > 1 else ""
    region_name = ""
    if arg:
        region_name = next((r.name for r in REGIONS if r.id == arg), arg)
    if kind == "caravan_raid":
        return "Налёт на караван"
    if kind == "capture_op":
        return "Операция по захвату"
    if kind == "slave_auction":
        return "Невольничий аукцион"
    if kind == "market_purchase":
        return f"Рынок пленных лотов ({region_name})"
    if kind == "global_market":
        return "Глобальный рынок"
    if kind == "supply_contract":
        return f"Контракт поставок ({region_name})"
    if kind == "supply_contract_completion":
        return "Награда за контракт поставок"
    if kind == "caravan_completion":
        return "Завершение караванного рейса"
    if kind == "birth":
        return "Рождён(а) в плену"
    return origin


def captureParagraph(rng: RandomFn, char: Character, ve: str) -> str:  # noqa: N802
    origin = char.slaveOrigin or ""
    parts = origin.split(":")
    kind = parts[0]
    arg = parts[1] if len(parts) > 1 else ""
    if arg:
        region_name = next((r.name for r in REGIONS if r.id == arg), arg)
    else:
        region_name = char.regionName
    name = char.name
    if kind == "caravan_raid":
        return _pick(rng, [
            f"Дорога выдалась злой: караван, в котором находил{'ись' if ve == 'и' else 'ся'} {name}, попал в засаду на горном перевале — налёт сорвал рейс и превратил пассажиров в добычу.",
            f"Налёт на торговый караван — так в руки синдиката попал{ve} {name}.",
        ])
    if kind == "capture_op":
        return f"Спецотряд синдиката вычислил {name} по данным разведки и провёл операцию по захвату в регионе {region_name}."
    if kind == "slave_auction":
        return _pick(rng, [
            f"{name} выставил{ve} на невольничий аукцион — лот ушёл с молотка тому, кто предложил лучшую цену.",
            f"Невольничий аукцион: {name} был{ve} продан{ve} с молотка и передан{ve} новому владельцу.",
        ])
    if kind == "market_purchase":
        return f"На рынке пленных лотов в регионе {region_name} {name} оценили по характеристикам и продали{ve} синдикату."
    if kind == "global_market":
        return f"Через глобальный рынок {name} попал{ve} в каталог синдиката и был{ve} выкуплен{ve} казной."
    if kind == "supply_contract":
        return f"Поставщик по контракту доставил {name} прямо на склад синдиката — регион поставки: {region_name}."
    if kind == "supply_contract_completion":
        return f"По завершении контракта поставок {name} передали синдикату как награду за выполнение условий ({region_name})."
    if kind == "caravan_completion":
        return f"Караван, в котором находил{'ись' if ve == 'и' else 'ся'} {name}, завершил рейс — вся добыча перешла в собственность синдиката."
    if kind == "birth":
        return f"{name} родил{ve}ся уже в плену — единственный мир, который {pronounsFor(char.gender).subject} зна{'ют' if ve == 'и' else 'ет'}, это стены синдиката."
    return _pick(rng, [
        f"Как именно {name} оказал{ve}ся на рынке, синдикат не фиксировал — в реестре значится только регион: {region_name}.",
        f"История пути {name} на рынок осталась в тени: известно лишь, что в регионе {region_name} {pronounsFor(char.gender).subject} попал{ve} в плен.",
    ])


@dataclass(frozen=True, slots=True)
class PersonalityTrait:
    id: str
    name: str
    description: str


PERSONALITY_TRAITS: list[PersonalityTrait] = [
    PersonalityTrait("pt_stoic", "Стоик", "не выдаёт эмоций и принимает удары судьбы молча"),
    PersonalityTrait("pt_defiant", "Бунтарь", "внутренне сопротивляется и не признаёт власть синдиката"),
    PersonalityTrait("pt_meek", "Покорный", "избегает конфликтов и подчиняется первому приказу"),
    PersonalityTrait("pt_cunning", "Хитрец", "умеет выкручиваться и находить выгодный угол"),
    PersonalityTrait("pt_dreamer", "Мечтатель", "живёт воспоминаниями о родине и надеждой на свободу"),
    PersonalityTrait("pt_phlegmatic", "Флегматик", "ровный нрав, редко вспыхивает и не сдаётся панике"),
    PersonalityTrait("pt_hot_tempered", "Вспыльчивый", "быстро загорается, но так же быстро остывает"),
    PersonalityTrait("pt_sociable", "Общительный", "легко находит общий язык с любым человеком"),
    PersonalityTrait("pt_loner", "Замкнутый", "держится особняком и доверяет лишь немногим"),
    PersonalityTrait("pt_resilient", "Живучий", "выдерживает тяжёлые условия без жалоб"),
    PersonalityTrait("pt_anxious", "Тревожный", "постоянно ожидает неприятного и просчитывает риски"),
    PersonalityTrait("pt_proud", "Гордец", "хранит достоинство, даже будучи в плену"),
    PersonalityTrait("pt_pragmatist", "Прагматик", "быстро приспосабливается к новой реальности"),
    PersonalityTrait("pt_sentimental", "Чувствительный", "тоскует по близким и прежней жизни"),
    PersonalityTrait("pt_shrewd", "Проницательный", "читает людей и ситуации на лету"),
    PersonalityTrait("pt_stubborn", "Упрямый", "не меняет решений под давлением"),
    PersonalityTrait("pt_optimist", "Оптимист", "ищет светлую сторону даже в плену"),
    PersonalityTrait("pt_pessimist", "Пессимист", "ожидает худшего от каждого нового дня"),
    PersonalityTrait("pt_faithful", "Верный", "привязывается к тем, кто проявил силу и щедрость"),
    PersonalityTrait("pt_vindictive", "Мстительный", "не забывает обид и ждёт своего момента"),
]


def prisonerTraits(char: Character) -> list[PersonalityTrait]:  # noqa: N802
    rng = mulberry32(hashSeed(f"{char.id}:traits"))
    pool = list(PERSONALITY_TRAITS)
    traits: list[PersonalityTrait] = []
    while len(traits) < 2 and pool:
        import math
        index = math.floor(rng() * len(pool))
        traits.append(pool.pop(index))
    return traits


def traitNamesText(char: Character) -> str:  # noqa: N802
    return ", ".join(t.name for t in prisonerTraits(char))


def prisonersByTrait(roster: list[Character], traitId: str) -> list[Character]:  # noqa: N802
    return [c for c in roster if c.isSlave and any(t.id == traitId for t in prisonerTraits(c))]


def traitsParagraph(char: Character) -> str:  # noqa: N802
    traits = prisonerTraits(char)
    names = " и ".join(t.name.lower() for t in traits)
    details = "; ".join(t.description for t in traits)
    return f"Характер {char.name} — {names}: {details}."


TRAIT_BIOGRAPHY_LINES: dict[str, Callable[[Character, str], str]] = {
    "pt_stoic": lambda c, ve: f"Стоик: {c.name} принял{ve} удары судьбы без единого слова — даже конвой не слышал жалоб.",
    "pt_defiant": lambda c, ve: f"Бунтарь: внутри {c.name} живёт сопротивление — синдикат так и не сломил{ve} волю до конца.",
    "pt_meek": lambda c, ve: f"Покорный: {c.name} избегает конфликтов и подчиняется первому приказу — для надсмотрщиков идеальный лот.",
    "pt_cunning": lambda c, ve: f"Хитрец: {c.name} умеет выкручиваться — находит выгодный угол даже за колючей проволокой.",
    "pt_dreamer": lambda c, ve: f"Мечтатель: {c.name} живёт воспоминаниями о родине и надеждой на свободу — взгляд постоянно уходит за стены.",
    "pt_phlegmatic": lambda c, ve: f"Флегматик: ровный нрав {c.name} редко вспыхивает — паника проходит стороной.",
    "pt_hot_tempered": lambda c, ve: f"Вспыльчивый: {c.name} быстро загорается, но так же быстро остывает — искра гаснет за минуту.",
    "pt_sociable": lambda c, ve: f"Общительный: {c.name} легко находит общий язык с любым — от надсмотрщика до нового пленника.",
    "pt_loner": lambda c, ve: f"Замкнутый: {c.name} держится особняком и доверяет лишь немногим — доверие придётся заслужить.",
    "pt_resilient": lambda c, ve: f"Живучий: {c.name} выдерживает тяжёлые условия без жалоб — синдикат ценит таких.",
    "pt_anxious": lambda c, ve: f"Тревожный: {c.name} постоянно ожидает неприятного и просчитывает риски наперёд.",
    "pt_proud": lambda c, ve: f"Гордец: {c.name} хранит достоинство, даже будучи в плену — осанка выдаёт прежнюю жизнь.",
    "pt_pragmatist": lambda c, ve: f"Прагматик: {c.name} быстро приспосабливается к новой реальности — там, где другие ломаются, {pronounsFor(c.gender).subject} подстраивается.",
    "pt_sentimental": lambda c, ve: f"Чувствительный: {c.name} тоскует по близким и прежней жизни — ночами шевелит губами.",
    "pt_shrewd": lambda c, ve: f"Проницательный: {c.name} читает людей и ситуации на лету — с ним лучше не играть в карты.",
    "pt_stubborn": lambda c, ve: f"Упрямый: {c.name} не меняет решений под давлением — сломать {pronounsFor(c.gender).object} сложнее, чем остальных.",
    "pt_optimist": lambda c, ve: f"Оптимист: {c.name} ищет светлую сторону даже в плену — к настроению {c.name} тянутся напарники.",
    "pt_pessimist": lambda c, ve: f"Пессимист: {c.name} ожидает худшего от каждого нового дня — надежды почти не осталось.",
    "pt_faithful": lambda c, ve: f"Верный: {c.name} привязывается к тем, кто проявил силу и щедрость — лояльность можно заслужить.",
    "pt_vindictive": lambda c, ve: f"Мстительный: {c.name} не забывает обид и ждёт своего момента — лучше не быть {pronounsFor(c.gender).object} должником.",
}


def traitBiography(char: Character) -> list[str]:  # noqa: N802
    traits = prisonerTraits(char)
    ve = verbEndFor(char.gender)
    names = " и ".join(t.name.lower() for t in traits)
    paragraphs = [
        f"Характер {char.name} — {names}. Биография составлена ИИ из реестровых черт: каждый абзац — отдельная грань натуры пленника."
    ]
    for trait in traits:
        line = TRAIT_BIOGRAPHY_LINES.get(trait.id)
        if line:
            paragraphs.append(line(char, ve))
    return paragraphs


def personalityParagraph(rng: RandomFn, char: Character, ve: str) -> str:  # noqa: N802
    submission = char.submission if char.submission is not None else 50
    loyalty = char.loyalty if char.loyalty is not None else 0
    if submission >= 70 and loyalty >= 50:
        return f"{char.name} принял{ve} новые условия и не проявляет сопротивления — покорность высокая, лояльность растёт."
    if submission >= 70:
        return f"Покорность {char.name} высокая, но лояльность пока низкая: внешне послушн{'ые' if ve == 'и' else 'ая' if ve == 'а' else 'ый'}, внутри ещё не сломлен{ve}."
    if submission >= 40:
        return _pick(rng, [
            f"{char.name} держит нейтралитет: часть надежд ещё жива, часть уже смирил{ve}ся с участью.",
            f"Смешанные чувства: {char.name} не бунтует открыто, но и не скрывает недовольства.",
        ])
    return f"{char.name} бунтует внутри — каждый новый день воспринимает как испытание, лояльность на нуле."


@dataclass(frozen=True, slots=True)
class PrisonerFamilyMember:
    kind: str
    name: str
    relation: str
    detail: str
    female: bool | None = None
    inCamp: bool | None = None  # noqa: N815


RELATIVE_RELATIONS = ["брат", "сестра", "дядя", "тётя", "двоюродный брат", "двоюродная сестра"]


def dependentAgeText(ageDays: int) -> str:  # noqa: N802
    years = ageDays // 365
    months = (ageDays % 365) // 30
    if years == 0:
        return "1 месяц" if months == 1 else f"{months} мес."
    year_text = "1 год" if years == 1 else f"{years} года" if years < 5 else f"{years} лет"
    return f"{year_text} {months} мес." if months > 0 else year_text


def prisonerFamily(char: Character, dependents: list[Dependent] | None = None) -> PrisonerFamilyMember | None:  # noqa: N802
    rng = mulberry32(hashSeed(f"{char.id}:family"))
    children = [d for d in (dependents or []) if d.guardianCharacterId == char.id]
    if children:
        child = children[0]
        return PrisonerFamilyMember(
            kind="child", name=child.name,
            relation="дочь" if child.gender == "female" else "сын",
            detail=dependentAgeText(child.ageDays),
            female=child.gender == "female", inCamp=True,
        )
    roll = rng()
    if roll < 0.4:
        import math
        return PrisonerFamilyMember(
            kind="mother",
            name=f"{_pick(rng, FIRST_NAMES['women'])} {_pick(rng, LAST_NAMES)}",
            relation="мать",
            detail=f"{42 + math.floor(rng() * 23)} года",
        )
    if roll < 0.7:
        female = rng() < 0.5
        import math
        age = 2 + math.floor(rng() * 12)
        return PrisonerFamilyMember(
            kind="child",
            name=f"{_pick(rng, FIRST_NAMES['women'] if female else FIRST_NAMES['men'])} {_pick(rng, LAST_NAMES)}",
            relation="дочь" if female else "сын",
            detail="1 год" if age == 1 else f"{age} года" if age < 5 else f"{age} лет",
            female=female,
        )
    relation = _pick(rng, RELATIVE_RELATIONS)
    female = relation in ("сестра", "тётя", "двоюродная сестра")
    return PrisonerFamilyMember(
        kind="relative",
        name=f"{_pick(rng, FIRST_NAMES['women'] if female else FIRST_NAMES['men'])} {_pick(rng, LAST_NAMES)}",
        relation=relation, detail="",
    )


def familyParagraph(char: Character, family: PrisonerFamilyMember) -> str:  # noqa: N802
    region = char.regionName
    obj = pronounsFor(char.gender).object
    if family.kind == "mother":
        return f"Мать {char.name} — {family.name}, {family.detail}, — осталась в регионе {region} и не знает о судьбе {obj}."
    if family.kind == "child":
        if family.inCamp:
            return f"У {char.name} есть {family.relation} — {family.name}, {family.detail}, — растёт в лагере и числится отдельно, пока не станет собственностью компании."
        stayed = "осталась" if family.female else "остался"
        return f"У {char.name} есть {family.relation} — {family.name}, {family.detail}, — {stayed} в регионе {region} и ждёт {obj}."
    return f"Родственник {char.name} — {family.name}, {family.relation}, — живёт в регионе {region} и помнит {char.name} по прежней жизни."


def buildMarketEntryStory(char: Character, dependents: list[Dependent] | None = None) -> list[str]:  # noqa: N802
    rng = mulberry32(hashSeed(char.id))
    ve = verbEndFor(char.gender)
    country = char.country or "неизвестной страны"
    paragraphs: list[str] = []
    paragraphs.append(
        f"Родина {char.name} — {country} ({char.regionName}). До пленения {char.name} был{ve} {formerOccupation(rng, char)}; возраст на момент захвата — {char.age} лет."
    )
    family = prisonerFamily(char, dependents)
    if family:
        paragraphs.append(familyParagraph(char, family))
    paragraphs.append(captureParagraph(rng, char, ve))
    paragraphs.append(_pick(rng, [
        f"Дорога на рынок заняла недели: перевалочные пункты, конвои и печати брокеров — всё это {pronounsFor(char.gender).subject} запомнил{ve} надолго.",
        f"Через цепочку посредников {char.name} провели по невольничьим рынкам региона, пока цена не стала выгодной для покупателя.",
    ]))
    week = char.acquiredWeek if char.acquiredWeek is not None else "—"
    paragraphs.append(
        f"В неделю {week} {char.name} попал{ve} в реестр синдиката: рыночная оценка — {format_money(char.price or 0)}, навык {char.skill}, покорность {char.submission if char.submission is not None else 50}%, лояльность {char.loyalty if char.loyalty is not None else 0}."
    )
    paragraphs.append(personalityParagraph(rng, char, ve))
    paragraphs.append(traitsParagraph(char))
    return paragraphs


TRAIT_GREETINGS: dict[str, Callable[[Character], str]] = {
    "pt_stoic": lambda c: f"{c.name} стоит у стены, не поднимая глаз. Молчит, пока не заговорят первым.",
    "pt_defiant": lambda c: f"{c.name} смотрит вызывающе: «И что, синдикат прислал нового допрашивать?»",
    "pt_meek": lambda c: f"{c.name} кивает, стараясь занять как можно меньше места. «Да, хозяин», — тихо отвечает {pronounsFor(c.gender).subject}.",
    "pt_cunning": lambda c: f"{c.name} окидывает взглядом уголёк и улыбается: «Поговорим. Только я выбираю тему».",
    "pt_dreamer": lambda c: f"{c.name} смотрит в даль: «Знаешь, дома в это время года цветёт миндаль…»",
    "pt_phlegmatic": lambda c: f"{c.name} ровно кивает: «Говори — я слушаю. Спешки не понимаю».",
    "pt_hot_tempered": lambda c: f"{c.name} вспыхивает с порога: «Ну? Спрашивай, раз уж пришёл!» — и тут же остывает.",
    "pt_sociable": lambda c: f"{c.name} оживляется: «О, гость! Давно никто не заходил — расскажи, как дела?»",
    "pt_loner": lambda c: f"{c.name} отходит в тень, но не уходит: «Говори. Слушаю, но не обещаю отвечать».",
    "pt_resilient": lambda c: f"{c.name} вытирает руки о штаны: «Спрашивай. Я крепкий — меня не сломать».",
    "pt_anxious": lambda c: f"{c.name} косится на дверь: «Тише… вдруг надсмотрщик услышит. Что нужно?»",
    "pt_proud": lambda c: f"{c.name} выпрямляется: «Имя моё — не для торга. Спрашивай, если достоин ответа».",
    "pt_pragmatist": lambda c: f"{c.name} пожимает плечами: «Плен — дело привычки. Задавай вопрос, получишь ответ».",
    "pt_sentimental": lambda c: f"{c.name} гладит старую тряпку: «Поговори со мной… я так скучаю по дому».",
    "pt_shrewd": lambda c: f"{c.name} щурится: «Ты что-то хочешь. Люди не приходят просто так — говори».",
    "pt_stubborn": lambda c: f"{c.name} скрещивает руки: «Говори. Но решения я не меняю — ни за что».",
    "pt_optimist": lambda c: f"{c.name} улыбается: «Привет! Даже здесь бывает хороший день, правда?»",
    "pt_pessimist": lambda c: f"{c.name} вздыхает: «Что ещё осталось спросить? Всё равно хуже не будет».",
    "pt_faithful": lambda c: f"{c.name} оглядывается, потом тихо: «Ты от хозяина? Если от него — я слушаю».",
    "pt_vindictive": lambda c: f"{c.name} усмехается: «Говори. Я всё запоминаю — на всякий случай».",
}


def traitChatGreeting(char: Character) -> str:  # noqa: N802
    traits = prisonerTraits(char)
    first = traits[0] if traits else None
    greeting = TRAIT_GREETINGS.get(first.id) if first else None
    return greeting(char) if greeting else f"{char.name} поднимает глаза: «Говори»."


TRAIT_FALLBACKS: dict[str, Callable[[Character, str], list[str]]] = {
    "pt_stoic": lambda c, ve: [f"{c.name} молчит. Молчание — единственный ответ.", f"{c.name} смотрит сквозь собеседника, будто тот — стена."],
    "pt_defiant": lambda c, ve: [f"«Не командуй мне. Я слышу, но не слушаю», — бросает {c.name}.", f"{c.name} скривится: «Синдикат и его вопросы — в одну корзину»."],
    "pt_meek": lambda c, ve: [f"«Да… как скажешь», — тихо отвечает {c.name}.", f"{c.name} кивает, не глядя в глаза: «Простите, я не знаю, что сказать»."],
    "pt_cunning": lambda c, ve: [f"«Хм… А что мне с этого?», — хитро улыбается {c.name}.", f"{c.name} оценивающе смотрит: «Вопрос неплохой. Но ответ стоит денег»."],
    "pt_dreamer": lambda c, ve: [f"«Знаешь, дома сейчас…» — {c.name} замолкает, уносясь в воспоминания.", f"{c.name} смотрит в потолок: «Я всё ещё жду. Свобода — вопрос времени»."],
    "pt_phlegmatic": lambda c, ve: [f"{c.name} спокойно кивает: «Понял. Дальше — как обычно».", f"«Не вижу причин волноваться», — ровно говорит {c.name}."],
    "pt_hot_tempered": lambda c, ve: [f"«Ну скажи уже нормально!» — вспыхивает {c.name}, тут же успокаиваясь.", f"{c.name} закатывает глаза: «Опять вопросы… Ладно, говори дальше»."],
    "pt_sociable": lambda c, ve: [f"«О, интересно!» — оживляется {c.name}. «А у тебя как?»", f"{c.name} смеётся: «Хороший вопрос! Продолжай, я слушаю»."],
    "pt_loner": lambda c, ve: [f"{c.name} отворачивается: «Я не из тех, кто разговаривает».", f"«Мне некому рассказывать. И не проси», — тихо говорит {c.name}."],
    "pt_resilient": lambda c, ve: [f"«Меня не сломать. Спрашивай дальше», — отвечает {c.name}.", f"{c.name} пожимает плечами: «Что ни день — то испытание. Я держусь»."],
    "pt_anxious": lambda c, ve: [f"{c.name} косится на дверь: «Тише… вдруг услышат».", f"«А это точно безопасно спрашивать?» — нервно уточняет {c.name}."],
    "pt_proud": lambda c, ve: [f"«Я не раб разговоров. Но раз спросил — отвечу», — холодно говорит {c.name}.", f"{c.name} выпрямляется: «Достоинство не продаётся. Даже за свободу»."],
    "pt_pragmatist": lambda c, ve: [f"«Ладно, принимаю как есть. Дальше?» — пожимает плечами {c.name}.", f"{c.name} практично: «Что имеем — то и имеем. Спрашивай»."],
    "pt_sentimental": lambda c, ve: [f"{c.name} отворачивается, чтобы скрыть слёзы: «Простите… я вспомнил дом».", f"«Ты не представляешь, как я скучаю», — шепчет {c.name}."],
    "pt_shrewd": lambda c, ve: [f"{c.name} щурится: «Ты что-то вычисляешь? Я вижу, как люди играют».", f"«Интересно, зачем ты это спрашиваешь», — замечает {c.name}."],
    "pt_stubborn": lambda c, ve: [f"«Моё мнение не изменится. Ни сейчас, ни потом», — твёрдо говорит {c.name}.", f"{c.name} скрещивает руки: «Спорить бесполезно. Я так решил»."],
    "pt_optimist": lambda c, ve: [f"«Знаешь, всё наладится!» — улыбается {c.name}.", f"{c.name} подмигивает: «Даже здесь бывает хороший день»."],
    "pt_pessimist": lambda c, ve: [f"«Зачем ты это спрашиваешь? Всё равно плохо», — вздыхает {c.name}.", f"{c.name} смотрит в пол: «Я уже перестал надеяться. Не трать время»."],
    "pt_faithful": lambda c, ve: [f"«Ты от того, кому я верен? Тогда говори», — внимательно говорит {c.name}.", f"{c.name} кивает: «Я верю людям, которые доказали силу. Ты пока проверяешься»."],
    "pt_vindictive": lambda c, ve: [f"{c.name} усмехается: «Я всё запоминаю. Всё».", f"«Обиды не прощают. Вопросы — тоже», — холодно говорит {c.name}."],
}

TRAIT_SUGGESTIONS: dict[str, list[str]] = {
    "pt_stoic": ["Ты вообще чувствуешь?", "Что тебя держит здесь?", "Расскажи о родине"],
    "pt_defiant": ["Ты бунтуешь?", "Что синдикат у тебя забрал?", "Ты когда-нибудь сбежишь?"],
    "pt_meek": ["Тебе страшно?", "Что тебе приказали?", "Ты смирился?"],
    "pt_cunning": ["Как ты выкручиваешься?", "Где здесь выгодный угол?", "Ты всех обманываешь?"],
    "pt_dreamer": ["О чём ты мечтаешь?", "Какая у тебя родина?", "Ты ждёшь свободу?"],
    "pt_phlegmatic": ["Ты никогда не злишься?", "Что тебя пугает?", "Как ты держишься?"],
    "pt_hot_tempered": ["Ты быстро злишься?", "Что тебя взбесило?", "Ты быстро остываешь?"],
    "pt_sociable": ["С кем ты дружишь?", "Ты скучаешь по людям?", "Расскажи о себе"],
    "pt_loner": ["Ты никому не доверяешь?", "Почему ты один?", "Кому ты доверяешь?"],
    "pt_resilient": ["Что тебя не сломало?", "Ты не устал?", "Как ты выдерживаешь?"],
    "pt_anxious": ["Чего ты боишься?", "Ты в опасности?", "Что будет завтра?"],
    "pt_proud": ["Откуда твоя гордость?", "Ты всё ещё благороден?", "Что для тебя честь?"],
    "pt_pragmatist": ["Ты принял плен?", "Как ты приспособился?", "Что ты здесь понял?"],
    "pt_sentimental": ["По кому ты скучаешь?", "Что ты вспоминаешь?", "Ты плачешь по ночам?"],
    "pt_shrewd": ["Что ты обо мне думаешь?", "Ты меня читаешь?", "Кто здесь главный?"],
    "pt_stubborn": ["Ты никогда не сдаёшься?", "Что заставит сменить решение?", "Ты упрямый?"],
    "pt_optimist": ["Во что ты веришь?", "Ты видишь свет?", "Что хорошего здесь есть?"],
    "pt_pessimist": ["Ты ждёшь худшего?", "Что тебя мучает?", "Ты ещё надеешься?"],
    "pt_faithful": ["Кому ты верен?", "Тебя можно купить?", "Кто заслужил твою веру?"],
    "pt_vindictive": ["Кто тебя обидел?", "Ты ждёшь мести?", "Что ты не прощаешь?"],
}


def traitChatSuggestions(char: Character) -> list[str]:  # noqa: N802
    traits = prisonerTraits(char)
    first = traits[0] if traits else None
    return list(TRAIT_SUGGESTIONS[first.id]) if first and first.id in TRAIT_SUGGESTIONS else []


def respondToPrisonerMessage(char: Character, message: str, dependents: list[Dependent] | None = None) -> str:  # noqa: N802
    text = message.lower()
    ve = verbEndFor(char.gender)
    country = char.country or "неизвестная страна"
    rng: RandomFn = _random.random

    def has(*words: str) -> bool:
        return any(w in text for w in words)

    if has("привет", "здравствуй", "здравствуйте", "хай", "добрый"):
        return _pick(rng, [f"{char.name} кивает, не поднимая глаз.", f"«Приветствую, хозяин», — тихо отвечает {char.name}."])
    if has("имя", "зовут"):
        return f"«Меня зовут {char.name}. Родом из {country}», — говорит {char.name}."
    if has("откуда", "родина", "страна", "где жил", "где родил"):
        return f"«Моя родина — {country}, регион {char.regionName}», — отвечает {char.name}."
    if has("мать", "родитель", "семья", "ребенок", "ребёнок", "родственник", "дочь", "сын"):
        family = prisonerFamily(char, dependents)
        if family and family.kind == "mother":
            return f"«Моя мать — {family.name}, {family.detail}, в регионе {char.regionName}. Синдикат забрал меня, а её оставил», — говорит {char.name}."
        if family and family.kind == "child" and family.inCamp:
            return f"«У меня есть {family.relation} — {family.name}, {family.detail}. Ребёнок здесь, в лагере, и числится отдельно», — тихо говорит {char.name}."
        if family and family.kind == "child":
            return f"«У меня есть {family.relation} — {family.name}, {family.detail}. {'Она' if family.female else 'Он'} остал{'ась' if family.female else 'ся'} в регионе {char.regionName}», — говорит {char.name}."
        if family:
            return f"«Мой {family.relation} — {family.name} — живёт в регионе {char.regionName} и помнит меня по прежней жизни», — отвечает {char.name}."
    if has("рынок", "попадания", "попал", "попала", "попали", "как ты сюда", "как оказал"):
        return f"«Меня продали на рынке — {slaveOriginLabel(char.slaveOrigin).lower()}. Дальше конвои и реестр синдиката», — рассказывает {char.name}."
    if has("захват", "плен", "засад", "нападен", "украл", "похит"):
        return f"«{captureParagraph(rng, char, ve)}», — вспоминает {char.name} с трудом."
    if has("настроение", "чувств", "как дела", "самочувств"):
        submission = char.submission if char.submission is not None else 50
        if submission >= 70:
            return f"«Настроение ровное. Сопротивляться бессмысленно — я принял{ve} свой удел», — отвечает {char.name}."
        if submission >= 40:
            return f"«Чувствую себя странно: часть надежд ещё жива, часть уже мертва», — признаётся {char.name}."
        return f"«Внутри бунт. Каждый день — как последняя капля», — говорит {char.name} сквозь зубы."
    if has("характер", "темперамент", "личность", "какой ты", "какая ты"):
        traits = prisonerTraits(char)
        names = " и ".join(t.name.lower() for t in traits)
        details = "; ".join(t.description for t in traits)
        return f"«Я — {names}: {details}», — говорит {char.name}."
    if has("возраст", "сколько лет"):
        return f"«Мне {char.age} лет», — отвечает {char.name}."
    if has("навык", "умеешь", "умею", "делаешь", "работа", "професс"):
        return f"«Мой навык — {char.skill} из 100. До пленения я был{ve} {formerOccupation(rng, char)}», — говорит {char.name}."
    if has("хозяин", "синдикат", "начальник", "господин", "владел"):
        loyalty = char.loyalty if char.loyalty is not None else 0
        if loyalty >= 50:
            return f"«Синдикат — мой мир теперь. Я служу ему», — отвечает {char.name}."
        return f"«Синдикат забрал всё. Что ещё спросишь?», — холодно говорит {char.name}."
    if has("свобода", "свобод", "побег", "убеж", "бег"):
        submission = char.submission if char.submission is not None else 50
        if submission >= 60:
            return f"«Свобода — мишура. Я давно смирил{ve}ся», — вздыхает {char.name}."
        return f"«Свобода — всё, что у меня осталось», — шепчет {char.name}."
    if has("спасибо", "благодар"):
        return f"«Не благодари», — отводит взгляд {char.name}."
    if has("да", "нет", "хорошо", "понял", "ок", "конечно"):
        return f"«Понял{ve}», — кивает {char.name}."
    traits = prisonerTraits(char)
    first_id = traits[0].id if traits else None
    fallbacks = TRAIT_FALLBACKS[first_id](char, ve) if first_id and first_id in TRAIT_FALLBACKS else []
    return _pick(rng, [
        *fallbacks,
        f"{char.name} молчит, глядя в пол. Очевидно, тема не из приятных.",
        f"«Не знаю, что ещё сказать. Спроси о чём-нибудь другом», — отвечает {char.name}.",
        f"{char.name} перебирает пальцами, подбирая слова: «Моя история — это рынок, конвой и реестр. Больше рассказывать нечего».",
        f"«Я слушаю, хозяин», — говорит {char.name}, но в глазах — пустота.",
    ])