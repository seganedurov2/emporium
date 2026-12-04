"""Сцена 3D — корневой узел, камера, источники света, управление объектами."""

from __future__ import annotations

from typing import Self

from .camera import Camera
from .light import Light
from .node import Node3D


class Scene(Node3D):
    """Корень 3D-сцены. Содержит активную камеру, источники света и все узлы."""

    def __init__(self, name: str = "scene") -> None:
        super().__init__(name=name)
        self.active_camera: Camera | None = None
        self.lights: list[Light] = []
        self.background_color = (0.1, 0.1, 0.1, 1.0)
        self.ambient_light = (0.2, 0.2, 0.2, 1.0)
        self.fog_enabled = False
        self.fog_color = (0.1, 0.1, 0.1, 1.0)
        self.fog_near = 1.0
        self.fog_far = 100.0
        self.paused = False

    def set_active_camera(self, camera: Camera) -> Self:
        self.active_camera = camera
        self.add_child(camera)
        return self

    def add_light(self, light: Light) -> Self:
        self.lights.append(light)
        self.add_child(light)
        return self

    def remove_light(self, light: Light) -> Self:
        if light in self.lights:
            self.lights.remove(light)
        self.remove_child(light)
        return self

    def find_cameras(self) -> list[Camera]:
        found: list[Camera] = []

        def collect(node: Node3D) -> None:
            if isinstance(node, Camera):
                found.append(node)

        self.traverse(collect)
        return found

    def find_lights(self) -> list[Light]:
        return list(self.lights)

    def update(self, dt: float) -> None:
        if self.paused:
            return
        super().update(dt)

    def render(self, renderer) -> None:
        if self.active_camera is None:
            raise RuntimeError("Scene has no active camera")
        renderer.render_scene(self, self.active_camera)

    def __repr__(self) -> str:
        return f"Scene({self.name!r}, nodes={len(self.children)}, lights={len(self.lights)})"
