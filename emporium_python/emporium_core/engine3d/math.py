"""Базовая линейная алгебра для 3D: Vector3, Matrix4, Quaternion."""

from __future__ import annotations

import math
from typing import Self


class Vector3:
    """Трёхмерный вектор с поддержкой арифметических операций."""

    __slots__ = ("x", "y", "z")

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    @classmethod
    def zero(cls) -> Self:
        return cls(0.0, 0.0, 0.0)

    @classmethod
    def one(cls) -> Self:
        return cls(1.0, 1.0, 1.0)

    @classmethod
    def unit_x(cls) -> Self:
        return cls(1.0, 0.0, 0.0)

    @classmethod
    def unit_y(cls) -> Self:
        return cls(0.0, 1.0, 0.0)

    @classmethod
    def unit_z(cls) -> Self:
        return cls(0.0, 0.0, 1.0)

    @classmethod
    def from_list(cls, values: list[float] | tuple[float, float, float]) -> Self:
        return cls(float(values[0]), float(values[1]), float(values[2]))

    def __add__(self, other: Self) -> Self:
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Self) -> Self:
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> Self:
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: float) -> Self:
        return self * scalar

    def __truediv__(self, scalar: float) -> Self:
        if scalar == 0.0:
            raise ZeroDivisionError("division by zero in Vector3")
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)

    def __neg__(self) -> Self:
        return Vector3(-self.x, -self.y, -self.z)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector3):
            return NotImplemented
        return self.x == other.x and self.y == other.y and self.z == other.z

    def __repr__(self) -> str:
        return f"Vector3({self.x!r}, {self.y!r}, {self.z!r})"

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def dot(self, other: Self) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: Self) -> Self:
        return Vector3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y + self.z * self.z

    def normalized(self) -> Self:
        length = self.length()
        if length == 0.0:
            return Vector3.zero()
        return self / length

    def normalize(self) -> Self:
        length = self.length()
        if length == 0.0:
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
        else:
            self.x /= length
            self.y /= length
            self.z /= length
        return self

    def distance_to(self, other: Self) -> float:
        return (self - other).length()

    def distance_squared_to(self, other: Self) -> float:
        return (self - other).length_squared()

    def lerp(self, other: Self, t: float) -> Self:
        return self + (other - self) * t

    def to_list(self) -> list[float]:
        return [self.x, self.y, self.z]


