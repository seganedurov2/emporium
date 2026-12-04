"""First-run screen: campaign name, difficulty and the starting purse."""
from __future__ import annotations

import time

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput

from mobile import service as svc
from mobile import theme
from mobile.widgets import (
    ActionButton,
    Divider,
    Panel,
    RowButton,
    ScreenBase,
    caption,
    heading,
    micro,
)

DIFFICULTIES = (
    ("easy", "Лёгкая", "Выше доход, ниже расходы", theme.GREEN),
    ("medium", "Средняя", "Базовые множители экономики", theme.ACCENT),
    ("hard", "Сложная", "Найм дороже, расходы выше", theme.RED),
)


class NewGameScreen(ScreenBase):
    route = "new_game"

    def __init__(self, app, **kwargs):
        super().__init__(app, **kwargs)
        self.difficulty = "medium"
        self._start_button = None
        self._input = None

    def refresh(self):
        super().refresh()
        self.difficulty = self.difficulty or "medium"

        brand = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(74), spacing=dp(0))
        brand.add_widget(heading("ЭМПОРИУМ", size=theme.SIZE_HERO, color=theme.ACCENT))
        brand.add_widget(micro("Глобальный синдикат", theme.MUTED))
        self.add(brand)

        has_saves = any(not slot["empty"] for slot in self.service.slots())
        if has_saves:
            resume = Panel(spacing=dp(2))
            resume.add_widget(micro("Продолжить"))
            resume.add_widget(
                RowButton(
                    "Загрузить сохранение",
                    "Кампания уже есть на этом устройстве",
                    on_action=lambda: self.app.go("saves"),
                )
            )
            self.add(resume)

        form = Panel(spacing=dp(6))
        form.add_widget(micro("Название кампании"))
        self._input = TextInput(
            text=f"Кампания {time.strftime('%d.%m')}",
            multiline=False,
            font_size=theme.SIZE_H2,
            background_normal="",
            background_active="",
            background_color=theme.BG_DEEP,
            foreground_color=theme.TEXT,
            cursor_color=theme.ACCENT,
            hint_text="Например, Синдикат «Мозырь»",
            hint_text_color=theme.DIM,
            padding=[dp(12), dp(12)],
            size_hint_y=None,
            height=dp(48),
        )
        self._input.bind(text=lambda *_: self._sync_start())
        form.add_widget(self._input)
        form.add_widget(caption("Название видно в отчётах и сохранениях.", theme.DIM))
        self.add(form)

        choice = Panel(spacing=dp(6))
        choice.add_widget(micro("Сложность"))
        for key, label, note, color in DIFFICULTIES:
            capital = svc.difficulty_capital(key)
            choice.add_widget(
                ActionButton(
                    f"{label}, {theme.money(capital)}",
                    lambda selected=key: self._select(selected),
                    kind="primary" if key == self.difficulty else "ghost",
                    height=dp(46),
                    font_size=theme.SIZE_BODY,
                )
            )
            choice.add_widget(caption(note, color if key == self.difficulty else theme.DIM))
        choice.add_widget(Divider())
        choice.add_widget(
            caption(
                "Сложность задаёт стартовый капитал и множители дохода, зарплат и содержания.",
                theme.MUTED,
            )
        )
        self.add(choice)

        self._start_button = ActionButton("Начать кампанию", self._start, height=dp(54))
        self.add(self._start_button)

        self.add(
            caption(
                "Прогресс хранится на телефоне. Сохраняйтесь вручную или при закрытии игры.",
                theme.DIM,
            )
        )
        self._sync_start()

    # -- state ----------------------------------------------------------------
    def _select(self, key: str):
        self.difficulty = key
        self.refresh()

    def _sync_start(self):
        if self._start_button is None:
            return
        has_name = bool(self._input and self._input.text.strip())
        self._start_button.set_enabled(has_name)

    def _start(self):
        name = (self._input.text if self._input else "").strip() or "Новая кампания"
        try:
            self.service.new_game(name, self.difficulty, pool_size=12)
        except Exception as exc:
            self.app.toast(f"Не удалось начать кампанию: {exc}")
            return
        self.app.on_campaign_started()
