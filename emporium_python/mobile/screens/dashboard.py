"""Command centre: treasury, week action, venue load and the latest log."""
from __future__ import annotations

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Bar,
    Divider,
    Panel,
    Pill,
    RowButton,
    ScreenBase,
    body,
    caption,
    micro,
    money_label,
    stat_pair,
)


class DashboardScreen(ScreenBase):
    route = "dashboard"

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        if campaign is None:
            self.header("Штаб", "Кампания не создана")
            self.empty(
                "Нет активной кампании",
                "Создайте кампанию, чтобы начать первую неделю.",
                "Новая кампания",
                lambda: self.app.go("new_game"),
            )
            return

        self.header(
            campaign.name,
            f"Сложность: {svc.difficulty_label(campaign.difficulty).lower()}, репутация {int(campaign.reputation)}",
            Pill(f"НЕДЕЛЯ {campaign.week}"),
        )

        report = campaign.last_report()
        hero = Panel(bg=theme.PANEL, pad=dp(16), spacing=dp(6))
        hero.add_widget(micro("Текущая казна"))
        hero.add_widget(money_label(theme.money(campaign.funds)))

        if report is not None:
            flow = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(8))
            flow.add_widget(
                Pill(
                    theme.signed_money(report.net),
                    fg=theme.delta_color(report.net),
                    bg=theme.GREEN_SOFT if report.net >= 0 else theme.RED_SOFT,
                )
            )
            flow.add_widget(caption(f"за неделю {report.week}"))
            hero.add_widget(flow)

        hero.add_widget(Divider())
        hero.add_widget(
            stat_pair(
                "Доход недели",
                theme.money(svc.revenue_total(report)) if report else "—",
                "Расходы недели",
                theme.money(svc.expense_total(report)) if report else "—",
            )
        )
        self.add(hero)

        self.add(ActionButton("Следующая неделя", self.app.advance_week, height=dp(52)))
        self.add(caption("Неделя закрывает отчёт и пересчитывает казну.", theme.DIM))

        shortcuts = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(10))
        shortcuts.add_widget(ActionButton("Отчёт недели", lambda: self.app.go("report"), kind="ghost"))
        shortcuts.add_widget(ActionButton("Сохранения", lambda: self.app.go("saves"), kind="ghost"))
        self.add(shortcuts)

        venues = Panel(spacing=dp(4))
        venues.add_widget(micro("Загрузка заведений"))
        for key in svc.VENUE_ORDER:
            used = svc.venue_member_count(campaign, key)
            capacity = svc.venue_capacity(key)
            venues.add_widget(
                RowButton(
                    svc.venue_name(key),
                    right=f"{used} / {capacity}",
                    on_action=lambda: self.app.go("venues"),
                )
            )
            venues.add_widget(
                Bar(
                    used / capacity if capacity else 0,
                    color=theme.ACCENT if used else theme.HAIRLINE,
                    track=theme.BG_DEEP,
                )
            )
        self.add(venues)

        roster = Panel(spacing=dp(6))
        roster.add_widget(micro("Команда"))
        roster.add_widget(
            stat_pair(
                "В заведениях",
                str(len(campaign.roster)),
                "В кадровом пуле",
                str(len(campaign.market_pool)),
            )
        )
        roster.add_widget(Divider())
        roster.add_widget(
            caption(
                f"Сотрудников: {len(campaign.employees)} из {campaign.hiring_slots} мест",
                theme.MUTED,
            )
        )
        self.add(roster)

        log_panel = Panel(spacing=dp(6))
        log_panel.add_widget(micro("Журнал"))
        recent = [line for line in campaign.log[-4:] if line]
        if recent:
            for line in reversed(recent):
                log_panel.add_widget(body(line, theme.MUTED, theme.SIZE_SMALL))
        else:
            log_panel.add_widget(caption("Событий пока нет.", theme.DIM))
        self.add(log_panel)
