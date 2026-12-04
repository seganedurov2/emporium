"""Главное приложение Emporium на Panda3D — полноценная 3D-игра.

Запуск:
    python -m emporium_core.engine3d.game_app
"""

from __future__ import annotations

import sys

from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import WindowProperties

from app.services.game_service import game_service

from .integration import Engine3D, Engine3DSettings
from .screen import ScreenManager
from .screens import (
    TitleScreen,
    NewGameScreen,
    DashboardScreen,
    MarketScreen,
    EmployeesScreen,
    VenuesScreen,
    SaveLoadScreen,
)


class EmporiumGame(ShowBase):
    """Полноценная игра Emporium на Panda3D."""

    def __init__(self) -> None:
        super().__init__(windowType="onscreen")
        props = WindowProperties()
        props.set_size(1280, 720)
        props.set_title("Emporium — Global Syndicate (3D)")
        self.win.request_properties(props)

        # Отключить мышь камеры по умолчанию — управляем сами
        self.disableMouse()

        # 3D-движок
        self.engine = Engine3D(Engine3DSettings(
            backend="panda3d",
            width=1280,
            height=720,
            enabled=True,
            clear_color=(0.05, 0.05, 0.08, 1.0),
        ))
        self.engine.initialize()

        # Камера для UI (ортографическая, фиксированная)
        self.ui_camera = self.camera
        self.ui_camera.set_pos(0, 0, 0)
        self.ui_camera.look_at(0, 0, -1)

        # Менеджер экранов (прикреплён к render2d для 2D-интерфейса)
        self.screen_mgr = ScreenManager(self.render2d)

        # Состояние игры
        self.current_screen: str = "title"
        self._setup_title_screen()

        # Задача обновления
        self.task_mgr.add(self._update_task, "emporium-update")

    # ------------------------------------------------------------------
    # Экраны
    # ------------------------------------------------------------------

    def _setup_title_screen(self) -> None:
        self.screen_mgr.add(TitleScreen(
            self.render2d,
            on_new_game=self._go_new_game,
            on_load_game=self._go_save_load,
            on_settings=self._go_settings,
            on_exit=self._exit_game,
        ))
        self.screen_mgr.switch("title")
        self.current_screen = "title"

    def _go_new_game(self) -> None:
        self.screen_mgr.add(NewGameScreen(
            self.render2d,
            on_start=self._start_new_game,
            on_back=self._go_title,
        ))
        self.screen_mgr.switch("new_game")
        self.current_screen = "new_game"

    def _start_new_game(self, campaign_name: str, difficulty: str) -> None:
        game_service.new_game(campaign_name, difficulty)
        self._go_dashboard()

    def _go_dashboard(self) -> None:
        self.screen_mgr.add(DashboardScreen(
            self.render2d,
            game_service=game_service,
            on_market=self._go_market,
            on_employees=self._go_employees,
            on_venues=self._go_venues,
            on_advance_week=self._advance_week,
            on_save=self._go_save_load,
            on_load=self._go_save_load,
            on_back_to_title=self._go_title,
        ))
        self.screen_mgr.switch("dashboard")
        self.current_screen = "dashboard"

    def _go_market(self) -> None:
        self.screen_mgr.add(MarketScreen(
            self.render2d,
            game_service=game_service,
            on_back=self._go_dashboard,
        ))
        self.screen_mgr.switch("market")
        self.current_screen = "market"

    def _go_employees(self) -> None:
        self.screen_mgr.add(EmployeesScreen(
            self.render2d,
            game_service=game_service,
            on_back=self._go_dashboard,
        ))
        self.screen_mgr.switch("employees")
        self.current_screen = "employees"

    def _go_venues(self) -> None:
        self.screen_mgr.add(VenuesScreen(
            self.render2d,
            game_service=game_service,
            on_back=self._go_dashboard,
        ))
        self.screen_mgr.switch("venues")
        self.current_screen = "venues"

    def _go_save_load(self) -> None:
        self.screen_mgr.add(SaveLoadScreen(
            self.render2d,
            game_service=game_service,
            on_save_slot=self._save_slot,
            on_load_slot=self._load_slot,
            on_back=self._go_dashboard if self.current_screen != "title" else self._go_title,
        ))
        self.screen_mgr.switch("save_load")
        self.current_screen = "save_load"

    def _save_slot(self, slot: int) -> None:
        if game_service.save_game(slot):
            print(f"Сохранено в слот {slot}")

    def _load_slot(self, slot: int) -> None:
        state = game_service.load_game(slot)
        if state:
            self._go_dashboard()

    def _go_title(self) -> None:
        self.screen_mgr.destroy_all()
        self._setup_title_screen()

    def _go_settings(self) -> None:
        print("Настройки (в разработке)")

    def _advance_week(self) -> None:
        result = game_service.advance_week()
        if "error" in result:
            print(f"Ошибка: {result['error']}")
        else:
            logs = "; ".join(result.get("logs", []))
            print(f"Неделя {result['week']} — средства {result['funds']:,.0f} ₽ — {logs}")
            # Обновить дашборд
            dashboard = self.screen_mgr.get("dashboard")
            if dashboard:
                dashboard.refresh()
                dashboard.set_log(logs)

    def _exit_game(self) -> None:
        self.userExit()

    # ------------------------------------------------------------------
    # Игровой цикл
    # ------------------------------------------------------------------

    def _update_task(self, task: Task) -> int:
        dt = self.clock.dt
        self.engine.update(dt)
        self.engine.render()
        return task.cont

    def destroy(self) -> None:
        self.screen_mgr.destroy_all()
        self.engine.shutdown()
        super().destroy()


def main() -> int:
    game = EmporiumGame()
    game.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
