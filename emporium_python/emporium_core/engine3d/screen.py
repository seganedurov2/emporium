"""Базовый класс экрана и менеджер экранов для Emporium 3D."""

from __future__ import annotations

from abc import ABC, abstractmethod

from panda3d.core import NodePath


class Screen(ABC):
    """Базовый экран игры."""

    def __init__(self, name: str, parent: NodePath) -> None:
        self.name = name
        self.parent = parent
        self.node_path = parent.attach_new_node(name)
        self.visible = False

    @abstractmethod
    def show(self) -> None:
        self.node_path.show()
        self.visible = True

    @abstractmethod
    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    @abstractmethod
    def destroy(self) -> None:
        self.node_path.remove_node()


class ScreenManager:
    """Менеджер экранов — переключение между экранами игры."""

    def __init__(self, parent: NodePath) -> None:
        self.parent = parent
        self.screens: dict[str, Screen] = {}
        self.current: Screen | None = None

    def add(self, screen: Screen) -> None:
        self.screens[screen.name] = screen
        screen.hide()

    def switch(self, name: str) -> None:
        if self.current is not None:
            self.current.hide()
        screen = self.screens.get(name)
        if screen is None:
            raise KeyError(f"Screen {name!r} not found")
        self.current = screen
        screen.show()

    def get(self, name: str) -> Screen | None:
        return self.screens.get(name)

    def destroy_all(self) -> None:
        for screen in self.screens.values():
            screen.destroy()
        self.screens.clear()
        self.current = None
