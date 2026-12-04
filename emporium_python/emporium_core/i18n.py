"""Minimal headless i18n — port of the subset of ``src/i18n.ts`` the engines use.

Only the keys referenced by the deterministic engines are provided; unknown keys
fall back to the key itself so logic never crashes on a missing string.
"""

from __future__ import annotations

_STRINGS: dict[str, str] = {
    "event.insufficient.funds": "Недостаточно средств: {amount}",
    "event.insufficient.reputation": "Недостаточно репутации: {amount}",
    "event.summary.morale": "Мораль {delta}{specialtyLabel}",
    "event.summary.experience": "Опыт {delta}{specialtyLabel}",
    "event.summary.deferred": "Отложенный эффект: {count}",
    "event.summary.risk": "Риск: {riskHint}",
    "event.deferred.default": "Отложенный эффект",
    "event.log.deferred": "Отложенный эффект: {label}",
}


def t(key: str, params: dict[str, object] | None = None) -> str:
    template = _STRINGS.get(key, key)
    if not params:
        return template
    try:
        return template.format(**params)
    except (KeyError, IndexError):
        return template