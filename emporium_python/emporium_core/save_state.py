"""Save migration — port of ``src/saveState.ts`` → ``migrateCampaignState``.

Turns arbitrary persisted payloads into a shape the engines can trust. Every
sub-record goes through its own normalizer; unknown or foreign values fall
back to defaults instead of crashing the load, and the returned state is the
same dataclass tree the TS app keeps in ``useState``.

Version history (``version`` field):
  1..3 — pre-0.3 campaigns (no meta-progress, no market economy);
  4    — 0.5.x: metaProgress + event history added, market pools reshaped;
  5    — 0.6.5 «Рынок и спрос»: marketDemand, regionalStanding, venueRequests.
"""
from __future__ import annotations

import math
from typing import Any, Callable, TypeVar

from emporium_core.campaign.campaign_script import normalizeCampaignScript
from emporium_core.engines.buildings import (
    create_initial_buildings,
    get_building_definition,
    total_post_count,
)

T = TypeVar("T")

# Version of the save schema the engines currently read.
CURRENT_SAVE_VERSION = 5

# Baseline number of employee hiring slots in a fresh campaign.
_MIN_HIRING_SLOTS = 3


def _is_record(value: Any) -> bool:
    return isinstance(value, dict)


def _number(value: Any, default: float = 0.0) -> float:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return default
    return n if math.isfinite(n) else default


def _int_or(value: Any, default: int) -> int:
    return int(_number(value, default))


def _str(value: Any, default: str = "") -> str:
    return value if isinstance(value, str) else default


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _filter_map(values: Any, predicate: Callable[[Any], bool], normalize: Callable[[Any], Any]) -> list[Any]:
    if not isinstance(values, list):
        return []
    out: list[Any] = []
    for item in values:
        if predicate(item):
            normalized = normalize(item)
            if normalized is not None:
                out.append(normalized)
    return out


def _with_finite_numbers(record: dict[str, Any], keys: list[str]) -> dict[str, Any]:
    out = dict(record)
    for key in keys:
        out[key] = _number(record.get(key), 0)
    return out


def _with_nonneg_int(record: dict[str, Any], keys: list[str]) -> dict[str, Any]:
    out = dict(record)
    for key in keys:
        out[key] = max(0, _int_or(record.get(key), 0))
    return out


def isEmployee(value: Any) -> bool:
    return _is_record(value) and isinstance(value.get("id"), str) and isinstance(value.get("name"), str)


def normalizeEmployee(value: Any) -> dict[str, Any]:
    assert _is_record(value)
    out = dict(value)
    out["id"] = _str(value.get("id"))
    out["name"] = _str(value.get("name"), "Сотрудник")
    out["specialty"] = _str(value.get("specialty"), "unskilled")
    out["status"] = _str(value.get("status"), "active")
    out["skill"] = max(0, min(100, _int_or(value.get("skill"), 50)))
    out["loyalty"] = max(0, min(100, _int_or(value.get("loyalty"), 50)))
    out["morale"] = max(0, min(100, _int_or(value.get("morale"), 50)))
    out["upkeep"] = max(0, _number(value.get("upkeep"), 0))
    out["hireWeek"] = max(1, _int_or(value.get("hireWeek"), 1))
    contract_end = value.get("contractEndWeek")
    out["contractEndWeek"] = _int_or(contract_end, 0) if contract_end is not None else None
    out["assignedVenue"] = _str(value.get("assignedVenue"), "unassigned")
    out["assignedVenueLabel"] = _str(value.get("assignedVenueLabel"), "Без поста")
    out["assignedTask"] = value.get("assignedTask") if isinstance(value.get("assignedTask"), str) else None
    return out


def isEmployeeCandidate(value: Any) -> bool:
    return _is_record(value) and isinstance(value.get("id"), str)


def normalizeCandidate(value: Any) -> dict[str, Any]:
    assert _is_record(value)
    out = normalizeEmployee(value)
    out["specialty"] = _str(value.get("specialty"), "unskilled")
    return out


