# -*- coding: utf-8 -*-
"""One-off balance patch: scale fee + venue income double-write."""
from pathlib import Path

PATH = Path(r"E:\emporium\emporium_python\emporium_core\desktop\service.py")
text = PATH.read_text(encoding="utf-8")

OLD_SCALE = '''        # anti-snowball: each worker above 6 costs 14 % of that worker's income
        crew = max(0, len(campaign.roster) - 6)
        report.scale_fee = 0.14 * crew * report.revenue.get("venues", 0.0) / max(1, len(campaign.roster))
        if report.scale_fee:
            report.expenses["scale"] = report.scale_fee
        report.revenue["venues"] = sum(report.revenue.get(f"venues.{k}", 0.0) for k in VENUES)'''

NEW_SCALE = '''        # anti-snowball: above 6 workers each extra head adds 9 % of income to
        # logistics — 30 workers still earn more, just not 5x more.
        crew = max(0, len(campaign.roster) - 6)
        venue_total = report.revenue.get("venues", 0.0)
        report.scale_fee = 0.009 * crew * venue_total
        if report.scale_fee:
            report.expenses["scale"] = report.scale_fee
        report.revenue["venues"] = venue_total'''

OLD_VENUE = '''                venue_income += (520 + skill * 10 + loyalty * 5) * health
            report.revenue[f"venues.{venue}"] = venue_income
            # crowded venues spread the same clients thinner
            fill = len(members) / max(1, campaign.capacity(venue))
            venue_income *= 1.0 - 0.45 * fill
            report.revenue[f"venues.{venue}"] = venue_income'''

NEW_VENUE = '''                venue_income += (520 + skill * 10 + loyalty * 5) * health
            # crowded venues spread the same clients thinner
            fill = len(members) / max(1, campaign.capacity(venue))
            venue_income *= 1.0 - 0.45 * fill
            report.revenue[f"venues.{venue}"] = venue_income'''

for old, new in ((OLD_SCALE, NEW_SCALE), (OLD_VENUE, NEW_VENUE)):
    if old not in text:
        raise SystemExit(f"pattern not found:\n{old[:120]}")
    text = text.replace(old, new)

PATH.write_text(text, encoding="utf-8")
print("patched", PATH)
