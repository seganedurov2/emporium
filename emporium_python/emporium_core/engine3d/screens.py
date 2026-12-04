"""Все экраны игры Emporium 3D: タイトル, дашборд, рынок, сотрудники, заведения, сейвы."""

from __future__ import annotations

from typing import Optional

from direct.gui.DirectGui import DirectFrame, DirectLabel, DirectButton, DirectScrolledFrame
from panda3d.core import NodePath, TransparencyAttrib

from .math import Vector3
from .screen import Screen
from .ui import UIPanel, UIButton, UILabel, UIEntry


class TitleScreen(Screen):
    """Главное меню: Новая игра, Загрузка, Настройки, Выход."""

    def __init__(self, parent: NodePath, on_new_game, on_load_game, on_settings, on_exit) -> None:
        super().__init__("title", parent)
        self._on_new_game = on_new_game
        self._on_load_game = on_load_game
        self._on_settings = on_settings
        self._on_exit = on_exit
        self._build()

    def _build(self) -> None:
        # Фон
        UIPanel("bg", Vector3(0, 0, 0), Vector3(40, 30, 1), color=(0.05, 0.05, 0.08, 1.0), parent=self.node_path)

        # Заголовок
        UILabel("title", Vector3(0, 0, 10), "EMPORIUM", text_color=(1, 0.8, 0.2, 1), text_scale=0.25,
                parent=self.node_path, align="center")
        UILabel("subtitle", Vector3(0, 0, 8), "— Global Syndicate —", text_color=(0.8, 0.8, 0.9, 1),
                text_scale=0.1, parent=self.node_path, align="center")

        # Кнопки меню
        y = 2
        for label, handler in [
            ("Новая игра", self._on_new_game),
            ("Загрузить кампанию", self._on_load_game),
            ("Настройки", self._on_settings),
            ("Выход", self._on_exit),
        ]:
            UIButton(f"btn_{label}", Vector3(0, 0, y), Vector3(10, 1.5, 1), label, handler,
                     parent=self.node_path)
            y -= 2.5

        # Версия
        UILabel("version", Vector3(18, 0, -14), "v1.0.7", text_color=(0.5, 0.5, 0.6, 1),
                text_scale=0.05, parent=self.node_path, align="right")

    def show(self) -> None:
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class NewGameScreen(Screen):
    """Экран новой кампании: имя кампании, сложность, старт."""

    def __init__(self, parent: NodePath, on_start, on_back) -> None:
        super().__init__("new_game", parent)
        self._on_start = on_start
        self._on_back = on_back
        self.name_entry: Optional[UIEntry] = None
        self.difficulty = "medium"
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(30, 24, 1), color=(0.1, 0.1, 0.15, 0.98), parent=self.node_path)
        UILabel("title", Vector3(0, 0, 9), "Новая кампания", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path, align="center")

        UILabel("name_label", Vector3(-8, 0, 4), "Название кампании:", text_color=(1, 1, 1, 1),
                text_scale=0.07, parent=self.node_path)
        self.name_entry = UIEntry("name_input", Vector3(0, 0, 3.5), Vector3(12, 1, 1),
                                  initial="New Campaign", parent=self.node_path)

        UILabel("diff_label", Vector3(-8, 0, 0), "Сложность:", text_color=(1, 1, 1, 1),
                text_scale=0.07, parent=self.node_path)
        y = -1
        for diff in [("Легкая", "easy"), ("Средняя", "medium"), ("Тяжёлая", "hard")]:
            UIButton(f"btn_diff_{diff[1]}", Vector3(0, 0, y), Vector3(4, 0.8, 1), diff[0],
                     lambda d=diff[1]: self._set_difficulty(d), parent=self.node_path)
            y -= 1.2

        UIButton("btn_start", Vector3(0, 0, -5), Vector3(8, 1.5, 1), "Начать игру", self._start,
                 parent=self.node_path)
        UIButton("btn_back", Vector3(0, 0, -7), Vector3(8, 1.5, 1), "Назад", self._on_back, parent=self.node_path)

        self._difficulty_label = UILabel("diff_val", Vector3(4, 0, 0), "Средняя",
                                         text_color=(0.8, 0.8, 1, 1), text_scale=0.06,
                                         parent=self.node_path)

    def _set_difficulty(self, diff: str) -> None:
        self.difficulty = diff
        labels = {"easy": "Легкая", "medium": "Средняя", "hard": "Тяжёлая"}
        if hasattr(self, "_difficulty_label"):
            self._difficulty_label.set_text(labels[diff])

    def _start(self) -> None:
        name = self.name_entry.get_text() if self.name_entry else "New Campaign"
        self._on_start(name, self.difficulty)

    def show(self) -> None:
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class DashboardScreen(Screen):
    """Главный экран игры: средства, неделя, день, быстрые действия."""

    def __init__(self, parent: NodePath, game_service, on_market, on_employees, on_venues,
                 on_advance_week, on_save, on_load, on_back_to_title) -> None:
        super().__init__("dashboard", parent)
        self.game_service = game_service
        self._on_market = on_market
        self._on_employees = on_employees
        self._on_venues = on_venues
        self._on_advance_week = on_advance_week
        self._on_save = on_save
        self._on_load = on_load
        self._on_back_to_title = on_back_to_title
        self.funds_label: Optional[UILabel] = None
        self.week_label: Optional[UILabel] = None
        self.day_label: Optional[UILabel] = None
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(40, 30, 1), color=(0.08, 0.08, 0.12, 0.95), parent=self.node_path)

        # Заголовок
        UILabel("title", Vector3(-18, 0, 12), "EMPORIUM", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path)
        UILabel("campaign", Vector3(0, 0, 12), "— Кампания —", text_color=(0.8, 0.8, 0.9, 1),
                text_scale=0.08, parent=self.node_path, align="center")

        # Статус панель
        UIPanel("status", Vector3(-16, 0, 6), Vector3(12, 8, 1), color=(0.15, 0.15, 0.2, 0.9),
                parent=self.node_path)
        UILabel("funds_label", Vector3(-15, 0, 4.5), "Средства: 0 ₽", text_color=(1, 1, 1, 1),
                text_scale=0.07, parent=self.node_path)
        self.funds_label = UILabel("funds_val", Vector3(-15, 0, 3.5), "0", text_color=(0.8, 1, 0.8, 1),
                                   text_scale=0.09, parent=self.node_path)
        UILabel("week_label", Vector3(-15, 0, 2), "Неделя: 1", text_color=(1, 1, 1, 1),
                text_scale=0.07, parent=self.node_path)
        self.week_label = UILabel("week_val", Vector3(-15, 0, 1), "1", text_color=(0.8, 0.8, 1, 1),
                                  text_scale=0.09, parent=self.node_path)
        UILabel("day_label", Vector3(-15, 0, 0), "День: 1", text_color=(1, 1, 1, 1),
                text_scale=0.07, parent=self.node_path)
        self.day_label = UILabel("day_val", Vector3(-15, 0, -1), "1", text_color=(0.8, 0.8, 1, 1),
                                 text_scale=0.09, parent=self.node_path)

        # Быстрые действия
        y = 5
        for label, handler in [
            ("Рынок", self._on_market),
            ("Сотрудники", self._on_employees),
            ("Заведения", self._on_venues),
            ("Следующая неделя", self._on_advance_week),
            ("Сохранить", self._on_save),
            ("Загрузить", self._on_load),
            ("Вернуться в меню", self._on_back_to_title),
        ]:
            UIButton(f"btn_{label}", Vector3(2, 0, y), Vector3(10, 1.2, 1), label, handler,
                     parent=self.node_path)
            y -= 1.8

        # Лог
        UIPanel("log_panel", Vector3(-16, 0, -6), Vector3(12, 6, 1), color=(0.1, 0.1, 0.15, 0.9),
                parent=self.node_path)
        UILabel("log_title", Vector3(-15, 0, -5), "Лог недели", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.07, parent=self.node_path)
        self.log_label = UILabel("log_text", Vector3(-15, 0, -6.5), "Готов к началу.", text_color=(0.8, 0.8, 0.9, 1),
                                 text_scale=0.05, parent=self.node_path)

    def refresh(self) -> None:
        state = self.game_service.get_state()
        if not state:
            return
        city = state.city_economy or {}
        funds = float(city.get("funds", 0))
        week = int(state.week)
        day = int(state.day)
        campaign = state.campaign_name

        if self.funds_label:
            self.funds_label.set_text(f"{funds:,.0f} ₽")
        if self.week_label:
            self.week_label.set_text(str(week))
        if self.day_label:
            self.day_label.set_text(str(day))

        title_label = self.node_path.find("**/campaign")
        if title_label:
            title_label.node().setText(f"— {campaign} —")

    def set_log(self, message: str) -> None:
        if self.log_label:
            self.log_label.set_text(message)

    def show(self) -> None:
        self.refresh()
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class MarketScreen(Screen):
    """Экран рынка: покупка/продажа персонажей."""

    def __init__(self, parent: NodePath, game_service, on_back) -> None:
        super().__init__("market", parent)
        self.game_service = game_service
        self._on_back = on_back
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(40, 30, 1), color=(0.08, 0.08, 0.12, 0.95), parent=self.node_path)
        UILabel("title", Vector3(-18, 0, 12), "Глобальный рынок", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path)

        # Список кандидатов (scroll)
        self.scroll = DirectScrolledFrame(
            frameSize=(-18, 18, -10, 10),
            pos=(0, 0, 2),
            parent=self.node_path,
        )
        self.scroll.setTransparency(TransparencyAttrib.M_alpha)

        UIButton("btn_back", Vector3(-18, 0, -13), Vector3(8, 1.2, 1), "Назад", self._on_back,
                 parent=self.node_path)

    def refresh(self) -> None:
        state = self.game_service.get_state()
        if not state:
            return

        # Очистить старый контент скролла
        for child in self.scroll.getCanvas().getChildren():
            child.remove_node()

        chars = state.characters or []
        y = 8
        for char in chars[:12]:
            name = char.get("name", "Unknown")
            price = int(char.get("price", 0))
            skill = int(char.get("skill", 50))
            region = char.get("region", "-")

            panel = DirectFrame(
                frameColor=(0.15, 0.15, 0.2, 0.9),
                frameSize=(-17, 17, -1.2, 1.2),
                pos=(0, 0, y),
                parent=self.scroll.getCanvas(),
            )
            panel.setTransparency(TransparencyAttrib.M_alpha)

            DirectLabel(
                text=f"{name}  ·  навык {skill}  ·  {region}",
                text_scale=0.05,
                text_fg=(1, 1, 1, 1),
                pos=(-15, 0, 0.3),
                parent=panel,
            )
            DirectLabel(
                text=f"{price:,} ₽",
                text_scale=0.05,
                text_fg=(0.8, 1, 0.8, 1),
                pos=(14, 0, 0.3),
                parent=panel,
            )

            DirectButton(
                text="Купить",
                text_scale=0.04,
                command=lambda c=char: self._buy_character(c),
                pos=(16, 0, 0),
                parent=panel,
            )

            y -= 2.2

        if not chars:
            DirectLabel(
                text="Нет кандидатов на рынке.",
                text_scale=0.06,
                text_fg=(0.8, 0.8, 0.9, 1),
                pos=(0, 0, 0),
                parent=self.scroll.getCanvas(),
            )

    def _buy_character(self, char: dict) -> None:
        char_id = char.get("id", "")
        result = self.game_service.buy_character(char_id)
        if "error" in result:
            print(f"Ошибка покупки: {result['error']}")
        else:
            self.refresh()

    def show(self) -> None:
        self.refresh()
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class EmployeesScreen(Screen):
    """Экран сотрудников: найм, управление ростером."""

    def __init__(self, parent: NodePath, game_service, on_back) -> None:
        super().__init__("employees", parent)
        self.game_service = game_service
        self._on_back = on_back
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(40, 30, 1), color=(0.08, 0.08, 0.12, 0.95), parent=self.node_path)
        UILabel("title", Vector3(-18, 0, 12), "Сотрудники", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path)

        self.scroll = DirectScrolledFrame(
            frameSize=(-18, 18, -10, 10),
            pos=(0, 0, 2),
            parent=self.node_path,
        )
        self.scroll.setTransparency(TransparencyAttrib.M_alpha)

        UIButton("btn_hire", Vector3(10, 0, 11), Vector3(8, 1.2, 1), "Найти сотрудника",
                 self._hire, parent=self.node_path)
        UIButton("btn_back", Vector3(-18, 0, -13), Vector3(8, 1.2, 1), "Назад", self._on_back,
                 parent=self.node_path)

    def refresh(self) -> None:
        state = self.game_service.get_state()
        if not state:
            return

        for child in self.scroll.getCanvas().getChildren():
            child.remove_node()

        employees = state.employees or []
        y = 8
        for emp in employees[:15]:
            name = emp.get("name", "Unknown")
            specialty = emp.get("specialty", "-")
            skill = int(emp.get("skill", 50))
            wage = float(emp.get("weekly_wage", 0))

            panel = DirectFrame(
                frameColor=(0.15, 0.15, 0.2, 0.9),
                frameSize=(-17, 17, -1.2, 1.2),
                pos=(0, 0, y),
                parent=self.scroll.getCanvas(),
            )
            panel.setTransparency(TransparencyAttrib.M_alpha)

            DirectLabel(
                text=f"{name}  ·  {specialty}  ·  навык {skill}",
                text_scale=0.05,
                text_fg=(1, 1, 1, 1),
                pos=(-15, 0, 0.3),
                parent=panel,
            )
            DirectLabel(
                text=f"З/п: {wage:,.0f} ₽/нед",
                text_scale=0.05,
                text_fg=(0.8, 1, 0.8, 1),
                pos=(14, 0, 0.3),
                parent=panel,
            )

            y -= 2.2

        if not employees:
            DirectLabel(
                text="Нет сотрудников.",
                text_scale=0.06,
                text_fg=(0.8, 0.8, 0.9, 1),
                pos=(0, 0, 0),
                parent=self.scroll.getCanvas(),
            )

    def _hire(self) -> None:
        # В реальной игре тут экран найма кандидатов
        print("Найм сотрудника (в разработке)")

    def show(self) -> None:
        self.refresh()
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class VenuesScreen(Screen):
    """Экран заведений: дом удовольствий, стрип-клуб, салон красоты."""

    def __init__(self, parent: NodePath, game_service, on_back) -> None:
        super().__init__("venues", parent)
        self.game_service = game_service
        self._on_back = on_back
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(40, 30, 1), color=(0.08, 0.08, 0.12, 0.95), parent=self.node_path)
        UILabel("title", Vector3(-18, 0, 12), "Заведения", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path)

        y = 8
        for venue_id, venue_name in [
            ("pleasure_house", "Дом удовольствий"),
            ("strip_club", "Стрип-клуб"),
            ("beauty_salon", "Салон красоты"),
        ]:
            UIPanel(f"panel_{venue_id}", Vector3(0, 0, y), Vector3(32, 3, 1),
                    color=(0.15, 0.15, 0.2, 0.9), parent=self.node_path)
            UILabel(f"name_{venue_id}", Vector3(-14, 0, y + 0.5), venue_name,
                    text_color=(1, 1, 1, 1), text_scale=0.07, parent=self.node_path)
            UILabel(f"level_{venue_id}", Vector3(12, 0, y + 0.5), "Уровень: 1",
                    text_color=(0.8, 0.8, 1, 1), text_scale=0.06, parent=self.node_path)
            DirectButton(
                text="Улучшить",
                text_scale=0.04,
                command=lambda v=venue_id: self._upgrade(v),
                pos=(16, 0, y - 0.5),
                parent=self.node_path,
            )
            y -= 4

        UIButton("btn_back", Vector3(-18, 0, -13), Vector3(8, 1.2, 1), "Назад", self._on_back,
                 parent=self.node_path)

    def _upgrade(self, venue_id: str) -> None:
        result = self.game_service.upgrade_venue(venue_id)
        if "error" in result:
            print(f"Ошибка улучшения: {result['error']}")

    def show(self) -> None:
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()


