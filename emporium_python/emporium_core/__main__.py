"""Deterministic console runner for the headless Emporium core.

This is a small demo driver (the port has no UI/campaign loop yet): it seeds the
LCG, then plays a handful of weeks by exercising the ported engines — market
pool refresh, slave-buyer contracts, market-improvement offers, weekly finance,
meta-progress achievements and the campaign-goal check.

Run with:  python -m emporium_core
"""

from __future__ import annotations

import sys
from typing import cast

from emporium_core.currency import format_money
from emporium_core.engines import buildings as bld
from emporium_core.engines import market_improvements as mi
from emporium_core.engines import meta_progress as mp
from emporium_core.engines import rest_zone as rz
from emporium_core.engines import slave_contracts as sc
from emporium_core.engines.game import refreshMarketPool
from emporium_core.game_types import WeeklyFinanceReport
from emporium_core.rng import create_seeded_random

WEEKS = 6
SEED = 20261128


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    rng = create_seeded_random(SEED).random

    meta = mp.create_initial_meta_progress()
    buildings = bld.create_initial_buildings()
    rest = rz.create_rest_zone_state()
    treasury = 120_000.0
    reputation = 50.0
    pool = refreshMarketPool([], random=rng)

    print("=== Emporium (Python core) ===")
    print(f"seed={SEED}  buildings={len(buildings)}  rest_seats={rest.seats}  market_pool={len(pool)}")
    print(f"start treasury={format_money(treasury)}  reputation={reputation:.0f}\n")

    for week in range(1, WEEKS + 1):
        contract = sc.generateSlaveContract("market", week=week, random=rng)
        offer = mi.generateMarketImprovementRequest(
            mi.MarketImprovementContext(week=week, funds=treasury, marketImprovements={}, lastWeeklyReport=None)
        )

        revenue = round(contract.pricePerHead * contract.quantityWanted * 0.4)
        expenses = round(contract.pricePerHead * 0.1 + 500)
        net = revenue - expenses
        treasury += net
        reputation = min(100.0, reputation + 1)

        report = WeeklyFinanceReport(
            week=week,
            revenue={"contracts": float(revenue)},
            expenses={"wages": float(expenses)},
            netIncome=float(net),
            treasuryAfter=treasury,
        )
        meta = mp.apply_weekly_stats(
            meta, report,
            mp.WeeklyStatsDelta(caravansDispatched=1, caravansCompleted=1, slavesAcquired=contract.quantityWanted),
        )
        snapshot = mp.build_snapshot(mp.CampaignBuildInput(
            week=week, funds=treasury, reputation=reputation, isBankrupt=treasury < 0,
            roster=[], employees=[], auxiliaryBuildings=cast(list[object], buildings), dependents=[],
        ))
        _, newly = mp.evaluate_achievements(meta, snapshot)

        print(f"week {week}:")
        print(f"  contract  : {contract.title} ({contract.quantityWanted} чел. @ {format_money(contract.pricePerHead)})")  # noqa: E501
        print(f"  finance   : +{format_money(revenue)} / -{format_money(expenses)}  net {format_money(net)}")
        if offer is not None:
            print(f"  market    : {offer.description} [{offer.priority}]")
        if newly:
            print(f"  achievements: {', '.join(newly)}")
        print()

    goal = mp.check_campaign_goal(snapshot, meta)
    print("=== summary ===")
    print(f"treasury={format_money(treasury)}  reputation={reputation:.0f}  goal={goal}")


if __name__ == "__main__":
    main()