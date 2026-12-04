"""Support modules — port of eight small TS modules that the UI layers share:

- ``src/rosterSort.ts``       -> ``roster_sort``      (roster sorting)
- ``src/staffingCalculator.ts`` -> ``staffing``       (hospital staffing)
- ``src/settings.ts``         -> ``settings``        (app settings load/save)
- ``src/terminology.ts``      -> ``terminology``     (platform terminology)
- ``src/titleScreen.ts``      -> ``title_screen``    (continue-campaign slot)
- ``src/supplyRisk.ts``       -> ``supply_risk``     (regional supply context)
- ``src/escapeStack.ts``      -> ``escape_stack``    (Escape key ownership)
- ``src/marketRefreshLogic.ts`` -> ``market_refresh`` (weekly market restock)

Everything is pure and deterministic: ``localStorage`` / React hooks are
replaced by injected dict-like stores, ``Math.random`` by ``RandomFn``.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Literal, cast

def _building_definition(building_id: str) -> Any:
    from emporium_core.engines.buildings import get_building_definition

    return get_building_definition(cast(Any, building_id))

# ===========================================================================
# rosterSort — src/rosterSort.ts
# ===========================================================================



RosterSortId = Literal[
    "none", "name", "age", "gender", "health", "exhaustion",
    "earnings", "pregnancy", "idle", "purchase", "value",
]




@dataclass(frozen=True)


class RosterSortOption:
    id: RosterSortId
    label: str
    descending: bool


# Порядок групп при сортировке по полу: женщины, мужчины, трансгендеры.
GENDER_SORT_ORDER: tuple[str, str, str] = ("women", "men", "trans")

# Порядок опций в селекторе; ``descending`` — начальное направление.
ROSTER_SORT_OPTIONS: list[RosterSortOption] = [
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
]




def rosterSortById(id: RosterSortId) -> RosterSortOption:
    return next((o for o in ROSTER_SORT_OPTIONS if o.id == id), ROSTER_SORT_OPTIONS[0])




def worksVenue(venue: str | None) -> bool:
    """true, если персонал занят на какой-либо площадке (не «без работы»)."""
    return bool(venue) and venue != "unassigned"




def _gender_sort_rank(gender: str) -> int:
    try:
        return GENDER_SORT_ORDER.index(gender)
    except ValueError:
        return len(GENDER_SORT_ORDER)




def rosterSortValue(char: dict[str, Any], mode: RosterSortId) -> int:
    """Числовой ключ сортировки для персонажей (пленники/сотрудники ростера)."""
    if mode == "age":
        return int(char.get("age") or 0)
    if mode == "gender":
        return _gender_sort_rank(char.get("gender") or "")
    if mode == "health":
        return int(char.get("exactHealth") or 0)
    if mode == "exhaustion":
        return int(char.get("exactExhaustion") or 0)
    if mode == "earnings":
        return int((char.get("pleasureStats") or {}).get("totalEarnings") or 0)
    if mode == "pregnancy":
        pregnancy = char.get("pregnancy")
        return int(pregnancy["daysPregnant"]) if pregnancy else -1
    if mode == "idle":
        return 0 if worksVenue(char.get("assignedVenue")) else 1
    if mode == "purchase":
        return int(char.get("acquiredWeek") or 0)
    if mode == "value":
        from emporium_core.engines.slave_contracts import marketValueOf

        return int(marketValueOf(char))  # type: ignore[arg-type]
    return 0




def sortRoster(
    roster: list[Any],
    mode: RosterSortId,
    descending: bool,
    getSortValue: Callable[[Any, RosterSortId], int],
) -> list[Any]:
    """Стабильная сортировка любого ростера: сначала по ключу режима, затем по
    имени (как в «Доме удовольствия»)."""
    if mode == "none":
        return roster
    direction = -1 if descending else 1
    by_name = lambda item: item["name"]
    if mode == "name":
        return sorted(roster, key=by_name, reverse=descending)
    return sorted(
        roster,
        key=lambda item: (direction * getSortValue(item, mode), by_name(item)),  # type: ignore[no-untyped-call]
    )




def characterSortValue(char: dict[str, Any], mode: RosterSortId) -> int:
    return rosterSortValue(char, mode)




ROSTER_SORT_CONTROL_LABEL = "Сменить направление сортировки"


# ===========================================================================
# staffingCalculator — src/staffingCalculator.ts
# ===========================================================================




@dataclass


class StaffingInput:
    roster: list[dict[str, Any]]
    # Состояние больницы: ключ ``patients`` — список пациентов.
    hospital: dict[str, Any]
    psychologistsOnDuty: list[dict[str, Any]]




@dataclass


class StaffingBreakdown:
    hospitalPatients: int
    waitingPatients: int
    psychologistCases: int




@dataclass


class StaffingRecommendation:
    doctors: int
    nurses: int
    psychologists: int
    totalPatients: int
    breakdown: StaffingBreakdown




_PATIENTS_PER_DOCTOR = 4


_PATIENTS_PER_NURSE = 3


_CASES_PER_PSYCHOLOGIST = 4




def _psychologist_thresholds(skill: int) -> dict[str, int]:
    """Пороги оценки кейса психологом (psychologistEngine)."""
    return {
        "submission": max(0, 30 - skill),
        "stress": 40 + skill,
        "trauma": 25 + skill // 2,
    }




def _assess_psychologist_case(char: dict[str, Any], thresholds: dict[str, int]) -> bool:
    submission = int(char.get("submission") or 0)
    stress = int(char.get("stress") or 0)
    trauma = int(char.get("trauma") or 0)
    return (
        submission < thresholds["submission"]
        or stress > thresholds["stress"]
        or trauma > thresholds["trauma"]
    )




def calculateStaffing(input: StaffingInput) -> StaffingRecommendation:
    patients = input.hospital.get("patients") or []
    hospitalPatients = len(patients)
    patient_ids = {p["characterId"] for p in patients if isinstance(p, dict) and "characterId" in p}

    waiting: list[dict[str, Any]] = []
    for char in input.roster:
        if char.get("assignedTask"):
            continue
        if char.get("id") in patient_ids:
            continue
        pregnancy = char.get("pregnancy")
        is_pregnant = pregnancy is not None and pregnancy.get("status") == "pregnant"
        days = int(pregnancy.get("daysPregnant") or 0) if pregnancy else 0
        exact_health = char.get("exactHealth")
        health = int(exact_health) if exact_health is not None else 100
        if is_pregnant and days >= 140:
            waiting.append(char)  # родильная койка
        elif health <= 40:
            waiting.append(char)  # лечение
        elif is_pregnant and days < 140:
            waiting.append(char)  # наблюдение
    waitingPatients = len(waiting)

    thresholds = (
        _psychologist_thresholds(max(int(p.get("skill") or 0) for p in input.psychologistsOnDuty))
        if input.psychologistsOnDuty
        else _psychologist_thresholds(0)
    )
    psychologistCases = 0
    for char in input.roster:
        if char.get("assignedTask") or char.get("role") == "Chief Executive Officer":
            continue
        if _assess_psychologist_case(char, thresholds):
            psychologistCases += 1

    totalPatients = hospitalPatients + waitingPatients + psychologistCases
    return StaffingRecommendation(
        doctors=max(1, math.ceil(totalPatients / _PATIENTS_PER_DOCTOR)),
        nurses=max(1, math.ceil(totalPatients / _PATIENTS_PER_NURSE)),
        psychologists=max(1, math.ceil(psychologistCases / _CASES_PER_PSYCHOLOGIST)),
        totalPatients=totalPatients,
        breakdown=StaffingBreakdown(
            hospitalPatients=hospitalPatients,
            waitingPatients=waitingPatients,
            psychologistCases=psychologistCases,
        ),
    )


# ===========================================================================
# settings — src/settings.ts
# ===========================================================================



_SETTINGS_STORAGE_KEY = "emporium_settings"




@dataclass


class DataProtectionSettings:
    encryption_at_rest: bool = False
    tls_wss: bool = False
    audit_log: bool = False




@dataclass


class AppSettings:
    """Настройки приложения (orientation/notifications/тема и защита данных)."""

    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    notifications: bool = True
    emporium_3d: bool = False
    ar_mode: bool = False
    data_protection: DataProtectionSettings = field(default_factory=DataProtectionSettings)
    theme: Literal["dark", "light"] = "dark"




def defaultSettings() -> AppSettings:
    return AppSettings()




def _or(value: Any, default: bool) -> bool:
    return value if isinstance(value, bool) else default




def loadSettings(store: Any = None) -> AppSettings:
    """Читает настройки из хранилища. Некорректные поля заменяются значениями
    по умолчанию. ``store`` — dict-like хранилище с ``get``/``set``/``remove``."""
    if store is None:
        return defaultSettings()
    try:
        raw = store.get(_SETTINGS_STORAGE_KEY)
    except Exception:
        return defaultSettings()
    if not raw:
        return defaultSettings()
    import json

    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return defaultSettings()
    if not isinstance(parsed, dict):
        return defaultSettings()

    orientation = parsed.get("orientation")
    theme = parsed.get("theme")
    dp_raw = parsed.get("data_protection")
    dp = dp_raw if isinstance(dp_raw, dict) else {}
    return AppSettings(
        orientation=(
            orientation
            if orientation in ("portrait", "landscape")
            else defaultSettings().orientation
        ),
        notifications=_or(parsed.get("notifications"), True),
        emporium_3d=_or(parsed.get("emporium_3d"), False),
        ar_mode=_or(parsed.get("ar_mode"), False),
        data_protection=DataProtectionSettings(
            encryption_at_rest=_or(dp.get("encryption_at_rest"), False),
            tls_wss=_or(dp.get("tls_wss"), False),
            audit_log=_or(dp.get("audit_log"), False),
        ),
        theme=theme if theme in ("light", "dark") else "dark",
    )




def saveSettings(settings: AppSettings, store: Any = None) -> None:
    """Сохраняет настройки и сразу применяет ориентацию экрана."""
    if store is None:
        return
    import json

    try:
        store.set(_SETTINGS_STORAGE_KEY, json.dumps({
            "orientation": settings.orientation,
            "notifications": settings.notifications,
            "emporium_3d": settings.emporium_3d,
            "ar_mode": settings.ar_mode,
            "data_protection": {
                "encryption_at_rest": settings.data_protection.encryption_at_rest,
                "tls_wss": settings.data_protection.tls_wss,
                "audit_log": settings.data_protection.audit_log,
            },
            "theme": settings.theme,
        }, ensure_ascii=False))
    except Exception:
        pass  # storage unavailable
    # ``setOrientationLock`` — слой платформы (telegram), в headless-ядре нет.


# ===========================================================================
# terminology — src/terminology.ts
# ===========================================================================



Platform = Literal["original", "tiktok"]



TERMINOLOGY_KEYS = (
    "slaves", "captives", "pleasureHouse", "bdsmRoom", "breaking",
    "submission", "discipline", "operative", "slave_fem", "slave_masc",
    "prisoner", "prisoners", "pleasure_house", "strip_club", "beauty_salon",
    "bdsm_room", "objects", "lot", "lots", "captive_lots",
    "regional_purchase", "market_entry_story",
)

TERMINOLOGY: dict[str, dict[str, str]] = {
    "original": {
        "slaves": "пленники",
        "captives": "пленные",
        "pleasureHouse": "дом удовольствий",
        "bdsmRoom": "БДСМ-комната",
        "breaking": "умиротворение",
        "submission": "покорность",
        "discipline": "дисциплина",
        "operative": "оперативник",
        "slave_fem": "рабыня",
        "slave_masc": "раб",
        "prisoner": "пленник",
        "prisoners": "пленники",
        "pleasure_house": "дом удовольствий",
        "strip_club": "стрип-клуб",
        "beauty_salon": "салон красоты",
        "bdsm_room": "Исправительный Центр",
        "objects": "предметы",
        "lot": "лот",
        "lots": "лоты",
        "captive_lots": "партии пленных",
        "regional_purchase": "региональная закупка",
        "market_entry_story": "биография поступления",
    },
    "tiktok": {
        "slaves": "специалисты",
        "captives": "кандидаты",
        "pleasureHouse": "центр отдыха",
        "bdsmRoom": "студия коучинга",
        "breaking": "обучение",
        "submission": "профессионализм",
        "discipline": "корпоративная этика",
        "operative": "сотрудник",
        "slave_fem": "специалистка",
        "slave_masc": "специалист",
        "prisoner": "кандидат",
        "prisoners": "кандидаты",
        "pleasure_house": "центр отдыха",
        "strip_club": "клуб",
        "beauty_salon": "салон",
        "bdsm_room": "тренинговый центр",
        "objects": "инструменты",
        "lot": "партия",
        "lots": "партии",
        "captive_lots": "партии кандидатов",
        "regional_purchase": "региональная закупка",
        "market_entry_story": "история поступления",
    },
}




def getTerm(term: str, platform: Platform = "original") -> str:
    """Термин для платформы; незнакомые ключи возвращаются как есть."""
    table = TERMINOLOGY.get(platform, TERMINOLOGY["original"])
    return table.get(term, term)


# ===========================================================================
# titleScreen — src/titleScreen.ts
# ===========================================================================




@dataclass


class SaveSlotInfo:
    exists: bool
    campaignName: str = ""
    week: int = 0
    timestamp: str = ""




@dataclass


class SavedSlotChoice:
    slot: int
    info: SaveSlotInfo




_TIMESTAMP_RE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})[,\s]+(\d{2}):(\d{2}):(\d{2})")




def slotRecency(timestamp: str) -> float:
    """Метка времени слота в виде числа для сравнения. Неразбираемые значения
    дают 0: сортировка строк была бы неверной ("09.11" идёт после "26.11")."""
    if not timestamp:
        return 0
    try:
        parsed = _parse_iso_timestamp(timestamp)
    except ValueError:
        parsed = None
    if parsed is not None:
        return parsed
    match = _TIMESTAMP_RE.match(timestamp)
    if not match:
        return 0
    day, month, year, hours, minutes, seconds = match.groups()
    import datetime as _dt

    stamp = _dt.datetime(
        int(year), int(month), int(day), int(hours), int(minutes), int(seconds),
        tzinfo=_dt.timezone.utc,
    )
    return stamp.timestamp()




def _parse_iso_timestamp(timestamp: str) -> float:
    import datetime as _dt

    # JS Date.parse accepts "2026-01-02T10:00:00Z", "26.11.2026, 09:00" и т.п.
    cleaned = timestamp.replace(",", "")
    try:
        parsed = _dt.datetime.fromisoformat(cleaned.strip())
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_dt.timezone.utc)
        return parsed.timestamp()
    except ValueError:
        return _dt.datetime.fromisoformat(cleaned.strip()).timestamp()


SAVE_SLOTS: tuple[int, ...] = (1, 2, 3, 4)




def pickSavedSlot(
    slots: dict[int, SaveSlotInfo],
    preferredSlot: int | None = None,
) -> SavedSlotChoice | None:
    """Выбирает слот для «Продолжить кампанию». Слот, где игрок был в последний
    раз, выигрывает, если там ещё есть кампания; иначе — самый свежий сейв.
    Возвращает ``None``, когда ни в одном слоте нет кампании."""
    candidates = []
    for slot in SAVE_SLOTS:
        info = slots.get(slot)
        if info is not None and info.exists:
            candidates.append((slot, info))
    if not candidates:
        return None
    if preferredSlot is not None:
        for slot, info in candidates:
            if slot == preferredSlot:
                return SavedSlotChoice(slot=slot, info=info)
    best_slot, best_info = candidates[0]
    for slot, info in candidates[1:]:
        if slotRecency(info.timestamp) > slotRecency(best_info.timestamp):
            best_slot, best_info = slot, info
    return SavedSlotChoice(slot=best_slot, info=best_info)




def describeSavedSlot(choice: SavedSlotChoice) -> str:
    return f"{choice.info.campaignName} · слот {choice.slot} · неделя {choice.info.week}"


# ===========================================================================
# supplyRisk — src/supplyRisk.ts
# ===========================================================================




def _clamp_int(value: Any, low: int, high: int) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0
    if math.isnan(number):
        number = 0
    return int(max(low, min(high, round(number))))




def _market_improvement_effects(marketImprovements: dict[str, Any] | None) -> dict[str, float]:
    """marketImprovementsEngine.marketImprovementEffects (нужные поля)."""
    improvements = marketImprovements or {}
    out: dict[str, float] = {}
    if improvements.get("infoNetwork"):
        out["pricePenaltyReduction"] = 0.15
    if improvements.get("smuggling"):
        out["supplyChanceBonus"] = 0.1
        out["riskReduction"] = 0.05
    if improvements.get("customsBroker"):
        out["riskReduction"] = out.get("riskReduction", 0) + 0.1
    return out




def _building_weekly_effects(auxiliaryBuildings: list[dict[str, Any]] | None, employees: list[dict[str, Any]] | None) -> dict[str, Any]:
    """buildingsEngine.calculateBuildingWeeklyEffects — поля, которые нужны
    контексту поставки: охрана, снижение скандала, эскорт-экипаж."""
    buildings = auxiliaryBuildings or []
    guard_strength = 0.0
    scandal_reduction = 0.0
    for building in buildings:
        try:
            definition = _building_definition(building["id"])
        except Exception:
            continue
        level = int(building.get("level") or 0)
        if definition.id == "guard_house":
            guard_strength += level
        if definition.id == "security_office":
            scandal_reduction += level
    escort = [
        e for e in (employees or [])
        if e.get("assignedVenue") == "escort" or e.get("specialty") == "escort"
    ]
    return {"guardStrength": guard_strength, "scandalRiskReduction": scandal_reduction, "escortCrew": escort}




def supplyRiskCtx(state: dict[str, Any]) -> dict[str, Any]:
    """Контекст риска региональной поставки: логистика (навык и лояльность
    эскорта), безопасность (репутация, охрана, снижение риска скандала) и
    эффекты улучшений рынка."""
    fx = _market_improvement_effects(state.get("marketImprovements"))
    be = _building_weekly_effects(state.get("auxiliaryBuildings"), state.get("employees"))
    escort = be["escortCrew"] or []
    if escort:
        avg = sum(
            (int(e.get("skill") or 0)) * 0.7 + (int(e.get("loyalty") or 0)) * 0.3
            for e in escort
        ) / len(escort)
        logisticsHealth = _clamp_int(avg, 10, 100)
    else:
        logisticsHealth = _clamp_int(40 + (float(state.get("reputation") or 0)) * 0.35, 20, 75)
    securityLevel = _clamp_int(
        (float(state.get("reputation") or 0)) * 0.55
        + (float(be["guardStrength"]) or 0) * 10
        + (float(be["scandalRiskReduction"]) or 0) * 0.8,
        10,
        100,
    )
    return {"effects": fx, "logisticsHealth": logisticsHealth, "securityLevel": securityLevel}


# ===========================================================================
# escapeStack — src/escapeStack.ts
# ===========================================================================



EscapeAction = Literal[
    "close_app_menu",        # закрыть меню приложения в игре
    "close_mobile_menu",     # закрыть мобильную навигацию
    "close_notifications",   # закрыть выпадающий список уведомлений
]




def resolveEscape(state: dict[str, Any]) -> EscapeAction | None:
    """Стек оверлеев, сверху вниз: уведомления, мобильная навигация, меню.
    Один press всегда закрывает ровно один слой."""
    if state.get("notificationsOpen"):
        return "close_notifications"
    if state.get("mobileMenuOpen"):
        return "close_mobile_menu"
    if state.get("appMenuOpen"):
        return "close_app_menu"
    return None


# ===========================================================================
# marketRefreshLogic — src/marketRefreshLogic.ts
# ===========================================================================

# Шанс, что неделя объявит о «новой партии» в журнале.


_SHIPMENT_ANNOUNCE_CHANCE = 0.4




@dataclass


class MarketRefreshResult:
    triggered: bool
    message: str
    pool: list[Any]




def triggerWeeklyMarketRefresh(
    pool: list[Any],
    reservedCharacterIds: list[str] | None = None,
    random: Any = None,
) -> MarketRefreshResult:
    """Пополнение глобального рынка на новую неделю. Зарезервированные, но не
    выкупленные кандидаты сохраняют свои места на одно обновление; всё остальное
    заменяется новыми лицами."""
    from emporium_core.engines.game import refreshMarketPool
    from emporium_core.rng import create_seeded_random

    rng = random if random is not None else create_seeded_random(0)
    reserved = reservedCharacterIds or []
    next_pool = refreshMarketPool(pool, reserved, rng)
    triggered = (
        rng.random() < _SHIPMENT_ANNOUNCE_CHANCE
        if hasattr(rng, "random")
        else rng() < _SHIPMENT_ANNOUNCE_CHANCE
    )
    return MarketRefreshResult(
        triggered=triggered,
        message=(
            "Глобальный рынок: из регионов прибыла новая партия кандидатов."
            if triggered
            else "Глобальный рынок обновлён: свободные места заняли новые кандидаты."
        ),
        pool=next_pool,
    )
