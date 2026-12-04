"""Главное приложение Emporium 3D на базе Panda3D.

Запуск:
    python -m emporium_core.engine3d.app
"""

from __future__ import annotations

import sys

from direct.showbase.ShowBase import ShowBase
from panda3d.core import WindowProperties

from .integration import Engine3D, Engine3DSettings
from .material import Material
from .math import Vector3
from .mesh import Mesh
from .model import Model3D


class Emporium3DApp(ShowBase):
    """Окно приложения Emporium 3D на Panda3D."""

    def __init__(self) -> None:
        super().__init__(windowType="onscreen")
        props = WindowProperties()
        props.set_size(1280, 720)
        props.set_title("Emporium — Global Syndicate (3D)")
        self.win.request_properties(props)

        self.engine = Engine3D(Engine3DSettings(backend="panda3d", width=1280, height=720, enabled=True))
        self.engine.initialize()

        self._setup_scene()
        self._setup_camera()
        self._setup_lighting()
        self._setup_materials()

        self.task_mgr.add(self._update_task, "engine3d-update")

    def _setup_scene(self) -> None:
        eng = self.engine

        # Пол
        floor = Model3D("floor", mesh=Mesh.plane(20), material="floor")
        floor.local_position = Vector3(0, 0, 0)
        eng.add_model(floor)

        # Стол
        table = Model3D("table", mesh=Mesh.cube(Vector3(2, 1, 0.5)), material="wood")
        table.local_position = Vector3(0, 2, 0.25)
        eng.add_model(table)

        # Стул
        chair = Model3D("chair", mesh=Mesh.cube(Vector3(0.6, 0.6, 0.8)), material="metal")
        chair.local_position = Vector3(1.5, 2, 0.4)
        eng.add_model(chair)

        # Полка
        shelf = Model3D("shelf", mesh=Mesh.cube(Vector3(1, 0.2, 1.5)), material="wood")
        shelf.local_position = Vector3(-2, 0, 0.75)
        eng.add_model(shelf)

        # Продукты (сферы)
        for i in range(5):
            apple = Model3D(f"apple_{i}", mesh=Mesh.sphere(0.2), material="fruit")
            apple.local_position = Vector3(-1 + i * 0.5, 3, 0.25)
            eng.add_model(apple)

    def _setup_camera(self) -> None:
        cam = self.engine.create_camera("main_camera")
        cam.local_position = Vector3(5, -10, 6)
        cam.look_at(Vector3(0, 0, 1))

    def _setup_lighting(self) -> None:
        eng = self.engine

        eng.add_directional_light(
            name="sun",
            color=(0.9, 0.9, 0.8, 1.0),
            position=Vector3(10, 10, 15),
        )
        eng.add_point_light(
            name="lamp",
            color=(1.0, 0.9, 0.7, 1.0),
            position=Vector3(0, 2, 3),
            radius=8.0,
        )

    def _setup_materials(self) -> None:
        eng = self.engine

        eng.register_material("floor", Material(name="floor", albedo=(0.3, 0.3, 0.35, 1.0), roughness=0.8))
        eng.register_material("wood", Material(name="wood", albedo=(0.55, 0.35, 0.25, 1.0), roughness=0.6))
        eng.register_material("metal", Material(name="metal", albedo=(0.7, 0.7, 0.75, 1.0), metallic=0.8, roughness=0.2))
        eng.register_material("fruit", Material(name="fruit", albedo=(0.9, 0.2, 0.2, 1.0), roughness=0.4))

    def _update_task(self, task) -> int:
        dt = self.clock.dt
        self.engine.update(dt)
        self.engine.render()
        return task.cont


def main() -> int:
    app = Emporium3DApp()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
