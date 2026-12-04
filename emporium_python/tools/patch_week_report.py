"""One-off: store the weekly report as a dict in the next state.

`advance_campaign_week` returned the dataclass `WeeklyFinanceReport` under
`lastWeeklyReport` / `weeklyReports`. The save schema (and `migrateCampaignState`)
expects the camelCase dict, and the next tick reads it back, so a dataclass there
loses the report on reload.

Run:  py -3.15 tools/patch_week_report.py [--dry-run]
"""
from __future__ import annotations

import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "emporium_core" / "project" / "week.py"

PAIRS = [
    (
        '"lastWeeklyReport": weekly_report,',
        '"lastWeeklyReport": _asdict(weekly_report),',
    ),
    (
        '"weeklyReports": [*(game_state.get("weeklyReports") or []), weekly_report][-104:],',
        '"weeklyReports": [*(game_state.get("weeklyReports") or []), _asdict(weekly_report)][-104:],',
    ),
]


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    text = TARGET.read_text(encoding="utf-8")
    applied = 0
    for old, new in PAIRS:
        if old in text:
            text = text.replace(old, new)
            applied += 1
        else:
            print(f"  missing: {old[:40]}...")
    print(f"patterns applied: {applied}/{len(PAIRS)}")
    if not dry_run:
        TARGET.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
