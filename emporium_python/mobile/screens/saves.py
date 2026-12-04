"""Save slots: 10 local files, stored in the app's private folder."""
from __future__ import annotations

import time

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup

from mobile import theme
from mobile.widgets import (
    ActionButton,
    Panel,
    Pill,
    ScreenBase,
    body,
    caption,
    micro,
)


class SavesScreen(ScreenBase):
    route = "saves"

    def refresh(self):
        super().refresh()
        campaign = self.service.campaign
        self.header(
            "Сохранения",
            "Десять слотов на этом устройстве",
            Pill(f"СЛОТ {self.service.slot}") if self.service.slot else None,
        )

        current = Panel(spacing=dp(4))
        current.add_widget(micro("Активная кампания"))
        if campaign is None:
            current.add_widget(caption("Кампания не запущена", theme.DIM))
        else:
            current.add_widget(body(campaign.name, theme.TEXT, theme.SIZE_H2))
            current.add_widget(
                caption(
                    f"Неделя {campaign.week}, казна {theme.money(campaign.funds)}",
                    theme.MUTED,
                )
            )
        self.add(current)

        for slot in self.service.slots():
            self.add(self._slot_card(slot, campaign is not None))

        self.add(
            ActionButton("В командный центр", lambda: self.app.go("dashboard"), kind="ghost", height=dp(44))
        )

    # -- slot -----------------------------------------------------------------
    def _slot_card(self, slot: dict, has_campaign: bool) -> Panel:
        number = int(slot["slot"])
        filled = not slot.get("empty")

        card = Panel(pad=dp(12), spacing=dp(4))
        head = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22), spacing=dp(8))
        head.add_widget(micro(f"Слот {number}", theme.TEXT))
        if filled and self.service.slot == number:
            head.add_widget(Pill("ТЕКУЩИЙ", fg=theme.GREEN, bg=theme.GREEN_SOFT))
        elif filled:
            head.add_widget(Pill("СОХРАНЕНИЕ", fg=theme.MUTED, bg=theme.PANEL_HI))
        card.add_widget(head)

        if filled:
            card.add_widget(body(str(slot.get("name") or "Без названия"), theme.TEXT, theme.SIZE_H2))
            saved_at = slot.get("saved_at")
            when = time.strftime("%d.%m, %H:%M", time.localtime(saved_at)) if saved_at else "—"
            card.add_widget(
                caption(
                    f"Неделя {slot.get('week', 0)}, {theme.money(slot.get('funds', 0))}, {when}",
                    theme.DIM,
                )
            )
        else:
            card.add_widget(caption("Пустой слот", theme.DIM))

        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(38), spacing=dp(6))
        if filled:
            actions.add_widget(
                ActionButton(
                    "Загрузить",
                    lambda: self._load(number),
                    height=dp(38),
                    font_size=theme.SIZE_SMALL,
                )
            )
            actions.add_widget(
                ActionButton(
                    "Перезаписать",
                    lambda: self._save(number),
                    kind="ghost",
                    height=dp(38),
                    enabled=has_campaign,
                    font_size=theme.SIZE_SMALL,
                )
            )
            actions.add_widget(
                ActionButton(
                    "Удалить",
                    lambda: self._confirm_delete(number),
                    kind="danger",
                    height=dp(38),
                    font_size=theme.SIZE_SMALL,
                )
            )
        else:
            actions.add_widget(
                ActionButton(
                    "Сохранить сюда",
                    lambda: self._save(number),
                    kind="ghost",
                    height=dp(38),
                    enabled=has_campaign,
                    font_size=theme.SIZE_SMALL,
                )
            )
        card.add_widget(actions)
        return card

    # -- actions --------------------------------------------------------------
    def _save(self, slot: int):
        ok, message = self.service.save(slot)
        self.app.toast(message)
        if ok:
            self.refresh()

    def _load(self, slot: int):
        ok, message = self.service.load(slot)
        self.app.toast(message)
        if ok:
            self.app.go("dashboard")

    def _confirm_delete(self, slot: int):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(6), dp(6), dp(6), dp(6)])
        content.add_widget(body(f"Удалить сохранение в слоте {slot}? Файл будет стёрт с устройства.", theme.MUTED))
        buttons = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        buttons.add_widget(
            ActionButton(
                "Удалить",
                lambda: self._delete(slot, popup),
                kind="danger",
                height=dp(44),
                font_size=theme.SIZE_SMALL,
            )
        )
        buttons.add_widget(
            ActionButton("Отмена", lambda: popup.dismiss(), kind="ghost", height=dp(44),
                         font_size=theme.SIZE_SMALL)
        )
        content.add_widget(buttons)
        popup = Popup(
            title=f"Слот {slot}",
            title_size=theme.SIZE_H2,
            title_color=theme.TEXT,
            content=content,
            size_hint=(0.9, None),
            height=dp(190),
            background_color=theme.PANEL,
            separator_color=theme.ACCENT,
        )
        popup.open()

    def _delete(self, slot: int, popup):
        popup.dismiss()
        deleted = self.service.delete(slot)
        self.app.toast(f"Слот {slot} удалён" if deleted else "Слот уже пуст")
        self.refresh()
