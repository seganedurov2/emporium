"""emporium-engine3d: нативный 3D-движок для всех 3D-элементов Emporium."""

from __future__ import annotations

__all__ = [
    "__version__",
    "Vector3",
    "Matrix4",
    "Quaternion",
    "Node3D",
    "Camera",
    "Mesh",
    "Scene",
    "Renderer",
    "Panda3DBackend",
    "MaterialRegistry",
    "Light",
    "DirectionalLight",
    "PointLight",
    "SpotLight",
    "Model3D",
    "Material",
    "Engine3D",
    "Engine3DSettings",
    "UIElement",
    "UIPanel",
    "UIButton",
    "UILabel",
    "UIProgressBar",
    "UIEntry",
    "Screen",
    "ScreenManager",
    "TitleScreen",
    "NewGameScreen",
    "DashboardScreen",
    "MarketScreen",
    "EmployeesScreen",
    "VenuesScreen",
    "SaveLoadScreen",
    "EmporiumGame",
]

__version__ = "1.0.0"

from .math import Vector3, Matrix4, Quaternion  # noqa: E402
from .node import Node3D  # noqa: E402
from .camera import Camera  # noqa: E402
from .mesh import Mesh  # noqa: E402
from .scene import Scene  # noqa: E402
from .renderer import Renderer, Panda3DBackend, MaterialRegistry  # noqa: E402
from .light import Light, DirectionalLight, PointLight, SpotLight  # noqa: E402
from .model import Model3D  # noqa: E402
from .material import Material  # noqa: E402
from .integration import Engine3D, Engine3DSettings  # noqa: E402
from .ui import UIElement, UIPanel, UIButton, UILabel, UIProgressBar, UIEntry  # noqa: E402
from .screen import Screen, ScreenManager  # noqa: E402
from .screens import (  # noqa: E402
    TitleScreen,
    NewGameScreen,
    DashboardScreen,
    MarketScreen,
    EmployeesScreen,
    VenuesScreen,
    SaveLoadScreen,
)
from .game_app import EmporiumGame  # noqa: E402