class Quaternion:
    """Кватернион для представления вращения в 3D."""

    __slots__ = ("x", "y", "z", "w")

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, w: float = 1.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)
        self.w = float(w)

    @classmethod
    def identity(cls) -> Self:
        return cls(0.0, 0.0, 0.0, 1.0)

    @classmethod
    def from_euler(cls, roll: float, pitch: float, yaw: float) -> Self:
        cr = math.cos(roll * 0.5)
        sr = math.sin(roll * 0.5)
        cp = math.cos(pitch * 0.5)
        sp = math.sin(pitch * 0.5)
        cy = math.cos(yaw * 0.5)
        sy = math.sin(yaw * 0.5)
        return cls(
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy,
            cr * cp * cy + sr * sp * sy,
        )

    @classmethod
    def from_axis_angle(cls, axis: Vector3, angle: float) -> Self:
        axis = axis.normalized()
        half = angle * 0.5
        s = math.sin(half)
        return cls(axis.x * s, axis.y * s, axis.z * s, math.cos(half))

    def __mul__(self, other: Self) -> Self:
        return Quaternion(
            self.w * other.x + self.x * other.w + self.y * other.z - self.z * other.y,
            self.w * other.y - self.x * other.z + self.y * other.w + self.z * other.x,
            self.w * other.z + self.x * other.y - self.y * other.x + self.z * other.w,
            self.w * other.w - self.x * other.x - self.y * other.y - self.z * other.z,
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Quaternion):
            return NotImplemented
        return (self.x, self.y, self.z, self.w) == (other.x, other.y, other.z, other.w)

    def __repr__(self) -> str:
        return f"Quaternion({self.x!r}, {self.y!r}, {self.z!r}, {self.w!r})"

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z + self.w * self.w)

    def normalized(self) -> Self:
        length = self.length()
        if length == 0.0:
            return Quaternion.identity()
        return Quaternion(self.x / length, self.y / length, self.z / length, self.w / length)

    def normalize(self) -> Self:
        length = self.length()
        if length == 0.0:
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.w = 1.0
        else:
            self.x /= length
            self.y /= length
            self.z /= length
            self.w /= length
        return self

    def conjugate(self) -> Self:
        return Quaternion(-self.x, -self.y, -self.z, self.w)

    def to_matrix(self) -> Matrix4:
        x, y, z, w = self.x, self.y, self.z, self.w
        xx, yy, zz = x * x, y * y, z * z
        xy, xz, xw = x * y, x * z, x * w
        yz, yw, zw = y * z, y * w, z * w
        return Matrix4(
            1.0 - 2.0 * (yy + zz), 2.0 * (xy - zw), 2.0 * (xz + yw), 0.0,
            2.0 * (xy + zw), 1.0 - 2.0 * (xx + zz), 2.0 * (yz - xw), 0.0,
            2.0 * (xz - yw), 2.0 * (yz + xw), 1.0 - 2.0 * (xx + yy), 0.0,
            0.0, 0.0, 0.0, 1.0,
        )

    def rotate_vector(self, v: Vector3) -> Self:
        q = self * Quaternion(v.x, v.y, v.z, 0.0) * self.conjugate()
        return Vector3(q.x, q.y, q.z)

    def to_euler(self) -> tuple[float, float, float]:
        sqw = self.w * self.w
        sqx = self.x * self.x
        sqy = self.y * self.y
        sqz = self.z * self.z
        unit = sqx + sqy + sqz + sqw
        test = self.x * self.w - self.y * self.z
        if test > 0.4995 * unit:
            yaw = 2.0 * math.atan2(self.x, self.w)
            pitch = math.pi / 2.0
            roll = 0.0
        elif test < -0.4995 * unit:
            yaw = -2.0 * math.atan2(self.x, self.w)
            pitch = -math.pi / 2.0
            roll = 0.0
        else:
            yaw = math.atan2(2.0 * self.x * self.w + 2.0 * self.y * self.z, 1.0 - 2.0 * (self.x * self.x + self.z * self.z))
            pitch = math.asin(2.0 * (self.x * self.y - self.z * self.w))
            roll = math.atan2(2.0 * self.x * self.y + 2.0 * self.z * self.w, 1.0 - 2.0 * (self.y * self.y + self.z * self.z))
        return roll, pitch, yaw


