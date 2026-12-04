# -*- coding: utf-8 -*-
"""Headless campaign simulation for balance / difficulty testing.

Drives `CampaignService` exactly like the UI does (no Tk), so the numbers are the
real ones: weekly tick, hiring, market decay, saves.

Usage:
    py -3.15 tools/simulate.py                    # all difficulties, 60 weeks each
    py -3.15 tools/simulate.py --weeks 120 --seeds 5
    py -3.15 tools/simulate.py --difficulty hard --json out.json
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from emporium_core.desktop.service import DIFFICULTIES, VENUES, CampaignService  # noqa: E402


@dataclass
class Strategy:
    """What the simulated player does each week."""

    max_hire_per_week: int = 3
    target_roster: int = 24
    hire_employees: bool = False
    upgrade_slots: bool = False


@dataclass
class WeekRow:
    week: int
    funds: float
    income: float
    wages: float
    upkeep: float
    roster: int
    pool: int
    reputation: float


@dataclass
class RunResult:
    difficulty: str
    seed: int
    strategy: str
    weeks: int
    bankrupt_week: int | None = None
    final_funds: float = 0.0
    peak_funds: float = 0.0
    total_income: float = 0.0
    total_expenses: float = 0.0
    hires: int = 0
    refused_hires: int = 0
    rows: list[WeekRow] = field(default_factory=list)

    def summary(self) -> dict:
        net = [r.income - r.wages - r.upkeep for r in self.rows]
        first = self.rows[0].income if self.rows else 0
        last = self.rows[-1].income if self.rows else 0
        return {
            "difficulty": self.difficulty,
            "seed": self.seed,
            "strategy": self.strategy,
            "weeks": self.rows[-1].week if self.rows else 0,
            "bankrupt_week": self.bankrupt_week,
            "final_funds": round(self.funds),
            "peak_funds": round(self.peak_funds),
            "total_income": round(self.total_income),
            "total_expenses": round(self.total_expenses),
            "hires": self.hires,
            "refused_hires": self.refused_hires,
            "final_roster": self.rows[-1].roster if self.rows else 0,
            "net_mean": round(statistics.fmean(net), 1) if net else 0,
            "net_min": round(min(net)) if net else 0,
            "net_max": round(max(net)) if net else 0,
            "income_first": round(first),
            "income_last": round(last),
            "income_growth": round(last / first, 2) if first else 0,
            "payback_weeks": self.payback_weeks(),
        }

    def payback_weeks(self) -> int | None:
        """Weeks after the first hire until the treasury permanently recovers its level."""
        if not self.rows or not self.hires:
            return None
        first_hire = next((i for i, row in enumerate(self.rows) if row.roster > 0), None)
        if first_hire is None or first_hire == 0:
            return None
        start_funds = self.rows[first_hire - 1].funds
        for row in self.rows[first_hire:]:
            if row.funds >= start_funds:
                return row.week - self.rows[first_hire - 1].week
        return None

    @property
    def funds(self) -> float:
        return self.rows[-1].funds if self.rows else 0.0


def play(difficulty: str, seed: int, weeks: int, strategy: Strategy) -> RunResult:
    service = CampaignService()
    service.rng.seed(seed)
    campaign = service.new_game(f"sim-{difficulty}-{seed}", difficulty)
    result = RunResult(
        difficulty=difficulty,
        seed=seed,
        strategy=strategy_name(strategy),
        weeks=weeks,
        peak_funds=campaign.funds,
        final_funds=campaign.funds,
    )

    for week in range(weeks):
        # -- player decisions (at the start of a week) -------------------------
        hires_now = 0
        while hires_now < strategy.max_hire_per_week and len(campaign.roster) < strategy.target_roster:
            venue = min(VENUES, key=lambda v: (-campaign.free_slots(v), v))
            if campaign.free_slots(venue) <= 0:
                break
            pool = campaign.market_pool
            if not pool:
                break
            # hire when the salary is affordable and the new worker can still pay for itself
            affordable = [c for c in pool if c.price * 0.2 <= campaign.funds * 0.6]
            if not affordable:
                break
            candidate = max(affordable, key=lambda c: c.skill * 2 + c.loyalty - c.price / 1000)
            ok, _ = service.hire(candidate.id, venue)
            if not ok:
                result.refused_hires += 1
                break
            hires_now += 1
            result.hires += 1

        if strategy.upgrade_slots and campaign.funds > 150_000:
            ok, _ = service.buy_hiring_slot()

        if strategy.hire_employees:
            # one staffer per 10 workers, only while it is clearly affordable
            wanted = max(1, len(campaign.roster) // 10)
            while (
                len(campaign.employees) < wanted
                and campaign.employee_candidates
                and campaign.funds > 120_000
            ):
                ok, _ = service.hire_employee(0)
                if not ok:
                    break

        # -- weekly tick ------------------------------------------------------
        report = service.next_week()
        result.rows.append(
            WeekRow(
                week=report.week,
                funds=campaign.funds,
                income=sum(report.revenue.values()),
                wages=report.expenses.get("wages", 0),
                upkeep=report.expenses.get("upkeep", 0),
                roster=len(campaign.roster),
                pool=len(campaign.market_pool),
                reputation=campaign.reputation,
            )
        )
        result.total_income += sum(report.revenue.values())
        result.total_expenses += sum(report.expenses.values())
        result.peak_funds = max(result.peak_funds, campaign.funds)
        if campaign.funds <= 0 and result.bankrupt_week is None:
            result.bankrupt_week = report.week
            break


    result.final_funds = campaign.funds
    return result


def strategy_name(strategy: Strategy) -> str:
    tags = [f"hire{strategy.max_hire_per_week}", f"rost{strategy.target_roster}"]
    if strategy.hire_employees:
        tags.append("staff")
    if strategy.upgrade_slots:
        tags.append("slots")
    return "+".join(tags)


STRATEGIES = {
    "passive": Strategy(max_hire_per_week=0, target_roster=0),
    "slow": Strategy(max_hire_per_week=1, target_roster=6),
    "balanced": Strategy(max_hire_per_week=2, target_roster=16),
    "aggressive": Strategy(max_hire_per_week=4, target_roster=32, hire_employees=True, upgrade_slots=True),
}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Emporium campaign simulation")
    parser.add_argument("--weeks", type=int, default=60)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--difficulty", choices=[*DIFFICULTIES, "all"], default="all")
    parser.add_argument("--strategy", choices=[*STRATEGIES, "all"], default="all")
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv[1:])

    difficulties = list(DIFFICULTIES) if args.difficulty == "all" else [args.difficulty]
    strategies = list(STRATEGIES) if args.strategy == "all" else [args.strategy]

    results: list[RunResult] = []
    for difficulty in difficulties:
        for strat_name in strategies:
            for seed in range(1, args.seeds + 1):
                results.append(play(difficulty, seed, args.weeks, STRATEGIES[strat_name]))

    print(f"{'difficulty':<9} {'strategy':<26} {'wks':>4} {'final':>10} {'peak':>10} "
          f"{'net/wk':>8} {'bankrupt':>8} {'roster':>6} {'payback':>7} {'inc x':>6}")
    print("-" * 108)
    summaries = []
    for result in results:
        data = result.summary()
        summaries.append(data)
        bankrupt = data["bankrupt_week"] or "—"
        payback = data["payback_weeks"] or "—"
        print(
            f"{data['difficulty']:<9} {data['strategy']:<26} {data['weeks']:>4} "
            f"{data['final_funds']:>10,} {data['peak_funds']:>10,} {data['net_mean']:>8} "
            f"{str(bankrupt):>8} {data['final_roster']:>6} {str(payback):>7} {data['income_growth']:>6}"
        )

    # per-difficulty aggregate
    print()
    print(f"{'difficulty':<9} {'runs':>5} {'avg final':>12} {'runs ended >weeks':>18} {'avg net/wk':>11}")
    for difficulty in difficulties:
        group = [r for r in results if r.difficulty == difficulty]
        finals = [r.final_funds for r in group]
        nets = [
            statistics.fmean([w.income - w.wages - w.upkeep for w in r.rows]) if r.rows else 0
            for r in group
        ]
        survived = sum(1 for r in group if r.bankrupt_week is None)
        print(
            f"{difficulty:<9} {len(group):>5} {statistics.fmean(finals):>12,.0f} "
            f"{survived:>18} {statistics.fmean(nets):>11,.0f}"
        )

    if args.verbose:
        for result in results:
            for row in result.rows:
                print(
                    f"  {result.difficulty}/{result.strategy}/{result.seed} w{row.week:<3} "
                    f"funds={row.funds:>10,.0f} inc={row.income:>9,.0f} wages={row.wages:>8,.0f} "
                    f"upkeep={row.upkeep:>7,.0f} roster={row.roster}"
                )

    if args.json:
        payload = {"weeks": args.weeks, "seeds": args.seeds, "runs": summaries}
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\njson -> {args.json}")

    broken: list[str] = []
    for difficulty in difficulties:
        group = [r for r in results if r.difficulty == difficulty]
        balanced = [r for r in group if r.strategy.startswith("hire2") or r.strategy.startswith("hire1")]
        passive = [r for r in group if r.strategy.startswith("hire0")]
        if not any(r.bankrupt_week is None for r in group):
            broken.append(f"{difficulty}: every run went bankrupt")
            continue
        # a passive player must not out-earn a hiring one
        if balanced and passive and statistics.fmean([r.final_funds for r in balanced]) <= statistics.fmean(
            [r.final_funds for r in passive]
        ):
            broken.append(f"{difficulty}: doing nothing beats hiring")
    if broken:
        print("\nFAIL:")
        for line in broken:
            print("  " + line)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
