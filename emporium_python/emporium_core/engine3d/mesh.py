"""Меши и геометрия 3D — примитивы, вершинные буферы, загрузка моделей."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Self

from .math import Vector3


@dataclass
class Vertex:
    """Одна вершина меша."""
    position: Vector3 = field(default_factory=Vector3.zero)
    normal: Vector3 = field(default_factory=Vector3.unit_y)
    uv: tuple[float, float] = (0.0, 0.0)
    color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)


@dataclass
class SubMesh:
    """Подсеть меша с собственным материалом."""
    name: str
    material: str = "default"
    indices: list[int] = field(default_factory=list)
    vertex_offset: int = 0
    index_offset: int = 0


class Mesh:
    """3D-меш: вершины, индексы, подмеши, границы."""

    def __init__(self, name: str = "mesh") -> None:
        self.name = name
        self.vertices: list[Vertex] = []
        self.indices: list[int] = []
        self.submeshes: list[SubMesh] = []
        self.bounds_min = Vector3(0.0, 0.0, 0.0)
        self.bounds_max = Vector3(0.0, 0.0, 0.0)
        self.bounds_center = Vector3.zero()
        self.bounds_radius = 0.0

    def add_vertex(self, vertex: Vertex) -> int:
        self.vertices.append(vertex)
        self._update_bounds(vertex.position)
        return len(self.vertices) - 1

    def add_triangle(self, i0: int, i1: int, i2: int, submesh: str = "default") -> None:
        self.indices.extend([i0, i1, i2])
        sm = self._get_submesh(submesh)
        sm.index_offset = len(self.indices)
        sm.indices.extend([i0, i1, i2])

    def add_quad(self, i0: int, i1: int, i2: int, i3: int, submesh: str = "default") -> None:
        self.add_triangle(i0, i1, i2, submesh)
        self.add_triangle(i2, i3, i0, submesh)

    def _get_submesh(self, name: str) -> SubMesh:
        for sm in self.submeshes:
            if sm.name == name:
                return sm
        sm = SubMesh(name=name)
        self.submeshes.append(sm)
        return sm

    def _update_bounds(self, position: Vector3) -> None:
        if not self.vertices:
            self.bounds_min = position
            self.bounds_max = position
        else:
            self.bounds_min = Vector3(
                min(self.bounds_min.x, position.x),
                min(self.bounds_min.y, position.y),
                min(self.bounds_min.z, position.z),
            )
            self.bounds_max = Vector3(
                max(self.bounds_max.x, position.x),
                max(self.bounds_max.y, position.y),
                max(self.bounds_max.z, position.z),
            )
        self.bounds_center = (self.bounds_min + self.bounds_max) * 0.5
        diagonal = (self.bounds_max - self.bounds_min)
        self.bounds_radius = diagonal.length() * 0.5

    def clear(self) -> Self:
        self.vertices.clear()
        self.indices.clear()
        self.submeshes.clear()
        self.bounds_min = Vector3.zero()
        self.bounds_max = Vector3.zero()
        self.bounds_center = Vector3.zero()
        self.bounds_radius = 0.0
        return self

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "vertex_count": len(self.vertices),
            "index_count": len(self.indices),
            "submesh_count": len(self.submeshes),
            "bounds": {
                "min": self.bounds_min.to_list(),
                "max": self.bounds_max.to_list(),
                "center": self.bounds_center.to_list(),
                "radius": self.bounds_radius,
            },
        }

    @classmethod
    def cube(cls, size: Vector3 | None = None, name: str = "cube") -> Self:
        s = size or Vector3.one()
        hx, hy, hz = s.x * 0.5, s.y * 0.5, s.z * 0.5
        mesh = cls(name=name)
        v = [
            Vertex(Vector3(-hx, -hy, -hz)),  # 0
            Vertex(Vector3(hx, -hy, -hz)),   # 1
            Vertex(Vector3(hx, hy, -hz)),    # 2
            Vertex(Vector3(-hx, hy, -hz)),   # 3
            Vertex(Vector3(-hx, -hy, hz)),   # 4
            Vertex(Vector3(hx, -hy, hz)),    # 5
            Vertex(Vector3(hx, hy, hz)),     # 6
            Vertex(Vector3(-hx, hy, hz)),    # 7
        ]
        for vertex in v:
            mesh.add_vertex(vertex)
        faces = [
            (0, 1, 2, 3),   # back
            (4, 5, 6, 7),   # front
            (0, 4, 7, 3),   # left
            (1, 5, 6, 2),   # right
            (0, 1, 5, 4),   # bottom
            (3, 2, 6, 7),   # top
        ]
        for i0, i1, i2, i3 in faces:
            mesh.add_quad(i0, i1, i2, i3)
        return mesh

    @classmethod
    def sphere(cls, radius: float = 1.0, segments: int = 16, rings: int = 16, name: str = "sphere") -> Self:
        mesh = cls(name=name)
        vertices: list[Vector3] = []
        for ring in range(rings + 1):
            phi = math.pi * ring / rings
            for segment in range(segments + 1):
                theta = 2.0 * math.pi * segment / segments
                x = radius * math.sin(phi) * math.cos(theta)
                y = radius * math.cos(phi)
                z = radius * math.sin(phi) * math.sin(theta)
                vertices.append(Vector3(x, y, z))
        for vertex in vertices:
            mesh.add_vertex(Vertex(vertex))
        width = segments + 1
        for ring in range(rings):
            for segment in range(segments):
                i0 = ring * width + segment
                i1 = i0 + 1
                i2 = (ring + 1) * width + segment
                i3 = i2 + 1
                mesh.add_quad(i0, i1, i3, i2)
        return mesh

    @classmethod
    def plane(cls, size: float = 1.0, name: str = "plane") -> Self:
        mesh = cls(name=name)
        h = size * 0.5
        v = [
            Vertex(Vector3(-h, 0.0, -h)),
            Vertex(Vector3(h, 0.0, -h)),
            Vertex(Vector3(h, 0.0, h)),
            Vertex(Vector3(-h, 0.0, h)),
        ]
        for vertex in v:
            mesh.add_vertex(vertex)
        mesh.add_quad(0, 1, 2, 3)
        return mesh

    @classmethod
    def cylinder(cls, radius: float = 1.0, height: float = 1.0, segments: int = 16, name: str = "cylinder") -> Self:
        mesh = cls(name=name)
        vertices: list[Vector3] = []
        for i in range(segments + 1):
            angle = 2.0 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            vertices.append(Vector3(x, -height * 0.5, z))
            vertices.append(Vector3(x, height * 0.5, z))
        for vertex in vertices:
            mesh.add_vertex(Vertex(vertex))
        for i in range(segments):
            i0 = i * 2
            i1 = i0 + 1
            i2 = ((i + 1) % segments) * 2
            i3 = i2 + 1
            mesh.add_quad(i0, i1, i3, i2)
        return mesh

    def __repr__(self) -> str:
        return f"Mesh({self.name!r}, vertices={len(self.vertices)}, indices={len(self.indices)})"
