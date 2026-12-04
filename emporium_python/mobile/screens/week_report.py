"""Weekly report: revenue by venue, expenses, net result and the tick log."""
from __future__ import annotations

from kivy.metrics import dp

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Divider,
    Panel,
    ScreenBase,
    body,
    caption,
    micro,
    money_label,
    row_line,
)


class WeekReportScreen(ScreenBase):
    route = "report"

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        if campaign is None:
            self.header("Отчёт недели")
            self.empty(
                "Нет кампании",
                "Отчёт появится после первой завершённой недели.",
                "Новая кампания",
                lambda: self.app.go("new_game"),
            )
            return

        report = campaign.last_report()
        if report is None:
            self.header("Отчёт недели", campaign.name)
            self.empty(
                "Отчётов пока нет",
                "Завершите неделю — здесь появятся доходы, расходы и итог.",
                "Завершить неделю",
                self.app.advance_week,
            )
            return

        self.header(f"Отчёт: неделя {report.week}", campaign.name)

        revenue = Panel(spacing=dp(2))
        revenue.add_widget(micro("Доходы"))
        rows = svc.revenue_rows(report)
        if rows:
            for label, value in rows:
                revenue.add_widget(row_line(label, theme.money(value)))
        else:
            revenue.add_widget(caption("Доходов не было.", theme.DIM))
        revenue.add_widget(Divider())
        revenue.add_widget(
            row_line("Итого доход", theme.money(svc.revenue_total(report)), theme.TEXT, value_color=theme.GREEN)
        )
        self.add(revenue)

        shares = svc.venue_shares(report)
        if shares:
            share_panel = Panel(spacing=dp(2))
            share_panel.add_widget(micro("Доля заведений"))
            for name, percent in shares:
                share_panel.add_widget(row_line(name, f"{percent:.0f}%"))
            self.add(share_panel)

        expenses = Panel(spacing=dp(2))
        expenses.add_widget(micro("Расходы"))
        cost_rows = svc.expense_rows(report)
        if cost_rows:
            for label, value in cost_rows:
                expenses.add_widget(row_line(label, theme.money(value)))
        else:
            expenses.add_widget(caption("Расходов не было.", theme.DIM))
        expenses.add_widget(Divider())
        expenses.add_widget(
            row_line("Итого расходы", theme.money(svc.expense_total(report)), theme.TEXT, value_color=theme.RED)
        )
        self.add(expenses)

        result = Panel(bg=theme.PANEL, pad=dp(16), spacing=dp(4))
        result.add_widget(micro("Итог недели"))
        result.add_widget(
            money_label(theme.signed_money(report.net), color=theme.delta_color(report.net))
        )
        result.add_widget(Divider())
        result.add_widget(
            row_line("Казна после недели", theme.money(report.treasury_after), theme.MUTED)
        )
        self.add(result)

        if report.log:
            log_panel = Panel(spacing=dp(6))
            log_panel.add_widget(micro("Что произошло"))
            for line in report.log:
                log_panel.add_widget(body(line, theme.MUTED, theme.SIZE_SMALL))
            self.add(log_panel)

        actions = Panel(spacing=dp(8))
        actions.add_widget(
            ActionButton("Следующая неделя", self.app.advance_week, height=dp(48))
        )
        actions.add_widget(
            ActionButton("В командный центр", lambda: self.app.go("dashboard"), kind="ghost", height=dp(44))
        )
        self.add(actions)