class SaveLoadScreen(Screen):
    """Экран сохранения/загрузки кампании."""

    def __init__(self, parent: NodePath, game_service, on_save_slot, on_load_slot, on_back) -> None:
        super().__init__("save_load", parent)
        self.game_service = game_service
        self._on_save_slot = on_save_slot
        self._on_load_slot = on_load_slot
        self._on_back = on_back
        self._build()

    def _build(self) -> None:
        UIPanel("bg", Vector3(0, 0, 0), Vector3(35, 26, 1), color=(0.08, 0.08, 0.12, 0.98), parent=self.node_path)
        UILabel("title", Vector3(-16, 0, 10), "Сохранения", text_color=(1, 0.8, 0.2, 1),
                text_scale=0.15, parent=self.node_path)

        self.scroll = DirectScrolledFrame(
            frameSize=(-16, 16, -8, 8),
            pos=(0, 0, 0),
            parent=self.node_path,
        )
        self.scroll.setTransparency(TransparencyAttrib.M_alpha)

        UIButton("btn_back", Vector3(-16, 0, -11), Vector3(8, 1.2, 1), "Назад", self._on_back,
                 parent=self.node_path)

    def refresh(self) -> None:
        for child in self.scroll.getCanvas().getChildren():
            child.remove_node()

        saves = self.game_service.list_saves() or []
        y = 7
        for save in saves[:10]:
            slot = save.get("slot", 0)
            name = save.get("campaign_name", "Unknown")
            week = save.get("week", 0)
            ts = save.get("timestamp", "")

            panel = DirectFrame(
                frameColor=(0.15, 0.15, 0.2, 0.9),
                frameSize=(-15, 15, -1.5, 1.5),
                pos=(0, 0, y),
                parent=self.scroll.getCanvas(),
            )
            panel.setTransparency(TransparencyAttrib.M_alpha)

            DirectLabel(
                text=f"Слот {slot}  ·  {name}  ·  неделя {week}",
                text_scale=0.05,
                text_fg=(1, 1, 1, 1),
                pos=(-13, 0, 0.4),
                parent=panel,
            )
            DirectLabel(
                text=ts,
                text_scale=0.04,
                text_fg=(0.7, 0.7, 0.8, 1),
                pos=(-13, 0, -0.4),
                parent=panel,
            )

            DirectButton(
                text="Загрузить",
                text_scale=0.035,
                command=lambda s=slot: self._on_load_slot(s),
                pos=(14, 0, 0.2),
                parent=panel,
            )
            DirectButton(
                text="Перезаписать",
                text_scale=0.035,
                command=lambda s=slot: self._on_save_slot(s),
                pos=(14, 0, -0.4),
                parent=panel,
            )

            y -= 3

        if not saves:
            DirectLabel(
                text="Нет сохранений.",
                text_scale=0.06,
                text_fg=(0.8, 0.8, 0.9, 1),
                pos=(0, 0, 0),
                parent=self.scroll.getCanvas(),
            )

    def show(self) -> None:
        self.refresh()
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.remove_node()
