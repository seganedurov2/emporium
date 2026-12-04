"""Источники света 3D."""

from __future__ import annotations

from dataclasses import dataclass

from .node import Node3D


@dataclass
class LightColor:
    """Цвет и интенсивность света."""
    r: float = 1.0
    g: float = 1.0
    b: float = 1.0
    intensity: float = 1.0

    def to_tuple(self) -> tuple[float, float, float, float]:
        return (self.r, self.g, self.b, self.intensity)


class Light(Node3D):
    """Базовый класс источника света."""

    def __init__(self, name: str = "light", color: LightColor | None = None) -> None:
        super().__init__(name=name)
        self.color = color or LightColor()
        self.enabled = True
        self.cast_shadows = False
        self.shadow_map_size = 1024

    @property
    def light_type(self) -> str:
        return "base"

    def __repr__(self) -> str:
        return f"Light({self.name!r}, type={self.light_type!r}, enabled={self.enabled})"


class DirectionalLight(Light):
    """Направленный свет (солнце, луна)."""

    def __init__(self, name: str = "directional_light", color: LightColor | None = None) -> None:
        super().__init__(name=name, color=color)

    @property
    def light_type(self) -> str:
        return "directional"


class PointLight(Light):
    """Точечный свет (лампочка, факел)."""

    def __init__(
        self,
        name: str = "point_light",
        color: LightColor | None = None,
        radius: float = 10.0,
    ) -> None:
        super().__init__(name=name, color=color)
        self.radius = radius
        self.constant = 1.0
        self.linear = 0.09
        self.quadratic = 0.032

    @property
    def light_type(self) -> str:
        return "point"


class SpotLight(Light):
    """Прожектор (фонарик, освещение сцены)."""

    def __init__(
        self,
        name: str = "spot_light",
        color: LightColor | None = None,
        radius: float = 10.0,
        inner_angle: float = 30.0,
        outer_angle: float = 45.0,
    ) -> None:
        super().__init__(name=name, color=color)
        self.radius = radius
        self.inner_angle = inner_angle
        self.outer_angle = outer_angle

    @property
    def light_type(self) -> str:
        return "spot"