def normalizeCharacter(character: Any, week: int) -> dict[str, Any]:
    if not _is_record(character):
        return {}
    out = dict(character)
    out["id"] = _str(character.get("id"))
    out["name"] = _str(character.get("name"), "Безымянный")
    out["regionId"] = _str(character.get("regionId"), "north_america")
    out["acquiredWeek"] = max(1, _int_or(character.get("acquiredWeek"), week))
    out["exactHealth"] = max(0, min(100, _number(character.get("exactHealth"), 100)))
    out["exactExhaustion"] = max(0, min(100, _number(character.get("exactExhaustion"), 0)))
    out["assignedVenue"] = _str(character.get("assignedVenue"), "unassigned")
    return out


def normalizeDependent(dependent: Any) -> dict[str, Any] | None:
    if not _is_record(dependent) or not _str(dependent.get("id")):
        return None
    out = _with_nonneg_int(dict(dependent), ["age"])
    out["id"] = _str(dependent.get("id"))
    out["name"] = _str(dependent.get("name"), "Безымянный")
    out["motherId"] = _str(dependent.get("motherId"))
    return out


def _clean(value: T | None) -> T | None:
    return value


def normalizeCaravan(caravan: Any) -> dict[str, Any]:
    if not _is_record(caravan):
        return {}
    out = dict(caravan)
    out["id"] = _str(caravan.get("id"))
    out["name"] = _str(caravan.get("name"), "Караван")
    out["status"] = _str(caravan.get("status"), "traveling")
    out["weeksTotal"] = max(0, _int_or(caravan.get("weeksTotal"), 3))
    out["weeksRemaining"] = max(0, _int_or(caravan.get("weeksRemaining"), 3))
    out["investment"] = max(0, _number(caravan.get("investment"), 0))
    return out


def normalizeCaptureOperation(op: Any) -> dict[str, Any]:
    assert _is_record(op)
    out = _with_finite_numbers(dict(op), ["captureChance", "investment"])
    out["id"] = _str(op.get("id"))
    out["codename"] = _str(op.get("codename"), "Операция")
    out["status"] = _str(op.get("status"), "outbound")
    out["weeksRemaining"] = max(0, _int_or(op.get("weeksRemaining"), 1))
    return out


def normalizeHospital(hospital: Any, roster: list[dict[str, Any]]) -> dict[str, Any]:
    roster_ids = {character["id"] for character in roster}
    base: dict[str, Any] = {"patients": []}
    if _is_record(hospital):
        patients = [
            patient
            for patient in (hospital.get("patients") if isinstance(hospital.get("patients"), list) else [])
            if _is_record(patient) and patient.get("characterId") in roster_ids
        ]
        base = {**hospital, "patients": patients}
    return base


def normalizeLoan(loan: Any) -> dict[str, Any] | None:
    if not _is_record(loan):
        return None
    out = _with_finite_numbers(dict(loan), ["principal", "interestRate", "weeklyPayment"])
    if out.get("principal", 0) <= 0:
        return None
    out["weeksRemaining"] = max(1, _int_or(loan.get("weeksRemaining"), 1))
    return out


def normalizeWeeklyReport(report: Any) -> dict[str, Any] | None:
    if not _is_record(report) or "week" not in report:
        return None
    out = _with_finite_numbers(dict(report), ["revenue", "expenses", "netIncome", "treasuryAfter"])
    out["week"] = max(1, _int_or(report.get("week"), 1))
    return out


def normalizeWeeklyReports(reports: Any, last: Any) -> list[dict[str, Any]]:
    normalized = _filter_map(reports, _is_record, normalizeWeeklyReport)
    if not normalized:
        last_report = normalizeWeeklyReport(last)
        return [last_report] if last_report else []
    return normalized


def normalizeMetaProgress(meta: Any) -> dict[str, Any]:
    if not _is_record(meta):
        return {}
    return _with_nonneg_int(dict(meta), ["prestige"])


def normalizeBankruptcyCase(case: Any) -> dict[str, Any] | None:
    if not _is_record(case):
        return None
    out = _with_finite_numbers(dict(case), ["debtTotal", "weeklyPayment"])
    out["phase"] = _str(case.get("phase"), "none")
    return out


def normalizeEventHistory(history: Any) -> list[dict[str, Any]]:
    return _filter_map(history, _is_record, lambda event: dict(event))


def normalizeEventCooldowns(cooldowns: Any) -> dict[str, int]:
    if not _is_record(cooldowns):
        return {}
    return {key: max(0, _int_or(value, 0)) for key, value in cooldowns.items() if isinstance(key, str)}


