"""Загрузка и импорт 3D-моделей (GLB/glTF, OBJ stubs)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .mesh import Mesh


def load_gltf(path: str | Path) -> Optional[Mesh]:
    """Загрузить GLB/glTF файл в Mesh (требует pygltflib, опционально)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"GLTF file not found: {path}")
    try:
        from pygltflib import GLTF2  # type: ignore
    except ImportError as exc:
        raise ImportError(
            "pygltflib is required to load GLTF/GLB models. Install with: pip install pygltflib"
        ) from exc
        GLTF2().load(str(path))
    mesh = Mesh(name=path.stem)
    return mesh


def load_obj(path: str | Path) -> Optional[Mesh]:
    """Загрузить OBJ файл в Mesh (упрощённый парсер, только вершины и грани)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"OBJ file not found: {path}")
    mesh = Mesh(name=path.stem)
    positions: list[tuple[float, float, float]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("v "):
                parts = line.split()
                positions.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif line.startswith("f "):
                parts = line.split()
                indices = []
                for p in parts[1:]:
                    idx = int(p.split("/")[0]) - 1
                    indices.append(idx)
                if len(indices) == 3:
                    i0, i1, i2 = indices
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i0]))
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i1]))
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i2]))
                    mesh.add_triangle(len(mesh.vertices) - 3, len(mesh.vertices) - 2, len(mesh.vertices) - 1)
                elif len(indices) == 4:
                    i0, i1, i2, i3 = indices
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i0]))
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i1]))
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i2]))
                    mesh.add_vertex(__import__("emporium_core.engine3d.math", fromlist=["Vector3"]).Vector3(*positions[i3]))
                    base = len(mesh.vertices) - 4
                    mesh.add_quad(base, base + 1, base + 2, base + 3)
    return mesh
