"""Constants of the weekly cycle — port of ``src/campaignWeekConstants.ts``.

They used to live at the top of ``App.tsx``; the cycle itself moved to
``campaignWeek.ts``, so the labels and the off-duty recovery moved here too.
"""

from __future__ import annotations

from typing import Literal

OFF_DUTY_EXHAUSTION_RECOVERY = 8

#: Exhaustion level -> Russian label shown in the weekly log.
EXHAUSTION_LABELS: dict[str, str] = {
    "Rested": "Отдохнувший",
    "Tired": "Уставший",
    "Exhausted": "Истощён",
    "Burned Out": "Выгоревший",
}

#: Health level -> Russian label shown in the weekly log.
HEALTH_LABELS: dict[str, str] = {
    "Pristine": "Отличное",
    "Good": "Хорошее",
    "Fair": "Среднее",
    "Poor": "Плохое",
    "Critical": "Критическое",
}

ExhaustionLevelName = Literal["Rested", "Tired", "Exhausted", "Burned Out"]
HealthLevelName = Literal["Pristine", "Good", "Fair", "Poor", "Critical"]

#: Weekly log keeps at most this many lines (``log: [...newLogs, ...log].slice(0, 50)``).
LOG_LIMIT = 50
#: Finance history keeps at most this many weekly reports (``.slice(-104)``).
WEEKLY_REPORT_LIMIT = 104
#: Finished capture operations kept for the player to read the outcome (``.slice(-6)``).
CAPTURE_OPERATION_HISTORY = 6
#: Event history length (``.slice(-40)``).
EVENT_HISTORY_LIMIT = 40
#: Finished caravans stay visible for this many weeks after arrival.
CARAVAN_VISIBLE_WEEKS = 3
#: Chance an event fires at all this week.
WEEKLY_EVENT_CHANCE = 0.35
#: On an event week, chance it is an expansion event rather than a random one.
EXPANSION_EVENT_CHANCE = 0.65
#: Every fourth week the auction event is kept instead of the expansion roll.
AUCTION_EVENT_EVERY = 4
#: Chance a new VIP contract is offered.
CONTRACT_OFFER_CHANCE = 0.3
#: Active VIP contracts cap.
CONTRACT_ACTIVE_CAP = 5
#: Chance a new slave buyer approaches on the open market.
SLAVE_BUYER_OFFER_CHANCE = 0.5
#: Buyer type that places slave orders.
SLAVE_BUYER_TYPE = "Private Estate"
#: Beauty-salon supply discount by exhaustion-upgrade level.
SALON_SUPPLY_DISCOUNT = (1.0, 1.0, 0.75, 0.65)
