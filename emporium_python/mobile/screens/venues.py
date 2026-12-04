"""Venues: occupancy, the people working there and hiring into a venue."""
from __future__ import annotations

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Avatar,
    Bar,
    Divider,
    Panel,
    Pill,
    ScreenBase,
    caption,
    micro,
)


class VenuesScreen(ScreenBase):
    route = "venues"

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        if campaign is None:
            self.header("Заведения")
            self.empty("Нет кампании", "Создайте кампанию, чтобы открыть заведения.")
            return

        total_workers = sum(svc.venue_member_count(campaign, key) for key in svc.VENUE_ORDER)
        self.header(
            "Заведения",
            "Заполняйте места и следите за загрузкой",
            Pill(f"ЗАНЯТО {total_workers}"),
        )

        for key in svc.VENUE_ORDER:
            self.add(self._venue_card(campaign, key))

        summary = Panel(spacing=dp(6))
        summary.add_widget(micro("Сводка"))
        summary.add_widget(
            _pair(
                "Работает человек",
                str(total_workers),
                "Свободных мест",
                str(sum(campaign.free_slots(key) for key in svc.VENUE_ORDER)),
            )
        )
        self.add(summary)

    # -- card -----------------------------------------------------------------
    def _venue_card(self, campaign, key: str) -> Panel:
        used = svc.venue_member_count(campaign, key)
        capacity = svc.venue_capacity(key)
        free = campaign.free_slots(key)

        card = Panel(spacing=dp(6))

        head = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(8))
        head.add_widget(micro(svc.venue_name(key), theme.TEXT))
        head.add_widget(Pill(f"{used} / {capacity}", fg=theme.ACCENT if free else theme.RED,
                             bg=theme.ACCENT_SOFT if free else theme.RED_SOFT))
        card.add_widget(head)

        card.add_widget(Bar(used / capacity if capacity else 0, color=theme.ACCENT, track=theme.BG_DEEP))
        card.add_widget(
            caption(
                f"Свободно {free} мест" if free else "Мест нет — верните кого-то в пул",
                theme.MUTED if free else theme.RED,
            )
        )

        members = sorted(campaign.venue_members(key), key=lambda c: -float(c.skill))
        if members:
            card.add_widget(Divider())
            for character in members[:4]:
                card.add_widget(self._member_row(character))
            if len(members) > 4:
                card.add_widget(caption(f"И ещё {len(members) - 4} человек", theme.DIM))
        else:
            card.add_widget(Divider())
            card.add_widget(caption("Пока никого нет", theme.DIM))

        card.add_widget(
            ActionButton(
                "Нанять в заведение",
                lambda: self._open_pool(key),
                kind="ghost",
                height=dp(44),
                enabled=free > 0 and bool(campaign.market_pool),
                font_size=theme.SIZE_SMALL,
            )
        )
        return card

    def _member_row(self, character) -> BoxLayout:
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(8))
        row.add_widget(Avatar(character.name, size=dp(28)))
        name = Label(
            text=character.name,
            font_size=theme.SIZE_SMALL,
            color=theme.TEXT,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        name.bind(width=lambda inst, width: setattr(inst, "text_size", (max(0, width), None)))
        row.add_widget(name)
        row.add_widget(
            Label(
                text=f"навык {int(character.skill)}",
                font_size=theme.SIZE_SMALL,
                color=theme.MUTED,
                halign="right",
                valign="middle",
                size_hint_x=None,
                width=dp(84),
                text_size=(dp(84), None),
            )
        )
        return row

    # -- hiring ---------------------------------------------------------------
    def _open_pool(self, venue: str):
        campaign = self.service.campaign
        if campaign is None:
            return
        if not campaign.market_pool:
            self.app.toast("Кадровый пул пуст")
            return

        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=[dp(4), dp(4), dp(4), dp(4)])
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(2))
        listing = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        listing.bind(minimum_height=listing.setter("height"))
        for character in campaign.market_pool:
            cost = float(character.price) * 0.20 * (0.5 if campaign.difficulty == "hard" else 1.0)
            listing.add_widget(
                ActionButton(
                    f"{character.name}, {theme.money(cost)}",
                    lambda picked=None, c=character: self._hire(c, venue, popup),
                    kind="ghost",
                    height=dp(46),
                    font_size=theme.SIZE_SMALL,
                )
            )
        scroll.add_widget(listing)
        box.add_widget(scroll)
        box.add_widget(
            ActionButton("Отмена", lambda: popup.dismiss(), kind="danger", height=dp(40),
                         font_size=theme.SIZE_SMALL)
        )

        popup = Popup(
            title=f"В {svc.venue_name(venue)}",
            title_size=theme.SIZE_H2,
            title_color=theme.TEXT,
            content=box,
            size_hint=(0.94, 0.78),
            background_color=theme.PANEL,
            separator_color=theme.ACCENT,
        )
        popup.open()

    def _hire(self, character, venue: str, popup):
        popup.dismiss()
        ok, message = self.service.hire(character.id, venue)
        self.app.toast(message)
        if ok:
            self.refresh()


def _pair(label_left: str, value_left: str, label_right: str, value_right: str) -> BoxLayout:
    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(10))
    for label, value in ((label_left, value_left), (label_right, value_right)):
        column = BoxLayout(orientation="vertical", spacing=dp(0))
        column.add_widget(micro(label))
        column.add_widget(
            Label(
                text=value,
                font_size=theme.SIZE_H2,
                bold=True,
                color=theme.TEXT,
                size_hint_y=None,
                height=dp(24),
                halign="left",
                valign="middle",
            )
        )
        row.add_widget(column)
    return row
