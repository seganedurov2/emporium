"""3D UI system for Emporium on Panda3D — panels, buttons, text labels."""

from __future__ import annotations

from direct.gui.DirectGui import (
    DirectFrame,
    DirectButton,
    DirectLabel,
    DirectEntry,
    DirectWaitBar,
)
from panda3d.core import (
    TextNode,
    NodePath,
    TransparencyAttrib,
)

from .math import Vector3


class UIElement:
    """Базовый элемент 3D-интерфейса."""

    def __init__(self, node_path: NodePath) -> None:
        self.node_path = node_path
        self.visible = True

    def show(self) -> None:
        self.node_path.show()
        self.visible = True

    def hide(self) -> None:
        self.node_path.hide()
        self.visible = False

    def destroy(self) -> None:
        self.node_path.destroy()


class UIPanel(UIElement):
    """Панель интерфейса с фоном и границами."""

    def __init__(
        self,
        name: str,
        pos: Vector3,
        size: Vector3,
        color: tuple[float, float, float, float] = (0.15, 0.15, 0.2, 0.95),
        parent: NodePath | None = None,
    ) -> None:
        frame = DirectFrame(
            frameColor=color,
            frameSize=(-size.x * 0.5, size.x * 0.5, -size.y * 0.5, size.y * 0.5),
            pos=(pos.x, pos.y, pos.z),
            parent=parent,
        )
        frame.setTransparency(TransparencyAttrib.M_alpha)
        super().__init__(frame)


class UIButton(UIElement):
    """Кнопка интерфейса с текстом и обработчиком нажатия."""

    def __init__(
        self,
        name: str,
        pos: Vector3,
        size: Vector3,
        text: str,
        command,
        text_color: tuple[float, float, float, float] = (1, 1, 1, 1),
        button_color: tuple[float, float, float, float] = (0.3, 0.4, 0.5, 1),
        parent: NodePath | None = None,
        text_scale: float = 0.06,
    ) -> None:
        btn = DirectButton(
            text=text,
            text_scale=text_scale,
            text_fg=text_color,
            frameColor=button_color,
            frameSize=(-size.x * 0.5, size.x * 0.5, -size.y * 0.5, size.y * 0.5),
            pos=(pos.x, pos.y, pos.z),
            command=command,
            parent=parent,
        )
        btn.setTransparency(TransparencyAttrib.M_alpha)
        super().__init__(btn)


class UILabel(UIElement):
    """Текстовая метка интерфейса."""

    def __init__(
        self,
        name: str,
        pos: Vector3,
        text: str,
        text_color: tuple[float, float, float, float] = (1, 1, 1, 1),
        text_scale: float = 0.06,
        parent: NodePath | None = None,
        align: str = "left",
    ) -> None:
        align_map = {
            "left": TextNode.A_left,
            "center": TextNode.A_center,
            "right": TextNode.A_right,
        }
        label = DirectLabel(
            text=text,
            text_scale=text_scale,
            text_fg=text_color,
            text_align=align_map.get(align, TextNode.A_left),
            pos=(pos.x, pos.y, pos.z),
            parent=parent,
        )
        label.setTransparency(TransparencyAttrib.M_alpha)
        super().__init__(label)

    def set_text(self, text: str) -> None:
        self.node_path["text"] = text


class UIProgressBar(UIElement):
    """Полоска прогресса ( health, expérience и т.п. )."""

    def __init__(
        self,
        name: str,
        pos: Vector3,
        size: Vector3,
        value: float = 0.0,
        color: tuple[float, float, float, float] = (0.2, 0.8, 0.2, 1),
        parent: NodePath | None = None,
    ) -> None:
        bar = DirectWaitBar(
            range=100,
            value=value * 100,
            barColor=color,
            frameSize=(-size.x * 0.5, size.x * 0.5, -size.y * 0.5, size.y * 0.5),
            pos=(pos.x, pos.y, pos.z),
            parent=parent,
        )
        bar.setTransparency(TransparencyAttrib.M_alpha)
        super().__init__(bar)

    def set_value(self, value: float) -> None:
        self.node_path["value"] = max(0, min(100, value * 100))


class UIEntry(UIElement):
    """Поле ввода текста."""

    def __init__(
        self,
        name: str,
        pos: Vector3,
        size: Vector3,
        initial: str = "",
        parent: NodePath | None = None,
        text_scale: float = 0.05,
    ) -> None:
        entry = DirectEntry(
            text=initial,
            text_scale=text_scale,
            frameSize=(-size.x * 0.5, size.x * 0.5, -size.y * 0.5, size.y * 0.5),
            pos=(pos.x, pos.y, pos.z),
            parent=parent,
        )
        entry.setTransparency(TransparencyAttrib.M_alpha)
        super().__init__(entry)

    def get_text(self) -> str:
        return str(self.node_path.get())
