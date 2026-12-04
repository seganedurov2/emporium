"""Character factory — headless port of ``generateCharacter`` and the region
data tables from ``src/gameEngine.ts``.

Portrait / country / city selection is Tier C (render/asset) and is intentionally
omitted: ``generate_character`` produces the deterministic headless subset of
``Character`` that the simulation core needs. ``pick_country`` / ``pick_city`` are
kept for callers that still want the raw data tables.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from emporium_core._js import to_base36
from emporium_core.game_types import Character, PleasureStats
from emporium_core.names import FIRST_NAMES, LAST_NAMES

RandomFn = Callable[[], float]


@dataclass(frozen=True, slots=True)
class Region:
    id: str
    name: str
    code: str


REGIONS: list[Region] = [
    Region("01_north_america", "Северная Америка и Карибы", "01"),
    Region("02_south_america", "Южная Америка", "02"),
    Region("03_western_europe", "Западная Европа и Скандинавия", "03"),
    Region("04_eastern_europe", "Восточная Европа и Балканы", "04"),
    Region("05_middle_east", "Ближний Восток и Кавказ", "05"),
    Region("06_north_africa", "Северная Африка и Сахель", "06"),
    Region("07_west_africa", "Западная Африка", "07"),
    Region("08_central_africa", "Центральная Африка", "08"),
    Region("09_east_south_africa", "Восточная и Южная Африка", "09"),
    Region("10_central_asia", "Центральная Азия и Сибирь", "10"),
    Region("11_east_asia", "Восточная Азия", "11"),
    Region("12_south_asia", "Южная Азия", "12"),
    Region("13_southeast_asia", "Юго-Восточная Азия", "13"),
    Region("14_australia_oceania", "Австралия и Океания", "14"),
    Region("15_roma", "Диаспора рома", "15"),
    Region("16_jewish_diaspora", "Еврейская диаспора", "16"),
    Region("17_pacific_islands", "Тихоокеанские острова", "17"),
    Region("99_ceo", "Исполнительный совет (CEO)", "99"),
]

REGION_COUNTRIES: dict[str, list[str]] = {
    "01_north_america": [
        "Антигуа и Барбуда", "Багамы", "Барбадос", "Белиз", "Канада", "Коста-Рика", "Куба",
        "Доминика", "Доминиканская Республика", "Сальвадор", "Гренада", "Гватемала", "Гаити",
        "Гондурас", "Ямайка", "Мексика", "Никарагуа", "Панама", "Сент-Китс и Невис",
        "Сент-Люсия", "Сент-Винсент и Гренадины", "Тринидад и Тобаго", "США",
    ],
    "02_south_america": [
        "Аргентина", "Боливия", "Бразилия", "Чили", "Колумбия", "Эквадор", "Гайана", "Парагвай",
        "Перу", "Суринам", "Уругвай", "Венесуэла",
    ],
    "03_western_europe": [
        "Андорра", "Австрия", "Бельгия", "Дания", "Финляндия", "Франция", "Германия", "Исландия",
        "Ирландия", "Италия", "Лихтенштейн", "Люксембург", "Мальта", "Монако", "Нидерланды",
        "Норвегия", "Португалия", "Сан-Марино", "Испания", "Швеция", "Швейцария", "Великобритания",
        "Ватикан",
    ],
    "04_eastern_europe": [
        "Албания", "Беларусь", "Босния и Герцеговина", "Болгария", "Хорватия", "Чехия",
        "Эстония", "Греция", "Венгрия", "Косово", "Латвия", "Литва", "Молдова", "Черногория",
        "Северная Македония", "Польша", "Румыния", "Россия", "Сербия", "Словакия", "Словения",
        "Украина",
    ],
    "05_middle_east": [
        "Армения", "Азербайджан", "Бахрейн", "Кипр", "Грузия", "Иран", "Ирак", "Израиль",
        "Иордания", "Кувейт", "Ливан", "Оман", "Палестина", "Катар", "Саудовская Аравия", "Сирия",
        "Турция", "Объединённые Арабские Эмираты", "Йемен",
    ],
    "06_north_africa": [
        "Алжир", "Буркина-Фасо", "Чад", "Египет", "Ливия", "Мали", "Мавритания", "Марокко",
        "Нигер", "Судан", "Тунис",
    ],
    "07_west_africa": [
        "Бенин", "Кабо-Верде", "Кот-д’Ивуар", "Гамбия", "Гана", "Гвинея", "Гвинея-Бисау",
        "Либерия", "Нигерия", "Сенегал", "Сьерра-Леоне", "Того",
    ],
    "08_central_africa": [
        "Ангола", "Камерун", "Центральноафриканская Республика", "Демократическая Республика Конго",
        "Экваториальная Гвинея", "Габон", "Республика Конго", "Сан-Томе и Принсипи",
    ],
    "09_east_south_africa": [
        "Ботсвана", "Бурунди", "Коморы", "Джибути", "Эритрея", "Эсватини", "Эфиопия", "Кения",
        "Лесото", "Мадагаскар", "Малави", "Маврикий", "Мозамбик", "Намибия", "Руанда",
        "Сейшелы", "Сомали", "Южная Африка", "Южный Судан", "Танзания", "Уганда", "Замбия",
        "Зимбабве",
    ],
    "10_central_asia": [
        "Афганистан", "Казахстан", "Киргизия", "Монголия", "Россия", "Таджикистан",
        "Туркменистан", "Узбекистан",
    ],
    "11_east_asia": [
        "Китай", "Япония", "Монголия", "Северная Корея", "Южная Корея", "Тайвань",
    ],
    "12_south_asia": [
        "Афганистан", "Бангладеш", "Бутан", "Индия", "Мальдивы", "Непал", "Пакистан",
        "Шри-Ланка",
    ],
    "13_southeast_asia": [
        "Бруней", "Камбоджа", "Индонезия", "Лаос", "Малайзия", "Мьянма", "Филиппины",
        "Сингапур", "Таиланд", "Восточный Тимор", "Вьетнам",
    ],
    "14_australia_oceania": [
        "Австралия", "Фиджи", "Кирибати", "Маршалловы Острова", "Микронезия", "Науру",
        "Новая Зеландия", "Палау", "Папуа — Новая Гвинея", "Самоа", "Соломоновы Острова", "Тонга",
        "Тувалу", "Вануату",
    ],
    "15_roma": [
        "Албания", "Босния и Герцеговина", "Болгария", "Хорватия", "Чехия", "Франция",
        "Германия", "Греция", "Венгрия", "Италия", "Косово", "Молдова", "Черногория",
        "Нидерланды", "Северная Македония", "Польша", "Румыния", "Россия", "Сербия", "Словакия",
        "Испания", "Турция", "Украина", "Великобритания",
    ],
    "16_jewish_diaspora": [
        "Аргентина", "Австралия", "Бельгия", "Бразилия", "Канада", "Франция", "Германия", "Венгрия",
        "Израиль", "Италия", "Мексика", "Нидерланды", "Польша", "Россия", "Южная Африка", "Испания",
        "Украина", "Великобритания", "США", "Уругвай",
    ],
    "17_pacific_islands": [
        "Фиджи", "Кирибати", "Маршалловы Острова", "Микронезия", "Науру",
        "Палау", "Папуа — Новая Гвинея", "Самоа", "Соломоновы Острова", "Тонга",
        "Тувалу", "Вануату", "Французская Полинезия", "Новая Каледония", "Гуам",
        "Северные Марианские Острова", "Американское Самоа", "Уоллис и Футуна", "Токелау", "Питкэрн",
    ],
    "99_ceo": ["Женева (Швейцария)", "Лондон (Великобритания)", "Сингапур"],
}

REGION_CITIES: dict[str, list[str]] = {
    "01_north_america": [
        "Нью-Йорк", "Лос-Анджелес", "Чикаго", "Хьюстон", "Торонто", "Мехико",
        "Гавана", "Майами", "Ванкувер", "Монреаль", "Сан-Франциско", "Атланта",
        "Даллас", "Кингстон", "Порт-оф-Спейн", "Сан-Хуан", "Гватемала",
        "Сан-Хосе", "Панама", "Нассау",
    ],
    "02_south_america": [
        "Буэнос-Айрес", "Сан-Паулу", "Рио-де-Жанейро", "Богота", "Лима",
        "Сантьяго", "Каракас", "Кито", "Ла-Пас", "Монтевидео", "Асунсьон",
        "Парамарибо", "Джорджтаун", "Бразилиа", "Сальвадор", "Форталеза",
        "Медельин", "Кали", "Гуаякиль", "Вальпараисо",
    ],
    "03_western_europe": [
        "Лондон", "Париж", "Берлин", "Мадрид", "Рим", "Амстердам", "Брюссель",
        "Вена", "Стокгольм", "Осло", "Копенгаген", "Хельсинки", "Дублин",
        "Лиссабон", "Цюрих", "Женева", "Мюнхен", "Гамбург", "Милан", "Барселона",
        "Рейкьявик", "Монако", "Вадуц", "Люксембург", "Сан-Марино",
        "Андорра-ла-Велья", "Ватикан",
    ],
    "04_eastern_europe": [
        "Москва", "Санкт-Петербург", "Киев", "Варшава", "Прага", "Будапешт",
        "Бухарест", "София", "Афины", "Белград", "Загреб", "Сараево", "Подгорица",
        "Скопье", "Тирана", "Кишинёв", "Минск", "Вильнюс", "Рига", "Таллин",
        "Братислава", "Любляна", "Краков", "Одесса", "Харьков",
    ],
    "05_middle_east": [
        "Стамбул", "Анкара", "Тегеран", "Багдад", "Дамаск", "Алеппо",
        "Иерусалим", "Тель-Авив", "Бейрут", "Амман", "Эр-Рияд", "Джидда",
        "Доха", "Дубай", "Абу-Даби", "Кувейт", "Манама", "Маскат", "Ереван",
        "Баку", "Тбилиси", "Никосия", "Сана", "Мосул", "Басра", "Шираз",
        "Исфахан",
    ],
    "06_north_africa": [
        "Каир", "Александрия", "Алжир", "Оран", "Тунис", "Сфакс", "Рабат",
        "Касабланка", "Марракеш", "Триполи", "Бенгази", "Хартум", "Нуакшот",
        "Бамако", "Ниамей", "Нджамена", "Уагадугу",
    ],
    "07_west_africa": [
        "Лагос", "Абуджа", "Аккра", "Дакар", "Абиджан", "Ломе", "Котону",
        "Фритаун", "Монровия", "Банжул", "Бисау", "Конакри", "Прая",
    ],
    "08_central_africa": [
        "Киншаса", "Браззавиль", "Яунде", "Луанда", "Либревиль", "Банги",
        "Нджамена", "Малабо", "Сан-Томе",
    ],
    "09_east_south_africa": [
        "Найроби", "Аддис-Абеба", "Кампала", "Дар-эс-Салам", "Могадишо",
        "Джибути", "Асмара", "Кигали", "Бужумбура", "Лусака", "Хараре",
        "Мапуту", "Йоханнесбург", "Кейптаун", "Дурбан", "Виндхук", "Габороне",
        "Масеру", "Лилонгве", "Блантайр", "Антананариву", "Порт-Луи", "Морони",
        "Претория", "Мбабане", "Джуба",
    ],
    "10_central_asia": [
        "Алматы", "Астана", "Ташкент", "Самарканд", "Бишкек", "Душанбе",
        "Ашхабад", "Кабул", "Улан-Батор", "Новосибирск", "Екатеринбург",
        "Красноярск", "Омск", "Иркутск", "Владивосток", "Шымкент",
        "Караганда", "Нукус", "Бухара", "Худжанд", "Ош",
    ],
    "11_east_asia": [
        "Пекин", "Шанхай", "Гуанчжоу", "Шэньчжэнь", "Токио", "Осака", "Сеул",
        "Пхеньян", "Тайбэй", "Гонконг", "Макао", "Чунцин", "Тяньцзинь", "Ухань",
        "Сиань", "Ханчжоу", "Нанкин", "Циндао", "Далянь", "Саппоро", "Нагоя",
        "Фукуока", "Пусан", "Инчхон",
    ],
    "12_south_asia": [
        "Дели", "Мумбаи", "Калькутта", "Ченнаи", "Бангалор", "Хайдарабад",
        "Ахмедабад", "Пуна", "Карачи", "Лахор", "Исламабад", "Дакка",
        "Катманду", "Коломбо", "Тхимпху", "Мале", "Кабул",
    ],
    "13_southeast_asia": [
        "Бангкок", "Ханой", "Хошимин", "Джакарта", "Сингапур", "Куала-Лумпур",
        "Манила", "Пномпень", "Вьентьян", "Янгон", "Дили", "Бандар-Сери-Бегаван",
        "Сиемреап", "Сурабая", "Медан", "Макассар", "Чиангмай", "Пхукет",
        "Себу", "Давао", "Кучинг", "Пенанг", "Хайфон",
    ],
    "14_australia_oceania": [
        "Сидней", "Мельбурн", "Брисбен", "Перт", "Аделаида", "Канберра",
        "Окленд", "Веллингтон", "Крайстчерч", "Сува", "Порт-Морсби", "Хониара",
        "Порт-Вила", "Нукуалофа", "Апиа", "Фунафути", "Тарава", "Маджуро",
        "Ярен", "Корор",
    ],
    "15_roma": [
        "Скопье", "София", "Бухарест", "Будапешт", "Белград", "Сараево",
        "Тирана", "Кишинёв", "Мадрид", "Барселона", "Париж", "Марсель", "Рим",
        "Милан", "Афины", "Салоники", "Стамбул", "Анкара", "Варшава", "Краков",
        "Прага", "Братислава", "Лондон", "Бирмингем", "Манчестер", "Москва",
        "Киев", "Харьков", "Амстердам", "Роттердам", "Кёльн", "Берлин",
    ],
    "16_jewish_diaspora": [
        "Иерусалим", "Тель-Авив", "Нью-Йорк", "Лос-Анджелес", "Майами",
        "Торонто", "Монреаль", "Лондон", "Манчестер", "Париж", "Марсель",
        "Берлин", "Мюнхен", "Вена", "Будапешт", "Буэнос-Айрес", "Сан-Паулу",
        "Рио-де-Жанейро", "Мехико", "Москва", "Санкт-Петербург", "Киев",
        "Одесса", "Мельбурн", "Сидней", "Амстердам", "Антверпен", "Рим",
        "Милан", "Мадрид", "Барселона", "Йоханнесбург", "Кейптаун",
        "Монтевидео",
    ],
    "17_pacific_islands": [
        "Сува", "Порт-Вила", "Хониара", "Нукуалофа", "Апиа", "Фунафути",
        "Тарава", "Маджуро", "Ярен", "Корор", "Порт-Морсби", "Нумеа", "Папеэте",
        "Хагатна", "Сайпан", "Паго-Паго", "Матауту",
    ],
    "99_ceo": ["Женева", "Лондон", "Сингапур"],
}

ROLES: list[str] = [
    "Master Operative", "Senior Agent", "Logistics Expert",
    "Negotiator", "Security Chief", "Accountant",
]


def _pick_region(region_id: str | None, random: RandomFn) -> Region:
    if region_id:
        return next((r for r in REGIONS if r.id == region_id), REGIONS[0])
    return REGIONS[math.floor(random() * len(REGIONS))]


def pickAge(random: RandomFn | None = None) -> int:  # noqa: N802
    import random as _random
    rng = random or _random.random
    return math.floor(rng() * 43) + 18


def pickCountry(region_id: str, random: RandomFn | None = None) -> str:  # noqa: N802
    import random as _random
    rng = random or _random.random
    pool = REGION_COUNTRIES.get(region_id)
    if not pool:
        return "Неизвестно"
    return pool[math.floor(rng() * len(pool))]


def pickCity(region_id: str, random: RandomFn | None = None) -> str:  # noqa: N802
    import random as _random
    rng = random or _random.random
    pool = REGION_CITIES.get(region_id)
    if not pool:
        return "Неизвестно"
    return pool[math.floor(rng() * len(pool))]


def generateCharacter(  # noqa: N802
    region_id: str | None = None,
    gender_override: str | None = None,
    random: RandomFn | None = None,
) -> Character:
    import random as _random
    rng = random or _random.random

    reg = _pick_region(region_id, rng)
    gender_rand = rng()
    if gender_override is not None:
        gender = gender_override
    elif gender_rand < 0.48:
        gender = "women"
    elif gender_rand < 0.96:
        gender = "men"
    else:
        gender = "trans"

    name_list = FIRST_NAMES[gender]
    name = f"{name_list[math.floor(rng() * len(name_list))]} {LAST_NAMES[math.floor(rng() * len(LAST_NAMES))]}"
    skill = math.floor(rng() * 60) + 30
    price = math.floor(skill * 250 + rng() * 5000)
    role = ROLES[math.floor(rng() * len(ROLES))]
    char_id = "char_" + to_base36(math.floor(rng() * 1e15))
    age = math.floor(rng() * 43) + 18
    loyalty = math.floor(rng() * 40) + 60
    submission = math.floor(rng() * 50) + 40

    return Character(
        id=char_id,
        name=name,
        age=age,
        gender=gender,
        region=reg.id,
        regionName=reg.name,
        exactHealth=95,
        healthLevel="Pristine",
        exactExhaustion=15,
        exhaustionLevel="Rested",
        skinCondition="Clear",
        assignedVenue="trade",
        managerialRole="none",
        skill=skill,
        loyalty=loyalty,
        submission=submission,
        price=price,
        role=role,
        pleasureStats=PleasureStats(vaginalCount=0),
    )


@dataclass(slots=True)
class SlaveCharacterParams:
    regionId: str  # noqa: N815
    quality: str
    origin: str
    name: str | None = None


def generateSlaveCharacter(params: SlaveCharacterParams, random: RandomFn | None = None) -> Character:  # noqa: N802
    import random as _random
    rng = random or _random.random

    reg = next((r for r in REGIONS if r.id == params.regionId), REGIONS[0])
    quality_mult = (
        1.0 if params.quality == "legendary"
        else 0.7 if params.quality == "high"
        else 0.45 if params.quality == "medium"
        else 0.2
    )
    skill = max(5, math.floor((rng() * 40 + 20) * quality_mult))
    price = math.floor(skill * 120 + rng() * 3000)

    gender_rand = rng()
    gender = "women" if gender_rand < 0.5 else "men" if gender_rand < 0.95 else "trans"
    name_list = FIRST_NAMES[gender]
    if params.name:
        name = params.name
    else:
        name = f"{name_list[math.floor(rng() * len(name_list))]} {LAST_NAMES[math.floor(rng() * len(LAST_NAMES))]}"

    country = pickCountry(reg.id, rng)

    if params.quality == "legendary":
        submission = math.floor(rng() * 15 + 85)
    elif params.quality == "high":
        submission = math.floor(rng() * 25 + 60)
    elif params.quality == "medium":
        submission = math.floor(rng() * 35 + 40)
    else:
        submission = math.floor(rng() * 50 + 20)

    role = (
        "Легендарная добыча (раб)" if params.quality == "legendary"
        else "Пойманная элита (раб)" if params.quality == "high"
        else "Пойманный ветеран (раб)" if params.quality == "medium"
        else "Пойманный головорез (раб)"
    )

    char_id = "slave_" + to_base36(math.floor(rng() * 1e15))
    age = math.floor(rng() * 20) + 18
    loyalty = math.floor(rng() * 20 + 10)
    legendary = params.quality == "legendary"

    return Character(
        id=char_id,
        name=name,
        age=age,
        gender=gender,
        region=reg.id,
        regionName=reg.name,
        country=country,
        role=role,
        price=price,
        skill=skill,
        loyalty=loyalty,
        assignedVenue="pleasure_house",
        managerialRole="none",
        healthLevel="Good" if legendary else "Fair",
        exhaustionLevel="Rested" if legendary else "Tired",
        exactHealth=85 if legendary else 70,
        exactExhaustion=20 if legendary else 40,
        skinCondition="Flawless" if legendary else "Clear",
        submission=submission,
        pleasureStats=PleasureStats(vaginalCount=0),
        isSlave=True,
        slaveOrigin=params.origin,
    )