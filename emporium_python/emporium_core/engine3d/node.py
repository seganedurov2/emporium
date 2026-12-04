"""Узел сцены (Node3D) — базовый элемент иерархии 3D-объектов."""

from __future__ import annotations

import math
import uuid
from typing import Self

from .math import Matrix4, Quaternion, Vector3


class Node3D:
    """Узел 3D-сцены с локальным и мировым преобразованием, поддержкой родителей и детей."""

    def __init__(self, name: str | None = None) -> None:
        self.name = name or f"node_{uuid.uuid4().hex[:8]}"
        self.parent: Node3D | None = None
        self.children: list[Node3D] = []
        self.local_position = Vector3.zero()
        self.local_rotation = Quaternion.identity()
        self.local_scale = Vector3.one()
        self._world_matrix_dirty = True
        self._world_matrix = Matrix4.identity()
        self.enabled = True
        self.visible = True
        self.tags: set[str] = set()

    def add_child(self, child: Node3D) -> Self:
        if child.parent is not None:
            child.parent.remove_child(child)
        child.parent = self
        self.children.append(child)
        self._mark_dirty()
        return self

    def remove_child(self, child: Node3D) -> Self:
        if child in self.children:
            self.children.remove(child)
            child.parent = None
            self._mark_dirty()
        return self

    def _mark_dirty(self) -> None:
        self._world_matrix_dirty = True
        for child in self.children:
            child._mark_dirty()

    @property
    def world_matrix(self) -> Matrix4:
        if self._world_matrix_dirty:
            local = (
                Matrix4.translation(self.local_position)
                * Matrix4.rotation(self.local_rotation)
                * Matrix4.scale(self.local_scale)
            )
            if self.parent is not None:
                self._world_matrix = self.parent.world_matrix * local
            else:
                self._world_matrix = local
            self._world_matrix_dirty = False
        return self._world_matrix

    @property
    def world_position(self) -> Vector3:
        m = self.world_matrix
        return Vector3(m.m[12], m.m[13], m.m[14])

    @property
    def world_rotation(self) -> Quaternion:
        m = self.world_matrix
        m00, m01, m02 = m.m[0], m.m[1], m.m[2]
        m10, m11, m12 = m.m[4], m.m[5], m.m[6]
        m20, m21, m22 = m.m[8], m.m[9], m.m[10]
        trace = m00 + m11 + m22
        if trace > 0.0:
            s = math.sqrt(trace + 1.0) * 2.0
            w = 0.25 * s
            x = (m21 - m12) / s
            y = (m02 - m20) / s
            z = (m10 - m01) / s
        elif (m00 > m11) and (m00 > m22):
            s = math.sqrt(1.0 + m00 - m11 - m22) * 2.0
            w = (m21 - m12) / s
            x = 0.25 * s
            y = (m01 + m10) / s
            z = (m02 + m20) / s
        elif m11 > m22:
            s = math.sqrt(1.0 + m11 - m00 - m22) * 2.0
            w = (m02 - m20) / s
            x = (m01 + m10) / s
            y = 0.25 * s
            z = (m12 + m21) / s
        else:
            s = math.sqrt(1.0 + m22 - m00 - m11) * 2.0
            w = (m10 - m01) / s
            x = (m02 + m20) / s
            y = (m12 + m21) / s
            z = 0.25 * s
        return Quaternion(x, y, z, w).normalized()

    def look_at(self, target: Vector3, up: Vector3 = Vector3.unit_y()) -> Self:
        forward = (target - self.world_position).normalized()
        right = up.cross(forward).normalized()
        real_up = forward.cross(right)
        rot_matrix = Matrix4(
            right.x, right.y, right.z, 0.0,
            real_up.x, real_up.y, real_up.z, 0.0,
            -forward.x, -forward.y, -forward.z, 0.0,
            0.0, 0.0, 0.0, 1.0,
        )
        self.local_rotation = rot_matrix.transpose().to_list() and Quaternion()
        m = rot_matrix.transpose()
        trace = m.m[0] + m.m[5] + m.m[10]
        if trace > 0.0:
            s = math.sqrt(trace + 1.0) * 2.0
            w = 0.25 * s
            x = (m.m[9] - m.m[6]) / s
            y = (m.m[2] - m.m[8]) / s
            z = (m.m[4] - m.m[1]) / s
        elif (m.m[0] > m.m[5]) and (m.m[0] > m.m[10]):
            s = math.sqrt(1.0 + m.m[0] - m.m[5] - m.m[10]) * 2.0
            w = (m.m[9] - m.m[6]) / s
            x = 0.25 * s
            y = (m.m[1] + m.m[4]) / s
            z = (m.m[2] + m.m[8]) / s
        elif m.m[5] > m.m[10]:
            s = math.sqrt(1.0 + m.m[5] - m.m[0] - m.m[10]) * 2.0
            w = (m.m[2] - m.m[8]) / s
            x = (m.m[1] + m.m[4]) / s
            y = 0.25 * s
            z = (m.m[6] + m.m[9]) / s
        else:
            s = math.sqrt(1.0 + m.m[10] - m.m[0] - m.m[5]) * 2.0
            w = (m.m[4] - m.m[1]) / s
            x = (m.m[2] + m.m[8]) / s
            y = (m.m[6] + m.m[9]) / s
            z = 0.25 * s
        self.local_rotation = Quaternion(x, y, z, w).normalized()
        self._mark_dirty()
        return self

    def translate(self, delta: Vector3, local: bool = True) -> Self:
        if local:
            forward = self.local_rotation.rotate_vector(Vector3.unit_z())
            right = self.local_rotation.rotate_vector(Vector3.unit_x())
            up = self.local_rotation.rotate_vector(Vector3.unit_y())
            self.local_position += right * delta.x + up * delta.y + forward * delta.z
        else:
            self.local_position += delta
        self._mark_dirty()
        return self

    def rotate(self, q: Quaternion, local: bool = True) -> Self:
        if local:
            self.local_rotation = (q * self.local_rotation).normalized()
        else:
            self.local_rotation = (self.local_rotation * q).normalized()
        self._mark_dirty()
        return self

    def scale_by(self, s: Vector3) -> Self:
        self.local_scale = Vector3(self.local_scale.x * s.x, self.local_scale.y * s.y, self.local_scale.z * s.z)
        self._mark_dirty()
        return self

    def tag(self, tag: str) -> Self:
        self.tags.add(tag)
        return self

    def has_tag(self, tag: str) -> bool:
        return tag in self.tags

    def find_by_tag(self, tag: str) -> list[Self]:
        found: list[Node3D] = []
        if self.has_tag(tag):
            found.append(self)
        for child in self.children:
            found.extend(child.find_by_tag(tag))
        return found

    def find_by_name(self, name: str) -> Self | None:
        if self.name == name:
            return self
        for child in self.children:
            result = child.find_by_name(name)
            if result is not None:
                return result
        return None

    def traverse(self, callback) -> None:
        callback(self)
        for child in self.children:
            child.traverse(callback)

    def update(self, dt: float) -> None:
        for child in self.children:
            child.update(dt)

    def __repr__(self) -> str:
        return f"Node3D({self.name!r}, pos={self.local_position!r})"