def normalizeDeferredEventEffects(effects: Any) -> dict[str, Any]:
    if not _is_record(effects):
        return {}
    return {key: value for key, value in effects.items() if isinstance(key, str)}


def normalizeRestZone(zone: Any, roster: list[dict[str, Any]]) -> dict[str, Any]:
    base: dict[str, Any] = {"seats": 0, "placements": []}
    if _is_record(zone):
        base.update({k: v for k, v in zone.items() if k != "placements"})
        roster_ids = {character["id"] for character in roster}
        base["placements"] = [
            placement
            for placement in (zone.get("placements") if isinstance(zone.get("placements"), list) else [])
            if _is_record(placement) and placement.get("characterId") in roster_ids
        ]
    return base


def normalizeSlaveBuyerContract(contract: Any) -> dict[str, Any] | None:
    if not _is_record(contract) or _str(contract.get("id")) == "":
        return None
    out = _with_finite_numbers(dict(contract), ["pricePerHead"])
    out["quantityWanted"] = max(1, _int_or(contract.get("quantityWanted"), 1))
    out["quantityDelivered"] = max(0, _int_or(contract.get("quantityDelivered"), 0))
    out["weeksRemaining"] = max(0, _int_or(contract.get("weeksRemaining"), 1))
    out["status"] = _str(contract.get("status"), "active")
    return out


def normalizeBuyerStandings(standings: Any) -> dict[str, float]:
    if not _is_record(standings):
        return {}
    return {key: _number(value, 0) for key, value in standings.items() if isinstance(key, str)}


def normalizeTradeSupplyContract(contract: Any) -> dict[str, Any] | None:
    if not _is_record(contract) or _str(contract.get("id")) == "":
        return None
    out = _with_finite_numbers(dict(contract), ["pricePerHead", "weeklyQuantity"])
    out["weeksRemaining"] = max(0, _int_or(contract.get("weeksRemaining"), 1))
    out["status"] = _str(contract.get("status"), "active")
    return out


def normalizeAuctionHouseState(auction: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"currentAuction": None, "history": []}
    if _is_record(auction):
        base.update({k: v for k, v in auction.items() if k in base})
    return base


def normalizeDemandMap(demand: Any) -> dict[str, float]:
    """0.6.5: регионы с битым или чужим id отбрасываются, NaN/Infinity не
    попадают в расчёты цен."""
    if not _is_record(demand):
        return {}
    out: dict[str, float] = {}
    for key, value in demand.items():
        if not isinstance(key, str) or not key:
            continue
        number = _number(value, 0)
        out[key] = number
    return out


def normalizeStandingMap(standing: Any) -> dict[str, float]:
    return normalizeDemandMap(standing)


def normalizeMarketRequest(request: Any) -> dict[str, Any] | None:
    if not _is_record(request):
        return None
    out = _with_finite_numbers(dict(request), ["quantity", "pricePerHead"])
    if out.get("quantity", 0) <= 0:
        return None
    return out


def normalizeRaceState(race: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"history": [], "trackCondition": "dry"}
    if _is_record(race):
        base.update({k: v for k, v in race.items() if k in base})
    return base


def normalizeDecreeState(decrees: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"active": [], "history": []}
    if _is_record(decrees):
        base.update({k: v for k, v in decrees.items() if k in base})
    return base


def displayCampaignName(name: Any) -> str:
    """Saves from before the Emporium rename carry the retired product name."""
    text = _str(name)
    return text if text else "Новая кампания"


def normalizeCampaignScriptWrapper(raw: Any, week: int) -> dict[str, Any]:
    normalized = normalizeCampaignScript(raw, week)
    return {"actId": normalized.actId, "enteredWeek": normalized.enteredWeek}


