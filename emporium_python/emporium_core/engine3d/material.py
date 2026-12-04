"""Материалы 3D — цвета, текстуры, шейдерные параметры."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Material:
    """Материал 3D-объекта (PBR-подобный, упрощённый)."""

    name: str = "default"
    albedo: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    metallic: float = 0.0
    roughness: float = 1.0
    ao: float = 1.0
    emissive: tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive_intensity: float = 0.0
    tiling: tuple[float, float] = (1.0, 1.0)
    offset: tuple[float, float] = (0.0, 0.0)
    texture_albedo: str | None = None
    texture_normal: str | None = None
    texture_metallic_roughness: str | None = None
    texture_ao: str | None = None
    texture_emissive: str | None = None
    double_sided: bool = False
    wireframe: bool = False
    transparent: bool = False
    alpha_cutoff: float = 0.5

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "albedo": self.albedo,
            "metallic": self.metallic,
            "roughness": self.roughness,
            "ao": self.ao,
            "emissive": self.emissive,
            "emissive_intensity": self.emissive_intensity,
            "tiling": self.tiling,
            "offset": self.offset,
            "texture_albedo": self.texture_albedo,
            "texture_normal": self.texture_normal,
            "texture_metallic_roughness": self.texture_metallic_roughness,
            "texture_ao": self.texture_ao,
            "texture_emissive": self.texture_emissive,
            "double_sided": self.double_sided,
            "wireframe": self.wireframe,
            "transparent": self.transparent,
            "alpha_cutoff": self.alpha_cutoff,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Material:
        return cls(
            name=data.get("name", "default"),
            albedo=tuple(data.get("albedo", (1.0, 1.0, 1.0, 1.0))),
            metallic=data.get("metallic", 0.0),
            roughness=data.get("roughness", 1.0),
            ao=data.get("ao", 1.0),
            emissive=tuple(data.get("emissive", (0.0, 0.0, 0.0))),
            emissive_intensity=data.get("emissive_intensity", 0.0),
            tiling=tuple(data.get("tiling", (1.0, 1.0))),
            offset=tuple(data.get("offset", (0.0, 0.0))),
            texture_albedo=data.get("texture_albedo"),
            texture_normal=data.get("texture_normal"),
            texture_metallic_roughness=data.get("texture_metallic_roughness"),
            texture_ao=data.get("texture_ao"),
            texture_emissive=data.get("texture_emissive"),
            double_sided=data.get("double_sided", False),
            wireframe=data.get("wireframe", False),
            transparent=data.get("transparent", False),
            alpha_cutoff=data.get("alpha_cutoff", 0.5),
        )
