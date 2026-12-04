"""Рендерер 3D на базе Panda3D — основной бэкенд для Emporium."""

from __future__ import annotations

from typing import Optional

from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AntialiasAttrib,
    NodePath,
    PointLight as P3DPointLight,
    DirectionalLight as P3DDirectionalLight,
    AmbientLight as P3DAmbientLight,
    Spotlight as P3DSpotlight,
    TransparencyAttrib,
    Vec4,
    WindowProperties,
)

from .camera import Camera
from .light import DirectionalLight, Light, PointLight, SpotLight
from .material import Material
from .math import Quaternion
from .mesh import Mesh
from .model import Model3D
from .node import Node3D
from .renderer_protocol import RendererBackend
from .scene import Scene


class Renderer:
    """Рендерер с подключаемым бэкендом. По умолчанию используется Panda3D."""

    def __init__(self, backend: Optional[RendererBackend] = None, width: int = 1280, height: int = 720) -> None:
        self.backend = backend
        self.width = width
        self.height = height
        self.initialized = False
        self.clear_color = (0.1, 0.1, 0.1, 1.0)
        self.vsync = True
        self.frame_count = 0

    def initialize(self, width: int | None = None, height: int | None = None) -> None:
        if width is not None:
            self.width = width
        if height is not None:
            self.height = height
        if self.backend is not None:
            self.backend.initialize(self.width, self.height)
        self.initialized = True

    def begin_frame(self) -> None:
        if not self.initialized:
            raise RuntimeError("Renderer not initialized")
        if self.backend is not None:
            self.backend.begin_frame()

    def end_frame(self) -> None:
        if self.backend is not None:
            self.backend.end_frame()
        self.frame_count += 1

    def render_scene(self, scene: Scene, camera: Camera) -> None:
        if self.backend is not None:
            self.backend.render_scene(scene, camera)

    def resize(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        if self.backend is not None:
            self.backend.resize(width, height)

    def shutdown(self) -> None:
        if self.backend is not None:
            self.backend.shutdown()
        self.initialized = False

    def set_clear_color(self, r: float, g: float, b: float, a: float = 1.0) -> None:
        self.clear_color = (r, g, b, a)

    def __repr__(self) -> str:
        return f"Renderer({self.width}x{self.height}, initialized={self.initialized}, backend={self.backend is not None})"


class _PandaNodeWrapper:
    """Связывает engine3d Node3D с Panda3D NodePath."""

    def __init__(self, node: Node3D, node_path: NodePath) -> None:
        self.node = node
        self.node_path = node_path


class Panda3DBackend:
    """Бэкенд отрисовки на базе Panda3D. Рендерит сцену engine3d."""

    def __init__(self) -> None:
        self.showbase: Optional[ShowBase] = None
        self.render: Optional[NodePath] = None
        self.camera_node: Optional[NodePath] = None
        self.window = None
        self._wrappers: dict[int, _PandaNodeWrapper] = {}
        self._panda_lights: list[NodePath] = []
        self._panda_models: dict[int, NodePath] = {}

    def initialize(self, width: int, height: int) -> None:
        self.showbase = ShowBase(windowType="onscreen")
        props = WindowProperties()
        props.set_size(width, height)
        self.showbase.win.request_properties(props)
        self.window = self.showbase.win
        self.render = self.showbase.render
        self.camera_node = self.showbase.camera
        self.camera_node.set_pos(0, -10, 5)
        self.camera_node.look_at(0, 0, 0)
        self.render.set_antialias(AntialiasAttrib.M_auto)

    def begin_frame(self) -> None:
        if self.showbase is not None:
            self.showbase.taskMgr.step()

    def end_frame(self) -> None:
        pass

    def render_scene(self, scene: Scene, camera: Camera) -> None:
        if self.showbase is None:
            return
        self._sync_scene(scene)
        self._sync_camera(camera)
        self.showbase.graphicsEngine.render_frame()

    def _sync_scene(self, scene: Scene) -> None:
        """Синхронизирует узлы, меши и света engine3d с Panda3D."""
        # Узлы
        scene.traverse(self._sync_node)
        # Модели
        scene.traverse(self._sync_model)
        # Свет
        self._sync_lights(scene)

    def _sync_node(self, node: Node3D) -> None:
        if id(node) in self._wrappers:
            wrapper = self._wrappers[id(node)]
            np = wrapper.node_path
        else:
            parent_np = self.render
            if node.parent is not None and id(node.parent) in self._wrappers:
                parent_np = self._wrappers[id(node.parent)].node_path
            np = parent_np.attach_new_node(node.name)
            self._wrappers[id(node)] = _PandaNodeWrapper(node, np)

        wrapper = self._wrappers[id(node)]
        np = wrapper.node_path

        pos = node.local_position
        np.set_pos(pos.x, pos.y, pos.z)

        rot = node.local_rotation
        h, p, r = self._quat_to_hpr(rot)
        np.set_hpr(h, p, r)

        scl = node.local_scale
        np.set_scale(scl.x, scl.y, scl.z)

        np.hide() if not node.visible else np.show()

    def _sync_model(self, node: Node3D) -> None:
        if not isinstance(node, Model3D):
            return
        if node.mesh is None:
            return
        wrapper = self._wrappers.get(id(node))
        if wrapper is None:
            return
        np = wrapper.node_path

        # Удалить старую геометрию, если есть
        old_id = id(node.mesh)
        if old_id in self._panda_models:
            self._panda_models[old_id].remove_node()
            del self._panda_models[old_id]

        model_np = self._build_panda_model(node.mesh, node.material)
        model_np.reparent_to(np)
        self._panda_models[old_id] = model_np

        np.set_collide(True) if node.cast_shadows else None

    def _build_panda_model(self, mesh: Mesh, material: str) -> NodePath:
        root = NodePath(f"model_{mesh.name}")
        from panda3d.core import Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter

        vdata = GeomVertexData("vertices", GeomVertexFormat.get_v3n3c4t2(), Geom.UH_static)
        vertex_writer = GeomVertexWriter(vdata, "vertex")
        normal_writer = GeomVertexWriter(vdata, "normal")
        color_writer = GeomVertexWriter(vdata, "color")
        texcoord_writer = GeomVertexWriter(vdata, "texcoord")

        for vertex in mesh.vertices:
            vertex_writer.add_data3(vertex.position.x, vertex.position.y, vertex.position.z)
            normal_writer.add_data3(vertex.normal.x, vertex.normal.y, vertex.normal.z)
            color_writer.add_data4(*vertex.color)
            texcoord_writer.add_data2(*vertex.uv)

        triangles = GeomTriangles(Geom.UH_static)
        for i in range(0, len(mesh.indices), 3):
            triangles.add_vertices(mesh.indices[i], mesh.indices[i + 1], mesh.indices[i + 2])

        geom = Geom(vdata)
        geom.add_primitive(triangles)

        node = GeomNode(mesh.name)
        node.add_geom(geom)
        np = root.attach_new_node(node)

        # Материал/цвет по умолчанию
        mat = MaterialRegistry.get(material)
        np.set_color(Vec4(*mat.albedo))
        if mat.transparent:
            np.set_transparency(TransparencyAttrib.M_alpha)

        return root

    def _sync_camera(self, camera: Camera) -> None:
        if self.camera_node is None:
            return
        pos = camera.world_position
        self.camera_node.set_pos(pos.x, pos.y, pos.z)
        h, p, r = self._quat_to_hpr(camera.local_rotation)
        self.camera_node.set_hpr(h, p, r)
        self.camera_node.node().get_lens().set_fov(camera.fov_y)
        self.camera_node.node().get_lens().set_aspect_ratio(camera.aspect)
        self.camera_node.node().get_lens().set_near_far(camera.near, camera.far)

    def _sync_lights(self, scene: Scene) -> None:
        # Удалить старые световые узлы
        for light_np in self._panda_lights:
            light_np.remove_node()
        self._panda_lights.clear()

        for light in scene.lights:
            self._create_panda_light(light)

        # Ambient light
        al = P3DAmbientLight("ambient")
        al.set_color(Vec4(*scene.ambient_light))
        al_np = self.render.attach_new_node(al)
        self.render.set_light(al_np)
        self._panda_lights.append(al_np)

    def _create_panda_light(self, light: Light) -> None:
        pos = light.world_position
        color = light.color.to_tuple()

        if isinstance(light, DirectionalLight):
            pl = P3DDirectionalLight("dir_light")
            pl.set_color(Vec4(*color))
            pl_np = self.render.attach_new_node(pl)
            pl_np.set_pos(pos.x, pos.y, pos.z)
            pl_np.look_at(0, 0, 0)
            self.render.set_light(pl_np)
            self._panda_lights.append(pl_np)
        elif isinstance(light, PointLight):
            pl = P3DPointLight("point_light")
            pl.set_color(Vec4(*color))
            pl_np = self.render.attach_new_node(pl)
            pl_np.set_pos(pos.x, pos.y, pos.z)
            pl_np.set_attenuation(light.constant, light.linear, light.quadratic)
            self.render.set_light(pl_np)
            self._panda_lights.append(pl_np)
        elif isinstance(light, SpotLight):
            pl = P3DSpotlight("spot_light")
            pl.set_color(Vec4(*color))
            pl_np = self.render.attach_new_node(pl)
            pl_np.set_pos(pos.x, pos.y, pos.z)
            pl_np.look_at(0, 0, 0)
            pl.get_lens().set_fov(light.outer_angle)
            self.render.set_light(pl_np)
            self._panda_lights.append(pl_np)

    @staticmethod
    def _quat_to_hpr(q: Quaternion) -> tuple[float, float, float]:
        roll, pitch, yaw = q.to_euler()
        import math
        return (
            math.degrees(yaw),
            math.degrees(pitch),
            math.degrees(roll),
        )

    def resize(self, width: int, height: int) -> None:
        if self.window is not None:
            props = WindowProperties()
            props.set_size(width, height)
            self.window.request_properties(props)

    def shutdown(self) -> None:
        for light_np in self._panda_lights:
            light_np.remove_node()
        self._panda_lights.clear()
        self._wrappers.clear()
        self._panda_models.clear()
        if self.showbase is not None:
            self.showbase.destroy()
            self.showbase = None


class MaterialRegistry:
    """Реестр материалов по именам."""

    _materials: dict[str, "Material"] = {}

    @classmethod
    def register(cls, name: str, material: "Material") -> None:
        cls._materials[name] = material

    @classmethod
    def get(cls, name: str) -> "Material":
        return cls._materials.get(name, Material(name))

    @classmethod
    def default_material(cls) -> "Material":
        return cls._materials.get("default", Material("default"))