def migrateCampaignState(raw: Any) -> dict[str, Any]:
    """Восстанавливает состояние кампании из произвольного JSON."""
    if not _is_record(raw):
        raise ValueError("Данные сохранения не являются объектом кампании.")
    parsed = raw
    saved_week = max(1, _int_or(parsed.get("week"), 1))
    defaults: dict[str, Any] = {}

    raw_employees = parsed.get("employees") if isinstance(parsed.get("employees"), list) else []
    employees = _filter_map(raw_employees, isEmployee, normalizeEmployee)
    raw_candidates = parsed.get("employeeCandidates") if isinstance(parsed.get("employeeCandidates"), list) else []
    candidates = _filter_map(raw_candidates, isEmployeeCandidate, normalizeCandidate)

    saved_buildings = parsed.get("auxiliaryBuildings") if isinstance(parsed.get("auxiliaryBuildings"), list) else []
    buildings = []
    for default_building in [{"id": b.id, "level": b.level, "assignedEmployeeIds": b.assigned_employee_ids, "upgradeWeeksRemaining": b.upgrade_weeks_remaining, "upgradeTargetLevel": b.upgrade_target_level} for b in create_initial_buildings()]:
        definition = get_building_definition(default_building["id"])  # type: ignore[arg-type]
        stored = next(
            (item for item in saved_buildings
             if _is_record(item) and item.get("id") == default_building["id"]),
            None,
        )
        if not stored:
            buildings.append(default_building)
            continue
        raw_assigned = (
            stored.get("assignedEmployeeIds") if isinstance(stored.get("assignedEmployeeIds"), list)
            else [stored["assignedEmployeeId"]] if isinstance(stored.get("assignedEmployeeId"), str)
            else []
        )
        employee_ids = {employee["id"] for employee in employees}
        assigned_employee_ids = [
            id_ for id_ in raw_assigned
            if isinstance(id_, str) and id_ in employee_ids
        ][: total_post_count(definition)]
        stored_weeks_remaining = max(0, _int_or(stored.get("upgradeWeeksRemaining"), 0))
        stored_target_level = max(0, _int_or(stored.get("upgradeTargetLevel"), 0))
        merged = dict(default_building)
        merged["level"] = max(0, min(definition.max_level, _int_or(stored.get("level"), 0)))
        merged["assignedEmployeeIds"] = assigned_employee_ids  # type: ignore[assignment]
        if stored_weeks_remaining > 0:
            merged["upgradeWeeksRemaining"] = stored_weeks_remaining
        if stored_target_level > 0:
            merged["upgradeTargetLevel"] = min(definition.max_level, stored_target_level)
        buildings.append(merged)

    stored_contracts = (
        parsed.get("contracts") if isinstance(parsed.get("contracts"), list)
        else []
    )
    contracts = [
        {**contract, "assignedOperativeIds": contract.get("assignedOperativeIds") or []}
        for contract in stored_contracts
        if _is_record(contract)
    ]

    roster = [
        normalizeCharacter(character, 1)
        for character in (parsed.get("roster") if isinstance(parsed.get("roster"), list) else [])
        if _is_record(character)
    ]
    # Saves written before headcount was purchasable have no slot field, so they
    # start on the free positions. The headcount floor keeps a roster that
    # outgrew its slots loadable instead of over cap.
    hiring_slots = max(_MIN_HIRING_SLOTS, _int_or(parsed.get("hiringSlots"), _MIN_HIRING_SLOTS), len(employees))

    market_pool = [
        normalized
        for normalized in (
            normalizeCharacter(candidate, saved_week)
            for candidate in (parsed.get("marketPool") if isinstance(parsed.get("marketPool"), list) else [])
            if _is_record(candidate)
        )
        if normalized
    ]
    # Market candidates have not been bought yet, so they carry no purchase week
    # until the player acquires them.
    for candidate in market_pool:
        candidate.pop("acquiredWeek", None)

    hospital = normalizeHospital(parsed.get("hospital"), roster)
    rest_zone = normalizeRestZone(parsed.get("restZone"), roster)

    return {
        **defaults,
        **{k: v for k, v in parsed.items() if k != "version"},
        "version": CURRENT_SAVE_VERSION,
        "campaignName": displayCampaignName(parsed.get("campaignName")),
        "week": saved_week,
        "funds": _number(parsed.get("funds"), 0),
        "reputation": _number(parsed.get("reputation"), 0),
        "isBankrupt": bool(parsed.get("isBankrupt")),
        "isReceivership": bool(parsed.get("isReceivership")),
        "bankruptcyCase": normalizeBankruptcyCase(parsed.get("bankruptcyCase")),
        "roster": roster,
        "marketPool": market_pool,
        "reservedMarketCharacterIds": _str_list(parsed.get("reservedMarketCharacterIds")),
        "dependents": _filter_map(parsed.get("dependents"), _is_record, normalizeDependent),
        "caravans": _filter_map(parsed.get("caravans"), _is_record, normalizeCaravan),
        "captureOperations": _filter_map(
            parsed.get("captureOperations"),
            lambda op: _is_record(op) and isinstance(op.get("id"), str),
            normalizeCaptureOperation,
        ),
        "hospital": hospital,
        "activeLoan": _clean(normalizeLoan(parsed.get("activeLoan"))),
        "lastWeeklyReport": normalizeWeeklyReport(parsed.get("lastWeeklyReport")),
        "metaProgress": normalizeMetaProgress(parsed.get("metaProgress")),
        "weeklyReports": normalizeWeeklyReports(parsed.get("weeklyReports"), parsed.get("lastWeeklyReport")),
        "employees": employees,
        "employeeCandidates": candidates if candidates else [],
        "hiringSlots": hiring_slots,
        "auxiliaryBuildings": buildings,
        "seenExpansionEventIds": _str_list(parsed.get("seenExpansionEventIds")),
        "pendingExpansionEvents": parsed.get("pendingExpansionEvents") if isinstance(parsed.get("pendingExpansionEvents"), list) else [],
        "eventHistory": normalizeEventHistory(parsed.get("eventHistory")),
        "eventCooldowns": normalizeEventCooldowns(parsed.get("eventCooldowns")),
        "deferredEventEffects": normalizeDeferredEventEffects(parsed.get("deferredEventEffects")),
        "beautySalon": {
            **(parsed.get("beautySalon") if _is_record(parsed.get("beautySalon")) else {}),
            "scheduledTreatments": (
                parsed["beautySalon"]["scheduledTreatments"]
                if _is_record(parsed.get("beautySalon"))
                and isinstance(parsed["beautySalon"].get("scheduledTreatments"), list)
                else []
            ),
        },
        "exhaustionUpgrades": parsed.get("exhaustionUpgrades") if _is_record(parsed.get("exhaustionUpgrades")) else {},
        "pleasureHouseUpgrades": parsed.get("pleasureHouseUpgrades") if _is_record(parsed.get("pleasureHouseUpgrades")) else {},
        "stripClubUpgrades": parsed.get("stripClubUpgrades") if _is_record(parsed.get("stripClubUpgrades")) else {},
        "restZone": rest_zone,
        "contracts": contracts,
        "slaveContracts": _filter_map(
            parsed.get("slaveContracts"), _is_record, normalizeSlaveBuyerContract
        ),
        "buyerStandings": normalizeBuyerStandings(parsed.get("buyerStandings")),
        "tradeSupplyContracts": _filter_map(
            parsed.get("tradeSupplyContracts"), _is_record, normalizeTradeSupplyContract
        ),
        "captiveLots": parsed.get("captiveLots") if isinstance(parsed.get("captiveLots"), list) else [],
        "reservedCaptiveLotIds": _str_list(parsed.get("reservedCaptiveLotIds")),
        "auctionHouse": normalizeAuctionHouseState(parsed.get("auctionHouse")),
        # 0.6.5 «Рынок и спрос»: регионы с битым или чужим id отбрасываются,
        # NaN/Infinity в спросе и влиянии не попадают в расчёты цен.
        "marketDemand": normalizeDemandMap(parsed.get("marketDemand")),
        "regionalStanding": normalizeStandingMap(parsed.get("regionalStanding")),
        "venueRequests": parsed.get("venueRequests") if _is_record(parsed.get("venueRequests")) else {},
        "marketImprovements": parsed.get("marketImprovements") if _is_record(parsed.get("marketImprovements")) else {},
        "marketRequest": normalizeMarketRequest(parsed.get("marketRequest")),
        "campaignScript": normalizeCampaignScriptWrapper(parsed.get("campaignScript"), saved_week),
        "race": normalizeRaceState(parsed.get("race")),
        "decrees": normalizeDecreeState(parsed.get("decrees")),
        "log": _str_list(parsed.get("log")),
    }


def readCampaignFromStorageText(text: str | None) -> dict[str, Any] | None:
    """Parses and migrates a raw save body; ``None`` when it cannot be read."""
    if not text:
        return None
    import json

    try:
        return migrateCampaignState(json.loads(text))
    except (ValueError, json.JSONDecodeError):
        return None
