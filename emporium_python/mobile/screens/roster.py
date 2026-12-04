"""Roster and market pool: profiles, their stats and hiring into a venue."""
from __future__ import annotations

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Avatar,
    Divider,
    Panel,
    Pill,
    ScreenBase,
    body,
    caption,
)


class RosterScreen(ScreenBase):
    route = "roster"

    def __init__(self, app, **kwargs):
        super().__init__(app, **kwargs)
        self.mode = "pool"

    def set_mode(self, mode: str):
        self.mode = mode
        self.refresh()

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        if campaign is None:
            self.header("Кадры")
            self.empty("Нет кампании", "Создайте кампанию, чтобы увидеть профили.")
            return

        self.header(
            "Кадры",
            "Профили на рынке и в заведениях",
            Pill(f"ПУЛ {len(campaign.market_pool)}"),
        )

        tabs = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        tabs.add_widget(
            ActionButton(
                f"Пул ({len(campaign.market_pool)})",
                lambda: self.set_mode("pool"),
                kind="primary" if self.mode == "pool" else "ghost",
                height=dp(44),
            )
        )
        tabs.add_widget(
            ActionButton(
                f"В заведениях ({len(campaign.roster)})",
                lambda: self.set_mode("roster"),
                kind="primary" if self.mode == "roster" else "ghost",
                height=dp(44),
            )
        )
        self.add(tabs)

        if self.mode == "pool":
            self._build_pool(campaign)
        else:
            self._build_roster(campaign)

    # -- tabs -----------------------------------------------------------------
    def _build_pool(self, campaign):
        self.add(
            ActionButton(
                "Обновить пул (+4 профиля)",
                self._refresh_pool,
                kind="ghost",
                height=dp(44),
            )
        )
        if not campaign.market_pool:
            self.empty(
                "Пул пуст",
                "Новые профили появляются каждую неделю, либо обновите пул вручную.",
                "Обновить пул",
                self._refresh_pool,
            )
            return
        for character in campaign.market_pool:
            self.add(self._card(campaign, character, in_pool=True))

    def _build_roster(self, campaign):
        if not campaign.roster:
            self.empty(
                "В заведениях никого",
                "Наймите профиль из пула — он начнёт приносить доход со следующей недели.",
                "К пулу",
                lambda: self.set_mode("pool"),
            )
            return
        for character in campaign.roster:
            self.add(self._card(campaign, character, in_pool=False))

    # -- cards ----------------------------------------------------------------
    def _card(self, campaign, character, in_pool: bool) -> Panel:
        panel = Panel(pad=dp(12), spacing=dp(6))

        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(10))
        top.add_widget(Avatar(character.name, size=dp(44)))
        names = BoxLayout(orientation="vertical", spacing=dp(0))
        names.add_widget(body(character.name or "Без имени", theme.TEXT, theme.SIZE_H2))
        names.add_widget(
            caption(
                f"{int(character.age)} лет, {svc.GENDER_LABELS.get(character.gender, character.gender)}",
                theme.MUTED,
            )
        )
        top.add_widget(names)
        panel.add_widget(top)

        region = character.regionName or character.region or "Регион не указан"
        panel.add_widget(caption(region, theme.DIM))
        panel.add_widget(Divider())

        stats = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22), spacing=dp(8))
        stats.add_widget(self._stat("Навык", str(int(character.skill))))
        stats.add_widget(self._stat("Лояльность", str(int(character.loyalty))))
        stats.add_widget(self._stat("Здоровье", f"{int(character.exactHealth)}%"))
        panel.add_widget(stats)

        bottom = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(10))
        prices = BoxLayout(orientation="vertical", spacing=dp(0))
        value = Label(
            text=theme.money(character.price),
            font_size=theme.SIZE_SMALL,
            bold=True,
            color=theme.ACCENT,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(20),
        )
        prices.add_widget(value)
        if in_pool:
            cost = float(character.price) * 0.20 * (0.5 if campaign.difficulty == "hard" else 1.0)
            prices.add_widget(caption(f"найм {theme.money(cost)}", theme.DIM))
        else:
            venue_key = character.assignedVenue
            prices.add_widget(caption(svc.venue_name(venue_key) if venue_key in svc.VENUES else "Вне заведения", theme.DIM))
        bottom.add_widget(prices)

        if in_pool:
            bottom.add_widget(
                ActionButton(
                    "Нанять",
                    lambda: self._open_hire(character),
                    height=dp(40),
                    font_size=theme.SIZE_SMALL,
                    size_hint_x=None,
                    width=dp(118),
                )
            )
        else:
            bottom.add_widget(
                ActionButton(
                    "В пул",
                    lambda: self._dismiss(character),
                    kind="ghost",
                    height=dp(40),
                    font_size=theme.SIZE_SMALL,
                    size_hint_x=None,
                    width=dp(118),
                )
            )
        panel.add_widget(bottom)
        return panel

    def _stat(self, label: str, value: str) -> Label:
        return Label(
            text=f"{label} {value}",
            font_size=theme.SIZE_SMALL,
            color=theme.MUTED,
            halign="left",
            valign="middle",
            text_size=(dp(120), None),
        )

    # -- actions --------------------------------------------------------------
    def _refresh_pool(self):
        try:
            self.service.regenerate_pool(4)
        except Exception as exc:  # keep the UI alive on any engine error
            self.app.toast(f"Не удалось обновить пул: {exc}")
            return
        self.app.toast("В пул добавлены 4 профиля")
        self.refresh()

    def _dismiss(self, character):
        ok, message = self.service.dismiss(character.id)
        self.app.toast(message)
        if ok:
            self.refresh()

    def _open_hire(self, character):
        campaign = self.service.campaign
        if campaign is None:
            return
        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=[dp(4), dp(4), dp(4), dp(4)])
        for key in svc.VENUE_ORDER:
            free = campaign.free_slots(key)
            content.add_widget(
                ActionButton(
                    f"{svc.venue_name(key)} (свободно {free})",
                    lambda venue=key: self._hire(character, venue, popup),
                    kind="ghost",
                    height=dp(46),
                    enabled=free > 0,
                    font_size=theme.SIZE_SMALL,
                )
            )
        content.add_widget(
            ActionButton("Отмена", lambda: popup.dismiss(), kind="danger", height=dp(40),
                         font_size=theme.SIZE_SMALL)
        )
        popup = Popup(
            title=f"Нанять: {character.name}",
            title_size=theme.SIZE_H2,
            title_color=theme.TEXT,
            content=content,
            size_hint=(0.92, None),
            height=dp(292),
            background_color=theme.PANEL,
            separator_color=theme.ACCENT,
        )
        popup.open()

    def _hire(self, character, venue, popup):
        popup.dismiss()
        ok, message = self.service.hire(character.id, venue)
        self.app.toast(message)
        if ok:
            self.refresh()
