"""Камера 3D — перспективная и ортографическая, управление и проекция."""

from __future__ import annotations

from .math import Matrix4, Quaternion, Vector3
from .node import Node3D


class Camera(Node3D):
    """Камера с полем зрения, соотношением сторон, ближней и дальней плоскостями отсечения."""

    def __init__(self, name: str = "camera") -> None:
        super().__init__(name=name)
        self.fov_y = 60.0
        self.aspect = 16.0 / 9.0
        self.near = 0.1
        self.far = 1000.0
        self.orthographic = False
        self.ortho_size = 10.0
        self._projection_dirty = True
        self._projection_matrix = Matrix4.identity()
        self._view_matrix = Matrix4.identity()
        self._view_dirty = True

    @property
    def projection_matrix(self) -> Matrix4:
        if self._projection_dirty:
            if self.orthographic:
                h = self.ortho_size
                w = h * self.aspect
                self._projection_matrix = Matrix4.orthographic(-w, w, -h, h, self.near, self.far)
            else:
                self._projection_matrix = Matrix4.perspective(
                    math_radians(self.fov_y), self.aspect, self.near, self.far
                )
            self._projection_dirty = False
        return self._projection_matrix

    @property
    def view_matrix(self) -> Matrix4:
        if self._view_dirty:
            self._view_matrix = Matrix4.look_at(self.world_position, self.world_position + self.forward, self.up)
            self._view_dirty = False
        return self._view_matrix

    @property
    def forward(self) -> Vector3:
        return self.local_rotation.rotate_vector(Vector3.unit_z())

    @property
    def up(self) -> Vector3:
        return self.local_rotation.rotate_vector(Vector3.unit_y())

    @property
    def right(self) -> Vector3:
        return self.local_rotation.rotate_vector(Vector3.unit_x())

    def look_at(self, target: Vector3, up: Vector3 = Vector3.unit_y()) -> Camera:
        self.local_rotation = Quaternion.from_axis_angle(
            self.right.cross(up).normalized(), 0.0
        )
        direction = (target - self.world_position).normalized()
        yaw = math_atan2(direction.x, direction.z)
        pitch = -math_asin(direction.y)
        self.local_rotation = Quaternion.from_euler(pitch, yaw, 0.0)
        self._mark_dirty()
        return self

    def move_forward(self, amount: float) -> Camera:
        self.local_position += self.forward * amount
        self._mark_dirty()
        return self

    def move_right(self, amount: float) -> Camera:
        self.local_position += self.right * amount
        self._mark_dirty()
        return self

    def move_up(self, amount: float) -> Camera:
        self.local_position += self.up * amount
        self._mark_dirty()
        return self

    def yaw(self, angle: float) -> Camera:
        self.rotate(Quaternion.from_axis_angle(Vector3.unit_y(), angle), local=False)
        return self

    def pitch(self, angle: float) -> Camera:
        self.rotate(Quaternion.from_axis_angle(Vector3.unit_x(), angle), local=True)
        return self

    def roll(self, angle: float) -> Camera:
        self.rotate(Quaternion.from_axis_angle(Vector3.unit_z(), angle), local=True)
        return self

    def set_perspective(self, fov_y: float, aspect: float, near: float, far: float) -> Camera:
        self.fov_y = fov_y
        self.aspect = aspect
        self.near = near
        self.far = far
        self.orthographic = False
        self._projection_dirty = True
        return self

    def set_orthographic(self, size: float, aspect: float, near: float, far: float) -> Camera:
        self.ortho_size = size
        self.aspect = aspect
        self.near = near
        self.far = far
        self.orthographic = True
        self._projection_dirty = True
        return self

    def resize(self, width: int, height: int) -> Camera:
        if height == 0:
            height = 1
        self.aspect = width / height
        self._projection_dirty = True
        return self

    def view_projection_matrix(self) -> Matrix4:
        return self.projection_matrix * self.view_matrix

    def _mark_dirty(self) -> None:
        self._view_dirty = True
        super()._mark_dirty()


def math_radians(degrees: float) -> float:
    return degrees * __import__("math").pi / 180.0


def math_atan2(y: float, x: float) -> float:
    return __import__("math").atan2(y, x)


def math_asin(value: float) -> float:
    return __import__("math").asin(max(-1.0, min(1.0, value)))
