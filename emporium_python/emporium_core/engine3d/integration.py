"""Интеграция 3D-движка с emporium_core: настройки, порты модели3d, диспетчер."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .camera import Camera
from .light import DirectionalLight, Light, LightColor, PointLight, SpotLight
from .material import Material
from .math import Vector3
from .model import Model3D
from .renderer import MaterialRegistry, Panda3DBackend, Renderer
from .scene import Scene


@dataclass
class Engine3DSettings:
    """Настройки 3D-движка (синхронизируются с emporium_3d в support/shared.py)."""

    enabled: bool = False
    width: int = 1280
    height: int = 720
    backend: str = "panda3d"  # headless | panda3d
    fov_y: float = 60.0
    near: float = 0.1
    far: float = 1000.0
    shadows: bool = False
    vsync: bool = True
    clear_color: tuple[float, float, float, float] = (0.1, 0.1, 0.1, 1.0)


class Engine3D:
    """Диспетчер 3D-движка Emporium на базе Panda3D.

    Управляет сценой, камерой, рендерером и всеми 3D-элементами проекта.
    """

    def __init__(self, settings: Engine3DSettings | None = None) -> None:
        self.settings = settings or Engine3DSettings()
        self.scene: Scene | None = None
        self.renderer: Renderer | None = None
        self.models: dict[str, Model3D] = {}
        self.initialized = False
        self._task_added = False

    def initialize(self, width: int | None = None, height: int | None = None) -> None:
        if width is not None:
            self.settings.width = width
        if height is not None:
            self.settings.height = height
        self.scene = Scene(name="emporium_scene")
        self.scene.background_color = self.settings.clear_color
        backend: Optional[Panda3DBackend] = Panda3DBackend() if self.settings.backend == "panda3d" else None
        self.renderer = Renderer(backend=backend, width=self.settings.width, height=self.settings.height)
        self.renderer.initialize(self.settings.width, self.settings.height)
        self.renderer.set_clear_color(*self.settings.clear_color)
        self.renderer.vsync = self.settings.vsync
        self.initialized = True

    def create_camera(self, name: str = "main_camera") -> Camera:
        if self.scene is None:
            raise RuntimeError("Engine3D not initialized")
        camera = Camera(name=name)
        camera.set_perspective(
            self.settings.fov_y,
            self.settings.width / self.settings.height,
            self.settings.near,
            self.settings.far,
        )
        camera.local_position = Vector3(0, -12, 6)
        camera.look_at(Vector3(0, 0, 0))
        self.scene.set_active_camera(camera)
        return camera

    def add_model(self, model: Model3D) -> None:
        if self.scene is None:
            raise RuntimeError("Engine3D not initialized")
        self.models[model.name] = model
        self.scene.add_child(model)

    def remove_model(self, name: str) -> None:
        model = self.models.pop(name, None)
        if model is not None and self.scene is not None:
            self.scene.remove_child(model)

    def get_model(self, name: str) -> Optional[Model3D]:
        return self.models.get(name)

    def add_light(self, light: Light) -> None:
        if self.scene is None:
            raise RuntimeError("Engine3D not initialized")
        self.scene.add_light(light)

    def add_directional_light(self, name: str = "sun", color: tuple[float, float, float, float] = (1, 1, 1, 1),
                              position: Vector3 = Vector3(10, 10, 10)) -> DirectionalLight:
        light = DirectionalLight(name=name)
        light.color = LightColor(r=color[0], g=color[1], b=color[2], intensity=color[3])
        light.local_position = position
        self.add_light(light)
        return light

    def add_point_light(self, name: str = "point", color: tuple[float, float, float, float] = (1, 1, 1, 1),
                        position: Vector3 = Vector3(0, 0, 5), radius: float = 10.0) -> PointLight:
        light = PointLight(name=name, radius=radius)
        light.color = LightColor(r=color[0], g=color[1], b=color[2], intensity=color[3])
        light.local_position = position
        self.add_light(light)
        return light

    def add_spot_light(self, name: str = "spot", color: tuple[float, float, float, float] = (1, 1, 1, 1),
                       position: Vector3 = Vector3(0, 10, 10), target: Vector3 = Vector3(0, 0, 0),
                       inner_angle: float = 30.0, outer_angle: float = 45.0) -> SpotLight:
        light = SpotLight(name=name, inner_angle=inner_angle, outer_angle=outer_angle)
        light.color = LightColor(r=color[0], g=color[1], b=color[2], intensity=color[3])
        light.local_position = position
        light.look_at(target)
        self.add_light(light)
        return light

    def register_material(self, name: str, material: Material) -> None:
        MaterialRegistry.register(name, material)

    def get_material(self, name: str) -> Material:
        return MaterialRegistry.get(name)

    def update(self, dt: float) -> None:
        if self.scene is not None:
            self.scene.update(dt)

    def render(self) -> None:
        if self.scene is None or self.renderer is None:
            raise RuntimeError("Engine3D not initialized")
        if self.scene.active_camera is None:
            return
        self.renderer.begin_frame()
        self.renderer.render_scene(self.scene, self.scene.active_camera)
        self.renderer.end_frame()

    def resize(self, width: int, height: int) -> None:
        self.settings.width = width
        self.settings.height = height
        if self.renderer is not None:
            self.renderer.resize(width, height)
        if self.scene is not None and self.scene.active_camera is not None:
            self.scene.active_camera.resize(width, height)

    def shutdown(self) -> None:
        if self.renderer is not None:
            self.renderer.shutdown()
        self.renderer = None
        self.scene = None
        self.models.clear()
        self.initialized = False

    def enable_shadows(self, enabled: bool = True) -> None:
        self.settings.shadows = enabled

    def __repr__(self) -> str:
        return f"Engine3D(initialized={self.initialized}, models={len(self.models)}, backend={self.settings.backend})"