class Matrix4:
    """Четырёхмерная матрица 4x4 (column-major порядок, 16 элементов)."""

    __slots__ = ("m",)

    def __init__(self, *args: float) -> None:
        if len(args) == 16:
            self.m = list(args)
        elif len(args) == 1 and isinstance(args[0], (list, tuple)) and len(args[0]) == 16:
            self.m = list(args[0])
        else:
            self.m = self._identity()

    @classmethod
    def _identity(cls) -> list[float]:
        return [1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                0.0, 0.0, 0.0, 1.0]

    @classmethod
    def identity(cls) -> Self:
        return cls(*cls._identity())

    @classmethod
    def translation(cls, position: Vector3) -> Self:
        return cls(
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            position.x, position.y, position.z, 1.0,
        )

    @classmethod
    def scale(cls, s: Vector3) -> Self:
        return cls(
            s.x, 0.0, 0.0, 0.0,
            0.0, s.y, 0.0, 0.0,
            0.0, 0.0, s.z, 0.0,
            0.0, 0.0, 0.0, 1.0,
        )

    @classmethod
    def rotation(cls, q: Quaternion) -> Self:
        return q.to_matrix()

    @classmethod
    def perspective(cls, fov_y: float, aspect: float, near: float, far: float) -> Self:
        f = 1.0 / math.tan(fov_y * 0.5)
        nf = 1.0 / (near - far)
        return cls(
            f / aspect, 0.0, 0.0, 0.0,
            0.0, f, 0.0, 0.0,
            0.0, 0.0, (far + near) * nf, -1.0,
            0.0, 0.0, 2.0 * far * near * nf, 0.0,
        )

    @classmethod
    def orthographic(cls, left: float, right: float, bottom: float, top: float, near: float, far: float) -> Self:
        rl = 1.0 / (right - left)
        tb = 1.0 / (top - bottom)
        fn = 1.0 / (far - near)
        return cls(
            2.0 * rl, 0.0, 0.0, 0.0,
            0.0, 2.0 * tb, 0.0, 0.0,
            0.0, 0.0, -2.0 * fn, 0.0,
            -(right + left) * rl, -(top + bottom) * tb, -(far + near) * fn, 1.0,
        )

    @classmethod
    def look_at(cls, eye: Vector3, target: Vector3, up: Vector3) -> Self:
        z = (eye - target).normalized()
        x = up.cross(z).normalized()
        y = z.cross(x)
        return cls(
            x.x, y.x, z.x, 0.0,
            x.y, y.y, z.y, 0.0,
            x.z, y.z, z.z, 0.0,
            -x.dot(eye), -y.dot(eye), -z.dot(eye), 1.0,
        )

    def __mul__(self, other: Self) -> Self:
        a = self.m
        b = other.m
        return Matrix4(
            a[0] * b[0] + a[4] * b[1] + a[8] * b[2] + a[12] * b[3],
            a[1] * b[0] + a[5] * b[1] + a[9] * b[2] + a[13] * b[3],
            a[2] * b[0] + a[6] * b[1] + a[10] * b[2] + a[14] * b[3],
            a[3] * b[0] + a[7] * b[1] + a[11] * b[2] + a[15] * b[3],
            a[0] * b[4] + a[4] * b[5] + a[8] * b[6] + a[12] * b[7],
            a[1] * b[4] + a[5] * b[5] + a[9] * b[6] + a[13] * b[7],
            a[2] * b[4] + a[6] * b[5] + a[10] * b[6] + a[14] * b[7],
            a[3] * b[4] + a[7] * b[5] + a[11] * b[6] + a[15] * b[7],
            a[0] * b[8] + a[4] * b[9] + a[8] * b[10] + a[12] * b[11],
            a[1] * b[8] + a[5] * b[9] + a[9] * b[10] + a[13] * b[11],
            a[2] * b[8] + a[6] * b[9] + a[10] * b[10] + a[14] * b[11],
            a[3] * b[8] + a[7] * b[9] + a[11] * b[10] + a[15] * b[11],
            a[0] * b[12] + a[4] * b[13] + a[8] * b[14] + a[12] * b[15],
            a[1] * b[12] + a[5] * b[13] + a[9] * b[14] + a[13] * b[15],
            a[2] * b[12] + a[6] * b[13] + a[10] * b[14] + a[14] * b[15],
            a[3] * b[12] + a[7] * b[13] + a[11] * b[14] + a[15] * b[15],
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Matrix4):
            return NotImplemented
        return self.m == other.m

    def __repr__(self) -> str:
        rows = [self.m[i:i + 4] for i in range(0, 16, 4)]
        return f"Matrix4({rows!r})"

    def transform_vector(self, v: Vector3) -> Vector3:
        m = self.m
        x = v.x * m[0] + v.y * m[4] + v.z * m[8] + m[12]
        y = v.x * m[1] + v.y * m[5] + v.z * m[9] + m[13]
        z = v.x * m[2] + v.y * m[6] + v.z * m[10] + m[14]
        w = v.x * m[3] + v.y * m[7] + v.z * m[11] + m[15]
        if w != 0.0 and w != 1.0:
            x /= w
            y /= w
            z /= w
        return Vector3(x, y, z)

    def transpose(self) -> Self:
        m = self.m
        return Matrix4(
            m[0], m[4], m[8], m[12],
            m[1], m[5], m[9], m[13],
            m[2], m[6], m[10], m[14],
            m[3], m[7], m[11], m[15],
        )

    def to_list(self) -> list[float]:
        return list(self.m)
