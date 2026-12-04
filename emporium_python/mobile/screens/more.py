"""Everything that is not part of the MVP loop yet, plus app information."""
from __future__ import annotations

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup

from mobile import __version__, theme
from mobile.service import STORAGE_ROOT, storage_label
from mobile.widgets import (
    ActionButton,
    Panel,
    RowButton,
    ScreenBase,
    body,
    caption,
    micro,
)

PLANNED_SECTIONS = (
    ("Глобальный рынок", "Спрос, рейтинг и арбитраж по регионам"),
    ("Контракты на поставку", "Каналы закупки и условия покупателей"),
    ("Аукционный дом", "Лоты, оценка и торги"),
    ("Торговые караваны", "Маршруты, опасность и риск рейдов"),
    ("Больница", "Палаты, персонал и лечение"),
    ("Школа обучения", "Курсы, преподаватели и зачисление"),
    ("Служба безопасности", "Охрана объектов и анализ угроз"),
    ("Здания и склад", "Стройматериалы и строительство"),
    ("Котельная и роботы", "Автоматизация объектов"),
    ("Арена", "Бои, карьера и таблица лидеров"),
    ("Гонки", "Заезды, ставки и призы"),
    ("Мета-прогресс", "Достижения и престиж"),
)


class MoreScreen(ScreenBase):
    route = "more"

    def refresh(self):
        super().refresh()
        self.header("Ещё", "Система и разделы вне текущей сборки")

        system = Panel(spacing=dp(2))
        system.add_widget(micro("Система"))
        system.add_widget(
            RowButton(
                "Сохранения",
                "Слоты на этом устройстве",
                right="10",
                on_action=lambda: self.app.go("saves"),
            )
        )
        system.add_widget(
            RowButton(
                "О приложении",
                f"Версия {__version__}, Android",
                on_action=self._about,
            )
        )
        self.add(system)

        planned = Panel(spacing=dp(2))
        planned.add_widget(micro("Разделы в разработке"))
        planned.add_widget(
            caption(
                "Эти экраны есть на Windows-версии. Здесь они появятся в следующих сборках.",
                theme.DIM,
            )
        )
        for title, reason in PLANNED_SECTIONS:
            planned.add_widget(
                RowButton(
                    title,
                    reason,
                    right="скоро",
                    chevron=False,
                    on_action=lambda name=title: self.app.toast(f"«{name}» ещё в разработке"),
                )
            )
        self.add(planned)

        note = Panel(spacing=dp(4))
        note.add_widget(micro("Данные"))
        note.add_widget(body(f"Сохранения: {storage_label()}", theme.MUTED, theme.SIZE_SMALL))
        note.add_widget(caption("Игра работает офлайн: сеть не используется.", theme.DIM))
        self.add(note)

    def _about(self):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(8), dp(8), dp(8), dp(8)])
        content.add_widget(body("Эмпориум — стратегический симулятор синдиката.", theme.TEXT))
        content.add_widget(caption(f"Мобильная сборка {__version__}", theme.MUTED))
        content.add_widget(caption(f"Данные: {STORAGE_ROOT}", theme.DIM))
        content.add_widget(body("Игровой движок общий с Windows-версией, интерфейс — отдельный.", theme.MUTED, theme.SIZE_SMALL))
        content.add_widget(
            ActionButton("Закрыть", lambda: popup.dismiss(), kind="ghost", height=dp(42),
                         font_size=theme.SIZE_SMALL)
        )
        popup = Popup(
            title="О приложении",
            title_size=theme.SIZE_H2,
            title_color=theme.TEXT,
            content=content,
            size_hint=(0.92, None),
            height=dp(290),
            background_color=theme.PANEL,
            separator_color=theme.ACCENT,
        )
        popup.open()
