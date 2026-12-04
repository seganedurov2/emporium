"""Модель 3D — узел сцены с прикреплённым мешем и материалом."""

from __future__ import annotations

from .mesh import Mesh
from .node import Node3D


class Model3D(Node3D):
    """3D-модель: меш + материал + узел сцены."""

    def __init__(self, name: str = "model", mesh: Mesh | None = None, material: str = "default") -> None:
        super().__init__(name=name)
        self.mesh = mesh
        self.material = material
        self.cast_shadows = True
        self.receive_shadows = True
        self.layer = 0

    def set_mesh(self, mesh: Mesh) -> Model3D:
        self.mesh = mesh
        return self

    def set_material(self, material: str) -> Model3D:
        self.material = material
        return self

    def render(self, renderer) -> None:
        if self.mesh is None or not self.visible or not self.enabled:
            return
        renderer.render_mesh(self.mesh, self.world_matrix, self.material)

    def __repr__(self) -> str:
        return f"Model3D({self.name!r}, mesh={self.mesh is not None}, material={self.material!r})"
