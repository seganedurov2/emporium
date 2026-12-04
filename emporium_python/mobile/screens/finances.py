"""Finances: balance, hiring capacity, staff bill and the last weeks."""
from __future__ import annotations

from kivy.metrics import dp

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Divider,
    Panel,
    Pill,
    ScreenBase,
    caption,
    micro,
    money_label,
    row_line,
    stat_pair,
)


class FinancesScreen(ScreenBase):
    route = "finances"

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        if campaign is None:
            self.header("Касса")
            self.empty("Нет кампании", "Финансы появятся после старта кампании.")
            return

        report = campaign.last_report()
        self.header("Касса", campaign.name, Pill(f"НЕДЕЛЯ {campaign.week}"))

        balance = Panel(bg=theme.PANEL, pad=dp(16), spacing=dp(6))
        balance.add_widget(micro("Свободные средства"))
        balance.add_widget(money_label(theme.money(campaign.funds)))
        balance.add_widget(Divider())
        balance.add_widget(
            stat_pair(
                "Доход прошлой недели",
                theme.money(svc.revenue_total(report)),
                "Расход прошлой недели",
                theme.money(svc.expense_total(report)),
            )
        )
        self.add(balance)

        staff = Panel(spacing=dp(6))
        staff.add_widget(micro("Найм и персонал"))
        staff.add_widget(
            stat_pair(
                "Мест найма",
                str(campaign.hiring_slots),
                "Занято",
                f"{len(campaign.employees)} из {campaign.hiring_slots}",
            )
        )
        staff.add_widget(Divider())
        staff.add_widget(caption(f"Фонд зарплат: {theme.money(svc.weekly_wage_bill(campaign))} в неделю", theme.MUTED))
        staff.add_widget(caption(f"Кандидатов в очереди: {len(campaign.employee_candidates)}", theme.DIM))
        cost = self.service.hiring_slot_cost()
        staff.add_widget(
            ActionButton(
                f"Докупить место найма ({theme.money(cost)})",
                self._buy_slot,
                kind="ghost",
                height=dp(44),
                enabled=campaign.funds >= cost,
                font_size=theme.SIZE_SMALL,
            )
        )
        self.add(staff)

        if campaign.employees:
            people = Panel(spacing=dp(4))
            people.add_widget(micro("Сотрудники"))
            for employee in campaign.employees[:6]:
                people.add_widget(
                    row_line(
                        svc.employee_name(employee),
                        f"{theme.money(svc.employee_wage(employee))}/нед",
                        theme.MUTED,
                    )
                )
            if len(campaign.employees) > 6:
                people.add_widget(caption(f"И ещё {len(campaign.employees) - 6}", theme.DIM))
            self.add(people)

        history = Panel(spacing=dp(2))
        history.add_widget(micro("Последние недели"))
        reports = campaign.reports[-6:]
        if not reports:
            history.add_widget(caption("Отчётов пока нет", theme.DIM))
        else:
            for item in reversed(reports):
                history.add_widget(
                    row_line(
                        f"Неделя {item.week}",
                        theme.signed_money(item.net),
                        theme.MUTED,
                        value_color=theme.delta_color(item.net),
                    )
                )
        self.add(history)

        self.add(
            ActionButton("Полный отчёт недели", lambda: self.app.go("report"), kind="ghost", height=dp(46))
        )

    def _buy_slot(self):
        ok, message = self.service.buy_hiring_slot()
        self.app.toast(message)
        if ok:
            self.refresh()
